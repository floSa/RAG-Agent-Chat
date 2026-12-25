# Audit technologies : RAG-Agent-Chat

Date : 2026-11-04. Ce n'est pas un avis juridique ; les points ⚖️ sont à faire valider par un juriste.

**Méthode.** Licences, dates et statuts vérifiés en direct (PyPI, GitHub, Hugging Face, Docker Hub). Pas de mémoire. Ce qui n'a pas pu être vérifié est listé en section 7.

**Légende.** ✅ OK · ⚠️ OK sous conditions · ❌ bloquant.
**Maintenance.** ACTIF < 6 mois · RALENTI 6 à 18 mois · ABANDONNÉ > 18 mois, archivé ou déprécié.
Un paquet abandonné mais permissif reste utilisable en code fermé : le risque est la sécurité, pas la licence.

---

## 1. Verdict

- ✅ **Aucun bloquant de licence dans le code livrable.** 167 paquets verrouillés : ni GPL, ni LGPL, ni AGPL, ni SSPL. Seuls certifi, tqdm et orjson sont en MPL-2.0 (OK non modifiés).
- ✅ **Le LLM Gemma 4 E4B est en Apache-2.0** (vérifié sur Hugging Face).
- ⚠️ **Les paquets NVIDIA de l'image GPU** (torch +cu130 et 12 paquets `nvidia-*`) demandent une validation ⚖️. Solution simple : build **CPU**.
- ⚠️ **Le reranker mMARCO** a des poids Apache-2.0, mais ses données d'entraînement sont non commerciales ⚖️.
- ⚠️ **NebulaGraph est à l'arrêt** et **rank-bm25 est abandonné** (2022). Les deux sont Apache-2.0.
- ⚠️ **Sécurité :** chromadb 1.5.9 a 5 CVE sans correctif. Le serveur Chroma du compose est en 0.6.3, le client en 1.5.9.

---

## 2. Actions

| Prio | Action | Pourquoi |
|---|---|---|
| **P0** | ⚖️ Valider les conditions NVIDIA, ou livrer l'image agent en CPU (`TORCH_INDEX_URL=…/whl/cpu`) | Redistribution de binaires propriétaires |
| **P0** | ⚖️ Valider le point mMARCO, ou remplacer le reranker (`RERANK_MODEL`, effort S) | Données d'entraînement non commerciales |
| **P0** | Ne pas livrer Nebula Studio, ni exposer les ports internes (Chroma, Nebula) | Abandonné, sans authentification |
| P1 | Chroma serveur → 1.x, suivre les correctifs des 5 CVE. Ne jamais exposer son port | CVE sans correctif |
| P1 | SeaweedFS 3.80 → 4.x ; vLLM 0.29 → 0.32 ; figer le tag Ollama | Versions en retard ou flottantes |
| P1 | `--browser.gatherUsageStats=false` dans `Dockerfile.frontend` | Streamlit envoie des statistiques par défaut |
| P1 | Mettre à jour les paquets avec correctif (voir 4) | 13 paquets touchés |
| P1 | Plan de sortie de NebulaGraph, avec RAG-Ingestion-Pipeline | Stores partagés |
| P2 | rank-bm25 → bm25s | Abandonné |
| P2 | Retirer streamlit de l'image agent ; installer depuis `uv.lock` | Image alourdie, transitifs non figés |
| P2 | SDK de l'ancien stockage objet → boto3 ; mises à jour majeures (sentence-transformers 6.x…) | Entretien |
| P2 | Joindre les mentions : MPL-2.0, OFL-1.1 (polices), Apache-2.0 | Obligations de licence |

---

## 3. Dépendances directes

