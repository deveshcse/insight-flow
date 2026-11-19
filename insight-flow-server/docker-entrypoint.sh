#!/bin/sh
set -eu

if [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
  echo "Running alembic upgrade head…"
  alembic upgrade head
fi

exec "$@"
