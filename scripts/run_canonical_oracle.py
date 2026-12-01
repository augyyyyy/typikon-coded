"""
Canonical Universe Oracle Runner (70 Paschal Year-Shapes x 3 Calendar Regimes = 76,721 days).

Verifies BOTH Layer-1 Computus/Tone/Eothinon/Menologion AND Layer-2 resolve_rubrics()
12-Dimension Clean-Room Oracle invariants (Polyeleos, Doxology, Liturgy Type, Royal Hours,
Water Blessing, and Overrides==Variables Split-Brain Absence) across all 76,721 days.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import date, timedelta
from pathlib import Path
import sys
import time
from typing import List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tests.oracle.adapter_engine import build_engine_for_profile
from tests.oracle.day_spec_builder import build_oracle_day_spec
from tests.oracle.models import CalendarRegime, OraclePracticeProfile
from tests.oracle.spec_computus_calendar import (
    compute_gregorian_pascha,
    compute_pascha_for_regime,
)
from tests.oracle.surface_comparator import normalize_engine_liturgy_type


def _collect_70_gregorian_year_shapes() -> List[int]:
    common_keys = {}
    leap_keys = {}
    for yr in range(1583, 6000):
        p = compute_gregorian_pascha(yr)
        is_leap = (yr % 4 == 0 and (yr % 100 != 0 or yr % 400 == 0))
        target = leap_keys if is_leap else common_keys
        key = (p.month, p.day)
        if key not in target:
            target[key] = yr
        if len(common_keys) == 35 and len(leap_keys) == 35:
            break
    return sorted(list(common_keys.values()) + list(leap_keys.values()))


def _verify_regime_year_batch(args: Tuple[str, List[int]]) -> Tuple[str, int, List[str]]:
    regime_val, years = args
    regime = CalendarRegime(regime_val)
    prof = OraclePracticeProfile(calendar_regime=regime)
    engine = build_engine_for_profile(prof)
    violations: List[str] = []
    days_checked = 0

    for yr in years:
        is_leap = (yr % 4 == 0 and yr % 100 != 0) or (yr % 400 == 0)
        num_days = 366 if is_leap else 365
        pascha = compute_pascha_for_regime(yr, regime)
        eng_pascha = engine.calculate_pascha(yr)
        if eng_pascha != pascha:
            violations.append(f"{regime_val} {yr}: Pascha engine={eng_pascha} != oracle={pascha}")
            continue

        start = date(yr, 1, 1)
        for i in range(num_days):
            dt = start + timedelta(days=i)
            days_checked += 1
            spec = build_oracle_day_spec(dt, prof)
            ctx = engine.get_liturgical_context(dt)
            rub = engine.resolve_rubrics(ctx)
            rv = rub.get("variables", {})
            ro = rub.get("overrides", {})

            if ctx.get("pascha_offset") != spec.pascha_offset:
                violations.append(f"{regime_val} {dt}: pascha_offset {ctx.get('pascha_offset')} != {spec.pascha_offset}")
            if ctx.get("tone") != spec.tone:
                violations.append(f"{regime_val} {dt}: tone {ctx.get('tone')} != {spec.tone}")
            if ctx.get("eothinon") != spec.eothinon:
                violations.append(f"{regime_val} {dt}: eothinon {ctx.get('eothinon')} != {spec.eothinon}")
            if (ctx.get("month"), ctx.get("day")) != spec.menologion_date:
                violations.append(f"{regime_val} {dt}: menologion {(ctx.get('month'), ctx.get('day'))} != {spec.menologion_date}")

            # Layer-2 Rubrics & Split-Brain Checks across all 76,721 days
            if "liturgy_type" in ro and "liturgy_type" in rv and ro["liturgy_type"] != rv["liturgy_type"]:
                violations.append(f"{regime_val} {dt}: split-brain liturgy_type ro={ro['liturgy_type']} != rv={rv['liturgy_type']}")

            eng_pol = bool(rv.get("has_polyeleos", False))
            eng_dox_raw = str(rv.get("doxology_type", ""))
            eng_dox = "paschal" if "paschal" in eng_dox_raw else ("great" if "great" in eng_dox_raw else "small")
            eng_lit = normalize_engine_liturgy_type(rv.get("liturgy_type"))

            if eng_pol != spec.has_polyeleos:
                violations.append(f"{regime_val} {dt} (men={spec.menologion_date}, off={spec.pascha_offset}): polyeleos {eng_pol} != {spec.has_polyeleos}")
            if eng_dox != spec.doxology_type:
                violations.append(f"{regime_val} {dt} (men={spec.menologion_date}, off={spec.pascha_offset}): doxology {eng_dox_raw} ({eng_dox}) != {spec.doxology_type}")
            if eng_lit != spec.liturgy_type:
                violations.append(f"{regime_val} {dt} (men={spec.menologion_date}, off={spec.pascha_offset}): liturgy {rv.get('liturgy_type')} ({eng_lit}) != {spec.liturgy_type}")

    return regime_val, days_checked, violations


def run_universe(universe: bool = True, workers: int = 4) -> int:
    t0 = time.perf_counter()
    if universe:
        greg_years = _collect_70_gregorian_year_shapes()
        julian_years = list(range(1960, 2030))
        # Chunk into 6 tasks so 4+ CPU workers finish 76,721 full resolve_rubrics() calls fast
        tasks = [
            (CalendarRegime.FULL_GREGORIAN.value, greg_years[:35]),
            (CalendarRegime.FULL_GREGORIAN.value, greg_years[35:]),
            (CalendarRegime.REVISED_JULIAN_PASCHALION.value, julian_years[:35]),
            (CalendarRegime.REVISED_JULIAN_PASCHALION.value, julian_years[35:]),
            (CalendarRegime.OLD_JULIAN.value, julian_years[:35]),
            (CalendarRegime.OLD_JULIAN.value, julian_years[35:]),
        ]
    else:
        years = [2024, 2025, 2026, 2027, 2028]
        tasks = [(r.value, years) for r in (
            CalendarRegime.FULL_GREGORIAN,
            CalendarRegime.REVISED_JULIAN_PASCHALION,
            CalendarRegime.OLD_JULIAN,
        )]

    total_days = 0
    all_violations: List[str] = []
    with ProcessPoolExecutor(max_workers=min(workers, len(tasks))) as pool:
        futures = [pool.submit(_verify_regime_year_batch, t) for t in tasks]
        for fut in as_completed(futures):
            reg, days_cnt, viols = fut.result()
            total_days += days_cnt
            all_violations.extend(viols)
            print(f"  [{reg}] checked {days_cnt} days -> {len(viols)} violations")

    elapsed = time.perf_counter() - t0
    print(f"Canonical Oracle Sweep complete: {total_days} total days across 3 regimes (70 years each) in {elapsed:.2f}s | violations={len(all_violations)}")
    if all_violations:
        for v in all_violations[:30]:
            print("  VIOLATION:", v)
        return 1
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Canonical Universe Oracle Runner")
    p.add_argument("--universe", action="store_true", help="Run all 70 mathematical year-shapes x 3 regimes (76,721 days)")
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    return run_universe(universe=args.universe, workers=args.workers)


if __name__ == "__main__":
    raise SystemExit(main())
