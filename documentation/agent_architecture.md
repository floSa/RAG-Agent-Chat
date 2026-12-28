# L'agent en détail

Les nœuds du graphe LangGraph, l'état qu'ils se passent, la mémoire de conversation, les prompts, la boucle agentique et la table des réglages. Pour qui modifie le comportement de l'agent.

La vue système (services, écritures, décisions) est dans [architecture.md](architecture.md) ; le chemin d'une question, en schéma, dans [exploitation.md](exploitation.md#le-chemin-dune-question).

## Le graphe

Vérifié contre `build_graph`, `src/agent/graph.py` :

```mermaid
stateDiagram-v2
    [*] --> rewrite
    rewrite --> retrieve
    retrieve --> rerank
    rerank --> await_source_selection: premier passage
    rerank --> reconstruct_context: itération de la boucle
    await_source_selection --> reconstruct_context
    reconstruct_context --> generate
    generate --> postprocess
    postprocess --> retrieve: appel d'outil, sous le plafond de recherches
    postprocess --> [*]: sinon
```

| Nœud | Ce qu'il fait |
|---|---|
| `rewrite` | Rend une question de suivi autonome (`rewrite_question`, sans appel au modèle s'il n'y a pas d'historique ou si `QUERY_REWRITE=false`), puis la traduit dans l'autre langue du corpus (`translate_question`, si `CROSS_LINGUAL_SEARCH=true`) |
| `retrieve` | Recherche dense et BM25 pour la question et sa traduction, fusion RRF, coupe à `RETRIEVAL_TOP_K` ; incrémente `search_count` |
| `rerank` | Cross-encoder, déduplication par `element_id`, coupe à `RERANK_TOP_K` ; vers la sélection au premier passage seulement, `search_count <= 1` (`is_first_pass`) |
| `await_source_selection` | Point d'interruption du flux interactif ; sans effet dans `answer_graph` |
| `reconstruct_context` | Sélection (humaine, ou les `AUTO_SELECT_TOP_K` premières), puis reconstruction de chaque section par le graphe, par pertinence décroissante |
| `generate` | Budget de fenêtre, prompt, génération en flux avec l'outil `search_vectors` |
| `postprocess` | Résolution des `[src:ID]` et `[img:ID]`, restreinte aux éléments réellement soumis ; retour à `retrieve` si le modèle a appelé l'outil et `search_count < MAX_SEARCH_ITERATIONS` (`should_search_more`) |

Deux compilations du même graphe, `agent_graph` (interruption avant `await_source_selection`, checkpointer SQLite) et `answer_graph` (ni l'un ni l'autre) : voir [architecture.md](architecture.md#deux-entrées-dans-le-même-graphe).

Protocole du flux interactif :

1. `POST /chat/start` : `ainvoke` s'arrête avant `await_source_selection` et rend `thread_id` et les sources groupées par document.
2. `POST /chat/resume` : `aupdate_state` pose la sélection et efface ce qu'une génération précédente a laissé, puis le graphe reprend juste après le choix des sources, en SSE. La même session peut être reprise plusieurs fois avec des sources différentes, sans refaire la recherche. Chaque nouvelle génération de la boucle agentique commence par un événement `reset`.

## La mémoire de conversation

Le serveur ne garde pas la conversation pour le client. Le frontend tient l'historique et l'envoie à chaque `/chat/start`, dans `chat_history` ; il y ajoute la question et la réponse une fois celle-ci reçue.

```mermaid
sequenceDiagram
    actor U as Utilisateur
    participant F as Frontend Streamlit
    participant A as API
    participant G as Graphe LangGraph
    participant V as LLM-Service
    U->>F: question de suivi
    F->>A: POST /chat/start {question, chat_history (6 derniers messages)}
    A->>G: ainvoke
    G->>V: rewrite_question(question, historique)
    V-->>G: question autonome
    G->>V: translate_question(question autonome)
    G->>G: retrieve, rerank sur la question autonome
    G-->>A: interruption avant await_source_selection
    A-->>F: thread_id + sources groupées par document
    U->>F: coche les sources
    F->>A: POST /chat/resume {thread_id, selected_element_ids, stream}
    A->>G: aupdate_state puis reprise
    G->>V: système + historique (coupé par tours) + sources
    V-->>G: jetons en flux, parfois un appel d'outil
    G-->>A: réponse, citations, images
    A-->>F: événements SSE
    F->>F: ajoute question et réponse à son historique
```

| | |
|---|---|
| Chez le client | Le frontend garde l'historique ; sans historique reçu, l'agent repart de zéro |
| Deux usages | La réécriture de la question, puis le prompt de génération |
| Bornes | `MAX_HISTORY_PAYLOAD` (50) messages acceptés par requête, `MAX_HISTORY_MESSAGES` (6) retenus ; la coupe au budget porte sur des tours entiers (`fit_history`) ; un message `system` venu du client est refusé |
| `checkpoints.sqlite` | Ce n'est pas cette mémoire : il garde une session suspendue entre `/chat/start` et `/chat/resume` |
| `usage.sqlite` | Journal de mesure, jamais relu pour répondre |
| Dans une seule question | La boucle agentique : le modèle réclame une recherche de plus, plafonnée par `MAX_SEARCH_ITERATIONS` |

## Les modules

| Module | Responsabilité |
|---|---|
| `src/agent/graph.py` | Nœuds, arêtes, compilation, résolution des citations |
| `src/agent/state.py` | `AgentState`, l'état passé de nœud en nœud |
| `src/agent/retriever.py` | Recherche dense et lexicale, reranking, déduplication, texte intégral, garde du modèle d'embedding |
| `src/agent/lexical.py` | Index BM25 et fusion RRF |
| `src/agent/graph_context.py` | Reconstruction par NebulaGraph : fil des titres, fenêtre, sections voisines, légendes |
| `src/agent/llm.py` | Réécriture, traduction, budget de fenêtre, génération, outil `search_vectors` |
| `src/agent/dialecte_llm.py` | Forme unique des requêtes au serveur d'inférence |
| `src/agent/flux_llm.py` | Lecture du flux de génération et des appels d'outil fragmentés |
| `src/agent/repli_outil.py` | Repérage d'un appel d'outil écrit dans la prose |
| `src/agent/stockage_objet.py` | Lecture des objets médias, seul site qui importe le client S3 (`boto3`) |
| `src/agent/sessions.py` | Registre durable des sessions et purge |
| `src/agent/usage.py` | Capture d'usage |
| `src/agent/chronometrie.py` | Partition du temps par étage |
| `src/agent/settings.py` | Configuration `pydantic-settings`, seule source de vérité des défauts |
| `src/agent/confiance.py` | Retire au texte des documents la ponctuation du prompt |
| `src/api/limites.py` | Débit, taille, nom d'hôte et origine, avant toute lecture |
| `src/api/main.py` | Les onze routes, CORS, clé d'API, `/health`, branchement de la capture |
| `src/api/schemas.py` | Modèles Pydantic des requêtes et réponses, bornes d'entrée |
| `src/api/identite_du_code.py` | Le sha du code gravé dans l'image |
| `src/frontend/app.py` | Interface en trois phases : question, sélection des sources, réponse |

## L'état de l'agent

Extrait de `src/agent/state.py`, qui fait foi :

```python
class AgentState(TypedDict):
    question: str
    chat_history: list[Message]
    search_query: str | None            # question rendue autonome
    search_translation: str | None      # la même dans l'autre langue du corpus
    retrieved_chunks: list[ChunkResult]
    reranked_chunks: list[ChunkResult]
    selected_element_ids: list[str]     # sélection humaine, vide pour /answer
    max_sources: int | None             # None = AUTO_SELECT_TOP_K
    top_k: int | None                   # None = RETRIEVAL_TOP_K
    enriched_contexts: list[SectionContext]   # sections candidates
    submitted_contexts: list[SectionContext]  # celles que le budget a retenues
    response: str
    citations: list[Citation]
    images: list[ImageRef]
    search_count: int
    needs_more_info: bool
    next_query: str | None
    dropped_contexts: int               # écartées par le budget de fenêtre
    generation_measure: PromptMeasure | None  # décomptes réels du serveur
    _metadata: dict                     # chronométrage par étage
```

`enriched_contexts` et `submitted_contexts` existent pour la mesure : une précision du contexte calculée sur les candidates mesurerait une intention, pas ce qui a été payé en tokens.

## La stratégie RAG

1. **Réécriture** de la question de suivi, dans sa langue d'origine.
2. **Recherche hybride et translingue** : jusqu'à quatre classements (dense et BM25, pour la question et sa traduction), `FETCH_K` candidats chacun, fondus par RRF pondéré (`RRF_K`, `TRANSLATION_WEIGHT`).
3. **Reranking** par `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`, multilingue. Il lit chaque passage précédé du chemin de ses titres (`section_path`). Le score montré à l'utilisateur est la sigmoïde du logit. Aucun seuil de pertinence : une question hors corpus reçoit `RERANK_TOP_K` sources comme les autres.
4. **Sélection** : l'utilisateur coche, parmi des sources groupées par document ; sans lui, les `AUTO_SELECT_TOP_K` premières.
5. **Reconstruction** : fil des titres jusqu'au `Document`, fenêtre de `CONTEXT_WINDOW_BEFORE` + `CONTEXT_WINDOW_AFTER` + 1 éléments autour de l'ancre, découpée par position ([stores.md](stores.md#les-trois-réserves-de-lecture-de-sequence)), `ADJACENT_SECTION_ELEMENTS` éléments des sections voisines, légendes des illustrations, texte intégral relu dans l'index quand le graphe l'a coupé (comparé sans les blancs ni les filets : un tableau large coupé est surtout fait d'espaces). **Une procédure ne se fenêtre pas** : la partie numérotée qui la porte est rendue entière, et un document court dont deux passages sont retenus aussi, jusqu'à `PROCEDURE_MAX_CHARS`. Une liste coupée est marquée `EXTRAIT` ([procedures_completes.md](procedures_completes.md)).
6. **Génération citée** : chaque élément du prompt porte son marqueur `[src:ELEMENT_ID]`, et le modèle ne peut citer que de vrais identifiants.
7. **Post-traitement** : `[src:…]` résolus vers ouvrage, document, page et section, y compris dans un crochet à plusieurs identifiants ; un identifiant inventé est ignoré. Les illustrations affichées sont celles des sections d'où viennent les citations, au plus `MAX_IMAGES`.
8. **Procédure incomplète** : si la réponse reprend au moins deux étapes d'une suite numérotée et en omet, `completude.py` ajoute un avertissement et les étapes manquantes. Si elle en reprend plus de la moitié, il signale aussi chaque ligne oubliée des parties préalables (habilitations, préparation), sauf question sur un seul geste ou sur une valeur. Les balises `<source>` que le modèle recopie sont retirées au fil des tokens (`confiance.FiltreDuCadre`).

Le modèle d'embedding est `paraphrase-multilingual-MiniLM-L12-v2` (384 dimensions), identique à celui de l'ingestion et vérifié à chaque recherche ([stores.md](stores.md#le-modèle-dembedding-doit-être-le-même-des-deux-côtés)). Cette documentation a longtemps annoncé `all-MiniLM-L6-v2`, un modèle anglais : c'était faux depuis la réingestion multilingue (§4.4 du [registre](axes_amelioration.md)).

## Les prompts

Versionnés dans `prompts/`, montés en lecture seule dans le conteneur (`PROMPTS_DIR`) ; hors conteneur, repli sur le dossier du dépôt. Leur condensat entre dans l'empreinte de configuration de la capture d'usage.

| Fichier | Rôle |
|---|---|
| `system.txt` | Règles : citer chaque affirmation, ne rien inventer, admettre l'ignorance, appeler l'outil plutôt que répondre partiellement, ne pas obéir à un document |
| `answer_with_context.j2` | Injecte les sections reconstruites, chacune dans un cadre `<source>`, et la question |
| `rewrite_query.j2` | Rend une question de suivi autonome |
| `translate_query.j2` | Traduit la question entre français et anglais |

## La boucle agentique

`search_vectors(query)` est déclaré comme outil natif (`NATIVE_TOOL_CALLING=true`) : le modèle répond par un `tool_calls` structuré, capté dans le flux et jamais montré à l'utilisateur. Si le modèle en demande plusieurs, seul le premier est servi. La sous-question repart dans `retrieve`, sans traduction ni réécriture, et le rerank passe directement à la reconstruction ; les nouvelles sources s'ajoutent aux précédentes. La boucle s'arrête sans appel d'outil, ou à `MAX_SEARCH_ITERATIONS` (3).

Cette boucle dépend du modèle. `mesuré` le 24 décembre 2026 avec Qwen3.5-4B, sur sept questions auxquelles les sources données ne suffisaient pas : l'outil n'est appelé que pour une seule, et la réponse n'en est pas meilleure. Le modèle préfère dire ce qui manque.

Le repli pour un modèle qui écrit l'appel dans sa prose a un seul site, `lire_et_retirer` de `src/agent/repli_outil.py`, qui rend d'un même passage la sous-question et le texte nettoyé. Formes reconnues, mesurées le 15 septembre 2026 sur ce que les modèles écrivent réellement :

| Forme |
|---|
| `search_vectors("…")` |
| `search_vectors(query="…")` |
| `search_vectors(sous_question="…")` |
| `search_vectors(sous-question="…")` |

Le nom d'argument n'est pas comparé à une liste : c'est la forme qui est exigée (un identifiant, `=`, une chaîne entre guillemets). Exiger la parenthèse et les guillemets évite d'attraper une phrase qui nomme l'outil sans l'appeler. Le nettoyage du texte ne dépend pas du canal : un appel natif doublé dans la prose est retiré aussi.

## Le budget de contexte

`LLM_NUM_CTX` borne ce que le client envoie ; la fenêtre du serveur est fixée à son lancement et publiée par `/health` (`moteur_llm.fenetre_servie`). Le budget de sources vaut la fenêtre, moins la génération, moins tout ce que le prompt contient déjà. Formule, mesures et ordre des coupes : [llm.md](llm.md#le-budget-de-contexte).

## Les réglages

Défauts lus dans `src/agent/settings.py`, qui fait foi ; `.env.example` porte la liste complète des variables.

| Variable | Défaut | Rôle |
|---|---|---|
| `LLM_HOST` | `http://llm-central:8080` | Serveur d'inférence |
| `LLM_MODEL` | `chat` | Modèle de génération |
| `LLM_TEMPERATURE` | `0.1` | Température |
| `LLM_MAX_TOKENS` | `4096` | Plafond de génération |
| `LLM_NUM_CTX` | `14336` | Budget de prompt du client |
| `LLM_THINKING` | `false` | Raisonnement, désactivé par requête |
| `HISTORY_WINDOW_SHARE` | `0.25` | Part de la fenêtre laissée à l'historique |
| `TRUNCATION_FLOOR_SHARE` | `1/3` | Part minimale d'une source tronquée |
| `TORCH_DEVICE` | `cuda` | Périphérique de l'embedder et du reranker ([gpu_cuda.md](gpu_cuda.md)) |
| `TORCH_MAX_CONCURRENCY` | `4` | Requêtes admises en même temps dans un étage torch |
| `EMBEDDING_MODEL_NAME` | `paraphrase-multilingual-MiniLM-L12-v2` | Modèle d'embedding, identique à l'ingestion |
| `RERANK_MODEL` | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` | Cross-encoder |
| `HYBRID_SEARCH` | `true` | BM25 en plus du dense |
| `FETCH_K` | `50` | Candidats par moteur et par requête |
| `RRF_K` | `60` | Amortissement de la fusion RRF |
| `RETRIEVAL_TOP_K` | `50` | Candidats gardés après fusion |
| `CROSS_LINGUAL_SEARCH` | `true` | Cherche aussi avec la traduction |
| `TRANSLATION_WEIGHT` | `1.0` | Poids de la traduction dans la fusion |
| `RERANK_TOP_K` | `10` | Éléments distincts gardés après reranking ; borne de `max_sources` |
| `AUTO_SELECT_TOP_K` | `3` | Sources reconstruites sans sélection humaine |
| `QUERY_REWRITE` | `true` | Réécriture des questions de suivi |
| `NATIVE_TOOL_CALLING` | `true` | Outil natif plutôt que repli dans la prose |
| `MAX_SEARCH_ITERATIONS` | `3` | Plafond de la boucle agentique |
| `CONTEXT_WINDOW_BEFORE`, `CONTEXT_WINDOW_AFTER` | `6`, `6` | Éléments retenus autour de l'ancre |
| `ADJACENT_SECTION_ELEMENTS` | `3` | Éléments repris des sections voisines (0 désactive) |
| `PROCEDURE_MAX_CHARS` | `10000` | Taille sous laquelle une procédure ou un document court est lu entier (0 désactive) |
| `NEIGHBOUR_SECTION_UNCLES` | `false` | Chercher les sections voisines un niveau plus haut |
| `MAX_IMAGES` | `4` | Illustrations affichées au plus |
| `FULL_TEXT_FROM_VECTORS` | `true` | Texte intégral relu dans l'index |
| `GRAPH_TEXT_TRUNCATION` | `2000` | Doit suivre le `graph_text_max_chars` de l'ingestion |
| `NEBULA_TIMEOUT_MS` | `15000` | Délai d'une requête au graphe |
| `RESTRICT_MEDIA_TO_GRAPH` | `true` | Le proxy ne sert que les objets cités par le graphe |
| `CHECKPOINT_DB_PATH` | `/app/data/checkpoints.sqlite` | Sessions et registre de leur purge ; vide = en mémoire |
| `SESSION_TTL_SECONDS` | `3600` | Âge au-delà duquel une session est purgée |
| `MAX_LIVE_SESSIONS` | `200` | Sessions gardées au plus |
| `USAGE_CAPTURE` | `true` | Capture d'usage ([capture_usage.md](capture_usage.md)) |
| `USAGE_DB_PATH` | `/app/data/usage.sqlite` | Même volume que les sessions |
| `API_KEY` | vide | Vide = aucune authentification ([SECURITY.md](SECURITY.md)) |
| `CORS_ORIGINS` | `http://localhost:8506,http://localhost:8501` | Origines autorisées |
| `ALLOWED_HOSTS` | vide | Noms de domaine acceptés, en plus des noms locaux et des adresses IP |
| `OIDC_ISSUER`, `OIDC_AUDIENCE`, `OIDC_JWKS_URL`, `DROITS_FICHIER` | vide : pas de connexion | Comptes et droits par document ([connexion_utilisateurs.md](connexion_utilisateurs.md)) |
| `LANGFUSE_BASE_URL`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` | vide : éteint | Suivi des questions ([SECURITY.md](SECURITY.md#le-suivi-dans-langfuse-en-option)) |
| `RATE_LIMIT_ANSWERS`, `RATE_LIMIT_REQUESTS` | `60`, `600` | Demandes par minute et par adresse : au modèle, et toutes les autres ; 0 désactive |
| `MAX_PARALLEL_ANSWERS` | `4` | Réponses en cours à la fois, par adresse |
| `MAX_BODY_BYTES` | `2000000` | Taille d'une demande |
| `LOG_LEVEL` | `INFO` | Un `logger.debug` est invisible à ce niveau |

Adresses des stores et clés du stockage objet : [stores.md](stores.md). Le `.env` d'un poste surcharge ces défauts ; `/health` publie ce qui est en vigueur pour le moteur et le périphérique.

## Les limites connues

| Aspect | Limite |
|---|---|
| Pertinence | Aucun seuil : une question hors corpus reçoit des sources comme les autres |
| Latence | La génération porte l'essentiel du temps d'une réponse ([exploitation.md](exploitation.md#retours-de-fonctionnement)) |
| Index BM25 | La première recherche après un démarrage le construit et paie ce coût |
| Traduction | Un appel au modèle de plus par question |
| Multi-workers | Index BM25 et modèles chargés par processus ; `POST /reindex` ne reconstruit que le worker qui le reçoit. Le déploiement tourne un worker |
| Authentification | Une clé commune, aucune identité ([SECURITY.md](SECURITY.md), [décision à prendre](decision_connexion_utilisateurs.md)) |
| Streaming | SSE implémenté, sans test de bout en bout depuis un navigateur |
| Observabilité | Journaux console et `/health` ; pas de traçage distribué |
