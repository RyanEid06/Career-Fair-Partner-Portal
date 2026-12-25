# Architecture

A small modular monolith: a React UI and Django REST API share one browser origin; PostgreSQL is the source of truth. The local frontend dev server proxies API calls and the demo mailbox. Production routing and storage adaptations are **proposals**, not deployed infrastructure.

```mermaid
flowchart LR
  U[Partner or Career Office] --> R[React and SVG]
  R -->|Same origin, CSRF + session| D[Django REST portal]
  D -->|SQL, transactions, locks| P[(PostgreSQL)]
  D -->|Local file mailbox or SMTP| M[Test email or approved relay]
  D -->|Private images| I[Project media]
  D -.->|OIDC in Entra mode| A[Microsoft Entra]
```

- `frontend/src`: pages, map controls, editor, session-aware API client and presentation. Public map state contains no other company's identity.
- `backend/config`: settings and URL routing. `portal/models.py` and migrations document the database. `auth_views.py`, `identity.py`, `permissions.py` handle identity. `map_views.py`, `bookings.py`, `booking_views.py` and `admin_views.py` separate domain management and transport. `audit.py` writes business events. `headers.py` sanitizes operational logging.
- A campus plan stores background zones and editable booth rectangles in illustrative units. The optional 3D view projects the same coordinates and adds building and booth height for orientation. The top-down editor, 3D view and accessible booth picker share the same booking status. Confirm physical dimensions and clearances on site.
- A fair can be unpublished rather than destroyed. Booths with booking history cannot be deleted; confirmed booths preserve their code and geometry. The supported pilot has no cancellation/reopening or anonymous public browsing.
- The conflict path uses business audit events outside the failed transaction so a rolled-back reservation cannot erase its conflict record.

```mermaid
sequenceDiagram
  participant A as Career Office
  participant P as Partner
  participant D as Django
  participant B as PostgreSQL
  A->>D: Invite approved email
  D->>B: Access + hashed, expiring challenge
  D-->>P: One-time email link
  P->>D: Verify link and establish session
  P->>D: Request booth
  D->>B: Pending record
  A->>D: Approve pending request
  D->>B: Lock booth, confirm one, resolve competitors, audit
  D-->>P: Decision and updated map on refresh
```
