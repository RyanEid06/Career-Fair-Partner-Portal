# USEK Career Fair Partner Portal

A local pilot for the Career Office with the official USEK logo and institutional blue styling. Invite companies, let them explore the campus in 2D or 3D and request booths, then review requests and record decisions. See the [campus reference](docs/CAMPUS_REFERENCE.md) for the schematic layout and how to add it to an existing installation.

In the prepared Windows workspace, open [the running pilot](http://127.0.0.1:5173/), choose **Career Office** and sign in as `demo-admin`. Its generated password is `DEMO_ADMIN_PASSWORD` in the private `.env` at the project root. The [manual walkthrough](docs/USER_GUIDE.md) covers partner invitations and booking decisions.

## Start on Windows

If Docker Compose is already available, extract this folder and run from it:

```powershell
py -3.12 scripts/init-env.py
docker compose up --build
```

Open **http://127.0.0.1:5173**. Select the administrator sign-in and use username `demo-admin` and the generated `DEMO_ADMIN_PASSWORD` in your private `.env`. Create a company under **Partners & access → Companies**, then invite its test address. The starter map has no preset bookings, partners, or event date. Open **http://127.0.0.1:5173/demo-mail/** in a separate browser profile to verify the address, then request a booth. Use **Bookings** and **Audit trail** in the admin session to review the result.

**No Docker?** Follow [native setup for Windows and Linux](docs/LOCAL_SETUP.md). PostgreSQL is required; the project does not substitute SQLite. Docker volumes and the generated `.env` are local and separate from this archive. Stop without removing volumes to preserve pilot data.

## Handover

- [User guide](docs/USER_GUIDE.md) · [Architecture](docs/ARCHITECTURE.md) · [Database](docs/DATABASE_DESIGN.md)
- [API](docs/API.md) · [Authentication](docs/AUTHENTICATION.md) · [Role permissions](docs/PERMISSIONS.md) · [Security](docs/SECURITY.md)
- [Verification](docs/TESTING.md) · [Requirements traceability](REQUIREMENTS_TRACEABILITY.md) · [AI worklog](AI_WORKLOG.md) · [External inputs](PLACEHOLDERS.md)
- [Azure deployment and presentation guide](docs/azure/AZURE_PLAN.md) explains the recommended services, why they fit, how to stage and release the app, and what to rehearse before launch. It includes a three-minute talk track and links to costs, security, monitoring and recovery runbooks.

Technology includes React, TypeScript, Vite, Django REST Framework, PostgreSQL, Authlib and an editable SVG floor plan. The 3D view projects the saved booth and building geometry in the browser. Both map views use the same availability and selection. PostgreSQL transactions and a unique constraint protect reservations.

The demo uses a local mailbox and fictional addresses. Live Microsoft Entra sign-in requires an authorized institutional app registration. Azure is a hosting proposal. The public GitHub repository publishes the reviewed source and CI workflow. The original coursework brief, bundle and baseline evidence stay with the local handoff.
