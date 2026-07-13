#!/usr/bin/env sh
set -eu

python - <<'PY'
import time
from sqlalchemy import text
from app.database import engine

for attempt in range(30):
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        break
    except Exception:
        if attempt == 29:
            raise
        time.sleep(1)
PY

alembic upgrade head
python -m app.bootstrap
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
