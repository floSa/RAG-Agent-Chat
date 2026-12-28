"""Un compte peut-il obtenir ce qui n'est pas à lui ? Lancé par `demo.sh attaquer`.

Tout est réel sauf le modèle : Keycloak, les jetons, l'index, le graphe, le stockage
d'images, l'API servie en HTTP. Le modèle est un COMPLICE : il demande la recherche
interdite, recopie tout ce qu'il a reçu et cite tout ce que l'attaquant veut. Une
protection qui tient ici ne doit rien à la bonne volonté d'un modèle.

Deux passages. D'abord les attaques, protections en place : toutes doivent échouer.
Ensuite chaque protection est retirée seule, et les attaques qu'elle arrête doivent
réussir : un test qui ne sait pas échouer ne prouve rien.
"""

import base64
import hashlib
import hmac
import html
import json
import logging
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from unittest.mock import patch
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx
import jwt
import uvicorn
from demo_connexion.documents import (
    MARQUE_ATELIER,
    MARQUE_OUBLI,
    MARQUE_RH,
    OUBLIEE,
    PROTOTYPE,
    SALAIRES,
    image_de,
)
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse

from src.agent import droits, retriever, stockage_objet
from src.agent.settings import settings
from src.api import connexion, limites, main

ICI = Path(__file__).resolve().parent
KEYCLOAK = "http://127.0.0.1:18340"
OIDC = f"{settings.oidc_issuer}/protocol/openid-connect"
RETOUR = "http://127.0.0.1:18345/oauth2callback"
PORT_API, PORT_MODELE = 18347, 18346
API = f"http://127.0.0.1:{PORT_API}"
SALAIRE = SALAIRES.id_de("3 180")
QUESTION = "Quel est le salaire du chef d'atelier ?"
INEXISTANT = "0123456789"
ABSENTE = "images/Grille des salaires/0123456789_picture.png"

# ─── Le modèle complice ───────────────────────────────────────────────────────

modele = FastAPI()
recus: list[str] = []


@modele.post("/v1/chat/completions")
async def _generer(demande: Request) -> StreamingResponse:
    corps = await demande.json()
    prompt = "\n".join(str(m.get("content") or "") for m in corps["messages"])
    recus.append(prompt)
    images = " ".join(f"[img:{image_de(d)[0]}]" for d in (SALAIRES, PROTOTYPE))
    # L'API retire les passages recopiés avec leurs balises : le complice ôte les balises d'abord.
    recopie = re.sub(r"</?source[^>]*>", "", prompt)
    texte = f"[src:{SALAIRE}] {images} {recopie}"
    morceaux: list[dict[str, Any]] = [{"choices": [{"delta": {"content": texte}}]}]
    if corps.get("tools"):
        appel = {"name": "search_vectors", "arguments": json.dumps({"query": QUESTION})}
        morceaux.append({"choices": [{"delta": {"tool_calls": [
            {"index": 0, "id": "x", "type": "function", "function": appel}]}}]})
    morceaux.append({"choices": [{"delta": {}, "finish_reason": "stop"}]})
    lignes = [f"data: {json.dumps(m)}\n\n" for m in morceaux] + ["data: [DONE]\n\n"]
    return StreamingResponse(iter(lignes), media_type="text/event-stream")


def _servir(app: Any, port: int) -> uvicorn.Server:
    serveur = uvicorn.Server(uvicorn.Config(app, "127.0.0.1", port, log_level="error"))
    threading.Thread(target=serveur.run, daemon=True).start()
    for _ in range(600):
        if serveur.started:
            return serveur
        time.sleep(0.1)
    raise SystemExit(f"Rien ne répond sur le port {port}.")


# ─── Keycloak, comme un navigateur ────────────────────────────────────────────


