# ecom-chatbot — AWS infrastructure (Terraform)

Infrastructure-as-Code for an e-commerce AI chatbot platform on AWS. The chatbot
calls **Anthropic Claude on Amazon Bedrock**, runs on **ECS Fargate** behind an
**ALB**, is wrapped by an **Amazon Bedrock Guardrail** (PDPA PII handling +
off-topic denial + content filters), and is observed with **Datadog**
(APM + Logs + LLM Observability).

```
infra/
├── README.md            <- you are here
├── versions.tf          <- reference copy of the version constraints
├── modules/
│   ├── networking/       small VPC (2 AZ public+private, NAT, IGW) + ALB/ECS SGs
│   ├── bedrock_guardrail/ Bedrock guardrail + published version (PDPA + off-topic)
│   ├── secrets/          Secrets Manager (DD_API_KEY, app secrets) + SSM config
│   ├── ecs_service/      ECS cluster/service, task def (+ optional DD sidecar),
│   │                     ALB + listeners, autoscaling, task/execution IAM
│   └── observability/    CloudWatch log groups + Datadog AWS-integration IAM role
├── envs/
│   ├── dev/  uat/  prod/  one Terraform root per env (own account, own state)
└── global/               account model notes + remote-state (S3+DynamoDB) bootstrap
```

## Account-per-environment model

`dev`, `uat`, `prod` are **three separate AWS accounts** under AWS Organizations.
Each `envs/<env>/` directory is an independent Terraform **root module** with its
**own remote state** and selects its account via the provider's `assume_role`
(or a named CLI `profile`). Nothing is shared at apply time across envs, so a
change in one account can never touch another.

The Organizations/Control Tower setup (account vending, OUs, SCPs, SSO,
cross-account deploy roles) is managed **outside this repo** — see `global/README.md`.

## One-time bootstrap

1. **Accounts + Bedrock model access** — ensure the env account exists with a
   `terraform-deployer` role, and **request model access in the console**
   (Bedrock → Model access → Anthropic Claude) for `ap-southeast-1`. Model
   access is request-gated and **cannot** be granted by Terraform.
2. **Remote state** — create the S3 bucket + DynamoDB lock table per account:
   ```bash
   cd infra/global && terraform init
   terraform apply -var environment=dev -var assume_role_arn=arn:aws:iam::111111111111:role/terraform-deployer
   ```
   (repeat for uat/prod). See `global/README.md`.

## Per-env apply flow

```bash
cd infra/envs/dev
cp terraform.tfvars.example terraform.tfvars   # fill in account id, DD keys
cp backend.hcl.example      backend.hcl        # fill in the bucket/table from global

terraform init -backend-config=backend.hcl
terraform plan
terraform apply
```

Promotion is `dev → uat → prod`, same commands in the sibling directory. uat/prod
differ only in account selection and sizing (see each `variables.tf`): prod runs
a larger task, higher autoscaling ceiling, NAT-per-AZ, ALB deletion protection,
and expects an ACM cert for HTTPS.

## Region

Default `ap-southeast-1` (Singapore) — the closest Bedrock region to Thailand.
**Confirm the chosen model is offered in this region** before applying; if not,
switch `region` (and request access there) or use a cross-region inference
profile (the task IAM already allows `bedrock:*` on the region's
`inference-profile/*`).

## How the guardrail id reaches the app

The app pins to a specific guardrail **id + version** so its safety behaviour
can't drift mid-deploy. The flow:

```
module.bedrock_guardrail
   ├─ guardrail_id      ─┐
   ├─ guardrail_version ─┤→ passed to module.ecs_service, injected into the
   └─ guardrail_arn  ────┘   task definition as plain env vars:
                              BEDROCK_GUARDRAIL_ID, BEDROCK_GUARDRAIL_VERSION
   guardrail_arn also scopes the task role's bedrock:ApplyGuardrail permission.
```

They are **also** exposed as root outputs (`bedrock_guardrail_id` /
`bedrock_guardrail_version`) for CI or cross-stack reference. The full app
env-var contract baked into the ECS task:

| Variable | Source |
|---|---|
| `AWS_REGION` | `var.region` |
| `BEDROCK_MODEL_ID` | `var.bedrock_model_id` (default `anthropic.claude-opus-4-8`) |
| `BEDROCK_GUARDRAIL_ID` | guardrail module output |
| `BEDROCK_GUARDRAIL_VERSION` | guardrail module output |
| `DD_SERVICE` | `ecom-chatbot` |
| `DD_ENV` | environment name |
| `DD_LLMOBS_ENABLED` | `true` |
| `DD_LLMOBS_ML_APP` | `ecom-chatbot` |
| `DD_SITE` | `var.dd_site` |
| `DD_API_KEY` | **Secrets Manager** (injected via the task `secrets` block, never plaintext) |

The same non-secret values are mirrored into **SSM Parameter Store**
(`/ecom-chatbot/<env>/config/*`) so non-ECS consumers (the GitLab pipeline,
Lambdas) read one source of truth.

## Datadog integration

- **App telemetry** (APM, Logs, LLM Observability) ships from the app's `ddtrace`
  library. Set `enable_datadog_agent = true` to run the Datadog **agent sidecar**
  in the ECS task; it reads `DD_API_KEY` from Secrets Manager. LLM Observability
  can also run agentless straight from the library.
- **AWS integration** (CloudWatch metrics, resource metadata) uses the pure-AWS
  IAM role in the `observability` module — Datadog assumes it with an external ID.
  Create the integration in the DD console to obtain `datadog_external_id`, set it
  in tfvars, apply, then point the DD console at the role ARN
  (`datadog_integration_role_arn` output).
- The **Datadog Terraform provider is optional** and is **not** required for this
  config to plan/apply. Provider-based registration and the Datadog Forwarder
  Lambda are documented (commented) in `modules/observability/main.tf`.

## CI/CD (GitLab)

The app image is built and pushed to ECR by **GitLab CI** (separate pipeline).
A Terraform stage then runs, per env, against the matching account:
`terraform init -backend-config=backend.hcl && terraform plan` on MRs, and a
manual `apply` job on the protected branch. Secrets (`DD_API_KEY`, role ARNs)
come from masked/protected GitLab CI variables, not the repo.

## Security notes

- **Least privilege**: the task role only gets `bedrock:InvokeModel[/WithResponseStream]`
  on the specific model ARNs, `bedrock:ApplyGuardrail` on the specific guardrail
  ARN, and `GetSecretValue` / `GetParameter*` on the specific secret/param ARNs.
- **No raw keys in code or state-by-design**: `DD_API_KEY` and app secrets live in
  Secrets Manager, seeded as placeholders and then ignored (`lifecycle`
  `ignore_changes`) so real values are rotated out-of-band.
- **Network**: tasks run in **private** subnets, reachable only from the ALB SG;
  egress to Bedrock/Secrets/ECR/Datadog goes via NAT.
- **State**: S3 bucket is versioned, SSE-KMS encrypted, public-access-blocked, with
  DynamoDB locking and `prevent_destroy`.
- Keep `terraform.tfvars` and `backend.hcl` **out of git** (only the `.example`
  files are committed).
