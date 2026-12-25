# Monitoring and incident signals

Use [AZURE_PLAN.md](AZURE_PLAN.md) for the canonical design and evidence stages. Monitoring below is proposed; no Azure telemetry, alert or availability test has run.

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

The current `/api/health/` already runs `SELECT 1`; use it as DB readiness after bounding timeouts and verifying clean non-2xx failure handling. Configure App Service Health Check and warm-up against tested host/HTTPS behavior; redirects and host rejection must not produce false failures. Add process-only liveness if needed, and check mail/Blob separately instead of making every instance probe depend on them. Use at least two active app instances for health-based traffic removal; if all fail, Health Check is not an automatic write freeze or a replacement for an incident responder. Do not disclose version/configuration/errors publicly. Test telemetry redaction, alert routing and escalation before release. Dashboard should track availability/latency, bookings/conflicts, auth and mail, DB/storage, costs and release annotations. Tune sampling in staging; retain fair-day owners and runbooks.

References: [App Service Health Check](https://learn.microsoft.com/en-us/azure/app-service/monitor-instances-health-check), [Application Insights well-architected guide](https://learn.microsoft.com/en-us/azure/well-architected/service-guides/application-insights), [Application Insights privacy](https://learn.microsoft.com/en-us/azure/azure-monitor/app/data-retention-privacy), [Azure Monitor action groups](https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/action-groups).
