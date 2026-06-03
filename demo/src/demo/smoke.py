"""Smoke test: prove we can reach Bedrock and get one completion.

Run with ``python -m demo.smoke``. This makes ONE real Bedrock call and asks
the model to reply "OK". It requires working AWS credentials and Bedrock model
access; without them it prints a clear, friendly message and exits non-zero
instead of crashing.
"""

from __future__ import annotations

import logging
import sys

from .bedrock import BedrockClient
from .config import get_settings


def main() -> int:
    settings = get_settings()
    logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))

    print(
        f"Smoke test -> region={settings.aws_region} model={settings.bedrock_model_id}"
    )

    try:
        client = BedrockClient(settings)
    except Exception as exc:
        print(f"SKIP: could not construct Bedrock client: {exc}")
        return 1

    try:
        resp = client.invoke(
            messages=[{"role": "user", "content": "Reply with exactly: OK"}],
            max_tokens=16,
        )
    except Exception as exc:
        print(f"FAIL: Bedrock call failed: {exc}")
        print(
            "Hint: configure AWS credentials, AWS_REGION, enable model access in "
            "the Bedrock console, and check BEDROCK_MODEL_ID (some regions need an "
            "inference-profile prefix)."
        )
        return 1

    text = "".join(
        getattr(b, "text", "") for b in resp.content if getattr(b, "type", None) == "text"
    ).strip()
    print(f"Bedrock replied: {text!r}")
    if "OK" in text.upper():
        print("PASS: Bedrock is reachable and responding.")
        return 0
    print("WARN: got a reply but not the expected 'OK'. Bedrock is reachable though.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
