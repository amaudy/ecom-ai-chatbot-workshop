"""Human handoff: detect when a human should take over, and emit an event.

In a real deployment ``emit_handoff`` would push to a queue / ticketing system /
live-chat channel. Here it just logs a structured event so the demo stays
self-contained and the workshop can show *where* the integration point is.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field

# Keyword triggers. Kept small and explicit on purpose — a real system would
# likely combine these with sentiment/intent signals.
_HANDOFF_TH = ["พนักงาน", "เจ้าหน้าที่", "คุยกับคน", "คนจริง", "แอดมิน", "ติดต่อคน"]
_HANDOFF_EN = ["human", "real person", "talk to someone", "speak to someone",
               "representative", "live agent"]


@dataclass
class HandoffEvent:
    """A structured request to route the conversation to a human."""

    reason: str
    user_message: str
    context: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "event": "human_handoff",
            "reason": self.reason,
            "user_message": self.user_message,
            "context": self.context,
        }


def should_handoff(user_text: str, tool_results, assistant_text: str = "") -> HandoffEvent | None:
    """Decide whether to hand off to a human.

    Triggers:
      1. The customer explicitly asks for a human (keyword match).
      2. An order lookup came back not-found (likely needs a human to trace).

    Returns a :class:`HandoffEvent` or ``None``.
    """
    text = user_text or ""
    lowered = text.lower()
    if any(k in text for k in _HANDOFF_TH) or any(k in lowered for k in _HANDOFF_EN):
        return HandoffEvent(
            reason="customer_requested_human",
            user_message=text,
            context={"trigger": "keyword"},
        )

    for result in tool_results or []:
        if result.get("tool") == "get_order_status":
            output = result.get("output") or {}
            if output.get("found") is False:
                return HandoffEvent(
                    reason="order_not_found",
                    user_message=text,
                    context={"order_id": (result.get("input") or {}).get("order_id")},
                )

    return None


def emit_handoff(event: HandoffEvent, logger: logging.Logger | None = None) -> None:
    """Emit the handoff event. Here: a single structured log line."""
    logger = logger or logging.getLogger(__name__)
    logger.info("HANDOFF %s", json.dumps(event.to_dict(), ensure_ascii=False))
