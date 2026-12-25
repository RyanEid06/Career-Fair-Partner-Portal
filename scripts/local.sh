#!/usr/bin/env bash
# Native development; requires Node 24, Python 3.12 and a dedicated PostgreSQL database.
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd -- "$root"
[[ "${root##*/}" == Career-Fair-Partner-Portal ]] || { echo 'Wrong project root' >&2; exit 2; }
mkdir -p "$root/.local/"{tmp,pip-cache,npm-cache,mail,media}
export TMPDIR="$root/.local/tmp" PIP_CACHE_DIR="$root/.local/pip-cache" npm_config_cache="$root/.local/npm-cache"
export PYTHONDONTWRITEBYTECODE=1
if [[ "${1:-}" == init ]]; then
  python3 scripts/init-env.py
  python3 -m venv "$root/.local/venv"
  "$root/.local/venv/bin/python" -m pip install -r backend/requirements.txt
  npm --prefix frontend ci --no-audit --no-fund
  exit
fi
[[ -r .env ]] || { echo 'Create .env first with scripts/local.sh init' >&2; exit 2; }
while IFS= read -r line || [[ -n "$line" ]]; do
  line="${line%$'\r'}"
  if [[ "$line" =~ ^[A-Z][A-Z0-9_]*= ]]; then
    case "${line%%=*}" in
      PORTAL_ENV|PORTAL_MODE|PORTAL_ORIGIN|DJANGO_SECRET_KEY|DEMO_ADMIN_PASSWORD|PGHOST|PGPORT|PGDATABASE|PGUSER|PGPASSWORD|PGSSLMODE|EMAIL_*|ENTRA_*) export "$line" ;;
    esac
  fi
done < .env
if [[ "${PORTAL_ENV:-}" != local || "${PGHOST:-}" != 127.0.0.1 || "${PGDATABASE:-}" != career ]]; then
  echo 'This script only starts the dedicated career database on loopback in local mode.' >&2
  exit 2
fi
export UPLOAD_TMP_DIR="$root/.local/tmp"
if [[ "$PORTAL_MODE" == demo ]]; then export EMAIL_HOST=; fi
case "${1:-}" in
  backend)
    cd -- backend
    "$root/.local/venv/bin/python" manage.py migrate --noinput
    if [[ "$PORTAL_MODE" == demo ]]; then "$root/.local/venv/bin/python" manage.py seed_demo; fi
    exec "$root/.local/venv/bin/python" manage.py runserver 127.0.0.1:8000 --noreload
    ;;
  frontend) exec npm --prefix frontend run dev -- --host 127.0.0.1 --strictPort ;;
  *) echo 'Usage: scripts/local.sh init | backend | frontend' >&2; exit 2 ;;
esac
