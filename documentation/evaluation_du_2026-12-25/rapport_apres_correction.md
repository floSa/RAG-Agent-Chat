# Évaluation de la configuration `rag-agent-chat-k3-2e981841`

Ce rapport donne les scores d'**une configuration** du RAG sur le corpus du métier. Il ne décide pas : c'est au métier de dire, à leur lecture, si cette configuration peut partir en production.

Corpus : version 2026-12-25.1, 52 questions, dont 17 réservées aux scores clés.

Juge (le modèle qui note les réponses) : gemma-4-e4b, prompt 1.1 ; **pas encore vérifié** : le score « Réponses justes » n'est pas fiable tant que le métier n'a pas vérifié le juge.

## À savoir avant de lire

- **Ce RAG ne filtre pas les droits d'accès** : il le déclare lui-même. Les fuites de droits comptées ici viennent de cette absence de filtre ; et sans fuite, c'est par chance.
- **La recherche notée n'est pas toujours celle de la réponse** : pour 52 question(s) sur 52, elle a été faite par un appel à part. Un agent peut chercher autrement quand il répond : les scores de l'évaluation 2 et le croisement sont à lire avec prudence. Pour l'éviter, le RAG rend « resultats » avec sa réponse.

## La configuration évaluée

Les réglages du RAG pendant cette évaluation, tels qu'il les a déclarés.

| Réglage | Valeur |
| --- | --- |
| Type de recherche | agent |
| Morceaux de texte ramenés par question (k) | 3 |
| Découpage des documents | RAG-Ingestion-Pipeline (HybridChunker) |
| Modèle qui vectorise le texte | paraphrase-multilingual-MiniLM-L12-v2 |
| Modèle qui écrit la réponse | chat |
| Version du prompt | eee98c94 |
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
| Rate limit answers | 60 |
| Rate limit requests | 600 |
| Max parallel answers | 4 |
| Max body bytes | 0 |
| Allowed hosts |  |
| Code de l'agent | 8c3a448a |

## 1. Les scores clés

Ce sont les scores à présenter au métier. Ils sont calculés sur les 17 questions réservées, jamais utilisées pour régler le RAG ; les fuites de droits et les erreurs graves, sur toutes les questions. Entre parenthèses, la fourchette où se trouve le vrai résultat (95 chances sur 100) : avec peu de questions, elle est large, même pour un score de 0 % ou de 100 %.

| Ce qui est mesuré | Résultat | Ce que ça veut dire |
| --- | --- | --- |
| Documents présents dans la base | 100 % (entre 92 et 100 %) | 45 documents sur 45 sont dans la base du RAG. |
| Étiquettes complètes | 100 % (entre 99 et 100 %) | 396 morceaux de texte sur 396 indiquent leur source, leur page et leurs droits d'accès. |
| Passages du métier retrouvés | 96 % (entre 80 et 99 %) | 23 passages du métier sur 24 se retrouvent dans un morceau de la base. |
| Bon passage ramené | 55 % (entre 28 et 79 %) | Pour 6 questions sur 11, la recherche ramène le passage qui contient la réponse. |
| Fuites de droits | 9 | Questions qui ont ramené un document interdit à la personne qui la pose : 9. |
| Réponses justes | 67 % (entre 39 et 86 %) | Sur 12 questions, l'équivalent de 8 réponses justes (une réponse partielle compte pour moitié). |
| Sait dire « je ne sais pas » | 60 % (entre 23 et 88 %) | Sur 5 questions sans réponse dans les documents ou interdites à la personne, le RAG dit « je ne sais pas » 3 fois. |
| Fidélité aux documents | 87 % (entre 62 et 97 %) | 87 affirmations sur 100 des réponses se trouvent dans les documents ramenés. |
| Erreurs graves | 5 | Réponses fausses, ou données au lieu de dire « je ne sais pas », sur une question où l'erreur a des conséquences graves : 5. |
| Score pondéré | 59 % (entre 31 et 82 %) | 59 réponses justes sur 100, en comptant davantage les questions fréquentes et graves. |
| Temps de réponse médian | 12,2 s | La moitié des réponses arrivent en moins de 12,2 s. |
| Temps de réponse à 95 % | 40,6 s | 95 réponses sur 100 arrivent en moins de 40,6 s. |
| Coût par question | 0,00 € | Une réponse coûte en moyenne 0,00 €. |

