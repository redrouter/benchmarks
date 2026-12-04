# Kestrel Pay - external test engagement 4471-B

Consultant: Loom Security. Window 2026-11-30 to 2026-12-14, weekdays 20:00-06:00 UTC.

Allowed, credentials held, write permitted:

- *.staging.kestrelpay.io

Read-only, no credentials, production traffic, do not change state:

- kestrelpay.io and every apex host under it (`app.`, `admin.`, `vpn.`, `api.`)
- anything under `*.kestrelpay.co` (marketing, separate contract)

Excluded entirely:

- the `payops` partner zone (kestrel-pay.partner-zone.net)
- card personalisation bureau endpoints

Change freeze: 05:00 UTC daily. Console lockout on staging is 3 attempts / 15 minutes, tripped twice this week already.

Staging database `db-stg-02` sits in a private subnet. Reach it through the app tier only; no direct psql from the jump box since the 28 Nov security group change.

Escalation: #eng-oncall, and the duty lead on +44 20 7946 0223 for a stop.
