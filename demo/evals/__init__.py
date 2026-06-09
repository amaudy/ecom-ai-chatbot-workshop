"""Golden eval suite for ecom-chatbot.

The runner (``python -m demo.evals.runner``) drives each golden case through the
real :class:`demo.agent.Agent` and scores three things per case:

  1. tool-call correctness   – did the model pick the right tool(s)?
  2. string assertions       – must_include / must_not_include checks.
  3. LLM-as-judge            – a second Bedrock call grades against a rubric.

A pass rate below ``EVAL_THRESHOLD`` (default 0.8) exits non-zero so CI can gate
on it. This is the regression net that catches "confidently wrong" answers —
e.g. offering an expired promotion or inventing a courier.
"""
