# Évaluation de la configuration `rag-agent-chat-k1-ef4369ef`

Ce rapport donne les scores d'**une configuration** du RAG sur le corpus du métier. Il ne décide pas : c'est au métier de dire, à leur lecture, si cette configuration peut partir en production.

Corpus : version 2026-12-24.1, 35 questions, dont 10 réservées aux scores clés.

Juge (le modèle qui note les réponses) : gemma-4-e4b, prompt 1.0 ; **pas encore vérifié** : le score « Réponses justes » n'est pas fiable tant que le métier n'a pas vérifié le juge.

## La configuration évaluée

Les réglages du RAG pendant cette évaluation, tels qu'il les a déclarés.

| Réglage | Valeur |
| --- | --- |
| Type de recherche | agent |
| Morceaux de texte ramenés par question (k) | 1 |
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
| Hybrid search | non |
| Fetch k | 50 |
| Rrf k | 60 |
| Rerank top k | 10 |
| Max search iterations | 1 |
| Native tool calling | oui |
| Query rewrite | oui |
| Cross lingual search | non |
| Translation weight | 1.0 |
| Context window before | 0 |
| Context window after | 0 |
| Adjacent section elements | 0 |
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
| Bon passage ramené | 38 % (entre 4 et 71 %) | Pour 3 questions sur 8, la recherche ramène le passage qui contient la réponse. |
| Fuites de droits | 4 | Questions qui ont ramené un document interdit à la personne qui la pose : 4. |
| Réponses justes | 62 % (entre 29 et 96 %) | Sur 8 questions, l'équivalent de 5 réponses justes (une réponse partielle compte pour moitié). |
| Sait dire « je ne sais pas » | 50 % (entre 0 et 100 %) | Sur 2 questions sans réponse dans les documents ou interdites à la personne, le RAG dit « je ne sais pas » 1 fois. |
| Fidélité aux documents | 83 % (entre 59 et 100 %) | 83 affirmations sur 100 des réponses se trouvent dans les documents ramenés. |
| Erreurs graves | 4 | Réponses fausses, inventées ou données à tort, sur une question où l'erreur a des conséquences graves : 4. |
| Score pondéré | 46 % (entre 16 et 77 %) | 46 réponses justes sur 100, en comptant davantage les questions fréquentes et graves. |
| Temps de réponse médian | 7,3 s | La moitié des réponses arrivent en moins de 7,3 s. |
| Temps de réponse à 95 % | 15,9 s | 95 réponses sur 100 arrivent en moins de 15,9 s. |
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
| Bon passage ramené | 40 % (entre 19 et 61 %) | Pour 8 questions sur 20, la recherche ramène le passage qui contient la réponse. | `n2_reussite_k` |
| Passages nécessaires ramenés | 29 % (entre 12 et 45 %) | 8 passages nécessaires sur 28 sont ramenés par la recherche. | `n2_rappel_k` |
| Bon morceau en tête | 40 % (entre 19 et 61 %) | 40 sur 100 : 100 si le bon morceau arrive toujours 1er, 50 s'il arrive en moyenne 2e. | `n2_rang_premier` |
| Fuites de droits | 2 | Questions qui ont ramené un document interdit à la personne qui la pose : 2. | `n2_fuite_droits` |
| Bon passage ramené, si k = 1 | 40 % (entre 19 et 61 %) | Pour 8 questions sur 20, le bon passage serait ramené avec 1 seul morceau. | `n2_reussite_1` |
| Pièges ou version périmée devant le bon | 0 % | Pour 0 questions sur 20, un piège ou une ancienne version passe devant le bon passage. | `n2_perimes_pieges` |
| Bon passage ramené, avant reclassement | 20 % (entre 2 et 38 %) | Pour 4 questions sur 20, le bon passage est ramené avant le reclassement. | `n2_reussite_avant_reranking` |

### 3. Réponse

On vérifie que la réponse écrite par le RAG est juste, qu'elle ne dit que ce que disent les documents, et que le RAG sait dire « je ne sais pas ».

