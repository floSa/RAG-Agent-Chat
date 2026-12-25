# La porte de qualité des réponses

**Une commande dit si une version du chat peut remplacer la version de référence : « peut passer », ou « bloquée, voici pourquoi ».** À lancer avant de mettre en service un nouveau réglage, une nouvelle consigne, un autre modèle ou un changement de la recherche.

`make lint` et `make test` disent si le code est correct. Cette porte dit si les réponses restent aussi bonnes.

## Lancer

| Commande | Ce qu'elle contrôle | Ce qu'il faut |
| --- | --- | --- |
| `make qualite-recherche` | La recherche et les droits, @T1@ | Rien d'autre que l'environnement de test |
| `make qualite` | La même chose, puis les réponses, @T2@ | LLM-Service démarré, et une clé `LLM_API_KEY=…` dans `evaluation/qualite/.env` |
| `make qualite REGLAGES="AUTO_SELECT_TOP_K=5"` | Le code présent, avec un autre réglage | Idem |

La version jugée est celle du dossier courant, avec les réglages par défaut du code. Le `.env` du poste est ignoré : un réglage changé seulement sur la machine n'est pas jugé, sauf à le passer dans `REGLAGES`. La pile en service n'est ni lue ni touchée.

## Lire le résultat

| Verdict | Sens | Code de sortie |
| --- | --- | --- |
| **Peut passer** | Rien de perdu, ou pas plus de pertes que de gains | 0 |
| **Peut passer, avec des questions à regarder** | Plus de pertes que de gains, mais trop peu pour exclure le hasard | 0 |
| **Bloquée** | Une perte grave confirmée, une fuite de droits, une panne, ou trop de pertes pour que ce soit le hasard | 1 |
| **Non mesurable** | Le modèle de langage ne répond pas, ou l'instantané ne couvre pas cette version. Ce n'est jamais un feu vert | 3 |

La porte cite les questions perdues. Leur texte est dans [`questions.yaml`](../evaluation/qualite/questions.yaml), les réponses reçues dans `evaluation/qualite/resultats/dernier.json`.

## Comment elle décide

```mermaid
flowchart LR
    V[Version à juger] --> R["1. Recherche<br/>sans modèle de langage"]
    R -->|information perdue<br/>ou fuite de droits| B[Bloquée]
    R -->|rien de grave| P["2. Réponses<br/>contrôlées par du code"]
    P -->|perte confirmée| B
    P -->|rien de grave| OK[Peut passer]
    REF[(Référence<br/>enregistrée)] -.-> R
    REF -.-> P
    OK -.-> J["3. Juge automatique<br/>avis, à la demande"]
```

| Étage | Pourquoi il existe | Pourquoi à cette place |
| --- | --- | --- |
| **1. Recherche** : l'information attendue arrive-t-elle au modèle ? Un compte sans droit obtient-il un document réservé ? | Une information absente du contexte ne peut pas donner une réponse juste | Donne toujours le même résultat, sans carte graphique : il arrête vite, et tourne en intégration continue |
| **2. Réponses** : bon chiffre ou bon mot, refus quand rien ne répond, valeur réservée jamais dite, bonne source citée | Voit ce que l'étage 1 ne peut pas voir : les consignes, la température, le modèle | Plus lent, et une réponse varie d'une fois à l'autre : il faut répéter |
| **3. Juge automatique** : un modèle note la réponse entière | Voit une phrase fausse à côté du bon chiffre | **En avis seulement**, voir ci-dessous |

L'étage 1 lit un **instantané** du [corpus d'exemple](evaluer_avec_rag_evaluation.md), 45 documents fictifs : passages, graphe, vecteurs, et notes de reclassement calculées d'avance. Il exécute le vrai code de recherche de la version. Ce que l'instantané ne connaît pas donne « non mesurable ».

### La règle

Les seuils sont dans [`seuils.toml`](../evaluation/qualite/seuils.toml), écrits et enregistrés dans git **avant la première mesure**.

1. **Question par question.** 110 questions : 90 avec réponse, 15 sans réponse dans les documents, 5 sur des documents réservés. Chacune est comparée à elle-même, pas une moyenne à une autre.
2. **La référence répond 5 fois.** Réussie 4 fois au moins, une question est acquise. Une fois au plus, elle est ratée. Entre les deux, elle est instable et ne compte pas.
3. **Un écart se rejoue.** La version répond une fois ; si le résultat diffère de la référence, la question est reposée jusqu'à 3 fois. Un échec compte s'il se produit 2 fois.
4. **40 questions graves** (sécurité, droits, réponse inventée) : une seule perte confirmée bloque.
5. **Les autres se comptent ensemble**, par un test des signes : à qualité égale, une question qui change a une chance sur deux d'être une perte. La porte bloque si le hasard donnerait un tel écart moins de 1,7 fois sur 100, soit 6 pertes sans gain, ou 9 pertes pour 1 gain. Trois comparaisons à 1,7 % font 5 % au total. Les questions graves s'ajoutent à ce risque : il est mesuré plus bas.

### Pourquoi le juge automatique ne bloque pas

Il a été mesuré sur la correction des tableaux du [25 décembre](evaluation_du_2026-12-25/bilan.md), dont le gain est établi par des questions écrites pour elle.

- **Il ne voit pas ce gain** : sur 25 questions, 13, 13 et 14 réponses justes avant, 17, 17 et 16 après. Comparé question par question, l'écart peut venir du hasard (p entre 0,13 et 0,75).
- **Il change d'avis** : de 1 à 5 questions sur 25, d'un passage à l'autre de la même version.
- **Il est lent** : 24 à 32 minutes pour 52 questions.
- **Aucun humain ne l'a validé.**

Il se lance à part, avec [RAG-Evaluation](evaluer_avec_rag_evaluation.md). Il pourra bloquer quand une personne aura noté les mêmes réponses et que l'accord sera suffisant.

## Changer la référence

La référence est `evaluation/qualite/reference.json`, versionnée dans git. **Le propriétaire du chat décide**, jamais la porte elle-même.

1. La version est passée et mise en service, ou une perte est acceptée en connaissance de cause.
2. `make qualite-reference PAR="qui décide" MOTIF="pourquoi"` : @TREF@. La commande refuse sans nom ni motif, et refuse une version qui laisse lire un document réservé.
3. Relire le diff, une ligne par question, puis l'enregistrer dans git.

Ne pas la refaire pour faire disparaître un blocage. Une suite de petites baisses, chacune acceptée, ne se voit que dans l'historique de ce fichier.

Autres changements :

- **Ajouter une question** : dans `questions.yaml`, puis `python -m evaluation.qualite.instantane modeles`, puis refaire la référence.
- **Changer de modèle d'encodage ou de reclassement** : l'index change aussi. Refaire l'instantané avec l'[espace d'évaluation](evaluer_avec_rag_evaluation.md) (`python -m evaluation.qualite.instantane textes`, puis `modeles`), puis la référence.
- **Changer un seuil** : dater et justifier ici, avant de mesurer.
