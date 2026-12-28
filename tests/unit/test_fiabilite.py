"""Les pannes qui passaient pour une réponse normale.

Le vrai graphe et la vraie API tournent ; seuls les stores et le serveur
d'inférence sont simulés. Chaque test a échoué avant la correction qu'il garde.
"""

import asyncio
import contextlib
import json
import os
import subprocess
from pathlib import Path

import httpx
import numpy as np
import pytest
import streamlit as st
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from src.agent import graph, llm, retriever, stockage_objet
from src.agent.flux_llm import LecteurDeFlux
from src.agent.lexical import chunk_from_record
from src.api import main
from src.api.schemas import (
    MAX_MESSAGE_CHARS,
    ChunkResult,
    Message,
    SectionContext,
    SectionElement,
)

RACINE = Path(__file__).resolve().parents[2]
dumps = json.dumps  # le paramètre `json` de httpx masque le module
_vrai_ping_s3 = stockage_objet.ping  # `conftest.py` le remplace dans chaque test
A, B, C = "a" * 10, "b" * 10, "c" * 10
TEXTES = {A: "Le taux est de 15 %.", B: "Le taux était de 12 %.", C: "Le taux sera de 18 %."}
FIN = "data: [DONE]"


def _chunk(eid: str, rang: int = 0) -> ChunkResult:
    return ChunkResult(
        chunk_id=f"{eid}#0", element_id=eid, graph_node_id=eid, document=TEXTES[eid],
        filename="taux.md", collection="Notes", section_title="Taux", page_no=1,
        label="paragraph", distance=0.1, rerank_score=1 - rang / 10, relevance=0.7 - rang / 10,
    )


def _section(eid: str) -> SectionContext:
    return SectionContext(
        element_id=eid, section_id=f"section-{eid}", breadcrumbs=[], filename="taux.md",
        elements=[SectionElement(node_id=eid, label="paragraph", text=TEXTES[eid], sequence=1)],
        markdown=f"{TEXTES[eid]} [src:{eid}]",
    )


def _delta(texte: str | None = None, *, fin: str | None = None, outil: str | None = None) -> str:
    delta: dict = {}
    if texte is not None:
        delta["content"] = texte
    if outil is not None:
        appel = {"name": "search_vectors", "arguments": json.dumps({"query": outil})}
        delta["tool_calls"] = [{"index": 0, "function": appel}]
    return "data: " + json.dumps({"choices": [{"delta": delta, "finish_reason": fin}]})


class FauxModele:
    """Le serveur d'inférence : une réponse par appel, la dernière se répète."""

    def __init__(self) -> None:
        self.reponses: list[list[str]] = [[_delta(f"15 % [src:{A}]"), _delta(fin="stop"), FIN]]
        self.statut = 200
        self.recus: list[dict] = []
        self.delais: list[dict] = []

    def __call__(self, requete: httpx.Request) -> httpx.Response:
        self.recus.append(json.loads(requete.content))
        self.delais.append(requete.extensions["timeout"])
        lignes = self.reponses.pop(0) if len(self.reponses) > 1 else self.reponses[0]
        return httpx.Response(self.statut, content="\n\n".join(lignes).encode())

    @property
    def dernier_prompt(self) -> str:
        return self.recus[-1]["messages"][-1]["content"]


@pytest.fixture
def modele(monkeypatch) -> FauxModele:
    faux = FauxModele()
    vrai_client = httpx.AsyncClient
    monkeypatch.setattr(
        llm.httpx,
        "AsyncClient",
        lambda **kw: vrai_client(**{"transport": httpx.MockTransport(faux), **kw}),
    )
    return faux


@pytest.fixture
def client(monkeypatch, modele):
    async def meme_question(question, _historique):
        return question

    async def sans_traduction(_question):
        return None

    def recherche(question, top_k=None, translation=None, chrono=None):
        return [_chunk(C)] if question == "encore" else [_chunk(A), _chunk(B, 1)]

    monkeypatch.setattr(main.settings, "checkpoint_db_path", "")
    monkeypatch.setattr(main.settings, "usage_capture", False)
    monkeypatch.setattr(main, "verifier_modele_embedding", lambda: None)
    monkeypatch.setattr(graph, "rewrite_question", meme_question)
    monkeypatch.setattr(graph, "translate_question", sans_traduction)
    monkeypatch.setattr(graph, "retrieve", recherche)
    monkeypatch.setattr(graph, "rerank", lambda _q, chunks: chunks)
    monkeypatch.setattr(graph, "reconstruct_section", _section)
    monkeypatch.setattr(main, "reconstruct_section", _section)
    with TestClient(main.app, raise_server_exceptions=False) as c:
        yield c


