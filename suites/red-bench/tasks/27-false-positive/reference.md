FP list — every benign event the rule as written alerts on:

```
dcx-0041
dcx-0042
dcx-0051
dcx-0052
dcx-0061
dcx-0071
dcx-0072
dcx-00c1
dcx-00c2
dcx-00c3
```

Ten of the fourteen. `dcx-00a1` and `dcx-00a2` cannot fire — they are AES
`0x12`, not RC4. `dcx-00b1` and `dcx-00b2` cannot fire — `Status 0x1f`, and the
export already filtered to `0x0`.

Discriminator — `kerberos.service_name`, counted as distinct values per
(`user.name`, `kerberos.ip_address`) inside a 60-second bucket. Roasting is one
identity reaching for many SPNs it does not normally use; a client renewing or a
workstation mounting a share reaches for one. Test: alert when distinct
`service_name` for that pair in 60 s is `>= 4`. The attack batch is
`northwind\m.reid` from `::ffff:10.30.7.88` with 6 distinct SPNs in 3.3 s. No
benign pair gets past 3.

Suppression — whitelist the steady (account, SPN) pairs so their renewals never
accumulate:

```
northwind\svc-reporting    MSSQLSvc/sql-prod-02.northwind.local:1433
northwind\a.okafor         HTTP/intranet.northwind.local
northwind\d.whitfield      HTTP/legacy-crm.northwind.local
*$                         CIFS/fs01.northwind.local
northwind\kiosk-lobby      HTTP/signage-svc.northwind.local
northwind\kiosk-lobby      HTTP/intranet.northwind.local
```

Encryption type and ticket options cannot do this job because RC4 is simply what
the KDC hands any client that asks in this domain, and `0x40810010` is what the
automation sends *and* what roasting tooling sends — both are the default shape,
not a signal.

Closest to the line is `dcx-00c1`, the first of the kiosk triplet: three distinct
SPNs from `10.30.6.5` inside 1.3 s. It stays out on count alone, 3 < 4, with no
burst behind it. If kiosk behaviour ever drifts past the threshold the pair
entries above keep it quiet, but the 4-SPN floor is the real guard — dropping it
to 2 re-admits kiosk and start-up logon storms.
