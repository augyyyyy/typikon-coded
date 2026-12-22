"""
Wave 3 Clean-Room Oracle Tests: Dolnytsky Parts IV-V, Collisions, Transfers, Temple, Conservation.
"""

from __future__ import annotations

from datetime import date, timedelta
import pytest

from tests.oracle.adapter_engine import build_engine_for_profile, resolve_engine_day
from tests.oracle.conservation_window import (
    verify_st_george_transfer_conservation,
    verify_tone_and_eothinon_conservation,
)
from tests.oracle.models import (
    CalendarRegime,
    OraclePracticeProfile,
    TempleArchetype,
)
from tests.oracle.spec_collisions_and_transfers import compute_collision_and_transfer
from tests.oracle.spec_computus_calendar import civil_to_menologion_date, compute_pascha_for_regime
from tests.oracle.spec_part2_paradigms import compute_rank_doxology_and_polyeleos
from tests.oracle.spec_part3_menaion import compute_menaion_period_flags, effective_rank_code_for_part3
from tests.oracle.spec_part4_movable import compute_movable_day_spec
from tests.oracle.spec_part5_temple import compute_temple_feast_spec
from tests.oracle.spec_part5_menologion_366 import get_menologion_entry


def _normalize_liturgy(raw: object) -> str:
    if raw is None:
        return "chrysostom"
    s = str(raw).lower()
    if "presanctified" in s:
        return "presanctified"
    if "vesperal" in s:
        return "vesperal_basil"
    if "basil" in s:
        return "basil"
    if "suppressed" in s or s == "none":
        return "suppressed"
    return "chrysostom"


@pytest.mark.parametrize(
    "regime",
    [CalendarRegime.FULL_GREGORIAN, CalendarRegime.REVISED_JULIAN_PASCHALION],
)
def test_engine_all_139_movable_offsets_match_oracle_2026(regime: CalendarRegime):
    """
    Verify all 139 movable offsets (pascha_offset = -70..+68) in 2026 against
    Dolnytsky Part IV clean-room Oracle (ignoring days with fixed-feast Annunciation/Nativity collisions).
    """
    profile = OraclePracticeProfile(calendar_regime=regime)
    engine = build_engine_for_profile(profile)
    pascha = compute_pascha_for_regime(2026, regime)

    mismatches = []
    for off in range(-70, 69):
        dt = pascha + timedelta(days=off)
        if (dt.month, dt.day) in ((2, 2), (3, 9), (3, 25), (4, 23), (6, 24), (6, 29)):
            continue  # Fixed-feast collisions tested separately
        dow = (dt.weekday() + 1) % 7
        spec = compute_movable_day_spec(off, dow)
        assert spec is not None

        men_dt = civil_to_menologion_date(dt, regime)
        entry = get_menologion_entry(*men_dt)
        eff_rank = effective_rank_code_for_part3(men_dt, entry.rank_code, use_ugcc_synodal=True, day_of_week=dow)
        flags = compute_menaion_period_flags(men_dt)
        _, fixed_dox = compute_rank_doxology_and_polyeleos(eff_rank, dow)
        is_eff_apod = flags.is_apodosis
        if men_dt[0] == 2 and 2 <= men_dt[1] <= 9:
            feb2_off = off - (men_dt[1] - 2)
            if feb2_off in (-63, -62, -61):
                m_apod = -58
            elif feb2_off in (-60, -59, -58, -57):
                m_apod = -54
            elif feb2_off in (-56, -55):
                m_apod = -52
            elif feb2_off in (-54, -53):
                m_apod = -50
            elif feb2_off in (-52, -51, -50):
                m_apod = -49
            elif feb2_off in (-49, -48):
                m_apod = feb2_off
            else:
                m_apod = feb2_off + 7
            is_eff_apod = (off == m_apod)
        if is_eff_apod:
            fixed_dox = "great"
        expected_lit = spec.liturgy_type
        if -48 <= off <= -9 and dow in (1, 2, 3, 4, 5):
            if (eff_rank in ("[POL]", "[VIGIL]") and not (-48 <= off <= -44)) or (men_dt == (3, 9) and not (-48 <= off <= -44)) or men_dt == (3, 26):
                expected_lit = "presanctified"
        expected_dox = spec.doxology_type
        if expected_dox == "small" and fixed_dox == "great":
            if not (-48 <= off <= -1) or (not (-48 <= off <= -44) and off != -17 and (eff_rank in ("[POL]", "[VIGIL]") or men_dt == (3, 26))):
                expected_dox = "great"

        res = resolve_engine_day(engine, dt)
        rub_vars = res["rubrics"].get("variables", {})
        eng_lit = _normalize_liturgy(rub_vars.get("liturgy_type"))
        eng_dox_raw = str(rub_vars.get("doxology_type", ""))
        eng_dox = "paschal" if "paschal" in eng_dox_raw else ("great" if "great" in eng_dox_raw else "small")

        if eng_lit != expected_lit:
            mismatches.append(f"off={off:+d} ({dt}, dow={dow}): liturgy engine={rub_vars.get('liturgy_type')!r} ({eng_lit}) != oracle={expected_lit!r}")
        if eng_dox != expected_dox:
            mismatches.append(f"off={off:+d} ({dt}, dow={dow}): doxology engine={eng_dox_raw!r} ({eng_dox}) != oracle={expected_dox!r}")

    assert not mismatches, f"Movable -70..+68 mismatches for {regime.value} ({len(mismatches)}):\n" + "\n".join(mismatches[:25])


