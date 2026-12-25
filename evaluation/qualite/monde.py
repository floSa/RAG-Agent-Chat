"""Le corpus d'exemple figé, servi à l'agent sans conteneur ni réseau.

L'agent garde son code : seules changent les trois portes par lesquelles il lit
le monde. ChromaDB tourne dans le processus, sur les passages figés. Le graphe est
un petit interprète des requêtes que l'agent écrit. Les deux modèles de recherche
sont, au choix, les vrais ou leurs réponses enregistrées.

Tout ce que l'instantané ne sait pas dire est noté dans `INCONNUS` : la porte
répond alors « non mesurable », jamais « tout va bien ».
"""

import gzip
import hashlib
import json
import re
from pathlib import Path
from typing import Any, cast

import numpy as np

ICI = Path(__file__).parent
TEXTES = ICI / "instantane" / "corpus.json.gz"
NOMBRES = ICI / "instantane" / "modeles.npz"
CORPUS = "exemple"

# Ce que l'agent a demandé et que l'instantané ne contient pas.
INCONNUS: set[str] = set()


class HorsInstantaneError(RuntimeError):
    """L'agent demande ce qui n'a pas été enregistré."""


def empreinte(texte: str) -> str:
    return hashlib.sha256(texte.encode()).hexdigest()[:16]


def _inconnu(quoi: str) -> HorsInstantaneError:
    INCONNUS.add(quoi)
    return HorsInstantaneError(quoi)


def lire() -> dict[str, Any]:
    contenu: dict[str, Any] = json.loads(gzip.decompress(TEXTES.read_bytes()))
    return contenu


# ─── Le graphe ────────────────────────────────────────────────────────────────


class _Valeur:
    """Ce que `graph_context` lit d'une valeur NebulaGraph."""

    def __init__(self, brut: Any) -> None:
        self.brut = brut

    def is_string(self) -> bool:
        return isinstance(self.brut, str)

    def is_int(self) -> bool:
        return isinstance(self.brut, int)

    def is_null(self) -> bool:
        return self.brut is None

    def is_vertex(self) -> bool:
        return isinstance(self.brut, _Noeud)

    def as_string(self) -> Any:
        return self.brut

    as_int = as_node = as_string


class _Noeud:
    def __init__(self, tag: str, proprietes: dict[str, Any]) -> None:
        self._tag, self._proprietes = tag, proprietes

    def tags(self) -> list[str]:
        return [self._tag]

    def properties(self, tag: str) -> dict[str, _Valeur]:
        return {c: _Valeur(v) for c, v in self._proprietes.items()}


class _Resultat:
    def __init__(self, colonnes: list[str], lignes: list[list[Any]]) -> None:
        self._colonnes, self._lignes = colonnes, lignes

    def is_succeeded(self) -> bool:
        return True

    def row_size(self) -> int:
        return len(self._lignes)

    def keys(self) -> list[str]:
        return self._colonnes

    def row_values(self, i: int) -> list[_Valeur]:
        return [_Valeur(v) for v in self._lignes[i]]


_VIDS = re.compile(r'"([^"]*)"')
_COLONNE = re.compile(
    r"(src\(edge\)|dst\(edge\)|properties\(edge\)\.sequence|properties\(\$\$\)\.\w+) AS (\w+)"
)
_BORNE = re.compile(r"WHERE properties\(edge\)\.sequence ([<>]) (-?\d+)")
_ORDRE = re.compile(r"\| ORDER BY \$-\.seq (ASC|DESC)")
_LIMITE = re.compile(r"\| LIMIT (\d+)")
_PARCOURS = re.compile(
    r'GO FROM "[^"]*"(?:, "[^"]*")* OVER (\w+)( REVERSELY)?( WHERE [^|]*?)? YIELD '
)


class Graphe:
    """Interprète les requêtes de `graph_context` : FETCH, GO, SHOW EDGES. Rien d'autre."""

    def __init__(self, noeuds: dict[str, Any], aretes: dict[str, list[list[Any]]]) -> None:
        self.noeuds, self.aretes = noeuds, aretes
        self.sortantes: dict[tuple[str, str], list[list[Any]]] = {}
        self.entrantes: dict[tuple[str, str], list[list[Any]]] = {}
        for nom, liste in aretes.items():
            for arete in liste:
                self.sortantes.setdefault((nom, arete[0]), []).append(arete)
                self.entrantes.setdefault((nom, arete[1]), []).append(arete)

    def execute(self, nql: str) -> _Resultat:
        nql = " ".join(nql.split())
        if nql == "SHOW EDGES;":
            return _Resultat(["Name"], [[nom] for nom in self.aretes])
        if nql.startswith("FETCH PROP ON * ") and nql.endswith(" YIELD vertex AS node;"):
            vids = _VIDS.findall(nql)
            return _Resultat(
                ["node"], [[_Noeud(*self.noeuds[v])] for v in vids if v in self.noeuds]
            )
        parcours = _PARCOURS.match(nql)
        if not parcours or parcours[1] not in self.aretes:
            raise _inconnu(f"requête au graphe : {nql[:90]}")
        depart = _VIDS.findall(nql[: parcours.end()])
        cote = self.entrantes if parcours[2] else self.sortantes
        aretes = [a for v in depart for a in cote.get((parcours[1], v), [])]
        borne = _BORNE.search(nql)
        if parcours[3] and not borne:
            raise _inconnu(f"condition au graphe : {parcours[3]}")
        if borne:
            limite = int(borne[2])
            aretes = [a for a in aretes if (a[2] < limite if borne[1] == "<" else a[2] > limite)]
        if ordre := _ORDRE.search(nql):
            aretes = sorted(aretes, key=lambda a: a[2], reverse=ordre[1] == "DESC")
        if combien := _LIMITE.search(nql):
            aretes = aretes[: int(combien[1])]
        colonnes = _COLONNE.findall(nql)
        return _Resultat(
            [nom for _, nom in colonnes],
            [[self._lire(quoi, a) for quoi, _ in colonnes] for a in aretes],
        )

    def _lire(self, quoi: str, arete: list[Any]) -> Any:
        if quoi == "src(edge)":
            return arete[0]
        if quoi == "dst(edge)":
            return arete[1]
        if quoi == "properties(edge).sequence":
            return arete[2]
        return self.noeuds[arete[1]][1].get(quoi.rpartition(".")[2])


