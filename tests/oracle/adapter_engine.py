"""
Engine Adapter for Clean-Room Oracle Comparison.

Enters ONLY through raw (civil_date, OraclePracticeProfile) -> RuthenianEngine.
Never injects synthetic ctx dicts.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Dict

from engine import RuthenianEngine
from tests.oracle.models import CalendarRegime, OraclePracticeProfile


def build_engine_for_profile(profile: OraclePracticeProfile) -> RuthenianEngine:
    """Instantiate RuthenianEngine from an OraclePracticeProfile."""
    if profile.calendar_regime == CalendarRegime.FULL_GREGORIAN:
        paschalion = "gregorian"
        calendar_source = "gregorian"
    elif profile.calendar_regime == CalendarRegime.REVISED_JULIAN_PASCHALION:
        paschalion = "julian"
        calendar_source = "gregorian"
    else:
        paschalion = "julian"
        calendar_source = "julian"

    return RuthenianEngine(
        base_dir=".",
        paschalion=paschalion,
        calendar_source=calendar_source,
        temple_feast_date=profile.temple_feast_date,
        temple_patron=profile.temple_patron,
        temple_type=profile.temple_archetype.value if profile.temple_archetype.value != "none" else "saint",
        use_almanac_cache=False,
    )


def resolve_engine_day(engine: RuthenianEngine, civil_date: date) -> Dict[str, Any]:
    """Resolve raw context, rubrics, katavasia, fasting, and vestments from a civil date."""
    ctx = engine.get_liturgical_context(civil_date)
    rubrics = engine.resolve_rubrics(ctx)
    katavasia = engine.get_katavasia(ctx) if hasattr(engine, "get_katavasia") else {}
    fasting = engine.resolve_fasting_rule(ctx, rubrics) if hasattr(engine, "resolve_fasting_rule") else {}
    vestments = engine.resolve_vestment_color(ctx, rubrics) if hasattr(engine, "resolve_vestment_color") else {}
    return {
        "context": ctx,
        "rubrics": rubrics,
        "katavasia": katavasia,
        "fasting": fasting,
        "vestments": vestments,
    }
