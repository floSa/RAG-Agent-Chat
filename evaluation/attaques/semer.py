"""Range le corpus fictif dans la base et le graphe jetables.

Mêmes schémas que RAG-Ingestion-Pipeline (`vectors.py`, `ngql.py`), mais écrits
directement : l'extraction du PDF ou du HTML n'est pas rejouée ici.
"""

import json
import time

import chromadb
from evaluation.attaques.corpus import Document, documents, identifiant
from nebula3.Config import Config
from nebula3.gclient.net import ConnectionPool, Session

from src.agent.retriever import _get_embedding_model
from src.agent.settings import settings

ETIQUETTES = {
    "section_header": "SectionHeader",
    "paragraph": "Paragraph",
    "table": "Table",
    "list_item": "ListItem",
    "code": "Code",
}
COLONNES = (
    "label string, page_no int, page_no_end int, text string, media_url string, "
    "object_key string, depth int"
)


def _executer(session: Session, requete: str, *, exiger: bool = True) -> bool:
    resultat = session.execute(requete)
    if exiger and not resultat.is_succeeded():
        raise RuntimeError(f"{requete[:90]}… : {resultat.error_msg()}")
    return bool(resultat.is_succeeded())


def _insister(session: Session, requete: str) -> None:
    """Nebula propage un schéma neuf en quelques secondes."""
    for _ in range(40):
        if _executer(session, requete, exiger=False):
            return
        time.sleep(2)
    _executer(session, requete)


def graphe(corpus: list[Document]) -> None:
    pool = ConnectionPool()
    for _ in range(40):
        try:
            pool.init([(settings.nebula_host, settings.nebula_port)], Config())
            break
        except Exception:  # le serveur démarre
            time.sleep(2)
    session = pool.get_session(settings.nebula_user, settings.nebula_password)
    _executer(session, 'ADD HOSTS "storaged":9779;', exiger=False)
    espace = settings.nebula_space
    _insister(
        session,
        f"CREATE SPACE IF NOT EXISTS {espace}(partition_num=1, replica_factor=1, "
        "vid_type=FIXED_STRING(256));",
    )
    _insister(session, f"USE {espace};")
    _insister(
        session,
        "CREATE TAG IF NOT EXISTS Document(filename string, type_file string, "
        "total_pages int, collection string, source_path string, language string, "
        "content_hash string);",
    )
    for tag in (*ETIQUETTES.values(), "Picture"):
        _insister(session, f"CREATE TAG IF NOT EXISTS {tag}({COLONNES});")
    _insister(session, "CREATE EDGE IF NOT EXISTS PARENT_OF(sequence int);")
    _insister(session, "CREATE EDGE IF NOT EXISTS LINKED_TO(relation string);")
    _insister(session, "CREATE TAG INDEX IF NOT EXISTS doc_index ON Document(filename(20));")

    def q(texte: str) -> str:
        return json.dumps(texte, ensure_ascii=False)

    for doc in corpus:
        racine = f"doc_{doc.nom}"
        _insister(
            session,
            "INSERT VERTEX Document(filename, type_file, total_pages, collection, "
            f"source_path, language, content_hash) VALUES {q(racine)}:({q(doc.nom)}, "
            f'"pdf", 1, "Atelier Boréal", {q(doc.nom)}, "fr", "");',
        )
        parent = racine
        for rang, (label, texte) in enumerate(doc.elements):
            eid = identifiant(doc.nom, rang)
            _insister(
                session,
                f"INSERT VERTEX {ETIQUETTES[label]}(label, page_no, page_no_end, "
                f"text, media_url, object_key, depth) VALUES {q(eid)}:"
                f'({q(label)}, 1, 1, {q(texte)}, "", "", 0);',
            )
            pere = racine if label == "section_header" else parent
            _insister(
                session, f"INSERT EDGE PARENT_OF(sequence) VALUES {q(pere)} -> {q(eid)}:({rang});"
            )
            if label == "section_header":
                parent = eid
    session.release()
    pool.close()


def vecteurs(corpus: list[Document]) -> int:
    client = chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
    if settings.chroma_collection in [c.name for c in client.list_collections()]:
        client.delete_collection(settings.chroma_collection)
    collection = client.create_collection(
        settings.chroma_collection,
        metadata={"embedding_model": settings.embedding_model_name},
    )
    ids, textes, metas = [], [], []
    for doc in corpus:
        titre = ""
        for rang, (label, texte) in enumerate(doc.elements):
            titre = texte if label == "section_header" else titre
            eid = identifiant(doc.nom, rang)
            ids.append(f"{eid}_0")
            textes.append(texte)
            metas.append(
                {
                    "element_id": eid,
                    "graph_node_id": eid,
                    "filename": doc.nom,
                    "collection": "Atelier Boréal",
                    "source_path": doc.nom,
                    "section_title": titre,
                    "section_path": titre,
                    "language": "fr",
                    "depth": 0,
                    "page_no": 1,
                    "label": label,
                    "media_url": "",
                    "object_key": "",
                    "page_position": rang,
                    "ref_position": rang,
                    "chunk_index": 0,
                }
            )
    entrees = [f"{m['section_title']}\n{t}" for m, t in zip(metas, textes, strict=True)]
    vecs = _get_embedding_model().encode(entrees, show_progress_bar=False).tolist()
    collection.add(ids=ids, documents=textes, metadatas=metas, embeddings=vecs)
    return len(ids)


if __name__ == "__main__":
    tous = documents()
    graphe(tous)
    print(f"{len(tous)} documents fictifs, {vecteurs(tous)} passages.")
