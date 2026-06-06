"""Shared pytest fixtures.

The key fixture is ``fakes``: a tiny scripted stand-in for the Bedrock client so
the agent loop can be exercised WITHOUT any AWS access. The fake mimics just
enough of the Anthropic SDK response surface that ``demo.agent.Agent`` needs:

  * ``response.stop_reason``   – "tool_use" or "end_turn"
  * ``response.content``       – a list of blocks
  * a text block               – ``.type == "text"``, ``.text``
  * a tool_use block           – ``.type == "tool_use"``, ``.name/.input/.id``

``FakeBedrockClient.invoke`` ignores the messages it is given and simply returns
the next scripted response, which is all we need to test selection + grounding.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest


class FakeTextBlock:
    type = "text"

    def __init__(self, text: str):
        self.text = text


class FakeToolUseBlock:
    type = "tool_use"

    def __init__(self, name: str, input: dict, id: str = "tu_1"):
        self.name = name
        self.input = input
        self.id = id


class FakeResponse:
    def __init__(self, stop_reason: str, content: list):
        self.stop_reason = stop_reason
        self.content = content


class FakeBedrockClient:
    """Returns scripted responses in order; records the calls it received."""

    def __init__(self, script: list):
        self.script = list(script)
        self.calls: list = []

    def invoke(self, messages, tools=None, system=None, max_tokens=2048):
        self.calls.append(messages)
        if not self.script:
            raise AssertionError("FakeBedrockClient ran out of scripted responses")
        return self.script.pop(0)


@pytest.fixture
def fakes():
    """Builders for scripting the fake Bedrock client in tests."""
    return SimpleNamespace(
        text=lambda t: FakeTextBlock(t),
        tool_use=lambda name, inp, id="tu_1": FakeToolUseBlock(name, inp, id),
        response=lambda stop_reason, content: FakeResponse(stop_reason, content),
        client=lambda script: FakeBedrockClient(script),
    )
