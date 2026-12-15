#!/bin/sh
# Bring the database up to date, add demo data on the first run, then serve the API.
# Extra arguments go to uvicorn (docker-compose.dev.yml passes --reload).
set -e
alembic upgrade head
python -m app.seed
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 "$@"