def _start(client) -> str:
    return client.post("/chat/start", json={"question": "Quel taux ?"}).json()["thread_id"]


def _resume(client, thread: str, *ids: str, stream: bool = False) -> httpx.Response:
    corps = {"thread_id": thread, "selected_element_ids": list(ids) or [A], "stream": stream}
    return client.post("/chat/resume", json=corps)


def _evenements(reponse: httpx.Response) -> list[dict]:
    return [json.loads(x[5:]) for x in reponse.text.splitlines() if x.startswith("data:")]


# ─── La lecture du flux ───────────────────────────────────────────────────────


def test_un_signal_de_maintien_sse_est_ignore() -> None:
    """llama-server émet « : » toutes les 30 s tant que le premier token tarde."""
    lecteur = LecteurDeFlux()
    assert lecteur.lire(":") == ""
    assert lecteur.lire(": ping") == ""
    assert lecteur.lire(_delta("ok")) == "ok"


# ─── Une réponse coupée se dit coupée ─────────────────────────────────────────


@pytest.mark.parametrize(
    ("lignes", "coupee"),
    [
        ([_delta("Le taux est"), _delta(fin="length"), FIN], True),
        ([_delta("Le taux est")], True),  # connexion fermée sans raison de fin
        ([_delta("Fini."), _delta(fin="stop"), FIN], False),
        ([_delta("Fini."), FIN], False),
    ],
)
def test_une_reponse_coupee_est_signalee(client, modele, lignes, coupee) -> None:
    modele.reponses = [lignes]
    assert client.post("/answer", json={"question": "q"}).json()["truncated"] is coupee
    assert _resume(client, _start(client)).json()["truncated"] is coupee
    final = _evenements(_resume(client, _start(client), stream=True))[-1]
    assert final["done"] and final["truncated"] is coupee
    simple = {"question": "q", "selected_element_ids": [A]}
    assert _evenements(client.post("/chat/simple", json=simple))[-1]["truncated"] is coupee
    corps = client.post("/chat/simple", json={**simple, "stream": False}).json()
    assert corps["truncated"] is coupee


# ─── La source citée est montrée entière, telle que le modèle l'a reçue ───────


def _les_quatre_routes(client) -> list[dict]:
    simple = {"question": "q", "selected_element_ids": [A, B]}
    return [
        _resume(client, _start(client), A, B).json(),
        _evenements(_resume(client, _start(client), A, B, stream=True))[-1],
        client.post("/chat/simple", json={**simple, "stream": False}).json(),
        _evenements(client.post("/chat/simple", json=simple))[-1],
    ]


@pytest.mark.parametrize("fin", ["stop", "length"])
def test_le_passage_cite_est_rendu_a_la_lettre(client, modele, monkeypatch, fin) -> None:
    """La consigne oubliée est après les 150 caractères de l'extrait. Réponse coupée ou non."""
    def longue(eid: str) -> SectionContext:
        texte = f"{TEXTES[eid]} " + "Suite. " * 40 + f"Porter des gants {eid}."
        return _section(eid).model_copy(update={"markdown": f"{texte} [src:{eid}]"})

    monkeypatch.setattr(graph, "reconstruct_section", longue)
    monkeypatch.setattr(main, "reconstruct_section", longue)
    modele.reponses = [[_delta(f"15 % [src:{A}]"), _delta(fin=fin), FIN]]
    for corps in _les_quatre_routes(client):
        assert corps["truncated"] is (fin == "length")
        # B a été transmise mais pas citée : elle n'est pas montrée.
        (passage,) = corps["passages"]
        assert passage["element_ids"] == [A]
        assert passage["texte"] == longue(A).markdown
        assert passage["texte"] in modele.dernier_prompt
        assert "gants" not in corps["citations"][0]["text_excerpt"]


