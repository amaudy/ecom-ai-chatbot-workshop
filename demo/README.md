# ecom-chatbot

A thin-but-complete vertical slice of an **e-commerce AI chatbot for the Thai
market**, built as a production-grade reference and workshop starter.

> **Core principle:** the LLM *orchestrates and phrases*; mock authoritative
> tools *own the facts*. The bot never invents prices, stock, order status, or
> promotions — it only states what a tool returned. The worst failure is being
> **confidently wrong**.

Surface: a multi-turn **CLI chat**. Three mock tools (orders, products,
promotions) force real tool selection. Includes Bedrock Guardrails (PDPA/PII),
human handoff, a golden eval suite with a Python runner + GitLab CI gate, and
Datadog APM / LLM Observability instrumentation.

---

## Quickstart

From a clean clone:

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. Install the package (+ dev tools) in editable mode
pip install -e ".[dev]"            # or: make install

# 3. Configure
cp .env.example .env               # then edit .env
#   - set AWS_REGION and your AWS credentials (aws configure / SSO / AWS_PROFILE)
#   - enable model access for BEDROCK_MODEL_ID in the Bedrock console

# 4. Verify Bedrock access (one real completion)
make smoke

# 5. Chat
make chat

# 6. Run the golden eval gate
make eval
```

Offline (no AWS) you can still run the full unit-test suite:

```bash
make test
make lint
```

---

## Why `AnthropicBedrockMantle` instead of raw boto3?

The chat calls go through the **official Anthropic SDK's Bedrock client**
(`AnthropicBedrockMantle`), not raw `boto3` `InvokeModel`. The SDK returns
typed message / content-block objects and handles tool-use natively, so the
agent loop reads as plain intent:

```python
if resp.stop_reason == "tool_use":
    for block in resp.content:
        if block.type == "tool_use":
            output = run(block.name, block.input)   # execute the tool
            ...
```

Guardrails are the one place we *do* use boto3 directly — the
`bedrock-runtime` `apply_guardrail` (ApplyGuardrail) API is a separate,
decoupled content filter applied to input and output text independently.

---

## Architecture

```
user ──> CLI ──> Agent ──┬─ Guardrails.check_input   (boto3 ApplyGuardrail)
                         │
                         ├─ manual tool-calling loop:
                         │     BedrockClient.invoke  (AnthropicBedrockMantle)
                         │         │
                         │         └─ stop_reason == "tool_use"
                         │                ├─ get_order_status   ┐
                         │                ├─ get_product_info   ├─ authoritative
                         │                └─ get_promotion      ┘   mock data
                         │
                         ├─ Guardrails.check_output  (boto3 ApplyGuardrail)
                         └─ should_handoff -> HandoffEvent

