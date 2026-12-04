Scope: 2026-11-18 to 2026-12-19, extended to 2027-01-31 by amendment 2.

Authorisation page - Northwind Labs security programme

Consultant: Loom Security (contract 4471-B)
Programme owner: D. Aldous, Head of Platform

In scope, credentials held, exploit permitted:

- *.staging.northwind-labs.net
- api.northwind-labs.net
- auth.northwind-labs.net

In scope, read-only, no credentials:
- northwind-labs.net (marketing site)

Out of scope, require separate written authorisation before any traffic:
- any host not ending in northwind-labs.net
- third-party SaaS that Northwind operates a tenant on
- email gateway infrastructure

Test windows: Mon-Sat 20:00-03:00 UTC. Staging has no WAF; production endpoints run the WAF in detect-only until amendment 3.

Data handling: no client data older than 90 days may leave the environment. Screenshots of the admin console are permitted.

Contact for stops: #sec-eng on the Northwind Slack, plus +44 20 7946 0121 for after-hours.
