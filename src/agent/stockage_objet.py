import logging
from functools import lru_cache
from typing import Any
from urllib.parse import quote, urlparse

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from src.agent import droits
from src.agent.settings import settings

logger = logging.getLogger(__name__)


# Le bucket est dans le chemin (« path-style ») : SeaweedFS n'a pas de nom DNS par
# bucket. Délais courts : par défaut, un stockage arrêté bloquerait une image
# plusieurs minutes, alors que `get_object_bytes` retente déjà une fois.
_CONFIG = Config(
    signature_version="s3v4",
    s3={"addressing_style": "path"},
    connect_timeout=5,
    read_timeout=30,
    retries={"total_max_attempts": 1},
)


class ClientS3:
    """Les deux lectures dont l'agent a besoin, et aucune écriture."""

    def __init__(self, endpoint: str, access_key: str, secret_key: str, secure: bool) -> None:
        self._client: Any = boto3.client(
            "s3",
            endpoint_url=f"{'https' if secure else 'http'}://{endpoint}",
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name="us-east-1",
            config=_CONFIG,
        )

    def bucket_exists(self, bucket: str) -> bool:
        """Le bucket existe-t-il ? Un refus ou une panne lève, seul un 404 vaut non."""
        try:
            self._client.head_bucket(Bucket=bucket)
        except ClientError as exc:
            if exc.response["ResponseMetadata"]["HTTPStatusCode"] == 404:  # noqa: PLR2004
                return False
            raise
        return True

    def get_object(self, bucket: str, key: str) -> bytes:
        """Le contenu entier de l'objet."""
        with self._client.get_object(Bucket=bucket, Key=key)["Body"] as corps:
            contenu: bytes = corps.read()
        return contenu


def reset_connection() -> None:
    """Oublie le client mis en cache, pour le recréer au prochain appel."""
    _get_client_s3.cache_clear()


@lru_cache(maxsize=1)
def _get_client_s3() -> ClientS3:
    client = ClientS3(
        settings.s3_endpoint,
        access_key=settings.s3_access_key,
        secret_key=settings.s3_secret_key,
        secure=settings.s3_secure,
    )
    logger.info("Stockage objet connecté : %s", settings.s3_endpoint)
    return client


def ping() -> bool:
    """Le bucket des images répond-il ? Sonde de `/health`."""
    try:
        return bool(_get_client_s3().bucket_exists(settings.s3_bucket))
    except Exception:
        # Absorption large : le client S3 lève des erreurs de transport et des
        # erreurs d'API sans ancêtre commun, et une sonde ne doit pas lever.
        logger.warning("Stockage objet injoignable.", exc_info=True)
        reset_connection()
        return False


def object_name_from_url(media_url: str) -> str | None:
    """Extrait le chemin objet d'une URL interne du stockage objet.

    media_url est au format http://seaweedfs:8333/documents/images/{stem}/{id}_{type}.png
    On retire le host et le premier segment du path (nom du bucket).
    """
    parsed = urlparse(media_url)
    path_parts = parsed.path.lstrip("/").split("/", 1)
    if len(path_parts) < 2:  # noqa: PLR2004
        return None
    return path_parts[1]


def cle_objet(object_key: str | None, url: str | None) -> str | None:
    """La clé d'un objet du bucket : `object_key` s'il est publié, sinon déduite de l'URL.

    `object_key` est la propriété que le pipeline publie depuis la bascule de
    son stockage objet — §4.82 de `documentation/axes_amelioration.md`. Elle
    porte la clé NUE, et nous affranchit du décodage positionnel de l'URL, que
    le §4.62 a mesuré faux sur une URL en virtual-host style. Quand un
    enregistrement ne la porte pas, la clé est déduite de l'URL, par la même
    règle qu'avant.
    """
    if object_key:
        return object_key
    if url:
        return object_name_from_url(url)
    return None


def to_media_path(media_url: str, object_key: str | None = None) -> str:
    """Convertit une URL interne du stockage objet en chemin proxy /media servi par l'API.

    Les URLs (même pré-signées) construites sur l'endpoint interne seaweedfs:8333
    sont inaccessibles depuis le navigateur de l'utilisateur : c'est l'API
    FastAPI qui sert les objets via GET /media/{object_name}. La clé est
    `object_key` quand la source l'a publié — `cle_objet`.
    """
    object_name = cle_objet(object_key, media_url)
    if object_name is None:
        return media_url  # URL non reconnue, retournée telle quelle
    # La clé porte le nom du PDF : un « # » ou un « ? » y couperait l'URL.
    return f"/media/{quote(object_name)}"


