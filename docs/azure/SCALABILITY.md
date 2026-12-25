# Scalability | hypotheses, not measured capacity

Start with [AZURE_PLAN.md](AZURE_PLAN.md) for the canonical service/tier choices. This file describes future load tests; no listed session count has been verified on Azure. Use General Purpose PostgreSQL for a live fair even with a small audience; burstable credit-based sizing is a demonstration tradeoff.

Model one map read every 20 seconds per active browser and 1% of sessions submitting a booking per minute. This gives 2.5/25/250 map reads per second and 0.008/0.083/0.83 bookings per second under scenarios below. Sudden opening bursts, image requests and retries can be much higher.

| Active sessions | Starting architecture to test | Watch |
| --- | --- | --- |
| 50 (noncritical demonstration) | One app instance and small burstable DB; no instance redundancy | CPU credits, first reads, email delivery |
| 500 | Two app instances, pooled connections, General Purpose DB | Pool wait, image egress, query plans, hot booths |
| 5,000 | Four or more warm instances, load-balancing, HA DB candidate, optional WAF | Lock wait, mail quotas, database I/O, event-start spikes |

- Keep web nodes stateless; share database sessions across instances. No sticky sessions, worker-local photos, or migrations on boot. Let platform load balancing route only healthy instances.
- Match indexes to fair/booth listings, booth/status, recent company bookings and audit pagination. Fetch availability in batches and profile query plans. Keep booking transactions short and mail/Blob calls outside locks. The DB uniqueness constraint remains mandatory regardless of how many instances accept traffic.
- Cache hashed SPA assets. Cache neutral geometry only with version invalidation; don't cache private responses, auth, or booking decisions. Treat availability as a hint and revalidate in the reservation transaction.
- Budget DB connections per worker/instance; test PgBouncer only on supported configurations and validate cursor/prepared-statement and pooling semantics. Use cooldown and a tested minimum capacity for fair opening. Scaling web workers during DB contention can worsen outages.
- Load-test staging with synthetic accounts and images; mix map reads with booking requests, simultaneous conflicts, retries, network/mail failures, and opening spikes. Record p50/p95/p99, unexpected 5xx, achieved throughput, query/connection/lock wait, CPU credits and invariant violations. Proposed gates: p95 reads <500 ms, writes <1 s, unexpected 5xx <1%, zero duplicate confirmations. These are targets, not test results.

Sources: [App Service automatic scaling](https://learn.microsoft.com/en-us/azure/app-service/manage-automatic-scaling), [Flexible Server pooling strategy](https://learn.microsoft.com/en-us/azure/postgresql/connectivity/concepts-connection-pooling-best-practices), [Flexible Server HA](https://learn.microsoft.com/en-us/azure/postgresql/high-availability/concepts-high-availability).
