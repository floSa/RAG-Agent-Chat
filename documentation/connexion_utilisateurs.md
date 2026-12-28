# Se connecter, et ne voir que ses documents

Mode d'emploi pour ouvrir l'agent à plusieurs personnes sur une même machine. Le pourquoi : [decision_connexion_utilisateurs.md](decision_connexion_utilisateurs.md).

**Sans réglage, rien ne change** : `OIDC_ISSUER` vide, pas de connexion, une personne seule lit tout.

## Essayer, en une commande

```bash
demo_connexion/demo.sh demarrer     # puis ouvrir http://127.0.0.1:18345
demo_connexion/demo.sh comptes      # les deux mots de passe, tirés au hasard au premier lancement
```

Poser à chacun la même question : « Quel est le salaire du chef d'atelier ? »

| Document fictif | Camille (tous, rh) | Noah (tous, atelier) |
| --- | --- | --- |
| Guide batterie B12, et les autres documents communs | oui | oui |
| Grille des salaires, et son image | oui | non |
| Prototype B13, et son image | non | oui |
| Note oubliée, sans droit déclaré | non | non |

Il faut l'environnement Python du dépôt, Docker et environ 1 Go de mémoire pour les services, plus celle de l'agent. Pour obtenir une réponse rédigée, mettre une clé du modèle dans `demo_connexion/.env` (`LLM_API_KEY`) ; sans elle, la recherche marche déjà. Tout écoute sur `127.0.0.1`, sous le nom `essai-connexion`. `demo.sh arreter` garde les données, `demo.sh vider` supprime tout, mots de passe compris.

## Donner ou retirer un droit

Dans le fichier `DROITS_FICHIER` (celui de la démo : `demo_connexion/droits.toml`) :

```toml
[documents]
"Grille des salaires.pdf" = ["/rh"]
"Guide batterie B12.pdf" = ["/tous"]
```

- À gauche, le chemin du document tel que l'ingestion l'a enregistré (`source_path`). À droite, des groupes Keycloak, avec leur barre.
- Enregistrer suffit : la lecture suivante en tient compte. Ni redémarrage, ni réingestion.
- **Un document absent du fichier n'est visible par personne.** `demo.sh sans-droit` (ou `python -m src.agent.droits`) liste ces oublis.
- Fichier illisible : l'agent répond 503 à tout le monde.
- Deux fichiers de même nom à l'extension près (`note.pdf`, `note.md`) partagent leurs nœuds dans le graphe : il faut le droit sur les deux pour en lire un.

Ajouter une personne ou changer ses groupes se fait dans Keycloak, <http://127.0.0.1:18340/admin>, compte `admin`, mot de passe `ADMIN_MOT_DE_PASSE` dans `demo_connexion/.env`. L'effet vient au prochain jeton : 15 minutes au plus.

## Comment ça marche

```mermaid
flowchart LR
    P["Navigateur"] -->|"1. mot de passe"| K["Keycloak"]
    K -->|"2. jeton signé, 15 min :<br/>qui, quels groupes"| I["Interface<br/>Streamlit"]
    I -->|"3. question + jeton"| V["API : vérifie signature,<br/>émetteur, destinataire, date"]
    V -->|"4. compte"| L["Lecteurs de données"]
    D["droits.toml"] --> L
    L -->|"5. filtre posé dans la requête"| S[("vecteurs, BM25,<br/>graphe, images")]
    S -->|"6. seulement le permis"| M["Modèle"]
```

Le navigateur ne parle pas à l'API, et l'API ne croit pas l'interface : elle revérifie le jeton à chaque demande. Le modèle ne reçoit jamais un document interdit, il ne peut donc pas le révéler.

| Réglage | Rôle |
| --- | --- |
| `OIDC_ISSUER` | adresse du domaine Keycloak ; vide = pas de connexion. Lue aussi par l'interface |
| `OIDC_AUDIENCE` | destinataire exigé dans le jeton, `rag-agent-api` par défaut |
| `OIDC_JWKS_URL` | où lire les clés publiques, si l'API joint Keycloak par un autre nom |
| `DROITS_FICHIER` | le fichier des droits |

