"""
Clean-Room Canonical Equivalence-Class Basis Generator (~2,000 Unique Day-States).

Enumerates representative civil dates across 1960-2095 covering:
  1. All 182 Nativity-Theophany (Dec 20 - Jan 14) x 7-weekday permutations + Zacchaeus joins;
  2. Fixed Menologion dates (366 days) across {Weekday, Saturday, Sunday} outside Triodion;
  3. All 139 Movable Cycle offsets (-70..+68) across early, middle, and late Paschas
     plus Fixed x Movable collisions (Feb 2, Mar 9, Mar 25 16-case matrix, Apr 23, Jun 24, Jun 29).

Zero imports from engine/ or digest/ (enforced by test_ast_isolation.py).
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Dict, List, Tuple

from tests.oracle.models import CalendarRegime
from tests.oracle.spec_computus_calendar import (
    civil_to_menologion_date,
    compute_pascha_for_regime,
)


DEC_JAN_MENOLOGION_DAYS: Tuple[Tuple[int, int], ...] = tuple(
    [(12, d) for d in range(20, 32)] + [(1, d) for d in range(1, 15)]
)


def build_nativity_theophany_182_basis(
    regime: CalendarRegime = CalendarRegime.FULL_GREGORIAN,
) -> List[date]:
    """
    Return >= 182 civil dates covering EVERY (month, day) in Dec 20..Jan 14 across ALL 7 weekdays
    (0=Sun .. 6=Sat), plus explicit early-Pascha Sunday after Theophany + Zacchaeus join dates.
    """
    found: Dict[Tuple[Tuple[int, int], int], date] = {}
    zacchaeus_joins: List[date] = []

    for yr in range(1990, 2055):
        pascha = compute_pascha_for_regime(yr, regime)
        is_leap = (yr % 4 == 0 and yr % 100 != 0) or (yr % 400 == 0)
        n_days = 366 if is_leap else 365
        start = date(yr, 1, 1)
        for i in range(n_days):
            dt = start + timedelta(days=i)
            men = civil_to_menologion_date(dt, regime)
            if men not in DEC_JAN_MENOLOGION_DAYS:
                continue
            dow = (dt.weekday() + 1) % 7
            key = (men, dow)
            if key not in found:
                found[key] = dt
            if men[0] == 1 and 7 <= men[1] <= 13 and dow == 0 and (dt - pascha).days == -77:
                if len(zacchaeus_joins) < 4:
                    zacchaeus_joins.append(dt)

    ordered = [found[k] for k in sorted(found.keys())]
    for zdt in zacchaeus_joins:
        if zdt not in ordered:
            ordered.append(zdt)
    return ordered


def build_menologion_non_triodion_basis(
    regime: CalendarRegime = CalendarRegime.FULL_GREGORIAN,
) -> List[date]:
    """
    For every fixed Menologion date (366 days), find representative civil dates outside
    the movable Triodion/Pentecostarion window (-70..+68) for {Weekday, Saturday, Sunday}
    wherever astronomically reachable in 1980-2060.
    """
    # bucket: 0=Sunday, 1=Weekday(Mon-Fri), 6=Saturday
    found: Dict[Tuple[Tuple[int, int], int], date] = {}

    for yr in range(1960, 2055):
        pascha = compute_pascha_for_regime(yr, regime)
        is_leap = (yr % 4 == 0 and yr % 100 != 0) or (yr % 400 == 0)
        n_days = 366 if is_leap else 365
        start = date(yr, 1, 1)
        for i in range(n_days):
            dt = start + timedelta(days=i)
            off = (dt - pascha).days
            if -70 <= off <= 68:
                continue
            men = civil_to_menologion_date(dt, regime)
            dow = (dt.weekday() + 1) % 7
            bucket = 0 if dow == 0 else (6 if dow == 6 else 1)
            key = (men, bucket)
            if key not in found:
                found[key] = dt

    return [found[k] for k in sorted(found.keys())]


def build_movable_and_collision_basis(
    regime: CalendarRegime = CalendarRegime.FULL_GREGORIAN,
) -> List[date]:
    """
    Return all 139 movable offsets (-70..+68) across early, middle, and late Pascha years,
    plus targeted Fixed x Movable collision dates (Feb 2, Mar 9, Mar 25, Apr 23, Jun 24, Jun 29).
    """
    dates_set = set()
    # Early (2008: Mar 23 Greg), Mid (2026: Apr 5 Greg), Late (2038: Apr 25 Greg; 2011: Apr 24)
    anchor_years = (2008, 2011, 2024, 2026, 2038)
    for yr in anchor_years:
        pascha = compute_pascha_for_regime(yr, regime)
        for off in range(-70, 69):
            dt = pascha + timedelta(days=off)
            if 1901 <= dt.year <= 2099:
                dates_set.add(dt)

    # Scan 1960..2095 for distinct (collision_fixed_date, pascha_offset_bucket) states
    collision_targets = {(2, 2), (3, 9), (3, 25), (3, 26), (4, 23), (5, 8), (6, 24), (6, 29)}
    seen_collisions: Dict[Tuple[Tuple[int, int], int], date] = {}
    for yr in range(1960, 2095):
        pascha = compute_pascha_for_regime(yr, regime)
        for m, d in collision_targets:
            # Find civil date corresponding to Menologion (m, d)
            if regime == CalendarRegime.OLD_JULIAN:
                cand = date(yr, m, d) + timedelta(days=13)
            else:
                cand = date(yr, m, d)
            off = (cand - pascha).days
            if -70 <= off <= 68:
                key = ((m, d), off)
                if key not in seen_collisions:
                    seen_collisions[key] = cand
                    dates_set.add(cand)

    return sorted(dates_set)
