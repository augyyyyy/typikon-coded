# -*- coding: utf-8 -*-
"""
Shared runtime diagnostics and exception-handling primitives (T1 / DO-09).

Provides deterministic, structured observability for runtime exceptions across
`engine/`, `digest/`, and `cantor_dashboard/server.py` without polluting valid
happy-path liturgical output.
"""

from __future__ import annotations

from collections.abc import Mapping
import logging
import sys
from typing import Any

runtime_logger = logging.getLogger("typikon.runtime")


def record_runtime_error(
    engine_obj: Any,
    component: str,
    exc: BaseException,
    *,
    detail: str = "",
) -> dict[str, str]:
    """Log an unexpected runtime exception and record it on `engine_obj._last_runtime_errors`."""
    detail_suffix = f" [{detail}]" if detail else ""
    runtime_logger.warning(
        "Runtime error in %s (%s): %s%s",
        component,
        type(exc).__name__,
        exc,
        detail_suffix,
        exc_info=True,
    )
    entry = {
        "kind": "runtime_error",
        "component": str(component),
        "error_type": type(exc).__name__,
        "message": str(exc),
        "detail": str(detail),
    }
    if engine_obj is not None:
        bucket = getattr(engine_obj, "_last_runtime_errors", None)
        if not isinstance(bucket, list):
            bucket = []
            try:
                setattr(engine_obj, "_last_runtime_errors", bucket)
            except (AttributeError, TypeError) as set_exc:
                runtime_logger.debug("Could not attach _last_runtime_errors: %s", set_exc)
                return entry
        bucket.append(entry)
    return entry


def handle_resolver_exception(
    engine_obj: Any,
    component: str,
    exc: BaseException,
    *,
    detail: str = "",
) -> str:
    """
    Dual-mode failure handler (Plan P3 D2):
    - Always logs via `typikon.runtime` and records into `engine_obj._last_runtime_errors`.
    - In `strict_corpus_mode=True`: fails fast by re-raising the exception.
    - In parish mode (`strict_corpus_mode=False`): returns `[RESOLVE ERROR: <component>: <exc>]`.
    """
    record_runtime_error(engine_obj, component, exc, detail=detail)
    if bool(getattr(engine_obj, "strict_corpus_mode", False)):
        if sys.exc_info()[1] is exc:
            raise
        raise exc
    return f"[RESOLVE ERROR: {component}: {exc}]"


def safe_calculate_rank(
    engine_obj: Any,
    context: Mapping[str, Any] | None,
    default: int = 5,
) -> int:
    """Safely invoke `engine_obj.calculate_rank(context)` with narrow exception handling."""
    try:
        return engine_obj.calculate_rank(context)
    except (KeyError, ValueError, TypeError, AttributeError) as exc:
        runtime_logger.debug(
            "calculate_rank fallback to %s (%s): %s",
            default,
            type(exc).__name__,
            exc,
        )
        return default
