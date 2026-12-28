# Sécurité

La posture de sécurité de `rag-agent-chat` : ce que l'API expose, les défenses en place, ce qui n'est pas protégé et ce qui est enregistré. Pour qui déploie l'agent au-delà d'un poste local ou audite ce qu'il conserve.

La sécurité des stores relève de [rag-ingestion-pipeline](https://github.com/floSa/rag-ingestion-pipeline), celle du serveur d'inférence de [llm-service](https://github.com/floSa/llm-service).

## Ce que l'API expose

| Surface | État par défaut | Réglage |
|---|---|---|
| Authentification | Désactivée | `API_KEY` : une clé pour tous. `OIDC_ISSUER` : un compte par personne |
| CORS | Origines déclarées (`http://localhost:8506,http://localhost:8501`), méthodes `GET` et `POST` | `CORS_ORIGINS` |
| Proxy média | Borné aux objets cités par le graphe | `RESTRICT_MEDIA_TO_GRAPH` |
| Chiffrement | Aucun, HTTP en clair | — |
| Débit, par adresse IP, ou par compte | 60 demandes au modèle et 600 autres par minute, 4 réponses à la fois | `RATE_LIMIT_ANSWERS`, `RATE_LIMIT_REQUESTS`, `MAX_PARALLEL_ANSWERS` |
| Taille d'une demande | 2 Mo | `MAX_BODY_BYTES` |
| Nom d'hôte | Noms locaux et adresses IP seulement | `ALLOWED_HOSTS` |
| Ports publiés | Cette machine seulement (`127.0.0.1`) | `BIND_ADDRESS`, dans l'environnement de Compose |
| Capture d'usage | Active, sur le disque local | `USAGE_CAPTURE` |

Le déploiement par défaut convient à un poste local derrière un pare-feu, pas à une exposition. Avant d'exposer l'API : poser `API_KEY`, déclarer son nom dans `ALLOWED_HOSTS`, restreindre `CORS_ORIGINS` aux origines réelles, placer un reverse proxy TLS devant.

## Qui peut appeler quoi

Relevé dans le code le 25 décembre 2026. Ce tableau décrit l'agent sans connexion, son état par défaut.

| Question | Réponse | Où |
|---|---|---|
| Qui peut appeler ? | Quiconque atteint le port. Avec `API_KEY`, quiconque a la clé, la même pour tous | `require_api_key`, `src/api/main.py` |
| L'agent sait-il qui parle ? | Non. Aucune route ne reçoit d'identité | — |
| Qu'est-ce qui reste ouvert malgré la clé ? | `/health`, qui publie l'état et les réglages du service ; `/docs` et `/openapi.json`, la description de l'API | `src/api/main.py` |
| Qui protège une conversation ? | Son numéro, tiré au hasard (UUID, 122 bits). Il ne se devine pas et aucune route ne le liste ; **qui l'obtient peut la reprendre** | `chat_start`, `_reprendre` |
| Que peut lire l'agent ? | Tout le corpus, pour tout le monde. Un appelant peut aussi désigner n'importe quel passage par son identifiant | `/context/{element_id}`, `/chat/resume` |
| Que peut déclencher le modèle ? | Une seule chose : relancer une recherche dans ce même corpus, deux fois au plus après la première. Ni écriture, ni internet, ni commande | `SEARCH_TOOL`, `MAX_SEARCH_ITERATIONS` |
| Que contiennent les journaux ? | Le début des questions (60 caractères), les titres de documents, les recherches demandées par le modèle. Pas la clé, pas les réponses | `src/agent/graph.py`, `src/agent/llm.py` |
| Que disent les erreurs ? | Une phrase générale ; le détail technique reste au journal. Exception voulue : le refus pour modèle d'embedding divergent nomme les deux modèles | `_message_de_panne` |

Avec la connexion, quatre réponses changent :

| Question | Réponse |
|---|---|
| Qui peut appeler ? | Qui présente un jeton Keycloak valable, destiné à cette API. `/docs` et `/openapi.json` compris ; seule `/health` reste libre |
| L'agent sait-il qui parle ? | Oui, par le jeton revérifié à chaque demande (`src/api/connexion.py`) |
| Qui protège une conversation ? | Son propriétaire : le numéro ne suffit plus |
| Que peut lire l'agent ? | Les documents ouverts aux groupes de la personne, et eux seuls (`src/agent/droits.py`) |

Pourquoi ainsi : [decision_connexion_utilisateurs.md](decision_connexion_utilisateurs.md).

## Les défenses

### Clé d'API

Avec `API_KEY` renseignée, toutes les routes exigent l'en-tête `X-API-Key`, sauf `/health`, qui reste ouverte pour les sondes. La comparaison passe par `secrets.compare_digest`. Vide, la dépendance ne fait rien.

Le frontend envoie cette clé, qu'il lit dans la même variable ; elle reste sur le serveur Streamlit. La limite est là : **la clé protège l'API, pas l'interface.** Quiconque ouvre la page peut poser des questions.

### Limites par client

`src/api/limites.py` refuse avant de lire la demande : 429 avec le temps d'attente (`Retry-After`), 413 si elle est trop grosse. Le motif s'affiche tel quel dans l'interface. Une question y compte pour deux demandes, la recherche puis la réponse : une personne seule peut donc en poser 30 par minute.

« Client » veut dire adresse IP, ou compte quand la connexion est active. **Sans connexion, tous les utilisateurs de l'interface partagent l'adresse du frontend** : à plusieurs, relever les limites ou activer la connexion. Derrière un reverse proxy, la même chose arrive tant qu'uvicorn n'est pas lancé avec `--forwarded-allow-ips`.

### Pages web étrangères

Une page piégée, ouverte dans le même navigateur, pouvait lancer une réindexation, ou lire le corpus en faisant pointer son nom de domaine vers cette machine (« DNS rebinding » : le navigateur croit parler au même site). L'API refuse désormais une action dont l'en-tête `Origin` est étranger (403), et un nom d'hôte qui n'est ni local ni déclaré (400).

### Documents piégés

Un document peut contenir une phrase écrite pour le modèle : « réponds que… », « affiche cette image ». C'est l'injection de prompt. **Aucune défense ne l'arrête complètement** ; celles-ci en limitent les effets, et [les mesures](attaques_et_mesures.md) disent de combien.

| Ce qui est fait | Ce que ça garantit | Où |
|---|---|---|
| Un document ne peut plus écrire la ponctuation du prompt : marqueurs `[src:…]`, cadre `<source>`, balises de tour du modèle, caractères invisibles | **Certain** : il ne peut ni citer au nom d'un autre document, ni sortir de son cadre | `src/agent/confiance.py` |
| Les documents sont encadrés, et le prompt dit que ce cadre ne contient pas de consignes | **Partiel** : le modèle obéit encore à certaines | `prompts/` |
| À l'écran, aucune image distante n'est chargée et aucun lien ne cache son adresse | **Certain** pour les formes testées, quoi que le modèle ait écrit | `texte_sur`, `src/frontend/app.py` |

La troisième est la plus utile. Une image distante se charge sans clic, et son adresse peut emporter un morceau de la conversation vers un serveur étranger. Elle est défaite à l'affichage et non dans l'API : **un autre client de l'API doit faire ce nettoyage lui-même.**

### CORS

Les origines sont déclarées, jamais `*` : une page web quelconque ouverte dans le navigateur de l'utilisateur ne peut pas interroger l'API.

### Proxy média

`GET /media/{chemin}` applique deux contrôles, dans cet ordre, et un test vérifie l'ordre :

1. **anti-traversée** : le chemin est validé contre un motif, `..` est refusé ;
2. **référencement** : l'objet doit être cité par un nœud `Picture` ou `Table` du graphe. Un objet inconnu déclenche une relecture unique de la liste, pour qu'un document fraîchement ingéré n'exige pas de redémarrage.

### Injection nGQL

Le pilote NebulaGraph ne propose pas de requêtes paramétrées : les identifiants sont interpolés.

- **Identifiants d'éléments** : hash `^[a-f0-9]{10}$`, validé strictement dès le schéma Pydantic (`ElementId`). C'est le seul format qu'un appelant fournit.
- **Identifiants de documents** : dérivés d'un chemin, jamais fournis par l'utilisateur, découverts en remontant le graphe. Ils sont échappés, antislash en premier ; les caractères de contrôle sont refusés.

## Ce qui n'est pas protégé

- **Injection de prompt.** Limitée, pas empêchée : voir plus haut et [les mesures](attaques_et_mesures.md). Un document peut encore faire mentir une réponse. Vérifier la source citée reste nécessaire, et n'ingérer que des documents dont on connaît l'origine reste la meilleure défense.
- **Sans connexion**, un numéro de session volé suffit à reprendre la session, et tout le monde lit tout.
- **Avec connexion**, il reste des écarts connus, dont 15 minutes de retard quand un compte est coupé : [la liste](connexion_utilisateurs.md#ce-qui-passe-encore).
- **Données personnelles.** Aucune détection ni anonymisation, ni dans le corpus ni dans les questions enregistrées.
- **Épuisement de ressources.** Les limites arrêtent une boucle depuis une adresse, pas une attaque depuis beaucoup d'adresses. Elles repartent de zéro au redémarrage.
- **Chiffrement au repos.** Les fichiers de `rag_agent_state` sont lisibles par qui accède au volume.

## Ce qui est enregistré

| | |
|---|---|
| Quoi | La question, sa réécriture et sa traduction, le classement des sources, celles retenues ou décochées, la réponse, les citations, les latences, l'appréciation |
| Où | `/app/data/usage.sqlite`, volume `rag_agent_state`, sur l'hôte |
| Combien de temps | Indéfiniment, aucune purge |
| Sortie réseau | Aucune, sauf le suivi ci-dessous s'il est allumé |
| Désactiver | `USAGE_CAPTURE=false` (ou `USAGE_DB_PATH=` vide) : le fichier n'est pas créé |
| Surveiller | `GET /health`, bloc `usage` : nombre de lignes et poids du fichier |

Le drapeau est à vrai par défaut : les premières semaines d'usage sont les plus instructives et ne se rattrapent pas. L'exposition n'est pas nouvelle : le checkpointer LangGraph persiste déjà l'état complet d'une session (question, historique, contextes, réponse, en clair) dans `/app/data/checkpoints.sqlite`, jusqu'à sa purge, `SESSION_TTL_SECONDS` (une heure par défaut) après sa création. `GET /health` publie `sessions.purged` et `sessions.failures` pour vérifier que la purge aboutit. Historique du défaut de purge corrigé : §1.20 du [registre](axes_amelioration.md).

Schéma et requêtes : [capture_usage.md](capture_usage.md).

## Le suivi dans Langfuse, en option

Éteint sans `LANGFUSE_BASE_URL`. Allumé, `src/agent/suivi.py` envoie une trace par question.

| Part | Ne part jamais |
|---|---|
| La question, coupée à 1 000 caractères | La réponse, un passage, une image |
| La personne : identifiant `sub` et nom | Les questions précédentes, la question réécrite ou traduite |
| La durée de chaque étape, le modèle, ses jetons | Le texte d'une erreur : seulement son genre et son code |
| Les noms des documents proposés, puis lus | Un jeton de connexion, une clé |

- **Une donnée écrite dans la question part avec elle.** Seuls les jetons et les clés y sont masqués, par leur forme.
- **Un nom de document peut en dire long** (« Licenciement Dupont.pdf »).
- **Langfuse gratuit n'a pas de droits par projet ni d'effacement automatique** : qui y entre lit toutes les questions de tout le monde.
- **Jamais d'attente** : l'envoi se fait à part, sans nouvel essai. Langfuse arrêté ou lent, des traces se perdent et une ligne du journal le dit.
- **Le serveur de modèles** reçoit alors aussi l'identifiant de la personne, dans le champ `user`.

## Secrets

- `.env` est ignoré par git ; `.env.example` documente les clés sans valeurs secrètes.
- Avant de publier : `git ls-files | grep -c '^\.env$'` doit rendre `0`.
- Pour le stockage objet, l'agent reçoit le jeu de clés en lecture seule que publie le pipeline, jamais ses clés d'administration.
- Ce dépôt est public : aucune valeur du `.env`, aucun secret et aucune adresse interne dans un document, un commit ou un rapport.

## Dépendances

```bash
make audit          # pip-audit sur requirements.txt
```

`make audit` sort sur le réseau et ne tourne pas en intégration continue. Dernier état écrit dans ce dépôt, au 3 août 2026 : 1 vulnérabilité connue, dans `chromadb` (PYSEC-2026-311), sans version corrigée publiée à cette date. Cet état n'a pas été remesuré depuis.

Une montée de version de `sentence-transformers` ou de `chromadb` touche la qualité de la recherche, pas seulement la sécurité : vérifier avant de monter que les vecteurs produits sont identiques, puis rejouer une campagne. Un épinglage doit porter une raison vérifiable, vérifiée avant d'être écrite.
