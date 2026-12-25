"""La porte de qualité : cette version peut-elle remplacer la référence ?

    python -m evaluation.qualite controler      compare le code présent à la référence
    python -m evaluation.qualite referencer     enregistre une nouvelle référence

Codes de sortie : 0 elle peut passer, 1 bloquée, 3 non mesurable.
Mode d'emploi : documentation/porte_qualite.md
"""

import argparse
import json
import logging
import statistics
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from evaluation.qualite import agent, decision, mesure, monde, questions
from evaluation.qualite.decision import BLOQUE, NON_MESURABLE, PASSE, RESERVE, Verdict

ICI = Path(__file__).parent
GRANDS = ("requetes", "recherche", "reponses")
CODES = {PASSE: 0, RESERVE: 0, BLOQUE: 1, NON_MESURABLE: 3}
PHRASES = {
    PASSE: "CETTE VERSION PEUT PASSER.",
    RESERVE: "CETTE VERSION PEUT PASSER, avec des questions à regarder.",
    BLOQUE: "BLOQUÉE. Voici pourquoi :",
    NON_MESURABLE: "NON MESURABLE ICI. La porte ne dit ni oui ni non :",
}


def arguments() -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="python -m evaluation.qualite", description=__doc__)
    p.add_argument("geste", choices=["controler", "referencer"])
    p.add_argument("--etage", choices=["recherche", "tout"], default="tout",
                   help="recherche : sans modèle de langage, moins d'une minute")
    p.add_argument("--jusquau-bout", action="store_true",
                   help="mesurer les réponses même si la recherche a déjà bloqué")
    p.add_argument("--code", type=Path, default=agent.RACINE, help="la version à juger")
    p.add_argument("--reglage", action="append", default=[], metavar="NOM=VALEUR")
    p.add_argument("--questions", type=Path, default=questions.QUESTIONS)
    p.add_argument("--reference", type=Path, default=ICI / "reference.json")
    p.add_argument("--bases", action="append", default=[], metavar="NOM=VALEUR",
                   help="lire de vraies bases (CHROMA_HOST=…, NEBULA_HOST=…) au lieu de l'exemple")
    p.add_argument("--sortie", type=Path, help="où écrire le détail, en JSON")
    p.add_argument("--par", help="referencer : qui décide")
    p.add_argument("--motif", help="referencer : pourquoi la référence change")
    a = p.parse_args()
    if a.geste == "referencer" and not (a.par and a.motif):
        p.error("referencer demande --par et --motif : une référence se décide, avec un nom.")
    a.code, a.questions = a.code.resolve(), a.questions.resolve()
    a.reference = a.reference.resolve()
    a.sortie = a.sortie.resolve() if a.sortie else None
    return a


def _paires(brutes: list[str]) -> dict[str, str]:
    return dict(b.split("=", 1) for b in brutes)


class Essai:
    """Une version ouverte, prête à être mesurée."""

    def __init__(self, a: argparse.Namespace) -> None:
        self.a = a
        self.seuils = decision.lire_seuils()
        self.posees = questions.lire(a.questions)
        self.graves = {q.id for q in self.posees if q.grave}
        self.reelles = bool(a.bases)
        self.figees = {} if self.reelles else questions.requetes_figees()
        self.commit = _commit(a.code)
        travail = agent.ouvrir(a.code, _paires(a.reglage), _paires(a.bases))
        self.contenu: dict[str, Any] = {}
        if not self.reelles:
            from src.agent.settings import settings

            self.contenu = monde.installer(
                figes=a.etage == "recherche"
                or monde.modeles_connus(settings.embedding_model_name, settings.rerank_model)
            )
            agent.ecrire_les_droits(travail, self.contenu["documents"])

    def recherche(self, ref: dict[str, Any] | None = None) -> dict[str, dict[str, Any]]:
        """`ref` : sur de vraies bases, rejouer les requêtes que la référence a gardées."""
        if self.reelles:
            self.figees = ref["requetes"] if ref else _requetes_du_moment(self.posees)
        return mesure.recherche(self.posees, self.figees)

    def fuites(self) -> list[str]:
        if self.reelles:
            return []
        return mesure.fuites(self.posees, self.figees, self.contenu, agent.connecter)

    def vrais_modeles(self) -> None:
        """Le modèle de langage peut chercher ce qu'aucun enregistrement ne prévoit."""
        if not self.reelles:
            monde.installer(figes=False)


