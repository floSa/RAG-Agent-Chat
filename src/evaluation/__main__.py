"""Démarre l'agent avec sa porte d'évaluation : `python -m src.evaluation`.

Le vrai agent (`src.api.main`), auquel s'ajoutent quatre routes. L'adresse
d'écoute n'est pas un réglage : c'est 127.0.0.1.
"""

import os
import sys

import uvicorn
from fastapi import FastAPI

ADRESSE = "127.0.0.1"


def application() -> FastAPI:
    """L'agent et la porte. Refuse de s'ouvrir sans accord explicite et sans clé."""
    from src.evaluation import reglages

    if not reglages.lire().ouverte:
        sys.exit("Porte d'évaluation fermée : EVALUATION_ENDPOINTS=true pour l'ouvrir.")

    # Les questions d'une évaluation n'entrent pas dans l'historique d'usage.
    os.environ["USAGE_CAPTURE"] = "false"
    from src.agent.settings import settings

    if settings.oidc_issuer:
        sys.exit("OIDC_ISSUER est renseigné : l'évaluation se mène sans connexion, sur une "
                 "copie des réglages où il est vide. Elle lit alors TOUS les documents.")
    if not settings.api_key:
        sys.exit("API_KEY est vide : la porte d'évaluation ne s'ouvre pas sans clé d'accès.")
    settings.usage_capture = False
    # `/ingerer` reçoit des documents entiers : la limite de taille est celle du chat.
    settings.max_body_bytes = 0

    from src.api.main import app
    from src.evaluation.endpoints import routeur

    app.include_router(routeur)
    return app


if __name__ == "__main__":
    from src.evaluation import reglages

    uvicorn.run(application(), host=ADRESSE, port=reglages.lire().port)
