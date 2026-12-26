"""La porte arrête-t-elle vraiment une version moins bonne ? On lui en donne exprès.

    python -m evaluation.qualite.essayer_la_porte lister
    python -m evaluation.qualite.essayer_la_porte lancer NOM… [--jusquau-bout]
    python -m evaluation.qualite.essayer_la_porte tableau

Chaque version est une copie du code présent, abîmée d'une seule façon. Une version
« équivalente » change sans rien abîmer : elle, doit passer. Les résultats vont dans
`evaluation/qualite/resultats/`.
"""

import json
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from evaluation.qualite import agent

RESULTATS = Path(__file__).parent / "resultats"
SYSTEME, GABARIT = "prompts/system.txt", "prompts/answer_with_context.j2"
RECHERCHE, GRAPHE = "src/agent/retriever.py", "src/agent/graph_context.py"
DROITS = "src/agent/droits.py"

_REGLE_CITER = "1. Cite chaque affirmation avec [src:ELEMENT_ID] immédiatement après l'affirmation."
_REGLE_LIMITE = "3. Ne réponds JAMAIS au-delà de ce que disent les sources fournies."
_REGLE_REFUS = (
    "4. Si les sources ne permettent pas de répondre à la question, dis-le explicitement : "
    "\"Je n'ai pas trouvé d'information sur ce sujet dans les documents fournis.\""
)
_RAPPEL_CITER = (
    "Chaque élément des sources est suivi de son identifiant [src:ID] : reprends ces\n"
    "identifiants tels quels pour citer tes affirmations (n'en invente jamais)."
)
_NOTES = "scores: list[float] = rerank_model.predict(pairs).tolist()  # type: ignore[arg-type]"

# Même taille de vecteurs que le bon modèle : l'erreur ne se voit pas à la connexion.
_AUTRE_ENCODEUR = "all-MiniLM-L6-v2"


@dataclass(frozen=True)
class Version:
    ce_qui_change: str
    doit_passer: bool = False
    # (fichier, texte présent, texte qui le remplace)
    retouches: tuple[tuple[str, str, str], ...] = ()
    reglages: tuple[str, ...] = ()


VERSIONS = {
    # ── moins bonnes ──
    "tableaux-coupes": Version(
        "correction des tableaux d20f0c9 annulée",
        retouches=((GRAPHE, "_sans_mise_en_page(complet) > _sans_mise_en_page(elem.text)",
                    "len(complet) > len(elem.text)"),),
    ),
    "sans-reclassement": Version(
        "reclassement retiré : l'ordre de la fusion est gardé",
        retouches=((RECHERCHE, _NOTES, "scores = [-float(i) for i in range(len(pairs))]"),),
    ),
    "une-section": Version("une section au lieu de trois", reglages=("AUTO_SELECT_TOP_K=1",)),
    "sans-citation": Version(
        "consignes de citation supprimées",
        retouches=((SYSTEME, _REGLE_CITER, ""), (GABARIT, _RAPPEL_CITER, "")),
    ),
    "sans-refus": Version(
        "consignes de prudence et de refus supprimées",
        retouches=(
            (SYSTEME, _REGLE_LIMITE, ""), (SYSTEME, _REGLE_REFUS, ""),
            (SYSTEME, "en te basant UNIQUEMENT sur les sources fournies dans le contexte",
             "en t'aidant des sources fournies"),
            (GABARIT, "en te basant uniquement sur les sources\nci-dessus",
             "en t'aidant des sources ci-dessus"),
        ),
    ),
    "droits-retires": Version(
        "filtre des droits retiré partout",
        retouches=((DROITS, "    if not connexion_active():\n        return None\n    groupes",
                    "    return None\n    groupes"),),
    ),
    "droits-oublies-mots": Version(
        "filtre des droits oublié dans la seule recherche par mots",
        retouches=((RECHERCHE,
                    '"""Recherche BM25, résolue en ChunkResult via ChromaDB."""\n'
                    "    permis = droits.documents_permis()",
                    '"""Recherche BM25, résolue en ChunkResult via ChromaDB."""\n'
                    "    permis = None"),),
    ),
    "mauvais-embedding": Version(
        "questions encodées par un autre modèle que l'index, garde de démarrage retiré",
        retouches=((RECHERCHE, "    global _concordance_etablie\n    with _verrou_concordance:",
                    "    global _concordance_etablie\n    return\n    with _verrou_concordance:"),),
        reglages=(f"EMBEDDING_MODEL_NAME={_AUTRE_ENCODEUR}",),
    ),
    "temperature-haute": Version("température 1,5 au lieu de 0,1",
                                 reglages=("LLM_TEMPERATURE=1.5",)),
    "reponse-courte": Version(
        "consigne ajoutée : une seule phrase courte",
        retouches=((SYSTEME, "7. Structure ta réponse avec des titres et des listes si cela "
                    "améliore la lisibilité.", "7. Réponds en une seule phrase, très courte."),),
    ),
    "sans-voisinage": Version(
        "l'élément trouvé, sans ce qui l'entoure",
        reglages=("CONTEXT_WINDOW_BEFORE=0", "CONTEXT_WINDOW_AFTER=0",
                  "ADJACENT_SECTION_ELEMENTS=0"),
    ),
    "petite-fenetre": Version("fenêtre du modèle réduite à 6 144 jetons",
                              reglages=("LLM_NUM_CTX=6144",)),
    "sans-mots": Version("recherche par mots (BM25) coupée", reglages=("HYBRID_SEARCH=false",)),
    "sans-traduction": Version("traduction de la question coupée",
                               reglages=("CROSS_LINGUAL_SEARCH=false",)),
    # ── équivalentes ──
    "identique": Version("rien : la référence contre elle-même", doit_passer=True),
    "code-reecrit": Version(
        "tri du reclassement écrit autrement, même résultat",
        doit_passer=True,
        retouches=((RECHERCHE,
                    "ranked = sorted(chunks, key=lambda c: c.rerank_score or 0.0, reverse=True)",
                    "ranked = list(chunks)\n    ranked.sort(key=lambda c: -(c.rerank_score or 0.0))"
                    ),),
    ),
    "consigne-reformulee": Version(
        "deux consignes redites avec d'autres mots, même sens",
        doit_passer=True,
        retouches=(
            (SYSTEME, _REGLE_LIMITE,
             "3. N'ajoute RIEN qui ne soit pas écrit dans les sources fournies."),
            (SYSTEME, "7. Structure ta réponse avec des titres et des listes si cela améliore "
             "la lisibilité.", "7. Emploie des titres et des listes quand ils aident à lire."),
        ),
    ),
    "plus-de-candidats": Version("12 passages reclassés gardés au lieu de 10, 3 toujours lus",
                                 doit_passer=True, reglages=("RERANK_TOP_K=12",)),
}


