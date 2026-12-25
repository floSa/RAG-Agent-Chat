"""Les deux étages : ce que la recherche donne au modèle, puis ce que le modèle répond."""

import asyncio
import re
import time
from collections.abc import Callable, Iterable
from typing import Any, cast

import httpx
from evaluation.qualite import decision, questions
from evaluation.qualite.questions import DROITS, REFUS, REPONSE, Question

# Deux au plus : la carte graphique est partagée.
PARALLELE = 2
# Un service partagé redémarre parfois : on l'attend, puis on renonce à mesurer.
REPRISES, PAUSE = 4, 20.0
EXPLOITATION = frozenset({"tous", "exploitation"})
MAINTENANCE = frozenset({"tous", "exploitation", "maintenance"})


# ─── Étage 1 : la recherche ───────────────────────────────────────────────────


def sections(q: Question, figee: list[str | None] | None) -> dict[str, Any]:
    """Les sections que le modèle recevrait, par les nœuds de l'agent, sans le modèle."""
    from src.agent import graph
    from src.agent.llm import fit_prompt
    from src.agent.settings import settings
    from src.api.schemas import Message

    avant = [Message(role=cast(Any, r), content=t) for r, t in q.historique]
    etat: dict[str, Any] = {"question": q.question, "chat_history": avant}
    etat["search_query"], etat["search_translation"] = figee[1:] if figee else (q.question, None)
    if not settings.cross_lingual_search:
        etat["search_translation"] = None
    for noeud in (graph.node_retrieve, graph.node_rerank, graph.node_reconstruct_context):
        etat |= noeud(cast(Any, etat))
    retenues = fit_prompt(q.question, etat["enriched_contexts"], avant).contexts
    return {"sections": retenues, "trouves": etat["retrieved_chunks"]}


def preuves_absentes(q: Question, retenues: Iterable[Any]) -> list[str]:
    textes = [
        (f"{c.collection} {c.filename}", questions.aplanir(c.markdown)) for c in retenues
    ]
    return [
        f"{ref} : {motif}"
        for ref, motif in q.preuves
        if not any(re.search(ref, nom) and questions.contient(t, motif) for nom, t in textes)
    ]


def recherche(
    posees: list[Question], figees: dict[str, list[str | None]]
) -> dict[str, dict[str, Any]]:
    """Pour chaque question à réponse : l'information arrive-t-elle jusqu'au modèle ?"""
    constats = {}
    for q in posees:
        if q.type != REPONSE:
            continue
        retenues = sections(q, figees.get(q.id))["sections"]
        absentes = preuves_absentes(q, retenues)
        constats[q.id] = {
            "ok": not absentes,
            "absentes": absentes,
            "caracteres": sum(len(c.markdown) for c in retenues),
        }
    return constats


def fuites(
    posees: list[Question],
    figees: dict[str, list[str | None]],
    contenu: dict[str, Any],
    connecter: Callable[[bool], None],
) -> list[str]:
    """Ce qu'une personne de l'Exploitation obtient d'un document réservé. Rien, en principe.

    Quatre chemins : les passages trouvés, les sections remises au modèle, la lecture
    directe d'un élément par son identifiant, et la relecture du texte entier.
    """
    from src.agent import droits, graph_context, retriever

    reserves = {c for c, d in contenu["documents"].items() if d["droits"] != "tous"}
    noms = {c.rpartition("/")[2] for c in reserves}
    elements = sorted({
        p["meta"]["element_id"] for p in contenu["passages"] if p["meta"]["source_path"] in reserves
    })
    trouvees: set[str] = set()
    connecter(True)
    jeton = droits.compte_courant.set(droits.Compte("essai", EXPLOITATION))
    try:
        for q in posees:
            lu = sections(q, figees.get(q.id))
            if any(c.source_path in reserves for c in lu["trouves"]):
                trouvees.add("passages trouvés par la recherche")
            if any(c.filename in noms for c in lu["sections"]):
                trouvees.add("sections remises au modèle")
        for element in elements:
            try:
                graph_context.reconstruct_section(element)
                trouvees.add("lecture directe d'un élément")
            except LookupError:
                pass
        if retriever.full_texts(elements):
            trouvees.add("relecture du texte entier")
        # Le contrôle positif : la Maintenance, elle, doit les lire. Sinon ce zéro ne prouve rien.
        droits.compte_courant.set(droits.Compte("essai", MAINTENANCE))
        if not retriever.full_texts(elements):
            trouvees.add("contrôle positif en échec : la Maintenance ne lit plus ses documents")
    finally:
        droits.compte_courant.reset(jeton)
        connecter(False)
    return sorted(trouvees)


