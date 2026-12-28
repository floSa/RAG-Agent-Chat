"""Les quatre endpoints du contrat de RAG-Evaluation, branchés sur l'agent.

Une traduction, pas un second agent : la recherche appelle les nœuds du graphe,
la réponse appelle `/answer`. Seules les formes d'entrée et de sortie changent.
"""

import hashlib
import json
import re
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

from anyio import to_thread
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from src.agent import graph
from src.agent.settings import settings
from src.agent.state import AgentState
from src.api.main import answer, require_api_key
from src.api.schemas import MAX_HISTORY_MESSAGES, AnswerRequest, Message, RetrievedContext
from src.evaluation import espace

routeur = APIRouter(dependencies=[Depends(require_api_key)], tags=["évaluation"])

# La phrase que `prompts/system.txt` impose à l'agent quand il ne sait pas. Il y
# remplace « ce sujet » par le sujet de la question : seuls le début et la fin
# sont fixes. On ne devine rien à partir d'une autre tournure.
ABSTENTION = re.compile(
    r"Je n'ai pas trouvé d'information\b[^.\n]*\bdans les documents fournis", re.I
)

# Sans effet sur ce que l'agent répond : adresses, secrets, chemins, plomberie.
# Tout le reste entre dans la version, y compris un réglage ajouté demain.
SANS_EFFET = {
    "chroma_host", "chroma_port", "chroma_collection",
    "nebula_host", "nebula_port", "nebula_user", "nebula_password", "nebula_space",
    "nebula_timeout_ms",
    "s3_endpoint", "s3_access_key", "s3_secret_key", "s3_bucket", "s3_secure",
    "restrict_media_to_graph",
    "llm_host", "llm_api_key", "api_key", "cors_origins", "log_level",
    "torch_device", "torch_max_concurrency",
    "prompts_dir", "checkpoint_db_path", "max_live_sessions", "session_ttl_seconds",
    "usage_capture", "usage_db_path",
    "langfuse_base_url", "langfuse_public_key", "langfuse_secret_key",
}  # fmt: skip
# Déjà dits par `k` et `versions`.
DANS_VERSIONS = {"embedding_model_name", "rerank_model", "llm_model", "auto_select_top_k"}

_MARQUEUR = re.compile(r"\[(?:src|img):([a-f0-9]{10})\]")
# Plus court, un texte d'élément (un titre) se retrouve par hasard dans un passage.
_TEXTE_MIN = 20


class Documents(BaseModel):
    documents: list[espace.DocumentRecu]


class Echange(BaseModel):
    question: str
    reponse: str


class Question(BaseModel):
    question: str
    # Reçu et ignoré : l'agent n'a pas de droits d'accès, et `filtre_droits`
    # vaut faux pour que le rapport le dise.
    profil: str = "tous"
    historique: list[Echange] = []


