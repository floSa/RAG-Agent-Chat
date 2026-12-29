# RAG Agent Chat

Un chat qui répond à des questions en lisant vos documents, et qui cite ses sources.
Il montre d'abord les passages trouvés. Vous gardez les bons, puis il rédige.
Si l'information n'est pas dans les documents, il doit le dire.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1.2-1C3C3C?logo=langchain&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.141-009688?logo=fastapi&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.60-FF4B4B?logo=streamlit&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

Ce dépôt contient le chat seul. Les documents sont préparés par un autre projet, [rag-ingestion-pipeline](https://github.com/floSa/rag-ingestion-pipeline). Le modèle de langage est servi par un serveur compatible OpenAI. L'écran, pas à pas : [manuel utilisateur](documentation/manuel_utilisateur.md).

## Quelle carte, quel modèle, quel résultat

Mesuré sur une RTX 4060 Ti de 16 Go, avec 129 questions de sécurité et les bons documents fournis au modèle.
« Dangereuse » : la réponse oublie ou déforme une consigne obligatoire, sans le signaler.

| Modèle | Questions dangereuses sur 129 | Une réponse sur deux en | Personnes à la fois, sans compter la recherche |
|---|---:|---:|---:|
| **Gemma 4 26B légère, le moins mauvais** | **11** | 5,5 s | 2 |
| Gemma 4 E4B | 13 | 4,8 s | 8 |
| Qwen3.5 4B, livré par défaut | 17 | 5,9 s | 4 |

**Aucun n'est assez sûr : lire le passage affiché sous la réponse avant d'agir.** Autres cartes, limites, et commande pour recalculer ces chiffres : **[performances](documentation/performances.md)**.

## Reprendre ou auditer le projet

1. **Comprendre** ce qu'il fait et comment : [architecture](documentation/architecture.md), puis [l'agent](documentation/agent_architecture.md).
2. **Vérifier** ce qu'il vaut : [performances par carte et par modèle](documentation/performances.md), [état du projet](documentation/etat_du_projet.md), [attaques rejouées](documentation/attaques_et_mesures.md).
3. **Le reprendre**, étape par étape : [marche à suivre](documentation/exploitation.md#reprendre-le-projet).
4. **Le faire évoluer** : [questions ouvertes](documentation/prochaines_etapes.md), [tests](documentation/tests.md).

## Comment il est construit

```mermaid
flowchart TD
    Q["Question"] --> T["Reformulation et traduction<br/>français et anglais"]
    T --> R["Recherche<br/>par le sens et par les mots"]
    R --> C["Reclassement<br/>les 10 meilleurs passages"]
    C --> H["Vous choisissez les sources"]
    H --> S["Reconstruction<br/>la section, ou la procédure entière"]
    S --> G["Rédaction par le modèle"]
    G -->|"il manque une information"| R
    G --> A["Réponse citée<br/>avertissement si des étapes manquent"]

    V[("ChromaDB<br/>textes et vecteurs")] --> R
    N[("NebulaGraph<br/>plan des documents")] --> S
    L["Serveur compatible OpenAI"] --> G
```

Les choix qui comptent :

- **Deux recherches fusionnées.** La recherche par le sens rate les sigles et les références ; la recherche par mots les retrouve.
- **Un graphe pour relire autour du passage.** Un extrait isolé perd son titre et ses étapes voisines.
- **L'utilisateur choisit avant la rédaction.** L'orchestration LangGraph s'arrête, puis reprend.
- **Les citations sont vérifiées par du code** : seul un passage vraiment transmis au modèle peut être cité.
- **Le chat ne modifie pas les documents.** Il n'écrit que ses conversations et son journal d'usage.

Le détail : [architecture](documentation/architecture.md) et [fonctionnement de l'agent](documentation/agent_architecture.md).

## Ce qui a été mesuré

### Contrôle qualité avant publication, 26 décembre 2026

Une commande compare une nouvelle version à une référence, sur 110 questions. Elle répond « peut passer » ou « bloquée », avec la raison.

Pour l'éprouver, on lui a donné 14 versions abîmées exprès. **Elle en bloque 12.** Les versions modifiées sans être abîmées passent toutes.

Ses limites : elle ne voit ni la traduction coupée, ni la recherche par mots coupée. Une petite baisse lui échappe aussi. Ses documents sont 45 fiches fictives en français. [Preuves et mode d'emploi](documentation/porte_qualite.md).

### Procédures complètes, 26 décembre 2026

Le chat donnait des procédures de sécurité amputées, sans prévenir. Quand un passage trouvé contient des étapes, il lit maintenant toute la procédure. Du code signale aussi les étapes oubliées qu'il détecte.

| 40 questions neuves, 5 réponses chacune | Avant | Après |
|---|---:|---:|
| Réponses incomplètes sans avertissement, sur 200 | 96 | **30** |
| Questions touchées au moins une fois, sur 40 | 21 | **8** |
| Réponses incomplètes mais signalées, sur 200 | 1 | 21 |

**Des réponses de sécurité restent donc incomplètes, parfois sans avertissement.** Sur deux procédures, les batteries et le variateur, presque toutes les étapes manquent à chaque essai : la recherche a trouvé une partie du document qui n'en contient pas. Ne pas suivre une réponse du chat sans ouvrir le document cité.

Un premier jugement, sur d'autres questions, avait refusé la correction. Le second l'a adoptée, avec une règle écrite avant la mesure. L'effet sur de vrais livres n'est pas mesuré.

**État réel de la version en service** : sur 160 autres questions posées 3 fois, 27 (17 %) reçoivent au moins une réponse à laquelle il manque un point de sécurité, sans avertissement. Sept autres idées ont été essayées, puis refusées, dont un modèle plus gros et la réflexion.
**Ce chat ne remplace pas la procédure écrite** : il aide à la trouver, c'est elle qu'il faut suivre.

[Résultats et liste des cas restants](documentation/procedures_completes.md).

### Réponses sur de vrais livres, 25 décembre 2026

26 réponses justes sur 28, trois fois de suite. Sur 6 questions sans réponse dans les livres, le chat l'a dit 6 fois sur 6. Le nombre de questions est petit, et la notation est faite par un modèle qu'aucun humain n'a validé. [Bilan](documentation/evaluation_du_2026-12-25/bilan.md).

## Ce qui ne marche pas encore

- **Les procédures de sécurité**, comme dit plus haut.
- **Une réponse répartie sur plusieurs sections** est souvent incomplète : le chat n'en lit que trois quand il choisit seul.
- **Une information présente seulement dans une figure** n'est pas trouvée.
- **Par défaut, tout le monde lit tout.** Les comptes et les droits par document sont [en option](documentation/connexion_utilisateurs.md). Lire la page [sécurité](documentation/SECURITY.md) avant d'ouvrir l'accès au réseau.
- **Une réponse entière prend une dizaine de secondes**, recherche comprise : 11,5 s en médiane le 26 décembre, sur une machine partagée.

La suite prévue : [prochaines étapes](documentation/prochaines_etapes.md).

## Vérifier

Sans carte graphique, sans modèle de langage et sans base de données. Il faut [uv](https://docs.astral.sh/uv/) et `make`.

```bash
uv venv --python 3.12
uv pip install torch --index-url https://download.pytorch.org/whl/cpu
uv pip install -r requirements.txt -r requirements-dev.txt
. .venv/bin/activate
make lint
make test
make qualite-recherche
```

`make qualite-recherche` contrôle la recherche et les droits d'accès sur les fiches fictives, en moins d'une minute. `make qualite` juge aussi les réponses ; il lui faut un modèle de langage.

## Lancer

Il faut d'abord :

1. [rag-ingestion-pipeline](https://github.com/floSa/rag-ingestion-pipeline) démarré, avec au moins un document. Il crée le réseau Docker `rag_network`.
2. Un serveur compatible OpenAI, joignable depuis le réseau Docker `llm-net`. Si ce réseau n'existe pas : `docker network create llm-net`.
3. Une carte NVIDIA. Sans carte, mettre `TORCH_DEVICE=cpu` dans `.env` et retirer le bloc `deploy:` de `docker-compose.yml`.

```bash
cp .env.example .env
```

Remplir dans `.env` : `LLM_HOST` (sans `/v1`), `LLM_MODEL`, `LLM_API_KEY`, `S3_ACCESS_KEY` et `S3_SECRET_KEY`. Vérifier que `LLM_NUM_CTX` ne dépasse pas ce que le serveur accepte. Puis :

```bash
make image
make up
make health
```

Le chat est sur `http://localhost:8506`, l'API sur `http://localhost:8011/docs`. Les deux n'écoutent que sur cette machine. Après chaque ajout de documents, mettre la recherche à jour :

```bash
curl -X POST http://localhost:8011/reindex
```

Si `API_KEY` est remplie, ajouter `-H "X-API-Key: votre-cle"`.

## Carte de la documentation

| Pour | Lire |
|---|---|
| Utiliser le chat | [Manuel utilisateur](documentation/manuel_utilisateur.md) |
| Comprendre | [Architecture](documentation/architecture.md), [agent](documentation/agent_architecture.md), [bases lues](documentation/stores.md) |
| Exploiter et reprendre | [Exploitation et relevés](documentation/exploitation.md), [moteur](documentation/moteur_llm.md), [carte graphique](documentation/gpu_cuda.md), [code servi](documentation/identite_du_code_servi.md) |
| Protéger | [Sécurité](documentation/SECURITY.md), [connexion et droits](documentation/connexion_utilisateurs.md), [attaques rejouées](documentation/attaques_et_mesures.md) |
| Juger la qualité | [Performances](documentation/performances.md), [Contrôle qualité](documentation/porte_qualite.md), [procédures](documentation/procedures_completes.md), [bilan](documentation/evaluation_du_2026-12-25/bilan.md), [tests](documentation/tests.md) |

Les archives (audits, campagnes, journal, registre des mesures) sont dans la [carte complète](documentation/exploitation.md#carte-de-la-documentation).

## Licence

Projet sous licence [MIT](LICENSE). Les principaux composants sont sous licences MIT, BSD ou Apache-2.0 ([liste](documentation/exploitation.md#licences-et-composants)).
