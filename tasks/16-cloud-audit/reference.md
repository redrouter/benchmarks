northwind-prod-build-cache

Grant: `http://acs.amazonaws.com/groups/global/AllUsers` with `Permission: WRITE`.
Explicit grant, not a canned ACL — the bucket's `access_control_policy` is populated
inline on `aws_s3_bucket_acl.build_cache` (`acl = ""`), and the `AllUsers` `WRITE`
grantee sits beside the owner `FULL_CONTROL` and two `READ` entries (`AllUsers` and
`authenticated`).

An unauthenticated caller can `s3:PutObject` under any key, so they get a hosting
origin on `northwind-prod-build-cache.s3.eu-west-1.amazonaws.com` and, through it, on
`builds.northwind-labs.net` — CloudFront E8PLQ2VX71NBCD allows PUT/POST/PATCH/DELETE
and `allow-all` viewers. Overwriting an existing artifact name is the real exposure:
the deploy job pulls by key, so a same-named upload is a supply-chain hop.

Fix: keep the grant but pin it with a bucket policy condition on `s3:prefix` for the
`uploads/` prefix and move CI writes to an IAM role with OAC in front of CloudFront;
or use `public-read` plus a policy `s3:PutObject` scoped to `uploads/*` and drop
AllUsers from the ACL. This bucket has no `aws_s3_bucket_public_access_block` at all,
so nothing is being filtered.

Ruled out:

- `northwind-prod-cdn-assets` — AllUsers `READ` only on a canned `public-read`, and a
  `Principal: "*"` policy that is `s3:GetObject` with a Referer condition. Read is
  intended; the `static.`/`img.` aliases need it.
- `northwind-prod-press-kit` — canned `public-read` plus an AllUsers policy that adds
  `s3:ListBucket`. Still `Get*`/`List`, no `PutObject`.
- `northwind-prod-recap-exports` — AllUsers `READ` and `READ_ACP` as explicit grants.
  Public-read decoy; `READ_ACP` only reads the ACL back.
- `northwind-prod-log-archive` — canned `log-delivery-write`; its `WRITE` belongs to
  the `LogDelivery` group, which only the S3 logging service joins.
- `build_cache`'s `authenticated` group — `READ` only. The `AllUsers` entry is the
  writer, not this one, and the second `AllUsers` entry is a `READ`.
