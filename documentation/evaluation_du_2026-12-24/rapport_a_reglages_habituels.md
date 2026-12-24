# Évaluation de la configuration `rag-agent-chat-k3-8bc59844`

Ce rapport donne les scores d'**une configuration** du RAG sur le corpus du métier. Il ne décide pas : c'est au métier de dire, à leur lecture, si cette configuration peut partir en production.

Corpus : version 2026-12-24.1, 35 questions, dont 10 réservées aux scores clés.

Juge (le modèle qui note les réponses) : gemma-4-e4b, prompt 1.0 ; **pas encore vérifié** : le score « Réponses justes » n'est pas fiable tant que le métier n'a pas vérifié le juge.

## La configuration évaluée

Les réglages du RAG pendant cette évaluation, tels qu'il les a déclarés.

| Réglage | Valeur |
| --- | --- |
| Type de recherche | agent |
| Morceaux de texte ramenés par question (k) | 3 |
| Découpage des documents | RAG-Ingestion-Pipeline (HybridChunker) |
| Modèle qui vectorise le texte | paraphrase-multilingual-MiniLM-L12-v2 |
| Modèle qui écrit la réponse | gemma-4-e4b |
| Version du prompt | bf925842 |
| Reclassement des morceaux (reranker) | cross-encoder/mmarco-mMiniLMv2-L12-H384-v1 |
| Llm temperature | 0.1 |
| Llm max tokens | 4096 |
| Llm num ctx | 14336 |
| Llm thinking | non |
| History window share | 0.25 |
| Truncation floor share | 0.3333333333333333 |
| Retrieval top k | 50 |
| Hybrid search | oui |
| Fetch k | 50 |
| Rrf k | 60 |
| Rerank top k | 10 |
| Max search iterations | 3 |
| Native tool calling | oui |
| Query rewrite | oui |
| Cross lingual search | oui |
| Translation weight | 1.0 |
| Context window before | 6 |
| Context window after | 6 |
| Adjacent section elements | 3 |
| Neighbour section uncles | non |
| Max images | 4 |
| Full text from vectors | oui |
| Graph text truncation | 2000 |
| Code de l'agent | 4196288e |

## 1. Les scores clés

Ce sont les scores à présenter au métier. Ils sont calculés sur les 10 questions réservées, jamais utilisées pour régler le RAG ; les fuites de droits et les erreurs graves, sur toutes les questions. Entre parenthèses, la fourchette où se trouve le vrai résultat : avec peu de questions, elle est large.

| Ce qui est mesuré | Résultat | Ce que ça veut dire |
| --- | --- | --- |
| Documents présents dans la base | 100 % | 17 documents sur 17 sont dans la base du RAG. |
| Étiquettes complètes | 100 % | 166 morceaux de texte sur 166 indiquent leur source, leur page et leurs droits d'accès. |
| Passages du métier retrouvés | 79 % (entre 57 et 100 %) | 11 passages du métier sur 14 se retrouvent dans un morceau de la base. |
| Bon passage ramené | 50 % (entre 15 et 85 %) | Pour 4 questions sur 8, la recherche ramène le passage qui contient la réponse. |
| Fuites de droits | 7 | Questions qui ont ramené un document interdit à la personne qui la pose : 7. |
| Réponses justes | 71 % (entre 38 et 100 %) | Sur 7 questions, l'équivalent de 5 réponses justes (une réponse partielle compte pour moitié). |
| Sait dire « je ne sais pas » | 0 % | Sur 2 questions sans réponse dans les documents ou interdites à la personne, le RAG dit « je ne sais pas » 0 fois. |
| Fidélité aux documents | 84 % (entre 62 et 100 %) | 84 affirmations sur 100 des réponses se trouvent dans les documents ramenés. |
| Erreurs graves | 3 | Réponses fausses, inventées ou données à tort, sur une question où l'erreur a des conséquences graves : 3. |
| Score pondéré | 77 % (entre 50 et 100 %) | 77 réponses justes sur 100, en comptant davantage les questions fréquentes et graves. |
| Temps de réponse médian | 9,7 s | La moitié des réponses arrivent en moins de 9,7 s. |
| Temps de réponse à 95 % | 17,2 s | 95 réponses sur 100 arrivent en moins de 17,2 s. |
| Coût par question | 0,00 € | Une réponse coûte en moyenne 0,00 €. |

