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
