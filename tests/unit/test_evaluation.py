"""La porte d'évaluation : fermée par défaut, sous clé, locale, et sans risque pour la base."""

import base64
import runpy

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.agent.settings import settings
from src.api import main
from src.api.schemas import ChunkResult, RetrievedContext
from src.evaluation import __main__ as lanceur
from src.evaluation import endpoints, espace

ROUTES = [
    ("POST", "/ingerer"), ("GET", "/index"), ("POST", "/rechercher"), ("POST", "/repondre"),
]
CLE = {"X-API-Key": "cle-de-test"}


@pytest.fixture
def porte(monkeypatch, tmp_path):
    """L'agent et sa porte, sans démarrer les stores ; base vide au départ."""
    monkeypatch.setattr(settings, "api_key", "cle-de-test")
    monkeypatch.setenv("EVALUATION_DOSSIER", str(tmp_path))
    monkeypatch.setenv("EVALUATION_INGESTION_URL", "http://extraction.invalid")
    monkeypatch.setattr(espace, "lire_index", list)
    app = FastAPI()
    app.include_router(endpoints.routeur)
    return TestClient(app)


def _passage(chunk_id="aaaaaaaaaa", source="evaluation/PR-1.pdf", **autres):
    return {
        "chunk_id": chunk_id, "element_id": chunk_id[:10], "source_path": source, "page_no": 1,
        "page_position": 0, "ref_position": 0, "chunk_index": 0, "label": "text",
        "texte": "Le couple de serrage vaut 45 Nm.", **autres,
    }


def _document(fichier="PR-1.pdf", contenu=b"contenu", **autres):
    return {
        "reference_source": "PR-1", "titre": "T", "type_document": "Procédure", "version": "v1",
        "format": "pdf_natif", "droits_acces": "tous", "fichier": fichier,
        "contenu": base64.b64encode(contenu).decode(), **autres,
    }


# ─── La porte est fermée ──────────────────────────────────────────────────────

def test_le_service_habituel_n_a_pas_les_endpoints() -> None:
    chemins = set(main.app.openapi()["paths"])
    assert "/answer" in chemins
    assert not chemins & {chemin for _, chemin in ROUTES}


def test_fermee_par_defaut(monkeypatch) -> None:
    monkeypatch.delenv("EVALUATION_ENDPOINTS", raising=False)
    monkeypatch.setattr(settings, "api_key", "cle-de-test")
    with pytest.raises(SystemExit, match="fermée"):
        lanceur.application()


def test_refuse_de_s_ouvrir_sans_cle(monkeypatch) -> None:
    monkeypatch.setenv("EVALUATION_ENDPOINTS", "true")
    monkeypatch.setenv("USAGE_CAPTURE", "true")
    monkeypatch.setattr(settings, "api_key", "")
    with pytest.raises(SystemExit, match="API_KEY"):
        lanceur.application()


def test_n_ecoute_que_sur_la_machine(monkeypatch) -> None:
    """Le lancement réel, jusqu'à l'appel d'uvicorn."""
    monkeypatch.setenv("EVALUATION_ENDPOINTS", "true")
    monkeypatch.setenv("USAGE_CAPTURE", "true")
    monkeypatch.setenv("HOST", "0.0.0.0")
    monkeypatch.setattr(settings, "api_key", "cle-de-test")
    monkeypatch.setattr(settings, "usage_capture", True)
    routes = list(main.app.router.routes)
    recu = {}
    monkeypatch.setattr("uvicorn.run", lambda app, **options: recu.update(options, app=app))
    try:
        runpy.run_module("src.evaluation", run_name="__main__")
        assert recu["host"] == "127.0.0.1"
        assert "/repondre" in recu["app"].openapi()["paths"]
        assert settings.usage_capture is False
    finally:
        main.app.router.routes[:] = routes
        main.app.openapi_schema = None