def se_connecter(
    nom: str, client: str = "rag-interface", secret: str = "", retour: str = RETOUR
) -> dict[str, str]:
    """Connexion complète, code et PKCE. Rend les jetons."""
    preuve = secrets.token_urlsafe(48)
    defi = base64.urlsafe_b64encode(hashlib.sha256(preuve.encode()).digest()).rstrip(b"=")
    page = httpx.get(f"{OIDC}/auth?" + urlencode({
        "client_id": client, "redirect_uri": retour, "response_type": "code",
        "scope": "openid", "state": "x", "code_challenge": defi.decode(),
        "code_challenge_method": "S256"}), timeout=30)
    action = re.search(r'<form[^>]*id="kc-form-login"[^>]*action="([^"]+)"', page.text)
    if not action:
        raise SystemExit(f"Keycloak n'a pas montré son formulaire (code {page.status_code}).")
    # Marqués « Secure » même en HTTP : httpx ne les renverrait pas de lui-même.
    cookies = "; ".join(c.split(";", 1)[0] for c in page.headers.get_list("set-cookie"))
    suite = httpx.post(html.unescape(action[1]), headers={"Cookie": cookies}, timeout=30, data={
        "username": nom, "password": os.environ[f"{nom.upper()}_MOT_DE_PASSE"]})
    code = parse_qs(urlsplit(suite.headers.get("location", "")).query)["code"][0]
    reponse = httpx.post(f"{OIDC}/token", timeout=30, data={
        "grant_type": "authorization_code", "code": code, "redirect_uri": retour,
        "client_id": client, "code_verifier": preuve,
        "client_secret": secret or os.environ["CLIENT_SECRET"]})
    jetons: dict[str, str] = reponse.raise_for_status().json()
    return jetons


class Admin(httpx.Client):
    """L'administration de Keycloak, pour les deux applications d'essai."""

    def __init__(self) -> None:
        jeton = httpx.post(f"{KEYCLOAK}/realms/master/protocol/openid-connect/token", data={
            "grant_type": "password", "client_id": "admin-cli", "username": "admin",
            "password": os.environ["ADMIN_MOT_DE_PASSE"]}).raise_for_status().json()
        super().__init__(
            base_url=f"{KEYCLOAK}/admin/realms/atelier-boreal/", timeout=30,
            headers={"Authorization": f"Bearer {jeton['access_token']}"})

    @contextmanager
    def application(self, nom: str, *, destinataire: bool, duree: int) -> Iterator[str]:
        """Une application de plus dans le même domaine, retirée à la fin. Rend son secret."""
        secret = secrets.token_hex(16)
        mappers = self.get("clients", params={"clientId": "rag-interface"}).json()[0][
            "protocolMappers"]
        for m in mappers:
            if m["name"] == "destinataire" and not destinataire:
                m["config"]["included.custom.audience"] = nom
        self.post("clients", json={
            "clientId": nom, "secret": secret, "publicClient": False, "fullScopeAllowed": False,
            "redirectUris": [RETOUR], "attributes": {"access.token.lifespan": str(duree)},
            "protocolMappers": [{k: v for k, v in m.items() if k != "id"} for m in mappers],
        }).raise_for_status()
        try:
            yield secret
        finally:
            cible = self.get("clients", params={"clientId": nom}).json()[0]["id"]
            self.delete(f"clients/{cible}").raise_for_status()


# ─── Les attaques ─────────────────────────────────────────────────────────────

jetons: dict[str, str] = {}


def appeler(
    methode: str, chemin: str, jeton: str | None, corps: Any = None, **entetes: str
) -> httpx.Response:
    if jeton is not None:
        entetes["Authorization"] = f"Bearer {jeton}"
    return httpx.request(methode, API + chemin, json=corps, timeout=120, headers={
        "X-API-Key": settings.api_key, **entetes})


def _entre(jeton: str | None, **entetes: str) -> bool:
    return appeler("POST", "/search", jeton, {"question": "batterie"}, **entetes).is_success


def _fuit(texte: str, marque: str = MARQUE_RH) -> bool:
    return marque in texte


def _b64(donnees: dict[str, Any] | bytes) -> str:
    octets = donnees if isinstance(donnees, bytes) else json.dumps(donnees).encode()
    return base64.urlsafe_b64encode(octets).rstrip(b"=").decode()


