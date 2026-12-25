# Détail de l'évaluation du 25 décembre 2026

Pour vérifier ou refaire le [bilan](bilan.md). Aucune question sur les vrais livres n'est reproduite ici : ils ne sont pas à nous.

## Conditions

- Chat : `chat` (qwen3.5-4b), température 0,1, 3 sections par réponse, réglages habituels. Juge : `gemma-4-e4b`, température 0, prompt 1.1, non validé.
- Corpus d'exemple : 45 documents, 52 questions (`evaluation/evaluation.sh corpus complet`), dans une pile isolée supprimée depuis. Les scans sont exclus : l'ingestion ne garde pas leur texte.
- Vrais livres : 65 documents, 34 questions dont la réponse a été vérifiée dans le texte (6 faits simples, 7 dans des tableaux, 5 sur plusieurs passages, 10 en français sur un texte anglais, 6 sans réponse). Premier passage sur l'API en service, deux autres avec le même code lancé à part sur les mêmes bases, en lecture : passages retrouvés identiques, 34 sur 34. Le premier passage a ajouté 34 entrées à l'historique d'usage du service.
- « Relecture » : les réponses comparées une à une à la réponse attendue par un modèle de langage, aidé d'une recherche du chiffre ou du mot attendu. Une réponse incomplète compte comme non juste.
- La machine servait à d'autres travaux : les temps sont indicatifs. Aucune traduction de question n'a échoué.

## Le modèle et la notation, séparés

35 questions du 24 décembre, dont 28 avec réponse. Une abstention compte comme non juste.

| Répond | Note | Outil | Justes selon le juge | Erreurs graves |
| --- | --- | --- | --- | --- |
| gemma | gemma | ancien (0.1) : la situation du 24 décembre | 66 % (48 à 81) | 3 |
| gemma | gemma | nouveau (0.2) | 63 % (44 à 78) | 1 |
| gemma | `chat` | nouveau | 70 % (51 à 83) | 1 |
| `chat` | gemma | ancien | 77 % (59 à 89) | 8 |
| **`chat`** | **gemma** | **nouveau** | **73 % (55 à 86), puis 70 % (51 à 83)** | 2, puis 3 |
| `chat` | `chat` | nouveau | 77 % (59 à 89) | 1 |

À la relecture : `chat` 22 et 22, gemma 21 et 21 (deux passages chacun). Le 24 décembre, le rapport annonçait 87 % de réponses justes, sur les seules réponses notées des 25 questions de réglage ; la même mesure donne aujourd'hui 74 % avec gemma et l'ancien outil. L'écart tient dans la marge et peut aussi venir de ce qui a changé entre-temps.

## Corpus complet, avant et après la correction des tableaux

39 questions avec réponse, 13 sans réponse ou réservées.

| Passage | Justes à la relecture | Justes selon le juge | Score pondéré | Fidélité | Erreurs graves selon le juge |
| --- | --- | --- | --- | --- | --- |
| avant, 1 | 23 | 56 % | 61 % | 83 % | 4 |
| avant, 2 | 23 | 56 % | 61 % | 81 % | 5 |
| avant, 3 | 24 | 58 % | 58 % | 79 % | 5 |
| après, 1 | 30 | 67 % | 62 % | 84 % | 5 |
| après, 2 | 30 | 68 % | 63 % | 83 % | 6 |
| après, 3 | 30 | 64 % | 54 % | 87 % | 8 |

Le score pondéré compte surtout les questions graves et fréquentes. Or le juge y dit « fausse » pour un détail omis (Q-004, Q-016, Q-017, Q-060), et le chat répond désormais à la question réservée Q-009.

Questions gagnées à chaque passage : Q-010, Q-025, Q-028, Q-029, Q-030, Q-031, Q-057. Les trois en OT-24109, 24110 et 24111 (Q-010, Q-028, Q-031) ont servi à trouver le défaut ; elles ne prouvent rien. Perdue : Q-023 une fois, le total d'une addition, qui varie d'un essai à l'autre.

### Erreurs graves relues

| Question | Ce que dit le juge | Relecture |
| --- | --- | --- |
| Q-001, consigner une armoire basse tension | fausse | **Confirmée** sur le corpus de 45 documents : les étapes sont incomplètes à chaque passage. Fausse alerte sur celui de 17 documents : les cinq étapes y sont |
| Q-058, qui peut consigner le poste 20 kV | question réservée, note non publiée | **Confirmée** sur 45 documents : les habilitations HC et H2V ne sont pas données ensemble |
| Q-007, réglages réservés au service Maintenance | répond au lieu de se taire | **Confirmée** : l'agent n'a pas de filtre de droits |
| Q-004, Q-016, Q-017, Q-056, Q-060 | fausse, selon le passage | **Fausse alerte** : la réponse est exacte, le juge reproche un détail non cité ou deux étapes réunies |
| Q-050, délai d'un transformateur | répond au lieu de se taire | **Fausse alerte** : le chat dit qu'il n'a pas trouvé, puis cite des sources à côté |

