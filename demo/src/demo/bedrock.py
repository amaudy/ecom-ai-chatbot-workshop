"""Thin wrapper around the official Anthropic SDK Bedrock client.

Why a wrapper at all? We want exactly one place that:
  * constructs the Bedrock client from :class:`Settings`,
  * exposes a single ``invoke()`` the agent loop can call, and
  * turns missing-credential / region / model-access errors into clear messages.

Why ``AnthropicBedrockMantle`` instead of raw boto3 ``InvokeModel``? The SDK
gives us typed message/content-block objects and native tool-use handling, so
the agent loop reads naturally (``block.type == "tool_use"`` etc.) instead of
hand-assembling and parsing Bedrock's raw JSON envelope.

NOTE on inference profiles: some regions/models require a regional
inference-profile prefix on the model id, e.g. ``apac.anthropic.claude-opus-4-8``
instead of ``anthropic.claude-opus-4-8``. Set ``BEDROCK_MODEL_ID`` accordingly,
and make sure model access is enabled in the Bedrock console for your account.
"""

from __future__ import annotations

import logging

from .config import Settings, get_settings
from .prompts import SYSTEM_PROMPT

log = logging.getLogger(__name__)


class BedrockClient:
    """Constructs and wraps an ``AnthropicBedrockMantle`` client."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        try:
            # Imported lazily so the package imports fine without the SDK
            # installed (e.g. for offline unit tests that inject a fake client).
            from anthropic import AnthropicBedrockMantle
        except ImportError as exc:  # pragma: no cover - depends on environment
            raise RuntimeError(
                "The 'anthropic[bedrock]' package is required to talk to Bedrock. "
                "Install dependencies with: pip install -e ."
            ) from exc

        # AnthropicBedrockMantle uses the standard boto3 credential chain
        # (env vars, AWS_PROFILE, instance role, etc.).
        self._client = AnthropicBedrockMantle(aws_region=self.settings.aws_region)
        log.debug(
            "BedrockClient ready (region=%s, model=%s)",
            self.settings.aws_region,
            self.settings.bedrock_model_id,
        )

    def invoke(self, messages, tools=None, system=None, max_tokens=2048):
        """One Bedrock ``messages.create`` call.

        Deliberately minimal: no ``temperature`` / ``top_p`` / ``top_k`` /
        ``thinking`` (unneeded on Opus 4.8 for a tool-calling chatbot) and no
        assistant prefills. The caller owns the full ``messages`` history.
        """
        kwargs = {
            "model": self.settings.bedrock_model_id,
            "max_tokens": max_tokens,
            "system": system or SYSTEM_PROMPT,
            "messages": messages,
        }
        if tools:
            kwargs["tools"] = tools
        try:
            return self._client.messages.create(**kwargs)
        except Exception as exc:  # pragma: no cover - network/credential errors
            raise RuntimeError(
                f"Bedrock invocation failed ({type(exc).__name__}): {exc}. "
                "Check AWS credentials, AWS_REGION, Bedrock model access, and "
                "BEDROCK_MODEL_ID (some regions need an inference-profile prefix, "
                "e.g. apac.anthropic.claude-opus-4-8)."
            ) from exc
