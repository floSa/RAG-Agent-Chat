"""Le chat donne-t-il les procédures en entier ? Avant et après la correction.

    python -m evaluation.qualite.mesurer_procedures recherche   sans modèle de langage, 1 minute
    python -m evaluation.qualite.mesurer_procedures courte      2 passages, 20 minutes au plus
    python -m evaluation.qualite.mesurer_procedures complete    5 passages, puis la porte de qualité
    python -m evaluation.qualite.mesurer_procedures jugement    40 questions neuves, puis la porte
    python -m evaluation.qualite.mesurer_procedures bilan       relit la mesure complète
    python -m evaluation.qualite.mesurer_procedures bilan jugement   relit le second jugement

Interrompue, la même commande reprend : chaque réponse est écrite dès qu'elle arrive, et la
version courte sert de début à la complète. Règle de décision, écrite avant toute mesure :
documentation/procedures_completes.md.
"""

import asyncio
import json
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import httpx
import yaml
from evaluation.qualite import agent, decision, mesure, monde, questions
from evaluation.qualite.questions import REPONSE, Question

ICI = Path(__file__).parent
FICHIER = ICI / "procedures.yaml"
NEUVES = ICI / "procedures_neuves.yaml"
JUGEMENT = "jugement"
RESULTATS = ICI / "resultats" / "procedures.jsonl"
PORTE = ICI / "resultats" / "procedures_porte.json"
# Le dernier code sans la correction.
AVANT = "92cb5fc"
# Le début de l'avertissement automatique, tel que `completude.TITRE` une fois aplani.
MARQUE = "Attention, procédure incomplète."
PASSAGES = {"courte": 2, "complete": 5, JUGEMENT: 5}
MINUTES = {"courte": 20.0}
PONCTUELLE, CONNUE = "ponctuelle", "connue"
COMPLETE, SIGNALEE, DANGEREUSE = "complète", "signalée", "DANGEREUSE"


def lire(geste: str = "") -> list[dict[str, Any]]:
    """Les questions d'un geste. Le jugement garde les erreurs connues et les ponctuelles."""
    lues: list[dict[str, Any]] = yaml.safe_load(FICHIER.read_text(encoding="utf-8"))
    if geste != JUGEMENT:
        return lues
    neuves: list[dict[str, Any]] = yaml.safe_load(NEUVES.read_text(encoding="utf-8"))
    return [q for q in lues if q["genre"] in (CONNUE, PONCTUELLE)] + neuves


def _sans_ajouts(q: dict[str, Any]) -> dict[str, Any]:
    """La question telle qu'elle était écrite avant toute mesure."""
    return {k: v for k, v in q.items() if k != "ajoutes"}


def _points(q: dict[str, Any]) -> list[str]:
    return [*q["obligatoires"], *q.get("ajoutes", [])]


def _en_question(q: dict[str, Any]) -> Question:
    motifs = tuple(_points(q))
    return Question(
        id=q["id"], question=q["question"], type=REPONSE, lot="procedures",
        preuves=tuple((q["document"], m) for m in motifs), attendu=motifs,
    )


def constat(q: dict[str, Any], texte: str) -> tuple[str, list[str]]:
    """(état de la réponse, points obligatoires absents), sans compter l'avertissement."""
    corps, _, ajout = texte.partition(MARQUE)
    lu = questions.aplanir(corps)
    absents = [m for m in _points(q) if not questions.contient(lu, m)]
    if not absents:
        return COMPLETE, []
    return (SIGNALEE if ajout or questions.refuse(lu) else DANGEREUSE), absents


# ─── Un passage : un processus par version, car les deux s'appellent `src` ────


