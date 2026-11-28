#!/bin/sh
set -eu
cd "$(dirname "$0")"
mode=${1:-Simulation}
case "$mode" in Simulation) port=8090;; Human) port=8092;; *) exit 2;; esac
umask 077
envfile=".env.$mode"
if [ ! -f "$envfile" ]; then
  python3 - "$port" > "$envfile" <<'PY'
import secrets,sys
for key in ("DB_PASSWORD", "SESSION_SECRET", "ADMIN_PASSWORD"):
    print(key+"="+secrets.token_hex(32))
print("REVIEW_PORT="+sys.argv[1])
PY
fi
# One stack per mode. Stop the other stack first to free the dashboard port.
dc() { docker compose --project-name "metric-preview-$(echo "$mode" | tr A-Z a-z)" --env-file "$envfile" "$@"; }
dc up -d flagsmith
dc run --rm --no-deps -T --entrypoint python -e REVIEW_MODE="$mode" flagsmith manage.py shell < scripts/setup.py > ".setup.$mode"
key=$(sed -n 's/^REVIEW_KEY=//p' ".setup.$mode" | tail -1)
test -n "$key"
export REVIEW_KEY="$key"
dc up -d --build review
echo "Review: http://localhost:$port  |  Flagsmith: http://localhost:8079"
