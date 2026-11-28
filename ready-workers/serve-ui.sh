#!/bin/sh
# Local source-based alternative to Docker. Keeps evidence and data across restarts.
set -eu
code=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
backend=${FLAGSMITH_SOURCE:?Set FLAGSMITH_SOURCE to the upstream v2.295.2 checkout}
test "$(git -C "$backend" rev-parse HEAD)" = 5369ece3ff3aefbd021d2496f82a7ce0e9cd04d6
pg=${PG_BIN:-$(pg_config --bindir)}
app_python=${APP_PYTHON:-python3}
lab=${LAB_DIR:-"$code/.lab"}
mkdir -p "$lab"
lab=$(cd "$lab" && pwd)
umask 077
if [ ! -e "$lab/private.env" ]; then
  "$app_python" -c 'import secrets; print("LOCAL_ADMIN_PASSWORD="+secrets.token_hex(32))' > "$lab/private.env"
fi
. "$lab/private.env"
export LOCAL_ADMIN_PASSWORD DJANGO_SECRET_KEY="$LOCAL_ADMIN_PASSWORD" WAREHOUSE_CREDENTIALS_SECRET="$LOCAL_ADMIN_PASSWORD"
export REVIEW_MODE=Simulation DJANGO_SETTINGS_MODULE=app.settings.production EXPERIMENTATION_ENABLED=true ENABLE_TELEMETRY=false TASK_RUN_METHOD=SYNCHRONOUSLY DJANGO_ALLOWED_HOSTS='localhost,127.0.0.1'
export DATABASE_URL=postgresql://postgres@127.0.0.1:55445/postgres API_URL=http://127.0.0.1:8075/api/v1/ FLAGSMITH_BASE=http://127.0.0.1:8075
export COOKIE_SAME_SITE=lax USE_SECURE_COOKIES=false FLAGSMITH_DOMAIN=127.0.0.1:8075
export READY_DB="$lab/import.sqlite" EVIDENCE_DIR="$lab/evidence"
if [ ! -s "$backend/api/app/templates/webpack/index.html" ]; then
  (cd "$backend/frontend" && ENV=selfhosted npm ci --no-audit --no-fund && ENV=selfhosted npm run bundledjango)
fi
if [ ! -f "$lab/pg/PG_VERSION" ]; then "$pg/initdb" -D "$lab/pg" -A trust -U postgres > "$lab/init.log"; fi
"$pg/postgres" -D "$lab/pg" -h 127.0.0.1 -p 55445 -k '' > "$lab/postgres.log" 2>&1 &
pgpid=$!
api=''
importer=''
cleanup() {
  for pid in "$importer" "$api" "$pgpid"; do [ -z "$pid" ] || kill "$pid" 2>/dev/null || true; done
}
trap cleanup EXIT
trap 'exit 0' INT TERM
cd "$backend/api"
.venv/bin/python manage.py migrate --noinput > "$lab/migrate.log"
.venv/bin/python manage.py shell < "$code/setup.py" > "$lab/keys"
export WORKER_KEY=$(sed -n 's/^WORKER_KEY=//p' "$lab/keys")
export FLAGSMITH_ENVIRONMENT_KEY=$(sed -n 's/^REVIEW_KEY=//p' "$lab/keys")
export FLAGSMITH_ON_FLAGSMITH_API_KEY=$(sed -n 's/^UI_KEY=//p' "$lab/keys")
export FLAGSMITH_ON_FLAGSMITH_API_URL="$API_URL"
export FLAGSMITH_UI="$FLAGSMITH_BASE$(sed -n 's/^RESULT_PATH=//p' "$lab/keys")"
.venv/bin/python manage.py collectstatic --noinput > "$lab/static.log"
.venv/bin/python manage.py runserver 127.0.0.1:8075 --noreload > "$lab/flagsmith.log" 2>&1 &
api=$!
cd "$code"
"$app_python" -m flask --app app:create_app run --host=127.0.0.1 --port=8094 > "$lab/importer.log" 2>&1 &
importer=$!
for url in "$FLAGSMITH_BASE/health" "http://127.0.0.1:8094/health"; do
  for i in $(seq 1 60); do curl -fsS "$url" >/dev/null 2>&1 && break; sleep 1; done
  curl -fsS "$url" >/dev/null
done
echo "Importer: http://127.0.0.1:8094/"
echo "Native experiment: $FLAGSMITH_UI"
echo "Login: judge@example.invalid · local password file: $lab/private.env"
if [ "${1:-}" = "--campaign" ]; then
  "$app_python" campaign180.py
  EXPECTED_EPISODES=180 "$app_python" report.py > "$lab/ledger.json"
  export APP_LEDGER=$(cat "$lab/ledger.json")
  (cd "$backend/api" && .venv/bin/python manage.py shell < "$code/native.py") > "$lab/native.log"
fi
wait "$importer"
