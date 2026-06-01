# Demo Project — Ticket Backlog

**Project:** E-commerce AI chatbot — demo / vertical slice
**Goal:** A thin but *complete* slice of the real system that proves the core principle end to end — the LLM orchestrates and phrases, mock authoritative tools own the facts — running on the committed AWS + Datadog stack, with evals gating CI. Doubles as the workshop starter repo.

**Stack (fixed):** Python · AWS Bedrock (Claude via boto3) · mock tools · Bedrock Guardrails · promptfoo/DeepEval · GitLab CI · Datadog APM + LLM Observability.

**Scope assumptions (demo, not prod):**
- Mock data sources only — no real vendor APIs. Synthetic Thai data.
- Single environment (dev account). No uat/prod, no IaC beyond what's needed to run.
- Surface is a **CLI chat** first; a minimal web chat is a stretch ticket.
- Three tools is enough to force real tool *selection*: orders, products, promotions.

**Definition of done (whole demo):** a fresh clone, with AWS creds + Datadog keys, can hold a multi-turn chat that calls the right tool and grounds its answer; the eval suite runs in GitLab CI and blocks a merge when the prompt is broken; every conversation shows as a correlated trace in Datadog.

---

## Milestones

| Milestone | Tickets | Outcome |
|-----------|---------|---------|
| **M1 — Walking skeleton** | DEMO-1 → DEMO-5 | One tool, one grounded answer, runs on a clean clone |
| **M2 — Real agent** | DEMO-6 → DEMO-9 | Three tools, tool selection, guardrails, handoff |
| **M3 — Quality gate** | DEMO-10 → DEMO-12 | Golden evals + GitLab CI merge gate |
| **M4 — Observability** | DEMO-13 → DEMO-15 | Datadog APM + LLM Observability traces |
| **Stretch** | DEMO-16 → DEMO-17 | Web chat UI, RAG variant |

---

## M1 — Walking skeleton

### DEMO-1 · Repo scaffold & dev setup
**Type:** chore · **Priority:** P0 · **Est:** S
Bootstrap the repo so everyone clones one thing and it runs.
- [ ] `pyproject`/`requirements.txt`, `ruff` + `pytest` configured
- [ ] `.env.example` (AWS region, profile/SSO, Datadog keys) + README quickstart
- [ ] `make run` / `make test` entrypoints
- [ ] Pushed to GitLab with branch protection on `main`
**DoD:** a clean clone installs and runs a no-op `main` without errors.

### DEMO-2 · Bedrock client wrapper
**Type:** feature · **Priority:** P0 · **Est:** S · **Depends:** DEMO-1
Thin `boto3` `bedrock-runtime` wrapper for the Claude model.
- [ ] Single `invoke(messages, tools=...)` function, model id pinned in config
- [ ] Region + credential errors surface a clear message
- [ ] One smoke test that makes a real Bedrock call (skippable without creds)
**DoD:** `python -m demo.smoke` returns a model completion.

### DEMO-3 · Mock `get_order_status` tool + synthetic data
**Type:** feature · **Priority:** P0 · **Est:** S · **Depends:** DEMO-1
The first authoritative source.
- [ ] Synthetic Thai orders dataset (ids, items, prices, delivery state)
- [ ] `get_order_status(order_id)` returns structured data, raises on unknown id
- [ ] Fixtures cover happy path + not-found
**DoD:** tool returns correct record for a known id, error for unknown.

### DEMO-4 · Agent loop (single tool)
**Type:** feature · **Priority:** P0 · **Est:** M · **Depends:** DEMO-2, DEMO-3
Wire the loop: model decides → calls tool → model phrases answer from the result.
- [ ] Tool definition passed to Bedrock; tool_use handled and result returned to model
- [ ] Grounding rule in system prompt: only state facts that came from a tool
- [ ] "Where's my order #X?" produces an answer quoting the tool's data, not invented
**DoD:** a scripted conversation answers an order-status question grounded in the tool result.

### DEMO-5 · CLI chat surface
**Type:** feature · **Priority:** P1 · **Est:** S · **Depends:** DEMO-4
Minimal multi-turn REPL so the demo is interactive.
- [ ] Read-eval-print loop, maintains conversation history
- [ ] `/reset` and `/quit` commands
**DoD:** a human can hold a multi-turn order-status chat in the terminal.

---

## M2 — Real agent

### DEMO-6 · Mock `get_product_info` + `get_promotion` tools
**Type:** feature · **Priority:** P0 · **Est:** M · **Depends:** DEMO-3
Two more sources so the model must *choose* which to call.
- [ ] Synthetic products (name, stock, price) and active promotions (rules, expiry)
- [ ] Each tool returns structured data + not-found behavior
- [ ] An **expired** promotion in the dataset (sets up the "confidently wrong" eval)
**DoD:** both tools return correct records and handle misses.

### DEMO-7 · Multi-tool selection
**Type:** feature · **Priority:** P0 · **Est:** M · **Depends:** DEMO-4, DEMO-6
Agent picks the right tool(s) per question, including multi-step.
- [ ] Tool defs written so selection is reliable (clear names/descriptions)
- [ ] Handles "is product Y in stock and on promo?" (two tool calls)
- [ ] Never quotes a price/stock/promo not returned by a tool
**DoD:** a mixed question triggers the correct tool calls and a grounded answer.

