#!/bin/sh
# Run Alembic migrations then hand off to the container command.
set -e

echo "[entrypoint] Running database migrations..."
alembic -c alembic.ini upgrade head
echo "[entrypoint] Migrations complete."

exec "$@"