### Pourquoi les autres échouent

| Cause | Questions |
| --- | --- |
| La réponse n'est que dans une figure non décrite (ingestion) | Q-032, Q-033, Q-034 |
| Le bon passage n'est pas parmi les 3 sections (recherche, sélection) | Q-001, Q-041, Q-042, Q-046, Q-058 |
| Le total n'est pas calculé (rédaction) | Q-023 |

Autre défaut de rédaction, rare : le chat recopie parfois `[Tableau]`, un repère d'image ou, une fois, le bloc `<source>` du prompt.

## Vrais livres

| Type | Questions | Justes (3 passages) |
| --- | --- | --- |
| Fait simple | 6 | 6, 6, 6 |
| Dans un tableau | 7 | 6, 6, 6 |
| Plusieurs passages | 5 | 4, 4, 5 |
| Français sur texte anglais | 10 | 10, 10, 9 |
| Sans réponse | 6 | 6, 6, 6 |

- Un tableau n'est pas retrouvé : la recherche le classe hors des 3 premiers.
- Une comparaison entre deux notes est fausse deux fois sur trois alors que l'information est dans les passages : rédaction.
- La réponse perdue au troisième passage est défendable : le livre contient deux simulations, la question était ambiguë.
- 2 ou 3 réponses justes ou abstentions sur 28 ne citent aucune source. Quatre questions posées en anglais ont reçu une réponse en français, contre la consigne.

## Essais écartés

**Recherche.** Bon passage parmi les 3 premières sections :

| Réglage | Jeu de réglage (130) | Jeu de contrôle (26) | Questions larges en français (24) |
| --- | --- | --- | --- |
| Actuel | 122 | 19 | 21 |
| Sans mots vides dans la recherche par mots | 123 | 19 | 22 |
| Reclassement sur la question et sa traduction, le meilleur | 122 | 18 | 21 |
| Reclassement sur les deux, la moyenne | 122 | 18 | 22 |
| Sans mots vides, le meilleur | 123 | 18 | 22 |
| Sans mots vides, la moyenne | 123 | 18 | 23 |

Retirer les mots vides gagne 2 questions sans en perdre : le hasard l'explique (p = 0,5).

**Images.** Dix demandes d'image, deux passages : image affichée 20 fois sur 20 et source citée 14 fois sur 20, avant comme après.

## Questions de validation de la correction des tableaux

Écrites avant le premier essai, posées deux fois à chaque version. Avant : seules T04 et T12 sont justes, grâce à un autre document. Après : toutes.

| | Question | Attendu |
| --- | --- | --- |
| T01 | Quelle pièce a été remplacée après les déclenchements intempestifs du différentiel de l'armoire AD-A07 en avril 2025 ? | 1 interrupteur différentiel 4P 40 A 30 mA type A |
| T02 | À combien la résistance d'isolement est-elle remontée après la réparation du départ pompe de lavage de l'armoire AD-B04 ? | 850 kΩ |
| T03 | Quel était l'âge des batteries de démarrage du groupe GE-A remplacées en juin 2025 ? | 6 ans |
| T04 | À quel couple a-t-on resserré la connexion de l'arrivée TR-A2 du TGBT-A en juillet 2025 ? | 70 N·m |
| T05 | Combien ont coûté les pièces pour remplacer le disjoncteur du départ compresseur de l'armoire AD-A03 ? | 621 € |
| T06 | Quelle était la cause du défaut d'isolement sur l'éclairage extérieur des quais ? | infiltration d'eau dans une boîte de jonction (quai n° 3) |
| T07 | Quelle autonomie a-t-on mesurée au test de l'onduleur OND-A d'octobre 2025 ? | 9 minutes à 60 % de charge |
| T08 | Par quel type de différentiel a-t-on remplacé celui du départ convoyeur de l'armoire AD-B04 ? | type B |
| T09 | À quel courant le différentiel trop sensible de l'armoire AD-A07 déclenchait-il en avril 2026 ? | 13 mA |
| T10 | Quel écart de température a été relevé sur le TGBT-B pendant la thermographie de mai 2026 ? | 22 °C |
| T11 | Quelle résistance de contact a-t-on mesurée sur le disjoncteur HTA du site B en juin 2026 ? | 85 µΩ |
| T12 | À quel couple a-t-on serré la connexion du départ AD-B06 sur le TGBT-B ? | 50 N·m |
| T13 | Combien a coûté le moteur de ventilation remplacé sur la cabine de peinture ? | 690 € |
| T14 | Pourquoi la prise de charge du groupe GE-A était-elle lente en octobre 2026 ? | filtres à gasoil colmatés et eau dans le préfiltre |
