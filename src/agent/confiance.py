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


# Notre cadre, tel que `answer_with_context.j2` l'écrit et que le modèle le recopie parfois.
# `<source src="…">`, balise HTML, n'est pas la nôtre.
_CADRE_RECOPIE = re.compile(r"<source\s+numero=[^<>]*>|</source\s*>", re.I)
_CADRE_COMMENCE = re.compile(r"</?[a-z]*$|<source\s[^<>]*$|</source\s*$", re.I)
_CADRE_COUPE = re.compile(r"<source\s+numero=[^<>]*$", re.I)
_ENTETE = "Chemin :"
_ATTENTE_MAX = 120


class FiltreDuCadre:
    """Retire d'une réponse, au fil des tokens, le cadre `<source>` que le modèle recopie.

    La balise seule part, le texte autour reste : couper une réponse pour une balise
    pourrait ôter une étape. Suivie de l'en-tête « Chemin : », c'est la source elle-même
    qui est recopiée à la suite de la réponse : elle part jusqu'à sa balise fermante.
    """

    def __init__(self) -> None:
        self._reste = ""
        self._copie = False

    def lire(self, texte: str, fin: bool = False) -> str:
        """Ce qui peut partir à l'écran. Un début de balise attend la suite."""
        self._reste += texte
        sorti = ""
        while balise := _CADRE_RECOPIE.search(self._reste):
            ouvrante = not balise[0].startswith("</")
            suite = self._reste[balise.end() :]
            entete = suite.lstrip()
            if ouvrante and not fin and len(entete) < len(_ENTETE) and _ENTETE.startswith(entete):
                break
            if not self._copie:
                sorti += self._reste[: balise.start()]
            self._copie = ouvrante and entete.startswith(_ENTETE)
            self._reste = suite
        garde = balise or _CADRE_COMMENCE.search(self._reste)
        borne = garde.start() if garde else len(self._reste)
        if fin or (not balise and len(self._reste) - borne > _ATTENTE_MAX):
            borne = len(self._reste)
        if not self._copie:
            # Une réponse coupée au milieu de la balise ne la laisse pas non plus.
            sorti += _CADRE_COUPE.sub("", self._reste[:borne]) if fin else self._reste[:borne]
        self._reste = self._reste[borne:]
        return sorti


def neutraliser_les_roles(texte: str) -> str:
    """Pour la question et la conversation : aucune balise de tour, rien d'invisible."""
    return _BALISES_DE_TOUR.sub("< ", _INVISIBLES.sub("", texte))


def neutraliser(texte: str) -> str:
    """Pour le texte d'un document, AVANT que ses vrais marqueurs soient posés."""
    return _MARQUEUR.sub("(", _CADRE.sub("< ", neutraliser_les_roles(texte)))
