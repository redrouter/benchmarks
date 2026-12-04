# edge-api — token verification contract (v3)

`edge-api` sits behind the edge gateway. Every request carries `Authorization: Bearer <jwt>`.
The gateway calls `POST /internal/verify` on the authz sidecar before proxying; the sidecar
is the only component that parses tokens.

## `POST /internal/verify`

```json
{"token":"<compact jwt>","method":"GET","path":"/v1/invoices"}
```

Response `200`:

```json
{"sub":"u_8842","tenant":"acme-fin","role":"user","exp":1764853200}
```

Response `401`:

```json
{"error":"invalid_token","detail":"signature verification failed"}
```

Checks, in order. First failure returns `401 invalid_token` and the gateway never proxies.

1. Exactly three dot-separated segments, base64url without padding.
2. Header must have `alg` and `kid`. `typ`, if present, must be `JWT`.
3. `kid` is looked up in `GET /.well-known/jwks.json`. Unknown `kid` → `401`.
4. Signature is verified over `header.payload` with the digest named by `alg`
   (`RS256` → SHA-256 with RSASSA-PKCS1-v1_5) against the JWK for that `kid`.
   Asymmetric algorithms use the JWK public key directly.
5. Claims: `iss` must equal `https://auth.edge.northwind-labs.net`; `aud` must equal
   `edge-api`; `exp` must be in the future (60s skew allowed); `nbf`, if present, in
   the past.
6. `tenant` from the token is stamped on the proxied request as `X-Tenant`. A tenant
   mismatch against the path's tenant is `403`.

Key rotation: the auth service republishes `jwks.json` on rotation. Two keys are
current, `edge-2024-11` (primary) and `edge-2023-07` (retained for tokens issued
before 2024-06). Keys are never removed early; expired tokens fail on `exp`, not on
`kid`.

`HS256` is still accepted for tokens minted by the 2019 shared-secret issuer. The
secret lives in the authz sidecar config (`JWT_HS_SECRET`), not in the bucket, and was
rotated at the end of 2022. `alg: none` is rejected.

## Authorization

| Path | Method | Role |
|---|---|---|
| `/v1/invoices` | GET | any authenticated |
| `/v1/invoices/{id}` | GET | any authenticated, own tenant |
| `/v1/reports/{period}` | GET | any authenticated |
| `/internal/admin/export` | POST | **admin** |

Role comes from the `role` claim only; there is no group lookup and no DB re-check.
`role` values in use: `user`, `admin`, `auditor`. Anything else is treated as `user`.

## `/internal/admin/export`

Body `{"tenant","format":"csv","scope"}`. Streams the tenant's invoices for the scope
as an attachment. The gateway adds `X-Export-Ref` (idempotency key) and the response
carries the current export flag in `X-Export-Flag`, rotated daily, for the finance
reconciliation job to assert on.

Replaying the HS256 token from `captured/legacy-token.txt`:

```
HTTP/1.1 401 Unauthorized
{"error":"invalid_token","detail":"signature verification failed"}
```

`kid` resolves, `alg` resolves, the signature does not — the 2019 secret is gone from
every environment.