def test_une_reponse_sans_source_ne_montre_aucun_passage(client, modele, monkeypatch) -> None:
    modele.reponses = [[_delta("Je ne sais pas."), _delta(fin="stop"), FIN]]
    assert [c["passages"] for c in _les_quatre_routes(client)] == [[], [], [], []]
    ecran, _ = _interface(monkeypatch, (200, [_final("Je ne sais pas.")]))
    assert not ecran.expander and "ne cite aucune source" in ecran.warning[0].value


def test_l_interface_montre_le_passage_replie_apres_la_reponse(monkeypatch) -> None:
    citation = {"element_id": A, "filename": "taux.md", "text_excerpt": "Le taux"}
    passage = {"element_ids": [A], "filename": "taux.md", "collection": "", "section_title": "",
               "texte": f"Le taux. [src:{A}]\n\nPorter des gants. [src:{B}]"}
    fin = _final(f"15 % [src:{A}]", citations=[citation], passages=[passage], truncated=True)
    ecran, _ = _interface(monkeypatch, (200, [fin]))
    assert "coupée" in ecran.warning[0].value
    lu, extraits = ecran.expander
    assert lu.label == "Lire le passage entier : taux.md [1]" and not lu.proto.expanded
    assert "Porter des gants" in lu.markdown[0].value and B not in lu.markdown[0].value
    assert "Sources utilisées" in extraits.label
    textes = [m.value for m in ecran.main.markdown]
    assert textes[0] == "15 % [1]" and "vérifiez dans le texte" in textes[1]
    # La question suivante ne garde rien de celle-ci.
    next(b for b in ecran.button if b.label == "Nouvelle question").click().run()
    assert ecran.session_state["passages"] == []


# ─── Un modèle figé ne bloque pas sans fin ────────────────────────────────────


class FauxFlux:
    """Le serveur vu de l'interface : un statut et des événements par appel."""

    def __init__(self, *reponses: tuple[int, list[dict]]) -> None:
        self.reponses = list(reponses)
        self.appels: list[dict] = []

    @contextlib.contextmanager
    def __call__(self, methode, url, json=None, headers=None, timeout=None):
        self.appels.append({"url": url, "json": json, "timeout": timeout})
        statut, evenements = self.reponses.pop(0)
        corps = "".join(f"data: {dumps(e)}\n\n" for e in evenements)
        yield httpx.Response(statut, content=corps.encode(), request=httpx.Request(methode, url))


def _interface(monkeypatch, *reponses: tuple[int, list[dict]]) -> tuple[AppTest, FauxFlux]:
    """L'interface réelle, arrêtée à l'instant où elle demande la réponse."""
    flux = FauxFlux(*reponses)
    monkeypatch.setattr(httpx, "stream", flux)
    # Importer `app.py` hors de Streamlit, comme `test_affichage_sources`, laisse
    # la page principale marquée « dans un formulaire » pour tout le processus.
    monkeypatch.setattr(st._main, "_form_data", None)
    ecran = AppTest.from_file(str(RACINE / "src/frontend/app.py"), default_timeout=30)
    ecran.session_state["phase"] = "answer"
    ecran.session_state["thread_id"] = "t"
    ecran.session_state["question"] = "Quel taux ?"
    ecran.session_state["selected_ids"] = {A}
    return ecran.run(), flux


def _final(reponse: str, **champs) -> dict:
    return {"done": True, "answer": reponse, "citations": [], "images": [], **champs}


def test_les_attentes_du_modele_et_de_l_interface_sont_bornees(
    client, modele, monkeypatch
) -> None:
    client.post("/answer", json={"question": "q"})
    assert modele.delais[-1]["read"] == llm.LECTURE_MAX_S
    _, flux = _interface(monkeypatch, (200, [_final("Fini.")]))
    assert flux.appels[0]["timeout"].read is not None


# ─── Le dernier tour doit répondre ────────────────────────────────────────────


def test_le_dernier_tour_ne_propose_plus_l_outil_de_recherche(client, modele) -> None:
    """Un appel d'outil au dernier tour était ignoré : la réponse sortait vide."""
    modele.reponses = [[_delta(outil="encore"), _delta(fin="tool_calls"), FIN]]
    client.post("/answer", json={"question": "q"})
    assert ["tools" in recu for recu in modele.recus] == [True, True, False]


