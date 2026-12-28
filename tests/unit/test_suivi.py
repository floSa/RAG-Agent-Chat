"""Le suivi Langfuse : éteint sans réglage, muet sur les réponses, jamais dans le chemin."""

import json
import logging
import queue
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import ClassVar

import httpx
import pytest

from src.agent import droits, suivi
from src.agent.dialecte_llm import dialecte_courant
from src.agent.settings import settings
from src.api import connexion
from tests.unit.test_flux_interactif import client  # noqa: F401 — la fixture du flux

NOAH = droits.Compte("sub-noah", frozenset({"/tous"}), "Noah Petit")
QUESTION = "Comment mesurer la dispersion ?"


@pytest.fixture
def traces(monkeypatch) -> list:
    """Le suivi allumé, pour Noah. Ce qui partirait se range ici."""
    parties: list = []

    async def verifier(_entete):
        return NOAH

    monkeypatch.setattr(settings, "langfuse_base_url", "http://langfuse.test")
    monkeypatch.setattr(settings, "oidc_issuer", "http://comptes.test")
    monkeypatch.setattr(connexion, "verifier", verifier)
    monkeypatch.setattr(droits, "documents_permis", lambda: None)  # l'affaire de test_connexion
    monkeypatch.setattr(suivi, "_deposer", parties.append)
    return parties


def attributs(etape) -> dict[str, str]:
    return {a["key"]: a["value"]["stringValue"] for a in etape["attributes"]}


def charge():
    return dialecte_courant().charge(
        [], stream=False, temperature=0, max_tokens=1, thinking=False)


def poser(client, flux=True):  # noqa: F811
    fil = client.post("/chat/start", json={"question": QUESTION}).json()["thread_id"]
    return fil, client.post("/chat/resume", json={
        "thread_id": fil, "selected_element_ids": ["abcdef0123"], "stream": flux})


@pytest.mark.parametrize("flux", [True, False])
def test_une_question_fait_une_trace_sans_reponse_ni_passage(client, traces, flux) -> None:  # noqa: F811
    fil, reponse = poser(client, flux)
    assert "se mesure" in reponse.text
    (question, *_), (suite, *_) = traces
    assert question["traceId"] == suite["traceId"] == fil.replace("-", "")
    assert suite["parentSpanId"] == question["spanId"] and "parentSpanId" not in question
    for etape in (e for t in traces for e in t):
        assert attributs(etape)["user.id"] == "sub-noah"
        assert attributs(etape)["langfuse.trace.name"] == "assistant documents"
    assert attributs(question)["langfuse.observation.input"] == QUESTION
    assert attributs(question)["langfuse.observation.metadata.personne"] == "Noah Petit"
    assert attributs(suite)["langfuse.observation.metadata.sources"] == "3. Statistical Toolbox"
    assert {"reclassement", "lecture des sections"} <= {e["name"] for t in traces for e in t}
    tout = json.dumps(traces, ensure_ascii=False)
    # La réponse, le passage soumis, son titre de section.
    assert not any(m in tout for m in ("se mesure", "contexte reconstruit", "Dispersion\""))
    assert "status" not in question and "langfuse.observation.level" not in attributs(suite)


@pytest.mark.parametrize("flux", [True, False])
def test_une_panne_se_voit_par_son_genre_jamais_par_son_texte(
    client, traces, monkeypatch, flux  # noqa: F811
) -> None:
    async def en_panne(**_):
        raise httpx.ConnectError("salaire de 3 180 euros")
        yield

    monkeypatch.setattr("src.agent.graph.generate_stream", en_panne)
    poser(client, flux)
    assert traces[1][0]["status"] == {"code": 2, "message": "ConnectError"}
    assert "3 180" not in json.dumps(traces)


def test_un_refus_ne_laisse_aucune_trace(client, traces) -> None:  # noqa: F811
    client.post("/chat/resume", json={"thread_id": "inventé", "selected_element_ids": ["a" * 10]})
    assert traces == []


def test_sans_reglage_rien_ne_part_et_la_charge_ne_change_pas(
    client, traces, monkeypatch  # noqa: F811
) -> None:
    monkeypatch.setattr(settings, "langfuse_base_url", "")
    poser(client)
    marque = droits.compte_courant.set(NOAH)
    try:
        assert "user" not in charge()
    finally:
        droits.compte_courant.reset(marque)
    assert traces == []