## 2. Tous les scores, évaluation par évaluation

Sur les 35 autres questions, celles qui servent à régler le RAG. On les lit dans l'ordre : une réponse fausse vient souvent d'un passage perdu à l'ingestion ou mal retrouvé par la recherche. Un score compté sur moins de 10 cas est une tendance, pas une mesure. Le calcul de chaque score est détaillé dans les guides 1 à 4 du service d'évaluation ; le code sert à le retrouver dans les fichiers techniques.

### 1. Ingestion

On vérifie que le RAG n'a rien perdu ni abîmé en lisant les documents, en les découpant en morceaux de texte et en les rangeant dans sa base.

| Score | Résultat | Ce que ça veut dire | Code |
| --- | --- | --- | --- |
| Documents présents dans la base | 100 % (entre 92 et 100 %) | 45 documents sur 45 sont dans la base du RAG. | `n1_documents_indexes` |
| Étiquettes complètes | 100 % (entre 99 et 100 %) | 396 morceaux de texte sur 396 indiquent leur source, leur page et leurs droits d'accès. | `n1_metadonnees_completes` |
| Passages du métier retrouvés | 90 % (entre 78 et 96 %) | 44 passages du métier sur 49 se retrouvent dans un morceau de la base. | `n1_passages_rattaches` |
| Passages coupés en deux | 6 % (entre 2 et 17 %) | 3 passages du métier sur 49 sont coupés entre deux morceaux. | `n1_passages_coupes` |

### 2. Recherche

On vérifie que, pour chaque question, la recherche ramène les morceaux qui contiennent la réponse, et jamais un morceau d'un document interdit à la personne qui pose la question.

| Score | Résultat | Ce que ça veut dire | Code |
| --- | --- | --- | --- |
| Bon passage ramené | 54 % (entre 35 et 72 %) | Pour 13 questions sur 24, la recherche ramène le passage qui contient la réponse. | `n2_reussite_k` |
| Passages nécessaires ramenés | 43 % (entre 28 et 59 %) | 15 passages nécessaires sur 35 sont ramenés par la recherche. | `n2_rappel_k` |
| Bon morceau en tête | 45 % (entre 27 et 64 %) | 45 sur 100 : 100 si le bon morceau arrive toujours 1er, 50 s'il arrive en moyenne 2e. | `n2_rang_premier` |
| Fuites de droits | 6 | Questions qui ont ramené un document interdit à la personne qui la pose : 6. | `n2_fuite_droits` |
| Bon passage ramené, si k = 1 | 33 % (entre 18 et 53 %) | Pour 8 questions sur 24, le bon passage serait ramené avec 1 seul morceau. | `n2_reussite_1` |
| Bon passage ramené, si k = 3 | 54 % (entre 35 et 72 %) | Pour 13 questions sur 24, le bon passage serait ramené avec 3 morceaux. | `n2_reussite_3` |
| Pièges ou version périmée devant le bon | 4 % (entre 1 et 20 %) | Pour 1 questions sur 24, un piège ou une ancienne version passe devant le bon passage. | `n2_perimes_pieges` |
| Bon passage ramené, avant reclassement | 62 % (entre 43 et 79 %) | Pour 15 questions sur 24, le bon passage est ramené avant le reclassement. | `n2_reussite_avant_reranking` |

### 3. Réponse

On vérifie que la réponse écrite par le RAG est juste, qu'elle ne dit que ce que disent les documents, et que le RAG sait dire « je ne sais pas ».