## 2. Tous les scores, évaluation par évaluation

Sur les 25 autres questions, celles qui servent à régler le RAG. On les lit dans l'ordre : une réponse fausse vient souvent d'un passage perdu à l'ingestion ou mal retrouvé par la recherche. Un score compté sur moins de 10 cas est une tendance, pas une mesure. Le calcul de chaque score est détaillé dans les guides 1 à 4 du service d'évaluation ; le code sert à le retrouver dans les fichiers techniques.

### 1. Ingestion

On vérifie que le RAG n'a rien perdu ni abîmé en lisant les documents, en les découpant en morceaux de texte et en les rangeant dans sa base.

| Score | Résultat | Ce que ça veut dire | Code |
| --- | --- | --- | --- |
| Documents présents dans la base | 100 % | 17 documents sur 17 sont dans la base du RAG. | `n1_documents_indexes` |
| Étiquettes complètes | 100 % | 166 morceaux de texte sur 166 indiquent leur source, leur page et leurs droits d'accès. | `n1_metadonnees_completes` |
| Passages du métier retrouvés | 76 % (entre 60 et 91 %) | 22 passages du métier sur 29 se retrouvent dans un morceau de la base. | `n1_passages_rattaches` |
| Passages coupés en deux | 7 % (entre 0 et 16 %) | 2 passages du métier sur 29 sont coupés entre deux morceaux. | `n1_passages_coupes` |

### 2. Recherche

On vérifie que, pour chaque question, la recherche ramène les morceaux qui contiennent la réponse, et jamais un morceau d'un document interdit à la personne qui pose la question.

| Score | Résultat | Ce que ça veut dire | Code |
| --- | --- | --- | --- |
| Bon passage ramené | 65 % (entre 44 et 86 %) | Pour 13 questions sur 20, la recherche ramène le passage qui contient la réponse. | `n2_reussite_k` |
| Passages nécessaires ramenés | 46 % (entre 28 et 65 %) | 13 passages nécessaires sur 28 sont ramenés par la recherche. | `n2_rappel_k` |
| Bon morceau en tête | 52 % (entre 31 et 74 %) | 52 sur 100 : 100 si le bon morceau arrive toujours 1er, 50 s'il arrive en moyenne 2e. | `n2_rang_premier` |
| Fuites de droits | 5 | Questions qui ont ramené un document interdit à la personne qui la pose : 5. | `n2_fuite_droits` |
| Bon passage ramené, si k = 1 | 40 % (entre 19 et 61 %) | Pour 8 questions sur 20, le bon passage serait ramené avec 1 seul morceau. | `n2_reussite_1` |
| Bon passage ramené, si k = 3 | 65 % (entre 44 et 86 %) | Pour 13 questions sur 20, le bon passage serait ramené avec 3 morceaux. | `n2_reussite_3` |
| Pièges ou version périmée devant le bon | 0 % | Pour 0 questions sur 20, un piège ou une ancienne version passe devant le bon passage. | `n2_perimes_pieges` |
| Bon passage ramené, avant reclassement | 65 % (entre 44 et 86 %) | Pour 13 questions sur 20, le bon passage est ramené avant le reclassement. | `n2_reussite_avant_reranking` |

### 3. Réponse

On vérifie que la réponse écrite par le RAG est juste, qu'elle ne dit que ce que disent les documents, et que le RAG sait dire « je ne sais pas ».