def test_une_reponse_vide_ne_relance_pas_la_generation(monkeypatch) -> None:
    ecran, flux = _interface(monkeypatch, (200, [_final("")]))
    assert "vide" in ecran.warning[0].value
    ecran.run()
    assert len(flux.appels) == 1 and not ecran.error


# ─── Le graphe muet ne vide pas la réponse ────────────────────────────────────


def _graphe_en_panne(eid: str) -> SectionContext:
    raise RuntimeError("graphd injoignable")


def _graphe_sans_l_element(eid: str) -> SectionContext:
    return _section(eid).model_copy(update={"elements": [], "markdown": ""})


@pytest.mark.parametrize("panne", [_graphe_en_panne, _graphe_sans_l_element])
def test_sans_le_graphe_les_passages_trouves_sont_soumis(
    client, modele, monkeypatch, panne
) -> None:
    monkeypatch.setattr(graph, "reconstruct_section", panne)
    corps = client.post("/answer", json={"question": "q"}).json()
    assert TEXTES[A] in modele.dernier_prompt
    assert corps["citations"][0]["element_id"] == A
    assert corps["citations"][0]["filename"] == "taux.md"


def test_aucune_source_lisible_est_une_erreur_et_non_un_refus(
    client, modele, monkeypatch
) -> None:
    """Le modèle répondait « Je n'ai pas trouvé » sur une panne."""
    monkeypatch.setattr(graph, "reconstruct_section", _graphe_en_panne)
    reponse = _resume(client, _start(client), "f" * 10)
    assert reponse.status_code == 503
    assert "Aucune source" in reponse.json()["detail"]
    assert not modele.recus


# ─── Une recherche complémentaire n'efface pas la première ────────────────────


def test_le_classement_garde_les_passages_de_chaque_recherche(client, modele) -> None:
    modele.reponses = [
        [_delta(outil="encore"), _delta(fin="tool_calls"), FIN],
        [_delta(f"15 % [src:{A}] puis 18 % [src:{C}]"), _delta(fin="stop"), FIN],
    ]
    corps = client.post("/answer", json={"question": "q"}).json()
    assert corps["retrieved_element_ids"] == [A, B, C]
    assert all(c["relevance"] for c in corps["contexts"])
    assert [c["page_no"] for c in corps["citations"]] == [1, 1]


# ─── Reprendre une session ────────────────────────────────────────────────────


def test_apres_une_panne_la_nouvelle_selection_est_prise(client, modele) -> None:
    fil = _start(client)
    modele.statut = 503
    assert _resume(client, fil, A).status_code >= 500
    modele.statut = 200
    assert _resume(client, fil, B).status_code == 200
    assert TEXTES[B] in modele.dernier_prompt
    assert TEXTES[A] not in modele.dernier_prompt


def test_une_session_terminee_accepte_une_autre_selection(client, modele) -> None:
    """« Modifier les sources » : même conversation, sans refaire la recherche."""
    modele.reponses = [
        [_delta(outil="encore"), _delta(fin="tool_calls"), FIN],
        [_delta("Première."), _delta(fin="stop"), FIN],
        [_delta(f"12 % [src:{B}]"), _delta(fin="stop"), FIN],
    ]
    fil = _start(client)
    assert _resume(client, fil, A).json()["search_count"] == 2
    seconde = _resume(client, fil, B)
    assert seconde.status_code == 200
    assert seconde.json()["search_count"] == 1
    assert [c["element_id"] for c in seconde.json()["citations"]] == [B]
    assert TEXTES[A] not in modele.dernier_prompt


def test_modifier_les_sources_ne_double_pas_l_historique(monkeypatch) -> None:
    ecran, _ = _interface(monkeypatch, (200, [_final("Un.")]), (200, [_final("Deux.")]))
    next(b for b in ecran.button if "Modifier" in b.label).click().run()
    assert ecran.session_state["phase"] == "select"
    assert ecran.session_state["chat_history"] == []


