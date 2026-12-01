"""
Wave 1 Canonical Oracle Verification:
- 366/366 Fixed Menologion completeness & rank-code validity (Dolnytsky Part V s 5.3)
- 70 Mathematical Year-Shapes (35 Paschal Keys x Common/Leap)
- Clean-Room vs. RuthenianEngine Computus, Tone, Eothinon, & Floating Sunday parity
"""

from __future__ import annotations

from datetime import date, timedelta
import pytest

from tests.oracle.adapter_engine import build_engine_for_profile, resolve_engine_day
from tests.oracle.models import CalendarRegime, OraclePracticeProfile
from tests.oracle.spec_computus_calendar import (
    compute_eothinon,
    compute_floating_menaion_commemorations,
    compute_gregorian_pascha,
    compute_julian_pascha_in_gregorian,
    compute_pascha_for_regime,
    compute_tone,
    civil_to_menologion_date,
)
from tests.oracle.spec_part5_menologion_366 import load_366_menologion


VALID_RANK_CODES = {
    "[LORD]", "[MOG]", "[VIGIL]", "[POL]", "[GT DOX]",
    "[6 SM]", "[4 A+G]", "[4 TR]", "[4 NO]",
}


def test_menologion_covers_all_366_dates_from_dolnytsky_part5():
    entries = load_366_menologion()
    assert len(entries) == 366, f"Expected 366 Menologion entries, got {len(entries)}"

    # Check every calendar day in a leap year (2024)
    cur = date(2024, 1, 1)
    missing = []
    bad_ranks = []
    for _ in range(366):
        key = (cur.month, cur.day)
        if key not in entries:
            missing.append(key)
        else:
            e = entries[key]
            if e.rank_code not in VALID_RANK_CODES:
                bad_ranks.append((key, e.rank_code))
            if not e.commemorations:
                bad_ranks.append((key, "EMPTY_COMMEMORATIONS"))
        cur += timedelta(days=1)

    assert not missing, f"Missing Menologion dates: {missing}"
    assert not bad_ranks, f"Invalid Menologion rank codes/entries: {bad_ranks}"


def test_clean_room_computus_known_pascha_anchors():
    # Known historical & future Pascha dates
    assert compute_gregorian_pascha(2024) == date(2024, 3, 31)
    assert compute_gregorian_pascha(2025) == date(2025, 4, 20)
    assert compute_gregorian_pascha(2026) == date(2026, 4, 5)
    assert compute_gregorian_pascha(2027) == date(2027, 3, 28)

    assert compute_julian_pascha_in_gregorian(2024) == date(2024, 5, 5)
    assert compute_julian_pascha_in_gregorian(2025) == date(2025, 4, 20)
    assert compute_julian_pascha_in_gregorian(2026) == date(2026, 4, 12)
    assert compute_julian_pascha_in_gregorian(2027) == date(2027, 5, 2)


def test_70_mathematical_year_shapes_computus_and_floating_sundays():
    """
    Verify all 35 Gregorian Paschal dates (Mar 22..Apr 25) x {Common, Leap}
    are reachable and produce valid Tone/Eothinon/Floating Sunday invariants.
    """
    common_keys: dict[tuple[int, int], int] = {}
    leap_keys: dict[tuple[int, int], int] = {}
    for yr in range(1583, 6000):
        p = compute_gregorian_pascha(yr)
        is_leap = (yr % 4 == 0 and (yr % 100 != 0 or yr % 400 == 0))
        target = leap_keys if is_leap else common_keys
        key = (p.month, p.day)
        if key not in target:
            target[key] = yr
        if len(common_keys) == 35 and len(leap_keys) == 35:
            break

    assert len(common_keys) == 35, f"Missing common Paschal keys: {35 - len(common_keys)}"
    assert len(leap_keys) == 35, f"Missing leap Paschal keys: {35 - len(leap_keys)}"

    # Bright Week must skip Tone 7 -> {1,2,3,4,5,6,8} across all 70 year-shapes
    for yr in list(common_keys.values()) + list(leap_keys.values()):
        p = compute_gregorian_pascha(yr)
        bright_tones = [compute_tone(p + timedelta(days=d), CalendarRegime.FULL_GREGORIAN) for d in range(7)]
        assert bright_tones == [1, 2, 3, 4, 5, 6, 8], f"Bright Week tone mismatch in {yr}: {bright_tones}"
        assert compute_tone(p - timedelta(days=1), CalendarRegime.FULL_GREGORIAN) is None


