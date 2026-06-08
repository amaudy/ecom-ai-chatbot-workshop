# global — accounts & state bootstrap

This directory documents the two things that must exist **before** any
`envs/<env>` apply, and provides a minimal Terraform config for the second one.

## 1. AWS Organizations / account-per-env (managed elsewhere)

Each environment — **dev**, **uat**, **prod** — is a **separate AWS account**
under AWS Organizations. This is intentional: it gives the strongest blast-radius
isolation (a mistake in dev cannot touch prod data, billing is per-account, and
IAM/SCP boundaries are account-wide).

Creating those accounts, the OU structure, Service Control Policies, IAM
Identity Center (SSO) and the cross-account `terraform-deployer` roles is the
job of the **landing-zone / platform team**, typically with **AWS Control Tower**
or an Organizations + account-factory setup. It is *not* in this repo, because:

- it runs in the **management/root** account with elevated privileges,
- it changes rarely and on a different cadence than app infra,
- mixing it with per-env app state couples two very different blast radii.

What this repo assumes already exists per account:
- the account itself, reachable via an `assume_role_arn` (or CLI `profile`),
- a deploy role (e.g. `arn:aws:iam::<acct>:role/terraform-deployer`) that
  Terraform assumes,
- Bedrock model access **requested in the console** for the chosen region
  (this cannot be Terraformed).

## 2. Remote state bootstrap (this directory)

Terraform's S3 backend needs an S3 bucket + DynamoDB lock table to already
exist — so they can't be created by the same root that uses them. This config
creates them with a **local backend**, once per account:

```bash
cd infra/global
terraform init

# dev
terraform apply \
  -var environment=dev \
  -var assume_role_arn=arn:aws:iam::111111111111:role/terraform-deployer

# uat
terraform apply \
  -var environment=uat \
  -var assume_role_arn=arn:aws:iam::222222222222:role/terraform-deployer

# prod
terraform apply \
  -var environment=prod \
  -var assume_role_arn=arn:aws:iam::333333333333:role/terraform-deployer
```

It produces, per env:
- S3 bucket `ecom-chatbot-tfstate-<env>` (versioned, SSE-KMS, public access blocked, `prevent_destroy`),
- DynamoDB table `ecom-chatbot-tflock-<env>` (on-demand, `LockID` hash key).

Feed the outputs into the matching `envs/<env>/backend.hcl`.

> The local state file this bootstrap produces is small and stable; commit it to
> a secure store or re-import if lost. Some teams instead create these two
> resources by hand / CLI to avoid managing bootstrap state at all — either is fine.