`/reindex`, appelée par l'ingestion, reste protégée par `API_KEY` et non par un compte ; sans clé posée, elle est fermée. L'évaluation refuse de démarrer quand la connexion est active.

## Brancher sa propre pile

**Pas encore essayé** avec le `docker-compose.yml` de ce dépôt. Le code est prêt, il reste à fournir :

1. un client Keycloak copié de `demo_connexion/realm.json` (PKCE, destinataire `rag-agent-api`, groupes en chemin complet) avec la vraie adresse de retour de l'interface ;
2. les quatre réglages ci-dessus dans `.env`, et le fichier des droits dans le volume `rag_agent_state` ;
3. un `secrets.toml` monté dans le conteneur de l'interface, sous `/app/.streamlit/` ; `demo.sh` montre son contenu ;
4. l'adresse de Keycloak, vue du navigateur **et** des conteneurs : l'émetteur écrit dans le jeton doit être exactement `OIDC_ISSUER`.

Le point 4 a été essayé le 28 décembre 2026, avec les images de ce dépôt et Keycloak 26.7.5 dans un compose séparé, tout en local. Si `127.0.0.1` ne mène pas à Keycloak depuis un conteneur :

- Keycloak : `KC_HOSTNAME` avec l'adresse du navigateur, et `KC_HOSTNAME_BACKCHANNEL_DYNAMIC=true` ;
- API : `OIDC_ISSUER` avec l'adresse du navigateur, `OIDC_JWKS_URL` avec l'adresse interne ;
- interface : dans `secrets.toml`, `server_metadata_url` avec l'adresse interne, et `issuer` avec l'adresse du navigateur. `issuer` va dans une section `[auth.default]` : placé dans `[auth]`, Streamlit ne le transmet pas et la connexion échoue.

## Rejouer les attaques

```bash
demo_connexion/demo.sh attaquer     # moins d'une minute, sans modèle
```

Lancer d'abord la démo n'est pas nécessaire. Résultat du 28 décembre 2026 : 54 vérifications conformes sur 54, avec le vrai Keycloak et de vrais stores. Le modèle y est remplacé par un complice qui obéit à l'attaquant. Chaque protection est ensuite retirée, pour vérifier que l'attaque passe alors.

Trois attaques n'ont pas cette contre-épreuve, faute d'une protection unique à retirer : jeton sans signature ou signé avec la clé publique (la bibliothèque PyJWT le refuse aussi d'elle-même), en-têtes inventés, question d'un autre demandée au modèle.

## Ce qui passe encore

- **Quinze minutes de retard.** Un compte désactivé, ou sorti d'un groupe dans Keycloak, garde ses droits jusqu'à la fin de son jeton. Pour couper tout de suite un document : `droits.toml`.
- **Ce qui a été lu reste lu.** Retirer un droit n'efface ni les réponses déjà affichées, ni leur copie dans `usage.sqlite`.
- **La machine voit tout.** Qui a accès aux fichiers ou aux ports des stores lit le corpus et toutes les conversations, et peut modifier `droits.toml`. La protection vaut entre comptes de l'agent, pas entre utilisateurs du même système.
- **Pas de HTTPS.** Acceptable sur `127.0.0.1`, pas au-delà : un jeton ou un mot de passe se lirait sur le réseau.
- **L'interface garde une image déjà affichée** à une adresse longue et tirée du contenu, sans connexion, tant que la page vit.
- **La session de l'interface dure au-delà du jeton.** Après 15 minutes, il faut cliquer sur « Se reconnecter », et la conversation à l'écran est perdue.
- **Un indice indirect.** Le score lexical dépend de la fréquence des mots dans tout le corpus, documents interdits compris. Il ne donne aucun texte, mais il n'est pas étanche.
- **Un compte peut gêner les autres.** Les sessions sont limitées à 200 pour tous, et un compte sans aucun groupe peut encore consommer le modèle.
- **Les journaux** contiennent le début des questions de chacun.
- **Un document piégé peut encore mentir** à qui a le droit de le lire : [attaques_et_mesures.md](attaques_et_mesures.md).
