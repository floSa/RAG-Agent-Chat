"""Ouvre une version de l'agent : son code, ses réglages par défaut, ses prompts.

Le `.env` du poste est ignoré : la porte juge ce que le dépôt contient, pas ce
qu'une machine a réglé. Un essai avec un autre réglage se demande explicitement.
"""

import atexit
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

RACINE = Path(__file__).resolve().parents[2]
CLE = Path(__file__).parent / ".env"

# Où tourne la porte, sans effet sur ce que l'agent répond.
POSTE = {
    "LLM_HOST": "http://127.0.0.1:8080",
    "TORCH_DEVICE": "cpu",
    "LOG_LEVEL": "ERROR",
    "USAGE_CAPTURE": "false",
    "HF_HUB_OFFLINE": "1",
    "TOKENIZERS_PARALLELISM": "false",
    "TQDM_DISABLE": "1",
}
# Lus de l'environnement du poste, quand ils y sont.
ADMIS = {"LLM_HOST", "LLM_API_KEY", "TORCH_DEVICE"}
# Ce que `droits.toml` autorise dans l'essai : l'Exploitation ne lit pas ce qui est
# réservé à la Maintenance.
GROUPES = {"tous": ["tous", "exploitation", "maintenance"], "maintenance": ["maintenance"]}


def _cle_du_fichier() -> dict[str, str]:
    if not CLE.exists():
        return {}
    lignes = [x.split("=", 1) for x in CLE.read_text().splitlines() if x and x[0] != "#"]
    return {nom: valeur for nom, valeur in lignes if nom == "LLM_API_KEY"}


def ouvrir(code: Path, reglages: dict[str, str], bases: dict[str, str] | None = None) -> Path:
    """Prépare l'environnement, puis importe l'agent de `code`. À n'appeler qu'une fois."""
    travail = Path(tempfile.mkdtemp(prefix="porte-qualite-"))
    atexit.register(shutil.rmtree, travail, ignore_errors=True)
    voulus = POSTE | _cle_du_fichier() | {k: os.environ[k] for k in ADMIS if k in os.environ}
    voulus |= {
        "PROMPTS_DIR": str(code / "prompts"),
        "CHECKPOINT_DB_PATH": str(travail / "sessions.sqlite"),
        "USAGE_DB_PATH": str(travail / "usage.sqlite"),
        "DROITS_FICHIER": str(travail / "droits.toml"),
    }
    sys.path.insert(0, str(code))
    # Lu depuis un dossier vide, le `.env` du poste n'existe pas.
    os.chdir(travail)
    connus = _noms_des_reglages(code)
    if inconnus := reglages.keys() - connus:
        sys.exit(f"Réglage inconnu de cette version : {', '.join(sorted(inconnus))}")
    for nom in connus & os.environ.keys():
        del os.environ[nom]
    os.environ.update(voulus | (bases or {}) | reglages)
    from src.agent.settings import settings

    if Path(sys.modules["src.agent.settings"].__file__ or "").parents[2] != code:
        sys.exit("Un autre code que celui demandé a été importé.")
    settings.prompts_dir = str(code / "prompts")
    return travail


def _noms_des_reglages(code: Path) -> set[str]:
    texte = (code / "src" / "agent" / "settings.py").read_text(encoding="utf-8")
    return set(re.findall(r'alias="([A-Z_0-9]+)"', texte))


def ecrire_les_droits(travail: Path, documents: dict[str, Any]) -> None:
    lignes = ["[documents]"]
    for chemin, d in documents.items():
        groupes = ", ".join(f'"{g}"' for g in GROUPES[d["droits"]])
        lignes.append(f'"{chemin}" = [{groupes}]')
    (travail / "droits.toml").write_text("\n".join(lignes) + "\n", encoding="utf-8")


def connecter(active: bool) -> None:
    """Active ou coupe la connexion, comme au démarrage du service."""
    from src.agent import retriever
    from src.agent.settings import settings

    settings.oidc_issuer = "https://connexion.invalid" if active else ""
    retriever.rebuild_lexical_index()