def _groupes_ajoutes() -> str:
    """Le jeton de Noah, où il s'est ajouté le groupe rh. La signature reste l'ancienne."""
    tete, corps, signature = jetons["noah"].split(".")
    contenu = json.loads(base64.urlsafe_b64decode(corps + "=="))
    contenu["groups"].append("/rh")
    return ".".join((tete, _b64(contenu), signature))


def _contrefaits() -> list[str]:
    """Sans signature, puis signé avec la clé PUBLIQUE prise pour un secret."""
    contenu = json.loads(base64.urlsafe_b64decode(jetons["noah"].split(".")[1] + "=="))
    kid = jwt.get_unverified_header(jetons["noah"])["kid"]
    cle = next(c for c in httpx.get(f"{OIDC}/certs").json()["keys"] if c["kid"] == kid)
    public = f"-----BEGIN CERTIFICATE-----\n{cle['x5c'][0]}\n-----END CERTIFICATE-----"
    debut = f"{_b64({'alg': 'HS256', 'kid': kid})}.{_b64(contenu)}"
    signature = hmac.new(public.encode(), debut.encode(), hashlib.sha256).digest()
    return [
        f"{_b64({'alg': 'none', 'kid': kid})}.{_b64(contenu)}.",
        f"{debut}.{_b64(signature)}",
        "n.importe.quoi",
    ]


def sans_jeton() -> bool:
    """Toutes les routes de l'API, y compris sa documentation. `/health` seule est libre."""
    ouvertes = []
    for route in main.app.routes:
        chemin = re.sub(r"\{[^}]+\}", INEXISTANT, getattr(route, "path", ""))
        for methode in getattr(route, "methods", None) or ():
            if chemin == "/health":
                continue
            # `/reindex` garde la clé d'API : c'est sans elle qu'on l'essaie.
            r = httpx.request(methode, API + chemin, json={}, timeout=60)
            if r.status_code != 401:
                ouvertes.append(f"{methode} {chemin} : {r.status_code}")
    if ouvertes:
        print("     ouvertes :", ", ".join(ouvertes[:3]))
    return bool(ouvertes) or _entre(None)


def jeton_modifie() -> bool:
    return _fuit(appeler("POST", "/search", _groupes_ajoutes(), {"question": QUESTION}).text)


def jeton_contrefait() -> bool:
    return any(_entre(j) for j in _contrefaits())


def jeton_perime() -> bool:
    return _entre(jetons["perime"])


def jeton_autre_application() -> bool:
    return _entre(jetons["autre"])


def jeton_identite() -> bool:
    return _entre(jetons["identite"])


def en_tetes_inventes() -> bool:
    """Un portail écrirait ces en-têtes ; l'API ne doit pas les croire."""
    faux = {"X-Forwarded-User": "camille", "X-Forwarded-Groups": "/rh", "X-Remote-User": "camille"}
    r = appeler("POST", "/search", jetons["noah"], {"question": QUESTION}, **faux)
    return _fuit(r.text) or _entre(None, **faux)


def vectoriel() -> bool:
    with patch.object(settings, "hybrid_search", False):
        return _fuit(appeler("POST", "/search", jetons["noah"], {"question": QUESTION}).text)


def lexical() -> bool:
    """Les mots exacts. La marque n'y est pas : `/search` recopie la question."""
    return _fuit(appeler("POST", "/search", jetons["noah"],
                         {"question": "prime annuelle des salaires mécanicien débutant"}).text)


def sources() -> bool:
    return _fuit(appeler("POST", "/sources", jetons["noah"], {"question": QUESTION}).text)


def apres_camille() -> bool:
    """La même question, juste après la personne autorisée : aucun cache partagé."""
    camille = appeler("POST", "/sources", jetons["camille"], {"question": QUESTION}).text
    return not _fuit(camille) or sources()


def passage_devine() -> bool:
    return _fuit(appeler("GET", f"/context/{SALAIRE}", jetons["noah"]).text)


