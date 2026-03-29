#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/.."

# Activate venv if present
if [ -f ".venv/bin/activate" ]; then
    source .venv/bin/activate
fi

# Create data directory for SQLite
mkdir -p data

uvicorn forgewatch_core.main:app \
    --host "${HOST:-0.0.0.0}" \
    --port "${PORT:-9092}" \
    --reload \
    --log-level "${LOG_LEVEL:-info}"
