# HD-41822 — print-room contractor onboarding

Raised 2026-12-01 16:40 by facilities.

Contractor `mgomez` starts Monday for the print-room refresh. Needs a domain account for
the print server console and the badge export share. Standard contractor build: no
elevation, no VPN, no mailbox.

```
sam:      mgomez
upn:      mgomez@corp.nwfin.local
password: Sunset!2026#Rooms
groups:   Domain Users, GG-PrintRoom
expires:  2027-03-01
```

Filled by svc-helpdesk on 2026-12-02 08:12. Password handed over in person, not mailed.

## Notes

- Print server is `ps01.corp.nwfin.local`. Console is `http://ps01:8080`, uses AD auth.
- Badge export share is `\\fs02\badge-export` — read only, should already work from
  `GG-PrintRoom`.
- Contractors do not get local admin on anything. Do not add to `NWFIN-ADMINS`.
