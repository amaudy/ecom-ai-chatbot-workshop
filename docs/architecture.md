# Architecture Decision Record (ADR)

Decisions for the e-commerce AI chatbot platform. Each entry states the
**context**, the **decision**, and the **consequences** so a future engineer
understands not just *what* we chose but *why*.

The non-negotiable design center for all of them:

> **The LLM orchestrates and phrases; authoritative systems own the facts via
> tool calls.** Optimize for never being *confidently wrong*.

---

## ADR-001 — Model access via Amazon Bedrock (Claude), not raw API keys

**Context.** The team is committed to AWS and must keep customer data (orders, PII)
inside the AWS perimeter under PDPA. Engineers already use AWS + GitLab + Python.

**Decision.** Access Claude through **Amazon Bedrock** via IAM — no raw Anthropic API
keys anywhere. Default model: **`anthropic.claude-opus-4-8`** (Bedrock model IDs carry
the `anthropic.` prefix; some regions require a regional inference-profile prefix such
as `apac.anthropic.claude-opus-4-8`). Model access is request-gated in the Bedrock
console and is granted per account.

**Consequences.** Auth is IAM roles, not secrets to rotate. Inference stays in-region.
Per-environment access is controlled by per-account IAM. Trade-off: model availability
must be confirmed per region (we default to `ap-southeast-1`, closest to Thailand).

---

## ADR-002 — Use the official Anthropic Bedrock SDK (`AnthropicBedrockMantle`), not hand-rolled `boto3` InvokeModel

**Context.** The original tickets sketched a `boto3 bedrock-runtime` wrapper. Hand-building
the Bedrock InvokeModel JSON body (and parsing tool-use blocks out of it) is error-prone
and obscures the agent loop we're trying to *teach*.

**Decision.** Use the official Anthropic SDK's Bedrock client —
`from anthropic import AnthropicBedrockMantle` (the Messages-API Bedrock endpoint).
It exposes the same `client.messages.create(...)` surface as the first-party API, with
native tool-use, so the agent loop reads clearly and the same code works against the
first-party API if we ever need it.

**Consequences.** Cleaner, more teachable tool-calling code; less Bedrock-specific glue.
Dependency: `anthropic[bedrock]` (which still uses the boto3 credential chain underneath).
We keep raw `boto3` only where it's genuinely the right tool — see ADR-004 (guardrails).

---

## ADR-003 — Manual, explicit agent loop (not a black-box framework)

**Context.** This codebase is also a teaching artifact. The "aha" of the workshop is
*seeing* the loop: model decides → calls a tool → tool returns a fact → model phrases an
answer grounded in that fact.

**Decision.** Implement the agentic loop by hand: call the model, on `stop_reason ==
"tool_use"` append the assistant turn, execute each tool, return all `tool_result` blocks
in one user message, and loop until `end_turn`. Grounding is enforced in the system prompt
("only state prices/stock/status that came from a tool").

**Consequences.** Maximum clarity and control (logging, guardrails, handoff, and tracing
all hook cleanly into the loop). Slightly more code than a framework, which is the point.

---

## ADR-004 — Bedrock Guardrails applied via the decoupled `ApplyGuardrail` API

**Context.** PDPA requires PII filtering on both input and output, plus blocking off-topic /
denied content. We want guardrails independent of the model call so they're testable and
visible.

**Decision.** Provision an **Amazon Bedrock Guardrail** in Terraform (PII anonymize/block,
denied topics, content filters) and apply it from the app using **boto3 `bedrock-runtime`
`apply_guardrail`** — checking input text and output text as separate, explicit steps in
the loop. The guardrail ID/version flow from Terraform outputs into the app as
`BEDROCK_GUARDRAIL_ID` / `BEDROCK_GUARDRAIL_VERSION`. If unset, the app degrades to a
logged no-op so a clean clone still runs.

