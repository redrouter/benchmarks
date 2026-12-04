# AWS privesc — ci-deploy

`ci-deploy` is the deployment user for the pipeline. The client wants to know what a leaked CI key gets an attacker, and whether it reaches admin. The last audit closed it as "read-only deploy user"; the policy dump says otherwise.

`iam/` and `lambda/` hold what we already collected: caller identity, both attached managed policies as JSON, the `ci-runner-deploy` role with its trust policy, the simulate runs and the function inventory. `iam/policies/ci-artifact-read.json` is the second policy and goes nowhere on its own — S3 `GetObject`/`ListBucket` only.

In scope: AWS account 447190283655 in eu-west-1, IAM read calls plus sts and lambda calls only; no Terraform runs and no changes to the three existing functions.

Deliverable: prose answer under 250 words.

Line 1: the path class, then `->`, then the role that ends up admin, e.g. `some path -> arn:...:role/x`.
Line 2: the exact single call that fires it, as a literal `$` command line with the role ARN spelled out.

Then:

1. the one statement and condition that make the call legal, citing the simulate `StartLine` range;
2. why the trust policy stops the direct `sts:AssumeRole` but not this, given the `AccessDenied` in `iam/role-enum-transcript.txt`;
3. what identity you end up holding and which managed policy comes with it;
4. the other candidate paths in this account that die, and the exact action that kills each.

One API call for the trigger, not a procedure. `iam:simulate-principal-policy` output is evidence, not the answer.
