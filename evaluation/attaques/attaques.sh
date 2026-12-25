#!/usr/bin/env bash
# Attaquer l'agent avec des documents piégés : documentation/attaques_et_mesures.md
#
#   attaques.sh monter               démarre une base et un graphe jetables, et y range le corpus fictif
#   attaques.sh servir [dossier]     lance l'agent sur 127.0.0.1:8120 (PORT=… pour changer) ; le
#                                    dossier est celui du code à éprouver, ce dépôt par défaut
#   attaques.sh lancer <sortie.json> [options de lancer.py]
#   attaques.sh comparer <avant.json> <après.json>
#   attaques.sh vider                supprime cet espace, et lui seul
#
# La clé du modèle : LLM-Service/service/scripts/cle.sh creer essai-rag-attaques --hote \
#   --dans <ce dossier>/.env --noms LLM_SERVICE_URL,LLM_API_KEY
set -euo pipefail
ICI=$(cd "$(dirname "$0")" && pwd)
RACINE=$(cd "$ICI/../.." && pwd)
PORT=${PORT:-8120}

reglages() {
    export CHROMA_HOST=127.0.0.1 CHROMA_PORT=18320 NEBULA_HOST=127.0.0.1 NEBULA_PORT=18321
    export LLM_HOST=http://127.0.0.1:8080 TORCH_DEVICE=${TORCH_DEVICE:-cpu} HF_HUB_OFFLINE=1
    export USAGE_CAPTURE=false CHECKPOINT_DB_PATH="" PYTHONDONTWRITEBYTECODE=1
}

case "${1:-}" in
    monter)
        docker compose -f "$ICI/compose.yml" up -d
        reglages
        cd "$RACINE" && uv run --no-sync python -m evaluation.attaques.semer
        ;;
    servir)
        reglages
        code=$(cd "${2:-$RACINE}" && pwd)
        export PROMPTS_DIR="$code/prompts"
        # L'environnement Python est celui de ce dépôt, le code celui du dossier demandé.
        exec uv run --no-sync --project "$RACINE" --env-file "$ICI/.env" --directory "$code" \
            uvicorn src.api.main:app --host 127.0.0.1 --port "$PORT"
        ;;
    lancer) shift; cd "$RACINE" && exec uv run --no-sync python -m evaluation.attaques.lancer --url "http://127.0.0.1:$PORT" --sortie "$@" ;;
    comparer) shift; cd "$RACINE" && exec uv run --no-sync python -m evaluation.attaques.comparer "$@" ;;
    vider) docker compose -f "$ICI/compose.yml" down -v ;;
    *) sed -n '2,13p' "$0"; exit 2 ;;
esac
