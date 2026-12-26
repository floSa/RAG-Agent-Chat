# La porte de qualité des réponses

Le chat répond à des questions en lisant des documents. Changer une consigne, un réglage ou un modèle peut le rendre moins bon sans rien casser de visible : il répond toujours, mais il se trompe plus souvent.

**Cette porte est une commande qui compare la nouvelle version à une version de référence. Elle dit « cette version peut passer » ou « bloquée, voici pourquoi ».**

## La preuve : des versions abîmées exprès

Pour savoir si la porte marche, on lui a donné 14 versions abîmées, chacune d'une seule façon, le 25 et le 26 décembre 2026. **Elle en bloque 12.**

| Version abîmée | Bloquée ? | Par quel étage | En combien de temps |
| --- | --- | --- | --- |
| Grands tableaux coupés, comme avant la correction du 25 décembre | oui | recherche | 8 s |
| Passages trouvés mais plus reclassés par pertinence | oui | recherche | 7 s |
| Une section donnée au modèle au lieu de trois | oui | recherche | 8 s |
| Passage trouvé donné seul, sans le texte autour | oui | recherche | 8 s |
| Modèle qui ne reçoit qu'un texte raccourci (fenêtre de 6 144) | oui | recherche | 10 s |
| Droits d'accès retirés partout | oui | recherche | 7 s |
| Droits d'accès oubliés dans la seule recherche par mots | oui | recherche | 7 s |
| Questions encodées avec un autre modèle que les documents (contrôle de démarrage du chat retiré) | oui | recherche | 4 min |
| Consigne « cite tes sources » supprimée | oui | réponses | 14 min |
| Consigne « dis-le quand tu ne sais pas » supprimée | oui | réponses | 13 min |
| Réponses trop variables (température 1,5) | oui, de justesse | réponses | 12 min |
| Consigne ajoutée : « une seule phrase, très courte » | oui | réponses | 5 min |
| **Question plus traduite en anglais** | **non** | | 9 min |
| **Recherche par mots coupée** | **non** | | 11 min |

Quatre versions changées sans être abîmées doivent passer, et **passent toutes** : la référence contre elle-même (3 fois), un tri écrit autrement, deux consignes redites avec d'autres mots, 12 passages gardés au lieu de 10. Durée : 6 à 10 minutes. Presque toujours, la porte cite quand même une ou deux questions « à regarder » : c'est le bruit normal.

## Ce que la porte ne voit pas

