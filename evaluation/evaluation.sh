#!/usr/bin/env bash
# Évaluer l'agent avec RAG-Evaluation : documentation/evaluer_avec_rag_evaluation.md
#
#   evaluation.sh monter              démarre l'espace d'évaluation (stores, extraction)
#   evaluation.sh servir [VAR=valeur…]  lance l'agent et sa porte sur 127.0.0.1 ; les
#                                     réglages donnés s'appliquent à cette configuration
#   evaluation.sh corpus [complet]    prépare un corpus fictif dans le dossier du kit
#   evaluation.sh kit <commande…>     lance « kit » de RAG-Evaluation avec la clé d'accès
#   evaluation.sh vider               supprime l'espace d'évaluation, et lui seul
set -euo pipefail
cd "$(dirname "$0")/.."
ICI=$PWD/evaluation
REGLAGES=$ICI/.env

creer_les_reglages() {
    [ -f "$REGLAGES" ] && return
    hasard() { od -An -N16 -tx1 /dev/urandom | tr -d ' \n'; }
    umask 077
    cat > "$REGLAGES" <<FIN
# Écrit par evaluation.sh. Secrets tirés au hasard, propres à l'évaluation.
PROJET=${PROJET:-agent-evaluation}
INGESTION_DIR=${INGESTION_DIR:-$(realpath -m ../RAG-Ingestion-Pipeline)}
KIT_DIR=${KIT_DIR:-$(realpath -m ../RAG-Evaluation/service-evaluation)}
SOURCE_DES_MODELES=${SOURCE_DES_MODELES:-rag-ingestion-pipeline_docling_models}
PORT_CHROMA=18310
PORT_NEBULA=18311
PORT_INGESTION=18312

# La porte d'évaluation
EVALUATION_ENDPOINTS=true
EVALUATION_PORT=${EVALUATION_PORT:-8100}
EVALUATION_INGESTION_URL=http://127.0.0.1:18312
EVALUATION_DOSSIER=$ICI/espace
API_KEY=$(hasard)

# L'agent, branché sur l'espace d'évaluation
CHROMA_HOST=127.0.0.1
CHROMA_PORT=18310
NEBULA_HOST=127.0.0.1
NEBULA_PORT=18311
PROMPTS_DIR=$PWD/prompts
CHECKPOINT_DB_PATH=$ICI/espace/checkpoints.sqlite
TORCH_DEVICE=cpu
HF_HUB_OFFLINE=1
LLM_HOST=http://127.0.0.1:8080
# LLM_API_KEY : cle.sh creer <nom> --hote --dans evaluation/.env --noms LLM_SERVICE_URL,LLM_API_KEY

# Le stockage d'objets de l'espace d'évaluation
S3_ENDPOINT=seaweedfs:8333
S3_BUCKET=documents
SEAWEEDFS_RW_ACCESS_KEY=$(hasard)
SEAWEEDFS_RW_SECRET_KEY=$(hasard)
SEAWEEDFS_RO_ACCESS_KEY=$(hasard)
SEAWEEDFS_RO_SECRET_KEY=$(hasard)
FIN
}

lire() { grep -E "^$1=" "$REGLAGES" | tail -1 | cut -d= -f2-; }

dc() {
    # Noms des services dans le réseau Docker, là où l'agent, lui, passe par 127.0.0.1.
    CHROMA_HOST=chromadb CHROMA_PORT=8000 NEBULA_HOST=graphd NEBULA_PORT=9669 \
        DOCUMENTS="$ICI/espace/documents" TORCH_VARIANT=cpu \
        DAGSTER_POSTGRES_USER=x DAGSTER_POSTGRES_PASSWORD=x DAGSTER_POSTGRES_DB=x DAGSTER_POSTGRES_HOST=x \
        docker compose -p "$(lire PROJET)" --env-file "$REGLAGES" \
        -f "$(lire INGESTION_DIR)/docker-compose.yml" -f "$ICI/compose.yml" "$@"
}

copier_les_modeles() {
    # Volume d'origine en lecture seule, et vérifié d'abord : absent, Docker le créerait.
    local source; source=$(lire SOURCE_DES_MODELES)
    docker volume inspect "$source" > /dev/null
    docker run --rm --network none -v "$source":/origine:ro -v "$(lire PROJET)-modeles":/copie \
        busybox sh -c '[ -d /copie/huggingface ] || cp -a /origine/huggingface /copie/; chown -R 1000:1000 /copie'
}

creer_les_reglages
case "${1:-}" in
    monter)
        mkdir -p "$ICI/espace/documents"
        dc build docling-service
        dc create docling-service
        copier_les_modeles
        dc up -d --wait docling-service chromadb graphd storaged metad seaweedfs
        ;;
    servir)
        shift
        exec uv run --no-sync --env-file "$REGLAGES" env "$@" python -m src.evaluation
        ;;
    kit)
        shift
        cd "$(lire KIT_DIR)"
        PORTE_CLE=$(lire API_KEY) exec uv run python "$ICI/kit_avec_cle.py" "$@"
        ;;
    corpus)
        shift
        cd "$(lire KIT_DIR)"
        exec uv run python "$ICI/corpus_exemple.py" "$@"
        ;;
    dc) shift; dc "$@" ;;
    vider)
        dc down -v
        rm -rf "$ICI/espace"
        ;;
    *) sed -n '2,11p' "$0"; exit 2 ;;
esac