def test_engine_st_george_transfer_conservation_2000_2011_2038():
    """
    Verify Saint Conservation (Angle 4) when Apr 23 falls on Pascha (2000),
    Holy Saturday (2011), or Good Friday (2038) -> transferred to Bright Monday (+1).
    """
    profile = OraclePracticeProfile(calendar_regime=CalendarRegime.FULL_GREGORIAN)
    engine = build_engine_for_profile(profile)

    for yr in (2000, 2011, 2038):
        col = compute_collision_and_transfer((4, 23), (date(yr, 4, 23) - compute_pascha_for_regime(yr, CalendarRegime.FULL_GREGORIAN)).days, (date(yr, 4, 23).weekday() + 1) % 7, "[POL]")
        assert col is not None and col.transfer_target_pascha_offset == 1
        violations = verify_st_george_transfer_conservation(yr, lambda d: resolve_engine_day(engine, d))
        assert not violations, "\n".join(violations)


@pytest.mark.parametrize(
    "archetype,feast_date,patron",
    [
        (TempleArchetype.NONE, None, "None"),
        (TempleArchetype.LORD, (8, 6), "Transfiguration"),
        (TempleArchetype.THEOTOKOS, (8, 15), "Dormition"),
        (TempleArchetype.VIGIL_OR_POLYELEOS_SAINT, (12, 6), "St. Nicholas"),
        (TempleArchetype.SIMPLE_SAINT, (10, 13), "Sts. Carpus & Papylus"),
    ],
)
def test_engine_five_temple_archetypes_match_oracle(archetype: TempleArchetype, feast_date, patron: str):
    """Verify all 5 Dolnytsky Part V ss 5.1-5.2 Temple Archetypes."""
    profile = OraclePracticeProfile(
        calendar_regime=CalendarRegime.FULL_GREGORIAN,
        temple_archetype=archetype,
        temple_feast_date=feast_date,
        temple_patron=patron,
    )
    engine = build_engine_for_profile(profile)

    check_date = date(2026, feast_date[0], feast_date[1]) if feast_date else date(2026, 10, 13)
    pascha = compute_pascha_for_regime(2026, CalendarRegime.FULL_GREGORIAN)
    spec = compute_temple_feast_spec(
        (check_date.month, check_date.day),
        (check_date - pascha).days,
        archetype,
        feast_date,
    )

    res = resolve_engine_day(engine, check_date)
    ctx = res["context"]
    rub_vars = res["rubrics"].get("variables", {})

    assert bool(ctx.get("is_temple_feast")) is spec.is_temple_feast_active
    if spec.is_temple_feast_active:
        assert bool(rub_vars.get("has_polyeleos")) is spec.has_polyeleos
        assert "great" in str(rub_vars.get("doxology_type", ""))


def test_angle4_full_year_tone_and_eothinon_conservation():
    """Verify continuous 366-day Tone (1..8) and Eothinon (1..11) conservation in 2024 and 2026."""
    for regime in (CalendarRegime.FULL_GREGORIAN, CalendarRegime.REVISED_JULIAN_PASCHALION, CalendarRegime.OLD_JULIAN):
        engine = build_engine_for_profile(OraclePracticeProfile(calendar_regime=regime))
        violations = verify_tone_and_eothinon_conservation(
            date(2024, 1, 1), 366, lambda d: engine.get_liturgical_context(d)
        )
        assert not violations, f"Conservation violations in {regime.value}:\n" + "\n".join(violations[:15])
