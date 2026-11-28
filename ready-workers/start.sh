#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
if [ ! -f .env.sim ]; then
  python3 -c 'import secrets; print("\n".join(k+"="+secrets.token_hex(32) for k in ("DB_PASSWORD","SESSION_SECRET","ADMIN_PASSWORD")))' > .env.sim
fi
dc() { docker compose -p ready-workers --env-file .env.sim "$@"; }
dc up -d flagsmith
dc run --rm --no-deps -T --entrypoint python -e REVIEW_MODE=Simulation flagsmith manage.py shell < setup.py > .setup.sim
export REVIEW_KEY=$(sed -n 's/^REVIEW_KEY=//p' .setup.sim)
export WORKER_KEY=$(sed -n 's/^WORKER_KEY=//p' .setup.sim)
test -n "$REVIEW_KEY" && test -n "$WORKER_KEY"
export FLAGSMITH_UI="http://localhost:8075$(sed -n 's/^RESULT_PATH=//p' .setup.sim)"
export UI_KEY=$(sed -n 's/^UI_KEY=//p' .setup.sim)
dc up -d flagsmith
dc up -d --build importer
echo 'Importer http://127.0.0.1:8094  •  Local dashboard http://127.0.0.1:8075'
