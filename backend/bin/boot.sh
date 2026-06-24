#!/usr/bin/env sh
set -e

export PYTHONPATH=$(pwd)

# Apply migrations, seed the default user, and import the CSV (all idempotent),
# then start the API. The CSV import is skipped if the file isn't mounted.
alembic -c game_store_api/alembic.ini upgrade head
python scripts/seed_user.py

if [ -f /data/items.csv ]; then
    python scripts/import_csv.py /data/items.csv
else
    echo "skipping CSV import: /data/items.csv not found"
fi

uvicorn app:app --host 0.0.0.0 --port 8000
