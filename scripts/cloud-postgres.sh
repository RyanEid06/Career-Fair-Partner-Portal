#!/usr/bin/env bash
# Debian 13 amd64 project-local PostgreSQL; use e.g. ./scripts/cloud-postgres.sh bash -c '...'.
set -euo pipefail
project="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
[[ "${project##*/}" == Career-Fair-Partner-Portal ]] || { echo "Wrong project directory" >&2; exit 2; }
[[ "$(uname -m)" == x86_64 ]] && grep -q '^VERSION_CODENAME=trixie' /etc/os-release || {
  echo "Cloud packages require Debian 13 x86_64; use Compose or a dedicated native PostgreSQL instance elsewhere." >&2; exit 2;
}
[[ $# -gt 0 ]] || { echo 'Usage: scripts/cloud-postgres.sh command [arguments...]' >&2; exit 2; }
cd -- "$project"
umask 077
run="$project/.local/pg"
mkdir -p "$run/debs" "$run/root" "$project/.local/tmp"
export TMPDIR="$project/.local/tmp"
exec 9>"$run/launch.lock"
flock -n 9 || { echo 'The dedicated PostgreSQL runtime is already in use.' >&2; exit 1; }
version='17.12-0+deb13u1'
base='https://deb.debian.org/debian/pool/main/p/postgresql-17'
for entry in \
  'postgresql-17 72443dcedfa0bdfa79dafdf414c18498b89929eeee1555e987c87154f3082fea' \
  'postgresql-client-17 53466b127f3f6e95c7a30352db7fcdd7b83d2143a03efbdcd005032b5047aa83'; do
  read -r name hash <<< "$entry"
  archive="${name}_${version}_amd64.deb"
  if [[ ! -f "$run/debs/$archive" ]]; then
    curl --fail --location --silent --show-error --retry 3 "$base/$archive" -o "$run/debs/$archive.download"
    printf '%s  %s\n' "$hash" "$run/debs/$archive.download" | sha256sum --check --status
    mv -- "$run/debs/$archive.download" "$run/debs/$archive"
  fi
  printf '%s  %s\n' "$hash" "$run/debs/$archive" | sha256sum --check --status
  [[ -f "$run/$name.unpacked" ]] || { dpkg-deb --extract "$run/debs/$archive" "$run/root"; touch "$run/$name.unpacked"; }
done
export PATH="$run/root/usr/lib/postgresql/17/bin:$PATH"
export PGHOST=127.0.0.1 PGPORT=55432 PGUSER=career
export PGDATABASE="${PORTAL_CLOUD_DATABASE:-career}"
if [[ ! "$PGDATABASE" =~ ^career(_e2e(_[0-9a-f]{12})?)?$ ]]; then
  echo 'The cloud launcher only permits its own explicitly named career databases.' >&2
  exit 2
fi
if [[ ! -s "$run/password" ]]; then
  if [[ -e "$run/data/PG_VERSION" ]]; then echo 'Existing database credential is missing; refusing to replace it.' >&2; exit 1; fi
  python3 -c 'import secrets; print(secrets.token_urlsafe(32))' >"$run/password"
fi
if [[ ! -s "$run/data/PG_VERSION" ]]; then
  initdb -D "$run/data" -L "$run/root/usr/share/postgresql/17" -U "$PGUSER" --pwfile="$run/password" \
    --auth=scram-sha-256 --no-locale --encoding=UTF8 >"$run/init.log"
fi
export PGPASSWORD
PGPASSWORD="$(<"$run/password")"
pg_ctl -D "$run/data" -l "$run/postgres.log" -o "-h 127.0.0.1 -p $PGPORT -c unix_socket_directories='' -c shared_buffers=64MB" -w start
cleanup(){ pg_ctl -D "$run/data" -m fast -w stop >/dev/null; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
if [[ "$(psql -X -A -t -d postgres -c "SELECT 1 FROM pg_database WHERE datname = '$PGDATABASE'")" != 1 ]]; then
  createdb "$PGDATABASE"
fi
"$@"
