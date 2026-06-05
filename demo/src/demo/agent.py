"""The agent: a manual, pedagogical tool-calling loop.

This is the heart of the workshop. Rather than hide tool-calling behind a
framework, we implement the loop by hand so every step is visible:

    1. Guardrail the user's INPUT (PDPA/PII) before the model sees it.
    2. Append the user turn and call the model.
    3. If the model wants tools (``stop_reason == "tool_use"``):
         - persist the assistant's tool-call turn verbatim,
         - execute each requested tool against our *authoritative* mock data,
         - return ONE user message containing all the tool_result blocks,
         - loop back to step 2.
    4. When the model is done (``stop_reason == "end_turn"``), extract its text.
    5. Guardrail the OUTPUT before returning it to the user.
    6. Decide whether a human should take over (handoff).

The grounding guarantee lives in step 3: facts only ever enter the
conversation as tool_result content produced by the tools, never from the
model's imagination. The model orchestrates and phrases; the tools own the
facts.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field

from . import observability as obs
from .bedrock import BedrockClient
from .config import Settings, get_settings
from .guardrails import Guardrails
from .handoff import HandoffEvent, emit_handoff, should_handoff
from .prompts import SYSTEM_PROMPT
from .tools import TOOLS, dispatch

log = logging.getLogger(__name__)

# Safety net: cap how many tool round-trips one user turn may trigger, so a
# misbehaving model cannot loop forever.
MAX_TOOL_ITERATIONS = 6


@dataclass
class AgentResult:
    """Everything one ``chat()`` turn produced — text plus useful metadata."""

    text: str
    tool_calls: list[str] = field(default_factory=list)
    tool_results: list[dict] = field(default_factory=list)
    handoff: HandoffEvent | None = None
    guardrail_input_intervened: bool = False
    guardrail_output_intervened: bool = False
    guardrail_reason: str | None = None


class Agent:
    """Stateful multi-turn agent. One instance == one conversation."""

    def __init__(
        self,
        client: BedrockClient | None = None,
        settings: Settings | None = None,
        guardrails: Guardrails | None = None,
    ):
        self.settings = settings or get_settings()
        # Dependency injection: tests pass a fake client so the loop runs fully
        # offline. We only build a real BedrockClient when none is supplied.
        self.client = client or BedrockClient(self.settings)
        self.guardrails = guardrails or Guardrails(self.settings)
        self.messages: list[dict] = []

    def reset(self) -> None:
        """Forget the conversation history (start a fresh chat)."""
        self.messages = []

    @obs.agent(name="ecom-chatbot-agent")
    def chat(self, user_text: str) -> AgentResult:
        """Handle one user message end-to-end and return the assistant reply."""
        # --- 1) Guardrail the INPUT (PDPA / PII) -----------------------------
        in_ok, safe_user_text, in_reason = self.guardrails.check_input(user_text)
        if not in_ok:
            log.info("Input guardrail intervened: %s", in_reason)

        self.messages.append({"role": "user", "content": safe_user_text})

        tool_calls: list[str] = []
        tool_results: list[dict] = []
        final_text = ""

        # --- 2/3) The tool-calling loop --------------------------------------
        for _ in range(MAX_TOOL_ITERATIONS):
            resp = self._invoke_model()

            if resp.stop_reason == "tool_use":
                # Persist the assistant's tool-call turn EXACTLY as returned, so
                # the next request carries the matching tool_use blocks.
                self.messages.append({"role": "assistant", "content": resp.content})

                results_for_model = []
                for block in resp.content:
                    if getattr(block, "type", None) != "tool_use":
                        continue
                    tool_calls.append(block.name)

                    # Execute against authoritative mock data.
                    output, is_error = dispatch(block.name, block.input)
                    tool_results.append(
                        {
                            "tool": block.name,
                            "input": block.input,
                            "output": output,
                            "is_error": is_error,
                        }
                    )
                    obs.annotate_tool(block.name, block.input, output)

                    result_block = {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        # tool_result content is a string; the model reads the
                        # JSON we hand it and phrases an answer around it.
                        "content": json.dumps(output, ensure_ascii=False),
                    }
                    if is_error:
                        result_block["is_error"] = True
                    results_for_model.append(result_block)

                # All tool results go back in ONE user message, then we loop.
                self.messages.append({"role": "user", "content": results_for_model})
                continue

            # stop_reason == "end_turn" (or anything that isn't a tool call):
            # the model is done — gather its text and stop.
            final_text = "".join(
                getattr(b, "text", "")
                for b in resp.content
                if getattr(b, "type", None) == "text"
            )
            break
        else:
            # Loop exhausted without an end_turn.
            log.warning("Hit MAX_TOOL_ITERATIONS without a final answer.")
            final_text = "ขออภัยค่ะ ระบบใช้เวลาประมวลผลนานเกินไป กรุณาลองใหม่อีกครั้งนะคะ"

        # --- 5) Guardrail the OUTPUT -----------------------------------------
        out_ok, safe_text, out_reason = self.guardrails.check_output(final_text)
        if not out_ok:
            log.info("Output guardrail intervened: %s", out_reason)

        # Store the (sanitized) assistant turn so multi-turn context is kept.
        self.messages.append({"role": "assistant", "content": safe_text})

        # --- 6) Human handoff decision ---------------------------------------
        handoff = should_handoff(user_text, tool_results, safe_text)
        if handoff is not None:
            emit_handoff(handoff, log)

        return AgentResult(
            text=safe_text,
            tool_calls=tool_calls,
            tool_results=tool_results,
            handoff=handoff,
            guardrail_input_intervened=not in_ok,
            guardrail_output_intervened=not out_ok,
            guardrail_reason=in_reason or out_reason,
        )

    @obs.llm(model_name=get_settings().bedrock_model_id, model_provider="bedrock")
    def _invoke_model(self):
        """One model call with the full history, tools, and system prompt."""
        resp = self.client.invoke(
            messages=self.messages,
            tools=TOOLS,
            system=SYSTEM_PROMPT,
            max_tokens=2048,
        )
        obs.annotate_llm_usage(resp)
        return resp
