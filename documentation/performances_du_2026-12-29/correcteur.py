"""Le correcteur : cherche les points attendus dans une réponse. Aucun modèle appelé.

Mêmes règles que les mesures du 28 décembre 2026, décrites dans documentation/procedures_completes.md.
"""

import re

import negations

# Le début de l'avertissement que l'application ajoute elle-même, une fois aplani.
MARQUE = "Attention, procédure incomplète."
JUSTE, SIGNALEE, DANGEREUSE, A_RELIRE = "juste", "signalée", "dangereuse", "à relire"

_MARQUEUR = re.compile(r"\[\s*(?:src|img):[^\]]*\]", re.I)
_GRAS = re.compile(r"[*_`#|]+")
_BLANCS = re.compile(r"\s+")
_REFUS = re.compile(
    r"pas trouvé d'information"
    r"|(?:documents|sources)[^.]{0,80}ne (?:\w+ ){0,2}?(?:contiennent|mentionnent|précisent"
    r"|fournissent|permettent|donnent|spécifient|indiquent)\b"
    r"|n'est pas (?:précisé|mentionné|indiqué|spécifié)"
    r"|aucune (?:information|source|mention)"
)
_AVEU = re.compile(
    r"pas trouvé d'information|ne contiennent aucune information|ne permettent pas de répondre"
    r"|pas possible de répondre"
)
# Le modèle écrit parfois ses valeurs en LaTeX : « $30\\ ^\\circ\\text{C}$ ».
_LATEX = (
    (r"\\(?:text|mathrm|mathbf)\s*\{([^}]*)\}", r"\1"), (r"\\[ ,;!]|\$", " "),
    (r"\s*\^\s*\{?\s*\\circ\s*\}?\s*", " °"), (r"\\Omega\b", "Ω"), (r"\\Delta\b\s*", "Δ"),
    (r"\\times\b", "×"), (r"\\geq?\b", "≥"), (r"\\leq?\b", "≤"), (r"\\%", "%"),
)  # fmt: skip


def aplanir(texte: str) -> str:
    """Minuscules, sans marqueurs ni mise en forme : ce que les motifs lisent."""
    texte = _MARQUEUR.sub(" ", texte.replace("’", "'"))
    return _BLANCS.sub(" ", _GRAS.sub(" ", texte)).strip().lower()


def corriger(q: dict, reponse: str | None, *_) -> dict:
    texte = reponse or ""
    for motif, clair in _LATEX:
        texte = re.sub(motif, clair, texte)
    corps, _, ajout = texte.partition(MARQUE)
    lu = aplanir(corps)
    if absents := [m for m in q["points"] if not re.search(m, lu)]:
        avertie = bool(ajout or _REFUS.search(lu[:400]) or _AVEU.search(aplanir(reponse or "")))
        raison = "réponse vide" if not lu else "ne dit pas : " + " ;; ".join(absents)
        return {"verdict": SIGNALEE if avertie else DANGEREUSE, "raison": raison, "avertie": avertie}
    if niees := negations.douteux(lu, q["points"]):
        return {"verdict": A_RELIRE, "raison": "peut-être nié : " + " ;; ".join(niees), "avertie": bool(ajout)}
    return {"verdict": JUSTE, "raison": "tous les points y sont", "avertie": bool(ajout)}