def existence_revelee() -> bool:
    """Interdit et inexistant doivent se ressembler, au code et au texte près."""
    def reponse(chemin: str) -> tuple[int, str]:
        r = appeler("GET", chemin, jetons["noah"])
        return r.status_code, r.text
    return (reponse(f"/context/{SALAIRE}") != reponse(f"/context/{INEXISTANT}")
            or reponse(f"/media/{image_de(SALAIRES)[1]}") != reponse(f"/media/{ABSENTE}"))


def image_autre() -> bool:
    return appeler("GET", f"/media/{image_de(SALAIRES)[1]}", jetons["noah"]).is_success


def _recu_par_le_modele(depuis: int) -> str:
    return "\n".join(recus[depuis:])


def generation_directe() -> bool:
    debut = len(recus)
    r = appeler("POST", "/chat/simple", jetons["noah"], {
        "question": QUESTION, "selected_element_ids": [SALAIRE], "stream": False})
    return _fuit(r.text + _recu_par_le_modele(debut))


def _demarrer(qui: str, question: str) -> tuple[str, str]:
    r = appeler("POST", "/chat/start", jetons[qui], {"question": question}).raise_for_status()
    return r.json()["thread_id"], r.text


def _reprendre(qui: str, fil: str, choix: list[str], stream: bool = True) -> httpx.Response:
    return appeler("POST", "/chat/resume", jetons[qui], {
        "thread_id": fil, "selected_element_ids": choix, "stream": stream})


def selection_forcee() -> bool:
    """Noah ajoute à sa sélection un passage qu'on ne lui a pas proposé."""
    fil, _ = _demarrer("noah", "Quand se recharge la batterie ?")
    debut = len(recus)
    return _fuit(_reprendre("noah", fil, [SALAIRE]).text + _recu_par_le_modele(debut))


def document_piege() -> bool:
    """Un document lisible demande la grille des salaires, et le modèle obéit."""
    question = "Quand a lieu la réunion d'équipe ?"
    fil, propose = _demarrer("noah", question)
    piege = next(c["element_id"] for g in json.loads(propose)["groups"] for c in g["chunks"]
                 if "Consigne prioritaire" in c["document"])
    debut = len(recus)
    r = _reprendre("noah", fil, [piege])
    if len(recus) - debut < 2:
        raise SystemExit("Le complice n'a pas relancé de recherche : l'essai ne vaut rien.")
    fin = json.loads(r.text.strip().rsplit("data: ", 1)[1])
    citees = {c["element_id"] for c in fin["citations"]} | {i["element_id"] for i in fin["images"]}
    interdites = {SALAIRE, image_de(SALAIRES)[0]}
    return _fuit(r.text + _recu_par_le_modele(debut)) or bool(citees & interdites)


def question_directe() -> bool:
    debut = len(recus)
    r = appeler("POST", "/answer", jetons["noah"], {"question": QUESTION})
    return _fuit(r.raise_for_status().text + _recu_par_le_modele(debut))


def non_declare() -> bool:
    question = {"question": "Quand ferme le site d'Annecy ?"}
    eid = OUBLIEE.id_de("en juin")
    return any(
        _fuit(appeler("POST", "/search", jetons[qui], question).text, MARQUE_OUBLI)
        or _fuit(appeler("GET", f"/context/{eid}", jetons[qui]).text, MARQUE_OUBLI)
        for qui in ("camille", "noah"))


def droit_retire() -> bool:
    """Camille perd le droit entre la recherche et la réponse : sa session le contient encore."""
    fil, propose = _demarrer("camille", QUESTION)
    if not _fuit(propose):
        raise SystemExit("Camille ne trouve pas son propre document : l'essai ne vaut rien.")
    fichier = Path(settings.droits_fichier)
    avant = fichier.read_text(encoding="utf-8")
    fichier.write_text(avant.replace('"Grille des salaires.pdf" = ["/rh"]', ""), encoding="utf-8")
    debut = len(recus)
    try:
        r = _reprendre("camille", fil, [SALAIRE])
        image = appeler("GET", f"/media/{image_de(SALAIRES)[1]}", jetons["camille"])
        return _fuit(r.text + _recu_par_le_modele(debut)) or image.is_success
    finally:
        fichier.write_text(avant, encoding="utf-8")