class _ObjetsAutorises:
    """Le cache de la liste blanche du proxy — qui NE RETIENT JAMAIS UN VIDE.

    Un `lru_cache` mémorise ce qu'on lui rend, y compris `frozenset()`. Le
    25 septembre 2026 à 08:59 UTC, la session NebulaGraph du processus était
    périmée par une purge du pipeline, `media_object_names()` a rendu 0 clé, et
    ce 0 est devenu la vérité du proxy : TOUS les `GET /media/<clé>` ont rendu
    404 — §4.80 de `documentation/axes_amelioration.md`. Le graphe, lui, portait
    ses 212 objets ; un processus NEUF les rendait au même instant.

    Une liste blanche vide est donc traitée comme un SYMPTÔME et non comme un
    fait : elle est rendue à l'appelant — qui refusera, et c'est correct tant
    que le graphe ne dit rien — mais elle n'est pas retenue, si bien que l'appel
    suivant repart au graphe. Une liste NON vide reste mise en cache : le proxy
    est sur le chemin de CHAQUE image affichée, et la relire à chaque octet
    servi coûterait une requête nGQL par image.

    Cette classe remplace un `lru_cache` et en garde la surface exacte —
    `_allowed_objects()` et `_allowed_objects.cache_clear()` — parce que c'est
    la seule chose qu'un `lru_cache` ne sait pas faire : décider, au vu de la
    valeur, si elle mérite d'être retenue.
    """

    def __init__(self) -> None:
        self._noms: frozenset[str] | None = None

    def __call__(self) -> frozenset[str]:
        if self._noms is not None:
            return self._noms
        from src.agent.graph_context import media_object_names

        noms = frozenset(media_object_names())
        logger.info("Proxy média : %d objets autorisés.", len(noms))
        if noms:
            self._noms = noms
        return noms

    def cache_clear(self) -> None:
        self._noms = None


_allowed_objects = _ObjetsAutorises()

# Quel élément porte quel objet : ce lien ne change pas, le DROIT de lire l'élément si,
# et lui n'est jamais gardé en mémoire.
_porteurs: dict[str, set[str]] = {}


def objet_permis(object_name: str) -> bool:
    """La personne peut-elle voir cette image ? Il faut le droit sur TOUS ses documents."""
    global _porteurs
    from src.agent.graph_context import element_permis, elements_par_objet

    if object_name not in _porteurs:
        _porteurs = elements_par_objet()
    porteurs = _porteurs.get(object_name, set())
    return bool(porteurs) and all(element_permis(eid) for eid in porteurs)


def is_allowed(object_name: str) -> bool:
    """L'objet est-il référencé par le graphe ?

    Un objet inconnu déclenche une relecture — un document fraîchement ingéré
    apporte de nouvelles illustrations, et l'agent ne redémarre pas pour
    autant. La relecture n'a lieu que sur un échec, donc jamais en régime
    normal.
    """
    if object_name in _allowed_objects():
        return True
    _allowed_objects.cache_clear()
    return object_name in _allowed_objects()


def get_object_bytes(object_name: str) -> bytes | None:
    """Télécharge un objet du bucket. Retourne None si invalide ou introuvable."""
    # Pas de liste de caractères permis : la clé porte le nom du PDF, avec ses espaces
    # et ses apostrophes. Ce qui protège est la liste des objets cités par le graphe.
    if ".." in object_name.split("/") or not object_name.isprintable():
        logger.warning("Chemin d'objet rejeté : %s", object_name[:120])
        return None

    if settings.restrict_media_to_graph and not is_allowed(object_name):
        logger.warning("Objet non référencé par le graphe : %s", object_name[:120])
        return None

    if droits.connexion_active() and not objet_permis(object_name):
        logger.warning("Objet refusé à la personne connectée : %s", object_name[:120])
        return None

    for attempt in (1, 2):
        try:
            return _get_client_s3().get_object(settings.s3_bucket, object_name)
        except Exception:
            # Le client est mis en cache : si le stockage objet a redémarré, il pointe vers
            # une connexion morte. On le recrée et on retente une fois avant
            # de conclure que l'objet est introuvable.
            # Absorption LARGE parce que boto3 sépare les erreurs de l'API des
            # erreurs de transport, sans ancêtre commun. Jamais
            # muette : WARNING au premier essai, pile complète au second.
            if attempt == 1:
                logger.warning("Stockage objet injoignable, recréation du client et nouvel essai.")
                reset_connection()
                continue
            logger.exception("Objet introuvable dans le stockage objet : %s", object_name)
            return None
    return None