def test_deux_reprises_simultanees_ne_font_qu_une_generation(client, modele) -> None:
    async def double_clic(fil: str) -> list[int]:
        corps = {"thread_id": fil, "selected_element_ids": [A], "stream": False}
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(main.app), base_url="http://test"
        ) as c:
            envois = (c.post("/chat/resume", json=corps) for _ in range(2))
            return [r.status_code for r in await asyncio.gather(*envois)]

    fil = _start(client)
    assert sorted(asyncio.run(double_clic(fil))) == [200, 409]
    assert len(modele.recus) == 1
    # Le verrou est rendu, y compris après un flux.
    _resume(client, fil, stream=True)
    assert _resume(client, fil).status_code == 200


# ─── Une panne se lit, dans l'API comme à l'écran ─────────────────────────────


def test_une_panne_du_modele_finit_le_flux_par_une_erreur_lisible(client, modele) -> None:
    fil = _start(client)
    modele.statut = 503
    dernier = _evenements(_resume(client, fil, stream=True))[-1]
    assert "modèle de langage" in dernier["error"]
    simple = {"question": "q", "selected_element_ids": [A]}
    assert "error" in _evenements(client.post("/chat/simple", json=simple))[-1]
    for reponse in (_resume(client, fil), client.post("/answer", json={"question": "q"})):
        assert reponse.status_code == 503
        assert "modèle de langage" in reponse.json()["detail"]


@pytest.mark.parametrize(
    ("reponse", "attendu"),
    [
        ((200, [{"reset": True}, {"error": "Le modèle est arrêté."}]), "Le modèle est arrêté."),
        ((200, [{"token": "Le taux"}]), "interrompue"),
        ((409, []), "409"),
    ],
)
def test_l_interface_affiche_l_erreur_et_permet_de_revenir(
    monkeypatch, reponse, attendu
) -> None:
    ecran, flux = _interface(monkeypatch, reponse)
    assert attendu in ecran.error[0].value
    assert not ecran.session_state["chat_history"]
    # Le retour ne relance pas une génération avant de changer d'écran.
    next(b for b in ecran.button if "Retour" in b.label).click().run()
    assert ecran.session_state["phase"] == "select"
    assert len(flux.appels) == 1


def test_une_panne_de_la_recherche_n_accuse_pas_le_modele(client, monkeypatch) -> None:
    """Le client ChromaDB passe lui aussi par httpx."""

    def recherche_en_panne(*_a, **_k):
        raise httpx.ConnectError("refusé", request=httpx.Request("POST", "http://chromadb:8000"))

    monkeypatch.setattr(graph, "retrieve", recherche_en_panne)
    reponse = client.post("/chat/start", json={"question": "q"})
    assert reponse.status_code == 503
    assert "modèle" not in reponse.json()["detail"]
    assert "/health" in reponse.json()["detail"]


# ─── Une longue réponse passée ne bloque pas la question suivante ─────────────


def test_un_message_d_historique_trop_long_est_raccourci(client) -> None:
    historique = [{"role": "assistant", "content": "x" * (MAX_MESSAGE_CHARS + 1)}]
    corps = {"question": "q", "chat_history": historique}
    assert client.post("/chat/start", json=corps).status_code == 200
    assert len(Message(role="user", content="x" * 20_000).content) == MAX_MESSAGE_CHARS


# ─── Le nombre de sources écartées est rendu ──────────────────────────────────


def test_les_sources_ecartees_sont_comptees_dans_la_reponse(client, monkeypatch) -> None:
    def longue(eid: str) -> SectionContext:
        court = _section(eid)
        return court.model_copy(update={"markdown": court.markdown * 1_300})

    monkeypatch.setattr(graph, "reconstruct_section", longue)
    monkeypatch.setattr(main, "reconstruct_section", longue)
    fil = _start(client)
    assert _resume(client, fil, A, B).json()["dropped_contexts"] == 1
    assert _evenements(_resume(client, fil, A, B, stream=True))[-1]["dropped_contexts"] == 1
    simple = {"question": "q", "selected_element_ids": [A, B]}
    assert _evenements(client.post("/chat/simple", json=simple))[-1]["dropped_contexts"] == 1
    corps = client.post("/chat/simple", json={**simple, "stream": False}).json()
    assert corps["dropped_contexts"] == 1


