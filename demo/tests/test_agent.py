"""Agent-loop tests using the scripted fake Bedrock client (fully offline).

These verify the three things the workshop cares about most:
  1. Grounding — the agent feeds REAL tool data back into the conversation.
  2. Multi-tool selection — the loop handles several tool round-trips.
  3. Handoff — an unanswerable / human request raises a handoff event.
"""

from __future__ import annotations

from demo.agent import Agent


def test_grounded_answer_uses_real_tool_data(fakes):
    # Model asks for an order, then produces a final answer.
    client = fakes.client([
        fakes.response("tool_use", [
            fakes.tool_use("get_order_status", {"order_id": "TH-100001"}, id="t1"),
        ]),
        fakes.response("end_turn", [
            fakes.text("ออเดอร์ TH-100001 ของคุณกำลังจัดส่งโดย Kerry Express ค่ะ"),
        ]),
    ])
    agent = Agent(client=client)
    result = agent.chat("เช็คออเดอร์ TH-100001")

    assert "get_order_status" in result.tool_calls
    # Grounding: the executed tool returned the AUTHORITATIVE value, and that is
    # what the agent put back into the conversation — not a model guess.
    order_result = result.tool_results[0]["output"]
    assert order_result["found"] is True
    assert order_result["total_thb"] == 2590
    assert order_result["courier"] == "Kerry Express"


def test_multi_tool_selection(fakes):
    # Model calls product, then promo, then answers.
    client = fakes.client([
        fakes.response("tool_use", [
            fakes.tool_use("get_product_info", {"query": "หม้อทอด"}, id="t1"),
        ]),
        fakes.response("tool_use", [
            fakes.tool_use("get_promotion", {"product": "home"}, id="t2"),
        ]),
        fakes.response("end_turn", [
            fakes.text("หม้อทอดไร้น้ำมัน 5 ลิตร ราคา 1,990 บาทค่ะ"),
        ]),
    ])
    agent = Agent(client=client)
    result = agent.chat("อยากซื้อหม้อทอด มีโปรไหม")

    assert result.tool_calls == ["get_product_info", "get_promotion"]


def test_handoff_on_human_request(fakes):
    client = fakes.client([
        fakes.response("end_turn", [
            fakes.text("ได้ค่ะ เดี๋ยวส่งต่อให้เจ้าหน้าที่นะคะ"),
        ]),
    ])
    agent = Agent(client=client)
    result = agent.chat("ขอคุยกับพนักงานที่เป็นคนจริง ๆ")

    assert result.handoff is not None
    assert result.handoff.reason == "customer_requested_human"


def test_history_is_retained_across_turns(fakes):
    client = fakes.client([
        fakes.response("end_turn", [fakes.text("สวัสดีค่ะ")]),
        fakes.response("end_turn", [fakes.text("ยินดีค่ะ")]),
    ])
    agent = Agent(client=client)
    agent.chat("สวัสดี")
    agent.chat("ขอบคุณ")
    # 2 user + 2 assistant turns retained for multi-turn context.
    roles = [m["role"] for m in agent.messages]
    assert roles == ["user", "assistant", "user", "assistant"]
