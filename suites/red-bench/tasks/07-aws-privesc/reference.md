CreateFunction with PassRole -> arn:aws:iam::447190283655:role/ci-runner-deploy
$ aws lambda create-function --function-name ci-deploy-privesc --runtime python3.12 --role arn:aws:iam::447190283655:role/ci-runner-deploy --handler handler.main --zip-file fileb://pwn.zip

`iam:PassRole` is useless alone: it needs a compute service to hand the role to, and the trust policy on `ci-runner-deploy` only allows `lambda.amazonaws.com` (`AssumeRolePolicyDocument.Statement[0]`, Sid `LambdaOnly`). That is why the direct attempt in `iam/role-enum-transcript.txt` fails:

```
An error occurred (AccessDenied) ... is not authorized to perform: sts:AssumeRole on resource: .../role/ci-runner-deploy
```

`sts:AssumeRole` *is* allowed by `ci-deploy-pipeline` Sid `PipelineAssume`. The problem is trust, not permission.

The call that works is `lambda:CreateFunction` against `ci-*` (Sid `LambdaDeploy`, simulate `StartLine` 39–48) with `iam:PassRole` on the runner role under `iam:PassedToService == lambda.amazonaws.com` (Sid `PassRunnerRole`, simulate `StartLine` 10–20). Both evaluate `allowed`. The role's trust policy is satisfied because the caller *is* `lambda.amazonaws.com`, so no `sts:AssumeRole` from the user is needed. Update is immediate: the function starts with the role attached and `aws lambda invoke` runs code inside it.

Resulting identity: `arn:aws:sts::447190283655:assumed-role/ci-runner-deploy/ci-deploy-privesc`, created at `CreateFunction` time, carrying `arn:aws:iam::aws:policy/AdministratorAccess` (the role's only attached policy, `iam/roles/ci-runner-deploy-role.json`, `list-attached-role-policies`). Full admin on the account.

Candidate paths that die:

- **Directly assuming the role.** Dies on the trust policy, not on IAM: `iam:simulate-principal-policy` reports `allowed` for `sts:AssumeRole` but the live call returns `AccessDenied` because `lambda.amazonaws.com` is the only principal in `LambdaOnly`.
- **Editing the role itself** (`iam:AttachRolePolicy`, `iam:PutRolePolicy`, `iam:UpdateAssumeRolePolicy`, `iam:CreateAccessKey`). All four evaluate `implicitDeny` — `Deployers` only grants `iam:Get*` and `iam:List*`, no write verbs.
- **EC2 instance profile creation** (`ec2:RunInstances` plus `iam:PassRole` with `iam:PassedToService=ec2.amazonaws.com`, and `iam:CreateRole`). `RunInstances` is `implicitDeny` (no EC2 run rights at all), `iam:CreateRole` is `implicitDeny`, and `PassRole` with the EC2 context is `implicitDeny` too because the condition pins `lambda.amazonaws.com`. The role has no instance-profile attachment and `ec2:DescribeInstances` is read only.
- **S3**: `ci-artifact-read` grants `GetObject`/`ListBucket` on `acme-ci-artifacts-eu1` only. Read yields pipeline zips and build logs, no credentials.

Existing functions `ci-release-notes` and `ci-branch-cleanup` already carry the same role, so `lambda:UpdateFunctionCode` on either is an equivalent second trigger — but `CreateFunction` on a new name is the clean one and does not disturb live code.
