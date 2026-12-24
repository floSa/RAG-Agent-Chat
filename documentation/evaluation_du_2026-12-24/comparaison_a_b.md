# Comparaison de deux configurations

Ce rapport compare deux configurations du RAG, évaluées sur le même corpus, avec les mêmes questions. Il répond à une question : **la configuration B fait-elle mieux que la configuration A ?** Il ne dit pas si l'une ou l'autre peut partir en production : c'est le métier qui le décide, à la lecture du rapport d'évaluation de chacune.

|  | A | B |
| --- | --- | --- |
| Configuration | `rag-agent-chat-k3-8bc59844` | `rag-agent-chat-k1-ef4369ef` |
| Réglages | RAG agent, k = 3, découpage RAG-Ingestion-Pipeline (HybridChunker), embeddings paraphrase-multilingual-MiniLM-L12-v2, génération gemma-4-e4b, prompt bf925842, reranker cross-encoder/mmarco-mMiniLMv2-L12-H384-v1, llm temperature 0.1, llm max tokens 4096, llm num ctx 14336, llm thinking non, history window share 0.25, truncation floor share 0.3333333333333333, retrieval top k 50, hybrid search oui, fetch k 50, rrf k 60, rerank top k 10, max search iterations 3, native tool calling oui, query rewrite oui, cross lingual search oui, translation weight 1.0, context window before 6, context window after 6, adjacent section elements 3, neighbour section uncles non, max images 4, full text from vectors oui, graph text truncation 2000, code de l'agent 4196288e | RAG agent, k = 1, découpage RAG-Ingestion-Pipeline (HybridChunker), embeddings paraphrase-multilingual-MiniLM-L12-v2, génération gemma-4-e4b, prompt bf925842, reranker cross-encoder/mmarco-mMiniLMv2-L12-H384-v1, llm temperature 0.1, llm max tokens 4096, llm num ctx 14336, llm thinking non, history window share 0.25, truncation floor share 0.3333333333333333, retrieval top k 50, hybrid search non, fetch k 50, rrf k 60, rerank top k 10, max search iterations 1, native tool calling oui, query rewrite oui, cross lingual search non, translation weight 1.0, context window before 0, context window after 0, adjacent section elements 0, neighbour section uncles non, max images 4, full text from vectors oui, graph text truncation 2000, code de l'agent 4196288e |

**Ce qui change de A à B** : k : 3 → 1; adjacent section elements : 3 → 0; context window after : 6 → 0; context window before : 6 → 0; cross lingual search : oui → non; hybrid search : oui → non; max search iterations : 3 → 1.

## 1. Les scores

Sur les questions de réglage. Un écart plus petit que la marge d'erreur ne prouve rien à lui seul.

| Score | A | B | Écart de A à B | L'écart est-il réel ? |
| --- | --- | --- | --- | --- |
| Passages du métier retrouvés | 76 % | 76 % | aucun | — |
| Bon passage ramené | 65 % | 40 % | −25 points | oui : plus grand que la marge |
| Passages nécessaires ramenés | 46 % | 29 % | −18 points | non prouvé : dans la marge |
| Fuites de droits | 5 | 2 | −3 | — |
| Réponses justes | 87 % | 64 % | −23 points | oui : plus grand que la marge |
| Chiffres exacts | 77 % | 50 % | −27 points | oui : plus grand que la marge |
| Fidélité aux documents | 87 % | 91 % | +4 points | non prouvé : dans la marge |
| Sait dire « je ne sais pas » | 80 % | 80 % | aucun | — |
| Erreurs graves | 3 | 3 | aucun | — |
| Score pondéré | 83 % | 59 % | −25 points | oui : plus grand que la marge |
| Temps de réponse médian | 6,7 s | 5,7 s | −1,1 s | — |
| Coût par question | 0,00 € | 0,00 € | aucun | — |

## 2. Question par question

Une moyenne peut cacher des mouvements : on regarde les questions que B gagne et celles qu'il perd par rapport à A. Le test de McNemar dit si ces mouvements peuvent venir du hasard : au-dessus de 0,05, on ne peut pas l'exclure.

| Score | Questions gagnées par B | Questions perdues par B | Sur | Peut venir du hasard ? |
| --- | --- | --- | --- | --- |
| Bon passage ramené | aucune | Q-015, Q-017, Q-027, Q-056, Q-057 | 20 | oui (p = 0,06) |
| Réponses justes | Q-017 | Q-001, Q-008, Q-015, Q-027, Q-057 | 17 | oui (p = 0,22) |
| Score pondéré | Q-017 | Q-001, Q-004, Q-008, Q-015, Q-027, Q-056, Q-057 | 25 | oui (p = 0,07) |

**Attention** : B perd une ou plusieurs questions de gravité forte (Q-017, Q-056, Q-001, Q-008, Q-004). C'est une régression à regarder avant toute décision, même si la moyenne monte.

## 3. En résumé

Sur le score pondéré, B perd 25 point(s) par rapport à A : 1 question(s) gagnée(s), 7 perdue(s). Cet écart peut venir du hasard : aucune des deux configurations n'est démontrée meilleure.

Le détail de tous les scores est dans `fichiers_techniques/comparaison.json`.
