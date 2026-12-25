"""Fabrique l'instantané. Deux gestes séparés, car ils n'ont pas besoin des mêmes choses.

    python -m evaluation.qualite.instantane textes    lit les passages et le graphe dans
                                                      l'espace d'évaluation (conteneurs)
    python -m evaluation.qualite.instantane modeles   traduit les questions (LLM-Service),
                                                      puis enregistre les réponses des deux
                                                      modèles de recherche ; sans conteneur

À refaire si l'ingestion change (`textes`), ou si les questions ou un modèle de
recherche changent (`modeles`). Le premier vérifie que chaque élément se
reconstruit à l'identique depuis le vrai graphe et depuis l'instantané.
"""

import asyncio
import gzip
import json
import sys
from typing import Any

import numpy as np
from evaluation.qualite import agent, monde, questions


def textes() -> None:
    from src.agent import graph_context, retriever
    from src.evaluation import espace

    collection = retriever._get_chroma_collection()
    lot: Any = collection.get(include=["documents", "metadatas", "embeddings"])
    ordre = sorted(range(len(lot["ids"])), key=lambda i: lot["ids"][i])
    passages = [
        {"id": lot["ids"][i], "texte": lot["documents"][i], "meta": lot["metadatas"][i]}
        for i in ordre
    ]
    vecteurs = np.array([lot["embeddings"][i] for i in ordre], dtype=np.float32)

    noeuds: dict[str, Any] = {}
    parents: list[list[Any]] = []
    a_visiter = [
        str(r["id"]) for r in graph_context._execute("MATCH (n:Document) RETURN id(n) AS id;")
    ]
    while a_visiter:
        vid = a_visiter.pop()
        if vid in noeuds:
            continue
        noeuds[vid] = _noeud(graph_context, vid)
        for r in graph_context._execute(
            f"GO FROM {graph_context._quote_vid(vid)} OVER PARENT_OF "
            "YIELD dst(edge) AS fils, properties(edge).sequence AS seq;"
        ):
            parents.append([vid, str(r["fils"]), r["seq"]])
            a_visiter.append(str(r["fils"]))
    legende = graph_context._caption_edge() or "LINKED_TO"
    liens = []
    for vid in [v for v in noeuds if not v.startswith("doc_")]:
        for r in graph_context._execute(
            f'GO FROM "{vid}" OVER {legende} YIELD src(edge) AS de, dst(edge) AS vers;'
        ):
            liens.append([str(r["de"]), str(r["vers"]), 0])
    contenu = {
        "collection": dict(collection.metadata or {}),
        "documents": {
            chemin: {"reference": d.reference_source, "droits": d.droits_acces}
            for chemin, d in sorted(espace.documents().items())
        },
        "passages": passages,
        "noeuds": dict(sorted(noeuds.items())),
        "aretes": {"PARENT_OF": sorted(parents), legende: sorted(liens)},
    }
    monde.TEXTES.parent.mkdir(exist_ok=True)
    brut = json.dumps(contenu, ensure_ascii=False, separators=(",", ":")).encode()
    monde.TEXTES.write_bytes(gzip.compress(brut, 9, mtime=0))
    _enregistrer(index=vecteurs)
    print(f"{len(contenu['documents'])} documents, {len(passages)} passages, {len(noeuds)} nœuds")

    # La preuve : le même contexte, élément par élément, par les deux chemins.
    elements = [v for v in noeuds if not v.startswith("doc_")]
    vrais = {e: graph_context.reconstruct_section(e).model_dump() for e in elements}
    monde.installer(figes=False)
    ecarts = [e for e in elements if graph_context.reconstruct_section(e).model_dump() != vrais[e]]
    if ecarts or monde.INCONNUS:
        sys.exit(f"L'instantané ne rend pas la même chose : {ecarts[:5]} {monde.INCONNUS}")
    print(f"{len(elements)} éléments reconstruits à l'identique")