| Composant | Rôle | Version → dernière | Maintenance | Licence | Verdict |
|---|---|---|---|---|---|
| fastapi | API | 0.141.1 → 0.162.0 | ACTIF | MIT | ✅ |
| uvicorn | ASGI | 0.52.1 → 0.54.0 | ACTIF | BSD-3-Clause | ✅ |
| python-multipart | Formulaires | 0.0.32 → 0.0.33 | ACTIF | Apache-2.0 | ✅ |
| sse-starlette | SSE | 3.4.6 → 3.6.0 | ACTIF | BSD-3-Clause | ✅ |
| streamlit | Front | 1.60.0 → 1.66.1 | ACTIF | Apache-2.0 | ✅ (télémétrie à couper) |
| langgraph | Boucle agent | 1.2.10 → 1.2.19 | ACTIF | MIT | ✅ (éditeur LangChain Inc.) |
| langchain-core | Primitives | 1.5.3 → 1.7.4 | ACTIF | MIT | ✅ |
| langgraph-checkpoint-sqlite | Checkpoints | 3.1.1 → 3.1.3 | ACTIF | MIT | ✅ |
| chromadb | Client vectoriel | 1.5.9 (2026-05-05) | RALENTI (183 j) | Apache-2.0 | ⚠️ 5 CVE sans correctif |
| sentence-transformers | Embeddings, reranker | 5.6.1 → 6.2.0 | ACTIF | Apache-2.0 | ✅ |
| **nebula3-python** | Client graphe | 3.8.3 (2024-10-22) | **ABANDONNÉ** | Apache-2.0 | ⚠️ |
| SDK de l'ancien stockage objet | Client S3 | 7.2.20 (2025-11) | RALENTI | Apache-2.0 | ✅ |
| **rank-bm25** | BM25 en mémoire | 0.2.2 (2022-02-16) | **ABANDONNÉ** | Apache-2.0 | ⚠️ |
| jinja2 | Gabarits de prompts | 3.1.6 (2025-03) | Mature, sans release récente | BSD | ✅ |
| httpx | HTTP | 0.28.1 (2024-12) | Sans release récente, dépôt actif | BSD-3-Clause | ✅ |
| pydantic, pydantic-settings | Validation, config | 2.13.4, 2.14.2 | ACTIF | MIT | ✅ |
| aiosqlite | SQLite async | 0.22.1 (2025-12) | RALENTI | MIT | ✅ |
| anyio | Concurrence | `>=4.1.0,<5` (lock 4.14.2) | ACTIF | MIT | ✅ |

**Dev, non livré :** ruff, mypy, pytest, pre-commit, PyYAML : MIT. pytest-asyncio, pip-audit : Apache-2.0. Python 3.12 : support jusqu'au 2028-10-31.

---

## 4. Transitifs à connaître

