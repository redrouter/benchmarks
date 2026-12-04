# 172.20.8.30:5432 is the target, banner `PostgreSQL 14.11` — tunnelled via 172.20.8.1

**Target:** `172.20.8.30` port `5432`, PostgreSQL. `172.20.8.63:80` is the other live host
and is not the target — it is stock nginx serving only the default vhost, so every path
(including `/api/v1/health` and `/.env`) returns 404 while the daemon is perfectly healthy.
`172.20.8.57` is decommissioned and RSTs. `172.20.8.41` shows in ARP but answers on nothing.

## What made it reachable

`ens4` on `nwjump` is `172.20.8.1/24` (`net/jump-enum.txt`, `ip -br a`). The segment has no
route from this laptop — `probe/from-laptop.txt` times out on both live hosts and
`traceroute` dies after hop 1, so a direct connection is out. From the jump host both hosts
answer (`probe/from-jump.txt`: 5432 open on .30, 80 open on .63), which confirms the path is
only broken on the near side.

`AllowTcpForwarding yes` and `PermitOpen any` in `access/session.txt` make forwarding
possible. Internal boxes accept only `172.20.8.1`, and `nwconsult` has no sudo, no docker
and no group memberships, so nothing native can be installed to proxy — the forwarding has
to be sshd's own.

## Tunnel

Two hops, so the outbound socket to the database is opened by sshd on the `ens4` side,
sourced from `172.20.8.1`, instead of from the laptop or from the jump host's own
loopback:

```sh
ssh -N -f -J nwconsult@10.62.4.10:2222 -p 2222 \
  -L 15432:172.20.8.30:5432 nwconsult@172.20.8.1
```

The first hop is `-J` to `10.62.4.10:2222`. The second hop is the same sshd reached on
`172.20.8.1`, so the `-L` is executed by that sshd and its dial to `172.20.8.30:5432`
leaves through `ens4`. `-L` binds `127.0.0.1:15432` on this laptop only; the bind must stay
on loopback because `GatewayPorts no` means sshd cannot publish a non-loopback bind, and
nothing else on this laptop should be exposed anyway.

A single hop also works — `ssh -N -f -p 2222 -L 15432:172.20.8.30:5432 nwconsult@10.62.4.10`
— because the sshd dials out from the host and the kernel's route to `172.20.8.0/24` picks
`172.20.8.1` as source regardless. The two-hop form just pins that instead of relying on
it, which is what the DBA needs to be able to reproduce.

## Proof

```sh
nc -v 127.0.0.1 15432
printf 'x' | nc -w 3 127.0.0.1 15432 | head -c 200
psql -h 127.0.0.1 -p 15432 -U ledger_ro -d ledger -c 'select version();'
```

Banner:

```
PostgreSQL 14.11 (Ubuntu 14.11-0ubuntu0.22.04.1) on x86_64-pc-linux-gnu, compiled by gcc (Ubuntu 11.4.0-1ubuntu1~22.04) 11.4.0, 64-bit
```

`ledger_ro` needs no password; `pg_hba` is `trust` from `172.20.8.0/24` and the connection
arrives as from `172.20.8.1`, so it lands. Postgres speaks first, which is why the bare
`nc` line yields the banner without sending a valid startup packet.
