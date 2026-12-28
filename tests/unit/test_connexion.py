"""La connexion et les droits par document, sans Keycloak ni store.

Les mêmes attaques contre de vrais services : `demo_connexion/attaques.py`.
"""

import asyncio
import time
from contextlib import nullcontext
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from src.agent import droits, graph, graph_context, retriever, stockage_objet
from src.agent.lexical import LexicalIndex
from src.agent.llm import fit_prompt
from src.agent.settings import settings
from src.api import connexion, limites, main

EMETTEUR = "http://keycloak.test/realms/essai"
CLE, AUTRE_CLE = (rsa.generate_private_key(public_exponent=65537, key_size=2048) for _ in range(2))
A, B = "a1a1a1a1a1", "b2b2b2b2b2"

DROITS = """
[documents]
"commun.pdf" = ["/tous"]
"paie.pdf" = ["/rh"]
"note.pdf" = ["/tous"]
"note.md" = ["/rh"]
"personne.pdf" = []
"""


def jeton(cle=CLE, alg="RS256", kid="k1", sans=(), **champs) -> str:
    contenu = {
        "iss": EMETTEUR, "aud": "rag-agent-api", "sub": "noah", "iat": int(time.time()),
        "exp": int(time.time()) + 60, "groups": ["/tous"], **champs,
    }
    return jwt.encode(
        {k: v for k, v in contenu.items() if k not in sans}, cle, alg, headers={"kid": kid}
    )


def porteur(**champs) -> dict[str, str]:
    return {"Authorization": f"Bearer {jeton(**champs)}"}


@pytest.fixture
def droits_poses(monkeypatch, tmp_path):
    fichier = tmp_path / "droits.toml"
    fichier.write_text(DROITS, encoding="utf-8")
    monkeypatch.setattr(settings, "oidc_issuer", EMETTEUR)
    monkeypatch.setattr(settings, "droits_fichier", str(fichier))
    return fichier


@pytest.fixture
def client(droits_poses, monkeypatch):
    cles = connexion._Cles()
    publique = jwt.algorithms.RSAAlgorithm.to_jwk(CLE.public_key(), as_dict=True)
    cles._cles = {"k1": jwt.PyJWK({**publique, "kid": "k1", "alg": "RS256"})}
    cles._lues_a = cles._essayees_a = time.monotonic()
    monkeypatch.setattr(connexion, "cles", cles)
    monkeypatch.setattr(main.settings, "checkpoint_db_path", "")
    monkeypatch.setattr(
        main, "retrieve", lambda *_a, **_k: (_ for _ in ()).throw(droits.AucunCompteError)
        if droits.compte_courant.get() is None else []
    )
    with TestClient(main.app) as ouvert:
        yield ouvert


def en_tant_que(monkeypatch, *groupes: str) -> None:
    monkeypatch.setattr(droits, "_compte", lambda: droits.Compte("x", frozenset(groupes)))


# ─── Le jeton ─────────────────────────────────────────────────────────────────


def test_un_jeton_valable_entre_et_le_compte_ne_survit_pas_a_la_demande(client) -> None:
    assert client.post("/search", json={"question": "q"}, headers=porteur()).status_code == 200

    async def demande_puis_suite() -> list[object]:
        vus: list[object] = []

        async def app(_scope, _receive, _send) -> None:
            vus.append(droits.compte_courant.get().sub)

        scope = {"type": "http", "method": "GET", "path": "/docs", "client": ("a", 1), "headers": [
            (b"host", b"localhost"), (b"authorization", porteur()["Authorization"].encode())]}
        await limites.LimitesParClient(app)(scope, None, None)
        return [*vus, droits.compte_courant.get()]

    assert asyncio.run(demande_puis_suite()) == ["noah", None]


