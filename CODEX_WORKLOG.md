# Codex worklog

## Promoted USEK pilot on main

- The user selected the USEK-branded preview as the main version. `main` fast-forwarded to the reviewed USEK UI at `b963c28`. The original frontend history stays available in Git, and the duplicate preview listeners at 5174 and 8001 were stopped. The running main instance serves the selected design at `http://127.0.0.1:5173` against the existing `career` database.
- Verified Node 24.22.3, Python 3.12.16, project dependencies and PostgreSQL 17.12 in the Windows workspace. ESLint, TypeScript, the Vite build and all 13 frontend tests passed. Django checks, migration consistency and all 22 PostgreSQL tests passed again.
- Updated the existing local `demo-admin` display name to Ryan Eid and verified administrator access through the promoted front end. Chromium loaded the official logo, displayed the login on desktop/phone, visited all five administrator areas, checked database health, and signed out. The private generated password remains in `.env` under `DEMO_ADMIN_PASSWORD`.
- A more detailed campus visualization is a separate user-requested experiment. The pilot and deployment proposal on `main` remain the manual-test baseline.

## USEK design experiment before promotion

- `usek-ui-deployment-plan` was tested in a separate worktree. Its shared parent `1ec6c17` added the deployment notes to both branches before the design reached `main`.
- The alternate interface uses the [official USEK blue logo](https://www.usek.edu.lb/logos/usek-logo-blue.svg), bundled unchanged. The navy `#033f78` and blue `#004b96` come from the public [USEK e-learning page](https://elearning.usek.edu.lb/) and [university website](https://www.usek.edu.lb/en/home). Its independent masthead, role navigation, and sign-in layout use those institutional cues.
- The alternate preview used `http://localhost:5174`, a Django listener at `127.0.0.1:8001` and the separate `career_design` PostgreSQL database. Its different hostname separated browser cookies during comparison.
- Windows ESLint, TypeScript/Vite build and 13 Vitest tests passed. Chromium 159 decoded the official logo and rendered sign-in at desktop and phone widths. All 13 browser checkpoints passed against PostgreSQL 17.12 database `career_e2e_2ffc0a8962a2`. Screenshots and summary are in this worktree's `.local/`.
- Graphify's worktree-local, code-only extraction found 603 nodes across 68 scanned source files. Framework configuration with no extracted symbols remains outside graph coverage.
- Public `main` received the documentation-only commit `1ec6c17`. The alternate branch received UI commit `bb7d5c5`. The Azure directory matches across both branches. Both frontend and PostgreSQL/Chromium jobs passed on the [design branch](https://github.com/RyanEid06/Career-Fair-Partner-Portal/actions/runs/51834200925). The documentation-only update to `main` has its [own Actions run](https://github.com/RyanEid06/Career-Fair-Partner-Portal/actions/runs/51834201274).
- Both comparison previews returned PostgreSQL health successfully. Live Azure, institutional Entra and campus measurements remain future acceptance steps.

## Azure proposal update

- Both branches share the deployment decision and presentation guide at `docs/azure/AZURE_PLAN.md`. The guide and six runbooks cover service choices, regional approval, production adapters, cost, deployment, monitoring and recovery. An independent documentation agent drafted the update and Codex checked it against the source and official Microsoft guidance. Azure work was documentation only.

## Internship handoff review

- Review the original PDF and starter against its requirements. Fix verified gaps, preserve the existing plan and records, and prepare a localhost manual test.
- The preserved starter bundle advertises `main` at `1c46f3e`. The project root is a regular Git checkout of public `main` in `RyanEid06/Career-Fair-Partner-Portal`, tracking `origin/main`. The code verified in CI is `3fa9d32`. The final handoff update changes documentation only.
- Extracted all text from the brief and verified the full-history starter bundle. Requirements ask for a readable, interactive map and permit an additional perspective view.
- Added the projected 3D map, mobile page-scroll handling and reserved-booth editor state. A focused agent fixed the request/publication race and inactive-user link verification. No model or schema changes.
- Windows checks passed for 13 Vitest tests, lint, TypeScript, Vite build and npm audit. Python 3.12.16 and PostgreSQL 17.12 passed Ruff, system and migration checks and all 22 backend tests. Chromium 159 passed 13 checkpoints in `career_e2e_5168caaf1261`. [Local browser summary](.local/browser-evidence/browser-e2e.json).
- GitHub run [51831264025](https://github.com/RyanEid06/Career-Fair-Partner-Portal/actions/runs/51831264025) passed frontend and PostgreSQL checks and exposed an asynchronous browser test assertion. Waiting for the dialog and route restoration fixed the local browser run. Both jobs passed for corrected commit `3fa9d32` in run [51832183881](https://github.com/RyanEid06/Career-Fair-Partner-Portal/actions/runs/51832183881).
- Vite, Django and PostgreSQL run on loopback ports 5173, 8000 and 55432. The manual pilot uses `career`. The public source snapshot excludes the supplied brief, baseline evidence, original history bundle and runtime files. The EDB Windows ZIP timed out, so the checksum-verified embedded PostgreSQL 17.12 archive supplies the native runtime under `.local/`.
- Graphify indexed 68 code files and found 602 nodes. The graph covers the workspace source only and is ignored by Git. Some framework entry files and configuration yielded no symbols. The first invocation refreshed the installed skill automatically. Later runs disable that side effect.
- The preview returned HTTP 200, proxied database health and an anonymous demo session. The manual database started with one published fair, 26 booths, zero companies and zero bookings. Screenshot hashes matched the local browser report.
- Handoff: the user can open `http://127.0.0.1:5173`, use the local demo administrator and follow `docs/USER_GUIDE.md`. Live Entra sign-in and campus measurements require institutional input. The pilot and dedicated test databases were retained.
