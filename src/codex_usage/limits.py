"""Codex usage response parsing helpers."""

from __future__ import annotations

from datetime import datetime, timezone
from math import isfinite
from typing import Any, Dict, Mapping, Optional, Union


PRIMARY_WINDOW_SECONDS = 18_000
SECONDARY_WINDOW_SECONDS = 604_800


def extract_usage_limits(payload: Mapping[str, Any]) -> Dict[str, Any]:
    """Extract a JSON-serializable summary from the Codex usage response.

    Window roles are derived from ``limit_window_seconds`` instead of assuming
    that the backend always places the five-hour window in ``primary_window``
    and the weekly window in ``secondary_window``. New model-specific limits
    are returned separately under ``additional_rate_limits``.
    """

    if not isinstance(payload, Mapping):
        raise TypeError("payload must be a mapping")

    rate_limit = _mapping_or_empty(payload.get("rate_limit"))
    primary = _window_summary(rate_limit.get("primary_window"))
    secondary = _window_summary(rate_limit.get("secondary_window"))
    windows = (primary, secondary)
    five_hour = _window_for_duration(windows, PRIMARY_WINDOW_SECONDS)
    weekly = _window_for_duration(windows, SECONDARY_WINDOW_SECONDS)
    credits = _mapping_or_empty(payload.get("credits"))

    result: Dict[str, Any] = {
        "plan_type": _optional_string(payload.get("plan_type")),
        "five_hour_limit": five_hour,
        "weekly_limit": weekly,
        "weekly_reset_date": weekly.get("reset_at_iso") if weekly else None,
        "credits_balance": _optional_float(credits.get("balance")),
    }

    if "allowed" in rate_limit:
        result["allowed"] = _optional_bool(rate_limit.get("allowed"))
    if "limit_reached" in rate_limit:
        result["limit_reached"] = _optional_bool(rate_limit.get("limit_reached"))

    additional = payload.get("additional_rate_limits")
    if isinstance(additional, list):
        result["additional_rate_limits"] = [
            summary
            for value in additional
            if (summary := _additional_rate_limit_summary(value)) is not None
        ]

    if "code_review_rate_limit" in payload:
        result["code_review_rate_limit"] = _rate_limit_summary(
            payload.get("code_review_rate_limit")
        )

    if "spend_control" in payload:
        result["spend_control"] = _spend_control_summary(payload.get("spend_control"))
    if "rate_limit_reached_type" in payload:
        result["rate_limit_reached_type"] = _rate_limit_reached_type(
            payload.get("rate_limit_reached_type")
        )
    if "rate_limit_reset_credits" in payload:
        result["rate_limit_reset_credits"] = _reset_credits_summary(
            payload.get("rate_limit_reset_credits")
        )

    return result


def _window_summary(value: Any) -> Optional[Dict[str, Any]]:
    window = _mapping_or_none(value)
    if window is None:
        return None

    reset_at = _optional_int(window.get("reset_at"))
    summary = {
        "used_percent": _optional_number(window.get("used_percent")),
        "limit_window_seconds": _optional_int(window.get("limit_window_seconds")),
        "reset_at": reset_at,
        "reset_at_iso": _timestamp_to_iso(reset_at),
    }
    if "reset_after_seconds" in window:
        summary["reset_after_seconds"] = _optional_int(
            window.get("reset_after_seconds")
        )
    return summary


def _window_for_duration(
    windows: tuple[Optional[Dict[str, Any]], ...],
    seconds: int,
) -> Optional[Dict[str, Any]]:
    return next(
        (
            window
            for window in windows
            if window is not None and window.get("limit_window_seconds") == seconds
        ),
        None,
    )


def _rate_limit_summary(value: Any) -> Optional[Dict[str, Any]]:
    details = _mapping_or_none(value)
    if details is None:
        return None

    return {
        "allowed": _optional_bool(details.get("allowed")),
        "limit_reached": _optional_bool(details.get("limit_reached")),
        "primary_window": _window_summary(details.get("primary_window")),
        "secondary_window": _window_summary(details.get("secondary_window")),
    }


def _additional_rate_limit_summary(value: Any) -> Optional[Dict[str, Any]]:
    details = _mapping_or_none(value)
    if details is None:
        return None

    rate_limit = _rate_limit_summary(details.get("rate_limit")) or {
        "allowed": None,
        "limit_reached": None,
        "primary_window": None,
        "secondary_window": None,
    }
    return {
        "limit_name": _optional_string(details.get("limit_name")),
        "metered_feature": _optional_string(details.get("metered_feature")),
        **rate_limit,
    }


def _spend_control_summary(value: Any) -> Optional[Dict[str, Any]]:
    details = _mapping_or_none(value)
    if details is None:
        return None

    individual = _mapping_or_none(details.get("individual_limit"))
    individual_summary = None
    if individual is not None:
        reset_at = _optional_int(individual.get("reset_at"))
        individual_summary = {
            "limit": _optional_string(individual.get("limit")),
            "used": _optional_string(individual.get("used")),
            "remaining": _optional_string(individual.get("remaining")),
            "used_percent": _optional_number(individual.get("used_percent")),
            "remaining_percent": _optional_number(
                individual.get("remaining_percent")
            ),
            "reset_after_seconds": _optional_int(
                individual.get("reset_after_seconds")
            ),
            "reset_at": reset_at,
            "reset_at_iso": _timestamp_to_iso(reset_at),
        }

    return {
        "reached": _optional_bool(details.get("reached")),
        "individual_limit": individual_summary,
    }


def _rate_limit_reached_type(value: Any) -> Optional[str]:
    details = _mapping_or_none(value)
    if details is not None:
        return _optional_string(details.get("type"))
    return _optional_string(value)


def _reset_credits_summary(value: Any) -> Optional[Dict[str, Any]]:
    details = _mapping_or_none(value)
    if details is None:
        return None
    return {"available_count": _optional_int(details.get("available_count"))}


def _mapping_or_empty(value: Any) -> Mapping[str, Any]:
    mapping = _mapping_or_none(value)
    return mapping if mapping is not None else {}


def _mapping_or_none(value: Any) -> Optional[Mapping[str, Any]]:
    return value if isinstance(value, Mapping) else None


def _optional_string(value: Any) -> Optional[str]:
    return value if isinstance(value, str) else None


def _optional_bool(value: Any) -> Optional[bool]:
    return value if isinstance(value, bool) else None


def _optional_number(value: Any) -> Optional[Union[int, float]]:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return value if isfinite(value) else None
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            try:
                parsed = float(value)
            except ValueError:
                return None
            return parsed if isfinite(parsed) else None
    return None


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
    try:
        return datetime.fromtimestamp(value, tz=timezone.utc).isoformat().replace(
            "+00:00",
            "Z",
        )
    except (OverflowError, OSError, ValueError):
        return None
