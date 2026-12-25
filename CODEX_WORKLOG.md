# Codex worklog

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
