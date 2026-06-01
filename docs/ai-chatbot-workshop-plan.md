# AI Chatbot Workshop — One-Day Plan

**Project:** AI chat for e-commerce (orders, delivery, products, pricing, promotions → chatbot on official channel)
**Audience:** 5 software engineers (GitLab / AWS / Python background)
**Core principle:** The LLM orchestrates and phrases; authoritative systems own the facts via tool calls. Every block reinforces this. The worst failure for a bot quoting real prices and order status isn't clumsy wording — it's being *confidently wrong*.

**Cloud:** AWS, committed. The stack below is what the day teaches and what the architecture session designs against — no vendor debate on the day.

| Layer | Choice |
|-------|--------|
| **Model access** | Amazon Bedrock (Claude models via IAM, inside the AWS perimeter) |
| **Environments** | One AWS account per env (dev / uat / prod) under AWS Organizations |
| **Compute** | ECS Fargate (containers) — pragmatic for 5 people; Lambda if traffic is bursty |
| **Secrets / config** | AWS Secrets Manager + SSM Parameter Store, per account |
| **Guardrails** | Amazon Bedrock Guardrails — PII filtering (PDPA), off-topic + denied-topic blocking |
| **Retrieval (if RAG)** | pgvector on RDS, or OpenSearch Serverless, or Bedrock Knowledge Bases |
| **Operational observability** | Datadog APM + Logs + Metrics (one pane); AWS integration pulls CloudWatch metrics, X-Ray-style request traces via Datadog APM |
| **LLM trace / quality** | Datadog **LLM Observability** for conversation traces + online quality checks; promptfoo / DeepEval for the offline CI eval gate |
| **CI/CD + IaC** | GitLab CI/CD (existing) + Terraform or AWS CDK |

---

## Schedule (~09:00–16:00)

| Time | Block | Format | Owner |
|------|-------|--------|-------|
| 09:00–09:30 | **Frame the system** — agent loop, tool-calling vs RAG, the "confidently wrong" problem | Talk + one diagram | Facilitator |
| 09:30–11:00 | **Build a minimal tool-calling agent** (`get_order_status`) | Hands-on | Everyone |
| 11:00–11:45 | **Prompt & context engineering** + PDPA / human handoff | Talk + small exercise | Facilitator |
| 11:45–12:45 | **Lunch** | — | — |
| 12:45–14:00 | **Evals** — golden dataset, break the prompt, wire into GitLab CI | Hands-on | Everyone |
| 14:00–14:45 | **Tracing & observability** — read a real trace in Datadog LLM Observability | Demo + look-along | Facilitator |
| 14:45–15:45 | **Project architecture working session** — your real sources & environments | Whiteboard | Everyone |
| 15:45–16:00 | **Decisions & action items** | Capture | Facilitator |

**Buffers:** the architecture session can stretch or shrink, and tracing can be cut to a follow-up if any hands-on block runs long. Protect the **build** and **evals** blocks above all — those are the muscles the team doesn't have yet.

### Block notes

- **09:00 Frame** — Not LLM basics. The agent architecture for *this* project. End with the one diagram everyone references all day: user message → LLM decides → tool call → system returns fact → LLM phrases answer. 30 min max.
- **09:30 Build** — Everyone builds the same tiny agent: answers "where's my order?" via one mock `get_order_status` tool, using synthetic Thai order data. The bot quotes what the tool returned, never invents. Most important block of the day.
- **11:00 Prompt** — System prompt design, writing tool definitions the model calls reliably, grounding ("only state prices/stock that came from a tool"), graceful "I don't know," and human handoff. PDPA folded in via **Bedrock Guardrails**: PII filtering in and out, denied-topic blocking, what the bot must never echo back.
- **12:45 Evals** — Write a golden dataset, run it, deliberately break the prompt, watch evals catch the regression. Mix assertion checks (correct price?) with LLM-as-judge. Wire one run into a GitLab CI job so it's a merge gate, not a notebook.
- **14:00 Tracing** — Look at a real trace in **Datadog LLM Observability**: conversation + tool calls + tokens + cost + latency, all correlated with the APM trace of the underlying request. Two layers, one pane: **operational** (latency, cost, errors — APM + Logs) and **quality** (tool-call correctness, groundedness, containment — LLM Observability). The takeaway: a cost spike or a bad-trace example is usually the first signal something's wrong.
- **14:45 Architecture** — Real decisions on the whiteboard: which sources are tool-calls vs retrieval, mock/sandbox strategy per source, the dev→uat→prod AWS account layout under Organizations, IAM/Bedrock access per account, who owns what.

---

## Prepare beforehand

Ordered by *when* to do it. A couple of items have long lead times and will quietly sink the day if left late.

### ~1 week out (long lead — start now)

- [ ] **Vendor sandbox / API access** for any real source touched in the architecture session (order, delivery, pricing, promotion). Most likely item to slip.
- [ ] **Bedrock access** — enable the Claude model(s) in the dev account's region (model access is request-gated and can take time), confirm IAM roles/policies for attendees, and set a budget alarm. No raw API keys — access is via IAM into Bedrock.
- [ ] **Lock the remaining choices** so the day isn't spent bikeshedding: eval tool (promptfoo / DeepEval) and — if RAG is in scope — the retrieval store (pgvector on RDS vs OpenSearch Serverless vs Bedrock Knowledge Bases). The rest of the stack is fixed in the table above.

### ~2–3 days out (facilitator builds materials)

- [ ] **Starter repo** on GitLab: agent code stub (Bedrock via boto3/`bedrock-runtime`) for the build block, mock `get_order_status` returning synthetic Thai order data, `requirements.txt`/`pyproject`, working `.env.example` (AWS region + profile/role). Everyone clones one repo.
- [ ] **Synthetic dataset** — fake Thai orders/products/prices with enough variety that tool-calling has something to choose between.
- [ ] **Golden eval dataset** — 8–12 representative questions with expected behavior, plus the one deliberately-broken prompt that makes evals "catch" something live.
- [ ] **The one diagram** (user → LLM decides → tool → fact → phrased answer). One slide, reused all day.
- [ ] **GitLab CI snippet** ready to drop in for the eval-gate demo.
- [ ] **Datadog set up** — API/app keys provisioned, the AWS integration connected to the dev account, and the LLM Observability SDK (`ddtrace`) wired into the starter repo so a sample trace already shows in the dashboard before the day. The tracing block needs something real to look at even if earlier blocks ran short.

### Day before (verify, don't build)

- [ ] Run the entire starter repo end to end on a **clean clone** — AWS creds, Bedrock call, mocks, one agent call, one eval run, one trace landing in Datadog. If it works cold for you, it'll work for the room.
- [ ] Send attendees the **5-minute setup pre-req** (below).
- [ ] Book the room: whiteboard + power + reliable wifi. Confirm the lunch slot.

### Per-attendee (in the pre-req message)

- [ ] Laptop with Python env working
- [ ] Repo cloned and `pip install`'d
- [ ] **AWS credentials configured** (CLI profile/SSO) with Bedrock access in the dev account
- [ ] One confirmed test Bedrock call

That's the whole bar — everything else is provided.

---

> **Highest-leverage prep item:** the starter repo that runs on a clean clone. If it exists and works, the workshop is ~80% de-risked. If it doesn't, no agenda survives contact with 5 laptops at 09:30.
