"""Bedrock Guardrails as a decoupled content filter.

This is deliberately separate from the chat-model call. We screen the user's
input text and the model's output text independently via the boto3
``bedrock-runtime`` ``apply_guardrail`` (ApplyGuardrail) API. Keeping it
decoupled means the same guardrail policy can be reused across surfaces and the
agent loop stays readable.

If no guardrail is configured (``BEDROCK_GUARDRAIL_ID`` unset) we log once and
pass everything through, so the demo runs end-to-end without a provisioned
guardrail. We also *fail open* on API errors (log + passthrough) so a guardrail
outage cannot take the chatbot down — tune this for your risk appetite.
"""

from __future__ import annotations

import logging

from .config import Settings, get_settings

log = logging.getLogger(__name__)


def _summarize_assessments(assessments) -> str:
    """Turn the (verbose) assessments payload into a short human reason."""
    if not assessments:
        return "guardrail intervened"
    triggered = []
    for a in assessments:
        if not isinstance(a, dict):
            continue
        for key in ("topicPolicy", "contentPolicy", "sensitiveInformationPolicy",
                    "wordPolicy"):
            if key in a:
                triggered.append(key)
    return "guardrail intervened: " + ", ".join(sorted(set(triggered)) or ["policy"])


class Guardrails:
    """Input/output content screening via Bedrock ApplyGuardrail."""

    def __init__(self, settings: Settings | None = None):
        s = settings or get_settings()
        self.guardrail_id = s.bedrock_guardrail_id
        self.version = s.bedrock_guardrail_version
        self.region = s.aws_region
        self.enabled = bool(self.guardrail_id)
        self._client = None
        if not self.enabled:
            log.info(
                "Guardrails disabled (BEDROCK_GUARDRAIL_ID unset) — passthrough mode."
            )

    def _ensure_client(self):
        if self._client is None:
            import boto3  # lazy: only needed when a guardrail is configured

            self._client = boto3.client("bedrock-runtime", region_name=self.region)
        return self._client

    def _apply(self, text: str, source: str) -> tuple[bool, str, str | None]:
        """Run one ApplyGuardrail check.

        Returns ``(ok, safe_text, reason)`` where:
          * ``ok``        – True if nothing was flagged.
          * ``safe_text`` – the text the caller should actually use (masked /
            blocked text when the guardrail intervened, otherwise unchanged).
          * ``reason``    – short description when ``ok`` is False, else None.
        """
        if not self.enabled or not text:
            return True, text, None

        try:
            client = self._ensure_client()
            resp = client.apply_guardrail(
                guardrailIdentifier=self.guardrail_id,
                guardrailVersion=self.version,
                source=source,  # "INPUT" or "OUTPUT"
                content=[{"text": {"text": text}}],
            )
        except Exception as exc:  # pragma: no cover - network/credential errors
            log.warning("apply_guardrail failed (%s); failing open.", exc)
            return True, text, None

        if resp.get("action") == "GUARDRAIL_INTERVENED":
            outputs = resp.get("outputs") or []
            masked = text
            if outputs and isinstance(outputs[0], dict):
                masked = outputs[0].get("text") or text
            reason = _summarize_assessments(resp.get("assessments"))
            log.info("Guardrail intervened on %s: %s", source, reason)
            return False, masked, reason

        return True, text, None

    def check_input(self, text: str) -> tuple[bool, str, str | None]:
        """Screen user-supplied text before the model sees it."""
        return self._apply(text, "INPUT")

    def check_output(self, text: str) -> tuple[bool, str, str | None]:
        """Screen model output before it reaches the user."""
        return self._apply(text, "OUTPUT")
