#!/bin/sh
set -eu
code=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
out=$(mktemp -d)
echo "Local campaign evidence: $out"
backend=${FLAGSMITH_SOURCE:?Set FLAGSMITH_SOURCE to an absolute checkout of v2.295.2}
test "$(git -C "$backend" rev-parse HEAD)" = 5369ece3ff3aefbd021d2496f82a7ce0e9cd04d6
pg=${PG_BIN:-$(pg_config --bindir)}
app_python=${APP_PYTHON:-python3}
if [ ! -f "$out/pg/PG_VERSION" ]; then "$pg/initdb" -D "$out/pg" -A trust -U postgres > "$out/init.log"; fi
"$pg/postgres" -D "$out/pg" -h 127.0.0.1 -p 55445 -k '' > "$out/pg.log" 2>&1 &
pgpid=$!
trap 'kill "$pgpid" 2>/dev/null || true' EXIT
export DATABASE_URL=postgresql://postgres@127.0.0.1:55445/postgres DJANGO_SETTINGS_MODULE=app.settings.production EXPERIMENTATION_ENABLED=true ENABLE_TELEMETRY=false TASK_RUN_METHOD=SYNCHRONOUSLY DJANGO_ALLOWED_HOSTS='*'
export LOCAL_ADMIN_PASSWORD=$(python3 -c 'import secrets;print(secrets.token_hex(32))') REVIEW_MODE=Simulation
export DJANGO_SECRET_KEY="$LOCAL_ADMIN_PASSWORD" WAREHOUSE_CREDENTIALS_SECRET="$LOCAL_ADMIN_PASSWORD"
cd "$backend/api"
.venv/bin/python manage.py migrate --noinput > "$out/migrations.log" 2>&1
.venv/bin/python manage.py shell < "$code/setup.py" > "$out/setup.log"
export FLAGSMITH_ENVIRONMENT_KEY=$(sed -n 's/^REVIEW_KEY=//p' "$out/setup.log")
export WORKER_KEY=$(sed -n 's/^WORKER_KEY=//p' "$out/setup.log")
.venv/bin/python manage.py runserver 127.0.0.1:8045 --noreload > "$out/api.log" 2>&1 &
api=$!
trap 'kill "$api" "$pgpid" 2>/dev/null || true' EXIT
for i in $(seq 1 50); do curl --noproxy '*' -sS -o /dev/null http://127.0.0.1:8045/health 2>/dev/null && break; sleep 1; done
cd "$code"
export READY_DB="$out/import.sqlite" FLAGSMITH_BASE=http://127.0.0.1:8045
"$app_python" -m flask --app app:create_app run --port=8094 > "$out/service.log" 2>&1 &
app=$!
trap 'kill "$app" "$api" "$pgpid" 2>/dev/null || true' EXIT
sleep 2
"$app_python" demo.py --campaign > "$out/receipts.ndjson"
python3 report.py > "$out/ledger.json"
export APP_LEDGER=$(cat "$out/ledger.json")
cd "$backend/api"
.venv/bin/python manage.py shell < "$code/native.py" > "$out/native.log"
tail -1 "$out/native.log"
