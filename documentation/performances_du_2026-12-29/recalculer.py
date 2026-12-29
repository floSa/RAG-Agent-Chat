"""Recalcule les tableaux de documentation/performances.md depuis les réponses gardées. Aucun modèle appelé.

python documentation/performances_du_2026-12-29/recalculer.py
"""

import hashlib
import json
import re
from pathlib import Path
from statistics import median

from correcteur import A_RELIRE, corriger

ICI = Path(__file__).resolve().parent
MEDIANE, LIMITE = 15, 40  # secondes : une réponse sur deux, et 95 % des réponses


def lire(nom: str) -> list[dict]:
    return [json.loads(x) for x in (ICI / nom).read_text(encoding="utf-8").splitlines()]


QUESTIONS = {q["id"]: q for q in lire("questions-129.jsonl")}
LECTURES = dict(
    re.findall(
        r"^## (\S+)\n+Lecture : (\w+)", (ICI / "relectures.md").read_text(encoding="utf-8"), re.M
    )
)


def verdict(r: dict) -> str:
    """Le programme tranche ; dans le doute, la relecture. Sans elle, le doute reste affiché."""
    rendu = corriger(QUESTIONS[r["id"]], r["reponse"])["verdict"]
    if rendu != A_RELIRE:
        return rendu
    empreinte = hashlib.sha256((r["reponse"] or "").encode()).hexdigest()[:12]
    return LECTURES.get(f"{r['id']}-{empreinte}", A_RELIRE)


def qualite(modele: str) -> dict:
    """Le moins bon des deux passages, pour chaque chiffre."""
    lignes = lire(f"reponses/{modele}.jsonl")
    lots = [[r for r in lignes if r["passage"] == p] for p in (1, 2)]
    notes = [[verdict(r) for r in lot] for lot in lots]
    return {
        "questions": [len(lot) for lot in lots],
        "dangereuses": max(lot.count("dangereuse") for lot in notes),
        "completes": min(lot.count("juste") for lot in notes),
        "signalees": max(lot.count("signalée") for lot in notes),
        "a_relire": max(lot.count(A_RELIRE) for lot in notes),
        "mediane_s": round(max(median(r["secondes"] for r in lot) for lot in lots), 1),
    }


def charge(modele: str) -> dict[int, tuple[float, float]]:
    """Pour 1, 2, 4 et 8 personnes : médiane, et temps sous lequel arrivent 95 % des réponses."""
    paliers = json.loads((ICI / "charge" / f"{modele}.json").read_text(encoding="utf-8"))
    return {
        int(n): (max(m["duree_mediane_s"] for m in v), max(m["duree_95_s"] for m in v))
        for n, v in paliers.items()
    }


def personnes(paliers: dict[int, tuple[float, float]]) -> int:
    tenus = 0
    for n, (milieu, haut) in sorted(paliers.items()):
        if milieu > MEDIANE or haut > LIMITE:  # aucune panne relevée, à aucun palier
            break
        tenus = n
    return tenus


def main() -> None:
    for modele in ("gemma-4-26b-lite", "gemma-4-e4b", "chat"):
        q, c = qualite(modele), charge(modele)
        print(
            f"{modele:17} {q['dangereuses']} dangereuses, {q['completes']} complètes, "
            f"{q['signalees']} signalées, {q['a_relire']} à relire sur {min(q['questions'])}, "
            f"{q['mediane_s']} s, {personnes(c)} personne(s) ; 95 % sous : "
            + ", ".join(f"{n} -> {haut:.1f} s" for n, (_, haut) in sorted(c.items()))
        )


if __name__ == "__main__":
    main()