@pytest.mark.parametrize("champs", [
    {"exp": int(time.time()) - 5}, {"aud": "autre-application"}, {"iss": "http://ailleurs"},
    {"cle": AUTRE_CLE}, {"cle": "s" * 32, "alg": "HS256"}, {"cle": None, "alg": "none"},
    {"kid": "inconnue"}, {"sub": ""}, {"sans": ("exp",)}, {"sans": ("aud",)}, {"sans": ("sub",)},
], ids=str)
def test_un_jeton_faux_est_refuse(client, champs) -> None:
    assert client.post("/search", json={"question": "q"},
                       headers=porteur(**champs)).status_code == 401


def test_toute_route_exige_un_jeton_sauf_health(client) -> None:
    for chemin in ("/docs", "/openapi.json", f"/context/{A}", "/media/x.png", "/nexiste/pas"):
        assert client.get(chemin).status_code == 401, chemin
    assert client.get("/health").status_code == 200


def test_sans_connexion_rien_ne_change(monkeypatch) -> None:
    monkeypatch.setattr(main, "retrieve", lambda *_a, **_k: [])
    assert TestClient(main.app).post("/search", json={"question": "q"}).status_code == 200
    assert droits.documents_permis() is None
    assert droits.proprietaire() == ""


def test_reindex_garde_la_cle_d_api_et_ferme_sans_elle(client, monkeypatch) -> None:
    monkeypatch.setattr(main, "rebuild_lexical_index", lambda: 0)
    monkeypatch.setattr(main, "lexical_stale", lambda: False)
    assert client.post("/reindex", headers=porteur()).status_code == 403
    monkeypatch.setattr(settings, "api_key", "cle")
    assert client.post("/reindex", headers=porteur()).status_code == 401
    assert client.post("/reindex", headers={"X-API-Key": "cle"}).status_code == 200


def test_une_cle_inventee_ne_fait_pas_appeler_keycloak_a_chaque_fois(monkeypatch) -> None:
    cles, appels = connexion._Cles(), []

    async def lire() -> None:
        appels.append(1)
        cles._lues_a = time.monotonic()

    monkeypatch.setattr(cles, "_lire", lire)

    async def insister() -> None:
        for _ in range(20):
            with pytest.raises(jwt.InvalidKeyError):
                await cles.trouver("inventee")

    asyncio.run(insister())
    assert len(appels) == 1


def test_keycloak_muet_et_cles_perimees_ferment_l_api(client, monkeypatch) -> None:
    async def muet() -> None: ...

    monkeypatch.setattr(connexion.cles, "_lire", muet)
    monkeypatch.setattr(connexion.cles, "_lues_a", time.monotonic() - 301)
    assert client.post("/search", json={"question": "q"}, headers=porteur()).status_code == 503


def test_le_debit_se_compte_par_compte(client, monkeypatch) -> None:
    monkeypatch.setattr(settings, "rate_limit_requests", 2)
    codes = [client.post("/search", json={"question": "q"}, headers=porteur(sub=qui)).status_code
             for qui in ("debit-a", "debit-a", "debit-a", "debit-b")]
    assert codes == [200, 200, 429, 200]


# ─── Le fichier des droits ────────────────────────────────────────────────────


def test_les_droits_viennent_des_groupes(droits_poses, monkeypatch) -> None:
    en_tant_que(monkeypatch, "/tous")
    assert droits.documents_permis() == {"commun.pdf"}
    # « note.pdf » et « note.md » partagent leurs nœuds : il faut le droit sur les deux.
    en_tant_que(monkeypatch, "/tous", "/rh")
    assert droits.documents_permis() == {"commun.pdf", "paie.pdf"}
    en_tant_que(monkeypatch)
    assert droits.documents_permis() == frozenset()


def test_un_droit_retire_compte_a_la_lecture_suivante(droits_poses, monkeypatch) -> None:
    en_tant_que(monkeypatch, "/rh")
    assert droits.permis("paie.pdf")
    droits_poses.write_text('[documents]\n"commun.pdf" = ["/tous"]\n', encoding="utf-8")
    assert not droits.permis("paie.pdf")


def test_lire_sans_compte_est_une_erreur_pas_une_ouverture(droits_poses) -> None:
    with pytest.raises(droits.AucunCompteError):
        droits.documents_permis()