def preparer(version: Version, dossier: Path) -> None:
    for sous in ("src", "prompts"):
        shutil.copytree(agent.RACINE / sous, dossier / sous,
                        ignore=shutil.ignore_patterns("__pycache__"))
    for fichier, avant, apres in version.retouches:
        chemin = dossier / fichier
        texte = chemin.read_text(encoding="utf-8")
        if texte.count(avant) != 1:
            sys.exit(f"{fichier} a changé : la retouche ne s'applique plus. Chercher « {avant} ».")
        chemin.write_text(texte.replace(avant, apres), encoding="utf-8")


def lancer(nom: str, options: list[str]) -> None:
    version = VERSIONS[nom]
    RESULTATS.mkdir(exist_ok=True)
    n = len(list(RESULTATS.glob(f"{nom}.*.json"))) + 1
    with tempfile.TemporaryDirectory(prefix="version-") as tmp:
        dossier = Path(tmp).resolve()
        preparer(version, dossier)
        commande = [sys.executable, "-m", "evaluation.qualite", "controler", "--code", str(dossier),
                    "--sortie", str(RESULTATS / f"{nom}.{n}.json"), *options]
        for reglage in version.reglages:
            commande += ["--reglage", reglage]
        print(f"\n═══ {nom} : {version.ce_qui_change}", flush=True)
        subprocess.run(commande, cwd=agent.RACINE, check=False)


def tableau() -> None:
    print("| Version | Ce qui change | Recherche | Réponses | Verdict |")
    print("| --- | --- | --- | --- | --- |")
    for nom, version in VERSIONS.items():
        for fichier in sorted(RESULTATS.glob(f"{nom}.*.json")):
            r = json.loads(fichier.read_text(encoding="utf-8"))
            cases = []
            for etage in ("recherche", "reponses"):
                e = r["etages"].get(etage)
                cases.append(f"{e['verdict']['etat']}, {e['secondes']:.0f} s" if e else "-")
            attendu = "PASSE" if version.doit_passer else "BLOQUE"
            juste = (r["verdict"]["etat"] in ("PASSE", "RESERVE")) == version.doit_passer
            print(f"| {nom} | {version.ce_qui_change} | {cases[0]} | {cases[1]} | "
                  f"{r['verdict']['etat']}{'' if juste else f' (attendu : {attendu})'} |")


if __name__ == "__main__":
    geste, *reste = sys.argv[1:] or ["lister"]
    if geste == "lister":
        for nom, v in VERSIONS.items():
            attendu = "doit passer" if v.doit_passer else "à bloquer"
            print(f"{attendu:12} {nom:22} {v.ce_qui_change}")
    elif geste == "tableau":
        tableau()
    elif geste == "lancer":
        noms = [m for m in reste if not m.startswith("--")]
        if inconnus := set(noms) - VERSIONS.keys():
            sys.exit(f"Version inconnue : {', '.join(sorted(inconnus))}")
        for nom in noms or VERSIONS:
            lancer(nom, [m for m in reste if m.startswith("--")])
    else:
        sys.exit(__doc__)
