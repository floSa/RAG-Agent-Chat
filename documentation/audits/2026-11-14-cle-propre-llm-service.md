# Clé propre de l'application sur LLM-Service — vérification du 14 novembre 2026

Document daté, versé après mesure, non réécrit — même règle que les autres fichiers de ce répertoire (cf. [README.md](README.md)). Il fait suite à [2026-11-11-branchement-llm-central.md](2026-11-11-branchement-llm-central.md).

## Ce qui a changé

L'application n'utilise plus la clé maîtresse de LLM-Service (`LITELLM_MASTER_KEY`) : elle a reçu sa clé propre, nommée `rag-agent-chat`, créée et écrite dans le `.env` (non versionné) par :

```bash
~/mes_projets/Projet-IA/LLM-Service/scripts/cle.sh creer rag-agent-chat \
  --dans <dépôt>/.env --noms LLM_HOST,LLM_API_KEY
```

`LLM_HOST` a ensuite été remis sans `/v1` (`http://llm-central:8080`), car `src/agent/dialecte_llm.py` ajoute `/v1` lui-même. Procédure : `LLM-Service/docs/brancher-une-application.md`. Révocation : `scripts/cle.sh revoquer rag-agent-chat` ; consommation : `scripts/cle.sh consommation` (depuis le dépôt LLM-Service).

## L'essai réel

`mesuré` le 14 novembre 2026, hors conteneur :

```bash
LLM_HOST=http://127.0.0.1:8080 uv run python -c "import asyncio; from src.agent.llm import generate; print(asyncio.run(generate('Quelle est la capitale de la France ?', [])))"
```

Réponse : abstention attendue sans document — *« Je n'ai pas trouvé d'information … dans les documents fournis. »* — et 658 jetons comptés sur la clé `rag-agent-chat` (`scripts/cle.sh consommation`).
