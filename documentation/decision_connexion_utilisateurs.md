# Décision à prendre : la connexion des utilisateurs

Faut-il faire se connecter les personnes avant qu'elles posent une question, et avec quel outil ? Pour qui veut ouvrir l'agent à plusieurs personnes. **Rien n'est développé** : cette note prépare le choix.

## Le besoin

Aujourd'hui, l'agent ne sait pas qui lui parle ([SECURITY.md](SECURITY.md#qui-peut-appeler-quoi)).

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

## Ce que C change

**Les conversations.** Chaque session porte l'identifiant de son propriétaire (le champ `sub` du jeton, stable, pas son nom).

- `sessions_agent` et `usage.sqlite` gagnent une colonne `proprietaire`.
- `/chat/resume` et `/feedback` vérifient que la session appartient à la personne. Sinon, 404 et non 403 : un 403 confirmerait que la session existe.
- Un numéro de session volé ne suffit plus : c'est la seule attaque de conversation qui passe aujourd'hui.
- Les sessions et l'usage déjà enregistrés n'ont pas de propriétaire. À décider : les attribuer à la première personne, ou les effacer.
- Les limites de débit se comptent par personne et non plus par adresse. Aujourd'hui, tous les utilisateurs de l'interface partagent la même.

**Les droits par document.** Ils doivent être posés à l'ingestion, puis appliqués partout où un texte sort.

- RAG-Ingestion-Pipeline écrit, pour chaque passage, les groupes qui peuvent le lire. Sans indication, **personne** : un oubli doit cacher un document, pas le publier.
- Le filtre s'applique **avant** le classement, dans ChromaDB et dans l'index BM25. Filtrer après laisserait trop peu de résultats, et l'absence d'un document en dirait encore quelque chose.
- Les autres sorties ont le même filtre : `/context/{element_id}`, `/media/…`, et la sélection postée à `/chat/resume` et `/chat/simple`, qui accepte n'importe quel identifiant.
- Un droit retiré s'applique à la recherche suivante, pas aux réponses déjà données.

## Les étapes et leur coût

Estimations `supposé`, en jours de travail d'une personne. Chaque étape sert même si la suivante n'est jamais faite.

| Étape | Contenu | Effort | Preuve attendue |
| --- | --- | --- | --- |
| 1. Identité | Keycloak, connexion de la page Streamlit, vérification du jeton par l'API | 2 à 3 j | sans jeton, 401 ; jeton d'une autre application, 401 |
| 2. Conversations | propriétaire des sessions et de l'usage, débit par personne | 1 à 2 j | l'attaque « numéro de session volé » échoue |
| 3. Droits par document | étiquettes à l'ingestion, réingestion, filtre à chaque sortie | 4 à 6 j, sur deux dépôts | un document interdit n'apparaît dans aucune réponse, source ou image, mesuré par des attaques |
| 4. Exploitation | HTTPS, sauvegarde et restauration des comptes, suivi des mises à jour | 1 à 2 j, puis quelques heures par mois | une restauration réellement essayée |

Licence : 0. Mémoire : 1 à 2 Go. Temps ajouté à une demande : négligeable devant une génération, la signature du jeton se vérifiant sur place. Le vrai coût est l'entretien : un fournisseur d'identité qu'on ne met plus à jour est pire que rien.

Un piège de l'étape 1 : la campagne d'évaluation et l'appel de `/reindex` par l'ingestion sont des programmes, sans personne derrière. Il leur faut leur propre compte de service, ou garder la clé d'API pour ces seules routes.

## Ce qui ferait changer d'avis

- Tout le monde a le droit de tout lire, et les conversations peuvent rester communes : B suffit.
- Personne pour suivre les mises à jour : un fournisseur d'identité géré plutôt que Keycloak.