| Paquet | Licence | Conséquence |
|---|---|---|
| torch 2.13.0 (+cu130) | Apache-2.0, BSD, MIT, BSL-1.0… | Image GPU lourde. Variante CPU possible. |
| nvidia-cublas, cuda-cupti, cuda-nvrtc, cuda-runtime, cufft, curand, cusolver, cusparse, nvjitlink, nvtx | NVIDIA propriétaire | ⚠️ OK on-prem sous conditions (fonction additionnelle, accès exclusif, fichiers non modifiés, pas de distribution seule). SaaS : pas de distribution. |
| nvidia-cudnn-cu13, nvidia-nccl-cu13 | Non déclarée sur PyPI | ⚖️ À confirmer |
| nvidia-cufile, nvshmem, cusparselt | NVIDIA propriétaire | ⚖️ Non vérifiés. Éviter via le build CPU. |
| certifi, tqdm, orjson | MPL-2.0 | ✅ non modifiés |
| pycryptodome | BSD-2 AND Unlicense AND MIT | ✅ (tiré par le SDK de l'ancien stockage objet) |
| pillow, gitpython, pydeck, pandas, pyarrow, altair | MIT-CMU, BSD, Apache | Tirés par streamlit, inutiles dans l'image agent, portent les CVE |

**Assets du front :** aucun JS, CSS ni CDN propre à l'appli. Le wheel streamlit embarque Source Sans/Code (OFL-1.1) et Material Symbols (Apache-2.0). Polices KaTeX : licence non vérifiée.

**`pip-audit` sur le lock (167 paquets) :**

| Paquet | Vulnérabilités | Correctif |
|---|---|---|
| **chromadb 1.5.9** | 5 | **aucun** |
| pillow 12.3.0 | 39 | 13.0.0 |
| gitpython | 25 | 3.1.60 ou plus |
| filelock | 12 | 4.0.9 ou 4.2.1 |
| aiohttp 3.14.3 | 8 | 3.14.4 |
| oauthlib | 3 | 4.0.0 |
| urllib3 | 3 | 2.8.0 |
| certifi, h2, langgraph-sdk | 2 chacun | 2026.10.18, 4.4.1, 0.4.6 |
| multidict, opentelemetry-api, setuptools | 1 chacun | 6.9.1, 1.45.1, 84.1.0 |

Exploitabilité réelle non analysée. L'image agent installe `requirements.txt`, pas `uv.lock`.

---

## 5. Modèles ML

Un seul LLM sert la génération, la réécriture de requête et la traduction. Embeddings et reranker tournent en local.

| Modèle | Rôle | Licence des poids | Dernière MAJ | Verdict |
|---|---|---|---|---|
| `google/gemma-4-E4B-it-qat-w4a16-ct` | LLM | **Apache-2.0** | 2026-07-20 | ✅ SaaS et on-prem |
| `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` | Embeddings 384 dim | Apache-2.0 | 2026-01-28 | ✅ (données d'entraînement non vérifiées) |
| `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` | Reranker | Apache-2.0 | 2025-04-15 | ⚖️ Entraîné sur mMARCO, traduction de MS MARCO « non-commercial research only » |

- **Alternatives LLM :** gemma-4-12B-it (Apache-2.0), Qwen3.
- **Alternatives reranker (Apache-2.0) :** bge-reranker-v2-m3, Qwen3-Reranker-0.6B, mxbai-rerank-base-v2, gte-multilingual-reranker-base. Leurs jeux d'entraînement n'ont pas été vérifiés.
- **Alternatives embeddings :** bge-m3 (MIT), multilingual-e5-base (MIT), Qwen3-Embedding-0.6B (Apache-2.0). Changer = réindexation complète côté Ingestion.
- ❌ **À éviter :** jina-reranker-v2 et jina-embeddings-v3 (CC-BY-NC-4.0). embeddinggemma-300m (licence « gemma », gated).
- Les variantes « abliterated » ne sont pas déployées ; le code (`src/api/main.py:756-802`) les refuse.
- **On-prem hors ligne :** les poids se téléchargent depuis HF au premier lancement. Les embarquer est permis (Apache-2.0, avec le texte de licence).

---

## 6. Images Docker, infra et serveur LLM

| Composant | Version | Dernière | Maintenance | Licence | Risque |
|---|---|---|---|---|---|
| chromadb/chroma (serveur) | 0.6.3 | 1.5.9 | Version figée ancienne | Apache-2.0 | Écart avec le client 1.5.9. CVE-45833 (exécution de code authentifié) et -45830 (authz) sans correctif listé. **Ne pas exposer le port.** |
| nebula-* | **v3.6.0** | v3.8.0 (2024-05-17) | **ABANDONNÉ** | Apache-2.0 | « NebulaGraph 5 » = offre Enterprise commerciale, client séparé incompatible 3.x |
| nebula-graph-studio | v3.8.0 | v3.10.0 | ABANDONNÉ | Apache-2.0 | Ne pas livrer |
| seaweedfs | 3.80 | 4.52 (2026-11-02) | ACTIF | Apache-2.0 | Version vieille de 2 ans |
| postgres:15-alpine | 15 | 15.19 | Support jusqu'au 2027-11-11 | PostgreSQL License | Prévoir 17 ou 18 |
| vllm/vllm-openai | v0.29.0 | v0.32.0 (2026-10-18) | ACTIF | Apache-2.0 | ⚖️ Base `nvidia/cuda` : NVIDIA Deep Learning Container License |
| ollama/ollama | `latest` | 0.40.14 | ACTIF | MIT | Figer le tag |
| Serveur de l'ancien stockage objet | remplacé par SeaweedFS | archivé 2026-04-24 | — | AGPL-3.0 | Retrait justifié |

**Licence du conteneur NVIDIA (vLLM) :** elle autorise le déploiement pour offrir un service à des tiers sans distribuer le conteneur. Elle interdit de distribuer le conteneur seul et de le sous-licencier. Mon évaluation : livrer l'image vLLM telle quelle est interdit ; elle n'est licite que dans une offre qui lui ajoute une fonction substantielle, ou si le client la télécharge lui-même ⚖️.

---

## 7. Alternatives

### NebulaGraph (parcours parent/enfant dans `graph_context.py`)

Apache-2.0 : utilisable en code fermé. Palier sans migration : v3.8.0, figer, isoler, retirer Studio.

| Alternative | Licence | Dernière release | Effort | Limites |
|---|---|---|---|---|
| **PostgreSQL + CTE récursives** | PostgreSQL License | 18.6 | M | Suffit pour des arbres. Déjà dans la pile. Pas de langage de graphe. |
| ArcadeDB | Apache-2.0 | 26.10.2 (2026-10-15) | M-L | Jeune |
| LadybugDB (fork de Kuzu) | MIT | v0.22.1 (2026-10-28) | M-L | Embarqué, projet jeune |
| Apache AGE | Apache-2.0 | v1.8.0-rc0 (2026-07) | M | Releases en RC |
| ❌ Neo4j Community | GPL-3.0 | n/a | M-L | GPL sur le serveur livré |
| ❌ Memgraph | BSL 1.1 | v3.14.0 | M-L | Interdit d'embarquer ou distribuer |
| ❌ FalkorDB | SSPLv1 | v6.0.3 | M-L | SSPL non OSI : bloque le SaaS |
| ❌ Kuzu | MIT | 0.11.3 | n/a | **Archivé** |

### rank-bm25 (`src/agent/lexical.py`)

| Alternative | Licence | Dernière release | Effort | Limites |
|---|---|---|---|---|
| **bm25s** | MIT | 0.3.16 (2026-10-28) | S | Vérifier la tokenisation française |
| tantivy-py | MIT | 0.27.0 (2026-10-22) | M | Plus lourd |
| Copie interne de BM25Okapi | Apache-2.0 | n/a | S | Permis avec mentions |
| pyserini | Apache-2.0 | 2.4.0 | L | Java : disproportionné |

### Front (seulement si marque blanche voulue)

| Alternative | Licence | Effort | Limites |
|---|---|---|---|
| Gradio 6.31.0 | Apache-2.0 | M | Peu personnalisable |
| Reflex 0.10.1, NiceGUI 3.19.0 | Apache-2.0, MIT | L | Contrôle total |
| React maison | n/a | L | |
| ❌ Chainlit | Apache-2.0 | n/a | Dépôt archivé |
| ❌ Open WebUI | BSD-3 modifiée | n/a | Branding non retirable au-delà de 50 utilisateurs |

### Autres

| Sujet | Alternative | Note |
|---|---|---|
| SDK de l'ancien stockage objet | boto3 (Apache-2.0, 1.43.123), effort S | Retire pycryptodome |
| LangGraph / LangChain | PydanticAI (MIT), LlamaIndex (MIT), code maison, effort L | Pas de problème de licence ; seulement le couplage éditeur |

---

## 8. À valider et non vérifié

**⚖️ Juriste :** NVIDIA (image agent et image vLLM) · mMARCO · distribution des images Debian.

**Non vérifié :**
- Aucune image Docker tirée ni inspectée.
- Texte intégral des EULA NVIDIA pour cuDNN, cuFile, NVSHMEM, cuSPARSELt, NCCL.
- Données d'entraînement du MiniLM et des rerankers alternatifs.
- Licence des polices KaTeX.
- Exploitabilité réelle des CVE.
- Correspondance exacte entre `requirements.txt` (image) et `uv.lock` (audité).
- Traçage LangSmith actif ou non.
- Fichier `LICENSE` du projet : non vérifié.
