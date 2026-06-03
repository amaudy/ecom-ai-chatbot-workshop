"""Datadog LLM Observability — guarded so missing keys never crash the app.

Design goals:
  * If ``ddtrace`` is not installed, the decorators degrade to no-ops.
  * If ``DD_LLMOBS_ENABLED`` is 0 or keys are missing, nothing is sent and the
    app runs normally.
  * The agent code can decorate methods with ``@obs.agent``/``@obs.llm``/
    ``@obs.tool`` unconditionally and call ``obs.annotate_*`` freely; all of it
    is safe whether or not Datadog is configured.

This keeps observability "always wired, never required".
"""

from __future__ import annotations

import logging

from .config import Settings, get_settings

log = logging.getLogger(__name__)

# Whether LLMObs has been successfully enabled this process.
_ENABLED = False

try:
    from ddtrace.llmobs import LLMObs as _LLMObs
    from ddtrace.llmobs.decorators import agent as _dd_agent
    from ddtrace.llmobs.decorators import llm as _dd_llm
    from ddtrace.llmobs.decorators import tool as _dd_tool
    from ddtrace.llmobs.decorators import workflow as _dd_workflow

    _DD_AVAILABLE = True
except Exception:  # pragma: no cover - ddtrace not installed
    _LLMObs = None
    _dd_agent = _dd_llm = _dd_tool = _dd_workflow = None
    _DD_AVAILABLE = False


def _passthrough(*dargs, **dkwargs):
    """A decorator that supports both ``@dec`` and ``@dec(...)`` and does nothing."""
    if len(dargs) == 1 and callable(dargs[0]) and not dkwargs:
        return dargs[0]

    def _wrap(func):
        return func

    return _wrap


def _wrap_dd(dd_decorator):
    """Adapt a ddtrace decorator to support both bare and called forms."""

    def factory(*dargs, **dkwargs):
        if len(dargs) == 1 and callable(dargs[0]) and not dkwargs:
            return dd_decorator()(dargs[0])

        def _wrap(func):
            return dd_decorator(*dargs, **dkwargs)(func)

        return _wrap

    return factory


if _DD_AVAILABLE:
    agent = _wrap_dd(_dd_agent)
    workflow = _wrap_dd(_dd_workflow)
    tool = _wrap_dd(_dd_tool)
    llm = _wrap_dd(_dd_llm)
else:
    agent = workflow = tool = llm = _passthrough


def enable(settings: Settings | None = None) -> bool:
    """Enable Datadog LLM Observability if (and only if) it is fully configured.

    Returns True when enabled. Every failure path logs and returns False so the
    caller can carry on without Datadog.
    """
    global _ENABLED
    settings = settings or get_settings()

    if not settings.dd_llmobs_enabled:
        log.info("Datadog LLM Observability disabled (DD_LLMOBS_ENABLED=0).")
        return False
    if not _DD_AVAILABLE:
        log.warning("ddtrace is not installed; cannot enable LLM Observability.")
        return False
    if not settings.dd_api_key:
        log.warning("DD_LLMOBS_ENABLED=1 but DD_API_KEY is missing; skipping.")
        return False

    try:
        _LLMObs.enable(
            ml_app=settings.dd_llmobs_ml_app,
            api_key=settings.dd_api_key,
            site=settings.dd_site,
            service=settings.dd_service,
            env=settings.dd_env,
            agentless_enabled=True,
        )
        _ENABLED = True
        log.info(
            "Datadog LLM Observability enabled (ml_app=%s, site=%s).",
            settings.dd_llmobs_ml_app,
            settings.dd_site,
        )
        return True
    except Exception as exc:  # pragma: no cover - depends on ddtrace internals
        log.warning("Failed to enable LLM Observability: %s", exc)
        return False


def annotate_tool(name: str, input_data, output_data) -> None:
    """Annotate the current tool span with its input/output (best-effort)."""
    if not _ENABLED:
        return
    try:
        _LLMObs.annotate(
            input_data=input_data,
            output_data=output_data,
            tags={"tool": name},
        )
    except Exception:  # pragma: no cover - never let telemetry break the app
        pass


def annotate_llm_usage(resp) -> None:
    """Annotate the current llm span with token counts and a rough cost.

    Cost numbers are illustrative placeholders for the workshop — real rates
    depend on the model and region.
    """
    if not _ENABLED:
        return
    try:
        usage = getattr(resp, "usage", None)
        metrics = {}
        if usage is not None:
            input_tokens = getattr(usage, "input_tokens", None)
            output_tokens = getattr(usage, "output_tokens", None)
            if input_tokens is not None:
                metrics["input_tokens"] = input_tokens
            if output_tokens is not None:
                metrics["output_tokens"] = output_tokens
            if input_tokens is not None and output_tokens is not None:
                # Illustrative USD per-token figures only.
                metrics["estimated_cost_usd"] = round(
                    input_tokens * 5e-6 + output_tokens * 25e-6, 6
                )
        if metrics:
            _LLMObs.annotate(metrics=metrics)
    except Exception:  # pragma: no cover
        pass