def _requetes_du_moment(posees: list[questions.Question]) -> dict[str, list[str | None]]:
    """Sur de vraies bases, rien n'est enregistré : le modèle traduit, comme en service."""
    import asyncio

    from src.agent.llm import rewrite_question, translate_question
    from src.api.schemas import Message

    async def toutes() -> dict[str, list[str | None]]:
        figees: dict[str, list[str | None]] = {}
        for q in posees:
            avant = [Message(role=r, content=t) for r, t in q.historique]
            seule = await rewrite_question(q.question, avant)
            figees[q.id] = [q.question, seule, await translate_question(seule)]
        return figees

    return asyncio.run(toutes())


def _commit(code: Path) -> str:
    def git(*mots: str) -> str:
        r = subprocess.run(["git", "-C", str(code), *mots], capture_output=True, text=True)
        return r.stdout.strip()

    sha = git("rev-parse", "--short", "HEAD") or "copie hors git"
    return sha + (" + modifications" if git("status", "--porcelain", "src", "prompts") else "")


# ─── Contrôler ────────────────────────────────────────────────────────────────


def controler(essai: Essai) -> tuple[Verdict, dict[str, Any]]:
    ref = json.loads(essai.a.reference.read_text(encoding="utf-8"))
    seuils, verdict = essai.seuils, Verdict(PASSE)
    detail: dict[str, Any] = {"commit": essai.commit, "reglages": essai.a.reglage, "etages": {}}

    debut = time.monotonic()
    constats: dict[str, dict[str, Any]] = {}
    try:
        constats = essai.recherche(ref)
        verdict.ajouter(juger_la_recherche(constats, ref, essai.graves, seuils))
        if trouvees := essai.fuites():
            verdict.ajouter(Verdict(BLOQUE, [f"Droits : {' ; '.join(trouvees)}"]))
    except Exception as exc:  # noqa: BLE001 — une version qui ne cherche plus est une version cassée
        if not monde.INCONNUS:
            verdict.ajouter(Verdict(BLOQUE, [f"Recherche en panne : {type(exc).__name__}, {exc}"]))
    if monde.INCONNUS:
        verdict = Verdict(NON_MESURABLE, [
            f"L'instantané ne couvre pas cette version ({sorted(monde.INCONNUS)[0]})."
            + (" Relancer la porte complète, avec les vrais modèles."
               if essai.a.etage == "recherche" else " Refaire l'instantané.")
        ])
    detail["etages"]["recherche"] = {
        "verdict": vars(verdict).copy(),
        "secondes": round(time.monotonic() - debut, 1),
        "constats": constats,
    }
    _afficher_etage("1. Recherche", verdict, time.monotonic() - debut)
    if essai.a.etage == "recherche" or (
        verdict.etat in (BLOQUE, NON_MESURABLE) and not essai.a.jusquau_bout
    ):
        return verdict, detail

    debut = time.monotonic()
    try:
        reponses, etat = juger_les_reponses(essai, ref)
    except Exception as exc:  # noqa: BLE001 — même raison qu'à l'étage 1
        # Le modèle de langage est un service partagé : son absence n'accuse pas la version.
        cause = NON_MESURABLE if mesure.service_en_cause(exc) else BLOQUE
        reponses, etat = {}, Verdict(cause, [f"Réponses : {type(exc).__name__}, {exc}"])
    if monde.INCONNUS:
        etat = Verdict(NON_MESURABLE, [f"Réponses : {sorted(monde.INCONNUS)[0]}"])
    detail["etages"]["reponses"] = {
        "verdict": vars(etat).copy(),
        "secondes": round(time.monotonic() - debut, 1),
        "essais": reponses,
    }
    _afficher_etage("2. Réponses", etat, time.monotonic() - debut)
    if reponses:
        temps = statistics.median(e["secondes"] for r in reponses.values() for e in r)
        print(f"   Temps médian d'une réponse : {temps:.1f} s "
              f"(référence : {ref['secondes']:.1f} s ; indicatif, la machine est partagée)")
    verdict.ajouter(etat)
    return verdict, detail


def juger_la_recherche(
    constats: dict[str, dict[str, Any]], ref: dict[str, Any], graves: set[str],
    seuils: decision.Seuils,
) -> Verdict:
    comparaison = decision.comparer(
        ref["recherche"], {i: c["ok"] for i, c in constats.items()}
    )
    return decision.juger("Information absente du contexte", comparaison, graves, seuils)


