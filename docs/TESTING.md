# Verification guide

## PostgreSQL and backend
```bash
export DJANGO_SECRET_KEY="<local-generated-value>"
export TMPDIR="$PWD/.local/tmp"
./scripts/cloud-postgres.sh .local/venv/bin/python backend/manage.py test portal.tests --keepdb -v 2
```

On Windows/native see [local setup](LOCAL_SETUP.md) for the isolated PostgreSQL role, then use `.local\venv\Scripts\python.exe backend\manage.py test portal.tests --keepdb -v 2` with the project settings exported. Use a dedicated test role with permission to create the separate `test_<database>` database. `--keepdb` leaves that database available for subsequent runs.

The concurrency checks use two worker threads, distinct PostgreSQL sessions and a barrier to issue simultaneous approvals and direct reservations, rather than testing a frontend race. A separate database-only assertion tries the same confirmed status twice and checks the partial unique constraint. The expected statuses are one 2xx and one 409; final confirmed count is one.

Additional tests cover observable behavior of credentials, CSRF, mailbox issuance, uninvited email, one-time use, expiry, immediate revocation, regrant, private booking scope, transition constraints, geometry and photos. The Entra redirect check uses offline discovery transport; this does not verify real Microsoft token exchange.

## Frontend and browser
```bash
cd frontend
npm ci
npm run lint
npm run typecheck
npm test
npm run build
```

Run the separate-browser workflow using the dedicated PostgreSQL/E2E instance, not the user's pilot data:

```bash
./scripts/cloud-browser-test.sh
```

New browser runs write screenshots and a summary to `.local/browser-evidence/`. The earlier `evidence/` folder belongs to the original handoff. For manual checks, use independent browser profiles for an administrator and each partner. Keep credentials and mailbox links private. Verify both map views, tab through controls, and refresh after an admin decision. Live Entra and authoritative campus validation require institutional participation. [GitHub verification workflow](https://github.com/RyanEid06/Career-Fair-Partner-Portal/actions/workflows/verify.yml)

## Portability evidence
The universal, hash-locked Python manifest includes Windows-only timezone data. A Windows AMD64 CPython 3.12 dependency dry run resolved all 21 packages; the npm lock includes Windows AMD64 native build tooling. This is not a Windows execution claim. The actual application and end-to-end tests ran in the cloud. Docker Compose configuration was validated without exposing interpolated secrets; no Docker engine was available for a Compose launch.

Final handover snapshot: 19 backend tests passed with PostgreSQL 17.12; 11 frontend tests passed with Vitest 5.1.2; lint, typecheck and Vite 8.4.5 build succeeded. The final Chromium 156 desktop/Pixel 7 emulation showed 13 passing browser checkpoints and six screenshots. The final npm lock returned zero known matches in the registry advisory check. Python's one known residual library advisory is documented in SECURITY, with its affected operation outside the application route.

## Review verification

- PostgreSQL 17.12 on Windows passed all 22 Django tests, system checks, migrations and the migration drift check. Checks include fair publication locking, inactive-user verification, separate company records, concurrent approvals and direct reservations, and the database's unique confirmation constraint.
- Node 24.22.3 passed ESLint, all 13 Vitest tests, TypeScript and the Vite production build. The npm advisory check returned zero known advisories. Ruff lint and formatting checks passed on the reviewed Python changes.
- Chromium 159 through Playwright 1.62 completed 13 checkpoints against a separate PostgreSQL database. The run exercised desktop keyboard and mobile touch requests in 3D, approval, automatic decline, a duplicate reservation blocked with HTTP 409, direct reservation, revocation, editor warnings, photo lifecycle and mobile administration. Nine screenshots and the run summary are in `.local/browser-evidence/` in the reviewed workspace.
- The first GitHub Actions run passed the frontend job and the PostgreSQL checks. Its browser assertion checked the unsaved-changes dialog before the hash navigation event settled. The harness now waits for that event and verifies the URL and draft after dismissal. [Initial CI run](https://github.com/RyanEid06/Career-Fair-Partner-Portal/actions/runs/51831264025)
- Both CI jobs passed after that correction, with real PostgreSQL and Chromium in the backend job. [Passing CI run](https://github.com/RyanEid06/Career-Fair-Partner-Portal/actions/runs/51832183881)