@pytest.mark.parametrize(("methode", "chemin"), ROUTES)
@pytest.mark.parametrize("entetes", [{}, {"X-API-Key": "fausse"}])
def test_chaque_endpoint_exige_la_cle(porte, methode, chemin, entetes) -> None:
    assert porte.request(methode, chemin, headers=entetes, json={}).status_code == 401


# ─── Les documents de l'utilisateur ne risquent rien ──────────────────────────

def test_une_base_etrangere_est_refusee_avant_toute_ecriture(porte, monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(espace, "lire_index", lambda: [_passage(source="pdfs/livre.pdf")])
    monkeypatch.setattr(espace, "_extraire", lambda _: pytest.fail("rien ne doit être extrait"))
    r = porte.post("/ingerer", headers=CLE, json={"documents": [_document()]})
    assert r.status_code == 409
    assert "pdfs/livre.pdf" in r.json()["detail"]
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("nom", ["../PR-1.pdf", "/etc/PR-1.pdf", ".cache.pdf", "a\\b.pdf"])
def test_un_nom_de_fichier_ne_sort_pas_du_dossier(porte, nom) -> None:
    r = porte.post("/ingerer", headers=CLE, json={"documents": [_document(nom)]})
    assert r.status_code == 422


def test_un_format_que_l_ingestion_traite_autrement_est_refuse(porte) -> None:
    r = porte.post("/ingerer", headers=CLE, json={"documents": [_document("PR-1.html")]})
    assert r.status_code == 415


def test_ingerer_puis_renvoyer_le_meme_corpus(porte, monkeypatch, tmp_path) -> None:
    base: list[dict] = []
    monkeypatch.setattr(espace, "lire_index", lambda: base)
    monkeypatch.setattr(espace.retriever, "rebuild_lexical_index", lambda: 1)
    monkeypatch.setattr(espace, "_extraire", lambda _: base.append(_passage()) or 3)
    corps = {"documents": [_document()]}

    premier = porte.post("/ingerer", headers=CLE, json=corps).json()
    assert premier == {"documents": 1, "chunks": 1, "pages": 3}
    assert (tmp_path / "documents" / "PR-1.pdf").read_bytes() == b"contenu"
    assert porte.post("/ingerer", headers=CLE, json=corps).json()["deja_ingere"] is True
    assert len(base) == 1

    chunk = porte.get("/index", headers=CLE).json()["chunks"][0]
    assert chunk["reference_source"] == "PR-1"
    assert chunk["page"] == "1"


def test_un_document_extrait_mais_absent_de_la_base_est_une_erreur(porte, monkeypatch) -> None:
    """L'ingestion et l'agent ne regardent pas la même base."""
    monkeypatch.setattr(espace, "_extraire", lambda _: 1)
    r = porte.post("/ingerer", headers=CLE, json={"documents": [_document()]})
    assert r.status_code == 502
    assert porte.get("/index", headers=CLE).status_code == 409


@pytest.mark.parametrize("message", [
    '{"error":"InvalidCollection","message":"Collection rag_documents does not exist."}',  # 0.6.3
    "Collection [rag_documents] does not exist",  # 1.5.9
])
def test_une_base_neuve_est_vide_et_non_en_panne(monkeypatch, message) -> None:
    def collection():
        raise RuntimeError(message)

    monkeypatch.setattr(espace.retriever, "reset_connection", lambda: None)
    monkeypatch.setattr(espace.retriever, "_get_chroma_collection", collection)
    assert espace.lire_index() == []


def test_une_base_en_panne_n_est_pas_une_base_vide(monkeypatch) -> None:
    def collection():
        raise ConnectionError("ChromaDB est injoignable.")

    monkeypatch.setattr(espace.retriever, "reset_connection", lambda: None)
    monkeypatch.setattr(espace.retriever, "_get_chroma_collection", collection)
    with pytest.raises(ConnectionError):
        espace.lire_index()


# ─── La traduction est fidèle ─────────────────────────────────────────────────

def test_la_version_suit_les_reglages_et_tait_les_secrets(monkeypatch) -> None:
    monkeypatch.setattr(settings, "prompts_dir", "prompts")
    monkeypatch.setattr(settings, "api_key", "secret-api")
    monkeypatch.setattr(settings, "llm_api_key", "secret-llm")
    avant = endpoints.decrire_l_agent("i")
    assert "secret" not in str(avant)

    monkeypatch.setattr(settings, "chroma_port", 1)
    assert endpoints.decrire_l_agent("i") == avant
    monkeypatch.setattr(settings, "rerank_top_k", settings.rerank_top_k + 1)
    assert endpoints.decrire_l_agent("i")["version_rag"] != avant["version_rag"]
    assert endpoints.decrire_l_agent("j")["version_rag"] != avant["version_rag"]


def test_la_phrase_d_abstention_est_celle_du_prompt() -> None:
    from pathlib import Path

    assert endpoints.s_abstient(Path("prompts/system.txt").read_text("utf-8"), cite=False)
    # Relevé sur l'agent : il nomme le sujet au lieu de recopier « ce sujet ».
    dite = (
        "Je n’ai pas trouvé d’information sur le budget de la maintenance électrique "
        "pour 2027 dans les documents fournis."
    )
    assert endpoints.s_abstient(dite, cite=False)
    assert not endpoints.s_abstient(dite, cite=True)
    assert not endpoints.s_abstient("Le couple vaut 45 Nm.", cite=False)


def test_les_elements_soumis_retrouvent_leurs_passages() -> None:
    fusionne = _passage(texte="Porter des gants isolants.\nVérifier l'absence de tension.")
    ailleurs = _passage("cccccccccc", "evaluation/PR-2.pdf", texte=fusionne["texte"])
    contexte = RetrievedContext(
        element_id="aaaaaaaaaa", section_id="s", filename="PR-1", text=(
            "## Titre\n\nPorter des gants isolants. [src:aaaaaaaaaa]\n\n"
            "Vérifier l'absence de tension. [src:bbbbbbbbbb]\n\nSécurité [src:dddddddddd]"
        ),
    )
    ecarte = contexte.model_copy(update={"retained": False})
    assert endpoints.passages_soumis([contexte], [fusionne, ailleurs]) == {
        "aaaaaaaaaa": ["aaaaaaaaaa"], "bbbbbbbbbb": ["aaaaaaaaaa"], "dddddddddd": [],
    }
    assert endpoints.passages_soumis([ecarte], [fusionne]) == {}


def test_la_recherche_passe_par_les_noeuds_de_l_agent(porte, monkeypatch) -> None:
    def chunk(lettre: str, score: float) -> ChunkResult:
        return ChunkResult(
            chunk_id=lettre * 10, element_id=lettre * 10, graph_node_id="", document="",
            filename="", page_no=1, label="text", distance=0.1, rerank_score=score,
        )

    async def rewrite(etat):
        assert [m.role for m in etat["chat_history"]] == ["user", "assistant"]
        return {"search_query": "question autonome"}

    monkeypatch.setattr(espace, "documents", dict)
    monkeypatch.setattr(settings, "auto_select_top_k", 1)
    monkeypatch.setattr(endpoints.graph, "node_rewrite", rewrite)
    monkeypatch.setattr(endpoints.graph, "node_retrieve", lambda etat: {
        "retrieved_chunks": [chunk("a", 1), chunk("b", 2)] if etat["search_query"] else []})
    monkeypatch.setattr(endpoints.graph, "node_rerank", lambda etat: {
        "reranked_chunks": etat["retrieved_chunks"][::-1]})
    r = porte.post("/rechercher", headers=CLE, json={
        "question": "et ?", "historique": [{"question": "q", "reponse": "r"}]}).json()
    assert r["resultats"] == [{"chunk_id": "b" * 10, "rang": 1, "score": 2.0}]
    assert r["resultats_avant_reranking"][0]["chunk_id"] == "a" * 10
