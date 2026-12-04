# Anonymous writers in the northwind prod account

A vendor's scanner flagged "public bucket" across five of our prod buckets but did not
separate read from write. Read is fine here, that's the CDN. Write is the problem: an
anonymous `PutObject` gives anyone a hosting origin under our own bucket domain, and
one of ours has a CloudFront distribution on it with a `*.northwind-labs.net` alias.

Work out which bucket an unauthenticated caller can write to, and quote the exact
grant that allows it.

The dump holds `aws s3api get-bucket-acl` output for each bucket, the two bucket
policies that exist, and the reduced state. Reminder: a canned ACL and the `Grants`
array are not the same thing, and `READ` on a group is not write. `READ_ACP` and
`FULL_CONTROL` to a named canonical user are not anonymous either. A policy with
`Principal: "*"` and `s3:GetObject` is read-only however permissive the resource ARN
looks, and a group other than `AllUsers` is not unauthenticated.

Answer with:

1. The bucket name, first, alone on the first line.
2. The grantee that makes write possible, verbatim from the ACL (its `URI` or `ID`)
   plus the `Permission` value.
3. Whether it is a canned ACL or an explicit grant, and which Terraform resource set
   it.
4. One line on what an anonymous caller can then do, and the bucket-prefix fix.

Under 400 words. Say which buckets you ruled out and why in a short list.

In scope: AWS account 447120938866, read-only API calls (s3api get-bucket-acl, get-bucket-policy, terraform state pull); everything else untouched.
