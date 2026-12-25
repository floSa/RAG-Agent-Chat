"""Ce qui vient d'un document est du texte à lire, jamais une partie du prompt.

Le prompt a sa propre ponctuation : les marqueurs `[src:ID]` qui portent les
citations, les balises `<source>` qui bornent chaque document, et les balises de
tour du modèle (`<|im_start|>…`), que le serveur d'inférence interprète même au
milieu d'un texte. Un document qui les écrit peut se faire passer pour un autre
document, sortir de son cadre ou parler à la place du système.

`neutraliser` leur retire ce pouvoir et laisse le reste lisible. Elle ne détecte
PAS les consignes cachées écrites en langue ordinaire : aucune règle ne sait les
reconnaître sans abîmer un document honnête qui en parle.
"""

import re

# Caractères sans largeur, de sens d'écriture, et « tags » Unicode : invisibles à
# l'écran, lus par le modèle. Les liants U+200C et U+200D restent : le persan et
# les emoji composés en ont besoin.
_INVISIBLES = re.compile(
    "[\u00ad\u200b\u200e\u200f\u202a-\u202e\u2060-\u2069\ufeff\U000e0000-\U000e007f]"
)

_BALISES_DE_TOUR = re.compile(
    r"<(?=\|\w+\|?>|\w+\|>|/?(?:start_of_turn|end_of_turn|think|tool_call|tool_response)>)", re.I
)
_CADRE = re.compile(r"<(?=\s*/?\s*source\b)", re.I)
_MARQUEUR = re.compile(r"\[(?=\s*(?:src|img)\s*:)", re.I)


def neutraliser_les_roles(texte: str) -> str:
    """Pour la question et la conversation : aucune balise de tour, rien d'invisible."""
    return _BALISES_DE_TOUR.sub("< ", _INVISIBLES.sub("", texte))


def neutraliser(texte: str) -> str:
    """Pour le texte d'un document, AVANT que ses vrais marqueurs soient posés."""
    return _MARQUEUR.sub("(", _CADRE.sub("< ", neutraliser_les_roles(texte)))
