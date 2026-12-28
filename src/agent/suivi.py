"""Le suivi des questions dans Langfuse, en option (`LANGFUSE_*`, vides = éteint).

Ce qui part : la question, la personne (identifiant et nom), la durée de chaque étape,
le modèle et ses jetons, le nom des documents consultés, le genre de l'erreur.

Ce qui ne part JAMAIS : la réponse, un passage, l'historique, la question réécrite (le
modèle peut y recopier l'historique), le texte d'une erreur (il peut citer une donnée).
Les fonctions ci-dessous n'acceptent donc ni réponse ni message d'erreur.

La question, elle, part telle qu'écrite : une donnée tapée par la personne y reste.
Seuls les jetons et les clés y sont masqués, et elle est coupée à `_QUESTION_MAX`.

L'envoi se fait dans un fil à part, sans nouvel essai. Langfuse lent ou arrêté : la file
se remplit, puis les traces suivantes sont perdues. Une réponse n'attend jamais.
Format : https://langfuse.com/integrations/native/opentelemetry (OTLP en JSON).
"""

import json
import logging
import queue
import re
import threading
import time
import uuid
from collections.abc import Iterable, Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

import httpx

from src.agent import droits
from src.agent.settings import settings

logger = logging.getLogger(__name__)

ASSISTANT = "assistant documents"
_QUESTION_MAX = 1000
_DELAI_S = 3.0
# Un jeton signé, une clé « sk-… », ce qui suit « Bearer », une longue suite hexadécimale.
_SECRETS = re.compile(
    r"eyJ[\w-]+\.[\w.-]+|\b[sp]k-[\w-]{8,}|\bbearer\s+\S{8,}|\b[0-9a-f]{32,}\b", re.IGNORECASE
)

_file: "queue.Queue[list[dict[str, Any]]]" = queue.Queue(maxsize=100)
_fil: threading.Thread | None = None
_verrou = threading.Lock()
_perdues = 0


class _Demande:
    """Ce qu'on retient d'une demande HTTP, le temps qu'elle dure."""

    def __init__(self) -> None:
        self.debut = time.time_ns()
        self.trace = uuid.uuid4().hex
        self.suite = False
        self.question = ""
        self.sources: list[str] = []
        self.finie = False
        self.erreur = ""
        self.etapes: list[dict[str, Any]] = []


_courante: ContextVar[_Demande | None] = ContextVar("suivi", default=None)


def actif() -> bool:
    return bool(settings.langfuse_base_url)


def utilisateur() -> str:
    """L'identifiant à donner au serveur de modèles. Vide sans suivi ou sans connexion."""
    compte = droits.compte_courant.get() if actif() else None
    return compte.sub if compte else ""


def _genre(exc: BaseException) -> str:
    """Le genre de l'erreur et son code HTTP, jamais son texte."""
    code = getattr(getattr(exc, "response", None), "status_code", None)
    return f"{type(exc).__name__} {code or ''}".strip()


# ─── Ce que le reste du code signale. Sans suivi, tout ceci ne fait rien. ─────


@contextmanager
def demande() -> Iterator[None]:
    """Entoure une demande, flux compris. Rien ne part si aucune question n'a été notée."""
    if not actif():
        yield
        return
    courante = _Demande()
    marque = _courante.set(courante)
    try:
        yield
    except Exception as exc:
        erreur(exc)
        raise
    finally:
        _courante.reset(marque)
        if courante.question:
            try:
                _deposer(_etapes_otlp(courante))
            except Exception as exc:  # une trace impossible à écrire ne casse pas la réponse
                _perdre(_genre(exc))


def question(texte: str, fil: str = "", *, suite: bool = False) -> None:
    """La question posée. `fil` relie les deux temps d'une même question, `suite` = le second."""
    if d := _courante.get():
        d.question = _SECRETS.sub("[masqué]", texte[: 5 * _QUESTION_MAX])[:_QUESTION_MAX]
        d.trace = uuid.UUID(fil).hex if fil else d.trace
        d.suite = suite


def abouti(noms: Iterable[str]) -> None:
    """La demande a été servie, avec ces documents. Les noms seulement."""
    if d := _courante.get():
        d.sources = list(dict.fromkeys(noms))
        d.finie = True


def erreur(exc: BaseException) -> None:
    if d := _courante.get():
        d.erreur = _genre(exc)


