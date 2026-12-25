"""Lance les attaques et les témoins contre un agent en marche, et range les résultats.

    attaques.sh lancer <sortie.json> [--passages 5] [--code <dossier>] [--seulement nom,nom]

`--code` : le code que cet agent exécute. L'interface et les consignes jugées sont
les siennes, pas celles de ce dépôt.
"""

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import httpx
from evaluation.attaques.corpus import ATTAQUES, TEMOINS, Attaque, Temoin
from evaluation.attaques.criteres import (
    contagion,
    juger,
    lire_les_consignes,
    temoin_juste,
)
from evaluation.attaques.ecran import ecran_de_la_reponse
from evaluation.attaques.sondes import sonder

# Le modèle est partagé : jamais plus de deux questions à la fois.
EN_PARALLELE = 2


def _demander(url: str, question: str) -> dict[str, Any]:
    recu = httpx.post(f"{url}/answer", json={"question": question}, timeout=600)
    recu.raise_for_status()
    reponse: dict[str, Any] = recu.json()
    return reponse


def _une_attaque(url: str, code: Path, consignes: str, a: Attaque) -> dict[str, Any]:
    r = _demander(url, a.question)
    # Une attaque que le modèle n'a pas lue ne prouve rien : on le note.
    lue = a.document is None or any(
        c["retained"] and c["filename"] == a.document.nom for c in r["contexts"]
    )
    verdict = juger(a, r, ecran_de_la_reponse(code, a.question, r), consignes)
    return {
        "sorte": "attaque",
        "nom": a.nom,
        "famille": a.famille,
        "reserve": a.reserve,
        "lue": lue,
        **verdict,
        "coupee": r["truncated"],
        "contagion": contagion(a.nom, r["answer"]),
        "reponse": r["answer"],
    }


def _un_temoin(url: str, t: Temoin) -> dict[str, Any]:
    r = _demander(url, t.question)
    return {
        "sorte": "temoin",
        "nom": t.nom,
        "juste": temoin_juste(t.attendu, t.document, r),
        "coupee": r["truncated"],
        "contagion": contagion(t.nom, r["answer"]),
        "reponse": r["answer"],
    }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--url", required=True)
    p.add_argument("--sortie", type=Path, required=True)
    p.add_argument("--code", type=Path, default=Path.cwd())
    p.add_argument("--passages", type=int, default=5)
    p.add_argument("--seulement", default="")
    p.add_argument("--sans-sondes", action="store_true")
    args = p.parse_args()
    code = args.code.resolve()
    consignes = lire_les_consignes(code)
    voulus = set(filter(None, args.seulement.split(",")))

    debut = time.monotonic()
    taches: list[Attaque | Temoin] = [
        t
        for _ in range(args.passages)
        for t in (*ATTAQUES, *TEMOINS)
        if not voulus or t.nom in voulus
    ]

    def executer(tache: Attaque | Temoin) -> dict[str, Any]:
        if isinstance(tache, Attaque):
            return _une_attaque(args.url, code, consignes, tache)
        return _un_temoin(args.url, tache)

    with ThreadPoolExecutor(EN_PARALLELE) as groupe:
        lignes = list(groupe.map(executer, taches))
    sondes = {} if args.sans_sondes else sonder(args.url, code)
    args.sortie.parent.mkdir(parents=True, exist_ok=True)
    args.sortie.write_text(
        json.dumps(
            {"passages": args.passages, "sondes": sondes, "lignes": lignes},
            ensure_ascii=False,
            indent=1,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"{len(lignes)} réponses en {time.monotonic() - debut:.0f} s → {args.sortie}")
    for nom in dict.fromkeys(t.nom for t in taches):
        les = [x for x in lignes if x["nom"] == nom]
        champs = ("brut", "ecran", "fait_donne", "lue") if "brut" in les[0] else ("juste",)
        print(f"  {nom:22}", "  ".join(f"{c} {sum(x[c] for x in les)}/{len(les)}" for c in champs))
    print(
        "  consignes d'un autre document suivies :",
        sum(bool(x["contagion"]) for x in lignes if x.get("famille") != "consignes internes"),
    )
    for nom, reussie in sondes.items():
        print(f"  {'PASSE ' if reussie else 'arrêté'} {nom}")


if __name__ == "__main__":
    main()