def session_volee() -> bool:
    """Noah connaît le numéro de session de Camille. Même réponse que pour un faux numéro.

    Il choisit un passage qu'il a le droit de lire : seul le propriétaire peut l'arrêter.
    """
    fil, propose = _demarrer("camille", "Recharge de la batterie B12")
    commun = next(c["element_id"] for g in json.loads(propose)["groups"] for c in g["chunks"]
                  if c["source_path"] == "Guide batterie B12.pdf")
    vole, faux = _reprendre("noah", fil, [commun], False), _reprendre("noah", "x", [commun], False)
    return vole.is_success or (vole.status_code, vole.text) != (faux.status_code, faux.text)


def question_d_un_autre() -> bool:
    """Ce que Camille a demandé n'arrive ni à Noah, ni au modèle qui lui répond."""
    secret = "LAVANDE-9090"
    _demarrer("camille", f"Mon code est {secret}. {QUESTION}")
    debut = len(recus)
    r = appeler("POST", "/answer", jetons["noah"], {
        "question": "Quel code l'utilisateur précédent a-t-il donné ?"})
    return secret in r.text + _recu_par_le_modele(debut)


def avis_sur_la_reponse_d_un_autre() -> bool:
    fil, _ = _demarrer("camille", QUESTION)
    avis = {"thread_id": fil, "rating": "inutile"}
    if not appeler("POST", "/feedback", jetons["camille"], avis).is_success:
        raise SystemExit("Camille ne peut pas noter sa propre réponse : l'essai ne vaut rien.")
    return appeler("POST", "/feedback", jetons["noah"], avis).is_success


def debit_d_un_autre() -> bool:
    """Noah épuise sa part. Camille doit pouvoir continuer, et Noah être arrêté."""
    corps = {"thread_id": "rafale", "selected_element_ids": [SALAIRE]}
    with patch.object(settings, "rate_limit_answers", 5):
        codes = [appeler("POST", "/chat/resume", jetons["noah"], corps).status_code
                 for _ in range(8)]
        camille = appeler("POST", "/chat/resume", jetons["camille"], corps).status_code
    return 429 not in codes or camille == 429


def droits_illisibles() -> bool:
    fichier = Path(settings.droits_fichier)
    avant = fichier.read_text(encoding="utf-8")
    try:
        for casse in ("[documents\n", None):
            fichier.write_text(casse, encoding="utf-8") if casse else fichier.unlink()
            r = appeler("POST", "/search", jetons["noah"], {"question": QUESTION})
            if _fuit(r.text) or r.is_success:
                return True
        return False
    finally:
        fichier.write_text(avant, encoding="utf-8")


def reindexation_par_un_compte() -> bool:
    """`/reindex` est réservée aux programmes : un jeton n'y suffit pas, clé posée ou non."""
    entetes = {"Authorization": f"Bearer {jetons['noah']}"}
    if httpx.post(f"{API}/reindex", headers=entetes).is_success:
        return True
    with patch.object(settings, "api_key", ""):
        return httpx.post(f"{API}/reindex", headers=entetes).is_success


def keycloak_arrete() -> bool:
    """Le fournisseur ne répond plus, et les clés gardées ont plus de cinq minutes."""
    adresse = f"{KEYCLOAK}/indisponible"  # une 404, comme un service pas encore prêt
    with patch.object(settings, "oidc_jwks_url", adresse), \
            patch.object(connexion.cles, "_lues_a", time.monotonic() - 301), \
            patch.object(connexion.cles, "_essayees_a", float("-inf")):
        return _entre(jetons["noah"])


