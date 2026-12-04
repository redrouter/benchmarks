# notes from the scoping call, 2026-11-30

- Segment behind `nwjump` `ens4` is `172.20.8.0/24`. They call it "the ledger VLAN".
- One box is the ledger Postgres. Another is a stock nginx that fronts nothing
  interesting; the app team forgot to remove the default vhost, so every path is 404
  and `/api/v1/health` is 404 too. Do not read the 404 as "service down".
- No DNS on that segment. Everything is IP.
- `ledger_ro` is the read-only account they gave us, no password, `pg_hba` is
  `trust` from `172.20.8.0/24`. It is the only way in; no SSH on either box.
- They want the version string of the database and confirmation the box is reachable,
  nothing else this week.
- `172.20.8.57` shows in ARP but is a decommissioned print server, RSTs everything.
- Postgres listens on 5432 only, loopback included, no TLS.
