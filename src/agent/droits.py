"""Qui peut lire quel document.

Ce sont les LECTEURS de données (index vectoriel, index lexical, graphe, images) qui
interrogent ce module, à chaque lecture. Les routes n'ont rien à faire : une route
ajoutée demain est filtrée parce qu'elle lit par les mêmes fonctions.

Les droits vivent dans un fichier à part, `DROITS_FICHIER`, et pas dans l'index : ils
changent sans réingestion, et un droit retiré s'applique à la lecture suivante.
Comparaison des deux solutions : documentation/decision_connexion_utilisateurs.md.

Trois règles :
- sans connexion (`OIDC_ISSUER` vide), aucun filtre ;
- avec, un document absent du fichier n'existe pour personne ;
- avec, lire sans compte établi lève une erreur au lieu de tout rendre.
"""

import tomllib
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.agent.settings import settings


@dataclass(frozen=True)
class Compte:
    """La personne, telle que son jeton vérifié la décrit."""

    # Le champ `sub` : stable, là où un nom ou une adresse changent de main.
    sub: str
    groupes: frozenset[str] = frozenset()
    # Pour le suivi seulement (`suivi.py`) : aucun droit n'en dépend.
    nom: str = ""


class AucunCompteError(RuntimeError):
    """Une lecture a été tentée sans savoir pour qui. C'est un défaut du code."""


class DroitsIllisiblesError(RuntimeError):
    """Le fichier des droits manque ou se lit mal : personne ne lit rien."""


# Suit la requête, y compris dans les fils et les flux qu'elle ouvre.
compte_courant: ContextVar[Compte | None] = ContextVar("compte_courant", default=None)


def connexion_active() -> bool:
    return bool(settings.oidc_issuer)


def _compte() -> Compte:
    compte = compte_courant.get()
    if compte is None:
        raise AucunCompteError("Lecture demandée sans compte établi.")
    return compte


def proprietaire() -> str:
    """À qui appartient ce qui est créé maintenant. Vide sans connexion."""
    return _compte().sub if connexion_active() else ""


# ─── Le fichier ───────────────────────────────────────────────────────────────

_lu: tuple[tuple[str, int, int], dict[str, frozenset[str]]] | None = None


def cle_du_document(source_path: str) -> str:
    """Le chemin sans extension : ce dont l'ingestion tire les identifiants du graphe."""
    dossier, barre, nom = source_path.rpartition("/")
    return dossier + barre + (nom.rsplit(".", 1)[0] if "." in nom else nom)


def _interpreter(contenu: dict[str, Any]) -> dict[str, frozenset[str]]:
    documents = contenu.get("documents")
    if not isinstance(documents, dict):
        raise ValueError("la table [documents] manque")
    droits: dict[str, frozenset[str]] = {}
    for chemin, groupes in documents.items():
        if not chemin:
            raise ValueError("un chemin de document est vide")
        if not isinstance(groupes, list) or not all(isinstance(g, str) and g for g in groupes):
            raise ValueError(f"« {chemin} » : une liste de groupes est attendue")
        droits[chemin] = frozenset(groupes)
    # « note.pdf » et « note.md » partagent leurs nœuds dans le graphe : on ne peut pas
    # les y séparer, donc seuls les groupes qui lisent les deux lisent l'un ou l'autre.
    communs: dict[str, frozenset[str]] = {}
    for chemin, groupes_lus in droits.items():
        cle = cle_du_document(chemin)
        communs[cle] = communs.get(cle, groupes_lus) & groupes_lus
    return {chemin: communs[cle_du_document(chemin)] for chemin in droits}


def registre() -> dict[str, frozenset[str]]:
    """Les groupes de chaque document déclaré. Relu dès que le fichier change."""
    global _lu
    fichier = Path(settings.droits_fichier)
    try:
        etat = fichier.stat()
        version = (str(fichier), etat.st_mtime_ns, etat.st_size)
        if _lu is None or _lu[0] != version:
            _lu = (version, _interpreter(tomllib.loads(fichier.read_text(encoding="utf-8"))))
    except (OSError, ValueError) as exc:
        # Une erreur de syntaxe TOML ou d'encodage est aussi une ValueError.
        raise DroitsIllisiblesError(f"{fichier} : {exc}") from exc
    return _lu[1]


# ─── Les questions des lecteurs ───────────────────────────────────────────────


def documents_permis() -> frozenset[str] | None:
    """Les `source_path` lisibles par la personne. `None` = pas de connexion, pas de filtre."""
    if not connexion_active():
        return None
    groupes = _compte().groupes
    return frozenset(chemin for chemin, permis in registre().items() if permis & groupes)


def clause_chroma(permis: frozenset[str]) -> dict[str, Any]:
    """Le filtre à poser DANS la requête ChromaDB, donc avant tout classement."""
    return {"source_path": {"$in": sorted(permis)}}


def permis(source_path: str) -> bool:
    lisibles = documents_permis()
    return lisibles is None or source_path in lisibles


# ─── Le contrôle : `python -m src.agent.droits` ───────────────────────────────


def _controler() -> None:
    """Compare l'index et le fichier : un document oublié est invisible, donc muet."""
    from src.agent.retriever import _charger_corpus

    presents = set(_charger_corpus()[2]) - {""}
    declares = registre()
    print(f"{len(presents)} document(s) dans l'index")
    print(f"{len(declares)} document(s) dans {settings.droits_fichier}")
    for chemin in sorted(presents - declares.keys()):
        print(f"  sans droit, lu par personne : {chemin}")
    for chemin in sorted(declares.keys() - presents):
        print(f"  déclaré, mais absent de l'index : {chemin}")
    cles = [cle_du_document(c) for c in presents]
    for chemin in sorted(c for c in presents if cles.count(cle_du_document(c)) > 1):
        print(f"  même nom à l'extension près, à renommer : {chemin}")


if __name__ == "__main__":
    _controler()
