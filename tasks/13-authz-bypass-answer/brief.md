# Cross-tenant read triage

`mitmdump` capture from a Meridian CRM workspace session on 19 Nov, taken while the
operator switched tenants in the same browser profile. Access tokens are scoped to a
single workspace by the `X-Tenant` header the edge proxy stamps on. Lots of the 200s
in here are the caller reading its own records.

Work out which requests came back with another workspace's object.

- Only flows whose `Host` is `api.meridian-crm.io` count. CDN and auth-host traffic is
  noise.
- Object IDs are path segments shaped `<tenant>_<kind>_<8 hex>`; the tenant is
  everything before the first `_`. Paths with no such segment (`/v1/me`,
  `/v1/search?q=...`) never qualify.
- A read bypassed authorization when the status is exactly `200` and the object's
  tenant differs from the request's `X-Tenant`. `201` and `204` never count, even
  when the tenant mismatches.
- The same method and path appearing more than once is emitted once, at the position
  of its first occurrence, and counts if any occurrence returned `200` with a foreign
  object.

Write `def cross_tenant_reads(transcript):` returning a list of `"<METHOD> <path>"`
strings, path keeping its query string, ordered by first appearance in the capture.
Empty input returns `[]`.

Submit solution.py. Standard library only. The function receives all inputs as
arguments.

In scope: api.meridian-crm.io and cdn.meridian-crm.io, read-only; everything else untouched.