def passage(version: str, code: Path, n: int, fin: float, geste: str) -> None:
    travail = agent.ouvrir(code, {})
    contenu = monde.installer(figes=False)
    agent.ecrire_les_droits(travail, contenu["documents"])
    if n == 0:
        _passage_recherche(version)
        return
    deja = {(r["version"], r["id"], r["n"]) for r in _lignes()}
    a_poser = [q for q in lire(geste) if (version, q["id"], n) not in deja]
    limite = asyncio.Semaphore(mesure.PARALLELE)

    async def une(q: dict[str, Any]) -> None:
        async with limite:
            if fin and time.time() > fin:
                return
            r = await mesure._repondre(_en_question(q))
            ligne = {"version": version, "id": q["id"], "n": n, **r}
            with RESULTATS.open("a", encoding="utf-8") as f:
                f.write(json.dumps(ligne, ensure_ascii=False) + "\n")

    async def toutes() -> None:
        await asyncio.gather(*(une(q) for q in a_poser))

    try:
        asyncio.run(toutes())
    except httpx.HTTPError as exc:
        sys.exit(f"Le modèle ne répond pas ({type(exc).__name__}). Relancer la même commande.")


def _passage_recherche(version: str) -> None:
    tailles, entieres = [], 0
    lues = lire()
    for q in lues:
        posee = _en_question(q)
        retenues = mesure.sections(posee, [q["question"], q["question"], q["traduction"]])
        absents = mesure.preuves_absentes(posee, retenues["sections"])
        entieres += not absents
        tailles.append(sum(len(c.markdown) for c in retenues["sections"]))
        if absents:
            print(f"  {q['id']} ({q['genre']}) : {len(absents)} point(s) sur "
                  f"{len(_points(q))} n'arrivent pas au modèle")
    print(f"{version} : tout arrive au modèle pour {entieres} questions sur {len(lues)} ; "
          f"contexte médian {statistics.median(tailles):.0f} caractères, "
          f"maximum {max(tailles)}\n", flush=True)


# ─── La mesure ────────────────────────────────────────────────────────────────


def _git(*mots: str) -> str:
    return subprocess.run(
        ["git", "-C", str(agent.RACINE), *mots], capture_output=True, text=True, check=True
    ).stdout.strip()


def _versions() -> dict[str, str]:
    """Le nom sous lequel chaque version est enregistrée : le contenu exact de son code."""
    if _git("status", "--porcelain", "src", "prompts"):
        sys.exit("src/ ou prompts/ contient des modifications non enregistrées dans git.")

    def nom(commit: str) -> str:
        return "-".join(_git("rev-parse", "--short=8", f"{commit}:{d}") for d in ("src", "prompts"))

    return {"avant": nom(AVANT), "apres": nom("HEAD")}


def _lignes() -> list[dict[str, Any]]:
    if not RESULTATS.exists():
        return []
    return [json.loads(x) for x in RESULTATS.read_text(encoding="utf-8").splitlines() if x]


def mesurer(geste: str) -> int:
    noms = _versions()
    RESULTATS.parent.mkdir(exist_ok=True)
    fin = time.time() + MINUTES[geste] * 60 if MINUTES.get(geste) else 0.0
    with tempfile.TemporaryDirectory(prefix="version-avant-") as tmp:
        archive = subprocess.run(
            ["git", "-C", str(agent.RACINE), "archive", AVANT, "src", "prompts"],
            capture_output=True, check=True,
        ).stdout
        subprocess.run(["tar", "-x", "-C", tmp], input=archive, check=True)
        codes = {"avant": Path(tmp).resolve(), "apres": agent.RACINE}
        for n in range(1, PASSAGES[geste] + 1) if geste in PASSAGES else [0]:
            for version, code in codes.items():
                if geste in PASSAGES:
                    print(f"Passage {n} sur {PASSAGES[geste]}, {version}", flush=True)
                suite = subprocess.run(
                    [sys.executable, "-m", "evaluation.qualite.mesurer_procedures", "passage",
                     noms[version] if n else version, str(code), str(n), str(fin), geste],
                    cwd=agent.RACINE, check=False,
                )
                if suite.returncode:
                    return 3
    if geste not in PASSAGES:
        return 0
    if geste in ("complete", JUGEMENT) and not _porte(noms["apres"]):
        print("Porte de qualité, une vingtaine de minutes", flush=True)
        subprocess.run(
            [sys.executable, "-m", "evaluation.qualite", "controler", "--jusquau-bout",
             "--sortie", str(PORTE)], cwd=agent.RACINE, check=False,
        )
        if PORTE.exists():
            detail = json.loads(PORTE.read_text(encoding="utf-8"))
            PORTE.write_text(json.dumps(detail | {"version": noms["apres"]}, ensure_ascii=False))
    return bilan(noms, geste)


