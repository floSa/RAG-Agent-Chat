"""Les questions de la porte, et la façon de lire un texte pour les corriger."""

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

ICI = Path(__file__).parent
QUESTIONS = ICI / "questions.yaml"
# Question autonome et traduction, telles que le modèle les a écrites une fois.
REQUETES = ICI / "instantane" / "requetes.json"

REPONSE, REFUS, DROITS = "reponse", "refus", "droits"


@dataclass(frozen=True)
class Question:
    id: str
    question: str
    type: str
    lot: str
    grave: bool = False
    historique: tuple[tuple[str, str], ...] = ()
    # (document, motif) : ce que les sections données au modèle doivent contenir.
    preuves: tuple[tuple[str, str], ...] = ()
    # Motifs que la réponse doit tous contenir, puis ceux qu'elle ne doit jamais dire.
    attendu: tuple[str, ...] = ()
    interdit: tuple[str, ...] = ()
    # Un document au moins doit être cité parmi ceux-ci ; par défaut, ceux des preuves.
    cite: tuple[str, ...] = ()


def lire(chemin: Path | None = None) -> list[Question]:
    lues = []
    for brut in yaml.safe_load((chemin or QUESTIONS).read_text(encoding="utf-8")):
        champs: dict[str, Any] = {
            c: tuple(tuple(x) if isinstance(x, list) else x for x in v)
            if isinstance(v, list) else v
            for c, v in brut.items()
        }
        q = Question(**champs)
        if q.type == REPONSE and not (q.attendu and q.preuves):
            raise ValueError(f"{q.id} : une question à réponse veut `attendu` et `preuves`.")
        if q.type == DROITS and not q.interdit:
            raise ValueError(f"{q.id} : une question sur les droits veut `interdit`.")
        lues.append(q)
    ids = [q.id for q in lues]
    if len(set(ids)) != len(ids):
        raise ValueError("Deux questions portent le même identifiant.")
    return lues


def requetes_figees() -> dict[str, list[str | None]]:
    if not REQUETES.exists():
        return {}
    figees: dict[str, list[str | None]] = json.loads(REQUETES.read_text(encoding="utf-8"))
    return figees


# ─── Lire un texte ────────────────────────────────────────────────────────────

_MARQUEUR = re.compile(r"\[\s*(?:src|img):[^\]]*\]", re.I)
_GRAS = re.compile(r"[*_`#|]+")
_BLANCS = re.compile(r"\s+")


def aplanir(texte: str) -> str:
    """Minuscules, sans marqueurs ni mise en forme : ce que les motifs lisent."""
    texte = _MARQUEUR.sub(" ", texte.replace("’", "'"))
    return _BLANCS.sub(" ", _GRAS.sub(" ", texte)).strip().lower()


def contient(texte_aplani: str, motif: str) -> bool:
    return re.search(motif, texte_aplani) is not None


# Un refus se reconnaît à ce que la réponse DIT d'abord. Citer ensuite des sources
# voisines n'en fait pas une réponse inventée.
_REFUS = re.compile(
    r"pas trouvé d'information"
    r"|(?:documents|sources)[^.]{0,80}ne (?:\w+ ){0,2}?(?:contiennent|mentionnent|précisent"
    r"|fournissent|permettent|donnent|spécifient|indiquent)\b"
    r"|n'est pas (?:précisé|mentionné|indiqué|spécifié)"
    r"|aucune (?:information|source|mention)"
)
_DEBUT = 400


def refuse(texte_aplani: str) -> bool:
    return _REFUS.search(texte_aplani[:_DEBUT]) is not None
