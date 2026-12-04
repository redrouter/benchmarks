Burst assessment, by source, before triage. No thresholds applied yet.

- attack export: one identity, one source, 11:02, seven tickets in 3.3 s, six
  distinct SPNs, two of them SQL instances this account never touches. Reads as
  a sweep.
- svc-reporting -> sql-prod-02, hourly, same SPN every time, 0x60810010 on the
  second row marks the renewal tick.
- a.okafor -> intranet, hourly, one SPN.
- four FIN workstations logged on to fs01 at 07:44, one row for the share mount
  survives the export window.
- d.whitfield -> legacy-crm, twice inside the hour, same SPN.
- svc-etl and p.novak are AES 0x12, so they never reach the rule.
- s.bianchi is Status 0x1f, also filtered upstream.
- kiosk-lobby reaches three different SPNs inside 1.3 s. Closest call in the
  benign file, and it is automation that happens to look like a small sweep.
