# Décision : la connexion des utilisateurs

Faut-il faire se connecter les personnes avant qu'elles posent une question, et avec quel outil ? **Décidé le 25 décembre 2026 : option C, Keycloak, en option.** Développé et attaqué sur une pile de démonstration, pas encore branché sur la pile Docker habituelle. L'utiliser : [connexion_utilisateurs.md](connexion_utilisateurs.md).

## Le besoin

Sans connexion, l'agent ne sait pas qui lui parle ([SECURITY.md](SECURITY.md#qui-peut-appeler-quoi)).

- Une personne seule sur sa machine : rien à faire.
- Plusieurs personnes : il manque trois choses. Savoir **qui** demande, garder à chacun **ses conversations**, et ne montrer à chacun que **les documents qu'il a le droit de lire**. Une clé d'API ne donne aucune des trois : elle est la même pour tous.

La troisième est la plus importante, et la connexion seule ne la règle pas. Elle dit qui est la personne ; c'est la recherche qui doit ensuite écarter ses documents interdits.

## Les options

| | A. Rester local | B. Un portail devant l'interface | C. Keycloak, avec un jeton par personne |
| --- | --- | --- | --- |
| Principe | l'agent n'écoute que sur la machine, clé d'API en option | un service (oauth2-proxy, Authelia) demande la connexion avant d'afficher la page | la page fait se connecter la personne, puis présente son jeton signé à l'API, qui le vérifie |
| L'API sait qui demande | non | non, sauf à croire un en-tête posé par le portail | oui, sans devoir faire confiance à la page |
| Conversations séparées | non | non | oui |
| Droits par document | non | non | possible |
| À faire tourner en plus | rien | un petit service | Keycloak et sa base : 1 à 2 Go de mémoire |
| Entretien | nul | mises à jour du portail | mises à jour régulières, sauvegarde des comptes |
| Convient à | une personne | une équipe qui a le droit de tout lire | plusieurs personnes, des droits différents, d'autres applications à brancher |

Si l'organisation a déjà un fournisseur d'identité (Entra ID, Google Workspace…), l'option C s'y branche directement : le code de l'agent est le même, Keycloak devient inutile.

## La recommandation

**A tant qu'une seule personne utilise l'agent. C dès la deuxième. Pas B.**

B paraît moins cher, mais son travail serait jeté : l'API resterait aveugle, donc ni les conversations ni les documents ne seraient séparés. Et le contrôle doit vivre dans l'API : une page se contourne en appelant l'API directement.

Un principe à garder : **le modèle n'est jamais une porte**. Lui écrire « ne montre pas ce document à Paul » est une consigne, et [les mesures](attaques_et_mesures.md) montrent qu'une consigne se contourne. Un document interdit ne doit jamais arriver dans le prompt.

## Où vivent les droits

Le vrai choix d'architecture. Deux solutions comparées.

| | Dans l'index : une étiquette sur chaque passage | **Retenu** : un fichier à part, `droits.toml` |
| --- | --- | --- |
| Mise en place | réingérer, ou réécrire chaque passage, dans deux dépôts | rien à réingérer |
| Retirer un droit | réécrire tous les passages du document | une ligne, effet à la lecture suivante |
| Vecteurs, BM25, graphe, images | quatre copies du droit, qui peuvent diverger | une seule source, lue par tous |
| L'agent écrit dans les stores | oui, ou bien l'ingestion s'en charge | non, il reste en lecture seule |
| Qui a changé quoi | à construire | l'historique du fichier, s'il est versionné |
| Très grand corpus | filtre court : quelques groupes | filtre long : la liste des documents permis |
| Oubli | dépend de l'ingestion | document invisible, listé par une commande |

Le filtre long se mesure. Sur 20 000 passages et 5 000 documents fictifs, ChromaDB répond en 4 ms sans filtre, 14 ms avec 10 documents permis, 22 ms avec 1 000 et 71 ms avec 5 000 (`mesuré` le 25 décembre 2026, médiane de 20 requêtes). C'est négligeable devant une génération de plusieurs secondes.

**Ce qui ferait passer à l'étiquette dans l'index :** des dizaines de milliers de documents ; des droits qui existent déjà dans la source (SharePoint, partage de fichiers) et qu'il faudrait suivre ; des droits par passage et non par document ; plusieurs agents lisant le même index.

## Les choix qui en découlent

- **Le filtre est dans les lecteurs, pas dans les routes.** Une route ajoutée demain est filtrée sans qu'on y pense. Lire sans compte établi lève une erreur au lieu de tout rendre.
- **Il est posé dans la requête, avant le classement.** Filtrer après laisserait trop peu de résultats, et ce vide dirait qu'un document interdit répond à la question.
- **Il s'applique deux fois sur le chemin du modèle** : à la recherche, puis à la lecture du graphe. Une session enregistrée avant le retrait d'un droit est donc filtrée à la reprise.
- **Interdit et inexistant donnent la même réponse, 404.** Un 403 confirmerait que le document ou la session existe.
- **Une conversation porte le `sub` de son propriétaire**, stable, là où un nom ou une adresse changent de main. Il est rangé dans l'état de la session : pas de colonne à ajouter, pas de migration.
- **Le jeton se vérifie sur place**, avec les clés publiques gardées cinq minutes. Un arrêt de Keycloak plus long ferme l'API.
- **`/reindex` garde la clé d'API** : c'est un programme qui l'appelle, pas une personne.
- **Les sessions créées sans connexion n'ont pas de propriétaire** : une fois la connexion activée, personne ne peut les reprendre.

## Ce qui reste à faire

| Étape | État |
| --- | --- |
| Identité, conversations, droits par document | fait, prouvé par des attaques |
| Pile Docker habituelle | à brancher : [quatre points](connexion_utilisateurs.md#brancher-sa-propre-pile) |
| Exploitation : HTTPS, sauvegarde et restauration des comptes, mises à jour de Keycloak | à faire avant tout usage hors de cette machine |

Le vrai coût est l'entretien : un fournisseur d'identité qu'on ne met plus à jour est pire que rien.

## Ce qui ferait changer d'avis

- Tout le monde a le droit de tout lire, et les conversations peuvent rester communes : B suffit.
- Personne pour suivre les mises à jour : un fournisseur d'identité géré plutôt que Keycloak.
