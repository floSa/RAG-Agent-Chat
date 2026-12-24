"""L'espace d'évaluation : ses documents, son ingestion, son index.

Tout ce qui écrit passe par `ingerer`, et rien ici n'efface : repartir d'un
espace vide est un geste explicite (`evaluation/evaluation.sh vider`).
"""

import base64
import binascii
import hashlib
import json
import logging
import time
from pathlib import Path
from typing import Any

import httpx
from fastapi import HTTPException
from pydantic import BaseModel

from src.agent import retriever
from src.evaluation import reglages

logger = logging.getLogger(__name__)

# Ce que le service d'extraction lit SANS l'étape de nettoyage de Dagster. Le
# HTML passe d'abord par elle en production : l'accepter ici mesurerait un
# chemin que l'utilisateur n'emprunte pas.
FORMATS = (".pdf", ".md", ".markdown")
# Premier élément du `source_path` de tout document d'évaluation.
PREFIXE = "evaluation/"
_PAGE = 1000


class DocumentRecu(BaseModel):
    """Un document du corpus, tel que RAG-Evaluation l'envoie."""

    reference_source: str
    titre: str
    type_document: str
    version: str
    format: str
    droits_acces: str
    fichier: str | None = None
    contenu: str | None = None


class DocumentRange(BaseModel):
    """Ce que l'on garde d'un document : de quoi relier un passage à sa référence."""

    reference_source: str
    version: str
    format: str
    droits_acces: str
    source_path: str
    empreinte: str


def _manifeste() -> Path:
    return reglages.lire().dossier / "manifeste.json"