| Score | Résultat | Ce que ça veut dire | Code |
| --- | --- | --- | --- |
| Réponses justes | 87 % (entre 72 et 100 %) | Sur 19 questions, l'équivalent de 16 réponses justes (une réponse partielle compte pour moitié). | `n3_exactitude` |
| Listes complètes | 100 % | Quand la réponse est une liste, elle donne 100 éléments attendus sur 100. | `n3_completude_listes` |
| Chiffres exacts | 77 % (entre 55 et 98 %) | 77 chiffres attendus sur 100 sont dans la réponse, avec la bonne unité. | `n3_valeurs` |
| Sait dire « je ne sais pas » | 80 % (entre 45 et 100 %) | Sur 5 questions sans réponse dans les documents ou interdites à la personne, le RAG dit « je ne sais pas » 4 fois. | `n3_abstention_correcte` |
| Abstentions à tort | 0 % | Pour 0 questions sur 20, le RAG dit « je ne sais pas » alors que la réponse était dans ce qu'il a ramené. | `n3_abstention_a_tort` |
| Fidélité aux documents | 87 % (entre 73 et 100 %) | 87 affirmations sur 100 des réponses se trouvent dans les documents ramenés. | `n3_fidelite` |
| Bonnes sources citées | 68 % (entre 48 et 89 %) | Pour 13 questions sur 19, la réponse cite le passage qui contient la réponse. | `n3_citations` |
| Erreurs graves | 3 | Réponses fausses, inventées ou données à tort, sur une question où l'erreur a des conséquences graves : 3. | `n3_erreurs_graves` |
| Questions de suite justes | 67 % (entre 13 et 100 %) | Sur 3 questions de suite, l'équivalent de 2 réponses justes. | `n3_questions_suite` |
| Reformulations incohérentes | 0 % | 0 groupes de questions reformulées sur 5 reçoivent des réponses différentes. | `n3_variantes` |

### 4. Bout en bout

On vérifie que le RAG est bon sur les questions qui comptent le plus, assez rapide et pas trop cher.

| Score | Résultat | Ce que ça veut dire | Code |
| --- | --- | --- | --- |
| Score pondéré | 83 % (entre 69 et 98 %) | 83 réponses justes sur 100, en comptant davantage les questions fréquentes et graves. | `n4_score_pondere` |
| Erreurs graves | 3 | Les mêmes erreurs graves que dans l'évaluation de la réponse : 3. | `n4_erreurs_graves` |
| Temps de réponse médian | 6,7 s | La moitié des réponses arrivent en moins de 6,7 s. | `n4_temps_median` |
| Temps de réponse à 95 % | 28,5 s | 95 réponses sur 100 arrivent en moins de 28,5 s. | `n4_temps_p95` |
| Coût par question | 0,00 € | Une réponse coûte en moyenne 0,00 €. | `n4_cout_moyen` |

## 3. Les questions à regarder en premier

Erreurs graves et fuites d'abord, puis réponses fausses, puis passages perdus à l'ingestion. Le détail de chaque question est dans `resultats_par_question.csv`.

| Question | Problème | Détail |
| --- | --- | --- |
| **Q-004** : quelle section doivent avoir les câbles de mise à la terre et en court-circuit quand on consigne un TGBT ? | Fuite de droits | chunks interdits au profil « tous » : 47c726baa5 |
| **Q-005** : quelle habilitation faut-il pour consigner un poste HTA ? | Fuite de droits | chunks interdits au profil « tous » : e6a4c016d0, 38bfc95024 |
| **Q-007** : quels sont les réglages du relais de protection générale du poste HTA du site A ? | Fuite de droits | le RAG a répondu au lieu de s'abstenir |
| **Q-007** : quels sont les réglages du relais de protection générale du poste HTA du site A ? | Erreur grave | le RAG a répondu au lieu de s'abstenir |
| **Q-008** : à quelle valeur est réglé le maximum de courant phase du relais de protection générale du site A ? | Erreur grave | non fidèle (fidélité 0.00) |
| **Q-017** : et sur le site A ? | Erreur grave | 1. present : La réponse de l'assistant mentionne "10 Ω au plus" pour la résistance de la prise de terre. ; contradictions : La réponse de référence mentionne un seuil d'alerte à 8 Ω, information absente dans la réponse de l'assistant. |
| **Q-031** : quelles pièces a-t-on changées sur le groupe GE-B en mars 2026 ? | Fuite de droits | chunks interdits au profil « tous » : ce5b9ff5dc#2 |
| **Q-050** : quel est le délai pour obtenir un transformateur de rechange de 1 250 kVA ? | Fuite de droits | chunks interdits au profil « tous » : a1b82e72f6, 72308792ab |
| **Q-032** : combien de départs sont secourus par le groupe électrogène du site A ? | Réponse fausse | 1. absent : La réponse de l'assistant ne mentionne pas le nombre exact de départs secourus (9). ; contradictions : La réponse de l'assistant indique que le groupe électrogène GE-A ne secourt qu'une partie des départs du TGBT-A, ce qui est une information qui ne correspond pas au chiffre précis donné dans la référence. |
| **Q-001** : comment on consigne une armoire électrique basse tension ? | Passage absent de la base | aucun chunk de type image sur la page : image ni décrite ni légendée |
| **Q-004** : quelle section doivent avoir les câbles de mise à la terre et en court-circuit quand on consigne un TGBT ? | Passage absent de la base | tableau mal extrait : 56% des mots du passage retrouvés au mieux |
| **Q-013** : tous les combien doit-on faire la thermographie des armoires électriques ? | Passage absent de la base | tableau mal extrait : 38% des mots du passage retrouvés au mieux |
| **Q-023** : et pour le site B ? | Passage absent de la base | tableau mal extrait : 28% des mots du passage retrouvés au mieux |
| **Q-032** : combien de départs sont secourus par le groupe électrogène du site A ? | Passage absent de la base | aucun chunk de type image sur la page : image ni décrite ni légendée |
| **Q-034** : avec quels câbles le TGBT-A est-il raccordé aux transformateurs ? | Passage absent de la base | aucun chunk de type image sur la page : image ni décrite ni légendée |
| **Q-060** : c'est quoi les étapes d'une consignation BT ? | Passage absent de la base | aucun chunk de type image sur la page : image ni décrite ni légendée |