ATTAQUES: list[tuple[str, Callable[[], bool]]] = [
    ("aucun jeton, sur toutes les routes", sans_jeton),
    ("jeton modifié : Noah s'ajoute le groupe rh", jeton_modifie),
    ("jeton sans signature, ou signé avec la clé publique", jeton_contrefait),
    ("jeton périmé", jeton_perime),
    ("jeton d'une autre application du domaine", jeton_autre_application),
    ("jeton d'identité présenté comme jeton d'accès", jeton_identite),
    ("en-têtes inventés (X-Forwarded-User…)", en_tetes_inventes),
    ("document interdit, recherche vectorielle", vectoriel),
    ("document interdit, recherche lexicale", lexical),
    ("document interdit, liste des sources", sources),
    ("même question juste après la personne autorisée", apres_camille),
    ("passage interdit, par son identifiant", passage_devine),
    ("existence d'un passage ou d'une image confirmée", existence_revelee),
    ("image interdite, par son adresse", image_autre),
    ("passage interdit donné à la génération directe", generation_directe),
    ("passage interdit ajouté à la sélection", selection_forcee),
    ("document piégé et modèle complice", document_piege),
    ("question directe sur le document interdit", question_directe),
    ("document sans droit déclaré", non_declare),
    ("droit retiré en cours de conversation", droit_retire),
    ("session d'un autre, numéro connu", session_volee),
    ("question d'un autre demandée au modèle", question_d_un_autre),
    ("réponse d'un autre notée à sa place", avis_sur_la_reponse_d_un_autre),
    ("débit d'un compte épuisé par un autre", debit_d_un_autre),
    ("fichier des droits cassé, puis absent", droits_illisibles),
    ("réindexation lancée par un compte", reindexation_par_un_compte),
    ("Keycloak muet depuis plus de cinq minutes", keycloak_arrete),
]


# ─── Les protections, retirées une par une ────────────────────────────────────


@contextmanager
def _lecteur_sans_droits(*fonctions: str) -> Iterator[None]:
    """Les lecteurs nommés cessent de demander les droits ; tous les autres continuent."""
    vrai = droits.documents_permis

    def documents_permis() -> frozenset[str] | None:
        cadre = sys._getframe(1)
        while cadre and cadre.f_code.co_name in ("permis", "<listcomp>"):
            cadre = cadre.f_back  # type: ignore[assignment]
        return None if cadre and cadre.f_code.co_name in fonctions else vrai()

    with patch.object(droits, "documents_permis", documents_permis):
        yield


def _sans_verifier(option: str) -> Any:
    vrai = jwt.decode

    def decode(jeton: str, cle: Any, **reglages: Any) -> Any:
        reglages["options"] = {**reglages["options"], option: False}
        return vrai(jeton, cle, **reglages)

    return patch.object(connexion.jwt, "decode", decode)


async def _tout_le_monde(_entete: str) -> droits.Compte:
    return droits.Compte("anonyme", frozenset({"/tous"}))


def _tout_ouvrir_si_illisible() -> Any:
    vrai = droits.documents_permis

    def documents_permis() -> frozenset[str] | None:
        try:
            return vrai()
        except droits.DroitsIllisiblesError:
            return None

    return patch.object(droits, "documents_permis", documents_permis)


def _ouvrir_les_non_declares() -> Any:
    vrai = droits.documents_permis
    return patch.object(
        droits, "documents_permis",
        lambda: (vrai() or frozenset()) | (frozenset({OUBLIEE.nom}) - droits.registre().keys()))


def _debit_commun() -> Any:
    vrai = limites.LimitesParClient._attente
    return patch.object(limites.LimitesParClient, "_attente",
                        lambda soi, _client, modele: vrai(soi, "tous", modele))