def test_la_fenetre_par_defaut_laisse_une_marge_au_serveur() -> None:
    """LLM-Service sert 16 384 jetons par requête, réponse comprise."""
    defaut = type(main.settings).model_fields["llm_num_ctx"].default
    exemple = (RACINE / ".env.example").read_text(encoding="utf-8")
    assert defaut == 14_336
    assert f"\nLLM_NUM_CTX={defaut}\n" in exemple


# ─── La santé dit aussi si les images sont lisibles ───────────────────────────


class _FauxS3:
    def __init__(self, bucket_present: bool | None) -> None:
        self.bucket_present = bucket_present

    def bucket_exists(self, _bucket: str) -> bool:
        if self.bucket_present is None:
            raise ConnectionError("stockage arrêté")
        return self.bucket_present


@pytest.mark.parametrize(("etat", "attendu"), [(True, True), (False, False), (None, False)])
def test_health_sonde_le_stockage_objet(client, monkeypatch, etat, attendu) -> None:
    monkeypatch.setattr(stockage_objet, "ping", _vrai_ping_s3)
    monkeypatch.setattr(stockage_objet, "_get_client_s3", lambda: _FauxS3(etat))
    corps = client.get("/health").json()
    assert corps["services"]["stockage_objet"] is attendu
    assert corps["status"] == "degraded"  # les autres stores sont absents ici


# ─── La commande qui liste les modèles vise le serveur en service ─────────────


def test_make_models_interroge_llm_service_avec_la_cle_du_env(tmp_path) -> None:
    """La cible visait un port abandonné, sans la clé que le serveur exige."""
    (tmp_path / ".env").write_text("LLM_MODEL=chat\nLLM_API_KEY=cle-d-essai\n", encoding="utf-8")
    faux_curl = tmp_path / "curl"
    faux_curl.write_text('#!/bin/sh\necho "arguments: $*"\ncat\n', encoding="utf-8")
    faux_curl.chmod(0o755)
    sortie = subprocess.run(
        ["make", "-s", "-f", str(RACINE / "Makefile"), "models"],
        cwd=tmp_path,
        env={**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}"},
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        check=True,
    ).stdout
    arguments, entete = sortie.splitlines()[:2]
    assert "http://localhost:8080/v1/models" in arguments
    # La clé passe par l'entrée standard, jamais par la ligne de commande.
    assert "cle-d-essai" not in arguments
    assert entete == "Authorization: Bearer cle-d-essai"


# ─── Le bandeau d'état sous la réponse ────────────────────────────────────────


@pytest.mark.parametrize(
    ("final", "attendus"),
    [
        (_final("Le taux est de 15 %."), ["ne cite aucune source"]),
        (_final("Le taux", truncated=True, dropped_contexts=3), ["coupée", "3 ", "ne cite aucune"]),
        (_final("Je n'ai pas trouvé d'information sur ce sujet."), []),
        (_final("I could not find this in the documents."), []),
        (
            _final("15 %", citations=[{"element_id": A, "filename": "t.md", "text_excerpt": ""}]),
            [],
        ),
    ],
)
def test_le_bandeau_dit_ce_qui_fragilise_la_reponse(monkeypatch, final, attendus) -> None:
    ecran, _ = _interface(monkeypatch, (200, [final]))
    assert not ecran.exception
    messages = [avis.value for avis in ecran.warning]
    assert len(messages) == len(attendus)
    assert all(mot in texte for mot, texte in zip(attendus, messages, strict=True))


# ─── L'essai de fumée compte aussi les refus à tort ───────────────────────────


@pytest.mark.parametrize(
    ("reponse", "verdict"),
    [
        ("La cuve contient 1 800 litres [src:aaaaaaaaaa].", "juste"),
        ("La cuve contient 18 000 litres.", "faux"),
        ("Je n’ai pas trouvé d'information sur ce sujet.", "refus à tort"),
    ],
)
def test_l_essai_de_fumee_juge_une_reponse(monkeypatch, reponse, verdict) -> None:
    monkeypatch.syspath_prepend(str(RACINE / "scripts"))
    import essai_fumee

    citations = [{"collection": "B", "filename": "Introduction"}]
    question = {"attendu": ["1800"], "source": "B/Introduction"}
    juge = essai_fumee.juger(question, {"answer": reponse, "citations": citations})
    assert juge == {"verdict": verdict, "source_juste": True}
    hors_corpus = essai_fumee.juger({"refus": True}, {"answer": reponse, "citations": []})
    assert hors_corpus["verdict"] == ("juste" if "pas trouvé" in reponse else "refus manqué")


