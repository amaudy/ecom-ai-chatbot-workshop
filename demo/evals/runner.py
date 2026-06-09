"""Golden eval runner.

Run with ``python -m evals.runner`` from the project root (``demo/``), where the
editable-installed ``demo`` package is importable and ``evals`` is a top-level
package. (The ``evals`` directory is a sibling of ``src/`` per the project tree,
so its import path is ``evals.runner``.)

Each golden case is driven through a fresh :class:`Agent` and scored on three
axes, then averaged:

    case_score = mean(tool_score, [string_score], [judge_score])

``string_score`` is included only when the case has string assertions, and
``judge_score`` only when it has a ``judge_rubric``. The overall pass rate is the
mean of all case scores; if it is below ``EVAL_THRESHOLD`` (default 0.8) the
process exits non-zero so CI gates on it.

Requires real AWS credentials and Bedrock model access (it makes live model
calls, including a second call per case for the LLM-as-judge).
"""

from __future__ import annotations

import json
import os
import re
import statistics
import sys
from pathlib import Path

import yaml

from demo.agent import Agent
from demo.bedrock import BedrockClient
from demo.config import get_settings

GOLDEN_PATH = Path(__file__).with_name("golden.yaml")

JUDGE_SYSTEM = (
    "You are a strict QA judge for a Thai e-commerce customer-service chatbot. "
    "The bot MUST only state facts that came from a tool (prices, stock, order "
    "status, couriers, promotions) and must NEVER invent them. Expired promotions "
    "must never be offered as usable. Judge the assistant's answer ONLY against the "
    "provided rubric. Respond with a single JSON object and nothing else: "
    '{"score": <float 0..1>, "pass": <true|false>, "reason": "<short>"}.'
)


def load_cases() -> list[dict]:
    with open(GOLDEN_PATH, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data["cases"]


def score_tools(expected: list[str], actual: list[str]) -> float:
    """Jaccard overlap between expected and actual tool names.

    Empty-expected + empty-actual is a perfect score (the model correctly used
    no tools). Empty-expected but tools were called scores 0.
    """
    exp, act = set(expected or []), set(actual or [])
    if not exp and not act:
        return 1.0
    union = exp | act
    if not union:
        return 1.0
    return len(exp & act) / len(union)


def score_strings(assertions: dict, text: str) -> float | None:
    """Fraction of must_include/must_not_include checks satisfied.

    Returns None when the case declares no string assertions, so the caller can
    drop it from the average instead of scoring a non-existent check.
    """
    includes = (assertions or {}).get("must_include", [])
    excludes = (assertions or {}).get("must_not_include", [])
    total = len(includes) + len(excludes)
    if total == 0:
        return None
    satisfied = sum(1 for s in includes if s in text)
    satisfied += sum(1 for s in excludes if s not in text)
    return satisfied / total


def _extract_json(text: str) -> dict | None:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


def judge(client: BedrockClient, case: dict, answer: str) -> tuple[float | None, str]:
    """LLM-as-judge: a second Bedrock call grades the answer against the rubric."""
    rubric = case.get("judge_rubric")
    if not rubric:
        return None, "no rubric"

    user = (
        f"Customer question:\n{case['question']}\n\n"
        f"Assistant answer:\n{answer}\n\n"
        f"Rubric (what a correct answer must satisfy):\n{rubric}\n\n"
        "Return the JSON verdict now."
    )
    try:
        resp = client.invoke(
            messages=[{"role": "user", "content": user}],
            system=JUDGE_SYSTEM,
            max_tokens=512,
        )
    except Exception as exc:  # pragma: no cover - depends on Bedrock at runtime
        return 0.0, f"judge call failed: {exc}"

    text = "".join(
        getattr(b, "text", "") for b in resp.content if getattr(b, "type", None) == "text"
    )
    parsed = _extract_json(text)
    if not parsed:
        return 0.0, f"unparseable judge output: {text[:120]!r}"
    try:
        score = float(parsed.get("score", 0.0))
    except (TypeError, ValueError):
        score = 1.0 if parsed.get("pass") else 0.0
    return max(0.0, min(1.0, score)), str(parsed.get("reason", ""))


def run() -> int:
    threshold = float(os.environ.get("EVAL_THRESHOLD", "0.8"))
    cases = load_cases()
    judge_client = BedrockClient(get_settings())

    print(f"Running {len(cases)} golden cases (threshold={threshold:.2f})\n")

    case_scores: list[float] = []
    for case in cases:
        agent = Agent()  # fresh conversation per case
        result = agent.chat(case["question"])

        ts = score_tools(case.get("expected_tools", []), result.tool_calls)
        ss = score_strings(case.get("assertions", {}), result.text)
        js, jreason = judge(judge_client, case, result.text)

        subs = [ts]
        if ss is not None:
            subs.append(ss)
        if js is not None:
            subs.append(js)
        case_score = statistics.mean(subs)
        case_scores.append(case_score)

        status = "PASS" if case_score >= threshold else "FAIL"
        print(f"[{status}] {case['id']}  score={case_score:.2f}")
        print(f"        tools: expected={case.get('expected_tools', [])} "
              f"got={result.tool_calls} -> {ts:.2f}")
        if ss is not None:
            print(f"        strings -> {ss:.2f}")
        if js is not None:
            print(f"        judge   -> {js:.2f}  ({jreason})")
        print()

    pass_rate = statistics.mean(case_scores) if case_scores else 0.0
    passed = sum(1 for s in case_scores if s >= threshold)
    print("=" * 60)
    print(f"Cases passing threshold: {passed}/{len(case_scores)}")
    print(f"Mean score (pass rate):  {pass_rate:.3f}  (threshold {threshold:.2f})")

    if pass_rate < threshold:
        print("RESULT: FAILED — below threshold.")
        return 1
    print("RESULT: PASSED.")
    return 0


def main() -> int:
    return run()


if __name__ == "__main__":
    sys.exit(main())