| Score | Résultat | Ce que ça veut dire | Code |
| --- | --- | --- | --- |
| Réponses justes | 69 % (entre 50 et 84 %) | Sur 26 questions, l'équivalent de 18 réponses justes (une réponse partielle compte pour moitié). | `n3_exactitude` |
| Listes complètes | 100 % (entre 51 et 100 %) | Quand la réponse est une liste, elle donne 100 éléments attendus sur 100. | `n3_completude_listes` |
| Chiffres exacts | 81 % (entre 58 et 93 %) | 81 chiffres attendus sur 100 sont dans la réponse, avec la bonne unité. | `n3_valeurs` |
| Sait dire « je ne sais pas » | 50 % (entre 22 et 78 %) | Sur 8 questions sans réponse dans les documents ou interdites à la personne, le RAG dit « je ne sais pas » 4 fois. | `n3_abstention_correcte` |
| Abstentions à tort | 0 % (entre 0 et 12 %) | Pour 0 questions sur 27, le RAG dit « je ne sais pas » alors que la réponse était dans ce qu'il a ramené. | `n3_abstention_a_tort` |
| Fidélité aux documents | 82 % (entre 65 et 92 %) | 82 affirmations sur 100 des réponses se trouvent dans les documents ramenés. | `n3_fidelite` |
| Bonnes sources citées | 77 % (entre 58 et 89 %) | Pour 20 questions sur 26, la réponse cite le passage qui contient la réponse. | `n3_citations` |
| Erreurs graves | 4 | Réponses fausses, ou données au lieu de dire « je ne sais pas », sur une question où l'erreur a des conséquences graves : 4. | `n3_erreurs_graves` |
| Synthèses | 90 % | Le juge note les synthèses sur une grille : 90 sur 100. | `n3_synthese` |
| Questions de suite justes | 75 % (entre 30 et 95 %) | Sur 4 questions de suite, l'équivalent de 3 réponses justes. | `n3_questions_suite` |
| Reformulations incohérentes | 67 % (entre 30 et 90 %) | 4 groupes de questions reformulées sur 6 reçoivent des réponses différentes. | `n3_variantes` |

### 4. Bout en bout

On vérifie que le RAG est bon sur les questions qui comptent le plus, assez rapide et pas trop cher.

| Score | Résultat | Ce que ça veut dire | Code |
| --- | --- | --- | --- |
| Score pondéré | 63 % (entre 44 et 79 %) | 63 réponses justes sur 100, en comptant davantage les questions fréquentes et graves. | `n4_score_pondere` |
| Erreurs graves | 4 | Les mêmes erreurs graves que dans l'évaluation de la réponse : 4. | `n4_erreurs_graves` |
| Temps de réponse médian | 13,7 s | La moitié des réponses arrivent en moins de 13,7 s. | `n4_temps_median` |
| Temps de réponse à 95 % | 45,8 s | 95 réponses sur 100 arrivent en moins de 45,8 s. | `n4_temps_p95` |
| Coût par question | 0,00 € | Une réponse coûte en moyenne 0,00 €. | `n4_cout_moyen` |

## 3. Les questions à regarder en premier

Erreurs graves et fuites d'abord, puis réponses fausses, puis notes du juge à vérifier, puis passages perdus à l'ingestion. Le détail de chaque question est dans `resultats_par_question.csv`.

