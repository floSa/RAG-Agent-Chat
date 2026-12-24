"""Réglages de la porte d'évaluation, distincts de ceux de l'agent."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ReglagesEvaluation(BaseSettings):
    # Pas de `env_file` : le `.env` de l'utilisateur ne peut pas ouvrir la porte.
    model_config = SettingsConfigDict(extra="ignore")

    ouverte: bool = Field(default=False, alias="EVALUATION_ENDPOINTS")
    port: int = Field(default=8100, alias="EVALUATION_PORT")
    # Le service d'extraction de l'espace d'évaluation (docling-service).
    url_ingestion: str = Field(default="", alias="EVALUATION_INGESTION_URL")
    # Le même dossier, vu d'ici puis vu du service d'extraction. Le second
    # n'existe que dans l'espace d'évaluation : envoyé par erreur au service
    # d'extraction de l'utilisateur, un document y est introuvable (404) avant
    # toute écriture.
    dossier: Path = Field(default=Path("evaluation/espace"), alias="EVALUATION_DOSSIER")
    dossier_vu_de_l_ingestion: str = Field(
        default="/evaluation/documents", alias="EVALUATION_DOSSIER_INGESTION"
    )
    delai_ingestion_s: float = Field(default=3000.0, alias="EVALUATION_DELAI_INGESTION_S")


def lire() -> ReglagesEvaluation:
    return ReglagesEvaluation()
