"""Centralised application settings.

Everything configurable lives in one immutable ``Settings`` dataclass loaded
from environment variables (optionally seeded from a local ``.env`` file). The
rest of the app never reads ``os.environ`` directly — it calls
:func:`get_settings`. This keeps the configuration surface obvious, testable,
and consistent with the documented env-var contract in ``.env.example``.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

try:
    # python-dotenv is convenient for local dev but optional at runtime:
    # in CI/production the variables are usually injected by the platform.
    from dotenv import load_dotenv

    load_dotenv()
except Exception:  # pragma: no cover - dotenv missing or unreadable .env
    pass


def _get_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    """Immutable snapshot of all configuration for one process."""

    aws_region: str
    aws_profile: str | None
    bedrock_model_id: str
    bedrock_guardrail_id: str | None
    bedrock_guardrail_version: str
    dd_api_key: str | None
    dd_site: str
    dd_llmobs_enabled: bool
    dd_llmobs_ml_app: str
    dd_service: str
    dd_env: str
    log_level: str


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Build (and cache) ``Settings`` from the current environment."""
    return Settings(
        aws_region=os.environ.get("AWS_REGION", "ap-southeast-1"),
        aws_profile=os.environ.get("AWS_PROFILE") or None,
        # Default Bedrock model id. NOTE: some regions require a regional
        # inference-profile prefix, e.g. "apac.anthropic.claude-opus-4-8".
        bedrock_model_id=os.environ.get("BEDROCK_MODEL_ID", "anthropic.claude-opus-4-8"),
        bedrock_guardrail_id=os.environ.get("BEDROCK_GUARDRAIL_ID") or None,
        bedrock_guardrail_version=os.environ.get("BEDROCK_GUARDRAIL_VERSION", "DRAFT"),
        dd_api_key=os.environ.get("DD_API_KEY") or None,
        dd_site=os.environ.get("DD_SITE", "datadoghq.com"),
        dd_llmobs_enabled=_get_bool("DD_LLMOBS_ENABLED", False),
        dd_llmobs_ml_app=os.environ.get("DD_LLMOBS_ML_APP", "ecom-chatbot"),
        dd_service=os.environ.get("DD_SERVICE", "ecom-chatbot"),
        dd_env=os.environ.get("DD_ENV", "dev"),
        log_level=os.environ.get("LOG_LEVEL", "INFO"),
    )