# ─── Les deux modèles de recherche, enregistrés ───────────────────────────────


class ModelesFiges:
    """Ce que les vrais modèles ont répondu, pour les questions connues.

    La note de reclassement est enregistrée pour TOUS les passages, pas seulement
    pour ceux que la référence remontait : une version qui cherche autrement reste
    mesurable. Un texte ou un modèle jamais vus lèvent `HorsInstantaneError`.
    """

    def __init__(self) -> None:
        with np.load(NOMBRES) as n:
            self.noms = {"embedding": str(n["nom_embedding"]), "reranker": str(n["nom_reranker"])}
            self.vecteurs, self.notes = n["vecteurs"], n["notes"]
            self.questions = {str(q): i for i, q in enumerate(n["questions"])}
            self.passages = {str(p): i for i, p in enumerate(n["passages"])}

    def _question(self, texte: str) -> int:
        i = self.questions.get(empreinte(texte))
        if i is None:
            raise _inconnu(f"question jamais encodée : {texte[:60]}")
        return i

    def _verifier(self, role: str, nom: str) -> None:
        if nom != self.noms[role]:
            raise _inconnu(f"modèle « {role} » jamais enregistré : {nom}")

    def embedding(self, nom: str, **_: Any) -> "_Encodeur":
        self._verifier("embedding", nom)
        return _Encodeur(self)

    def reranker(self, nom: str, **_: Any) -> "_Reclasseur":
        self._verifier("reranker", nom)
        return _Reclasseur(self)


class _Encodeur:
    device = "figé"

    def __init__(self, figes: ModelesFiges) -> None:
        self._f = figes

    def encode(self, texte: str) -> Any:
        return self._f.vecteurs[self._f._question(texte)]


class _Reclasseur:
    device = "figé"

    def __init__(self, figes: ModelesFiges) -> None:
        self._f = figes

    def predict(self, paires: list[list[str]]) -> Any:
        notes = []
        for question, passage in paires:
            colonne = self._f.passages.get(empreinte(passage))
            if colonne is None:
                raise _inconnu("texte de passage jamais reclassé : sa mise en forme a changé")
            notes.append(self._f.notes[self._f._question(question), colonne])
        return np.array(notes, dtype=np.float32)


# ─── Le branchement ───────────────────────────────────────────────────────────


class _Client:
    """`chromadb.HttpClient`, qui rend la collection en mémoire."""

    def __init__(self, collection: Any) -> None:
        self._collection = collection

    def get_collection(self, _nom: str) -> Any:
        return self._collection


def ouvrir_chroma(contenu: dict[str, Any]) -> Any:
    """La base vectorielle dans le processus, avec les vecteurs de la vraie ingestion."""
    import chromadb
    from chromadb.config import Settings

    with np.load(NOMBRES) as n:
        vecteurs = n["index"]
    client = chromadb.EphemeralClient(settings=Settings(anonymized_telemetry=False))
    collection = client.create_collection(
        CORPUS, metadata=contenu["collection"], embedding_function=None, get_or_create=True
    )
    passages = contenu["passages"]
    if collection.count() == 0:
        collection.add(
            ids=[p["id"] for p in passages],
            documents=[p["texte"] for p in passages],
            metadatas=[p["meta"] for p in passages],
            embeddings=vecteurs,
        )
    return collection


_VRAIS: dict[str, Any] = {}


def installer(figes: bool) -> dict[str, Any]:
    """Branche l'agent déjà importé sur l'instantané. Rend son contenu."""
    from src.agent import graph_context as _graphe
    from src.agent import retriever as _recherche

    # Remplacer les attributs d'un module importé est le but même de cette fonction.
    graph_context, retriever = cast(Any, _graphe), cast(Any, _recherche)
    _VRAIS.setdefault("encodeur", retriever.SentenceTransformer)
    _VRAIS.setdefault("reclasseur", retriever.CrossEncoder)

    contenu = lire()
    collection = ouvrir_chroma(contenu)
    retriever.reset_connection()
    retriever.chromadb.HttpClient = lambda **_: _Client(collection)
    graphe = Graphe(contenu["noeuds"], contenu["aretes"])
    graph_context.reset_connection()
    graph_context._get_pool.cache_clear()
    graph_context.SessionPool = lambda *a, **k: _Pool(graphe)
    encodeur, reclasseur = _VRAIS["encodeur"], _VRAIS["reclasseur"]
    if figes:
        modeles = ModelesFiges()
        encodeur, reclasseur = modeles.embedding, modeles.reranker
    retriever.SentenceTransformer = encodeur
    retriever.CrossEncoder = reclasseur
    retriever._get_embedding_model.cache_clear()
    retriever._get_rerank_model.cache_clear()
    return contenu


def modeles_connus(embedding: str, reranker: str) -> bool:
    """La version emploie-t-elle les deux modèles enregistrés ?"""
    with np.load(NOMBRES) as n:
        return (str(n["nom_embedding"]), str(n["nom_reranker"])) == (embedding, reranker)


class _Pool:
    def __init__(self, graphe: Graphe) -> None:
        self.execute = graphe.execute

    def init(self, _config: Any) -> bool:
        return True
