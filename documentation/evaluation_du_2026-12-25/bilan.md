# Évaluation du chat, 25 décembre 2026

L'évaluation du [24 décembre](../evaluation_du_2026-12-24/lecture.md) était faussée : le même modèle écrivait et notait, et l'outil de notation avait des défauts. Ici, le chat répond avec son modèle habituel (`chat`, qwen3.5-4b) et `gemma-4-e4b` note, avec RAG-Evaluation 0.2.0.

## Ce qui n'est pas prouvé

- **Le juge n'est validé par aucun humain.** Les réponses ont aussi été relues une à une, mais par un modèle de langage, pas par quelqu'un du métier.
- **Le juge se trompe encore** : il compte parfois comme une contradiction un détail que la réponse ne donne pas. Une réponse exacte devient alors « fausse », et parfois « erreur grave » (« 30 Ω » pour une limite de 30 Ω). Lire ses scores comme un plancher.
- **La comparaison avec le 24 décembre n'est pas propre.** Ses réponses n'existent plus. Elles ont été refaites avec gemma, mais ChromaDB, la lecture des tableaux et le code de l'agent avaient changé aussi.
- **Les effectifs restent petits** : les fourchettes (95 %) sont larges. Le corpus d'exemple est fictif ; les questions sur les vrais livres ont été écrites par un modèle de langage.

## Résultats

| Mesure | Résultat | Fourchette |
| --- | --- | --- |
| **Vrais livres**, réponses justes (28 questions, 3 passages) | 26, 26 et 26 | 77 à 98 % |
| Vrais livres, bon passage donné au modèle | 27 sur 28 | 82 à 99 % |
| Vrais livres, bon ouvrage cité | 26, 25 et 26 sur 28 | 73 à 98 % |
| Vrais livres, « je ne sais pas » quand il le faut | 6 sur 6, trois fois | 61 à 100 % |
| **Corpus d'exemple**, réponses justes à la relecture (39 questions) | 23, 23 et 24 avant correction ; **30, 30 et 30 après** | 43 à 75 % ; 62 à 87 % |
| Corpus d'exemple, selon le juge | 56, 56 et 58 % avant ; 67, 68 et 64 % après | 41 à 72 % ; 48 à 80 % |
| Corpus d'exemple, score pondéré de l'outil | 61, 61 et 58 % avant ; 62, 63 et 54 % après : **pas de gain visible** | 44 à 73 % ; 41 à 75 % |
| Corpus d'exemple, refus de répondre sans information | 10 sur 10, à chaque passage | 72 à 100 % |

1. **Le chat n'invente pas** : aucune réponse inventée sur les 16 questions sans réponse. Jusqu'à quatre fois par passage, il refuse puis cite des sources à côté ; l'outil compte alors une erreur à tort. Avec les trois questions réservées, il ne reconnaît donc que 8 ou 9 refus sur 13 avant la correction, et 6 ou 7 après.
2. **D'un passage à l'autre, presque rien ne bouge** : 0 ou 1 question sur 39.
3. **Modèle et notation, séparés** sur les 35 questions du 24 décembre : `chat` fait jeu égal avec gemma (22 réponses justes sur 28 contre 21, à la relecture) et met deux fois plus de temps (11 s contre 5,5 s). L'ancienne notation ne changeait les scores que de 3 à 4 points, mais annonçait 8 erreurs graves au lieu de 2. Rien n'indique que gemma se favorise : c'est `chat` qui, comme juge, note les deux un peu plus haut (4 et 7 points).

Le score pondéré de l'outil ne montre pas la correction : après elle, le juge multiplie les fausses alertes sur des questions graves et très comptées, et une fiche réservée devient lisible. La correction est donc prouvée par les questions écrites pour elle, ci-dessous, pas par ce score.

## Un défaut trouvé et corrigé

**Les tableaux larges arrivaient coupés au modèle.** Le graphe garde 2000 caractères par élément, et un tableau aligné par des espaces les remplit en quelques lignes. Le chat trouvait la bonne fiche, puis répondait que l'information n'y était pas. Sont touchés 17 tableaux sur 44 du corpus d'exemple et **8 sur 98 des vrais livres**.

| Questions écrites avant d'essayer la correction | Avant | Après |
| --- | --- | --- |
| 14, sur les tableaux du corpus d'exemple | 2 justes | **14 justes** |
| 8, sur les 8 tableaux touchés des livres | 1 juste | **6 justes** |

Mesuré deux fois, mêmes résultats ; aucune question perdue. La correction est dans le code, **pas encore dans le chat en service** : il faut reconstruire son image. Effet à connaître : une fiche réservée, illisible jusque-là, devient lisible par tous, car l'agent ne filtre pas les droits.

## Les deux faiblesses signalées

| Demande | Cause | Correction |
| --- | --- | --- |
| Découper les documents pour un RAG | **Sélection.** Les livres en parlent, contrairement à ce qu'on croyait : une section entière. Elle arrive 4e, le chat n'en lit que 3 | Cinq réglages de recherche essayés sur 180 questions : 2 gagnées au mieux, et aucun ne corrige ce cas. **Écartés** |
| Schéma de Kimi K3 | **Rédaction.** Le modèle reçoit un repère d'image sans légende et ignore qu'elle sera affichée. Défaut irrégulier : 2 fois sur 10 | Consigne réécrite : 0 fois sur 10, écart que le hasard peut expliquer ; sur 10 autres demandes d'image, aucun gain. **Écartée** |

## Quoi améliorer en premier

1. **Mettre la correction des tableaux en service.**
2. **La consignation électrique** : dans le corpus de 45 documents, « comment consigner une armoire » reçoit à chaque passage une procédure incomplète, sans prévenir. C'est la seule erreur dangereuse confirmée avec « qui peut consigner le poste 20 kV » (habilitations omises).
3. **Donner 4 ou 5 sections au modèle au lieu de 3**, à mesurer sur ces deux cas et sur le découpage.
4. **Décrire les schémas à l'ingestion** : trois questions échouent parce que la réponse n'est que dans une figure.
5. **Les droits d'accès** : sans connexion, trois questions réservées sur trois reçoivent la réponse. La [connexion optionnelle](../connexion_utilisateurs.md), ajoutée le même jour, les filtre ; elle n'a pas été évaluée ici.
6. **Faire valider le juge** par une personne, et signaler son défaut à RAG-Evaluation.

Détail par question, méthode et relecture des erreurs graves : [details.md](details.md). Rapports de l'outil : [avant](rapport_avant_correction.md) et [après](rapport_apres_correction.md) la correction.
