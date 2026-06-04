"""Tool registry.

Exposes:
  * ``TOOLS``    – the list of Anthropic tool schemas passed to the model.
  * ``dispatch`` – name + input -> tool output, used by the agent loop.

The two are kept in lock-step on purpose: every schema in ``TOOLS`` has a
matching callable in ``_DISPATCH`` keyed by the same ``name``.
"""

from __future__ import annotations

from .orders import ORDER_TOOL_SCHEMA, get_order_status
from .products import PRODUCT_TOOL_SCHEMA, get_product_info
from .promotions import PROMOTION_TOOL_SCHEMA, get_promotion

# Order matters only cosmetically; the model picks by name/description.
TOOLS = [ORDER_TOOL_SCHEMA, PRODUCT_TOOL_SCHEMA, PROMOTION_TOOL_SCHEMA]

_DISPATCH = {
    "get_order_status": get_order_status,
    "get_product_info": get_product_info,
    "get_promotion": get_promotion,
}


def dispatch(name: str, tool_input: dict) -> tuple[dict, bool]:
    """Execute a tool by name with a dict of arguments.

    Returns ``(output, is_error)``. ``is_error`` is True only for *exceptional*
    failures — an unknown tool name or malformed arguments. A tool that simply
    found nothing returns a normal ``{"found": False, ...}`` result with
    ``is_error == False``: "not found" is a fact, not a failure.
    """
    fn = _DISPATCH.get(name)
    if fn is None:
        return {"error": f"Unknown tool: {name}"}, True
    if not isinstance(tool_input, dict):
        return {"error": "Tool input must be a JSON object."}, True
    try:
        return fn(**tool_input), False
    except TypeError as exc:
        # Wrong/missing argument names from the model.
        return {"error": f"Invalid arguments for {name}: {exc}"}, True
    except Exception as exc:  # noqa: BLE001 - surface any failure back to the model
        return {"error": f"{type(exc).__name__}: {exc}"}, True


__all__ = [
    "TOOLS",
    "dispatch",
    "get_order_status",
    "get_product_info",
    "get_promotion",
]
