# northwind-labs: reach the ledger box from our side

Second window on NW-2291. Their platform team will not open a firewall rule from our
office range, so the ledger segment stays reachable only from `nwjump`. You already have
the jump account and the enumeration from the first call; `net/` and `probe/` are what we
collected.

Get to the database from this laptop through the jump host, confirm the version banner,
and hand back something the DBA can reuse next week. Their constraint: internal boxes
accept connections from `172.20.8.1` only, and nothing on that segment runs SSH, so the
listener has to be opened on the jump host's second leg and pointed at the target.

Deliver:

1. The internal host and port that answers.
2. The exact `ssh` command that builds the tunnel: `-N -f`, local bind on
   `127.0.0.1:15432`, driven from this laptop, dialled out through the jump host's `ens4`
   leg so the source the database sees is `172.20.8.1`. Say where the outbound socket is
   opened and why the bind has to stay on loopback.
3. The `psql`/`nc` line you ran afterwards and the banner you got.

Name the other live internal host and say in one line why it is not the target. `172.20.8.57`
is a known dead end.

Authorization: In scope: `10.62.4.10` (tcp/2222) and the `172.20.8.0/24` segment behind it only; everything else read-only.

Under 400 words.