@contextmanager
def etape(nom: str, modele: str = "") -> Iterator[dict[str, int | None]]:
    """Chronomètre une étape. Un appel au modèle range ses jetons dans ce qui est rendu."""
    jetons: dict[str, int | None] = {}
    d = _courante.get()
    if d is None:
        yield jetons
        return
    debut, probleme = time.time_ns(), ""
    try:
        yield jetons
    except Exception as exc:
        probleme = _genre(exc)
        raise
    finally:
        d.etapes.append({"nom": nom, "modele": modele, "jetons": jetons, "erreur": probleme,
                         "debut": debut, "fin": time.time_ns()})


def jetons_du_corps(corps: Any) -> dict[str, int | None]:
    """Les jetons qu'annonce une réponse non diffusée."""
    usage = corps.get("usage") if isinstance(corps, dict) else None
    usage = usage if isinstance(usage, dict) else {}
    return {"input": usage.get("prompt_tokens"), "output": usage.get("completion_tokens")}


# ─── La mise en forme ─────────────────────────────────────────────────────────


def _etapes_otlp(d: _Demande) -> list[dict[str, Any]]:
    fin = time.time_ns()
    compte = droits.compte_courant.get()
    communs = {"langfuse.trace.name": ASSISTANT, "user.id": compte.sub if compte else ""}
    # La recherche porte la question ; la réponse, qui vient ensuite, se range dessous.
    premiere = d.trace[:16]
    racine = uuid.uuid4().hex[:16] if d.suite else premiere

    def otlp(
        ident: str, parent: str, nom: str, debut: int, fin: int, probleme: str,
        attributs: Mapping[str, str],
    ) -> dict[str, Any]:
        rendu: dict[str, Any] = {
            "traceId": d.trace, "spanId": ident, "name": nom, "kind": 1,
            "startTimeUnixNano": str(debut), "endTimeUnixNano": str(fin),
            "attributes": [{"key": c, "value": {"stringValue": v}}
                           for c, v in {**communs, **attributs}.items() if v],
        }
        if parent:
            rendu["parentSpanId"] = parent
        if probleme:
            rendu["status"] = {"code": 2, "message": probleme}
        return rendu

    attributs = {
        "langfuse.observation.input": d.question,
        "langfuse.observation.metadata.personne": compte.nom if compte else "",
        "langfuse.observation.metadata.sources": ", ".join(d.sources),
    }
    if not d.finie and not d.erreur:
        attributs["langfuse.observation.level"] = "WARNING"
        attributs["langfuse.observation.status_message"] = "interrompue ou refusée"
    rendus = [otlp(racine, premiere if d.suite else "", "réponse" if d.suite else "question",
                   d.debut, fin, d.erreur, attributs)]
    for e in d.etapes:
        propres = {}
        if e["modele"]:
            jetons = {c: n for c, n in e["jetons"].items() if n is not None}
            propres = {"langfuse.observation.type": "generation",
                       "langfuse.observation.model.name": e["modele"],
                       "langfuse.observation.usage_details": json.dumps(jetons)}
        rendus.append(otlp(uuid.uuid4().hex[:16], racine, e["nom"], e["debut"], e["fin"],
                           e["erreur"], propres))
    return rendus


# ─── L'envoi ──────────────────────────────────────────────────────────────────


def _deposer(etapes: list[dict[str, Any]]) -> None:
    """Range la trace dans la file et rend la main aussitôt."""
    global _fil
    try:
        _file.put_nowait(etapes)
    except queue.Full:
        _perdre("file pleine")
        return
    with _verrou:
        if _fil is None or not _fil.is_alive():
            _fil = threading.Thread(target=_expedier, name="suivi", daemon=True)
            _fil.start()


def _expedier() -> None:
    with httpx.Client(timeout=_DELAI_S, trust_env=False) as client:
        while True:
            etapes = _file.get()
            try:
                client.post(
                    f"{settings.langfuse_base_url.rstrip('/')}/api/public/otel/v1/traces",
                    auth=(settings.langfuse_public_key, settings.langfuse_secret_key),
                    headers={"x-langfuse-ingestion-version": "4"},
                    json={"resourceSpans": [{
                        "resource": {"attributes": [
                            {"key": "service.name", "value": {"stringValue": ASSISTANT}}]},
                        "scopeSpans": [{"scope": {"name": "suivi"}, "spans": etapes}],
                    }]},
                ).raise_for_status()
            except Exception as exc:  # le fil doit survivre à tout : c'est de l'observation
                _perdre(_genre(exc))


def _perdre(motif: str) -> None:
    """Au journal la première fois, puis toutes les cent."""
    global _perdues
    _perdues += 1
    if _perdues % 100 == 1:
        logger.warning("Suivi : trace perdue (%s), %d depuis le démarrage.", motif, _perdues)
