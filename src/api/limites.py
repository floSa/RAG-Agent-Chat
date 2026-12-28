"""Ce qu'un client peut demander : combien, de quelle taille, et depuis où.

Un seul middleware, placé avant toute lecture du corps : une demande refusée ne
coûte ni mémoire, ni recherche, ni appel au modèle. Les compteurs vivent en
mémoire, parce que l'API tourne avec un seul processus (`Dockerfile.agent`).

Sans connexion, un « client » est une adresse IP : derrière l'interface, tous les
utilisateurs partagent celle du frontend. Avec (`OIDC_ISSUER`), c'est un compte.

C'est aussi ici que la connexion est exigée, avant toute route : une route ajoutée
demain est fermée sans qu'on y pense.
"""

import ipaddress
import json
import logging
import math
import time
from collections import deque
from urllib.parse import urlsplit

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Receive, Scope, Send

from src.agent import droits, suivi
from src.agent.settings import settings
from src.api import connexion

logger = logging.getLogger(__name__)

# Les routes qui font travailler le modèle, donc les seules vraiment chères.
ROUTES_DU_MODELE = {"/answer", "/chat/start", "/chat/resume", "/chat/simple"}
FENETRE_S = 60.0
# Au-delà, les clients muets depuis une minute sont oubliés.
_CLIENTS_SUIVIS = 1000


def hote_accepte(hote: str) -> bool:
    """Le nom par lequel on nous appelle est-il un nom local ?

    Une page web piégée peut faire pointer SON nom de domaine vers 127.0.0.1 : le
    navigateur croit alors parler au même site et lui laisse lire les réponses. Son
    nom, lui, reste dans l'en-tête Host. Une adresse IP, `localhost` ou un nom Docker
    sans point ne peuvent pas être de tels noms.
    """
    try:
        nom = (urlsplit(f"//{hote}").hostname or "").lower()
    except ValueError:
        return False
    if nom in settings.allowed_host_list or "*" in settings.allowed_host_list:
        return True
    if "." not in nom or nom.endswith((".localhost", ".internal")):
        return True
    try:
        ipaddress.ip_address(nom)
    except ValueError:
        return False
    return True


def _origine_acceptee(origine: str, hote: str) -> bool:
    autorisees = settings.cors_origin_list
    return origine in autorisees or "*" in autorisees or urlsplit(origine).netloc == hote


class LimitesParClient:
    """Middleware ASGI. Rend 400, 403, 411, 413 ou 429, avec une phrase dans `detail`."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self._passages: dict[tuple[str, bool], deque[float]] = {}
        self._en_cours: dict[str, int] = {}

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        # `/health` reste libre : une sonde refusée ferait croire à une panne.
        if scope["type"] != "http" or scope["path"] == "/health":
            await self.app(scope, receive, send)
            return

        entetes = Headers(scope=scope)
        hote, origine = entetes.get("host", ""), entetes.get("origin")
        if not hote_accepte(hote):
            await self._refuser(scope, send, 400, "Nom d'hôte refusé. Le déclarer dans "
                                "ALLOWED_HOSTS si l'API est servie sous ce nom.")
            return
        # CORS empêche une autre page de LIRE la réponse, pas de déclencher l'action.
        if scope["method"] == "POST" and origine and not _origine_acceptee(origine, hote):
            await self._refuser(scope, send, 403, "Demande venue d'une autre page web, refusée.")
            return
        maximum = settings.max_body_bytes
        annonce = entetes.get("content-length", "")
        if maximum and annonce.isdigit() and int(annonce) > maximum:
            await self._refuser(
                scope, send, 413, f"Demande trop grosse : {maximum // 1000} ko au plus.")
            return
        # Un envoi en morceaux n'annonce pas sa taille : il contournerait la limite.
        if maximum and "transfer-encoding" in entetes:
            await self._refuser(scope, send, 411, "La taille de la demande doit être annoncée.")
            return

        client = scope["client"][0] if scope.get("client") else "inconnu"
        # L'ingestion appelle `/reindex` sans personne derrière : elle garde la clé
        # d'API, que la route vérifie. Sans clé posée, la route est fermée : un compte
        # n'a pas à relancer la construction de l'index.
        programme = scope["path"] == "/reindex"
        if droits.connexion_active() and programme and not settings.api_key:
            await self._refuser(scope, send, 403, "Réservé aux programmes : API_KEY est vide.")
            return
        if droits.connexion_active() and not programme:
            try:
                compte = await connexion.verifier(entetes.get("authorization", ""))
            except connexion.ConnexionRefuseeError as refus:
                # Compté par adresse : on ne sait pas qui c'est.
                attente = self._attente(client, False)
                await self._refuser(
                    scope, send, *(
                        (429, f"Trop de demandes. Réessayez dans {attente} s.", attente)
                        if attente else (refus.code, refus.detail)
                    ))
                return
            client = f"compte {compte.sub}"
            marque = droits.compte_courant.set(compte)
            try:
                await self._servir(client, scope, receive, send)
            finally:
                droits.compte_courant.reset(marque)
            return
        await self._servir(client, scope, receive, send)

    async def _servir(self, client: str, scope: Scope, receive: Receive, send: Send) -> None:
        """Applique les limites de ce client, puis passe la demande."""
        modele = scope["path"] in ROUTES_DU_MODELE and scope["method"] == "POST"
        attente = self._attente(client, modele)
        if attente:
            await self._refuser(
                scope, send, 429,
                f"Trop de demandes en une minute. Réessayez dans {attente} s.", attente)
            return
        if not modele:
            await self.app(scope, receive, send)
            return

        en_cours = self._en_cours.get(client, 0)
        if settings.max_parallel_answers and en_cours >= settings.max_parallel_answers:
            await self._refuser(
                scope, send, 429,
                f"{en_cours} réponses sont déjà en cours. Attendez la fin de l'une d'elles.", 5)
            return
        self._en_cours[client] = en_cours + 1
        try:
            # Rend la main quand le flux est fini OU quand le client est parti.
            with suivi.demande():
                await self.app(scope, receive, send)
        finally:
            self._en_cours[client] -= 1
            if not self._en_cours[client]:
                del self._en_cours[client]

    def _attente(self, client: str, modele: bool) -> int:
        """Secondes à attendre, 0 si la demande passe. Une demande refusée ne compte pas."""
        maximum = settings.rate_limit_answers if modele else settings.rate_limit_requests
        if not maximum:
            return 0
        maintenant = time.monotonic()
        if len(self._passages) > _CLIENTS_SUIVIS:
            self._passages = {c: p for c, p in self._passages.items()
                              if p and maintenant - p[-1] < FENETRE_S}
        passages = self._passages.setdefault((client, modele), deque())
        while passages and maintenant - passages[0] >= FENETRE_S:
            passages.popleft()
        if len(passages) >= maximum:
            return math.ceil(FENETRE_S - (maintenant - passages[0]))
        passages.append(maintenant)
        return 0

    @staticmethod
    async def _refuser(
        scope: Scope, send: Send, code: int, detail: str, attente: int = 0
    ) -> None:
        logger.warning("Demande refusée (%d) sur %r : %s", code, scope["path"][:80], detail)
        entetes = [(b"content-type", b"application/json")]
        if attente:
            entetes.append((b"retry-after", str(attente).encode()))
        corps = json.dumps({"detail": detail}, ensure_ascii=False).encode()
        await send({"type": "http.response.start", "status": code, "headers": entetes})
        await send({"type": "http.response.body", "body": corps})