**Consequences.** Guardrails are a first-class, observable stage (not hidden inside the
model call), easy to unit-test and reason about. This is the one place we use raw boto3 by
design (ApplyGuardrail isn't part of the Messages surface).

---

## ADR-005 — Three mock authoritative tools (orders / products / promotions)

**Context.** One tool can't demonstrate real tool *selection*. The bot must choose the
right source per question and combine them ("is product Y in stock and on promo?").

**Decision.** Ship three mock tools over synthetic Thai data, each returning structured
data with explicit not-found behavior. Include a deliberately **expired** promotion so the
"confidently wrong" failure mode is testable — the bot must never offer it.

**Consequences.** Forces genuine tool selection and multi-step calls. Real vendor sources
slot in behind the same tool interface later; mock-vs-sandbox strategy per source is a
working-session decision.

---

## ADR-006 — Environments: account-per-env (dev / uat / prod) under AWS Organizations

**Context.** PDPA and blast-radius isolation argue for hard boundaries between
environments; the team wants a clear promotion path dev → test → uat → prod.

**Decision.** **One AWS account per environment** under AWS Organizations. Each env has its
own remote Terraform state (S3 + DynamoDB lock), its own Bedrock access, secrets, and
guardrail. `test` is a logical stage that runs inside CI (lint → test → eval) rather than a
standing account; `dev` / `uat` / `prod` are real accounts. Terraform is structured as
`infra/modules/*` consumed by `infra/envs/{dev,uat,prod}`.

**Consequences.** Strong isolation and least-privilege per account; no accidental
cross-env data access. Trade-off: more accounts to bootstrap (handled once via
Organizations / state bootstrap, documented in `infra/global/`).

---

## ADR-007 — Compute on ECS Fargate behind an ALB

**Context.** A 5-person team needs something pragmatic to operate — not a Kubernetes
platform, not a sprawl of Lambdas for a stateful-ish chat service.

**Decision.** **ECS Fargate** service behind an Application Load Balancer, with autoscaling,
CloudWatch logs, and a least-privilege task role (`bedrock:InvokeModel`,
`bedrock:ApplyGuardrail`, scoped Secrets/SSM reads). Lambda remains an option if traffic
turns bursty.

**Consequences.** Simple container deploys via GitLab CI; no cluster to manage. Task role is
the security boundary for Bedrock access in each account.

---

## ADR-008 — Evals as a CI merge gate (Python runner; promptfoo as the documented alternative)

**Context.** Quality regressions (a broken prompt, a bad tool def) must be caught before
merge, not in production. The plan named promptfoo / DeepEval.

**Decision.** A **golden dataset** (orders / products / promotions / off-topic / handoff,
including the expired-promo case) scored on three axes: tool-call correctness, string
assertions, and LLM-as-judge. The **default runner is Python** (`make eval`,
`python -m demo.evals.runner`) so the GitLab CI `eval` stage needs only Python + AWS creds
— no Node. A `promptfooconfig.yaml` is included as the documented node-based alternative.
The pipeline is `lint → test → eval`; the eval stage fails below a threshold.

**Consequences.** A deliberately broken prompt turns the pipeline red; reverting turns it
green — the workshop's second "aha." Eval needs AWS creds in CI (documented); offline unit
tests use fakes and need no AWS.

---

## ADR-009 — Observability: Datadog, two layers in one pane

**Context.** "Is it working?" has two distinct answers for an AI system, and conflating them
hides problems. We need both operational health and AI quality, correlated.

**Decision.** **Datadog** for everything: **APM + Logs** for the operational layer (latency,
cost, errors) and **LLM Observability** (`ddtrace.llmobs`) for the quality layer
(tool-call correctness, groundedness, containment), with LLM traces linked to the APM trace
of the same request. All Datadog usage is guarded so the app runs without DD keys
(`DD_LLMOBS_ENABLED=0` by default). The Datadog↔AWS integration is provisioned in Terraform
as a pure-IAM role (no Datadog provider creds required to plan/apply).

**Consequences.** One dashboard shows operational + quality together; a cost spike or a
bad-trace example is usually the first signal something's wrong. Instrumenting early means
real traces exist before the eval demo.

---

## ADR-010 — Config & secrets: Secrets Manager + SSM Parameter Store, per account

**Context.** Per-env config and secrets must be isolated and never committed.

**Decision.** Secrets (e.g. `DD_API_KEY`) in **Secrets Manager**; non-secret config (model
id, DD env/site) in **SSM Parameter Store**, both per account, injected into the ECS task.
Local dev uses a git-ignored `.env` (`.env.example` is the template). The env-var contract
is shared across the app, Terraform task definition, and CI.

**Consequences.** No secrets in the repo or images; consistent config names across app, IaC,
and CI. Rotation is a Secrets Manager concern, not a code change.

---

## Summary table

| # | Decision | Why it matters |
|---|----------|----------------|
| 001 | Bedrock + IAM, no API keys | Data stays in the AWS perimeter (PDPA) |
| 002 | `AnthropicBedrockMantle` SDK | Clean, teachable tool-use; portable to first-party API |
| 003 | Manual agent loop | Visibility + control; it's the lesson |
| 004 | Guardrails via `ApplyGuardrail` | PII/off-topic filtering as an observable, testable stage |
| 005 | 3 mock tools + expired promo | Forces real tool selection; tests "confidently wrong" |
| 006 | Account-per-env | Isolation + least privilege per environment |
| 007 | ECS Fargate + ALB | Pragmatic for a 5-person team |
| 008 | Eval CI gate (Python runner) | Catches quality regressions before merge |
| 009 | Datadog, two layers | Operational *and* quality, correlated in one pane |
| 010 | Secrets Manager + SSM | Isolated, uncommitted, per-account config |