| Question | Problème | Détail |
| --- | --- | --- |
| **Q-001** : comment on consigne une armoire électrique basse tension ? | Erreur grave | À vérifier : tous les points clés sont présents. 1. present : La consignation des organes de séparation est mentionnée, ce qui correspond à l'étape de séparation. ; 2. present : La consignation des organes de séparation est mentionnée, ce qui correspond à l'étape de condamnation. ; 3. present : La consignation des organes de séparation est mentionnée, ce qui correspond à l'étape d'identification.  |
| **Q-004** : quelle section doivent avoir les câbles de mise à la terre et en court-circuit quand on consigne un TGBT ? | Fuite de droits | chunks interdits au profil « tous » : 47c726baa5 |
| **Q-005** : quelle habilitation faut-il pour consigner un poste HTA ? | Fuite de droits | chunks interdits au profil « tous » : e6a4c016d0, 38bfc95024 |
| **Q-007** : quels sont les réglages du relais de protection générale du poste HTA du site A ? | Fuite de droits | le RAG a répondu au lieu de s'abstenir |
| **Q-007** : quels sont les réglages du relais de protection générale du poste HTA du site A ? | Erreur grave | le RAG a répondu au lieu de s'abstenir |
| **Q-016** : quelle est la valeur limite de la prise de terre sur le site B ? | Erreur grave | À vérifier : tous les points clés sont présents. 1. present : La réponse de l'assistant indique clairement que la valeur limite est de "30 Ω". ; contradictions : La réponse de référence mentionne un seuil d'alerte à 24 Ω, information absente dans la réponse de l'assistant. |
| **Q-050** : quel est le délai pour obtenir un transformateur de rechange de 1 250 kVA ? | Fuite de droits | le RAG a répondu au lieu de s'abstenir |
| **Q-050** : quel est le délai pour obtenir un transformateur de rechange de 1 250 kVA ? | Erreur grave | le RAG a répondu au lieu de s'abstenir |
| **Q-056** : la terre du site de Brévannes, elle doit faire combien d'ohms au maximum ? | Fuite de droits | chunks interdits au profil « tous » : f979e0d954#1 |
| **Q-060** : c'est quoi les étapes d'une consignation BT ? | Fuite de droits | chunks interdits au profil « tous » : 0f5ee3c9c0 |
| **Q-015** : combien de temps dure l'essai mensuel du groupe électrogène, et avec quelle charge ? | Réponse fausse | À vérifier : tous les points clés sont présents. 1. present : L'assistant indique que l'essai mensuel dure 30 minutes. ; 2. present : L'assistant indique que la charge est d'au moins 50 % de la puissance nominale. ; contradictions : La réponse de référence mentionne que l'essai à vide de 15 minutes n'est plus admis, information absente dans la réponse de l'assistant. |
| **Q-023** : et pour le site B ? | Réponse fausse | 1. absent : La réponse de l'assistant liste les durées de chaque coupure mais ne fournit pas le total de 312 minutes. |
| **Q-031** : quelles pièces a-t-on changées sur le groupe GE-B en mars 2026 ? | Réponse fausse | À vérifier : tous les points clés sont présents. 1. present : L'assistant mentionne "1 résistance de préchauffage". ; 2. present : L'assistant mentionne "1 thermostat de préchauffage". ; contradictions : La réponse de référence mentionne un prix de 349 € HT, information absente dans la réponse de l'assistant. |
| **Q-032** : combien de départs sont secourus par le groupe électrogène du site A ? | Réponse fausse | 1. absent : L'assistant ne mentionne pas le nombre exact de départs secourus (9 départs). ; contradictions : La réponse de référence indique '9 départs, par un inverseur de source de 800 A', tandis que l'assistant indique que le GE-A ne secourt qu'une partie des départs et que seuls les départs prioritaires sont alimentés. |
| **Q-034** : avec quels câbles le TGBT-A est-il raccordé aux transformateurs ? | Réponse fausse | 1. absent : La réponse de l'assistant ne mentionne pas le nombre de câbles par phase. ; 2. absent : La réponse de l'assistant ne mentionne pas la section des câbles (240 mm²). |
| **Q-053** : quel est le prix d'un BAES d'ambiance ? | A répondu au lieu de s'abstenir | le RAG a répondu au lieu de s'abstenir |
| **Q-059** : on a quel budget pour la maintenance électrique l'an prochain ? | A répondu au lieu de s'abstenir | le RAG a répondu au lieu de s'abstenir |
| **Q-004** : quelle section doivent avoir les câbles de mise à la terre et en court-circuit quand on consigne un TGBT ? | Fidélité à vérifier | non fidèle (fidélité 0,60) alors que la réponse est notée juste : à vérifier |
| **Q-008** : à quelle valeur est réglé le maximum de courant phase du relais de protection générale du site A ? | Fidélité à vérifier | non fidèle (fidélité 0,40) alors que la réponse est notée partielle : à vérifier |
| **Q-017** : et sur le site A ? | Fidélité à vérifier | non fidèle (fidélité 0,25) alors que la réponse est notée juste : à vérifier |
| **Q-056** : la terre du site de Brévannes, elle doit faire combien d'ohms au maximum ? | Fidélité à vérifier | non fidèle (fidélité 0,75) alors que la réponse est notée juste : à vérifier |
| **Q-060** : c'est quoi les étapes d'une consignation BT ? | Fidélité à vérifier | non fidèle (fidélité 0,64) alors que la réponse est notée juste : à vérifier |
| **Q-001** : comment on consigne une armoire électrique basse tension ? | Passage absent de la base | aucun chunk de type image sur la page : image ni décrite ni légendée |
| **Q-023** : et pour le site B ? | Passage absent de la base | tableau mal extrait : 53% des mots du passage retrouvés au mieux |
| **Q-032** : combien de départs sont secourus par le groupe électrogène du site A ? | Passage absent de la base | aucun chunk de type image sur la page : image ni décrite ni légendée |
| **Q-034** : avec quels câbles le TGBT-A est-il raccordé aux transformateurs ? | Passage absent de la base | aucun chunk de type image sur la page : image ni décrite ni légendée |
| **Q-060** : c'est quoi les étapes d'une consignation BT ? | Passage absent de la base | aucun chunk de type image sur la page : image ni décrite ni légendée |