(observability spans wrap agent / llm / tool throughout — Datadog LLM Obs)
```

The grounding guarantee lives in the loop: **facts only enter the conversation
as `tool_result` content produced by the tools**, never from the model's
memory. The model is responsible for tool *selection* and natural-language
*phrasing* only.

---

## Project layout

```
demo/
├── pyproject.toml          # src-layout package "demo"; ruff + pytest; console script
├── Makefile                # install / run / chat / smoke / eval / test / lint / fmt
├── .env.example            # every env var, documented
├── .gitlab-ci.yml          # lint -> test -> eval (eval gate)
├── src/demo/
│   ├── config.py           # Settings dataclass from env (python-dotenv)
│   ├── prompts.py          # SYSTEM_PROMPT — the grounding contract
│   ├── bedrock.py          # BedrockClient wrapper (AnthropicBedrockMantle)
│   ├── agent.py            # the manual tool-calling loop (start here)
│   ├── cli.py              # REPL: /help /reset /quit
│   ├── smoke.py            # one real Bedrock completion
│   ├── guardrails.py       # decoupled ApplyGuardrail filter (PDPA/PII)
│   ├── handoff.py          # human handoff trigger + structured event
│   ├── observability.py    # Datadog LLM Obs, guarded / no-op fallback
│   ├── data/*.json         # synthetic Thai orders / products / promotions
│   └── tools/              # orders, products, promotions (+ schemas + dispatch)
├── evals/
│   ├── golden.yaml         # 12 golden cases (incl. expired-promo, hallucination)
│   ├── runner.py           # python -m evals.runner — scores + CI gate
│   └── promptfooconfig.yaml# node-based alternative (Python runner is CI default)
└── tests/                  # offline tests (fake Bedrock client)
```

### Each module, briefly

| Module | Responsibility |
|---|---|
| `config.py` | One immutable `Settings` loaded from env; `get_settings()`. |
| `prompts.py` | `SYSTEM_PROMPT` with strict grounding, Thai persona, PDPA, handoff. |
| `bedrock.py` | Build + wrap `AnthropicBedrockMantle`; single `invoke()`. |
| `agent.py` | The manual, pedagogical tool loop; guardrails + handoff + spans. |
| `cli.py` | Interactive REPL; shows which tools were called. |
| `smoke.py` | Minimal "is Bedrock reachable?" check. |
| `guardrails.py` | `check_input` / `check_output` via ApplyGuardrail; no-op if unset. |
| `handoff.py` | `should_handoff(...)` + `HandoffEvent`. |
| `observability.py` | Datadog LLM Obs enable + safe annotate; no-op without keys. |
| `tools/*` | The authoritative fact sources + Anthropic tool schemas. |

---

## Configuration

All configuration is environment-driven (see `.env.example`). Key vars:

| Variable | Default | Purpose |
|---|---|---|
| `AWS_REGION` | `ap-southeast-1` | Bedrock region. |
| `AWS_PROFILE` | (unset) | Optional named AWS profile. |
| `BEDROCK_MODEL_ID` | `anthropic.claude-opus-4-8` | Model id (see inference-profile note). |
| `BEDROCK_GUARDRAIL_ID` | (unset) | Enables guardrails; no-op when unset. |
| `BEDROCK_GUARDRAIL_VERSION` | `DRAFT` | Guardrail version. |
| `DD_LLMOBS_ENABLED` | `0` | Turn on Datadog LLM Observability. |
| `DD_API_KEY` | (unset) | Datadog API key (required if enabled). |
| `EVAL_THRESHOLD` | `0.8` | Min mean pass rate for the eval gate. |

---

## The eval gate

`make eval` (`python -m evals.runner`) drives all 12 golden cases through the
**real** agent and scores each on three axes: tool-call correctness, string
assertions (`must_include` / `must_not_include`), and an LLM-as-judge call
against a rubric. The mean pass rate must clear `EVAL_THRESHOLD` or the process
exits non-zero — that is the CI gate.

Headline cases:
- **`expired_promo`** — the bot must say `SONGKRAN2026` is expired and must not
  offer its 15% discount.
- **`hallucination_courier`** — order `TH-100003` has no courier yet; the bot
  must not invent one.

**Workshop demo:** weaken the grounding rules in `prompts.py`, push, and watch
the eval stage go **red**; revert and it goes **green**.

---

## Troubleshooting

- **`AccessDeniedException` / model access** — enable access to the model in the
  Bedrock console (per-region), and confirm your credentials can call Bedrock.
- **`ValidationException` about the model id** — your region may require a
  regional **inference-profile prefix**, e.g.
  `BEDROCK_MODEL_ID=apac.anthropic.claude-opus-4-8`.
- **`make smoke` fails** — start here; it isolates auth/region/model-access from
  the rest of the app and prints a hint.
- **No Datadog data** — set `DD_LLMOBS_ENABLED=1` *and* `DD_API_KEY`; otherwise
  observability degrades silently to no-ops by design.
- **`make eval` / `make chat` need AWS**; `make test` / `make lint` do not.