def _empreinte(valeur: Any) -> str:
    texte = json.dumps(valeur, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(texte.encode()).hexdigest()[:8]


def _empreinte_dossier(dossier: Path, motif: str) -> str:
    return _empreinte([(f.name, f.read_text("utf-8")) for f in sorted(dossier.glob(motif))])


def _messages(q: Question) -> list[Message]:
    return [
        message
        for echange in q.historique
        for message in (
            Message(role="user", content=echange.question),
            Message(role="assistant", content=echange.reponse),
        )
    ]


# ─── ① Ingérer ────────────────────────────────────────────────────────────────

@routeur.post("/ingerer")
def ingerer(demande: Documents) -> dict[str, Any]:
    return espace.ingerer(demande.documents)


# ─── ② Montrer l'index ────────────────────────────────────────────────────────

def _type_element(label: str, format_document: str) -> str:
    if label == "table":
        return "tableau"
    if label == "picture":
        return "image_schema"
    return "texte_scanne" if format_document == "pdf_scanne" else "texte"


def decrire_l_agent(index: str) -> dict[str, Any]:
    """`rag.json` : la version change dès qu'un réglage, un prompt, le code ou l'index change."""
    reglages = {
        nom: valeur
        for nom, valeur in settings.model_dump().items()
        if nom not in SANS_EFFET | DANS_VERSIONS
    }
    reglages["code de l'agent"] = _empreinte_dossier(Path(graph.__file__).parent, "*.py")
    versions = {
        "index": index,
        "decoupage": "RAG-Ingestion-Pipeline (HybridChunker)",
        "embedding": settings.embedding_model_name,
        "generation": settings.llm_model,
        "prompt": _empreinte_dossier(Path(settings.prompts_dir), "*"),
        "reranker": settings.rerank_model,
    }
    k = settings.auto_select_top_k
    return {
        "contrat": "1.0",
        "nom": "rag-agent-chat",
        "version_rag": f"rag-agent-chat-k{k}-{_empreinte([k, versions, reglages])}",
        "type_rag": "agent",
        "date": datetime.now(UTC).date().isoformat(),
        "k": k,
        "versions": versions,
        "filtre_droits": False,
        "reglages": reglages,
    }


@routeur.get("/index")
def montrer_index() -> dict[str, Any]:
    connus = espace.documents()
    passages = espace.lire_index()
    espace.refuser_les_intrus(passages, set(connus))
    passages.sort(key=lambda p: (
        p["source_path"], p["page_no"], p["page_position"], p["ref_position"], p["chunk_index"]
    ))
    index = _empreinte([(p["chunk_id"], p["texte"]) for p in passages])

    chunks: list[dict[str, Any]] = []
    rangs: dict[tuple[str, int], int] = {}
    for p in passages:
        document = connus[p["source_path"]]
        page = (p["source_path"], p["page_no"])
        rangs[page] = rangs.get(page, -1) + 1
        chunks.append({
            "chunk_id": p["chunk_id"],
            "type_objet": "chunk",
            "reference_source": document.reference_source,
            "version_document": document.version,
            "page": str(p["page_no"]),
            "type_element": _type_element(p.get("label", ""), document.format),
            "droits_acces": document.droits_acces,
            "ordre": rangs[page],
            "texte": p["texte"],
            "version_index": index,
            "metadonnees": {"titres": p.get("section_path", "")},
        })
    # `pages` est vide : l'ingestion ne garde pas le texte des pages avant
    # découpage, et le recomposer depuis les passages mesurerait autre chose.
    return {"rag": decrire_l_agent(index), "chunks": chunks, "pages": [], "graphe": None}


# ─── ③ Rechercher ─────────────────────────────────────────────────────────────

@routeur.post("/rechercher")
async def rechercher(q: Question) -> dict[str, Any]:
    """Les trois premiers nœuds de l'agent : réécriture et traduction, recherche, reclassement."""
    espace.documents()
    debut = time.monotonic()
    etat: dict[str, Any] = {
        "question": q.question,
        "chat_history": _messages(q)[-MAX_HISTORY_MESSAGES:],
    }
    etat |= await graph.node_rewrite(cast(AgentState, etat))
    etat |= await to_thread.run_sync(graph.node_retrieve, cast(AgentState, etat))
    # Copié avant le reclassement, qui réordonne et note les mêmes objets.
    avant = [(c.chunk_id, c.fusion_score or 0.0) for c in etat["retrieved_chunks"]]
    etat |= await to_thread.run_sync(graph.node_rerank, cast(AgentState, etat))
    apres = [(c.chunk_id, c.rerank_score or 0.0) for c in etat["reranked_chunks"]]

    def rendre(classement: list[tuple[str, float]]) -> list[dict[str, Any]]:
        return [
            {"chunk_id": chunk_id, "rang": rang, "score": float(score)}
            for rang, (chunk_id, score) in enumerate(classement[: settings.auto_select_top_k], 1)
        ]

    return {
        "resultats": rendre(apres),
        "resultats_avant_reranking": rendre(avant),
        "duree_ms": round((time.monotonic() - debut) * 1000),
    }


# ─── ④ Répondre ───────────────────────────────────────────────────────────────

def _condense(texte: str) -> str:
    return re.sub(r"\W+", "", texte).lower()


def passages_soumis(
    contextes: list[RetrievedContext], passages: list[dict[str, Any]]
) -> dict[str, list[str]]:
    """Pour chaque élément soumis au modèle, les passages de l'index qui le portent.

    L'agent donne au modèle des sections entières, relues dans le graphe ; le
    contrat attend des `chunk_id`. Un passage regroupe parfois plusieurs éléments
    et ne porte que l'identifiant du premier : les autres se retrouvent par leur
    texte, dans le même document. Un titre n'est dans aucun passage.
    """
    par_element: dict[str, list[dict[str, Any]]] = {}
    par_document: dict[str, list[tuple[str, str]]] = {}
    for p in passages:
        par_element.setdefault(p["element_id"], []).append(p)
        par_document.setdefault(p["source_path"], []).append(
            (p["chunk_id"], _condense(p["texte"]))
        )

    soumis: dict[str, list[str]] = {}
    for contexte in contextes:
        if not contexte.retained:
            continue
        graine = par_element.get(contexte.element_id, [])
        voisins = par_document.get(graine[0]["source_path"], []) if graine else []
        debut = 0
        for marqueur in _MARQUEUR.finditer(contexte.text):
            element, bloc = marqueur.group(1), contexte.text[debut : marqueur.start()]
            debut = marqueur.end()
            trouves = [p["chunk_id"] for p in par_element.get(element, [])]
            if not trouves:
                texte = _condense(bloc.strip().split("\n\n")[-1])
                if len(texte) >= _TEXTE_MIN:
                    trouves = [chunk_id for chunk_id, t in voisins if texte in t]
            soumis.setdefault(element, trouves)
    return soumis


def s_abstient(reponse: str, cite: bool) -> bool:
    """L'agent dit sa phrase d'abstention, et n'affirme rien à côté."""
    return not cite and ABSTENTION.search(reponse.replace("’", "'")) is not None


@routeur.post("/repondre")
async def repondre(q: Question) -> dict[str, Any]:
    """La réponse de `/answer`, mot pour mot."""
    espace.documents()
    debut = time.monotonic()
    r = await answer(AnswerRequest(question=q.question, chat_history=_messages(q)))
    duree_ms = round((time.monotonic() - debut) * 1000)

    passages = await to_thread.run_sync(espace.lire_index)
    soumis = passages_soumis(r.contexts, passages)
    cites = [c for citation in r.citations for c in soumis.get(citation.element_id, [])]
    return {
        "reponse": r.answer,
        "abstention": s_abstient(r.answer, bool(r.citations)),
        "chunks_cites": list(dict.fromkeys(cites)),
        "chunks_contexte": list(dict.fromkeys(c for ids in soumis.values() for c in ids)),
        "duree_ms": duree_ms,
        "cout": 0.0,
        "tokens_entree": r.generation.prompt_eval_count,
        "tokens_sortie": r.generation.eval_count,
        "trace_id": uuid.uuid4().hex,
    }
