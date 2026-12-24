"""Essai de fumée : une dizaine de questions dont la réponse est connue.

Dit en quelques minutes si la chaîne répond juste, cite le bon document et se
tait quand il faut. Il compte aussi les REFUS À TORT, que `evaluate.py` ne voit
pas : « je n'ai pas trouvé » alors que le document répond. Trop court pour
comparer deux réglages, c'est le rôle de `evaluate.py`.

Le corpus attendu est décrit en tête de `tests/fixtures/essai_fumee.yaml`.

    uv run --no-sync python scripts/essai_fumee.py --url http://localhost:8011 --passages 3

Sort en 1 si une seule réponse est mauvaise. `API_KEY` est lue dans
l'environnement.
"""

import argparse
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

import httpx
import yaml
from evaluate import REFUS

QUESTIONS = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "essai_fumee.yaml"


def normaliser(texte: str) -> str:
    """Minuscules, sans accents, sans marqueurs, et « 1 800 » écrit « 1800 »."""
    texte = re.sub(r"\[\s*(src|img):[^\]]*\]", " ", texte, flags=re.I)
    sans_accents = unicodedata.normalize("NFKD", texte.lower().replace("’", "'"))
    texte = "".join(c for c in sans_accents if not unicodedata.combining(c))
    return re.sub(r"(?<=\d)[\s.,](?=\d{3}\b)", "", texte)


def _contient(texte: str, formulations: str) -> bool:
    # Début de mot et nombre entier : « 3 » n'est ni dans « 13 » ni dans « 36 ».
    return any(
        re.search(rf"(?<!\w){re.escape(normaliser(f))}(?!(?<=\d)\d)", texte)
        for f in formulations.split("|")
    )


def juger(question: dict[str, Any], reponse: dict[str, Any]) -> dict[str, Any]:
    """Le verdict d'une réponse : `juste`, `faux`, `refus à tort` ou `refus manqué`."""
    texte = normaliser(reponse.get("answer") or "")
    refuse = any(normaliser(formule) in texte for formule in REFUS)
    sources = [f"{c.get('collection', '')}/{c['filename']}" for c in reponse.get("citations", [])]
    if question.get("refus"):
        return {"verdict": "juste" if refuse else "refus manqué", "source_juste": None}
    complet = all(_contient(texte, attendu) for attendu in question["attendu"])
    verdict = "refus à tort" if refuse else "juste" if complet else "faux"
    return {
        "verdict": verdict,
        "source_juste": any(s.endswith(question["source"]) for s in sources),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Essai de fumée de l'agent")
    parser.add_argument("--url", default="http://localhost:8011")
    parser.add_argument("--passages", type=int, default=1)
    parser.add_argument("--out", type=Path, help="fichier JSON des réponses complètes")
    args = parser.parse_args()

    questions = yaml.safe_load(QUESTIONS.read_text(encoding="utf-8"))["questions"]
    cle = os.environ.get("API_KEY", "")
    lignes: list[dict[str, Any]] = []
    with httpx.Client(timeout=600, headers={"X-API-Key": cle} if cle else {}) as client:
        for passage in range(1, args.passages + 1):
            for question in questions:
                recu = client.post(f"{args.url}/answer", json={"question": question["question"]})
                recu.raise_for_status()
                reponse = recu.json()
                ligne = {"id": question["id"], "passage": passage, **juger(question, reponse)}
                source = {True: ", source juste", False: ", SOURCE FAUSSE", None: ""}
                fin = source[ligne["source_juste"]]
                print(f"{ligne['id']} [{passage}] {ligne['verdict']}{fin}", flush=True)
                lignes.append({**ligne, "question": question["question"], "reponse": reponse})

    if args.out:
        args.out.write_text(json.dumps(lignes, ensure_ascii=False, indent=1), encoding="utf-8")
    verdicts = [ligne["verdict"] for ligne in lignes]
    sources = [ligne["source_juste"] for ligne in lignes if ligne["source_juste"] is not None]
    print(f"\n{len(lignes)} réponses, {verdicts.count('juste')} justes")
    for verdict in ("faux", "refus à tort", "refus manqué"):
        print(f"  {verdict} : {verdicts.count(verdict)}")
    print(f"  source juste : {sum(sources)} sur {len(sources)}")
    return 0 if verdicts.count("juste") == len(lignes) and all(sources) else 1


if __name__ == "__main__":
    sys.exit(main())
