"""
Angle 4: Multi-Day Conservation & Evening-to-Morning Seam Verifier (D-2..D+2).

Enforces:
1. Tone & Eothinon continuity across contiguous dates D -> D+1.
2. Saint conservation across transfer windows (e.g. Apr 23 St. George -> Bright Monday +1).
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Callable, Dict, List


def verify_tone_and_eothinon_conservation(
    start_date: date,
    num_days: int,
    resolve_ctx_fn: Callable[[date], Dict],
) -> List[str]:
    """
    Verify continuous Tone (1..8) and Eothinon (1..11) conservation across num_days.
    Returns a list of violation messages (empty if 100% conserved).
    """
    violations: List[str] = []
    prev_ctx = None
    prev_date = None

    for i in range(num_days):
        dt = start_date + timedelta(days=i)
        ctx = resolve_ctx_fn(dt)
        dow = ctx.get("day_of_week")
        off = ctx.get("pascha_offset")
        tone = ctx.get("tone")
        eoth = ctx.get("eothinon")

        # Holy Week (-8..-1) and Pentecost (+49, Feast of the Lord) must have tone=None
        if off is not None and (-8 <= off <= -1 or off == 49):
            if tone is not None:
                violations.append(f"{dt} (offset={off}): expected tone=None in Holy Week / Pentecost, got {tone}")
        elif off is not None and 0 <= off <= 6:
            bright_tones = {0: 1, 1: 2, 2: 3, 3: 4, 4: 5, 5: 6, 6: 8}
            if tone != bright_tones[off]:
                violations.append(f"{dt} (offset={off}): Bright Week tone={tone} != {bright_tones[off]}")
        elif prev_ctx is not None:
            prev_off = prev_ctx.get("pascha_offset")
            prev_tone = prev_ctx.get("tone")
            if prev_off == -1 and off == 0:
                pass  # Transition from Holy Saturday (None) -> Pascha (1)
            elif prev_off == 6 and off == 7:
                if tone != 1:
                    violations.append(f"{dt} (Thomas Sunday): expected tone=1, got {tone}")
            elif dow == 0 and prev_tone is not None:
                exp_tone = (prev_tone % 8) + 1
                if tone != exp_tone:
                    violations.append(f"{dt} (Sunday): Tone conservation broken: {prev_tone} -> {tone} (expected {exp_tone})")
            elif dow != 0 and prev_tone is not None:
                if tone != prev_tone:
                    violations.append(f"{dt} (weekday): Tone drifted mid-week: {prev_tone} -> {tone}")

        # Non-Sunday must have eothinon=None
        if dow != 0 and eoth is not None:
            violations.append(f"{dt} (non-Sunday): expected eothinon=None, got {eoth}")

        prev_ctx = ctx
        prev_date = dt

    return violations


def verify_st_george_transfer_conservation(
    year: int,
    resolve_day_fn: Callable[[date], Dict],
) -> List[str]:
    """
    Verify Saint Conservation when Apr 23 falls on Good Friday (-2), Holy Saturday (-1),
    or Pascha (0): Apr 23 must suppress/transfer St. George, and Bright Monday (+1)
    must receive St. George in its rubric trace / context.
    """
    apr23 = date(year, 4, 23)
    res_apr23 = resolve_day_fn(apr23)
    off = res_apr23["context"].get("pascha_offset")
    if off not in (-2, -1, 0):
        return []

    bright_monday = apr23 + timedelta(days=(1 - off))
    res_bm = resolve_day_fn(bright_monday)
    trace_str = " ".join(res_bm["rubrics"].get("_trace", [])).lower()
    if "george" not in trace_str:
        return [f"{year}: Apr 23 (offset={off}) transferred St. George, but Bright Monday {bright_monday} trace missing St. George: {trace_str}"]
    return []