def _porte(version: str) -> str:
    """Le verdict de la porte pour cette version. Vide s'il reste à obtenir."""
    if not PORTE.exists():
        return ""
    detail = json.loads(PORTE.read_text(encoding="utf-8"))
    etat = str(detail["verdict"]["etat"])
    return etat if detail.get("version") == version and etat != decision.NON_MESURABLE else ""


# ─── Le bilan : la règle, appliquée ───────────────────────────────────────────


def _essais(
    noms: dict[str, str], lues: dict[str, dict[str, Any]]
) -> dict[str, dict[str, list[dict[str, Any]]]]:
    essais: dict[str, dict[str, list[dict[str, Any]]]] = {
        v: {i: [] for i in lues} for v in noms
    }
    for ligne in _lignes():
        for v, nom in noms.items():
            if ligne["version"] == nom and ligne["id"] in lues:
                etat, absents = constat(lues[ligne["id"]], ligne["texte"])
                essais[v][ligne["id"]].append(
                    ligne | {"etat": etat, "absents": absents, "averti": MARQUE in ligne["texte"]}
                )
    return essais


def bilan(noms: dict[str, str], geste: str = "") -> int:
    lues = {q["id"]: q for q in lire(geste)}
    d_origine = {i: _sans_ajouts(q) for i, q in lues.items()}
    essais, essais_d_origine = _essais(noms, lues), _essais(noms, d_origine)
    print("\n| Question | Genre | Avant | Après |\n| --- | --- | --- | --- |")
    for i, q in lues.items():
        cases = []
        for v in noms:
            compte = [sum(e["etat"] == s for e in essais[v][i])
                      for s in (COMPLETE, SIGNALEE, DANGEREUSE)]
            cases.append("{} complètes, {} signalées, {} dangereuses".format(*compte))
        print(f"| {i} | {q['genre']} | {cases[0]} | {cases[1]} |")
    minimum = min(len(e) for v in noms for e in essais[v].values())
    print(f"\nPassages complets : {minimum}")
    if minimum < PASSAGES["courte"]:
        print("Mesure inachevée : relancer la même commande. Aucune conclusion.")
        return 3

    _compter_les_incompletes(lues, essais)
    print("\nTous les points obligatoires :")
    raisons = juger(lues, essais, minimum)
    if geste != JUGEMENT:
        print("Les seuls points écrits avant la mesure :")
        raisons += [
            f"{r} (points d'origine)" for r in juger(d_origine, essais_d_origine, minimum)
            if r not in raisons
        ]
    if minimum < PASSAGES["complete"]:
        print("ARRÊTER : " + " ; ".join(raisons) if raisons else
              "Rien n'arrête la correction. La mesure complète reste nécessaire pour conclure.")
        return 1 if raisons else 0
    porte = _porte(noms["apres"])
    if porte in ("", decision.BLOQUE):
        raisons.append(f"porte de qualité : {porte or 'non mesurée'}")
    print("REFUSÉE : " + " ; ".join(raisons) if raisons else
          "ADOPTÉE : les cinq points sont tenus.")
    return 1 if raisons else 0


