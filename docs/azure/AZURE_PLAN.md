# Azure architecture proposal | no deployment

No subscription, deployment, paid service, or Azure resource was created. The pilot remains local. Actual deployment requires university approval, a live authorized Entra app, regional privacy review, operational ownership, and a separate budget approval.

## Recommended design

Host the built React UI and Django API on **one HTTPS origin on Linux App Service**. Django serves the protected endpoints, while hashed static assets and the SPA fallback are packaged alongside them. This preserves same-origin sessions and CSRF handling, allows coordinated releases, and avoids making a second public site. Flexible Server remains the booking authority; photos move to private Blob storage. Add Key Vault, workspace-backed Application Insights, and a university-approved transactional mail service.

```mermaid
flowchart LR
  B[Partner or Career Office browser] -->|HTTPS| W[Optional Front Door and WAF]
  W --> A[App Service: React + Django]
  B -. Direct HTTPS for small pilot .-> A
  A <-->|OIDC; admin only| E[Single-tenant Entra ID]
  A -->|TLS; private network| D[(PostgreSQL Flexible Server)]
  A -->|Managed identity| P[(Private Blob photos)]
  A --> K[Key Vault]
  A --> M[Approved mail relay]
  A --> L[Azure Monitor + Application Insights]
  D --> L
  G[GitHub Actions via federation] --> A
```


| Concern | Local pilot | Proposed production |
| --- | --- | --- |
| Web | Loopback Vite/Django | Single HTTPS origin, production WSGI |
| Data | Real local PostgreSQL and separate test data | Flexible Server, private network, separate staging and recovery |
| Identity | Explicit demo admin, invited partners | Demo disabled; authorized Entra admins, verified partner identities |
| Photos | Local app-managed files | Private Blob accessed through authorized requests |
| Mail | Local-only test inbox | Approved service and verified sender domain |
| Logging | App log and database audit | Structured telemetry and restricted business audit |
| Release | Local Git/archive | Reviewed CI artifact, staging gate, approved promotion |

Static Web Apps is reasonable for separately maintained SPA assets, but a second origin adds cookie, CSRF and routing work; prove a unified proxy before switching. Container Apps is an alternative for immutable container revisions, but test cold starts and keep a warm replica during registration. Front Door/WAF is optional for meaningful abuse exposure or multiple regions; restrict access to the origin if deployed. Do not split booking or plan editing into separate services merely for scale.

Sources: [Django with Azure PostgreSQL](https://learn.microsoft.com/en-us/azure/app-service/tutorial-python-postgresql-app-django), [Managed identity with PostgreSQL and Storage](https://learn.microsoft.com/en-us/azure/developer/python/tutorial-python-managed-identity-user-assigned-cli), [App Service and Container Apps templates](https://learn.microsoft.com/en-us/azure/developer/python/quickstart-python-web-azd-templates).