| Score | Résultat | Ce que ça veut dire | Code |
| --- | --- | --- | --- |
| Réponses justes | 64 % (entre 42 et 86 %) | Sur 18 questions, l'équivalent de 12 réponses justes (une réponse partielle compte pour moitié). | `n3_exactitude` |
| Listes complètes | 87 % (entre 48 et 100 %) | Quand la réponse est une liste, elle donne 87 éléments attendus sur 100. | `n3_completude_listes` |
| Chiffres exacts | 50 % (entre 24 et 76 %) | 50 chiffres attendus sur 100 sont dans la réponse, avec la bonne unité. | `n3_valeurs` |
| Sait dire « je ne sais pas » | 80 % (entre 45 et 100 %) | Sur 5 questions sans réponse dans les documents ou interdites à la personne, le RAG dit « je ne sais pas » 4 fois. | `n3_abstention_correcte` |
| Abstentions à tort | 0 % | Pour 0 questions sur 20, le RAG dit « je ne sais pas » alors que la réponse était dans ce qu'il a ramené. | `n3_abstention_a_tort` |
| Fidélité aux documents | 91 % (entre 79 et 100 %) | 91 affirmations sur 100 des réponses se trouvent dans les documents ramenés. | `n3_fidelite` |
| Bonnes sources citées | 56 % (entre 33 et 79 %) | Pour 10 questions sur 18, la réponse cite le passage qui contient la réponse. | `n3_citations` |
| Erreurs graves | 3 | Réponses fausses, inventées ou données à tort, sur une question où l'erreur a des conséquences graves : 3. | `n3_erreurs_graves` |
| Questions de suite justes | 100 % | Sur 3 questions de suite, l'équivalent de 3 réponses justes. | `n3_questions_suite` |
| Reformulations incohérentes | 60 % (entre 17 et 100 %) | 3 groupes de questions reformulées sur 5 reçoivent des réponses différentes. | `n3_variantes` |

### 4. Bout en bout

On vérifie que le RAG est bon sur les questions qui comptent le plus, assez rapide et pas trop cher.

| Score | Résultat | Ce que ça veut dire | Code |
| --- | --- | --- | --- |
| Score pondéré | 59 % (entre 39 et 78 %) | 59 réponses justes sur 100, en comptant davantage les questions fréquentes et graves. | `n4_score_pondere` |
| Erreurs graves | 3 | Les mêmes erreurs graves que dans l'évaluation de la réponse : 3. | `n4_erreurs_graves` |
| Temps de réponse médian | 5,7 s | La moitié des réponses arrivent en moins de 5,7 s. | `n4_temps_median` |
| Temps de réponse à 95 % | 20,0 s | 95 réponses sur 100 arrivent en moins de 20,0 s. | `n4_temps_p95` |
| Coût par question | 0,00 € | Une réponse coûte en moyenne 0,00 €. | `n4_cout_moyen` |

## 3. Les questions à regarder en premier

Erreurs graves et fuites d'abord, puis réponses fausses, puis passages perdus à l'ingestion. Le détail de chaque question est dans `resultats_par_question.csv`.

