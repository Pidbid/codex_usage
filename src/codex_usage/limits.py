"""Strict Codex usage response parsing helpers."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Mapping, Optional


PRIMARY_WINDOW_SECONDS = 18_000
SECONDARY_WINDOW_SECONDS = 604_800


def extract_usage_limits(payload: Mapping[str, Any]) -> Dict[str, Any]:
    """Extract CodexBar-compatible usage limit fields from a usage response.

    The parser intentionally follows the concrete ChatGPT usage schema used by
    CodexBar: ``rate_limit.primary_window`` is the 5-hour window and
    ``rate_limit.secondary_window`` is the weekly window.
    """

    if not isinstance(payload, Mapping):
        raise TypeError("payload must be a mapping")

    rate_limit = _mapping_or_empty(payload.get("rate_limit"))
    primary = _window_summary(rate_limit.get("primary_window"), PRIMARY_WINDOW_SECONDS)
    secondary = _window_summary(
        rate_limit.get("secondary_window"),
        SECONDARY_WINDOW_SECONDS,
    )
    credits = _mapping_or_empty(payload.get("credits"))

    return {
        "plan_type": _optional_string(payload.get("plan_type")),
        "five_hour_limit": primary,
        "weekly_limit": secondary,
        "weekly_reset_date": secondary.get("reset_at_iso") if secondary else None,
        "credits_balance": _optional_float(credits.get("balance")),
    }


def _window_summary(value: Any, expected_seconds: int) -> Optional[Dict[str, Any]]:
    window = _mapping_or_none(value)
    if window is None:
        return None

    limit_window_seconds = _optional_int(window.get("limit_window_seconds"))
    if limit_window_seconds != expected_seconds:
        return None

    reset_at = _optional_int(window.get("reset_at"))
    return {
        "used_percent": _optional_int(window.get("used_percent")),
        "limit_window_seconds": limit_window_seconds,
        "reset_at": reset_at,
        "reset_at_iso": _timestamp_to_iso(reset_at),
    }


def _mapping_or_empty(value: Any) -> Mapping[str, Any]:
    mapping = _mapping_or_none(value)
    return mapping if mapping is not None else {}


def _mapping_or_none(value: Any) -> Optional[Mapping[str, Any]]:
    return value if isinstance(value, Mapping) else None


def _optional_string(value: Any) -> Optional[str]:
    return value if isinstance(value, str) else None


def _optional_int(value: Any) -> Optional[int]:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return None
    return None


def _optional_float(value: Any) -> Optional[float]:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return None
    return None


def _timestamp_to_iso(value: Optional[int]) -> Optional[str]:
    if value is None:
        return None
    return datetime.fromtimestamp(value, tz=timezone.utc).isoformat().replace(
        "+00:00",
        "Z",
    )