### DEMO-8 · Bedrock Guardrails (PDPA + safety)
**Type:** feature · **Priority:** P1 · **Est:** M · **Depends:** DEMO-4
PII filtering and topic boundaries via Bedrock Guardrails.
- [ ] Guardrail config: PII masking in/out, denied off-topic topics
- [ ] Applied to both input and output paths
- [ ] Test: a message with a fake phone number is masked, not echoed
**DoD:** PII is filtered and an off-topic ask is safely refused.

### DEMO-9 · Human handoff path
**Type:** feature · **Priority:** P1 · **Est:** S · **Depends:** DEMO-4
Graceful escape when the bot can't or shouldn't answer.
- [ ] "I don't know" + handoff trigger when no tool can answer or low confidence
- [ ] Handoff emits a structured event (stub — logged, not a real channel)
**DoD:** an unanswerable question yields a handoff event instead of a guess.

---

## M3 — Quality gate

### DEMO-10 · Golden eval dataset
**Type:** feature · **Priority:** P0 · **Est:** M · **Depends:** DEMO-7
8–12 representative cases with expected behavior.
- [ ] Cases span orders, products, promotions, off-topic, handoff
- [ ] Each case encodes expected tool call(s) + assertion on the answer
- [ ] Includes the **expired-promo** case (bot must not offer it)
**DoD:** dataset committed and loadable by the eval runner.

### DEMO-11 · Eval runner (assertions + LLM-as-judge)
**Type:** feature · **Priority:** P0 · **Est:** M · **Depends:** DEMO-10
promptfoo or DeepEval running the golden set.
- [ ] Assertion checks (correct price/order returned) + LLM-judge for fuzzy answers
- [ ] Pass/fail summary with per-case detail
- [ ] Tool-call correctness scored, not just final text
**DoD:** `make eval` runs the suite and reports a score.

### DEMO-12 · GitLab CI eval gate
**Type:** feature · **Priority:** P0 · **Est:** S · **Depends:** DEMO-11
Make evals a merge blocker.
- [ ] `.gitlab-ci.yml`: lint → test → **eval** stages
- [ ] Eval stage fails the pipeline below a threshold
- [ ] Demo: break the prompt → pipeline goes red → revert → green
**DoD:** a deliberately broken prompt blocks the MR; a good one passes.

---

## M4 — Observability

### DEMO-13 · Datadog APM instrumentation
**Type:** feature · **Priority:** P0 · **Est:** S · **Depends:** DEMO-4
`ddtrace` on the app so requests are traced.
- [ ] Agent request, tool calls, and Bedrock call appear as spans
- [ ] Latency + errors visible in Datadog APM
**DoD:** a conversation shows an end-to-end APM trace.

### DEMO-14 · Datadog LLM Observability
**Type:** feature · **Priority:** P0 · **Est:** M · **Depends:** DEMO-13
LLM-layer traces correlated with APM.
- [ ] Each conversation logs: input, retrieved/tool context, tool calls, output, tokens, cost
- [ ] LLM trace links to the APM trace of the same request
- [ ] One online quality check configured (e.g. groundedness/PII)
**DoD:** a bad answer can be opened in Datadog and traced to its tool call.

### DEMO-15 · Cost & quality dashboard
**Type:** chore · **Priority:** P1 · **Est:** S · **Depends:** DEMO-14
One dashboard the team reads at a glance.
- [ ] Tokens + cost per conversation, p50/p95 latency, error rate
- [ ] Tool-call correctness / containment panel
**DoD:** a single Datadog dashboard shows operational + quality at once.

---

## Stretch

### DEMO-16 · Minimal web chat UI
**Type:** feature · **Priority:** P2 · **Est:** M · **Depends:** DEMO-7
A browser surface instead of CLI for a nicer demo.
- [ ] Single-page chat hitting the agent over a small API
- [ ] Streams responses, shows when a tool was called
**DoD:** the demo runs in a browser tab.

### DEMO-17 · RAG variant (spike)
**Type:** spike · **Priority:** P2 · **Est:** M · **Depends:** DEMO-6
Show retrieval where tool-calling isn't the right fit (e.g. policy/FAQ).
- [ ] Index a few synthetic policy docs (pgvector on RDS or OpenSearch Serverless)
- [ ] Agent retrieves + grounds an answer; compare against tool-calling
**DoD:** one FAQ-style question answered via retrieval, written up as a 1-pager.

---

## Suggested sequencing for 5 engineers

- **Pair on the critical path:** DEMO-1 → 2 → 4 is the spine; one pair drives it.
- **Parallelize tools:** DEMO-3 / DEMO-6 can be a second person while the loop is built.
- **Evals + CI** (DEMO-10–12) can start as soon as DEMO-4 lands — don't wait for all tools.
- **Datadog** (DEMO-13–15) slots in once the loop is stable; instrument early so traces exist for the eval demo.
- **Protect** DEMO-4, DEMO-11, DEMO-12 — they carry the workshop's two "aha" moments (grounded tool-calling, evals catching a break).
