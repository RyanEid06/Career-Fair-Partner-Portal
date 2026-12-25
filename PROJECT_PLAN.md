# Career Fair Partner Portal Implementation Plan

**Goal:** A working local booking pilot for invited employers and the USEK Career Office.
**Architecture:** A same-origin React client calls a Django REST modular monolith. PostgreSQL arbitrates reservations; server-side sessions and local test email support the pilot. Authlib implements tenant-specific OIDC for authorized Entra IDs.
**Stack:** React, TypeScript, Vite, Django, DRF, Python, PostgreSQL, SVG.
**Spec:** One-page USEK AIT Career Office brief and the two December 23 implementation prompts; see REQUIREMENTS_TRACEABILITY.md.

- [x] Read the brief and confirm cloud-only project path.
- [x] Establish isolated dependencies, PostgreSQL, startup configuration.
- [x] Schema and transaction services: validate layout, row locking and unique confirmed booking.
- [x] Roles, invitations, verification, revocation, audit and real Entra configuration.
- [x] Real partner and admin screens with responsive SVG editor, photos and booking decisions.
- [x] PostgreSQL integration, browser workflow, responsive and accessibility checks.
- [x] Azure proposal with sourced prices, deployment steps and operational gates.
- [x] Assemble and verify a source archive, screenshots, test results and Git history.

Review failure modes: simultaneous approval/direct reservation; revoked existing session; company ID tampering; crossing geometry or in-use booth removal; same-origin login CSRF; expiring and reused token; misconfigured OIDC; storage and mail behavior on Windows.

Pilot handoff gates: the real, local browser and PostgreSQL path passed. The cloud has no Docker engine; Compose configuration validation is not a container run. The project includes Windows startup scripts and cross-platform locks, but Windows execution belongs to the recipient. Campus references and real Entra tenant validation remain external. Azure is documentation only.

## Review handoff

- [x] Read the supplied one-page brief and verify the baseline Git bundle.
- [x] Add a second map view with shared booth selection, keyboard controls and text availability. Keep the editor top-down and indicate when a booking locks booth placement.
- [x] Fix request consistency during fair unpublication and reject verification for an inactive account.
- [x] Run ESLint, 13 frontend tests, TypeScript and the production build in the Windows workspace.
- [x] Run the refreshed PostgreSQL suite and Chromium journey. All 22 backend tests and 13 desktop/mobile browser checkpoints passed in the workspace.
- [x] Start the separate localhost manual pilot with the seeded fair and 26 available booths.
- [x] Finish the GitHub Actions rerun after correcting the browser test's event timing. The frontend and PostgreSQL/browser jobs passed. [Successful CI run](https://github.com/RyanEid06/Career-Fair-Partner-Portal/actions/runs/51832183881)
- [x] Promote the approved USEK interface to the main pilot. Verify the Windows runtime, local administrator sign-in, responsive logo and navigation, 13 frontend tests and 22 PostgreSQL tests. Release a separate worktree for campus model experimentation.
