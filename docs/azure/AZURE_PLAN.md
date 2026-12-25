# Azure deployment decision and presentation guide

This proposal applies to `main` and `usek-ui-deployment-plan`. The companion files cover implementation, costs, security, scaling, monitoring, and recovery. Reviewed against the source and Microsoft documentation on **December 25, 2026**.

The running application is a localhost pilot. Its Docker Compose setup starts development servers and seeds demo data. An Azure release requires the production adapters and rehearsal below.

## 1. The decision to present

Recommend **one Linux App Service hosting built React assets and Django/Gunicorn on one HTTPS origin**, backed by **Azure Database for PostgreSQL Flexible Server**. Keep photos in private Blob storage, secrets in Key Vault, and operational telemetry in Azure Monitor/Application Insights. University administrators use the existing single-tenant Entra integration; partners use invited-email verification and an approved mail relay.

This preserves sessions/CSRF on one origin, keeps booking authorization and transactions in Django/PostgreSQL, and limits operational work for a small university team. A second frontend host, Kubernetes, Redis and microservices are unnecessary initially. [Microsoft's Django/PostgreSQL architecture](https://learn.microsoft.com/en-us/azure/app-service/tutorial-python-postgresql-app-django) supports the platform choice; this portal still needs its own production packaging.

```mermaid
flowchart LR
  B[Career Office and partner browser] -->|HTTPS: one origin| A[Linux App Service: React + Django/Gunicorn]
  A <-->|OIDC: staff only| E[University Entra tenant]
  A -->|Verified TLS through VNet| D[(PostgreSQL Flexible Server)]
  A -->|HTTPS + managed identity| P[(Private Blob photos)]
  A -->|Managed identity: secret references| K[Key Vault]
  A -->|Secure approved transport| M[University-approved mail relay]
  A --> L[Azure Monitor + Application Insights]
  G[GitHub Actions: federated deployment identity] -->|Reviewed artifact| A
```

Front Door/WAF is an optional later edge, outside the baseline.

## 2. What to choose, and why

| Component | Recommended starting choice | Why / when to change |
| --- | --- | --- |
| Web | Linux App Service **P0v3, two warm instances** for a live fair; Always On; production app and release slot | Reuses Python/Gunicorn, supports staged releases and a second healthy web instance. Load-test this sizing hypothesis; it is not a session-capacity promise. Standard S1 is an alternative if measured capacity and regional price are better. |
| Database | Flexible Server **General Purpose, 2 vCores** (D2ds v5 if offered), **64 GiB** initially; PostgreSQL 17 matching the tested pilot | Relational constraints remain the booking authority. Increase compute/IOPS from measurements; storage grows upward. Enable zone-redundant HA for a critical live fair if supported/funded; otherwise explicitly accept single-server outage risk. |
| Photos | StorageV2 Blob, **Hot**; private container; **LRS for a noncritical pilot**, **ZRS for a live fair where available** | Durable shared media survives app replacement and scale-out. ZRS helps with a zone failure; redundancy does not replace soft delete/versioning or recovery drills. |
| Secrets | **Key Vault Standard**, separate environment vaults; app managed identity reads needed secrets | Keeps Django, mail and initial DB credentials out of Git/builds. Enabling an identity alone grants no service permissions. |
| Staff identity | Existing **single-tenant Entra OIDC**; separate registrations per environment | University controls staff identity/MFA policy; authorize by tenant/object IDs. Partners remain invited-email users. |
| Mail | University-approved **external-recipient SMTP relay**, verified sender domain, TLS, supported authentication | Fits Django SMTP if the relay accepts its credential mechanism. OAuth-only SMTP, Graph or another HTTP API needs a transport adapter. Local test mail is not production delivery. |
| Monitoring | Workspace-backed **Application Insights + Log Analytics/Azure Monitor**, alerts and responders | Correlates releases, failures, dependencies and availability. Budget ingestion/retention and redact sensitive data. Keep business audit in the database. |
| Network | Regional App Service VNet integration, **separate delegated DB subnet**, private DNS | Selected DB private-access mode has no internet-facing DB endpoint. A dedicated migration runner needs connectivity too; GitHub-hosted CI does not automatically reach the VNet. |
| Release | GitHub Actions **OIDC federation**, protected environment, immutable artifact, approved promotion | Avoids long-lived publish credentials. Separate deployment, runtime and schema-change identities. |

For a supervised demonstration, B1 App Service + B1ms PostgreSQL can reduce spend. B1 has no deployment slots; burstable DB credits make it a poor live-fair baseline. General Purpose suits typical production workloads, and Burstable has no HA. Slots require Standard, Premium or Isolated; effective health-based traffic removal needs at least two active app instances. These are platform features, not an end-to-end availability promise. [Compute tiers](https://learn.microsoft.com/en-us/azure/postgresql/flexible-server/concepts-compute-storage), [HA prerequisites](https://learn.microsoft.com/en-us/azure/postgresql/high-availability/how-to-configure-high-availability), [slots](https://learn.microsoft.com/en-us/azure/app-service/deploy-staging-slots), [Health Check](https://learn.microsoft.com/en-us/azure/app-service/monitor-instances-health-check), [storage redundancy](https://learn.microsoft.com/en-us/azure/storage/common/storage-redundancy).

Choose an IT-approved relay that supports external recipients and verified sender domains. Microsoft lists Azure Communication Services Email for retirement on September 30, 2028 and describes Microsoft 365 High Volume Email as internal-only. [Official retirement and alternatives guide](https://learn.microsoft.com/en-us/azure/communication-services/acs-retirement-and-breaking-changes-guide).

### Region decision

Use **West Europe as a provisional planning candidate**, conditional on USEK approving that geography. Compare it with UAE North or another IT-approved nearby region using campus/partner latency and actual subscription availability. Proximity alone does not establish privacy compliance. East US is only the historical pricing example.

Choose in this order: (1) approved data location/cross-border processing, including telemetry, mail and backups; (2) required SKUs, quota, private networking, zone/HA and restore options; (3) measured campus latency and opening load; (4) complete regional quote and support ownership. Keep app, DB, Blob, vault and telemetry together where supported. Approve any recovery region separately; region pairing does not create a funded recovery system. Record region, rejected candidates and approval before provisioning. [Azure regions/geographies](https://learn.microsoft.com/en-us/azure/reliability/regions-overview).

### Alternatives and tradeoffs

| Alternative | Decision for this portal |
| --- | --- |
| Static Web Apps + separate API | Useful for independent frontend releases. Splitting the current origin requires proven cookie/CSRF/routing behavior; no present requirement justifies that work. |
| Container Apps | Consider with a maintained production container/revision workflow. Current containers are for development. Test startup and retain warm capacity during booking. |
| VM / Kubernetes | Adds patching/orchestration without an evidenced requirement; reconsider for a constraint App Service cannot meet. |
| Front Door/WAF | Add for meaningful abuse exposure or an approved multi-region design. Price/tune it and restrict origin bypass. WAF does not enforce membership or booking uniqueness. |
| HA / second region | HA addresses supported infrastructure failures; backups address recovery. Regional recovery needs data/media, DNS and rehearsal funding. Two web instances do not remove a single DB failure point. |

## 3. Deployability gaps: application work before provisioning

These are verified source boundaries, **not delivered adapters**. They apply to both branches.

| Area and current source | Required implementation / acceptance |
| --- | --- |
| **SPA/WSGI:** frontend Dockerfile runs Vite; Compose runs Django development server; backend URLs expose no SPA fallback. Gunicorn is installed. | Build React with `npm ci` / `npm run build`; package `frontend/dist` into the Python artifact. Add reviewed static middleware (recommend WhiteNoise, not installed), static settings and fallback for real client routes such as `/verify`. Cache hashed assets immutably, revalidate HTML; missing assets must 404. Preserve `/api/*` errors, protected photo routes and disabled demo paths. Start Gunicorn using `config.wsgi:application` from the packaged backend root. Rehearse a clean artifact launch and deep-link refresh; no Vite/demo seed in production. |
| **DB auth:** settings read `PG*` password values and choose `verify-full` outside local mode; no token-refresh adapter exists. | Initial release: Key Vault-referenced restricted runtime `PGPASSWORD`, DB FQDN and current trusted CA bundle. Test certificate/hostname rejection. Prefer passwordless Entra DB auth after implementing a supported token-aware Django/psycopg path and testing new connections after token expiry/restart/pool recycling. One startup token in an environment variable is not automatic refresh. |
| **Migrations:** local Compose migrates on every start with its app role. | Create non-login schema owner, dedicated migration principal allowed to assume that owner, and runtime principal with needed schema usage/table CRUD/sequence privileges, including sessions/audit. Set future-object privileges from the actual owner. No runtime DDL, superuser, role/database creation. Run migration plan, approved migrate and consistency checks once from a VNet-connected job. Prove runtime DDL fails while booking/session operations succeed. |
| **Photos:** `Photo.image` uses default Django file storage; reads/deletes use field storage APIs. | Configure a managed-identity-capable Blob Django storage backend and scoped Blob data permissions. Keep object keys and authorized `/api/photos/<id>/image/` reads; do not expose public Blob URLs. Reconcile copy count/size/hash; test upload/read/delete, denied access and multiple web instances. Disable anonymous container access. |
| **Invites/mail:** `portal/identity.py` sends SMTP after commit, records failures, has no durable retry queue. | Configure approved external relay and Key Vault credentials; verify sender SPF/DKIM/DMARC with IT, delivery/bounce/quota behavior, expired/reused links and revocation. Failed sends need observable recovery through a deliberate fresh invitation. Add transactional outbox/idempotent worker if fair-scale delivery targets require it; no queue is assumed in today's cost. |
| **Entra:** code supports tenant/client/secret, PKCE, state/nonce and admin object IDs; recorded tests use mocked/local identity. | Register confidential Web clients with exact `https://<origin>/api/auth/entra/callback/` URIs. Store current client secret in Key Vault; managed identity does not replace that OIDC credential without code changes. Test real allowlisted staff, ordinary tenant denial, wrong tenant, logout, disabled user and revoked session. Confirm MFA/Conditional Access with IT. |
| **Health/telemetry:** `/api/health/` already performs `SELECT 1` and returns minimal status; telemetry export is not configured. | Reuse as DB readiness; harden bounded failure handling/timeouts and test non-2xx dependency failure. Optionally add process liveness; do not probe mail/Blob on every request. Configure Health Check, warm-up and external probes; verify host/HTTPS behavior avoids redirect/host-rejection false failures. Add reviewed telemetry instrumentation/redaction and prove alert delivery. |

DB passwordless auth differs from managed identity for **Key Vault references** or **Blob**; neither makes the current DB driver token-aware. RBAC also differs from network reachability. VNet integration is outbound, not private inbound web access. [Key Vault references/rotation](https://learn.microsoft.com/en-us/azure/app-service/app-service-key-vault-references), [managed-identity DB auth](https://learn.microsoft.com/en-us/azure/postgresql/security/security-connect-with-managed-identity), [Python refresh guidance](https://learn.microsoft.com/en-us/azure/postgresql/connectivity/connect-python), [Blob authorization](https://learn.microsoft.com/en-us/azure/storage/blobs/authorize-access-azure-active-directory), [VNet integration](https://learn.microsoft.com/en-us/azure/app-service/overview-vnet-integration).

Use App Service's built-in Linux Python runtime for the initial package; no container registry is required. Select a supported Python version after matching the tested application dependencies (pilot: Python 3.12). Put backend files/requirements at the artifact root and configure the Gunicorn start, for example `gunicorn --bind=0.0.0.0:8000 config.wsgi:application`, with worker count/timeouts based on load tests. Build/install from the locked requirements, collect the packaged static assets and retain the resulting release digest; verify the actual startup rather than relying on platform auto-detection. Microsoft documents [Python startup, dependency installation and WhiteNoise/static serving](https://learn.microsoft.com/en-us/azure/app-service/configure-language-python).

## 4. How to deploy: gated phases

| Phase | Actions | Evidence needed to advance |
| --- | --- | --- |
| **0 — Decide/authorize** | Confirm owner, privacy/retention, region, mail transport, domain, sizing, recovery and budget. Name release/incident approvers. | Approved decisions and regional calculator quote; resources are unnecessary for this presentation. |
| **1 — Prepare artifact** | Complete adapters/production settings. CI runs frontend lint/types/tests/build and backend checks/tests against a dedicated real PostgreSQL DB, including concurrency/production routes. Produce digest, schema compatibility note and previous artifact. | Observed local/CI results tied to the exact revision. Existing pilot checks do not prove new packaging. |
| **2 — Isolated staging** | After approval, provision tagged staging, VNet/DNS, DB, private Blob, vault, Entra, mail and telemetry using reviewed infrastructure configuration. Protect federation and migration connectivity. | Resource/identity inventory and private DNS/TLS checks from app and migration job; no public DB exception. |
| **3 — Rehearse** | Establish recovery, migrate once with its role, reconcile media, deploy digest and warm it. Use synthetic partners. | Real approved mail/Entra allow-deny, revocation, photos, concurrent booking conflict, audit/deep links, load gates, alert delivery, previous-artifact rollback and parallel DB/media restore drill. |
| **4 — Release** | Separately approved production resources/data/secrets/identities; HTTPS/DNS, recovery and support rota ready. Pause writes for incompatible steps. Promote the same digest after approval. | Migration/release IDs, settings review and monitored health/auth/booking gates. Only then claim deployed/verified with evidence scope. |
| **5 — Operate/recover** | Observe opening load, delivery, locks/connections, availability and spend; rehearse each term and after material change. | Named responders, dashboards, measured capacity/cost and recovery report. |

Use a **separate staging app/plan for rehearsal isolation**. A production-tier release slot may then prepare an artifact for swap, but slots share plan capacity. Keep DB, Blob, vault references, origin/callback and mail environment-specific; verify sticky settings, slot identities, network access and warm-up before swap. Do not copy real partner data into routine staging. A swap neither runs nor reverses schema migrations. [Slot behavior](https://learn.microsoft.com/en-us/azure/app-service/deploy-staging-slots), [federated deployment](https://learn.microsoft.com/en-us/azure/app-service/deploy-github-actions).

## 5. TLS, secret and privacy boundaries

- Browser → App Service: approved hostname/certificate, HTTPS-only, minimum TLS 1.2; test redirects, renewal and secure cookies. Platform TLS termination and the internal Gunicorn hop are separate boundaries. Enable `PORTAL_TRUST_HTTPS_PROXY` only behind the trusted platform proxy and test forwarded-header handling. With an edge, use HTTPS to origin and restrict bypass. [Custom-domain TLS](https://learn.microsoft.com/en-us/azure/app-service/configure-ssl-bindings).
- App/migration job → DB: private DNS/routing **and** `PGSSLMODE=verify-full`, current trusted root certificates and FQDN verification. Do not downgrade checking to solve connectivity. [PostgreSQL TLS](https://learn.microsoft.com/en-us/azure/postgresql/security/security-tls).
- App → Blob/vault/Entra/mail: verify service TLS. A private container requires authorization; it does not alone make the service endpoint network-private. Add Storage/Key Vault private endpoints and correct DNS/egress routing if policy requires them, including cost. Selected DB private-access mode uses its delegated subnet, not an additional DB private endpoint. [DB network model](https://learn.microsoft.com/en-us/azure/postgresql/network/concepts-networking-private).
- Server-only Key Vault references hold `DJANGO_SECRET_KEY`, DB password, Entra secret and mail credentials. Tenant/client IDs, host and DB name are configuration. No secret in `VITE_*`, frontend assets/source maps, URLs, screenshots, logs or evidence. Vault references are cached; perform an approved refresh/restart and verify rotation rather than assuming instant delivery.
- Set `PORTAL_ENV=production`, `PORTAL_MODE=entra`, exact HTTPS `PORTAL_ORIGIN`, production `PG*` and approved mail settings. Disable demo seed/mail, keep debug off and host/CSRF allowlists/cookies enforced. Restrict operational logs separately from business audit; institution approves retention. [Security acceptance](CLOUD_SECURITY.md).

## 6. Cost, scaling and recovery decisions

The [cost worksheet](COST_ESTIMATION.md) preserves **December 23 East US retail inputs**, with core-only examples of **$28.60/month for a demonstration** and **$250.97/month for two P0v3 web instances + one GP D2ds v5 DB + specified storage**. These are not current selected-region quotes or evidence that 50/500 users fit those tiers. The latter approximates the non-HA compute baseline but uses LRS photos: reprice ZRS, separate staging, HA standby/storage, network/DNS/private endpoints, vault, logs, backups, email, egress and identity/support. The historical $300–450 reserve is not an upper bound. Record currency, hours, instances, retention, usage and discounts; [budget alerts do not cap spend](https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets).

Load-test opening bursts and competing requests for one booth. Web CPU/latency drives web scaling; DB locks/pool waits drive query/connection work or GP capacity; delivery failure drives transport/quota/retry work. Database constraints still decide a booking across instances. [Load hypotheses/gates](SCALABILITY.md), [signals/alerts](MONITORING.md).

**Release rollback:** failed readiness/auth/booking smoke blocks promotion. After release, investigate proposed gates of unexpected 5xx >1% for 5 minutes or p95 ≥750 ms for 10 minutes. Any duplicate-confirmed invariant breach triggers immediate write freeze. Swap back/redeploy the prior artifact only with compatible schema, then recheck identity, health, conflicts and audit. Do not blindly reverse migrations.

**Data recovery:** preserve evidence, stop writes, restore PostgreSQL to a new named server, reconcile photo versions/roles/settings, and reconcile acknowledged bookings after the restore point with the Career Office before reopening. Retain the original DB. In-region RPO ≤15 minutes / RTO ≤4 hours is an **untested objective** until a timed drill; regional recovery needs approved geo-backup/media protection and an exercise. HA does not undo logical errors. [Recovery runbook](DISASTER_RECOVERY.md), [backup/restore behavior](https://learn.microsoft.com/en-us/azure/postgresql/backup-restore/concepts-backup-restore).

## 7. Presentation talk track (about 3 minutes)

1. **Problem (20 seconds).** “We need a readable fair map, invited partners and one authoritative booking decision. We verified those workflows in the local pilot. Azure is the proposed next phase.”
2. **Architecture (40 seconds).** “App Service keeps React and Django on one origin. Managed PostgreSQL owns booking transactions. Private Blob shares photos across web instances. Staff use Entra and partners use invitation links. Key Vault protects secrets and Azure Monitor tracks availability and errors.”
3. **Sizing (35 seconds).** “I’d start live-fair testing with two P0v3 instances and a 2-vCore General Purpose database. The opening rush and competing requests will show whether that sizing holds. IT needs to approve the region, high availability and budget.”
4. **Delivery (40 seconds).** “Build the production package, scope migration permissions and add the storage and mail adapters. Use isolated staging and federated CI. Verify live Entra, external mail and concurrent bookings before promoting the reviewed artifact.”
5. **Recovery (30 seconds).** “For a code issue I’d roll back to the previous compatible package. For data recovery I’d freeze writes, restore to a separate server and reconcile bookings confirmed after the restore point. A timed drill turns recovery targets into evidence.”
6. **Decision requested (15 seconds).** “Confirm the service and region evaluation, name the operational owners, and request a complete regional quote before provisioning.”

If asked “Already on Azure?”, answer **no**. For “Why not ACS Email?”, cite the current retirement notice. For “What does the price include?”, distinguish core compute/storage from a complete operational bill. Keep local tests, CI, cloud staging, live identity/mail and recovery evidence separate.

## Supporting runbooks

| File | Use |
| --- | --- |
| [DEPLOYMENT_GUIDE](DEPLOYMENT_GUIDE.md) | Operational checklist after authorization |
| [CLOUD_SECURITY](CLOUD_SECURITY.md) | Access, secret, network and privacy acceptance |
| [COST_ESTIMATION](COST_ESTIMATION.md) | Historical meters, arithmetic and exclusions |
| [SCALABILITY](SCALABILITY.md) | Workload hypotheses and load-test gates |
| [MONITORING](MONITORING.md) | Signals, alerts and response |
| [DISASTER_RECOVERY](DISASTER_RECOVERY.md) | Compatible rollback and parallel restore |