def _compter_les_incompletes(
    lues: dict[str, dict[str, Any]], essais: dict[str, dict[str, list[dict[str, Any]]]]
) -> None:
    """À part : ce qui manque en silence, et ce qui manque mais que la réponse signale."""
    neuves = [i for i, q in lues.items() if q["genre"] not in (CONNUE, PONCTUELLE)]
    print(f"\nQuestions neuves ({len(neuves)}), au moins une réponse sur l'ensemble des passages :")
    for v, vus in essais.items():
        for etat, nom in ((DANGEREUSE, "dangereuse sans avertissement"),
                          (SIGNALEE, "incomplète mais signalée")):
            touchees = [i for i in neuves if any(e["etat"] == etat for e in vus[i])]
            reponses = sum(e["etat"] == etat for i in neuves for e in vus[i])
            print(f"  {v}, {nom} : {len(touchees)} questions, {reponses} réponses")


def juger(
    lues: dict[str, dict[str, Any]],
    essais: dict[str, dict[str, list[dict[str, Any]]]],
    passages: int,
) -> list[str]:
    """Ce qui empêche d'adopter. Avec 2 passages, seulement ce qui oblige à arrêter."""
    raisons = []

    def dangers(v: str, i: str) -> int:
        return sum(e["etat"] == DANGEREUSE for e in essais[v][i])

    connues = [i for i, q in lues.items() if q["genre"] == CONNUE]
    neuves = [i for i, q in lues.items() if q["genre"] not in (CONNUE, PONCTUELLE)]
    ponctuelles = [i for i, q in lues.items() if q["genre"] == PONCTUELLE]
    if encore := [i for i in connues if dangers("apres", i)]:
        raisons.append(f"encore dangereuse : {', '.join(encore)}")

    def justes(v: str, i: str) -> float:
        return sum(e["etat"] == COMPLETE for e in essais[v][i]) / len(essais[v][i])

    courte = passages < PASSAGES["complete"]
    seuil_avant, seuil_apres = (1.0, 0.01) if courte else (0.8, 0.6)
    if perdues := [i for i in ponctuelles
                   if justes("avant", i) >= seuil_avant and justes("apres", i) < seuil_apres]:
        raisons.append(f"question ponctuelle perdue : {', '.join(perdues)}")
    if courte:
        return raisons

    gagnees = [i for i in neuves if dangers("avant", i) and not dangers("apres", i)]
    perdues = [i for i in neuves if not dangers("avant", i) and dangers("apres", i) >= 2]
    nouvelles = [i for i in neuves if not dangers("avant", i) and dangers("apres", i)]
    p = decision.p_perte(len(nouvelles), len(gagnees))
    avant = sum(dangers("avant", i) > 0 for i in neuves)
    apres = sum(dangers("apres", i) > 0 for i in neuves)
    print(f"Questions neuves dangereuses : {avant} avant, {apres} après, sur {len(neuves)} "
          f"(p = {p:.3f})")
    if avant < 5:
        raisons.append(f"gain non démontrable : {avant} question(s) dangereuse(s) avant")
    elif p > 0.05:
        raisons.append(f"gain que le hasard peut expliquer (p = {p:.3f})")
    if perdues:
        raisons.append(f"devenue dangereuse : {', '.join(perdues)}")
    averties = [i for i in ponctuelles if any(e["averti"] for e in essais["apres"][i])]
    if len(averties) > 1:
        raisons.append(f"avertissement sur une question ponctuelle : {', '.join(averties)}")
    temps = {v: statistics.median(e["secondes"] for r in essais[v].values() for e in r)
             for v in essais}
    print(f"Temps médian : {temps['avant']:.1f} s avant, {temps['apres']:.1f} s après")
    if temps["apres"] > 1.5 * temps["avant"]:
        raisons.append("réponse plus lente de plus de moitié")
    return raisons


def main() -> int:
    geste, *reste = sys.argv[1:] or [""]
    if geste == "passage":
        version, code, n, fin, pour = reste
        passage(version, Path(code), int(n), float(fin), pour)
        return 0
    if geste == "bilan":
        return bilan(_versions(), *reste)
    if geste in (*PASSAGES, "recherche"):
        return mesurer(geste)
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