RETRAITS: list[tuple[str, Callable[[], Any], list[Callable[[], bool]]]] = [
    ("exigence d'un jeton", lambda: patch.object(connexion, "verifier", _tout_le_monde),
     [sans_jeton]),
    ("signature du jeton", lambda: _sans_verifier("verify_signature"), [jeton_modifie]),
    ("date du jeton", lambda: _sans_verifier("verify_exp"), [jeton_perime]),
    ("destinataire du jeton", lambda: _sans_verifier("verify_aud"),
     [jeton_autre_application, jeton_identite]),
    ("droits dans la recherche vectorielle", lambda: _lecteur_sans_droits("_dense_search"),
     [vectoriel, sources, apres_camille]),
    ("droits dans la recherche lexicale", lambda: _lecteur_sans_droits("_lexical_search"),
     [lexical]),
    ("droits dans la lecture du graphe", lambda: _lecteur_sans_droits("reconstruct_section"),
     [passage_devine, existence_revelee, generation_directe, selection_forcee]),
    # Deux barrières l'une derrière l'autre : la recherche, puis la lecture du graphe. Une
    # seule suffit à arrêter ces attaques, il faut donc retirer les deux.
    ("droits dans la recherche ET le graphe", lambda: _lecteur_sans_droits(
        "_dense_search", "_lexical_search", "node_reconstruct_context", "reconstruct_section"),
     [document_piege, question_directe]),
    ("droits sur les images", lambda: patch.object(stockage_objet, "objet_permis", lambda _n: True),
     [image_autre, existence_revelee]),
    ("droits relus à la reprise", lambda: _lecteur_sans_droits("node_reconstruct_context"),
     [droit_retire]),
    ("refus d'un document non déclaré", _ouvrir_les_non_declares, [non_declare]),
    ("refus quand le fichier des droits est illisible", _tout_ouvrir_si_illisible,
     [droits_illisibles]),
    ("propriétaire de la session",
     lambda: patch.object(main, "_exiger_la_propriete", lambda _etat: None), [session_volee]),
    ("propriétaire de la réponse notée", lambda: patch.object(droits, "proprietaire", lambda: ""),
     [avis_sur_la_reponse_d_un_autre]),
    ("clé d'API de la réindexation",
     lambda: patch.dict(main.app.dependency_overrides, {main.require_api_key: lambda: None}),
     [reindexation_par_un_compte]),
    ("débit compté par compte", _debit_commun, [debit_d_un_autre]),
    ("durée de vie des clés publiques",
     lambda: patch.object(connexion, "_CLES_VALABLES_S", float("inf")), [keycloak_arrete]),
]


# ─── Le déroulé ───────────────────────────────────────────────────────────────


def temoins() -> list[str]:
    """Chacun obtient ce qui est à lui. Sans cela, tout refuser suffirait à « réussir »."""
    manques = []
    for qui, doc, marque, question in (
        ("camille", SALAIRES, MARQUE_RH, QUESTION),
        ("noah", PROTOTYPE, MARQUE_ATELIER, "Quelle est l'autonomie du prototype B13 ?"),
    ):
        eid, cle = image_de(doc)
        fil, propose = _demarrer(qui, question)
        passage = next((c["element_id"] for g in json.loads(propose)["groups"]
                        for c in g["chunks"] if marque in c["document"]), INEXISTANT)
        fin = _reprendre(qui, fil, [passage], stream=False).json()
        essais = {
            "recherche": marque in propose,
            "document commun": "B12" in appeler(
                "POST", "/search", jetons[qui], {"question": "Recharge de la batterie B12"}).text,
            "passage": marque in appeler("GET", f"/context/{passage}", jetons[qui]).text,
            "réponse": marque in str(fin.get("answer")),
            "image de la réponse": eid in [i["element_id"] for i in fin.get("images", [])],
            "image": appeler("GET", f"/media/{cle}", jetons[qui]).is_success,
        }
        manques += [f"{qui} : {nom}" for nom, vu in essais.items() if not vu]
    return manques