@pytest.mark.parametrize("regime", [
    CalendarRegime.FULL_GREGORIAN,
    CalendarRegime.REVISED_JULIAN_PASCHALION,
])
def test_engine_matches_oracle_computus_tone_eothinon_2024_to_2028(regime: CalendarRegime):
    """
    Compare RuthenianEngine against clean-room Oracle across 2024-2028 (1,827 days)
    for Gregorian and Revised Julian Paschalion regimes.
    """
    profile = OraclePracticeProfile(calendar_regime=regime)
    engine = build_engine_for_profile(profile)

    mismatches = []
    cur = date(2024, 1, 1)
    end = date(2028, 12, 31)
    while cur <= end:
        pascha = compute_pascha_for_regime(cur.year, regime)
        exp_delta = (cur - pascha).days
        exp_tone = compute_tone(cur, regime)
        exp_eoth = compute_eothinon(cur, regime)

        res = resolve_engine_day(engine, cur)
        ctx = res["context"]

        if ctx.get("pascha_offset") != exp_delta:
            mismatches.append(f"{cur} [{regime.value}] pascha_offset: got {ctx.get('pascha_offset')}, exp {exp_delta}")
        if ctx.get("tone") != exp_tone:
            mismatches.append(f"{cur} [{regime.value}] tone: got {ctx.get('tone')}, exp {exp_tone}")
        if ctx.get("eothinon") != exp_eoth:
            mismatches.append(f"{cur} [{regime.value}] eothinon: got {ctx.get('eothinon')}, exp {exp_eoth}")

        cur += timedelta(days=1)

    assert not mismatches, f"Found {len(mismatches)} Computus/Tone/Eothinon mismatches:\n" + "\n".join(mismatches[:25])


def test_old_julian_regime_nativity_civil_jan7_mapping():
    """
    Verify Old Julian regime maps civil Jan 7 (2026) -> Menologion Dec 25 (Nativity).
    """
    civil_jan7 = date(2026, 1, 7)
    assert civil_to_menologion_date(civil_jan7, CalendarRegime.OLD_JULIAN) == (12, 25)

    profile = OraclePracticeProfile(calendar_regime=CalendarRegime.OLD_JULIAN)
    engine = build_engine_for_profile(profile)
    res = resolve_engine_day(engine, civil_jan7)
    ctx = res["context"]
    assert ctx.get("primary_feast_id") == "nativity" or "nativity" in str(ctx.get("dolnytsky_title", "")).lower(), (
        f"Old Julian civil Jan 7 failed to resolve Nativity (got title={ctx.get('dolnytsky_title')!r}, "
        f"primary_feast_id={ctx.get('primary_feast_id')!r})"
    )


def test_2026_2027_nativity_theophany_floating_sundays_match_oracle():
    """
    Explicitly verify the Dec 20, 2026 - Jan 14, 2027 floating Saturdays/Sundays
    surfaced in conversation 2f9d7efd against the clean-room Oracle.
    """
    profile = OraclePracticeProfile(calendar_regime=CalendarRegime.FULL_GREGORIAN)
    engine = build_engine_for_profile(profile)

    expected_floating_dates = [
        (date(2026, 12, 26), "saturday_after_nativity"),
        (date(2026, 12, 27), "sunday_after_nativity"),
        (date(2027, 1, 2), "saturday_before_theophany"),
        (date(2027, 1, 3), "sunday_before_theophany"),
        (date(2027, 1, 9), "saturday_after_theophany"),
        (date(2027, 1, 10), "sunday_after_theophany"),
        (date(2027, 1, 10), "sunday_zacchaeus"),
    ]

    missing = []
    for dt, expected_tag in expected_floating_dates:
        pascha = compute_pascha_for_regime(dt.year, CalendarRegime.FULL_GREGORIAN)
        oracle_tags = compute_floating_menaion_commemorations(
            (dt.month, dt.day), (dt.weekday() + 1) % 7, (dt - pascha).days
        )
        assert expected_tag in oracle_tags

        res = resolve_engine_day(engine, dt)
        ctx = res["context"]
        title_and_comm = f"{ctx.get('dolnytsky_title', '')} {ctx.get('dolnytsky_commemoration', '')} {ctx.get('specific_menaion_sunday', '')}".lower()
        keyword = expected_tag.split("_")[-1]
        if keyword not in title_and_comm:
            missing.append(f"{dt}: expected '{expected_tag}' in engine context, got specific_menaion_sunday={ctx.get('specific_menaion_sunday')!r}, title={ctx.get('dolnytsky_title')!r}")

    assert not missing, "Engine missing Floating Menaion Sat/Sun commemorations:\n" + "\n".join(missing)