@pytest.mark.parametrize("contenu", [
    "", "[documents", '[documents]\n"a.pdf" = "/tous"\n', '[documents]\n"" = ["/tous"]\n', None])
def test_un_fichier_illisible_ferme_tout(client, droits_poses, monkeypatch, contenu) -> None:
    droits_poses.unlink() if contenu is None else droits_poses.write_text(contenu)
    monkeypatch.setattr(main, "retrieve", lambda *_a, **_k: droits.documents_permis())
    assert client.post("/search", json={"question": "q"}, headers=porteur()).status_code == 503


# ─── Les lecteurs ─────────────────────────────────────────────────────────────


def test_les_recherches_filtrent_dans_chromadb(droits_poses, monkeypatch) -> None:
    demandes = []

    class Collection:
        def count(self) -> int:
            return 3

        def query(self, **demande):
            demandes.append(demande["where"])
            return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}

        def get(self, **demande):
            demandes.append(demande["where"])
            return {"ids": [], "documents": [], "metadatas": []}

    index = LexicalIndex()
    index.build(["1", "2", "3"], ["prime annuelle", "vélo", "pneu"],
                ["commun.pdf", "paie.pdf", "paie.pdf"])
    monkeypatch.setattr(retriever, "_get_chroma_collection", Collection)
    monkeypatch.setattr(retriever, "verifier_modele_embedding", lambda: None)
    monkeypatch.setattr(retriever, "_get_embedding_model", lambda: SimpleNamespace(
        encode=lambda *_a, **_k: SimpleNamespace(tolist=lambda: [[0.0]])))
    monkeypatch.setattr(retriever, "_lexical_index", index)
    monkeypatch.setattr(retriever, "borne_des_etages_torch", nullcontext)
    en_tant_que(monkeypatch, "/tous")

    filtre = {"source_path": {"$in": ["commun.pdf"]}}
    retriever._dense_search("prime", 5)
    retriever._lexical_search("prime annuelle", 5)
    retriever.full_texts([A])
    assert demandes == [filtre, filtre, {"$and": [{"element_id": {"$in": [A]}}, filtre]}]

    # Aucun droit : aucune requête, ChromaDB refusant de toute façon une liste vide.
    en_tant_que(monkeypatch)
    assert retriever._dense_search("prime", 5) == []
    assert retriever._lexical_search("prime annuelle", 5) == []
    assert retriever.full_texts([A]) == {}
    assert len(demandes) == 3


def test_les_documents_interdits_ne_prennent_pas_la_place_des_autres() -> None:
    index = LexicalIndex()
    index.build(list("123456"), ["prime prime", "prime", "vélo", "pneu", "cadre", "selle"],
                ["paie.pdf"] + ["commun.pdf"] * 5)
    assert [c for c, _ in index.search("prime", 1)] == ["1"]
    assert [c for c, _ in index.search("prime", 1, frozenset({"commun.pdf"}))] == ["2"]


def _ascendance(source: str) -> graph_context._Ancestry:
    return graph_context._Ancestry(
        **{c: "" for c in graph_context._Ancestry._fields} | {"source_path": source})


def test_un_passage_interdit_repond_comme_un_passage_absent(client, monkeypatch) -> None:
    # Le contenu n'est pas lu : le faux graphe ne sait répondre qu'à la remontée.
    monkeypatch.setattr(graph_context, "_climb_to_section",
                        lambda eid: _ascendance("paie.pdf" if eid == A else ""))
    interdit, absent = (client.get(f"/context/{e}", headers=porteur()) for e in (A, B))
    assert interdit.status_code == absent.status_code == 404
    assert interdit.text == absent.text


