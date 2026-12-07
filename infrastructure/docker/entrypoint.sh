#!/bin/sh
# FORMNEXA container entrypoint.
#
# Applies database migrations once, before the web workers start, then
# execs the command from the Dockerfile CMD.  Set RUN_MIGRATIONS=false to
# skip (e.g. when a separate job owns migrations).
set -eu

if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
    echo "FORMNEXA: applying database migrations..."
    alembic upgrade head
    echo "FORMNEXA: migrations complete"
else
    echo "FORMNEXA: RUN_MIGRATIONS=false, skipping migrations"
fi

exec "$@"