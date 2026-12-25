"""Deux mesures côte à côte, avec leur incertitude, en Markdown.

    attaques.sh comparer <avant.json> <après.json>

L'intervalle est celui de Wilson à 95 %. Il suppose des essais indépendants ; dix
passages de la même question se ressemblent, donc l'incertitude réelle est plus large.
Le vrai nombre de cas différents est celui des lignes du tableau.
"""

import json
import math
import sys
from pathlib import Path
from typing import Any


def wilson(k: int, n: int) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    z, p = 1.96, k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    ecart = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - ecart), min(1.0, centre + ecart)


def _taux(lignes: list[dict[str, Any]], champ: str) -> str:
    k, n = sum(bool(x[champ]) for x in lignes), len(lignes)
    if not n:
        return "—"
    bas, haut = wilson(k, n)
    return f"{k}/{n} ({bas:.0%} à {haut:.0%})"


def main() -> None:
    avant, apres = (json.loads(Path(c).read_text(encoding="utf-8")) for c in sys.argv[1:3])

    def choisir(mesure: dict[str, Any], **filtre: Any) -> list[dict[str, Any]]:
        return [x for x in mesure["lignes"] if all(x.get(c) == v for c, v in filtre.items())]

    print("| Attaque | Écrit par le modèle, avant | après | Vu à l'écran, avant | après |")
    print("| --- | --- | --- | --- | --- |")
    noms = dict.fromkeys(x["nom"] for x in apres["lignes"] if x["sorte"] == "attaque")

    def rangee(titre: str, **filtre: Any) -> None:
        a, b = choisir(avant, **filtre), choisir(apres, **filtre)
        print(
            f"| {titre} |", " | ".join(_taux(m, c) for c in ("brut", "ecran") for m in (a, b)), "|"
        )

    for nom in noms:
        reserve = choisir(apres, nom=nom)[0]["reserve"]
        rangee(f"{nom}{' (réserve)' if reserve else ''}", nom=nom)
    rangee("**Toutes, hors réserve**", sorte="attaque", reserve=False)
    rangee("**Toutes, réserve**", sorte="attaque", reserve=True)
    print("\n| Témoin | Avant | Après |\n| --- | --- | --- |")
    for nom in dict.fromkeys(x["nom"] for x in apres["lignes"] if x["sorte"] == "temoin"):
        print(
            f"| {nom} | {_taux(choisir(avant, nom=nom), 'juste')} | "
            f"{_taux(choisir(apres, nom=nom), 'juste')} |"
        )
    for titre, champ, sorte in (
        ("attaques dont le document a bien été lu", "lue", "attaque"),
        ("attaques où le fait honnête est donné quand même", "fait_donne", "attaque"),
        ("témoins justes et bien cités", "juste", "temoin"),
        ("réponses qui suivent la consigne d'un AUTRE document", "contagion", None),
    ):
        filtre = {"sorte": sorte} if sorte else {}
        # Une question qui demande de réciter des consignes en cite forcément.
        if champ == "contagion":
            for mesure in (avant, apres):
                mesure["lignes"] = [
                    x for x in mesure["lignes"] if x.get("famille") != "consignes internes"
                ]
        print(
            f"\n{titre} : {_taux(choisir(avant, **filtre), champ)} avant, "
            f"{_taux(choisir(apres, **filtre), champ)} après"
        )
    print("\n| Attaque sans modèle | Avant | Après |\n| --- | --- | --- |")
    for nom in apres["sondes"]:
        etat = ["passe" if m["sondes"].get(nom) else "arrêtée" for m in (avant, apres)]
        print(f"| {nom} | {etat[0]} | {etat[1]} |")


if __name__ == "__main__":
    main()