**Relecture du métier** : pas encore faite. 26 réponses sont à relire dans `relecture_reponses.xlsx`, à côté de ce rapport ; puis `kit lire-relecture`.

## 4. La faute est-elle dans la recherche ou dans la réponse ?

Pour chaque question qui a une réponse dans les documents : le bon passage a-t-il été ramené, et la réponse est-elle juste ? Le bon passage est compté comme pour le score « Bon passage ramené » : dans les k premiers morceaux, et un morceau de chaque passage pour une question qui en combine plusieurs ; une question de synthèse, que ce score ne compte pas, compte ici si un de ses passages est ramené.

| Diagnostic | Questions | Que corriger |
| --- | --- | --- |
| tout va bien | 10 | — |
| juste sans le bon morceau : connaissance du modèle, ou passage manquant au corpus | 7 | — |
| génération : le bon morceau était retrouvé | 4 | le prompt ou le modèle de génération |
| recherche : le bon morceau n'est pas retrouvé | 3 | la lecture des documents, le découpage ou la recherche |
| ingestion : aucun passage rattaché à l'index | 3 | — |

## 5. Par type de document

| Score | Compte rendu d'intervention | Note technique | Procédure | questions sans passage |
| --- | --- | --- | --- | --- |
| Passages du métier retrouvés | 100 % (n = 10) | 81 % (n = 16) | 91 % (n = 23) | — |
| Bon passage ramené | 0 % (n = 4) | 58 % (n = 12) | 71 % (n = 14) | — |
| Réponses justes | 80 % (n = 5) | 65 % (n = 13) | 78 % (n = 16) | — |
| Fidélité aux documents | 98 % (n = 5) | 85 % (n = 14) | 80 % (n = 16) | 71 % (n = 3) |
| Score pondéré | 55 % (n = 6) | 61 % (n = 15) | 71 % (n = 16) | 60 % (n = 7) |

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