def _noeud(graph_context: Any, vid: str) -> list[Any]:
    resultat = graph_context._execute_raw(
        f"FETCH PROP ON * {graph_context._quote_vid(vid)} YIELD vertex AS node;"
    )
    noeud = resultat.row_values(0)[0].as_node()
    tags = noeud.tags()
    tag = "SectionHeader" if "SectionHeader" in tags else tags[0]
    proprietes = {
        c: graph_context._to_primitive(v) for c, v in noeud.properties(tag).items()
    }
    return [tag, {c: v for c, v in proprietes.items() if v is not None}]


def _enregistrer(**nouveaux: Any) -> None:
    anciens = dict(np.load(monde.NOMBRES)) if monde.NOMBRES.exists() else {}
    np.savez_compressed(monde.NOMBRES, **(anciens | nouveaux))


def modeles() -> None:
    from src.agent import retriever
    from src.agent.llm import rewrite_question, translate_question
    from src.agent.settings import settings
    from src.api.schemas import Message

    async def requetes() -> dict[str, list[str | None]]:
        connues = questions.requetes_figees()
        for q in questions.lire():
            if q.id not in connues or connues[q.id][0] != q.question:
                avant = [Message(role=r, content=t) for r, t in q.historique]
                seule = await rewrite_question(q.question, avant)
                connues[q.id] = [q.question, seule, await translate_question(seule)]
        gardees = {q.id: connues[q.id] for q in questions.lire()}
        # L'agent se passe parfois de traduction. Sans aucune, c'est le modèle qui manque.
        sans = [i for i, (_, _, traduite) in gardees.items() if traduite is None]
        if len(sans) > len(gardees) / 10:
            sys.exit(f"{len(sans)} questions sans traduction : LLM-Service répond-il ?")
        print(f"Sans traduction, comme en service : {', '.join(sans) or 'aucune'}")
        return gardees

    figees = asyncio.run(requetes())
    questions.REQUETES.write_text(
        json.dumps(figees, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    posees = sorted({t for requete in figees.values() for t in requete[1:] if t})
    contenu = monde.lire()
    passages = [
        f"{p['meta']['section_path']}\n\n{p['texte']}" if p["meta"].get("section_path")
        else p["texte"]
        for p in contenu["passages"]
    ]
    noms = {"nom_embedding": settings.embedding_model_name, "nom_reranker": settings.rerank_model}
    empreintes = np.array([monde.empreinte(p) for p in passages])
    # Le reclassement de tout le corpus prend une dizaine de secondes par question : ce
    # qui a déjà été enregistré avec les mêmes modèles et les mêmes passages est gardé.
    anciens = dict(np.load(monde.NOMBRES))
    connues: dict[str, int] = {}
    if all(str(anciens.get(c)) == v for c, v in noms.items()) and np.array_equal(
        anciens["passages"], empreintes
    ):
        connues = {str(q): i for i, q in enumerate(anciens["questions"])}
    encodeur, reclasseur = retriever._get_embedding_model(), retriever._get_rerank_model()
    vecteurs, notes = [], []
    for q in posees:
        if (i := connues.get(monde.empreinte(q))) is not None:
            vecteurs.append(anciens["vecteurs"][i])
            notes.append(anciens["notes"][i])
        else:
            vecteurs.append(encodeur.encode(q))
            notes.append(reclasseur.predict([[q, p] for p in passages]))
    _enregistrer(
        **noms,
        questions=np.array([monde.empreinte(q) for q in posees]),
        passages=empreintes,
        vecteurs=np.array(vecteurs, dtype=np.float32),
        notes=np.array(notes, dtype=np.float32),
    )
    print(f"{len(posees)} textes de question, {len(passages)} passages chacun")


if __name__ == "__main__":
    if sys.argv[1:] == ["modeles"]:
        agent.ouvrir(agent.RACINE, {})
        modeles()
    elif sys.argv[1:] == ["textes"]:
        textes()
    else:
        sys.exit(__doc__)
