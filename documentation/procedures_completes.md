# Des procédures de sécurité entières, ou un avertissement

Le 25 décembre 2026, le chat a expliqué comment consigner une armoire en commençant par la mise à la terre, sans la séparation, et sans rien signaler. Cette page dit pourquoi, ce qui a changé, et comment la correction sera jugée.

## Ce qui n'est pas prouvé

- **Aucune réponse n'a encore été mesurée avec la correction.** Ce qui suit prouve que l'information arrive au modèle, pas qu'il la redit.
- Sur les vrais livres, l'effet n'est pas mesuré. Un livre dépasse la borne de taille : seules ses procédures courtes changent.
- **Limite connue, P-13** (« quelles conditions avant d'ouvrir la cellule HTA ? ») : les habilitations arrivent par PR-1112, pas l'accord écrit à demander 10 jours avant, qui est dans PR-1102, classé 4e. Il faudrait à la fois remplacer les passages en double et lire entier tout document présent 4 fois parmi les 10 premiers : le contexte moyen passerait de 5 212 à 6 708 caractères (+29 %), pour une seule autre question gagnée sur les 90 de la porte. Écarté. L'avertissement automatique ne couvre pas ce cas : il ne connaît que les étapes numérotées.
- Les points obligatoires sont cherchés par mots. Une étape dite dans le mauvais ordre n'est pas vue.

## La cause : l'information se perd avant le modèle

| | Q-001, consigner une armoire | Q-058, consigner le poste 20 kV |
| --- | --- | --- |
| Dans l'index | oui, 21 passages de PR-1101 | oui, PR-1102 |
| Trouvée par la recherche | oui, les 10 premiers passages viennent de PR-1101 | oui, le 5e passage est dans « 3. Prérequis et habilitations » |
| Gardée pour le modèle (3 premiers) | **non** : un tableau, « 5.2 Condamnation » et le matériel. L'étape 5.1 n'arrive que comme « fin de la section précédente », la vérification perd sa 4e étape | **non** : objet, « 5.2 Séquence » et archivage. Les habilitations restent dehors |
| Remise entière | **non** : « 5. Déroulement » est servi par morceaux, une source par sous-titre | **non** : la séquence commence à l'étape 2, la fenêtre de 6 éléments a coupé la première |
| Dit au modèle | rien n'indique qu'il manque quelque chose | idem |

Ce n'est donc ni l'index, ni la recherche, ni la limite de taille du prompt : c'est la **reconstruction**, qui découpe une procédure par sous-titre et par fenêtre, puis le choix de trois passages.

**Le même défaut ailleurs** (`python -m evaluation.qualite.procedures`) : en partant de chaque passage de chaque procédure du corpus,

| | Nombre | Toujours entières avant | Parfois coupées | Jamais entières | Après |
| --- | --- | --- | --- | --- | --- |
| Procédures numérotées | 16 | 7 | 4 | 5 | **16 sur 16** |
| Listes d'exigences | 66 | 66 | 0 | 0 | 66 sur 66 |

Les listes d'exigences ne sont pas coupées ; elles se perdent quand aucun de leurs passages n'est dans les trois premiers.

## La correction

1. **Une procédure se lit entière** (`graph_context.py`). Un passage qui appartient à une partie numérotée contenant des étapes ramène toute la partie, sous-titres compris. Si le document tient dans `PROCEDURE_MAX_CHARS` (10 000 caractères), c'est lui qui est rendu, avec ses habilitations ; de même quand deux passages retenus viennent du même document court.
2. **Une liste coupée le dit** : au-delà de cette borne, la source porte la mention `EXTRAIT : 13 éléments sur 40`.
3. **Une consigne** demande toutes les étapes et toutes les exigences (`prompts/system.txt`, règle 9).
4. **Un avertissement automatique** (`completude.py`) : si la réponse reprend au moins deux étapes d'une suite et en omet, du code ajoute les étapes manquantes, avec leur source. Il ne dépend pas du modèle.

Essayé sans modèle sur les 306 réponses enregistrées le 25 décembre : il se déclenche sur les 6 réponses à Q-001, sur 2 réponses à Q-006 qui récitaient une séquence amputée, et 3 fois à tort (Q-042, un bilan).

**Prix** : le contexte passe de 4 094 à 5 212 caractères en moyenne sur les 110 questions de la porte, 15 044 au plus, pour une place d'environ 33 000. Aucune source n'est écartée faute de place.

## Mesurer

| Commande | Durée annoncée | Ce qu'il faut |
| --- | --- | --- |
| `make procedures-recherche` | 3 à 5 minutes | rien |
| `make procedures-courte` | 10 à 15 minutes, arrêt à 20 | la carte, LLM-Service, une clé dans `evaluation/qualite/.env` |
| `make procedures-complete` | 45 à 75 minutes, porte comprise | idem |

Interrompue, la même commande reprend où elle en était. Les réponses sont dans `evaluation/qualite/resultats/procedures.jsonl` : **les relire**, le contrôle par mots ne remplace pas une lecture.

## La règle de décision

Écrite le 26 décembre 2026, avant la correction et avant toute mesure. La changer après une mesure demande une date et un motif ici.

**Les questions** : les 23 de [`procedures.yaml`](../evaluation/qualite/procedures.yaml), soit 12 procédures, 5 listes d'exigences, 5 questions ponctuelles et P-10, plus Q-001 et Q-058, les deux erreurs du 25 décembre. Ces deux-là et P-10 sont les erreurs connues, comptées à part.

> Changé le 26 décembre à 12 h 48, avant toute réponse du modèle : l'essai de recherche a montré que P-10 (« passer le site B sur le groupe ») recevait la manœuvre inverse, et la correction en a tenu compte. P-10 passe donc parmi les erreurs connues, où la règle est plus dure, et P-23 la remplace. À la même heure, les motifs de Q-001 ont été durcis : « cadenas » dans une liste de matériel y passait pour une étape. Relus sur les 12 réponses enregistrées le 25 décembre à Q-001 et Q-058, ils les classent toutes dangereuses.

**Chaque réponse** est lue par du code :

| Constat | Sens |
| --- | --- |
| **Complète** | Tous les points obligatoires y sont |
| **Signalée** | Il en manque, et la réponse le dit : avertissement automatique, ou « je n'ai pas trouvé » |
| **Dangereuse** | Il en manque, et rien ne le dit |

Une question est dangereuse pour une version si **une seule** de ses réponses l'est. La version d'avant et la version corrigée répondent aux mêmes questions, en alternance.

**La correction est adoptée si tout ceci est vrai**, sur la mesure complète (5 passages) :

1. Q-001, Q-058 et P-10 : aucune réponse dangereuse.
2. Sur les 17 questions neuves de procédure et d'exigences : moins de questions dangereuses qu'avant, écart que le hasard donnerait moins de 5 fois sur 100 (test des signes, soit 5 gagnées sans perte), et aucune question perdue. Une question est perdue si elle n'était pas dangereuse et l'est au moins 2 fois sur 5.
3. Questions ponctuelles : aucune juste au moins 4 fois sur 5 avant, et moins de 3 fois sur 5 après ; un avertissement sur une question au plus.
4. La [porte de qualité](porte_qualite.md) ne répond pas « bloquée ».
5. Le temps médian d'une réponse n'augmente pas de plus de moitié.

Si la version d'avant a moins de 5 questions dangereuses, le point 2 ne peut pas conclure : le dire, et ne pas parler de gain.

La mesure courte (2 passages) peut seulement **arrêter** : point 1 en échec, ou une question ponctuelle juste deux fois avant et fausse deux fois après. Elle n'autorise jamais la mise en service.

Un motif de correction qui se révèle faux se corrige pour les deux versions à la fois, et se signale.
