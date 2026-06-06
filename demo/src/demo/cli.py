"""Multi-turn CLI chat REPL.

Run with ``python -m demo.cli`` (or the ``ecom-chatbot`` console script). This
is the human-facing surface of the demo: it wires settings, observability, and
the :class:`Agent` together, then loops on stdin.

Commands: ``/help``, ``/reset``, ``/quit`` (also ``/exit``).
"""

from __future__ import annotations

import logging
import sys

from . import observability as obs
from .agent import Agent
from .config import get_settings

BANNER = (
    "=== ecom-chatbot — ผู้ช่วยร้านค้าออนไลน์ (Thai e-commerce assistant) ===\n"
    "พิมพ์คำถามเกี่ยวกับคำสั่งซื้อ สินค้า หรือโปรโมชันได้เลย\n"
    "คำสั่ง: /help  /reset  /quit\n"
)

HELP = (
    "คำสั่งที่ใช้ได้:\n"
    "  /help   แสดงความช่วยเหลือนี้\n"
    "  /reset  เริ่มบทสนทนาใหม่ (ล้างประวัติ)\n"
    "  /quit   ออกจากโปรแกรม (หรือ /exit)\n"
    "\nลองถามดู เช่น:\n"
    "  - เช็คสถานะออเดอร์ TH-100001\n"
    "  - หูฟังไร้สาย Pro ราคาเท่าไหร่\n"
    "  - ตอนนี้มีโค้ดส่วนลดอะไรใช้ได้บ้าง\n"
)


def _setup_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def main() -> int:
    settings = get_settings()
    _setup_logging(settings.log_level)
    obs.enable(settings)  # no-op unless DD is fully configured

    print(BANNER)

    try:
        agent = Agent(settings=settings)
    except Exception as exc:  # pragma: no cover - depends on creds/deps
        print(f"ไม่สามารถเริ่มต้นระบบได้: {exc}")
        print("ตรวจสอบว่าได้ติดตั้ง dependencies และตั้งค่า AWS credentials แล้ว")
        return 1

    while True:
        try:
            line = input("คุณ > ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not line:
            continue
        if line in ("/quit", "/exit"):
            break
        if line == "/reset":
            agent.reset()
            print("(ล้างประวัติการสนทนาแล้ว)")
            continue
        if line == "/help":
            print(HELP)
            continue

        try:
            result = agent.chat(line)
        except Exception as exc:  # pragma: no cover - depends on Bedrock at runtime
            print(f"ขออภัยค่ะ เกิดข้อผิดพลาด: {exc}")
            continue

        print(f"บอท > {result.text}")
        # Make tool selection visible — a key teaching point of the demo.
        if result.tool_calls:
            print(f"      [tools: {', '.join(result.tool_calls)}]")
        if result.handoff is not None:
            print(f"      [handoff -> {result.handoff.reason}]")
        if result.guardrail_input_intervened or result.guardrail_output_intervened:
            print(f"      [guardrail: {result.guardrail_reason}]")

    print("ขอบคุณที่ใช้บริการค่ะ 👋")
    return 0


if __name__ == "__main__":
    sys.exit(main())
