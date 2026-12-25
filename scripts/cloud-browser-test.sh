#!/usr/bin/env bash
# Reproduce the browser acceptance test on the isolated Debian 13 cloud.
set -euo pipefail
project="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
[[ "${project##*/}" == Career-Fair-Partner-Portal ]] || { echo 'Wrong project root' >&2; exit 2; }
cd -- "$project"
umask 077
python="${PORTAL_PLAYWRIGHT_PYTHON:-$project/.local/browser-venv/bin/python}"
if ! "$python" -c 'import playwright' >/dev/null 2>&1; then
  echo 'Install scripts/browser-requirements.txt in the project browser virtual environment first (docs/LOCAL_SETUP.md).' >&2
  exit 2
fi
if [[ -z "${PORTAL_CHROMIUM:-}" ]]; then
  [[ "$(uname -m)" == x86_64 ]] && grep -q '^VERSION_CODENAME=trixie' /etc/os-release || {
    echo 'Set PORTAL_CHROMIUM to an existing headless Chromium executable.' >&2; exit 2;
  }
  folder="$project/.local/chromium"
  mkdir -p "$folder/debs" "$folder/root"
  version='156.0.8078.129-1~deb13u1'
  base='https://deb.debian.org/debian/pool/main/c/chromium'
  for entry in \
    'chromium-headless-shell c72f52761bf10ef78d98a8d955882686de201aa85eda3f713f75e635dc5c6be4' \
    'chromium-common e6f04d70c96c6ed5c7addf57322cb336b4051ca917137658d3f0c27257cabc3c'; do
    read -r name hash <<< "$entry"
    archive="${name}_${version}_amd64.deb"
    if [[ ! -f "$folder/debs/$archive" ]]; then
      curl --fail --location --silent --show-error --retry 3 "$base/$archive" -o "$folder/debs/$archive.download"
      printf '%s  %s\n' "$hash" "$folder/debs/$archive.download" | sha256sum --check --status
      mv -- "$folder/debs/$archive.download" "$folder/debs/$archive"
    fi
    printf '%s  %s\n' "$hash" "$folder/debs/$archive" | sha256sum --check --status
    [[ -f "$folder/$name.unpacked" ]] || { dpkg-deb --extract "$folder/debs/$archive" "$folder/root"; touch "$folder/$name.unpacked"; }
  done
  export PORTAL_CHROMIUM="$folder/root/usr/lib/chromium/chromium-headless-shell"
fi
[[ -x "$PORTAL_CHROMIUM" ]] || { echo 'Configured PORTAL_CHROMIUM is not executable.' >&2; exit 2; }
exec "$project/scripts/cloud-pilot.sh" "$python" "$project/scripts/browser_e2e.py"
