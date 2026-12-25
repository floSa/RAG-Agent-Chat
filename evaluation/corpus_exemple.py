"""Un petit corpus fictif, tiré du corpus d'exemple de RAG-Evaluation.

    evaluation/evaluation.sh corpus            17 documents, 35 questions
    evaluation/evaluation.sh corpus complet    tous les documents sauf les scans, 52 questions

Ce corpus porte sur une entreprise inventée, et ses annotations ont été
vérifiées dans son dépôt : on en prend une partie plutôt que d'en écrire un
autre. On garde les questions dont tous les documents sont dans la sélection, et
des questions sans réponse. S'exécute dans l'environnement du kit, depuis son
dossier.
"""

import json
import shutil
import sys
from pathlib import Path

from kit import contrat
from kit.config import charger_config

# PDF natifs et fiches exportées ; aucun scan, pour rester court.
DOCUMENTS = [
    "PR-1101", "PR-1102", "PR-1104-B", "PR-1104-C", "PR-1105", "PR-1106", "PR-1107", "PR-1109",
    "PR-1112", "NT-051", "NT-057", "NT-060", "NT-062", "NT-068", "OT-24109", "OT-24110",
    "OT-24111",
]  # fmt: skip
SANS_REPONSE = ["Q-047", "Q-049", "Q-050", "Q-053", "Q-054"]


def main(complet: bool = False) -> None:
    config = charger_config()
    exemple = Path("../service-evaluation-exemple").resolve()
    source = max((exemple / "resultats" / "corpus").glob("*/corpus.json")).parent
    corpus = contrat.charger_corpus(source)
    refs = [
        d["reference_source"] for d in corpus["documents"] if d["format"] != "pdf_scanne"
    ] if complet else DOCUMENTS
    gardes = set(refs)

    par_question: dict[str, set[str]] = {}
    for p in corpus["passages"]:
        par_question.setdefault(p["question_id"], set()).add(p["reference_source"])
    choisies = {q for q, ou in par_question.items() if ou <= gardes} | set(SANS_REPONSE)
    if complet:
        choisies |= {q["question_id"] for q in corpus["questions"]} - par_question.keys()
    # Une question de suite, ou une variante, suppose celle dont elle dépend.
    questions = [
        q
        for q in corpus["questions"]
        if q["question_id"] in choisies
        and all(q.get(c) in choisies | {None} for c in ("question_precedente", "variante_de"))
    ]
    ids = {q["question_id"] for q in questions}

    dossier = Path(config["chemins"]["corpus_documentaire"])
    dossier.mkdir(parents=True, exist_ok=True)
    for ref in refs:
        pdf = f"{ref}.pdf"
        shutil.copy(exemple / "corpus_annote" / "corpus_documentaire" / pdf, dossier / pdf)
    sortie = dossier.parent / "corpus.json"
    sortie.write_text(
        json.dumps(
            {
                "documents": [d for d in corpus["documents"] if d["reference_source"] in gardes],
                "questions": questions,
                "passages": [
                    {c: v for c, v in p.items() if c != "passage_id"}
                    for p in corpus["passages"]
                    if p["question_id"] in ids
                ],
                "pages_ocr": [],
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    reservees = sum(q["reservee_decision"] for q in questions)
    print(f"{sortie} : {len(refs)} documents, {len(questions)} questions, "
          f"dont {reservees} réservées.")


if __name__ == "__main__":
    main(complet="complet" in sys.argv[1:])
