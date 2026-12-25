# REST API

Relative API root: `/api/`. Keep trailing slashes. Reads and writes use a server session cookie. Initialize with `GET /auth/session/`; send its `csrfToken` in `X-CSRFToken` for writes, and refresh after login. Requests and responses are JSON unless noted. Shared same-origin Vite proxy avoids CORS; no cross-origin credentials are enabled. Pagination for the audit view is a bounded newest 200; collections target a single small fair.

| Method and relative path | Role | Body, filters and successful response |
| --- | --- | --- |
| GET `/health/` | Public local readiness | `200 {"status":"ok"}` when PostgreSQL responds; no configuration details. |
| GET `/auth/session/` | Anyone | `{csrfToken,mode,user}`, where user is null or `{id,name,email,role,company_id}`. |
| POST `/auth/login/` | Demo only | `{username,password}` → session response. |
| POST `/auth/email/` | Anyone | `{email}` → neutral `202`, whether or not eligible. |
| POST `/auth/verify/` | Anyone with a link | `{token}` → partner session; use only transiently. |
| POST `/auth/logout/` | Anyone | Session removed, anonymous response. |
| GET `/auth/entra/`, `/auth/entra/callback/` | Entra only | Initiation redirects to Microsoft; callback validates state and identity before redirecting to portal. |
| GET/POST `/fairs/` | Read both, create admin | `{name,date,location,published,width,height,zones}`; partner gets only published fairs. |
| GET/PATCH `/fairs/{id}/` | Read both, write admin | Same fair shape; `zones` are `{label,kind,x,y,w,h}` records. |
| GET/POST `/fairs/{id}/booths/` | Read both, create admin | Request `{code,name,description,x,y,w,h}`; read adds ID, fair, status and photo metadata. |
| PATCH/DELETE `/booths/{id}/` | Admin | Update booth fields or remove booth without history, return `204` on deletion. |
| POST `/booths/{id}/photos/` | Admin | Multipart `file` and `alt` → `{id,url,alt}`. |
| PATCH/DELETE `/photos/{id}/` | Admin | Alt via JSON or multipart replacement file; deletion returns `204`. |
| GET `/photos/{id}/image/` | Both, fair scoped | Inline normalized WebP. |
| GET/POST `/bookings/` | Both read, partner request | POST `{booth,note}` → `201`. Scope is the partner's authenticated company, or all bookings for staff. |
| GET `/bookings/{id}/` | Both, company scoped | Booking object. Missing and other-company private IDs return `404`. |
| POST `/bookings/{id}/decision/` | Admin | `{decision:"approve"|"decline",note}` → updated booking. |
| POST `/bookings/reserve/` | Admin | `{booth,company,note}` → `201`, same confirmation rule. |
| GET/POST `/companies/` | Admin | `{name,contact,active}`. |
| PATCH `/companies/{id}/` | Admin | Edit company/name/contact or set `active:false` to deny all company access. |
| GET/POST `/invitations/` | Admin | Create with `{company,email}`; returns metadata, never token. |
| PATCH `/invitations/{id}/` | Admin | `{active:false}` immediately revokes; `true` grants/resends and invalidates older sessions. |
| GET `/dashboard/?fair={id}` | Admin | `{available,pending,confirmed,booths}`, actual counts. Pending counts requests, not booths. |
| GET `/audit/?action=&q=` | Admin | `[{id,actor,action,resource,outcome,details,created_at}]`, latest 200. |

Example read after approval:

```json
{"id":42,"booth":11,"booth_code":"A04","fair":1,"company":3,"company_name":"Blue Quay Studio","status":"confirmed","note":"Two representatives","decision_note":"Approved","created_at":"2027-03-01T09:00:00Z","decided_at":"2027-03-01T09:10:00Z"}
```

Invalid input returns `400` with fields or `detail`; permissions and CSRF failures may use `403`; invisible/missing resources use `404`. Stale decisions, conflicts, history-protected booth edits and duplicate pending requests return `409`. Authentication rate limits return `429`. Never show raw framework errors to users. Browser-verification data is not a bearer API token.