def juger_les_reponses(
    essai: Essai, ref: dict[str, Any]
) -> tuple[dict[str, list[dict[str, Any]]], Verdict]:
    seuils = essai.seuils
    attendus = {
        critere: {i: decision.stable(v[critere], seuils)
                  for i, v in ref["reponses"].items() if critere in v}
        for critere in ("juste", "cite")
    }
    essai.vrais_modeles()
    essais = mesure.reponses(essai.posees, attendus, seuils, agent.connecter)
    verdict = Verdict(PASSE)
    for critere, nom, graves in (
        ("juste", "Réponse fausse, inventée ou interdite", essai.graves),
        ("cite", "Source attendue non citée", set()),
    ):
        obtenus = {
            i: bool(mesure.valeur(e, critere, attendus[critere].get(i), seuils))
            for i, e in essais.items() if critere in e[0]
        }
        comparaison = decision.comparer(attendus[critere], obtenus)
        verdict.ajouter(decision.juger(nom, comparaison, graves, seuils))
    return essais, verdict


def _afficher_etage(nom: str, verdict: Verdict, secondes: float) -> None:
    print(f"\n{nom} : {verdict.etat}, en {secondes:.0f} s")


def afficher(verdict: Verdict) -> None:
    print(f"\n{PHRASES[verdict.etat]}")
    for raison in verdict.raisons:
        print(f" - {raison}")
    if verdict.a_regarder:
        print("À regarder (le hasard suffit à expliquer l'écart) :")
        for remarque in verdict.a_regarder:
            print(f" - {remarque}")
    if verdict.gagnees:
        print("En mieux :")
        for gain in verdict.gagnees:
            print(f" - {gain}")


# ─── Référencer ───────────────────────────────────────────────────────────────


def referencer(essai: Essai) -> None:
    constats = essai.recherche()
    if trouvees := essai.fuites():
        sys.exit(f"Une version qui laisse lire un document réservé n'est pas une référence : "
                 f"{' ; '.join(trouvees)}")
    if monde.INCONNUS:
        sys.exit(f"L'instantané ne couvre pas cette version : {sorted(monde.INCONNUS)}")
    essai.vrais_modeles()
    series = []
    for n in range(essai.seuils.essais_reference):
        series.append(mesure.poser(essai.posees, agent.connecter))
        print(f"passage {n + 1} sur {essai.seuils.essais_reference}", flush=True)
    reference = {
        "date": datetime.now(UTC).date().isoformat(),
        "commit": essai.commit,
        "decidee_par": essai.a.par,
        "motif": essai.a.motif,
        "reglages": essai.a.reglage,
        "secondes": statistics.median(r["secondes"] for s in series for r in s.values()),
        "recherche": {i: c["ok"] for i, c in constats.items()},
        "reponses": {
            q.id: {c: [s[q.id][c] for s in series] for c in ("juste", "cite")
                   if c in series[0][q.id]}
            for q in essai.posees
        },
    }
    if essai.reelles:
        reference["requetes"] = essai.figees
    essai.a.reference.write_text(_serrer(reference), encoding="utf-8")
    if essai.a.sortie:
        essai.a.sortie.write_text(json.dumps(series, ensure_ascii=False, indent=1))
    print(f"Référence écrite : {essai.a.reference}")


def _serrer(reference: dict[str, Any]) -> str:
    """Une question par ligne : un changement de référence se relit dans le diff."""
    tetes = {k: v for k, v in reference.items() if k not in GRANDS}
    blocs = [f" {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in tetes.items()]
    for nom in (g for g in GRANDS if g in reference):
        lignes = [f"  {json.dumps(i)}: {json.dumps(v)}" for i, v in reference[nom].items()]
        blocs.append(f" {json.dumps(nom)}: {{\n" + ",\n".join(lignes) + "\n }")
    return "{\n" + ",\n".join(blocs) + "\n}\n"


def main() -> int:
    a = arguments()
    logging.basicConfig(level=logging.ERROR)
    essai = Essai(a)
    if a.geste == "referencer":
        referencer(essai)
        return 0
    print(f"Version jugée : {essai.commit}" + (f", {', '.join(a.reglage)}" if a.reglage else ""))
    verdict, detail = controler(essai)
    afficher(verdict)
    if a.sortie:
        a.sortie.parent.mkdir(parents=True, exist_ok=True)
        detail["verdict"] = vars(verdict)
        a.sortie.write_text(json.dumps(detail, ensure_ascii=False, indent=1), encoding="utf-8")
    return CODES[verdict.etat]


if __name__ == "__main__":
    sys.exit(main())
