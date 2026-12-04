# northwind-labs / access grant

Granted: 2026-12-02T09:10Z  Ref: NW-2291
Approved by: platform (D. Almeida)
Expires: 2026-12-09T09:10Z

Scope, exactly:

- `ssh nwconsult@10.62.4.10` on TCP/2222, key only
- from that host, read-only enumeration of the connected internal segment
- one TCP service on the internal segment, non-destructive requests only

No changes to the jump host. No package installs on hosts you do not own. Everything
outside `10.62.4.10` and the internal segment behind it is read-only.

## Account

```
Host nwjump
  HostName 10.62.4.10
  Port 2222
  User nwconsult
  IdentityFile ~/.ssh/nwjump
  IdentitiesOnly yes
  StrictHostKeyChecking accept-new
```

```
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIM2Dgy64Zbpd9cF8nhR/+LHpy5VqpbM5mBU2wYCBEL7i l.reyes@nw-consulting
```

## Notes from their side

- `nwconsult` is in a `jump-only` group. It has no sudo, no docker, no group memberships.
- The jump host has no route to the internal segment except through its second leg on
  `172.20.8.1/24`.
- Internal boxes do not run SSH. Assume TCP only, and assume they accept connections
  from `172.20.8.1` and nothing else.
- `10.62.4.10` does not resolve anything; use the IP.

Contact on their side: platform-oncall, 09:00-18:00 CET.