def test_l_appel_au_modele_porte_l_identifiant_pas_le_nom(traces) -> None:
    assert "user" not in charge()  # personne : un script, par exemple
    marque = droits.compte_courant.set(NOAH)
    try:
        assert charge()["user"] == "sub-noah"
    finally:
        droits.compte_courant.reset(marque)


@pytest.mark.parametrize("secret", [
    "eyJhbGciOi.eyJzdWIiOi.c2lnbmF0dXJl", "sk-lf-0123456789", "Bearer abcdefghij", "0a" * 16])
def test_un_secret_tape_dans_la_question_est_masque(traces, secret) -> None:
    with suivi.demande():
        suivi.question(f"Que vaut {secret} ? " + "x" * 5000)
    [[racine]] = traces
    entree = attributs(racine)["langfuse.observation.input"]
    assert secret not in entree and entree.startswith("Que vaut [masqué] ?")
    assert len(entree) == 1000


def test_les_jetons_et_le_modele_sont_notes(traces) -> None:
    with suivi.demande():
        suivi.question("q")
        with suivi.etape("modèle : réponse", "chat") as jetons:
            jetons.update(suivi.jetons_du_corps({"usage": {"prompt_tokens": 5}}))
    propres = attributs(traces[0][1])
    assert propres["langfuse.observation.model.name"] == "chat"
    assert json.loads(propres["langfuse.observation.usage_details"]) == {"input": 5}


# ─── L'envoi ───


class _Langfuse(BaseHTTPRequestHandler):
    recus: ClassVar[list] = []
    codes: ClassVar[list] = []

    def do_POST(self) -> None:
        self.recus.append((self.path, self.headers["Authorization"], json.loads(
            self.rfile.read(int(self.headers["Content-Length"])))))
        self.send_response(self.codes.pop(0) if self.codes else 200)
        self.end_headers()

    def log_message(self, *_) -> None:
        pass


def test_l_envoi_survit_a_une_erreur_de_langfuse(monkeypatch, caplog) -> None:
    serveur = HTTPServer(("127.0.0.1", 0), _Langfuse)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    monkeypatch.setattr(settings, "langfuse_base_url", f"http://127.0.0.1:{serveur.server_port}")
    monkeypatch.setattr(settings, "langfuse_secret_key", "sk-lf-tres-secret")
    monkeypatch.setattr(suivi, "_perdues", 0)
    _Langfuse.recus, _Langfuse.codes = [], [500]
    with caplog.at_level(logging.WARNING):
        for n in range(2):
            suivi._deposer([{"n": n}])
        limite = time.monotonic() + 5
        while len(_Langfuse.recus) < 2 and time.monotonic() < limite:
            time.sleep(0.01)
    serveur.shutdown()
    assert [r[2]["resourceSpans"][0]["scopeSpans"][0]["spans"] for r in _Langfuse.recus] == [
        [{"n": 0}], [{"n": 1}]]
    assert _Langfuse.recus[0][0] == "/api/public/otel/v1/traces"
    assert "HTTPStatusError 500" in caplog.text and "tres-secret" not in caplog.text


def test_langfuse_muet_ne_fait_attendre_personne(monkeypatch) -> None:
    """La file est bornée : au-delà, les traces se perdent, sans bloquer."""
    monkeypatch.setattr(suivi, "_file", queue.Queue(maxsize=2))
    monkeypatch.setattr(suivi, "_fil", threading.current_thread())  # un fil occupé ailleurs
    monkeypatch.setattr(suivi, "_perdues", 0)
    debut = time.monotonic()
    for _ in range(50):
        suivi._deposer([])
    assert time.monotonic() - debut < 0.5
    assert suivi._perdues == 48


def test_une_trace_impossible_a_ecrire_ne_casse_pas_la_reponse(client, traces, monkeypatch) -> None:  # noqa: F811
    def echouer(_demande):
        raise TypeError("trace mal formée")

    monkeypatch.setattr(suivi, "_etapes_otlp", echouer)
    _, reponse = poser(client)
    assert reponse.status_code == 200 and "se mesure" in reponse.text
    assert traces == []
