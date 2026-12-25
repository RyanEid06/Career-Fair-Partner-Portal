# Monitoring and incident signals

Use workspace-backed Application Insights and Azure Monitor, tag telemetry with release/commit and correlation ID, keep route templates not URLs containing codes, and test redaction with synthetic secrets. Track the business audit separately and never sample it. Development logs are not production monitoring evidence.

| Signal | Proposed starting alert | First response |
| --- | --- | --- |
| External availability | Two independent failed probes in 5 min | Verify DNS, certificate, active release and origin |
| DB readiness | Persistent failure for ≥2 min | Check VNet DNS, TLS, saturation; block release |
| HTTP 5xx and p95 | Unexpected 5xx >1% for 5 min or p95 ≥750ms for 10 min | Compare by release, route and dependencies |
| DB capacity | Connections or CPU >80% for 10 min; free storage <20% | Review pool wait, locks, slow queries, CPU credits |
| Integrity | Any duplicate-confirmed invariant violation | Freeze affected writes, preserve audit and investigate |
| Mail/auth | Failed delivery >5% for 15 min, suspicious retry bursts | Check quotas, service status, abuse; do not inspect raw codes |
| Budget | Forecast above approved monthly envelope | Check telemetry usage, egress, SKU and unused staging |

Set App Service Health Check to a minimal anonymous health endpoint returning 2xx only when healthy and add readiness for dependencies as appropriate. Do not disclose version/configuration/errors at the public endpoint. Test alert routing and escalation before release. Dashboard should track availability/latency, bookings/conflicts, auth and mail, DB/storage, costs and release annotations. Tune alerts and diagnostic sampling in staging; retain fair-day owners and runbooks.

References: [App Service Health Check](https://learn.microsoft.com/en-us/azure/app-service/monitor-instances-health-check), [Application Insights well-architected guide](https://learn.microsoft.com/en-us/azure/well-architected/service-guides/application-insights), [Application Insights privacy](https://learn.microsoft.com/en-us/azure/azure-monitor/app/data-retention-privacy), [Azure Monitor action groups](https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/action-groups).