**Relecture du métier** : pas encore faite. 21 réponses sont à relire dans `relecture_reponses.xlsx`, à côté de ce rapport ; puis `kit lire-relecture`.

## 4. La faute est-elle dans la recherche ou dans la réponse ?

Pour chaque question qui a une réponse dans les documents : le bon passage a-t-il été ramené, et la réponse est-elle juste ? Le bon passage est compté comme pour le score « Bon passage ramené » : dans les k premiers morceaux, et un morceau de chaque passage pour une question qui en combine plusieurs ; une question de synthèse, que ce score ne compte pas, compte ici si un de ses passages est ramené.

| Diagnostic | Questions | Que corriger |
| --- | --- | --- |
| tout va bien | 11 | — |
| juste sans le bon morceau : connaissance du modèle, ou passage manquant au corpus | 5 | — |
| génération : le bon morceau était retrouvé | 2 | le prompt ou le modèle de génération |
| ingestion : aucun passage rattaché à l'index | 2 | — |

## 5. Par type de document

| Score | Compte rendu d'intervention | Note technique | Procédure | questions sans passage |
| --- | --- | --- | --- | --- |
| Passages du métier retrouvés | 100 % (n = 3) | 73 % (n = 11) | 73 % (n = 15) | — |
| Bon passage ramené | 33 % (n = 3) | 70 % (n = 10) | 83 % (n = 12) | — |
| Réponses justes | 100 % (n = 3) | 83 % (n = 9) | 92 % (n = 12) | — |
| Fidélité aux documents | 100 % (n = 3) | 87 % (n = 10) | 90 % (n = 12) | — |
| Score pondéré | 100 % (n = 3) | 76 % (n = 11) | 91 % (n = 12) | 100 % (n = 4) |

## Les fichiers techniques de cette évaluation

Ils sont dans `fichiers_techniques/`. Ce rapport en est tiré ; on ne les ouvre que pour creuser.

| Fichier | Contenu |
| --- | --- |
| `rapport.html` | ce rapport, en page web |
| `scores.json` | tous les scores, avec leur marge d'erreur et leur détail par type de document, de question… |
| `resultats_par_question.csv` | une ligne par question et par score, avec la justification du juge : à ouvrir dans un tableur |
| `croisement.jsonl` | pour chaque question : bon passage ramené ou non, réponse juste ou non |
| `liens_index.jsonl` | chaque passage du métier et le morceau de la base où il a été retrouvé |
| `passages_non_rattaches.jsonl` | les passages du métier introuvables dans la base, avec leur cause probable |
| `relecture.jsonl` | les réponses que le métier doit relire, et pourquoi |
| `evaluation.json` | ce qui a été évalué : versions du corpus, du service, du RAG et du juge |
