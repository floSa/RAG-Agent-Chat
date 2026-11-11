# Branchement du chat sur LLM-Service (llm-central) — vérification du 11 novembre 2026

Document daté, versé après mesure, non réécrit — même règle que les autres fichiers de ce répertoire (cf. [README.md](README.md)). Il consigne la vérification réelle faite au moment du branchement du modèle de réponse sur LLM-Service (branche `service-llamacpp`), en remplacement de `vllm-central`. L'embedding et le reranking (sentence-transformers, cross-encoder) ne sont pas concernés et restent en local.

## Ce qui a changé

`LLM_HOST`, `LLM_MODEL` et la nouvelle clé `LLM_API_KEY` (en-tête `Authorization: Bearer`, portée par `Dialecte.headers` dans `src/agent/dialecte_llm.py`). Détail des fichiers modifiés dans le commit de configuration et le commit de code de ce même lot.

## Le service, avant tout essai

`mesuré` le 11 novembre 2026, `curl -s -H "Authorization: Bearer ****" http://127.0.0.1:8080/v1/models` : HTTP 200, catalogue listant `chat` (mode `chat`, `max_input_tokens` et `max_output_tokens` à 16384), ainsi que `embed`, `rerank`, `transcribe` et les identifiants de poids sous-jacents.

## L'essai réel, à travers le client du dépôt

Deux appels à `src.agent.llm.generate()` (le point d'entrée réel du dépôt, celui que `generate_stream` sert à `/answer` et `/chat/*`), `LLM_HOST` basculé sur `http://127.0.0.1:8080` pour l'exécution hors conteneur (le `.env` du dépôt, lui, porte `http://llm-central:8080`, l'alias joignable depuis `agent-api` sur `llm-net`) :

- Sans aucune source fournie, question « Quel est le taux de la prime de service ? » (variante : capitale de la France) : le modèle s'abstient conformément au prompt système (« Tu es un assistant utile. Réponds en te basant uniquement sur les sources fournies. ») — réponse obtenue : *« Je n'ai pas trouvé d'information sur ce sujet dans les documents fournis. »*
- Avec une `SectionContext` d'essai portant `Le taux de la prime de service est fixe à 15% du salaire de base. [src:essai-001]` : réponse obtenue, verbatim : *« Le taux de la prime de service est fixe à 15% du salaire de base. [src:essai-001] »* — le marqueur de citation est repris tel quel, signe que le dialecte OpenAI (`chat_template_kwargs.enable_thinking: false`) et la lecture de la réponse non-flux fonctionnent de bout en bout contre LLM-Service.

Sonde de santé, même mécanisme que `/health` : `asyncio.run(src.api.main._sonder_moteur())` → `True`, requête `GET http://127.0.0.1:8080/v1/models` journalisée en HTTP 200 — sans l'en-tête `Authorization` ajouté dans ce lot, cette sonde aurait reçu HTTP 401 et le healthcheck Docker du service (`curl -sf http://localhost:8000/health`) aurait fini par se déclarer `unhealthy`.

`GET /version` sur LLM-Service rend HTTP 404 (ce n'est pas un vLLM) : `_sonder_moteur_llm()` rend donc `moteur_llm: null` dans `/health`, comme le code le prévoit déjà pour un serveur qui ne se nomme pas sur cette route — comportement documenté dans [moteur_llm.md](../moteur_llm.md), non bloquant.

## Tests automatisés

`uv run pytest tests/unit/` (Python 3.12.13, environnement `uv venv --python 3.12` recréé pour ce lot) : 1319 tests collectés, 1315 passés. Les 4 échecs restants préexistent sur `main` avant ce lot et lui sont étrangers — `tests/unit/test_peripherique_torch.py` (3) et `TestLEnvironnementDExecutionEstCeluiDuProtocole::test_la_pile_cuda_n_a_pas_atterri_dans_l_environnement` (1), qui mesurent que l'environnement d'exécution porte un build torch CPU conforme au protocole du §2.2 — ce poste a installé un build CUDA. Rejoué sans ce lot (`git stash`) : mêmes 4 échecs, à l'identique.

## Reste à faire côté utilisateur

- `.env` local mis à jour par ce lot (non versionné) : vérifier qu'aucun autre poste de déploiement ne porte encore l'ancien `.env` (avec `OLLAMA_HOST`/`OLLAMA_MODEL`, absent de `LLM_HOST`/`LLM_MODEL`) avant bascule en production.
- `LLM_NUM_CTX` ramené de 32768 à 8192 dans `.env` (et resté à 8192 par défaut dans le code) pour tenir sous les 16384 jetons par requête de LLM-Service : à élargir seulement si une mesure du prompt réel le justifie, cf. [llm.md](../llm.md).
- `moteur_llm` de `/health` restera `null` tant que LLM-Service n'expose pas de route de version reconnue par `_sonder_moteur_llm` (`/version` rend 404) : non bloquant, mais `--compare` entre deux relevés perd ce signal.
