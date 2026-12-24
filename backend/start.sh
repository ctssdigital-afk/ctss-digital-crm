#!/bin/sh
set -e
alembic upgrade head
if [ -n "$ADMIN_EMAIL" ]; then
  python manage_admins.py seed "$ADMIN_EMAIL"
fi
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
