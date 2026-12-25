# Évaluer l'agent avec RAG-Evaluation

[RAG-Evaluation](https://github.com/floSa/RAG-Evaluation) note n'importe quel RAG à partir d'un corpus annoté : il lui envoie des documents, lui pose des questions, et compare ses réponses à celles attendues. Il lui demande pour cela quatre endpoints. Cette page dit comment l'agent les ouvre, comment lancer une évaluation, et ce qu'elle ne mesure pas.

## Conception

La difficulté : l'agent ne possède aucun document. C'est RAG-Ingestion-Pipeline qui les lit, les découpe et les range ; l'agent ne fait que chercher et répondre.

| Endpoint | Ce que l'agent en fait |
| --- | --- |
| `POST /ingerer` | dépose les fichiers dans un dossier à part, puis les confie au **vrai service d'extraction** de l'ingestion (`POST /extract`, `GET /jobs/{id}`), comme le fait Dagster |
| `GET /index` | lit la base vectorielle, et décrit l'agent : réglages, prompts, code, index. La version change dès que l'un change |
| `POST /rechercher` | appelle les nœuds de l'agent : réécriture, traduction, recherche, reclassement |
| `POST /repondre` | appelle `/answer`, et rend sa réponse mot pour mot |

### Les solutions comparées

| Solution | Pour | Contre |
| --- | --- | --- |
| A. Une collection à part, dans la base de l'utilisateur | rien de plus à démarrer | l'ingestion écrit dans des noms fixes (`rag_documents`, `rag_space`) : il faudrait la modifier, et une erreur de nom toucherait les vrais documents |
| **B. Une seconde pile, avec le même code** (retenue) | vraie ingestion, vrai agent ; rien en commun avec la pile de l'utilisateur | six conteneurs de plus pendant l'évaluation |
| C. Une petite ingestion écrite dans l'agent | un seul processus | on noterait une copie simplifiée, pas le système utilisé |

B est retenue : c'est la seule qui mesure le vrai chemin sans toucher à l'autre dépôt ni aux vrais documents.

### Ce qui protège les documents de l'utilisateur

1. L'espace d'évaluation a ses propres conteneurs, volumes, réseau et ports (`evaluation/compose.yml`).
2. L'ingestion refuse d'écrire (409) si la base lue contient un document étranger au corpus envoyé.
3. Les fichiers sont désignés par un chemin (`/evaluation/documents`) qui n'existe que dans cet espace : le service d'extraction de l'utilisateur répondrait « introuvable » avant d'écrire.
4. Aucun endpoint n'efface. Seul `evaluation.sh vider` supprime, et seulement cet espace.

### Ce qui garde la porte fermée

Les endpoints vivent dans `src/evaluation/`, que le service habituel n'importe pas et que son image Docker ne contient pas. Ils n'existent que dans un processus lancé exprès (`python -m src.evaluation`), qui refuse de démarrer sans `EVALUATION_ENDPOINTS=true` ni `API_KEY`, et n'écoute que sur `127.0.0.1` : l'adresse est dans le code, ce n'est pas un réglage.

## Lancer une évaluation

Il faut `RAG-Ingestion-Pipeline` et `RAG-Evaluation` à côté de ce dépôt (sinon : `INGESTION_DIR=…` et `KIT_DIR=…` au premier appel), LLM-Service démarré, et environ 5 Go de mémoire libre. Le premier `monter` construit l'image d'extraction. Aucun modèle n'est téléchargé : ceux de l'ingestion sont copiés.

`KIT_DIR` désigne le dossier `service-evaluation/`, où le kit écrit ses résultats. Pour garder le dépôt propre, travailler sur une copie.

```bash
evaluation/evaluation.sh monter          # stores et extraction, à part ; écrit evaluation/.env
```

Donner une clé LLM-Service à l'agent évalué, depuis `LLM-Service/service` :

```bash
./scripts/cle.sh creer agent-evaluation --hote --dans <RAG-Agent-Chat>/evaluation/.env --noms LLM_SERVICE_URL,LLM_API_KEY
```

Le kit a besoin de la sienne (`KIT_LLM_CLE`, dans son `.env`) et d'un modèle juge **différent de celui qui répond**, dans son `config/kit.yaml` ; y mettre aussi `rag.adresse: http://127.0.0.1:8100`. Puis, dans un premier terminal :

```bash
evaluation/evaluation.sh servir
```

Dans un second :

```bash
evaluation/evaluation.sh corpus                                                 # petit corpus fictif
evaluation/evaluation.sh kit importer corpus_annote/corpus.json --sans-langfuse
evaluation/evaluation.sh kit appeler-rag                                        # vérifie les quatre endpoints
evaluation/evaluation.sh kit evaluer --rag resultats/reponses_du_rag/<version> --sans-langfuse
```

`evaluation.sh kit` lance le kit en joignant la clé d'accès : lui-même ne sait pas en envoyer une.

**Une seconde configuration** : arrêter `servir`, le relancer avec d'autres réglages, puis refaire les deux dernières commandes. L'index est gardé.

```bash
evaluation/evaluation.sh servir AUTO_SELECT_TOP_K=1 HYBRID_SEARCH=false
evaluation/evaluation.sh kit comparer resultats/evaluations/<A> resultats/evaluations/<B>
```

**Un autre corpus**, ou la fin : `evaluation/evaluation.sh vider` supprime l'espace d'évaluation, et lui seul. Révoquer ensuite la clé (`cle.sh revoquer agent-evaluation`).

## Lire le rapport

`resultats/evaluations/<corpus>_<version>/RAPPORT.md`. Dans l'ordre :

1. **Ingestion** : les passages annotés sont-ils dans l'index ? Sinon, le défaut est dans RAG-Ingestion-Pipeline.
2. **Recherche** : sont-ils dans les `k` premiers ? `k` vaut `AUTO_SELECT_TOP_K`, le nombre de sections que `/answer` donne au modèle.
3. **Réponse** : juste, fidèle, citée, ou abstention à raison ?
4. **Le croisement** dit quel étage a fauté, question par question.

Relire une dizaine de notes du juge avant de croire « Réponses justes » : `fichiers_techniques/resultats_par_question.csv` donne sa justification.

Le dernier résultat : [bilan du 25 décembre 2026](evaluation_du_2026-12-25/bilan.md), avec un juge différent du modèle qui répond. Le précédent, relu note par note : [24 décembre 2026](evaluation_du_2026-12-24/lecture.md).

## Ce que l'évaluation ne mesure pas

| Limite | Raison |
| --- | --- |
| Le choix des sources par l'utilisateur | l'évaluation passe par `/answer`, qui prend les mieux classées ; dans l'interface, c'est l'utilisateur qui coche |
| Les droits d'accès | l'agent n'en a pas : il montre tout à tout le monde. `filtre_droits` vaut faux, et le rapport compte les documents interdits remontés |
| La qualité de la lecture des scans | l'ingestion ne garde pas le texte des pages avant découpage : `pages` est vide, et le kit refuse un corpus qui contient des scans |
| Le HTML | son nettoyage est fait par Dagster, que la porte n'appelle pas : le format est refusé plutôt que mal mesuré |
| Le coût | toujours 0, le modèle est local |

Deux précautions de lecture :

- **L'abstention** est reconnue à la phrase que `prompts/system.txt` impose, quel que soit le sujet nommé, et seulement si la réponse ne cite rien. Une abstention dite autrement compte comme une réponse ; avec le modèle `chat`, qui refuse puis cite des sources à côté, c'est arrivé jusqu'à quatre fois sur 52 questions.
- **La traduction de la question** échoue en silence quand le modèle est saturé (60 s d'attente) : la recherche continue sans elle. Chercher « Traduction indisponible » dans le journal de `servir` ; s'il y est, refaire la mesure.

## Version de ChromaDB

RAG-Ingestion-Pipeline est en 1.5.9 depuis le 24 décembre 2026 au soir ; `evaluation/compose.yml` prend l'image et le client qu'il déclare, et range les données dans `/data`. Vérifié : elles survivent à une recréation du conteneur. **L'évaluation du 24 décembre, elle, a tourné avec la 0.6.3** ; celle du [25 décembre](evaluation_du_2026-12-25/bilan.md) avec la 1.5.9. Un espace créé avant ce changement est à refaire (`vider`, puis `monter`).
