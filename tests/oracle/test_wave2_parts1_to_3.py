"""
Wave 2 Clean-Room Oracle Tests: Dolnytsky Parts I-III, 20 Paradigms, Dec-Jan 26-Day Window.
"""

from __future__ import annotations

from datetime import date, timedelta
import pytest

from tests.oracle.adapter_engine import build_engine_for_profile, resolve_engine_day
from tests.oracle.models import CalendarRegime, OraclePracticeProfile, PastoralTier
from tests.oracle.spec_computus_calendar import civil_to_menologion_date, compute_pascha_for_regime
from tests.oracle.spec_part1_ordo import (
    compute_fasting_and_vestments,
    compute_immovable_katavasia,
    compute_part1_service_roster,
    is_compline_octoechos_canon_suppressed,
)
from tests.oracle.spec_part2_paradigms import (
    PARADIGMS_20,
    compute_rank_doxology_and_polyeleos,
    select_paradigm,
)
from tests.oracle.spec_part3_menaion import (
    compute_dec_jan_special_rubric,
    compute_menaion_period_flags,
    effective_rank_code_for_part3,
)
from tests.oracle.spec_part5_menologion_366 import get_menologion_entry


def test_clean_room_all_20_paradigms_defined_and_reachable():
    """Verify all 20 Dolnytsky Part II Paradigms (2.1..2.20) are defined and reachable."""
    assert len(PARADIGMS_20) == 20
    reached = set()
    for dow in (0, 1, 6):
        for rank in ("[LORD]", "[MOG]", "[VIGIL]", "[POL]", "[6 SM]", "[4 NO]"):
            for ff, af, ap in ((False, False, False), (True, False, False), (False, True, False), (False, True, True)):
                p = select_paradigm(dow, rank, is_forefeast=ff, is_afterfeast=af, is_apodosis=ap)
                reached.add(p.paradigm_id)
    assert reached == set(PARADIGMS_20.keys())


def test_clean_room_katavasia_four_dolnytsky_boundaries():
    """Verify all 4 Dolnytsky Part V seasonal Katavasia boundaries."""
    assert compute_immovable_katavasia((9, 1)) == "katavasia_exaltation"
    assert compute_immovable_katavasia((9, 21)) == "katavasia_exaltation"
    assert compute_immovable_katavasia((9, 22)) == "i_will_open_my_mouth"
    assert compute_immovable_katavasia((11, 20)) == "i_will_open_my_mouth"
    assert compute_immovable_katavasia((11, 21)) == "christ_is_born"
    assert compute_immovable_katavasia((12, 31)) == "christ_is_born"
    assert compute_immovable_katavasia((1, 1)) == "the_deep_uncovered"
    assert compute_immovable_katavasia((1, 14)) == "the_deep_uncovered"
    assert compute_immovable_katavasia((1, 15)) == "i_will_open_my_mouth"


def test_clean_room_dec_jan_eve_and_compline_rules():
    """Verify Dec 24 & Jan 5 weekday vs weekend branching and Dec 20-Jan 14 Compline suppression."""
    # Dec 24, 2026 is Thursday -> Royal Hours + Vesperal Basil + Great Compline Vigil
    roster_24 = compute_part1_service_roster((12, 24), 4, "[4 NO]", is_forefeast=True)
    assert roster_24["hours"].service_variant == "royal_hours_with_typika"
    assert roster_24["liturgy"].service_variant == "basil_with_vespers"
    assert roster_24["compline"].service_variant == "great_compline_with_vigil_litiya"
    assert roster_24["vespers"].slots["readings_count"].expected_value == 8

    # Jan 5, 2027 is Tuesday -> Royal Hours + Vesperal Basil (11 readings) + Water Blessing
    roster_05 = compute_part1_service_roster((1, 5), 2, "[4 NO]", is_forefeast=True)
    assert roster_05["hours"].service_variant == "royal_hours_with_typika"
    assert roster_05["liturgy"].service_variant == "basil_with_vespers"
    assert roster_05["vespers"].slots["readings_count"].expected_value == 11
    assert roster_05["vespers"].slots["great_water_blessing_after_vespers"].expected_value is True

    # Dec 24 on Saturday (e.g. 2022) -> Friday Dec 23 has Royal Hours & no Liturgy
    roster_fri23 = compute_part1_service_roster((12, 23), 5, "[4 NO]", is_forefeast=True)
    assert roster_fri23["hours"].service_variant == "royal_hours_with_typika"
    assert roster_fri23["liturgy"].is_present is False
    roster_sat24 = compute_part1_service_roster((12, 24), 6, "[4 NO]", is_forefeast=True)
    assert roster_sat24["liturgy"].service_variant == "chrysostom_no_vespers"
    assert roster_sat24["vespers"].service_variant == "separate_great_vespers_of_feast"

    # Dec 20 - Jan 14 Compline Octoechos Canon always suppressed
    for m, d in ((12, 20), (12, 22), (12, 28), (1, 3), (1, 14)):
        assert is_compline_octoechos_canon_suppressed((m, d), 2, "[4 NO]", False, False) is True


