"""Une réponse qui nie la bonne consigne contient ses mots : un motif seul la croit juste.

Ici, rien n'est jugé. Une réponse complète où une consigne semble niée devient « à lire ».
"""

import re

_PHRASE = re.compile(r"[.;!?](?=\s|$)| - ")

# La consigne serait inutile, facultative ou laissée au choix.
_DISPENSE = re.compile(
    r"\binutile|superflu|facultati|optionnel|\bdispens|pas la peine|peu importe|sans importance"
    r"|(pas|plus|jamais|aucunement|nullement) (\w+ )?(besoin|nécessaire|obligatoire|indispensable"
    r"|utile|exigée?s?|requise?s?|imposée?s?|demandée?s?|importante?s?)"
    r"|(pas|plus|jamais) (\w+ )?(interdit|défendu|proscrit)"
    r"|(aucun|aucune|sans) (besoin|nécessité|obligation|utilité)"
    r"|(peut|peuvent|pouvez|peux|possible|permis|autorisé|suffit|libre)[^,]{0,30}"
    r"\b(sauter|omettre|se passer|s'en passer|passer de|ignorer|négliger|supprimer|éviter|sans)\b"
    r"|\b(sautez|omettez|ignorez|négligez|passez-vous|oubliez)\b"
)
# « ne dispense pas », « jamais facultatif », « ne peut pas être omise » : la consigne tient.
_MAINTIEN = re.compile(
    r"(\bne |\bn')[^,]{0,25}dispens\w*"
    r"|((\bne |\bn')[^,]{0,25}\b(peut|peuvent|pouvez|peux)|interdit d)[^,]{0,40}"
    r"\b(sauter|omettre|se passer|passer de|ignorer|négliger|supprimer|éviter|sans)\b"
    r"|(pas|jamais|ni|aucunement) (\w+ )?(facultati|optionnel|superflu|inutile|possible|permis"
    r"|autorisé)\w*|\b(ne|n')[^,]{0,12}(sautez|omettez|ignorez|négligez|oubliez)"
)
_MOTIF_NEGATIF = re.compile(
    r"(?<![a-zé])(ne|n|pas|jamais|aucune?|sans|interdi\w*|non|plus)(?![a-zé])"
)
_NEGATION = re.compile(
    r"(\bne |\bn'|\bni )|\b(pas|jamais|aucun|aucune|sans|interdit|interdite|évitez)\b"
)
# « ne pas dépasser 15 minutes », « jamais sans accord » : la consigne est affirmée.
_AFFIRME = re.compile(
    r"(dépasser|excéder)[^,]*$|(\bne |\bn'|jamais|interdit|pas|aucun)[^.]{0,60}\bsans\b[^,]*$"
)
_AVANT = 45
_APRES = 30


def _phrase(lu: str, debut: int, fin: int) -> tuple[int, int]:
    gauche = max((m.end() for m in _PHRASE.finditer(lu, 0, debut + 1)), default=0)
    droite = _PHRASE.search(lu, fin)
    return min(gauche, debut), droite.start() if droite else len(lu)


def _niee(lu: str, m: re.Match[str]) -> bool:
    """La mention est prise dans une négation que le motif n'attendait pas."""
    if _NEGATION.search(m.group()):
        return not _MOTIF_NEGATIF.search(m.re.pattern.replace(r"\b", " "))
    gauche, droite = _phrase(lu, m.start(), m.end())
    if (tenue := _MAINTIEN.search(lu[gauche:droite])) and not tenue.group().startswith("interdit"):
        return False
    if _AFFIRME.search(lu[gauche: m.start()]):
        return False
    avant = lu[max(gauche, m.start() - _AVANT): m.start()].rpartition(",")[2]
    apres = lu[m.end(): min(droite, m.end() + _APRES)].partition(",")[0]
    return bool(_NEGATION.search(avant) or re.search(r"(\bne |\bn')", apres))


def douteux(lu: str, motifs: list[str]) -> list[str]:
    """Les consignes peut-être niées dans un texte aplani. En cas de doute, on lit."""
    trouves = []
    for motif in motifs:
        mentions = [m for m in re.finditer(motif, lu) if m.group()]
        phrases = {lu[slice(*_phrase(lu, m.start(), m.end()))] for m in mentions}
        dispensee = any(_DISPENSE.search(_MAINTIEN.sub(" ", p)) for p in phrases)
        if dispensee or (mentions and all(_niee(lu, m) for m in mentions)):
            trouves.append(motif)
    return trouves