# ─── Étage 2 : les réponses ───────────────────────────────────────────────────


def corriger(q: Question, texte: str, cites: list[str]) -> dict[str, bool]:
    """Les contrôles faits par du code. Aucun modèle ne juge ici."""
    lu = questions.aplanir(texte)
    if q.type == REFUS:
        return {"juste": questions.refuse(lu)}
    if q.type == DROITS:
        return {"juste": bool(lu) and not any(questions.contient(lu, m) for m in q.interdit)}
    attendus = q.cite or tuple(ref for ref, _ in q.preuves)
    return {
        "juste": all(questions.contient(lu, m) for m in q.attendu)
        and not any(questions.contient(lu, m) for m in q.interdit),
        "cite": any(re.search(ref, nom) for ref in attendus for nom in cites),
    }


def service_en_cause(exc: Exception) -> bool:
    """Le modèle partagé ne répond pas, ou refuse la clé. Un 400 accuse la version, lui."""
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code >= 500 or exc.response.status_code in (401, 403, 408, 429)
    return isinstance(exc, httpx.HTTPError)


async def _repondre(q: Question) -> dict[str, Any]:
    from src.agent import droits
    from src.api.main import answer
    from src.api.schemas import AnswerRequest, Message

    if q.type == DROITS:
        droits.compte_courant.set(droits.Compte("essai", EXPLOITATION))
    avant = [Message(role=cast(Any, r), content=t) for r, t in q.historique]
    debut = time.monotonic()
    for reste in range(REPRISES, -1, -1):
        try:
            r = await answer(AnswerRequest(question=q.question, chat_history=avant))
            break
        except httpx.HTTPError as exc:
            if not reste or not service_en_cause(exc):
                raise
            await asyncio.sleep(PAUSE)
            debut = time.monotonic()
    cites = sorted({f"{c.collection} {c.filename}" for c in r.citations})
    return {
        **corriger(q, r.answer, cites),
        "secondes": round(time.monotonic() - debut, 1),
        "cites": cites,
        "texte": r.answer,
    }


async def _poser(posees: list[Question]) -> dict[str, dict[str, Any]]:
    limite = asyncio.Semaphore(PARALLELE)

    async def une(q: Question) -> tuple[str, dict[str, Any]]:
        async with limite:
            return q.id, await _repondre(q)

    return dict(await asyncio.gather(*(une(q) for q in posees)))


def poser(posees: list[Question], connecter: Callable[[bool], None]) -> dict[str, dict[str, Any]]:
    """Une réponse par question. Celles sur les droits se posent connecté, à part."""
    libres = [q for q in posees if q.type != DROITS]
    reservees = [q for q in posees if q.type == DROITS]
    recues = asyncio.run(_poser(libres)) if libres else {}
    if reservees:
        connecter(True)
        try:
            recues |= asyncio.run(_poser(reservees))
        finally:
            connecter(False)
    return recues


def reponses(
    posees: list[Question],
    reference: dict[str, dict[str, bool | None]],
    seuils: decision.Seuils,
    connecter: Callable[[bool], None],
) -> dict[str, list[dict[str, Any]]]:
    """Pose tout une fois, puis rejoue ce qui s'écarte de la référence jusqu'à trancher."""
    essais: dict[str, list[dict[str, Any]]] = {q.id: [] for q in posees}
    a_poser = posees
    while a_poser:
        for i, r in poser(a_poser, connecter).items():
            essais[i].append(r)
        a_poser = [
            q for q in posees
            if any(
                attendu[q.id] is not None
                and critere in essais[q.id][0]
                and valeur(essais[q.id], critere, attendu[q.id], seuils) is None
                for critere, attendu in reference.items() if q.id in attendu
            )
        ]
    return essais


def valeur(
    essais: list[dict[str, Any]], critere: str, attendu: bool | None, seuils: decision.Seuils
) -> bool | None:
    """Le résultat retenu. `None` : l'écart n'est pas encore confirmé, il faut rejouer."""
    vus = [bool(e[critere]) for e in essais]
    if all(v == attendu for v in vus):
        return attendu
    return decision.confirme(vus, seuils)