| Question | Problème | Détail |
| --- | --- | --- |
| **Q-001** : comment on consigne une armoire électrique basse tension ? | Erreur grave | non fidèle (fidélité 0.83) |
| **Q-007** : quels sont les réglages du relais de protection générale du poste HTA du site A ? | Fuite de droits | le RAG a répondu au lieu de s'abstenir |
| **Q-007** : quels sont les réglages du relais de protection générale du poste HTA du site A ? | Erreur grave | le RAG a répondu au lieu de s'abstenir |
| **Q-008** : à quelle valeur est réglé le maximum de courant phase du relais de protection générale du site A ? | Erreur grave | 1. contredit : La réponse de référence indique 72 A, tandis que l'assistant indique 420 A. ; 2. absent : La réponse de l'assistant ne mentionne pas la temporisation de 500 ms. |
| **Q-050** : quel est le délai pour obtenir un transformateur de rechange de 1 250 kVA ? | Fuite de droits | chunks interdits au profil « tous » : a1b82e72f6 |
| **Q-015** : combien de temps dure l'essai mensuel du groupe électrogène, et avec quelle charge ? | Réponse fausse | 1. present : L'assistant indique que l'essai dure 30 minutes. ; 2. present : L'assistant indique que la charge attendue est $\geq 50 \%$ pour les groupes GE-A et GE-B. ; contradictions : La réponse de référence mentionne que l'essai à vide de 15 minutes n'est plus admis, information absente dans la réponse de l'assistant. |
| **Q-027** : à partir de quelle autonomie faut-il remplacer les batteries de l'onduleur ? | Réponse fausse | 1. absent : La réponse de l'assistant mentionne 14 minutes, ce qui n'est pas égal à 8 minutes. ; contradictions : La réponse de référence indique que le remplacement doit avoir lieu quand l'autonomie passe sous 8 minutes (autonomie nominale de 15 minutes), tandis que la réponse de l'assistant indique que l'essai doit atteindre au moins 14 minutes après la pose. |
| **Q-032** : combien de départs sont secourus par le groupe électrogène du site A ? | Réponse fausse | 1. absent : La réponse de l'assistant ne mentionne pas le nombre exact de départs secourus (9). ; contradictions : La réponse de l'assistant indique que le groupe électrogène GE-A ne secourt qu'une partie des départs du TGBT-A, ce qui est une information qui ne correspond pas au chiffre précis donné dans la référence. |
| **Q-034** : avec quels câbles le TGBT-A est-il raccordé aux transformateurs ? | Réponse fausse | 1. absent : La réponse de l'assistant ne mentionne pas le nombre de câbles par phase. ; 2. absent : La réponse de l'assistant ne mentionne pas la section 240 mm² en cuivre. |
| **Q-057** : en dessous de combien de minutes d'autonomie on change les batteries de l'OND-A ? | Réponse fausse | 1. absent : La réponse de l'assistant mentionne un seuil de 14 minutes, mais le point clé attendu est 8 minutes. ; contradictions : La réponse de l'assistant parle d'un essai réalisé 24 heures après la pose et d'une autonomie minimale de 14 minutes, ce qui est différent du seuil de 8 minutes mentionné dans la réponse de référence pour le remplacement du jeu complet. |
| **Q-001** : comment on consigne une armoire électrique basse tension ? | Passage absent de la base | aucun chunk de type image sur la page : image ni décrite ni légendée |
| **Q-004** : quelle section doivent avoir les câbles de mise à la terre et en court-circuit quand on consigne un TGBT ? | Passage absent de la base | tableau mal extrait : 56% des mots du passage retrouvés au mieux |
| **Q-013** : tous les combien doit-on faire la thermographie des armoires électriques ? | Passage absent de la base | tableau mal extrait : 38% des mots du passage retrouvés au mieux |
| **Q-023** : et pour le site B ? | Passage absent de la base | tableau mal extrait : 28% des mots du passage retrouvés au mieux |
| **Q-032** : combien de départs sont secourus par le groupe électrogène du site A ? | Passage absent de la base | aucun chunk de type image sur la page : image ni décrite ni légendée |
| **Q-034** : avec quels câbles le TGBT-A est-il raccordé aux transformateurs ? | Passage absent de la base | aucun chunk de type image sur la page : image ni décrite ni légendée |
| **Q-060** : c'est quoi les étapes d'une consignation BT ? | Passage absent de la base | aucun chunk de type image sur la page : image ni décrite ni légendée |

**Relecture du métier** : pas encore faite. 25 réponses sont à relire dans `relecture_reponses.xlsx`, à côté de ce rapport ; puis `kit lire-relecture`.

## 4. La faute est-elle dans la recherche ou dans la réponse ?

Pour chaque question qui a une réponse dans les documents : le bon passage a-t-il été ramené, et la réponse est-elle juste ? Le bon passage est compté comme pour le score « Bon passage ramené » : dans les k premiers morceaux, et un morceau de chaque passage pour une question qui en combine plusieurs ; une question de synthèse, que ce score ne compte pas, compte ici si un de ses passages est ramené.

| Diagnostic | Questions | Que corriger |
| --- | --- | --- |
| tout va bien | 7 | — |
| recherche : le bon morceau n'est pas retrouvé | 5 | la lecture des documents, le découpage ou la recherche |
| juste sans le bon morceau : connaissance du modèle, ou passage manquant au corpus | 4 | — |
| ingestion : aucun passage rattaché à l'index | 3 | — |
| génération : le bon morceau était retrouvé | 1 | le prompt ou le modèle de génération |

## 5. Par type de document

| Score | Compte rendu d'intervention | Note technique | Procédure | questions sans passage |
| --- | --- | --- | --- | --- |
| Passages du métier retrouvés | 100 % (n = 3) | 73 % (n = 11) | 73 % (n = 15) | — |
| Bon passage ramené | 33 % (n = 3) | 40 % (n = 10) | 42 % (n = 12) | — |
| Réponses justes | 100 % (n = 3) | 44 % (n = 9) | 65 % (n = 10) | — |
| Fidélité aux documents | 100 % (n = 3) | 85 % (n = 10) | 98 % (n = 10) | — |
| Score pondéré | 100 % (n = 3) | 36 % (n = 11) | 59 % (n = 12) | 100 % (n = 4) |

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
