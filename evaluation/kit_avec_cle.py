"""Lance `kit` (RAG-Evaluation) en joignant la clé d'accès à ses appels.

Le kit n'a pas de réglage pour une clé d'accès au RAG. Plutôt que d'ouvrir la
porte sans clé, on l'ajoute ici, sans modifier RAG-Evaluation. À retirer quand
le kit saura le faire. S'exécute dans l'environnement du kit, par
`evaluation/evaluation.sh kit …`.
"""

import functools
import os

import httpx
from kit.appel_du_rag import appeler
from kit.commandes import app


class _HttpxAvecCle:
    """Le module httpx vu par `appeler` : seul `Client` change."""

    Client = functools.partial(httpx.Client, headers={"X-API-Key": os.environ["PORTE_CLE"]})

    def __getattr__(self, nom: str) -> object:
        return getattr(httpx, nom)


appeler.httpx = _HttpxAvecCle()

if __name__ == "__main__":
    app()
