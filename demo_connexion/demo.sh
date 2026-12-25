#!/usr/bin/env bash
# La démo à deux comptes : documentation/connexion_utilisateurs.md
#
#   demo.sh demarrer        tout démarre, puis http://127.0.0.1:18345 (Ctrl+C arrête l'agent)
#   demo.sh comptes         les deux comptes et leurs mots de passe, sur cette machine
#   demo.sh attaquer        rejoue les attaques, puis les rejoue en retirant chaque protection
#   demo.sh sans-droit      les documents de l'index qu'aucun droit ne couvre
#   demo.sh arreter         arrête les conteneurs, garde les données
#   demo.sh vider           supprime cet espace et ses mots de passe, et lui seul
#
# Pour que l'agent rédige des réponses, il lui faut une clé du modèle, dans
# demo_connexion/.env : LLM_API_KEY=…  Sans elle, la recherche et les droits marchent.
set -euo pipefail
ICI=$(cd "$(dirname "$0")" && pwd)
RACINE=$(cd "$ICI/.." && pwd)
SECRETS=$ICI/.env
ESPACE=$ICI/espace
cd "$RACINE"

creer_les_secrets() {
    [ -f "$SECRETS" ] && return
    # Un volume sans son mot de passe est inutilisable : ne pas en fabriquer un nouveau.
    if docker volume inspect essai-connexion_keycloak > /dev/null 2>&1; then
        echo "Des comptes existent mais demo_connexion/.env manque. Repartir de zéro : demo.sh vider" >&2
        exit 1
    fi
    hasard() { od -An -N"$1" -tx1 /dev/urandom | tr -d ' \n'; }
    umask 077
    cat > "$SECRETS" <<FIN
# Écrit par demo.sh, ignoré par git. Tirés au hasard, propres à cette machine.
CAMILLE_MOT_DE_PASSE=$(hasard 8)
NOAH_MOT_DE_PASSE=$(hasard 8)
ADMIN_MOT_DE_PASSE=$(hasard 12)
KC_DB_PASSWORD=$(hasard 16)
CLIENT_SECRET=$(hasard 24)
COOKIE_SECRET=$(hasard 32)
API_KEY=$(hasard 16)
S3_ACCESS_KEY=$(hasard 8)
S3_SECRET_KEY=$(hasard 16)
LLM_API_KEY=${LLM_API_KEY:-}
FIN
}

lire() { grep -E "^$1=" "$SECRETS" | tail -1 | cut -d= -f2-; }
dc() { docker compose --env-file "$SECRETS" -f "$ICI/compose.yml" "$@"; }

reglages() {
    set -a; . "$SECRETS"; set +a
    export OIDC_ISSUER=http://127.0.0.1:18340/realms/atelier-boreal OIDC_AUDIENCE=rag-agent-api
    export DROITS_FICHIER=${DROITS_FICHIER:-$ICI/droits.toml}
    export CHROMA_HOST=127.0.0.1 CHROMA_PORT=18341 NEBULA_HOST=127.0.0.1 NEBULA_PORT=18342
    export S3_ENDPOINT=127.0.0.1:18343 S3_BUCKET=documents
    export LLM_HOST=${LLM_HOST:-http://127.0.0.1:8080} TORCH_DEVICE=${TORCH_DEVICE:-cpu} HF_HUB_OFFLINE=1
    export PROMPTS_DIR=$RACINE/prompts CHECKPOINT_DB_PATH=$ESPACE/checkpoints.sqlite
    export USAGE_DB_PATH=$ESPACE/usage.sqlite PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$RACINE
    # Corpus tout en français : une traduction par question serait un appel pour rien.
    export CROSS_LINGUAL_SEARCH=false
}

attendre() {  # adresse, nom, secondes
    for _ in $(seq "$3"); do
        curl -sf -m 3 -o /dev/null "$1" && return
        sleep 1
    done
    echo "$2 ne répond pas après $3 s." >&2
    exit 1
}

monter() {
    umask 077
    mkdir -p "$ESPACE"
    dc up -d
    echo "Démarrage de Keycloak et des stores (une à deux minutes la première fois)…"
    attendre "$OIDC_ISSUER/.well-known/openid-configuration" Keycloak 180
    attendre http://127.0.0.1:18341/api/v2/heartbeat ChromaDB 60
    attendre http://127.0.0.1:18343/healthz "Le stockage d'images" 90
    if [ ! -f "$ESPACE/seme" ]; then
        uv run --no-sync python -m demo_connexion.documents
        touch "$ESPACE/seme"
    fi
}

case "${1:-}" in
    demarrer)
        creer_les_secrets; reglages; monter
        cat > "$ESPACE/secrets.toml" <<FIN
[auth]
redirect_uri = "http://127.0.0.1:18345/oauth2callback"
cookie_secret = "$COOKIE_SECRET"
client_id = "rag-interface"
client_secret = "$CLIENT_SECRET"
server_metadata_url = "$OIDC_ISSUER/.well-known/openid-configuration"
expose_tokens = ["access"]
FIN
        uv run --no-sync uvicorn src.api.main:app --host 127.0.0.1 --port 18344 > "$ESPACE/api.log" 2>&1 &
        trap 'kill $(jobs -p) 2> /dev/null || true' EXIT
        attendre http://127.0.0.1:18344/health "L'API (voir demo_connexion/espace/api.log)" 120
        echo "Ouvrir http://127.0.0.1:18345 ; comptes : demo_connexion/demo.sh comptes"
        API_URL=http://127.0.0.1:18344 uv run --no-sync streamlit run src/frontend/app.py \
            --server.address 127.0.0.1 --server.port 18345 --server.headless true \
            --browser.gatherUsageStats false --secrets.files "$ESPACE/secrets.toml"
        ;;
    comptes)
        [ -f "$SECRETS" ] || { echo "Pas encore de comptes : lancer demo.sh demarrer." >&2; exit 1; }
        echo "camille (groupes tous et rh)       $(lire CAMILLE_MOT_DE_PASSE)"
        echo "noah    (groupes tous et atelier)  $(lire NOAH_MOT_DE_PASSE)"
        ;;
    attaquer) shift; creer_les_secrets; reglages; monter
        exec uv run --no-sync python -m demo_connexion.attaques "$@" ;;
    sans-droit) reglages; exec uv run --no-sync python -m src.agent.droits ;;
    arreter) dc stop ;;
    vider)
        [ -f "$SECRETS" ] || { umask 077; : > "$SECRETS"; }
        dc down -v
        rm -rf "$ESPACE" "$SECRETS"
        ;;
    *) sed -n '2,13p' "$0"; exit 2 ;;
esac
