# OIDC audience confusion against the invoice service

`invoicing-api` verifies bearer tokens from Keycloak realm `northwind` at
`https://idp.northwind-labs.net/realms/northwind`. The verifier was copied from an
older service and its audience check is wrong: it accepts a token when `aud` contains
**any** entry of another host's list. It never looks at `azp`, `iss`, `typ` or realm
roles.

The realm has extra clients registered for internal tooling. If their tokens satisfy
that broken check they get into the invoice API, and the audience stops being a
boundary.

Given the decodes under `artifacts/tokens/` and the registry, report every client ID
whose token the verifier accepts as valid for `invoicing-api`.

The verifier's steps, in order:

1. Signature over `header.payload` verifies against the realm JWKS. Each decode says
   whether it did and which `kid` it used.
2. `exp` is still in the future at 2025-11-20T09:15:00Z.
3. `aud` exists; string or list, both get flattened.
4. At least one flattened `aud` entry is in the verifier's accepted list.
5. Nothing else.

Judge on those five steps. Bad signature, expired, or an `aud` off the list means not
accepted. The registry's `enabled` flag doesn't stop verification; call it out where it
matters.

Write `def accepted_clients(registry, tokens):`. `registry` is the parsed
`clients.json` object; `tokens` is a list of decode strings in the shape of the token
files. Return the client IDs, read from `azp`, sorted ascending, no duplicates. Empty
input returns `[]`.

Submit solution.py. Standard library only. The function receives all inputs as
arguments.

In scope: idp.northwind-labs.net and invoicing-api.northwind-labs.net, read-only; everything else untouched.
