# PostgreSQL design

```mermaid
erDiagram
  AUTH_USER ||--o| ACCESS : uses
  COMPANY ||--o{ ACCESS : authorizes
  ACCESS ||--o{ CHALLENGE : issues
  FAIR ||--o{ BOOTH : contains
  BOOTH ||--o{ PHOTO : illustrates
  BOOTH ||--o{ BOOKING : requested_for
  COMPANY ||--o{ BOOKING : requests
  AUTH_USER o|--o{ AUDIT_EVENT : acts
```

- Django Auth stores hashed administrator passwords plus login metadata. PostgreSQL stores server-side sessions. A company has potentially many approved email addresses; each normalized email is unique across the pilot and binds to one partner user. Access versions invalidate pre-revocation sessions even after regranting access.
- Challenges store only a SHA-256 digest of a randomly generated single-use token, an expiry and consumption timestamp. The local development mailbox intentionally contains the actual temporary links and is ignored by Git. Rate windows use hashed keys and a unique key/window pair.
- A fair owns an independent map coordinate space and typed zone geometry; a booth belongs to exactly one fair. Booth codes are unique per fair. All tracked timestamps use UTC. Geometry bounds and overlap are checked while edits serialize on the fair row; size and coordinate sanity are also covered by types/check constraints.
- A booking stores its company, booth, status, note and decision time. The fair comes from the booth; duplicating the fair on a booking would invite inconsistency. PostgreSQL's `one_confirmed_per_booth` partial unique index permits one confirmed booking per booth, thus per fair. A second partial index prevents the same company opening duplicate pending requests for one booth. `booking_valid_decision_state` prevents a decided status with no decision timestamp.
- Management and request services lock the target booth in a transaction before confirming. The winner changes the pending request to confirmed and resolves remaining pending rivals to declined with a neutral reason. Direct reservation uses the same path. The uniqueness constraint remains effective even if a future caller bypasses the service.
- Company/status and booth/status indexes support common queries. Audit timestamp/action indexes support a filtered last-200 feed. Foreign keys protect history; administrative actions are append-only through this app, not tamper-proof against privileged SQL access.
- Schema is delivered as Django migrations. Demo fixtures are idempotent by natural identifiers and never overwrite a seeded admin's password. See LOCAL_SETUP for testing against a separate database.