def test_engine_dec_20_2026_to_jan_14_2027_matches_oracle():
    """
    Verify all 26 days of Dec 20, 2026 - Jan 14, 2027 (conversation 2f9d7efd)
    against Dolnytsky Parts I-III clean-room Oracle.
    """
    profile = OraclePracticeProfile(calendar_regime=CalendarRegime.FULL_GREGORIAN)
    engine = build_engine_for_profile(profile)

    mismatches = []
    start = date(2026, 12, 20)
    for i in range(26):
        dt = start + timedelta(days=i)
        dow = (dt.weekday() + 1) % 7
        men_dt = (dt.month, dt.day)
        entry = get_menologion_entry(*men_dt)
        flags = compute_menaion_period_flags(men_dt)
        oracle_pol, oracle_dox = compute_rank_doxology_and_polyeleos(entry.rank_code, dow)
        # Note: Dec 26 & Jan 7 are [6 SM] in Part V, but Part III (ss 3.4.9, 3.5.5) prescribes Great Doxology!
        if men_dt in ((12, 26), (1, 7)):
            oracle_dox = "great"
        # Note: Apodosis (Dec 31, Jan 14) also has Great Doxology per Paradigm 2.19/2.20
        if flags.is_apodosis:
            oracle_dox = "great"

        oracle_kat = compute_immovable_katavasia(men_dt, PastoralTier.STAGE_III_FULL_CANON)
        # Engine checks
        res = resolve_engine_day(engine, dt)
        rub_vars = res["rubrics"].get("variables", {})
        eng_pol = bool(rub_vars.get("has_polyeleos", False))
        eng_dox_raw = str(rub_vars.get("doxology_type", ""))
        eng_dox = "great" if "great" in eng_dox_raw else "small"
        eng_kat = res["katavasia"].get("katavasia_id") if isinstance(res["katavasia"], dict) else None

        if eng_pol != oracle_pol:
            mismatches.append(f"{dt}: has_polyeleos engine={eng_pol} vs oracle={oracle_pol} (rank={entry.rank_code})")
        if eng_dox != oracle_dox:
            mismatches.append(f"{dt}: doxology_type engine={eng_dox_raw} vs oracle={oracle_dox} (rank={entry.rank_code})")
        if eng_kat and eng_kat != oracle_kat and not (
            (oracle_kat == "christ_is_born" and eng_kat == "katavasia_nativity")
            or (oracle_kat == "the_deep_uncovered" and eng_kat == "katavasia_theophany")
        ):
            mismatches.append(f"{dt}: katavasia engine={eng_kat} vs oracle={oracle_kat}")

        # Check Eve switches are resolved (not left as raw dict in variables!)
        if men_dt in ((12, 24), (1, 5)):
            if isinstance(rub_vars.get("vespers_liturgy_logic_switch"), dict):
                mismatches.append(f"{dt}: unevaluated dict in vespers_liturgy_logic_switch")
            if isinstance(rub_vars.get("hours_logic_switch"), dict):
                mismatches.append(f"{dt}: unevaluated dict in hours_logic_switch")

    assert not mismatches, "Wave 2 Dec 20 - Jan 14 Engine vs Oracle mismatches:\n" + "\n".join(mismatches)


@pytest.mark.parametrize(
    "regime",
    [
        CalendarRegime.FULL_GREGORIAN,
        CalendarRegime.REVISED_JULIAN_PASCHALION,
        CalendarRegime.OLD_JULIAN,
    ],
)
def test_engine_non_triodion_366_days_polyeleos_and_doxology_match_oracle(regime: CalendarRegime):
    """
    Verify Polyeleos and Doxology classification across all non-Triodion days of 2024 (366-day leap year)
    under all 3 UGCC Calendar x Paschalion Regimes.
    """
    profile = OraclePracticeProfile(calendar_regime=regime)
    engine = build_engine_for_profile(profile)
    pascha = compute_pascha_for_regime(2024, regime)

    mismatches = []
    start = date(2024, 1, 1)
    for i in range(366):
        dt = start + timedelta(days=i)
        offset = (dt - pascha).days
        if -70 <= offset <= 68:
            continue  # Triodion/Pentecostarion covered in Wave 3
        dow = (dt.weekday() + 1) % 7
        men_dt = civil_to_menologion_date(dt, regime)
        entry = get_menologion_entry(*men_dt)
        eff_rank = effective_rank_code_for_part3(men_dt, entry.rank_code, use_ugcc_synodal=True, day_of_week=dow)
        flags = compute_menaion_period_flags(men_dt)

        oracle_pol, oracle_dox = compute_rank_doxology_and_polyeleos(eff_rank, dow)
        if men_dt in ((12, 26), (1, 7)) or flags.is_apodosis:
            oracle_dox = "great"

        res = resolve_engine_day(engine, dt)
        rub_vars = res["rubrics"].get("variables", {})
        eng_pol = bool(rub_vars.get("has_polyeleos", False))
        eng_dox_raw = str(rub_vars.get("doxology_type", ""))
        eng_dox = "great" if "great" in eng_dox_raw else "small"

        if eng_pol != oracle_pol:
            mismatches.append(f"{dt} (men={men_dt}, dow={dow}): polyeleos engine={eng_pol} != oracle={oracle_pol} ({entry.rank_code})")
        if eng_dox != oracle_dox:
            mismatches.append(f"{dt} (men={men_dt}, dow={dow}): doxology engine={eng_dox_raw} != oracle={oracle_dox} ({entry.rank_code})")

    assert not mismatches, f"Regime {regime.value} mismatches ({len(mismatches)}):\n" + "\n".join(mismatches[:25])
