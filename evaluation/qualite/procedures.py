"""Les procédures et les listes d'exigences du corpus arrivent-elles entières au modèle ?

    python -m evaluation.qualite.procedures      sans modèle de langage, moins d'une minute

Pour chacune : on part de chacun de ses passages, comme si la recherche venait de le
trouver, et on regarde si la source remise au modèle contient TOUTE la procédure. Le
découpage est relu ici depuis l'instantané, sans rien emprunter au code jugé.
"""

import re
from dataclasses import dataclass
from typing import Any

from evaluation.qualite import agent, monde

_TITRE = re.compile(r"\d+(?:\.\d+)*\.?\s")
_ETAPE = re.compile(r"[-\s]*(\d{1,2})[.)]\s")
PROCEDURE, EXIGENCES = "procédure numérotée", "liste d'exigences"


@dataclass(frozen=True)
class Unite:
    genre: str
    document: str
    titre: str
    elements: tuple[str, ...]


def unites(contenu: dict[str, Any]) -> list[Unite]:
    """Une procédure est une partie « 5. … » entière, sous-parties comprises, qui compte
    au moins trois étapes numérotées. Une liste d'exigences est l'ensemble des puces non
    numérotées d'un même titre, à partir de deux."""
    noeuds = contenu["noeuds"]
    enfants: dict[str, list[str]] = {}
    for parent, enfant, _ in sorted(contenu["aretes"]["PARENT_OF"], key=lambda a: a[2]):
        enfants.setdefault(parent, []).append(enfant)

    def texte(v: str) -> str:
        return str(noeuds[v][1].get("text") or "")

    def feuilles(v: str) -> list[str]:
        if noeuds[v][0] == "SectionHeader":
            return [f for e in enfants.get(v, []) for f in feuilles(e)]
        return [v] if noeuds[v][0] in ("Paragraph", "ListItem", "Table") else []

    trouvees = []
    for doc in (v for v in noeuds if noeuds[v][0] == "Document"):
        nom = doc.rpartition("/")[2] or doc
        for grand_titre in enfants.get(doc, []):
            for partie in enfants.get(grand_titre, []):
                lues = feuilles(partie)
                etapes = [e for e in lues if noeuds[e][0] == "ListItem" and _ETAPE.match(texte(e))]
                if _TITRE.match(texte(partie)) and len(etapes) >= 3:
                    trouvees.append(Unite(PROCEDURE, nom, texte(partie), tuple(lues)))
                    continue
                puces = [e for e in lues if noeuds[e][0] == "ListItem"]
                if len(puces) >= 2:
                    trouvees.append(Unite(EXIGENCES, nom, texte(partie), tuple(puces)))
    return trouvees


def entieres(u: Unite) -> tuple[int, int]:
    """(passages qui donnent toute l'unité, passages de l'unité)."""
    from src.agent.graph_context import reconstruct_section

    bons = 0
    for ancre in u.elements:
        lu = reconstruct_section(ancre).markdown
        bons += all(f"[src:{e}]" in lu for e in u.elements)
    return bons, len(u.elements)


def main() -> None:
    agent.ouvrir(agent.RACINE, {})
    contenu = monde.installer(figes=True)
    relevees = [(u, *entieres(u)) for u in unites(contenu)]
    for genre in (PROCEDURE, EXIGENCES):
        lot = [(u, b, n) for u, b, n in relevees if u.genre == genre]
        toujours = sum(b == n for _, b, n in lot)
        jamais = sum(b == 0 for _, b, _ in lot)
        print(f"\n{genre} : {len(lot)}. Entière depuis tous ses passages : {toujours} ; "
              f"depuis certains : {len(lot) - toujours - jamais} ; jamais : {jamais}")
        for u, b, n in lot:
            if b < n:
                print(f"  {u.document} « {u.titre} » : {b} passage(s) sur {n}")


if __name__ == "__main__":
    main()
