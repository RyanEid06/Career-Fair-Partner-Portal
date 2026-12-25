# External inputs and replacement paths

| External input | Why it is a placeholder | Supply or change | Where |
| --- | --- | --- | --- |
| Campus geometry | Campus reference image supplied; no scaled survey or venue photos | Confirm dimensions and access clearances on site | Map editor → Edit fair details → Campus map zones; initial sample in `backend/portal/management/commands/seed_demo.py`. |
| Booth photos | Real campus media and usage rights not supplied | Upload rights-approved JPEG/PNG/WebP photos and write captions | Map editor → select booth → Booth photos. Empty states say no photo supplied. Browser evidence uses an original labeled test graphic only. |
| Company and contact records | Real personal/company data not appropriate for demo | Enter approved company and partner contact records in a separately authorized environment | Partners & access; demo seed uses reserved `.test` email only. |
| Microsoft registration | Tenant and registered app are not accessible | Supply approved tenant/client IDs, Web redirect, client secret and authorized object IDs as environment variables | `.env.example`, `docs/AUTHENTICATION.md`; never commit values. Live sign-in unverified. |
| Production mail and Azure settings | No domain, mail relay or Azure deployment authorized | Configure an approved mail sender/relay and infrastructure only after university review | `.env.example`, `docs/azure/`. The local file mailbox works without any external provider. |
