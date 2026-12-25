#!/usr/bin/env bash
# Run a browser-test command against the cloud pilot. Everything stays in one
# sandbox namespace; Django, Vite and PostgreSQL shut down at command exit.
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
[[ "${root##*/}" == Career-Fair-Partner-Portal && $# -gt 0 ]] || {
  echo 'Usage: scripts/cloud-pilot.sh command [arguments...]' >&2; exit 2;
}
cd -- "$root"
run_id="$(python3 -c 'import uuid;print(uuid.uuid4().hex[:12])')"
export PORTAL_CLOUD_DATABASE="career_e2e_$run_id"
exec "$root/scripts/cloud-postgres.sh" bash -c '
  set -euo pipefail
  root="$PWD"
  minimum_python="$root/.local/venv/bin/python"
  python="${PORTAL_PYTHON:-$minimum_python}"
  [[ -x "$python" ]] || { echo "Set PORTAL_PYTHON to the project venv Python path, or initialize .local/venv." >&2; exit 2; }
  [[ -d frontend/node_modules ]] || { echo "Run npm ci in frontend first." >&2; exit 2; }
  python3 scripts/init-env.py >/dev/null
  state="$root/.local/e2e/$PGDATABASE"
  mkdir -p "$state/mail" "$state/media" .local/{tmp,npm-cache}
  export PORTAL_BROWSER_PG_VERSION
  PORTAL_BROWSER_PG_VERSION="$(psql -X -Atc "SHOW server_version")"
  printf "Isolated browser database: %s (PostgreSQL %s)\n" "$PGDATABASE" "$PORTAL_BROWSER_PG_VERSION"
  export DJANGO_SECRET_KEY DEMO_ADMIN_PASSWORD
  DJANGO_SECRET_KEY="$(sed -n "s/^DJANGO_SECRET_KEY=//p" .env)"
  DEMO_ADMIN_PASSWORD="$(sed -n "s/^DEMO_ADMIN_PASSWORD=//p" .env)"
  export PORTAL_ENV=local PORTAL_MODE=demo PORTAL_ORIGIN=http://127.0.0.1:5173
  export EMAIL_HOST="" MAIL_DIR="$state/mail" MEDIA_ROOT="$state/media"
  export UPLOAD_TMP_DIR="$root/.local/tmp" npm_config_cache="$root/.local/npm-cache"
  export PYTHONDONTWRITEBYTECODE=1
  (
    cd -- backend
    "$python" manage.py migrate --noinput
    "$python" manage.py seed_demo
  )
  (cd -- backend; exec "$python" manage.py runserver 127.0.0.1:8000 --noreload) >.local/backend.log 2>&1 &
  backend=$!
  (cd -- frontend; exec node node_modules/vite/bin/vite.js --host 127.0.0.1 --strictPort) >.local/frontend.log 2>&1 &
  frontend=$!
  cleanup(){
    kill "$backend" "$frontend" 2>/dev/null || true
    wait "$backend" "$frontend" 2>/dev/null || true
  }
  trap cleanup EXIT
  trap "exit 130" INT
  trap "exit 143" TERM
  for target in http://127.0.0.1:8000/api/health/ http://127.0.0.1:5173/; do
    for ((attempt=0; attempt < 40; attempt++)); do
      if curl -fsS -o /dev/null --max-time 1 "$target" 2>/dev/null; then break; fi
      sleep 0.25
    done
    if ((attempt == 40)); then
      echo "Pilot server did not respond: $target. Check project .local backend/frontend logs." >&2
      exit 1
    fi
  done
  "$@"
' cloud-pilot "$@"