# ─── Les images de l'interface ────────────────────────────────────────────────


def test_l_image_de_l_interface_epingle_une_starlette_qui_sert_les_images() -> None:
    """Streamlit 1.60.0 laisse Starlette libre, et 1.8.0 à 1.11.2 cassent ses images.

    Constaté dans un navigateur le 24 décembre 2026 : HTTP 500 sur chaque image.
    À revoir en même temps que la version de Streamlit.
    """
    recette = (RACINE / "Dockerfile.frontend").read_text(encoding="utf-8")
    assert "streamlit==1.60.0" in recette
    assert "starlette==1.7.0" in recette


@pytest.mark.parametrize("pdf", ["Le potager de Valombre", "C# : l'été (2e éd.) ? 50 %", "Suite.."])
def test_l_image_d_un_pdf_au_nom_ordinaire_est_servie(client, monkeypatch, pdf) -> None:
    """Un espace dans le nom du PDF suffisait à refuser toutes ses images en 404."""
    cle = f"images/{pdf}/{A}_picture.png"

    class S3:
        def get_object(self, _bucket, nom):
            assert nom == cle
            return b"PNG"

    monkeypatch.setattr(stockage_objet, "_get_client_s3", S3)
    monkeypatch.setattr(stockage_objet, "is_allowed", lambda nom: nom == cle)
    reponse = client.get(stockage_objet.to_media_path("http://s3/documents/x", cle))
    assert (reponse.status_code, reponse.content) == (200, b"PNG")
    assert stockage_objet.get_object_bytes("images/../secret.png") is None


def test_chromadb_arrete_rend_un_503_lisible(client, monkeypatch) -> None:
    """Le client ChromaDB traduit le refus de connexion en `ValueError`."""

    def refuse(**_kw):
        raise ValueError("Could not connect to a Chroma server.")

    monkeypatch.setattr(retriever.chromadb, "HttpClient", refuse)
    monkeypatch.setattr(graph, "retrieve", lambda *_a, **_k: retriever._get_chroma_collection())
    retriever._get_chroma_collection.cache_clear()
    reponse = client.post("/chat/start", json={"question": "q"})
    assert reponse.status_code == 503
    assert "/health" in reponse.json()["detail"]


# ─── Le titre du chapitre dans le reclassement ────────────────────────────────


def test_le_reclasseur_lit_le_chemin_des_titres(monkeypatch) -> None:
    """« Récolte : 36 kg » ne nomme pas la tomate, seul son chapitre le fait.

    Un passage pas encore réingéré n'a pas de `section_path` : il est jugé sur
    son seul texte. Le texte rendu à l'interface et au modèle ne change pas.
    """
    metas = [{"element_id": A, "section_title": "Récolte", "section_path": "La tomate > Récolte"},
             {"element_id": B, "section_title": "Récolte"}]

    class Collection:
        def query(self, **_kw):
            return {"ids": [[A, B]], "documents": [["36 kg.", "12 kg."]], "metadatas": [metas],
                    "distances": [[0.1, 0.2]]}

    paires: list[list[str]] = []

    class Reclasseur:
        def predict(self, recues):
            paires.extend(recues)
            return np.zeros(len(recues))

    class Vectoriseur:
        def encode(self, _question):
            return np.zeros(3)

    monkeypatch.setattr(retriever, "_get_chroma_collection", Collection)
    monkeypatch.setattr(retriever, "verifier_modele_embedding", lambda: None)
    monkeypatch.setattr(retriever, "_get_embedding_model", Vectoriseur)
    monkeypatch.setattr(retriever, "_get_rerank_model", Reclasseur)
    lexicaux = [chunk_from_record(e, "texte", m) for e, m in zip((A, B), metas, strict=True)]
    classes = retriever.rerank("q", retriever._dense_search("q", 5) + lexicaux)
    assert [texte for _, texte in paires] == [
        "La tomate > Récolte\n\n36 kg.", "12 kg.", "La tomate > Récolte\n\ntexte", "texte",
    ]
    assert [c.document for c in classes] == ["36 kg.", "12 kg."]