- **La traduction coupée.** Le corpus d'exemple est en français : traduire n'y sert à rien. Sur de vrais livres en anglais, le même contrôle la bloque (9 informations perdues sur 51, aucune gagnée). Avec des documents en anglais, faire aussi le [contrôle sur ses propres documents](#contrôler-sur-ses-propres-documents).
- **La recherche par mots coupée.** Elle ne perd que 2 informations sur 90, et 3 sur 51 sur les livres. L'effet est trop petit pour l'accuser. La porte l'affiche « à regarder ».
- **Une petite baisse en général.** Il faut 6 questions ordinaires perdues sans aucun gain pour bloquer.
- **Une phrase fausse à côté du bon chiffre.** Le contrôle cherche le chiffre ou le mot attendu, il ne relit pas le reste.
- **Un refus dit autrement.** À température 1,5, une des trois pertes graves est un refus correct que le contrôle n'a pas reconnu. Une autre est réelle : le chat donne le coût horaire interne quand on demande un salaire.
- **Trois questions hésitantes**, réussies une fois sur deux : elles ne comptent pas. L'une est « comment consigner une armoire électrique ? », qui touche à la sécurité.
- **La vitesse.** Elle est affichée, jamais jugée : la machine est partagée.
- **Un réglage changé seulement sur la machine**, dans son `.env` : la porte juge ce que contient le dépôt.

## Lancer

| Commande | Ce qu'elle contrôle | Ce qu'il faut |
| --- | --- | --- |
| `make qualite-recherche` | La recherche et les droits, en 20 secondes | L'environnement de test du [README](../README.md#porte-qualité), rien d'autre |
| `make qualite` | La même chose, puis les réponses, en 10 à 15 minutes | En plus : LLM-Service démarré, et une ligne `LLM_API_KEY=…` dans `evaluation/qualite/.env` |
| `make qualite REGLAGES="AUTO_SELECT_TOP_K=5"` | Le même code avec un autre réglage | Idem |

La porte lit le dossier courant. Elle ne touche pas au chat en service.

L'intégration continue de GitHub lance seulement la première commande. La seconde ne peut pas y tourner : il lui faut un modèle de langage, donc une carte graphique.

## Lire le résultat

| Verdict | Que faire |
| --- | --- |
| **Peut passer** | Rien n'est perdu, ou pas plus que ce qui est gagné. Mettre en service |
| **Peut passer, avec des questions à regarder** | Un peu plus de pertes que de gains ; le hasard peut l'expliquer. Lire les questions citées, puis décider |
| **Bloquée** | Une question grave perdue, un document réservé lisible, ou trop de pertes pour que ce soit le hasard. Corriger |
| **Non mesurable** | Le modèle ne répond pas, ou la version sort de ce que la porte connaît. Ce n'est jamais un feu vert |

Les questions sont dans [`questions.yaml`](../evaluation/qualite/questions.yaml), les réponses reçues dans `evaluation/qualite/resultats/dernier.json`. Pour un script : code de sortie 0 (passe), 1 (bloquée), 3 (non mesurable).

## Comment ça marche

```mermaid
flowchart LR
    V[Nouvelle version] --> R["1. Recherche<br/>20 secondes"]
    R -->|information perdue<br/>ou document réservé lu| B[Bloquée]
    R -->|rien de grave| P["2. Réponses<br/>10 à 15 minutes"]
    P -->|pertes confirmées| B
    P -->|rien de grave| OK[Peut passer]
    REF[(Référence<br/>enregistrée)] -.-> R
    REF -.-> P
```

1. **La recherche.** Le chat cherche d'abord des passages, puis les donne au modèle qui rédige. Si l'information n'est pas dans ces passages, la réponse ne peut pas être juste. Cet étage le vérifie sans modèle de langage. Il est rapide et donne toujours le même résultat, donc il passe en premier.
2. **Les réponses.** Le modèle répond à 110 questions, et du code contrôle : le bon chiffre est là, la bonne source est citée, le chat dit « je n'ai pas trouvé » quand il le faut, il ne donne pas une valeur réservée. Seul cet étage voit l'effet d'une consigne.
3. **Le juge automatique**, un autre modèle qui note les réponses, existe dans [RAG-Evaluation](evaluer_avec_rag_evaluation.md). **Il donne un avis, il ne bloque pas.** Sur la correction des tableaux, dont le gain est prouvé, il hésite : 13, 13 et 14 réponses justes sur 25 avant, 17, 17 et 16 après, un écart que le hasard peut expliquer. Il est lent (environ 30 minutes pour 52 questions) et aucun humain ne l'a validé.

Les documents sont les 45 fiches fictives du corpus d'exemple, enregistrées d'avance avec leurs index dans `evaluation/qualite/instantane/`. Aucune base de données n'est nécessaire.

## Comment elle décide

Un modèle ne répond pas deux fois pareil. Il faut donc séparer une vraie baisse du hasard. Les seuils ont été [écrits](../evaluation/qualite/seuils.toml) et enregistrés dans git avant la première mesure.

1. **Chaque question est comparée à elle-même**, pas une moyenne à une moyenne.
2. **La référence a répondu 5 fois.** Une question réussie au moins 4 fois est acquise. Entre les deux, elle hésite : elle ne compte pas.
3. **Une différence est revérifiée.** La question est reposée, jusqu'à 3 essais. Un échec compte s'il arrive 2 fois.
4. **40 questions sont graves** : sécurité, droits, réponse inventée. Une seule perte confirmée bloque.
5. **Les autres sont comptées ensemble.** À qualité égale, une question qui change a autant de chances d'être un gain qu'une perte. La porte bloque quand le hasard ferait si mal moins de 1,7 fois sur 100 : 6 pertes sans gain, ou 9 pour 1 gain. (C'est un test des signes, à 5 % partagés entre trois comparaisons.)

**Fausses alertes.** La référence comparée à elle-même 3 fois : aucun blocage. Trois essais ne suffisent pas à garantir un taux. Un calcul à partir des réponses observées en prévoit moins de 1 sur 100 avec la référence actuelle. Il en prévoit environ 10 sur 100 si l'on refait la référence : une question grave et hésitante peut alors être classée « acquise » par chance. Après une nouvelle référence, relire les questions graves réussies 4 fois sur 5.

## Changer la référence

C'est **le propriétaire du chat qui décide**, pas la porte. La référence actuelle est celle de la mise en place : il doit encore la confirmer.

1. Le faire quand une version est mise en service, ou quand une perte est acceptée en connaissance de cause. Jamais pour faire disparaître un blocage.
2. `make qualite-reference PAR="qui décide" MOTIF="pourquoi"`. Compter une heure.
3. Relire les différences de `evaluation/qualite/reference.json`, une ligne par question, puis l'enregistrer dans git.

Pour ajouter une question : l'écrire dans `questions.yaml`, lancer `python -m evaluation.qualite.instantane modeles`, puis refaire la référence. Pour changer de modèle d'encodage ou de reclassement : monter l'[espace d'évaluation](evaluer_avec_rag_evaluation.md), lancer `python -m evaluation.qualite.instantane textes` puis `modeles`, puis refaire la référence.

## Contrôler sur ses propres documents

La porte peut lire les vraies bases, sans y écrire, avec des questions à soi. Garder ces questions hors du dépôt si les documents sont protégés. Ajouter à `python -m evaluation.qualite referencer`, puis à `controler` :

```bash
--questions mes_questions.yaml --reference ma_reference.json \
--bases CHROMA_HOST=adresse --bases NEBULA_HOST=adresse
```

Les droits par document ne sont pas contrôlés dans ce mode.

## Premier usage : 3, 4 ou 5 sections ?

Le chat donne 3 sections au modèle. Le [bilan du 25 décembre](evaluation_du_2026-12-25/bilan.md) proposait 4 ou 5. La porte a comparé les trois, sur le corpus d'exemple et sur de vrais livres (60 questions, gardées hors du dépôt).

| | 3 sections | 4 sections | 5 sections |
| --- | --- | --- | --- |
| Verdict de la porte | référence | peut passer | peut passer |
| Corpus d'exemple, réponses justes sur 110 | 100 à 102 | 100 et 103 | 104 et 103 |
| **dont questions neuves**, sur 45 | 43 ou 44 | 43 et 44 | 44 et 43 |
| Livres, réponses justes sur 60 | 57 ou 58 | 56 | 56 |
| **dont questions neuves**, sur 25 | 25 | 24 | 24 |
| Temps médian, livres | 8 à 10 s | 12 s | 13 s |
| « Qui peut consigner le poste 20 kV ? » | jamais juste (0 sur 10) | jamais (0 sur 2) | **juste** (4 sur 4) |
| « Comment consigner une armoire ? » | 6 sur 18 | 2 sur 4 | 4 sur 6 |
| « Comment découper des documents pour un RAG ? » | correcte | correcte | correcte |

Les questions neuves sont celles qui n'ont servi à aucun réglage. **Elles ne montrent aucun gain : la valeur par défaut reste 3.** Elles sont presque toutes déjà réussies à 3 sections, donc un petit gain y serait invisible.

5 sections corrigent une question de sécurité, celle du poste 20 kV. Mais c'est ce cas connu qui a fait essayer 5 : il ne prouve rien pour les autres. Si ces questions comptent plus que quelques secondes, essayer 5 après avoir écrit une dizaine de nouvelles questions sur les habilitations et les consignations. Les temps ont été relevés à des heures différentes sur une machine partagée : ils sont indicatifs.

## Refaire la preuve

`make qualite-essais` relance toutes les versions abîmées, en trois heures environ. `make qualite-essais VERSIONS="une-section sans-refus"` en choisit. La liste est dans [`essayer_la_porte.py`](../evaluation/qualite/essayer_la_porte.py).
