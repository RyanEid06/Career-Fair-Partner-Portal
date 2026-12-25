# Local setup and demonstration

The pilot runs on localhost only. Do not forward the port or use local demo authentication on a public server. Use fictional .test partners and the local test inbox. No message reaches a real mailbox in this mode.

## Compose (recommended on Windows if Docker Compose is already available)

Keep the extracted folder named `Career-Fair-Partner-Portal`. From that folder:

```powershell
py -3.12 scripts/init-env.py
docker compose config --quiet
docker compose up --build
```

On Linux use `python3 scripts/init-env.py` instead. The startup command applies migrations and creates the starter floor plan and local administrator without adding companies or bookings or overwriting existing records. Once startup finishes, open <http://127.0.0.1:5173>. Django and PostgreSQL are not published as host ports; the Vite proxy carries the same-origin browser requests. Persistent project-scoped volumes store the database, media and local test email. Stop with Ctrl+C or `docker compose stop`. Do **not** use `down -v` if you want to keep pilot data.

If you already had Docker configured, verify the active Docker context is intentionally local before running the commands. No Azure subscription or Entra app registration is needed for demo mode. The cloud verification ran `docker compose config --quiet` with the Compose executable; the cloud had no Docker engine, so bringing up the Compose containers there was not verified. The native cloud path runs the actual stack.

## Native setup (without Docker)

Prerequisites are Python 3.12, Node 24 (with npm) and a dedicated PostgreSQL 17 server or cluster. Install only if you choose to, separately from the application. Do not repurpose an unrelated database or use a production account. Bind PostgreSQL to loopback.

1. From the project directory run `powershell -File scripts/local.ps1 init` on Windows or `./scripts/local.sh init` on Linux. This creates `.env` only if absent, provisions `.local/venv`, and uses project-local dependency directories and caches.
2. On the dedicated PostgreSQL server only, create role `career` with LOGIN and database `career` owned by that role. From an existing local PostgreSQL administrative connection, `CREATE ROLE career LOGIN;`, `\password career`, and `CREATE DATABASE career OWNER career;` are the relevant psql steps. Enter the generated `PGPASSWORD` from local `.env` into the password prompt. Do not paste it into SQL or issue-tracker comments. Grant CREATEDB only to an isolated development/test owner if you will run Django tests. Keep production roles separate.
3. Set `PGPORT` in `.env` to that server’s actual port (often 5432; the cloud helper uses 55432). Use `PGHOST=127.0.0.1`. Never update an existing application's database password to make the pilot work.
4. In separate consoles run:
   - Windows: `powershell -File scripts/local.ps1 backend` and `powershell -File scripts/local.ps1 frontend`.
   - Linux: `./scripts/local.sh backend` and `./scripts/local.sh frontend`.
5. Open <http://127.0.0.1:5173>. To stop, close the two running commands with Ctrl+C. No database reset is needed.

If your PowerShell policy blocks local scripts, use the existing Compose path or run the same commands manually; do not weaken machine-wide policy for this project. The commands are a portable handover, not a claim that the recipient's Windows installation has been accessed or tested.

## Cloud-only isolated PostgreSQL helper

On Debian 13 x86-64 the project scripts can download and verify pinned official PostgreSQL Debian packages without a system installation:

```bash
./scripts/cloud-postgres.sh psql -Atc 'select current_database(), current_user, version()'
mkdir -p .local/tmp .local/pip-cache
TMPDIR="$PWD/.local/tmp" python3 -m venv .local/browser-venv
TMPDIR="$PWD/.local/tmp" PIP_CACHE_DIR="$PWD/.local/pip-cache" \
  .local/browser-venv/bin/python -m pip install -r scripts/browser-requirements.txt
./scripts/cloud-browser-test.sh
```

The first command starts the `career` database for its child and shuts it down at command exit. The browser command starts Django, Vite and PostgreSQL in one execution namespace with a fresh `career_e2e_<12-hex>` non-pilot database and matching media and mailbox subdirectories. A rerun never deletes or consumes another run’s database. Cloud acceptance uses Python Playwright 1.62.0 and Debian headless Chromium 156.0.8078.129 extracted into the project. The dependency manifest pins Playwright and its transitive packages. Set `PORTAL_PLAYWRIGHT_PYTHON` only if you need a different project-local test interpreter; `PORTAL_CHROMIUM` can point at an already installed headless Chromium executable. Never expose a DevTools port publicly. The cloud database uses its own private generated password at `.local/pg/password`, not the Compose or native `.env` database value.

## Demo walkthrough

1. On the sign-in page select **Career Office**. Use username `demo-admin` and the `DEMO_ADMIN_PASSWORD` in your private `.env`. Do not send or publish the password.
2. Go to **Partners & access**, create a fictional company under **Companies**, then invite a new fictional address (e.g. `showcase@career-demo.test`). The demo system will not send real mail.
3. In a separate browser profile/incognito window, go to <http://127.0.0.1:5173/demo-mail/> and open the verification message for that address. Click **Verify and sign in**. You can also request a fresh link on the partner sign-in screen. Treat links as reset-style tokens; do not include them in screenshots, logs or handover files.
4. From **Floor plan**, choose an available booth and send a request. In the admin session review it under **Bookings** and approve or decline it. Reload **My requests** and the floor plan in the partner session to see the decision.
5. In the admin session use **Audit trail** to verify the action. Competing pending requests are allowed; confirming a request closes the booth and declines other pending requests on that booth.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Port 5173 or 8000 in use | Stop your own duplicate pilot instance, or intentionally update the bound address and `PORTAL_ORIGIN` together. Do not stop unrelated services. |
| PostgreSQL refuses the connection | Make sure the dedicated server is running on the configured loopback port and that role/database/password match `.env`. Inside Compose use the built-in service name, not Windows localhost. |
| Dashboard never loads | Check Django terminal/Compose logs for a migration or environment error; visit `/api/health/` through the frontend URL. |
| Login CSRF error | Visit the exact frontend URL in `PORTAL_ORIGIN`, not an alternative hostname. Clear cookies for this local site or use a separate browser profile; do not turn CSRF off. |
| Invitation doesn’t appear | Confirm demo mode, a new `.test` address and the correct inbox URL; refresh the inbox. The newest sign-in link supersedes an older one. |
| Credentials changed after first setup | `init-env.py` never overwrites `.env`. Keep it with your private pilot configuration (not in Git). Don't delete database data to fix a credential mismatch. |
| Live university login is needed | The demo does not use real Entra IDs. See `AUTHENTICATION.md` for authorized tenant registration and secure configuration. |
