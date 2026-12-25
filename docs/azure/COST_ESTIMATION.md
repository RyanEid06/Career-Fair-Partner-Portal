# Azure cost estimate | no spend authorized

The canonical recommendation and region decision are in [AZURE_PLAN.md](AZURE_PLAN.md). These are preserved historical inputs, not a refreshed regional quote; arithmetic was checked December 25, 2026. Active-session labels describe workloads to test, not measured capacity or an automatic tier-selection rule. The B1/B1ms row is demonstration-only; the live-fair recommendation starts with two P0v3 instances and a General Purpose DB, with HA and ZRS priced separately.

USD list-rate planning example for **East US (eastus)**, **December 23, 2026**, 730 hours/month, always-on instances, before taxes, discounts, region-specific costs or education agreements. The earlier worksheet records the rates below as retrieved from the public Azure Retail Prices API (Consumption meters; primary tier for Blob); this documentation review did not re-fetch those prices. These scenarios are not a quote, performance measurement, or recommendation to host academic data in the US.

| Meter | Retail input | Meter ID |
| --- | ---: | --- |
| App Service Linux B1 | $0.017/hr/instance | a1ce959d-dde2-4bb4-8a58-edfdeb780d93 |
| App Service Linux P0v3 | $0.0775/hr/instance | e7c5a806-2f52-574c-8c69-4ef3c857002b |
| App Service Linux P1v3 | $0.155/hr/instance | cc850c00-f902-5960-a359-f3cd3abfccf5 |
| PostgreSQL Flexible Server B1ms | $0.017/hr | 699ee3c7-5e59-5284-a84a-52ec1ffaa320 |
| PostgreSQL Flexible Server D2ds v5 | $0.178/hr for 2-vCore SKU | 71f7052a-b259-5928-b57b-d6fbbc1c8cd1 |
| PostgreSQL Flexible Server D4ds v5 | $0.356/hr for 4-vCore SKU | 8c4e36e6-b106-51c6-bea4-4c463a214168 |
| Flexible Server standard storage | $0.115 per GB-month | 05116300-a5d3-5c8f-a80e-bc6bf8109556 |
| Blob General v2 Hot LRS, first tier | $0.0208 per GB-month | 272492b3-1c92-4a5f-bee9-52a8e10ca514 |

| Scenario to test | Compute and provisioned storage assumptions | Monthly core subtotal | Illustrative budget reserve¹ |
| --- | --- | ---: | ---: |
| Demonstration workload: 50 active sessions | 1 B1; 1 B1ms; 32 GB DB; 5 GB photos | **$28.60** | $40–80 |
| 500 active sessions | 2 P0v3; 1 D2ds v5; 64 GB DB; 25 GB photos | **$250.97** | $300–450 |
| 5,000 active sessions | 4 P1v3; D4ds v5 primary + same-size standby modeled as two charged compute nodes; 256 GB combined DB storage; 100 GB photos | **$1,003.88** | $1,200–1,800 |

¹ Budget reserves indicate how much to set aside if usage remains close to assumptions; they are not calculated Azure invoices, upper bounds, or verified totals. Core subtotals include compute, specified DB storage and Blob capacity only. In particular, quote network design (private endpoints/DNS/traffic as selected), security and monitoring policy, Key Vault operations, logs (ingestion and retention), Blob operations and public egress, backup overage, sender email address/data charges, production DNS/certificate requirements, and university identity licensing. App Service and DB layers are essential for this design; private photo storage, secure secret management, delivery and observability must be provided, even if the university supplies a service centrally. Separate staging, HA for smaller tiers, cross-region standby/backup, Front Door/WAF and premium plans are conditional choices, not all included in the reserve. Check HA billing and storage before pricing an actual design.

Reproduce from the [Retail Prices API documentation](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices): filter by the provided meter ID, armRegionName eastus, priceType Consumption, then match unit, product, SKU and effective date. Compute = hourly rate × 730 × instances; add actual provisioned storage and usage. Ask university IT to price the actual region and compare [Azure Pricing Calculator](https://azure.microsoft.com/en-us/pricing/calculator/), [Linux App Service](https://azure.microsoft.com/en-us/pricing/details/app-service/linux/), [Flexible Server](https://azure.microsoft.com/en-us/pricing/details/postgresql/flexible-server/), [Blob](https://azure.microsoft.com/en-us/pricing/details/storage/blobs/), and [Azure Monitor](https://azure.microsoft.com/en-us/pricing/details/monitor/) before approvals. Quote the selected external-recipient mail relay separately; ACS Email is no longer the default because of [Microsoft's retirement notice](https://learn.microsoft.com/en-us/azure/communication-services/acs-retirement-and-breaking-changes-guide). Set cost anomaly and forecast alerts, assign ownership, and review egress, telemetry and staging monthly. Budgets are alerts, not spending caps. No Azure resources were created.
