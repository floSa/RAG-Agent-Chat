# Des procédures de sécurité entières, ou un avertissement

## La règle de décision

Écrite le 26 décembre 2026, avant la correction et avant toute mesure. La changer après une mesure demande une date et un motif ici.

**Les questions** : les 23 de [`procedures.yaml`](../evaluation/qualite/procedures.yaml), soit 12 procédures, 5 listes d'exigences, 5 questions ponctuelles et P-10, plus Q-001 et Q-058, les deux erreurs du 25 décembre. Ces deux-là et P-10 sont les erreurs connues, comptées à part.

> Changé le 26 décembre à 12 h 50, avant toute réponse du modèle : l'essai de recherche a montré que P-10 (« passer le site B sur le groupe ») recevait la manœuvre inverse, et la correction en a tenu compte. P-10 passe donc parmi les erreurs connues, où la règle est plus dure, et P-23 la remplace.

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
