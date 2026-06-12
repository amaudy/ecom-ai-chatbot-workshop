# Grounded AI Chatbot — Reference Implementation & Workshop

A complete, runnable reference for building a **production-shaped (but
demo-scoped) AI customer-support chatbot** on **Amazon Bedrock** — and the
one-day workshop that teaches it. The worked example is a **Thai e-commerce
assistant** that answers questions about order status, delivery, products,
pricing, and promotions over a chat channel.

It exists to demonstrate one idea well:

> **The LLM orchestrates and phrases; authoritative systems own the facts via
> tool calls.** The worst failure for a bot quoting real prices and order status
> isn't clumsy wording — it's being **confidently wrong**. Every part of this
> repo is built to prevent that.

You can read it as a reference architecture, run the chatbot end-to-end on a
clean clone, deploy the infrastructure with Terraform, or teach the included
slide deck.

> ⚠️ **Educational reference, not a production system.** It runs on **synthetic
> data** and mock tools — there are no real customers, orders, or PII. Cost
> figures in the code are illustrative. Review and harden before adapting any of
> it for real workloads. See [Disclaimer](#disclaimer--data) below.

## Stack

**Amazon Bedrock** (Claude `anthropic.claude-opus-4-8` via the Anthropic SDK's
Bedrock client) · per-environment AWS accounts under Organizations · **ECS
Fargate** · **Secrets Manager + SSM** · **Bedrock Guardrails** (PDPA/PII) ·
**Datadog** (APM + LLM Observability) · **promptfoo / a Python eval runner** ·
**GitLab CI + Terraform**.

The reasoning behind each choice is recorded in
[`docs/architecture.md`](docs/architecture.md) (an Architecture Decision Record).

---

## What's in this repo

| Path | What it is |
|------|------------|
| [`docs/`](docs/) | The planning trail: the original brief, the one-day [workshop plan](docs/ai-chatbot-workshop-plan.md), the [demo ticket backlog](docs/demo-project-tickets.md), and the [Architecture Decision Record](docs/architecture.md). |
| [`demo/`](demo/) | The **demo project** — a thin but complete vertical slice that proves the core principle end-to-end. CLI chatbot, 3 mock tools (orders / products / promotions) over synthetic Thai data, Bedrock Guardrails, human handoff, a golden eval suite + GitLab CI gate, and Datadog instrumentation. Doubles as the **workshop starter repo**. |
| [`infra/`](infra/) | **Terraform IaC** — Bedrock Guardrails, ECS Fargate + ALB, Secrets Manager + SSM, networking, Datadog integration, wired per environment (`dev` / `uat` / `prod`) on an account-per-env model. |
| [`slides/`](slides/) | The **workshop deck** — a Marp Markdown presentation (custom theme) covering the agent loop, architecture, environments, evals, observability, and the prep checklist, plus the reusable "one diagram." |

## The throughline

```
docs/context.md            poses the problem (the original brief)
   →  docs/ai-chatbot-workshop-plan.md   teaches the answer (one-day agenda)
   →  docs/demo-project-tickets.md       breaks it into buildable tickets
   →  demo/    the buildable answer (runs on a clean clone)  ─┐
   →  infra/   how it ships to dev → uat → prod               ├─ the workshop
   →  slides/  how it's taught                                ─┘
```

## Prerequisites

You don't need all of these to explore the repo — pick what you want to run:

- **Read the code / slides:** nothing (the slides render with [Marp](https://marp.app); Node optional).
- **Run the offline tests:** Python **3.10+**. No AWS needed.
- **Run the chatbot / evals:** an **AWS account with Amazon Bedrock model access** enabled for Claude in your region (default `ap-southeast-1`), and AWS credentials configured locally (CLI profile / SSO).
- **Deploy the infrastructure:** Terraform **>= 1.5** and permissions in the target account(s).
- **Observability (optional):** a Datadog account + API key. Everything degrades to a no-op without it.

## Quick start

**Run the demo chatbot** (needs AWS credentials with Bedrock access — see
[`demo/README.md`](demo/README.md)):

```bash
cd demo
python -m venv .venv && source .venv/bin/activate
pip install -e .
cp .env.example .env          # fill in AWS_REGION etc.
make test                     # offline unit tests (no AWS needed) — start here
make smoke                    # one real Bedrock call
make chat                     # interactive chat
make eval                     # run the golden eval suite
```

**Provision infrastructure** (per environment — see [`infra/README.md`](infra/README.md)):

```bash
cd infra/envs/dev
terraform init -backend-config=backend.hcl
terraform plan
```

**Render the slides** (see [`slides/README.md`](slides/README.md)):

```bash
npx @marp-cli/marp-cli slides/workshop.md --theme-set slides/theme.css -o workshop.html   # or --pdf
```

## Two layers of "is it working?"

The platform deliberately separates **operational** health from **AI quality** —
the same split you watch in one Datadog pane:

| Layer | Question | Signal |
|-------|----------|--------|
| **Operational** | Is the service up and affordable? | latency, cost, error rate (APM + Logs) |
| **Quality** | Is the bot *right*? | tool-call correctness, groundedness, containment (LLM Observability), eval pass-rate gating CI |

## Highest-leverage idea

A starter repo that runs end-to-end on a **clean clone** de-risks the whole effort.
That's the [`demo/`](demo/) project: clone → install → one Bedrock call → one grounded
answer → one eval run → one trace in Datadog.

---

## Disclaimer & data

- **Educational / illustrative.** This is reference and teaching material, not a
  supported product. No warranty; use at your own risk.
- **Synthetic data only.** All orders, products, promotions, names, and addresses
  under `demo/src/demo/data/` are fabricated for the demo. There is **no real
  personal data (PDPA-safe)**. Don't add real customer data to this repo.
- **Cost numbers are illustrative.** Any USD figures in the code/slides are rough
  placeholders — confirm real Bedrock / Datadog / AWS pricing for your account
  and region before relying on them.
- **Running this incurs cloud cost.** `make smoke`, `make chat`, `make eval`, and
  `terraform apply` call paid AWS/Bedrock (and optionally Datadog) services.
- **Trademarks belong to their owners.** Amazon Web Services, Bedrock, Claude /
  Anthropic, Datadog, GitLab, Terraform, and any courier or brand names used in
  the synthetic data are trademarks of their respective owners. This project is
  **not affiliated with or endorsed by** any of them.

## Security

- **No secrets in the repo.** `.env`, `*.tfvars`, `*.tfstate`, and backend configs
  are git-ignored; `.env.example` and `*.example` are the templates. Configure
  real values locally or via Secrets Manager / SSM — never commit them.
- **No real PII** is included (see above).
- Found a sensitive issue? Open an issue *without* sensitive details and ask for a
  private channel, rather than posting specifics publicly.

## License

Released under the **MIT License** — see [`LICENSE`](LICENSE). If you prefer a
different license (e.g. Apache-2.0 for an explicit patent grant), swap the
`LICENSE` file before publishing.
