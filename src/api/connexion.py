"""Qui appelle : la vérification du jeton, à chaque demande.

L'API ne croit que le jeton signé, jamais l'interface qui le présente. La signature se
vérifie sur place avec les clés publiques du fournisseur : une demande ne coûte pas un
aller-retour, et un arrêt de Keycloak se supporte `_CLES_VALABLES_S` au plus. Au-delà,
tout est refusé.
"""

import asyncio
import logging
import time

import httpx
import jwt

from src.agent.droits import Compte
from src.agent.settings import settings

logger = logging.getLogger(__name__)

_CLES_VALABLES_S = 300.0
# Un jeton peut annoncer une clé inventée : il ne doit pas faire appeler Keycloak à
# chaque demande.
_ENTRE_DEUX_LECTURES_S = 10.0


class ConnexionRefuseeError(Exception):
    def __init__(self, code: int, detail: str) -> None:
        super().__init__(detail)
        self.code = code
        self.detail = detail


class _Cles:
    """Les clés publiques du fournisseur, gardées quelques minutes."""

    def __init__(self) -> None:
        self._cles: dict[str, jwt.PyJWK] = {}
        self._lues_a = self._essayees_a = float("-inf")
        self._verrou = asyncio.Lock()

    def _connue(self, kid: str) -> jwt.PyJWK | None:
        fraiches = time.monotonic() - self._lues_a < _CLES_VALABLES_S
        return self._cles.get(kid) if fraiches else None

    async def trouver(self, kid: str) -> jwt.PyJWK:
        if cle := self._connue(kid):
            return cle
        async with self._verrou:
            if (
                not self._connue(kid)
                and time.monotonic() - self._essayees_a >= _ENTRE_DEUX_LECTURES_S
            ):
                self._essayees_a = time.monotonic()
                await self._lire()
        if cle := self._connue(kid):
            return cle
        if time.monotonic() - self._lues_a >= _CLES_VALABLES_S:
            raise ConnexionRefuseeError(
                503, "Le service de connexion ne répond pas. Réessayez dans un instant."
            )
        raise jwt.InvalidKeyError("clé de signature inconnue")

    async def _lire(self) -> None:
        url = settings.oidc_jwks_url or f"{settings.oidc_issuer}/protocol/openid-connect/certs"
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                reponse = await client.get(url)
            reponse.raise_for_status()
            lues = jwt.PyJWKSet.from_dict(reponse.json())
        except (httpx.HTTPError, ValueError, jwt.PyJWTError) as exc:
            logger.error("Clés du fournisseur d'identité illisibles (%s) : %r", url, exc)
            return
        self._cles = {
            c.key_id: c for c in lues.keys if c.key_id and c.public_key_use in ("sig", None)
        }
        self._lues_a = time.monotonic()


cles = _Cles()


async def verifier(authorization: str) -> Compte:
    """Le compte que prouve l'en-tête `Authorization`. Lève `ConnexionRefuseeError` sinon."""
    genre, _, jeton = authorization.partition(" ")
    if genre.lower() != "bearer" or not jeton:
        raise ConnexionRefuseeError(401, "Connexion nécessaire.")
    try:
        kid = jwt.get_unverified_header(jeton).get("kid")
        contenu = jwt.decode(
            jeton,
            await cles.trouver(str(kid)),
            # Écrit ici, jamais lu dans le jeton : il choisirait sa propre serrure.
            algorithms=["RS256"],
            issuer=settings.oidc_issuer,
            audience=settings.oidc_audience,
            options={"require": ["exp", "iat", "iss", "aud", "sub"]},
        )
        if not contenu["sub"]:
            raise jwt.InvalidTokenError("sub vide")
    except jwt.PyJWTError as exc:
        # Le motif reste au journal : il aiderait surtout à ajuster un faux jeton.
        logger.warning("Jeton refusé : %s", exc)
        raise ConnexionRefuseeError(
            401, "Connexion expirée ou refusée. Reconnectez-vous."
        ) from exc
    groupes = contenu.get("groups")
    return Compte(
        sub=contenu["sub"],
        groupes=frozenset(g for g in groupes if isinstance(g, str))
        if isinstance(groupes, list) else frozenset(),
        nom=str(contenu.get("name") or contenu.get("preferred_username") or ""),
    )