def documents() -> dict[str, DocumentRange]:
    """Les documents de l'évaluation, par `source_path`. 409 si rien n'est ingéré."""
    try:
        lignes = json.loads(_manifeste().read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise HTTPException(409, "Aucun corpus ingéré : appeler d'abord POST /ingerer.") from None
    return {ligne["source_path"]: DocumentRange(**ligne) for ligne in lignes}


def lire_index() -> list[dict[str, Any]]:
    """Tous les passages de la base vectorielle, texte et métadonnées."""
    retriever.reset_connection()
    try:
        collection = retriever._get_chroma_collection()
    except Exception as exc:
        # La collection naît avec le premier document. ChromaDB 1.x le dit par
        # `NotFoundError`, la 0.6.3 par une exception nue : seul le texte est commun.
        if "does not exist" in str(exc):
            return []
        raise
    passages: list[dict[str, Any]] = []
    for debut in range(0, collection.count(), _PAGE):
        lot = collection.get(limit=_PAGE, offset=debut, include=["documents", "metadatas"])
        for chunk_id, texte, meta in zip(
            lot["ids"], lot["documents"] or [], lot["metadatas"] or [], strict=True
        ):
            passages.append({**meta, "chunk_id": chunk_id, "texte": texte})
    return passages


def refuser_les_intrus(passages: list[dict[str, Any]], attendus: set[str]) -> None:
    """409 si la base contient autre chose que les documents attendus.

    C'est ce qui protège les documents de l'utilisateur d'un réglage qui
    désignerait sa base : on s'arrête avant d'écrire, sans rien retirer.
    """
    intrus = sorted({str(p.get("source_path") or "?") for p in passages} - attendus)
    if intrus:
        raise HTTPException(
            409,
            f"La base contient {len(intrus)} document(s) hors de ce corpus, dont "
            f"« {intrus[0]} ». Rien n'a été écrit. Si c'est un ancien corpus d'évaluation : "
            "evaluation/evaluation.sh vider. Sinon, CHROMA_HOST ne désigne pas l'espace "
            "d'évaluation.",
        )


def _preparer(recus: list[DocumentRecu]) -> list[tuple[DocumentRange, bytes]]:
    """Vérifie tout le lot avant d'écrire le premier fichier."""
    prets: list[tuple[DocumentRange, bytes]] = []
    for d in recus:
        if d.fichier is None or d.contenu is None:
            raise HTTPException(422, f"{d.reference_source} : cet agent ne lit que des fichiers.")
        nom = d.fichier
        if nom != Path(nom).name or nom.startswith(".") or "\\" in nom:
            raise HTTPException(422, f"{d.reference_source} : nom de fichier refusé.")
        if Path(nom).suffix.lower() not in FORMATS:
            raise HTTPException(
                415, f"{nom} : format non évalué ici (acceptés : {', '.join(FORMATS)})."
            )
        try:
            contenu = base64.b64decode(d.contenu, validate=True)
        except binascii.Error:
            raise HTTPException(422, f"{nom} : contenu illisible (base64 attendu).") from None
        prets.append((
            DocumentRange(
                reference_source=d.reference_source,
                version=d.version,
                format=d.format,
                droits_acces=d.droits_acces,
                source_path=PREFIXE + nom,
                empreinte=hashlib.sha256(contenu).hexdigest(),
            ),
            contenu,
        ))
    if len({r.source_path for r, _ in prets}) != len(recus) or not recus:
        raise HTTPException(422, "Le corpus est vide, ou deux documents ont le même fichier.")
    return prets


def ingerer(recus: list[DocumentRecu]) -> dict[str, Any]:
    """Fait lire le corpus par le vrai service d'extraction, dans l'espace d'évaluation."""
    prets = _preparer(recus)
    ranges = [r for r, _ in prets]
    attendus = {r.source_path for r in ranges}
    passages = lire_index()
    refuser_les_intrus(passages, attendus)

    contenu_manifeste = json.dumps([r.model_dump() for r in ranges], ensure_ascii=False, indent=1)
    manifeste = _manifeste()
    if (
        manifeste.exists()
        and manifeste.read_text(encoding="utf-8") == contenu_manifeste
        and {p["source_path"] for p in passages} == attendus
    ):
        return {
            "documents": len(ranges),
            "chunks": len(passages),
            "pages": None,
            "deja_ingere": True,
        }

    # Retiré d'abord : une ingestion interrompue ne doit pas passer pour finie.
    manifeste.unlink(missing_ok=True)
    dossier = manifeste.parent / "documents"
    dossier.mkdir(parents=True, exist_ok=True)
    for r, contenu in prets:
        (dossier / Path(r.source_path).name).write_bytes(contenu)
    pages = _extraire(ranges)

    passages = lire_index()
    absents = attendus - {p.get("source_path") for p in passages}
    if absents:
        raise HTTPException(
            502, f"Extraits mais absents de la base lue par l'agent : {', '.join(sorted(absents))}."
        )
    retriever.rebuild_lexical_index()
    manifeste.write_text(contenu_manifeste, encoding="utf-8")
    return {"documents": len(ranges), "chunks": len(passages), "pages": pages}


def _extraire(ranges: list[DocumentRange]) -> int:
    """Le contrat de Dagster avec le service d'extraction : POST /extract, GET /jobs/{id}."""
    r = reglages.lire()
    if not r.url_ingestion:
        raise HTTPException(503, "EVALUATION_INGESTION_URL n'est pas renseignée.")
    pages = 0
    limite = time.monotonic() + r.delai_ingestion_s
    with httpx.Client(base_url=r.url_ingestion, timeout=30.0) as client:
        for document in ranges:
            nom = Path(document.source_path).name
            demande = client.post("/extract", json={
                "filepath": f"{r.dossier_vu_de_l_ingestion}/{nom}",
                "source_path": document.source_path,
            })
            if demande.is_error:
                raise HTTPException(502, f"Extraction de {nom} refusée : {demande.text[:300]}")
            job = demande.json()["job_id"]
            while True:
                etat = client.get(f"/jobs/{job}").raise_for_status().json()
                if etat["status"] == "failed":
                    raise HTTPException(502, f"Extraction de {nom} en échec : {etat['error']}")
                if etat["status"] == "success":
                    break
                if time.monotonic() > limite:
                    raise HTTPException(504, f"Extraction de {nom} : délai dépassé.")
                time.sleep(0.5)
            bilan = etat["progress"]
            if bilan.get("duplicate_of"):
                raise HTTPException(
                    422, f"{nom} est la copie exacte de {bilan['duplicate_of']} : l'ingestion "
                    "n'en garde qu'un, le corpus d'évaluation doit faire de même."
                )
            pages += int(bilan.get("pages") or 0)
            logger.info("Évaluation : %s extrait (%s passages)", nom, bilan.get("chunks"))
    return pages