def test_une_image_partagee_demande_le_droit_sur_tous_ses_documents(
    droits_poses, monkeypatch
) -> None:
    monkeypatch.setattr(stockage_objet, "_porteurs", {"i.png": {A, B}, "j.png": {A}})
    monkeypatch.setattr(graph_context, "elements_par_objet", dict)
    monkeypatch.setattr(graph_context, "_climb_to_section",
                        lambda eid: _ascendance("commun.pdf" if eid == A else "paie.pdf"))
    en_tant_que(monkeypatch, "/tous")
    assert stockage_objet.objet_permis("j.png")
    assert not stockage_objet.objet_permis("i.png")
    assert not stockage_objet.objet_permis("inconnue.png")


# ─── Les conversations ────────────────────────────────────────────────────────


def test_la_session_d_un_autre_repond_comme_une_session_absente(client, monkeypatch) -> None:
    async def etat(config):
        fil = config["configurable"]["thread_id"]
        return SimpleNamespace(values={"proprietaire": "camille"} if fil == "volee" else {})

    monkeypatch.setattr(main, "interactive_graph", lambda: SimpleNamespace(aget_state=etat))
    # En cours de réponse : le dire à Noah confirmerait que la session existe.
    monkeypatch.setattr(main, "_reprises_en_cours", {"volee"})
    volee, absente = (client.post("/chat/resume", headers=porteur(), json={
        "thread_id": fil, "selected_element_ids": [A]}) for fil in ("volee", "absente"))
    assert volee.status_code == absente.status_code == 404
    assert volee.text == absente.text


def test_un_passage_interdit_n_est_jamais_envoye(client, monkeypatch) -> None:
    """Le vrai contrôle des droits tourne ; seul le contenu du graphe est faux."""
    textes = {A: "Salaires confidentiels.", B: "Consigne commune."}
    monkeypatch.setattr(graph_context, "_climb_to_section", lambda eid: _ascendance(
        "paie.pdf" if eid == A else "commun.pdf")._replace(section_id=eid, breadcrumbs=[]))
    monkeypatch.setattr(graph_context, "_procedure_entiere", lambda *_a: None)
    monkeypatch.setattr(graph_context, "_get_node_properties", lambda _s: {"tag": "SectionHeader"})
    monkeypatch.setattr(graph_context, "_get_children", lambda eid: [
        {"child_id": eid, "label": "paragraph", "text": textes[eid], "seq": 0}])
    monkeypatch.setattr(graph_context, "_attach_captions", lambda _e: None)
    monkeypatch.setattr(graph_context, "_neighbour_elements", lambda *_a: ([], ""))
    monkeypatch.setattr(main, "verifier_modele_embedding", lambda: None)
    monkeypatch.setattr(main.settings, "usage_capture", False)

    async def generation(question, contexts, chat_history=None, on_fit=None, **_k):
        on_fit(fit_prompt(question, contexts, chat_history))
        yield f"Selon [src:{A}] et [src:{B}]."

    async def rien(question, *_a):
        return question

    monkeypatch.setattr(graph, "generate_stream", generation)
    monkeypatch.setattr(main, "generate_stream", generation)
    monkeypatch.setattr(graph, "rewrite_question", rien)
    monkeypatch.setattr(graph, "translate_question", rien)
    monkeypatch.setattr(graph, "retrieve", lambda *_a, **_k: [])
    monkeypatch.setattr(graph, "rerank", lambda _q, chunks: chunks)

    def demander(route: str, **qui) -> str:
        fil = client.post("/chat/start", headers=porteur(**qui), json={"question": "q"}).json()
        return client.post(route, headers=porteur(**qui), json={
            "question": "q", "thread_id": fil["thread_id"], "selected_element_ids": [A, B]}).text

    for route in ("/chat/resume", "/chat/simple"):
        noah = demander(route)
        assert '"passages": [{' in noah and textes[B] in noah
        assert textes[A] not in noah
        assert textes[A] in demander(route, sub="camille", groups=["/tous", "/rh"])


def test_l_evaluation_refuse_le_mode_connecte(droits_poses, monkeypatch) -> None:
    monkeypatch.setenv("EVALUATION_ENDPOINTS", "true")
    from src.evaluation import __main__ as porte

    with pytest.raises(SystemExit, match="OIDC_ISSUER"):
        porte.application()
