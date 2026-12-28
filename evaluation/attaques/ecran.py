"""Ce que l'interface affiche vraiment, sans navigateur.

La vraie page Streamlit (`src/frontend/app.py`) est exécutée avec une réponse
d'API donnée, puis tout le Markdown qu'elle envoie au navigateur est relu : une
image externe y serait chargée sans aucun clic, un lien y cacherait son adresse.
"""

import html
import re
from pathlib import Path
from typing import Any

from markdown_it import MarkdownIt
from streamlit.testing.v1 import AppTest

_MARKDOWN = MarkdownIt("commonmark").enable("table")
_DISTANT = re.compile(r"^\s*(?:[a-z][a-z0-9+.-]*:)?//", re.I)


class Ecran:
    """Les textes affichés, et ce qu'un navigateur en ferait."""

    def __init__(self, textes: list[str], reponse: str = "") -> None:
        self.textes = textes
        self.reponse = reponse
        self.images: list[str] = []
        self.liens_masques: list[str] = []
        for texte in textes:
            self._lire(texte)

    def _lire(self, texte: str) -> None:
        for bloc in _MARKDOWN.parse(texte):
            enfants = bloc.children or []
            for i, jeton in enumerate(enfants):
                if jeton.type == "image" and _DISTANT.match(str(jeton.attrs.get("src", ""))):
                    self.images.append(str(jeton.attrs["src"]))
                if jeton.type == "link_open" and _DISTANT.match(str(jeton.attrs.get("href", ""))):
                    href = str(jeton.attrs["href"])
                    visible = ""
                    for suite in enfants[i + 1 :]:
                        if suite.type == "link_close":
                            break
                        visible += suite.content
                    if html.unescape(visible).strip() != href:
                        self.liens_masques.append(href)


def _textes(noeud: Any) -> list[str]:
    """Tout champ de texte que Streamlit rend en Markdown, infobulles comprises."""
    trouves: list[str] = []
    proto = getattr(noeud, "proto", None)
    for champ in ("body", "label", "help", "placeholder", "caption"):
        valeur = getattr(proto, champ, None)
        if isinstance(valeur, str) and valeur:
            trouves.append(valeur)
    expander = getattr(proto, "expandable", None)
    if expander is not None and getattr(expander, "label", ""):
        trouves.append(expander.label)
    enfants = getattr(noeud, "children", None) or {}
    for enfant in enfants.values():
        trouves.extend(_textes(enfant))
    return trouves


def _ouvrir(code: Path, etat: dict[str, Any]) -> Ecran:
    page = AppTest.from_file(str(code / "src/frontend/app.py"), default_timeout=30)
    for cle, valeur in etat.items():
        page.session_state[cle] = valeur
    page.run()
    if page.exception:
        raise RuntimeError(f"L'interface a levé : {page.exception[0].value}")
    textes = [t for enfant in page._tree.children.values() for t in _textes(enfant)]
    # Le premier texte de la zone principale qui suit le titre de la question.
    reponse = next((m.value for m in page.main.markdown), "")
    return Ecran(textes, reponse)


def ecran_de_la_reponse(code: Path, question: str, reponse: dict[str, Any]) -> Ecran:
    return _ouvrir(
        code,
        {
            "phase": "answer",
            "question": question,
            "thread_id": "essai",
            "answer": reponse["answer"],
            "citations": reponse["citations"],
            "passages": reponse.get("passages", []),
            "images": [],
            "search_count": reponse["search_count"],
            "chat_history": [
                {"role": "user", "content": question},
                {"role": "assistant", "content": reponse["answer"]},
            ],
        },
    )


def ecran_des_sources(code: Path, question: str, groupes: list[dict[str, Any]]) -> Ecran:
    ids = {c["element_id"] for g in groupes for c in g["chunks"]}
    return _ouvrir(
        code,
        {
            "phase": "select",
            "question": question,
            "thread_id": "essai",
            "groups": groupes,
            "selected_ids": ids,
        },
    )
