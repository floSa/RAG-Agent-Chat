"""Les pannes qui passaient pour une réponse normale.

Le vrai graphe et la vraie API tournent ; seuls les stores et le serveur
d'inférence sont simulés. Chaque test a échoué avant la correction qu'il garde.
"""

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from src.agent import graph, llm
from src.agent.flux_llm import LecteurDeFlux
from src.api import main
from src.api.schemas import ChunkResult, SectionContext, SectionElement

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
        lambda **kw: vrai_client(transport=httpx.MockTransport(faux), **kw),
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