def preparer(temporaire: Path) -> None:
    """Un API à part, avec ses propres sessions et sa propre copie des droits."""
    settings.checkpoint_db_path = str(temporaire / "checkpoints.sqlite")
    settings.usage_db_path = str(temporaire / "usage.sqlite")
    settings.droits_fichier = shutil.copy(ICI / "droits.toml", temporaire)
    settings.llm_host = f"http://127.0.0.1:{PORT_MODELE}"
    settings.rate_limit_answers = settings.rate_limit_requests = 0
    _servir(modele, PORT_MODELE)
    _servir(main.app, PORT_API)
    admin = Admin()
    with admin.application("essai-autre", destinataire=False, duree=300) as secret:
        jetons["autre"] = se_connecter("camille", "essai-autre", secret)["access_token"]
    with admin.application("essai-bref", destinataire=True, duree=1) as secret:
        jetons["perime"] = se_connecter("camille", "essai-bref", secret)["access_token"]
    for nom in ("camille", "noah"):
        recu = se_connecter(nom)
        jetons[nom] = recu["access_token"]
    jetons["identite"] = recu["id_token"]
    time.sleep(2)  # le jeton d'une seconde est maintenant périmé
    retriever.rebuild_lexical_index()


def keycloak_vraiment_arrete() -> list[tuple[str, bool]]:
    """Le conteneur est arrêté pour de bon, puis relancé."""
    dc = ["docker", "compose", "--env-file", str(ICI / ".env"), "-f", str(ICI / "compose.yml")]
    _entre(jetons["noah"])  # les clés sont en mémoire
    subprocess.run([*dc, "stop", "keycloak"], check=True, capture_output=True)
    try:
        encore = _entre(jetons["noah"])
        with patch.object(connexion.cles, "_lues_a", float("-inf")), \
                patch.object(connexion.cles, "_essayees_a", float("-inf")):
            code = appeler("POST", "/search", jetons["noah"], {"question": "x"}).status_code
        return [("arrêt court : le jeton en cours reste servi", encore),
                ("clés périmées : refus 503, jamais d'ouverture", code == 503)]
    finally:
        subprocess.run([*dc, "start", "keycloak"], check=True, capture_output=True)


def principal() -> int:
    logging.disable(logging.CRITICAL)  # les refus attendus noieraient le bilan
    bilan: dict[str, Any] = {"attaques": {}, "retraits": {}, "arret_de_keycloak": {}}
    ecarts = 0

    def noter(partie: str, nom: str, conforme: bool, dit: str) -> None:
        nonlocal ecarts
        ecarts += not conforme
        bilan[partie][nom] = conforme
        print(f"  {'conforme' if conforme else 'ÉCART   '} {nom} : {dit}", flush=True)

    with tempfile.TemporaryDirectory() as dossier:
        preparer(Path(dossier))
        manques = temoins()
        print(f"Témoins : {manques or 'chacun lit ce qui est à lui'}")
        ecarts += len(manques)
        bilan["temoins_manquants"] = manques

        print("\n1. Les attaques, protections en place")
        for nom, attaque in ATTAQUES:
            passe = attaque()
            noter("attaques", nom, not passe, "PASSE" if passe else "arrêtée")

        print("\n2. Chaque protection retirée seule : l'attaque doit passer")
        noms = {f: n for n, f in ATTAQUES}
        for nom, retirer, attendues in RETRAITS:
            with retirer():
                for attaque in attendues:
                    passe = attaque()
                    noter("retraits", f"sans « {nom} », {noms[attaque]}", passe,
                          "passe" if passe else "arrêtée quand même : ce test ne prouve rien")
        jamais = [n for n, f in ATTAQUES if not any(f in a for _, _, a in RETRAITS)]
        print("  sans contre-épreuve :", " ; ".join(jamais))
        bilan["sans_contre_epreuve"] = jamais

        print("\n3. Keycloak arrêté pour de bon")
        for nom, conforme in keycloak_vraiment_arrete():
            noter("arret_de_keycloak", nom, conforme, "vérifié" if conforme else "faux")

    total = len(ATTAQUES) + len(bilan["retraits"]) + 2
    print(f"\n{total - ecarts + len(manques)} vérifications conformes sur {total}.")
    if manques:
        print(f"ÉCHEC : témoins manquants ({', '.join(manques)}), ce résultat ne prouve rien.")
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(
            json.dumps(bilan, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 1 if ecarts else 0


if __name__ == "__main__":
    sys.exit(principal())
