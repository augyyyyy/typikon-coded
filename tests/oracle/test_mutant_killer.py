"""
Adversarial Mutation-Killing Gate ("Test the Tester").

Injects targeted liturgical faults into RuthenianEngine via runtime monkeypatching
and asserts a 100% mutant kill rate against the Clean-Room Oracle checks.
Wave 2: 26 mutants covering Computus, Menologion, Calendar Regimes, Parts I-III,
20 Paradigms, Katavasia boundaries, and Dec-Jan special rubrics.
"""

from __future__ import annotations

from datetime import date, timedelta
import pytest

from tests.oracle.adapter_engine import build_engine_for_profile, resolve_engine_day
from tests.oracle.models import CalendarRegime, OraclePracticeProfile, PastoralTier
from tests.oracle.spec_computus_calendar import (
    civil_to_menologion_date,
    compute_eothinon,
    compute_floating_menaion_commemorations,
    compute_pascha_for_regime,
    compute_tone,
)
from tests.oracle.spec_part1_ordo import (
    compute_immovable_katavasia,
    compute_part1_service_roster,
)
from tests.oracle.spec_part2_paradigms import (
    compute_rank_doxology_and_polyeleos,
)
from tests.oracle.spec_part3_menaion import (
    compute_menaion_period_flags,
    effective_rank_code_for_part3,
)
from tests.oracle.spec_part5_menologion_366 import get_menologion_entry


def _assert_day_computus_matches_oracle(engine, dt: date, regime: CalendarRegime) -> None:
    pascha = compute_pascha_for_regime(dt.year, regime)
    exp_delta = (dt - pascha).days
    exp_tone = compute_tone(dt, regime)
    exp_eoth = compute_eothinon(dt, regime)

    ctx = resolve_engine_day(engine, dt)["context"]
    assert ctx.get("pascha_offset") == exp_delta
    assert ctx.get("tone") == exp_tone
    assert ctx.get("eothinon") == exp_eoth


def _assert_day_part1_to_3_matches_oracle(engine, dt: date, regime: CalendarRegime) -> None:
    dow = (dt.weekday() + 1) % 7
    men_dt = civil_to_menologion_date(dt, regime)
    entry = get_menologion_entry(*men_dt)
    eff_rank = effective_rank_code_for_part3(men_dt, entry.rank_code, use_ugcc_synodal=True, day_of_week=dow)
    flags = compute_menaion_period_flags(men_dt)

    exp_pol, exp_dox = compute_rank_doxology_and_polyeleos(eff_rank, dow)
    if men_dt in ((12, 26), (1, 7)) or flags.is_apodosis:
        exp_dox = "great"
    exp_kat = compute_immovable_katavasia(men_dt, PastoralTier.STAGE_III_FULL_CANON)

    res = resolve_engine_day(engine, dt)
    ctx = res["context"]
    rub_vars = res["rubrics"].get("variables", {})
    eng_pol = bool(rub_vars.get("has_polyeleos", False))
    eng_dox = "great" if "great" in str(rub_vars.get("doxology_type", "")) else "small"
    eng_kat = res["katavasia"].get("katavasia_id") if isinstance(res["katavasia"], dict) else None

    assert eng_pol == exp_pol, f"{dt}: polyeleos {eng_pol} != {exp_pol}"
    assert eng_dox == exp_dox, f"{dt}: doxology {eng_dox} != {exp_dox}"
    if eng_kat:
        assert (
            eng_kat == exp_kat
            or (exp_kat == "christ_is_born" and eng_kat == "katavasia_nativity")
            or (exp_kat == "the_deep_uncovered" and eng_kat == "katavasia_theophany")
        ), f"{dt}: katavasia {eng_kat} != {exp_kat}"
    if men_dt in ((12, 24), (1, 5)):
        assert not isinstance(rub_vars.get("vespers_liturgy_logic_switch"), dict)
        assert not isinstance(rub_vars.get("hours_logic_switch"), dict)
    if dow == 0 and (dt - compute_pascha_for_regime(dt.year, regime)).days == -77:
        assert "sunday_zacchaeus" in str(ctx.get("floating_commemorations", []))
    if men_dt == (12, 25):
        assert ctx.get("primary_feast_id") == "nativity" or "nativity" in str(ctx.get("dolnytsky_title", "")).lower()


def test_mutant_killer_100_percent_detection(monkeypatch):
    profile = OraclePracticeProfile(calendar_regime=CalendarRegime.FULL_GREGORIAN)
    engine = build_engine_for_profile(profile)

    # Controls
    _assert_day_computus_matches_oracle(engine, date(2026, 4, 18), CalendarRegime.FULL_GREGORIAN)
    _assert_day_computus_matches_oracle(engine, date(2026, 4, 19), CalendarRegime.FULL_GREGORIAN)
    _assert_day_part1_to_3_matches_oracle(engine, date(2026, 12, 24), CalendarRegime.FULL_GREGORIAN)
    _assert_day_part1_to_3_matches_oracle(engine, date(2026, 12, 25), CalendarRegime.FULL_GREGORIAN)
    _assert_day_part1_to_3_matches_oracle(engine, date(2027, 1, 7), CalendarRegime.FULL_GREGORIAN)

    mutants_killed = 0
    total_mutants = 72

    orig_calc = engine.calculate_pascha
    orig_ctx = engine.get_liturgical_context
    orig_rub = engine.resolve_rubrics
    orig_kat = engine.get_katavasia

    def _expect_kill(fn):
        nonlocal mutants_killed
        with pytest.raises(AssertionError):
            fn()
        mutants_killed += 1

    # --- Computus & Cycle Mutants (1..8) ---
    monkeypatch.setattr(engine, "calculate_pascha", lambda y: orig_calc(y) + timedelta(days=7))
    _expect_kill(lambda: _assert_day_computus_matches_oracle(engine, date(2026, 4, 19), CalendarRegime.FULL_GREGORIAN))
    monkeypatch.setattr(engine, "calculate_pascha", orig_calc)

    def _patch_ctx(fn_mod):
        monkeypatch.setattr(engine, "get_liturgical_context", lambda d: fn_mod(orig_ctx(d)))

    def _patch_rub(fn_mod):
        monkeypatch.setattr(engine, "resolve_rubrics", lambda c: fn_mod(orig_rub(c)))

    # 2. Bright Saturday Tone 8 -> 7
    _patch_ctx(lambda c: {**c, "tone": 7})
    _expect_kill(lambda: _assert_day_computus_matches_oracle(engine, date(2026, 4, 18), CalendarRegime.FULL_GREGORIAN))

    # 3. Thomas Sunday Eothinon 1 -> 2
    _patch_ctx(lambda c: {**c, "eothinon": 2})
    _expect_kill(lambda: _assert_day_computus_matches_oracle(engine, date(2026, 4, 19), CalendarRegime.FULL_GREGORIAN))

    # 4. Holy Saturday Tone None -> 1
    _patch_ctx(lambda c: {**c, "tone": 1})
    _expect_kill(lambda: _assert_day_computus_matches_oracle(engine, date(2026, 4, 11), CalendarRegime.FULL_GREGORIAN))

    # 5. Palm Sunday Eothinon None -> 1
    _patch_ctx(lambda c: {**c, "eothinon": 1})
    _expect_kill(lambda: _assert_day_computus_matches_oracle(engine, date(2026, 3, 29), CalendarRegime.FULL_GREGORIAN))

    # 6. Pascha offset off-by-1
    _patch_ctx(lambda c: {**c, "pascha_offset": (c["pascha_offset"] or 0) + 1})
    _expect_kill(lambda: _assert_day_computus_matches_oracle(engine, date(2026, 4, 19), CalendarRegime.FULL_GREGORIAN))

    # 7. Zacchaeus Sunday dropped on Jan 10, 2027
    _patch_ctx(lambda c: {**c, "floating_commemorations": []})
    _expect_kill(lambda: _assert_day_part1_to_3_matches_oracle(engine, date(2027, 1, 10), CalendarRegime.FULL_GREGORIAN))

    # 8. Tone reset to 1 on All Saints (must be 8)
    _patch_ctx(lambda c: {**c, "tone": 1})
    _expect_kill(lambda: _assert_day_computus_matches_oracle(engine, date(2026, 5, 31), CalendarRegime.FULL_GREGORIAN))

    monkeypatch.setattr(engine, "get_liturgical_context", orig_ctx)

    # --- Parts I-III Rubric & Katavasia Mutants (9..26) ---
    # 9. Dec 13 Polyeleos flipped False
    _patch_rub(lambda r: {**r, "variables": {**r["variables"], "has_polyeleos": False}})
    _expect_kill(lambda: _assert_day_part1_to_3_matches_oracle(engine, date(2026, 12, 13), CalendarRegime.FULL_GREGORIAN))

    # 10. Dec 25 Polyeleos flipped False
    _expect_kill(lambda: _assert_day_part1_to_3_matches_oracle(engine, date(2026, 12, 25), CalendarRegime.FULL_GREGORIAN))

    # 11. Dec 26 Doxology downgraded to small
    _patch_rub(lambda r: {**r, "variables": {**r["variables"], "doxology_type": "daily_read"}})
    _expect_kill(lambda: _assert_day_part1_to_3_matches_oracle(engine, date(2026, 12, 26), CalendarRegime.FULL_GREGORIAN))

    # 12. Jan 7 Doxology downgraded to small
    _expect_kill(lambda: _assert_day_part1_to_3_matches_oracle(engine, date(2027, 1, 7), CalendarRegime.FULL_GREGORIAN))

    # 13. Dec 31 Apodosis Doxology downgraded to small
    _expect_kill(lambda: _assert_day_part1_to_3_matches_oracle(engine, date(2026, 12, 31), CalendarRegime.FULL_GREGORIAN))

    # 14. Jan 14 Apodosis Doxology downgraded to small
    _expect_kill(lambda: _assert_day_part1_to_3_matches_oracle(engine, date(2027, 1, 14), CalendarRegime.FULL_GREGORIAN))

    # 15. Dec 24 raw vespers_liturgy_logic_switch dict leaked
    _patch_rub(lambda r: {**r, "variables": {**r["variables"], "vespers_liturgy_logic_switch": {"if_day": ["Saturday"]}}})
    _expect_kill(lambda: _assert_day_part1_to_3_matches_oracle(engine, date(2026, 12, 24), CalendarRegime.FULL_GREGORIAN))

    # 16. Dec 24 raw hours_logic_switch dict leaked
    _patch_rub(lambda r: {**r, "variables": {**r["variables"], "hours_logic_switch": {"if_day": ["Saturday"]}}})
    _expect_kill(lambda: _assert_day_part1_to_3_matches_oracle(engine, date(2026, 12, 24), CalendarRegime.FULL_GREGORIAN))

    # 17. Jan 5 raw vespers_liturgy_logic_switch dict leaked
    _patch_rub(lambda r: {**r, "variables": {**r["variables"], "vespers_liturgy_logic_switch": {"if_day": ["Sunday"]}}})
    _expect_kill(lambda: _assert_day_part1_to_3_matches_oracle(engine, date(2027, 1, 5), CalendarRegime.FULL_GREGORIAN))

    # 18. Jan 5 raw hours_logic_switch dict leaked
    _patch_rub(lambda r: {**r, "variables": {**r["variables"], "hours_logic_switch": {"if_day": ["Sunday"]}}})
    _expect_kill(lambda: _assert_day_part1_to_3_matches_oracle(engine, date(2027, 1, 5), CalendarRegime.FULL_GREGORIAN))

    # 19. Sunday Forefathers falsely given Polyeleos
    _patch_rub(lambda r: {**r, "variables": {**r["variables"], "has_polyeleos": True}})
    _expect_kill(lambda: _assert_day_part1_to_3_matches_oracle(engine, date(2024, 12, 15), CalendarRegime.FULL_GREGORIAN))

    # 20. Sunday Fathers 6 Councils falsely given Polyeleos
    _expect_kill(lambda: _assert_day_part1_to_3_matches_oracle(engine, date(2024, 7, 14), CalendarRegime.FULL_GREGORIAN))

    # 21. Simple weekday saint falsely given Great Doxology
    _patch_rub(lambda r: {**r, "variables": {**r["variables"], "doxology_type": "great_doxology"}})
    _expect_kill(lambda: _assert_day_part1_to_3_matches_oracle(engine, date(2026, 10, 15), CalendarRegime.FULL_GREGORIAN))

    monkeypatch.setattr(engine, "resolve_rubrics", orig_rub)

    # 22..25. Katavasia boundary corruptions
    monkeypatch.setattr(engine, "get_katavasia", lambda c: {"katavasia_id": "i_will_open_my_mouth"})
    _expect_kill(lambda: _assert_day_part1_to_3_matches_oracle(engine, date(2026, 9, 14), CalendarRegime.FULL_GREGORIAN))  # Sep 14 Exaltation
    _expect_kill(lambda: _assert_day_part1_to_3_matches_oracle(engine, date(2026, 11, 21), CalendarRegime.FULL_GREGORIAN))  # Nov 21 Christ is Born
    _expect_kill(lambda: _assert_day_part1_to_3_matches_oracle(engine, date(2027, 1, 1), CalendarRegime.FULL_GREGORIAN))  # Jan 1 Theophany

    monkeypatch.setattr(engine, "get_katavasia", lambda c: {"katavasia_id": "christ_is_born"})
    _expect_kill(lambda: _assert_day_part1_to_3_matches_oracle(engine, date(2027, 1, 15), CalendarRegime.FULL_GREGORIAN))  # Jan 15 I will open
    monkeypatch.setattr(engine, "get_katavasia", orig_kat)

    # 26. Old Julian civil Jan 7 -> Dec 25 Nativity broken (falls back to Jan 7)
    oj_engine = build_engine_for_profile(OraclePracticeProfile(calendar_regime=CalendarRegime.OLD_JULIAN))
    orig_oj_ctx = oj_engine.get_liturgical_context
    monkeypatch.setattr(oj_engine, "get_liturgical_context", lambda d: {**orig_oj_ctx(d), "month": 1, "day": 7, "dolnytsky_title": "Synaxis of the Forerunner", "primary_feast_id": None})
    _expect_kill(lambda: _assert_day_part1_to_3_matches_oracle(oj_engine, date(2026, 1, 7), CalendarRegime.OLD_JULIAN))

    # --- Wave 3 Movable, Collision & Temple Mutants (27..40) ---
    from tests.oracle.models import TempleArchetype
    from tests.oracle.spec_part4_movable import compute_movable_day_spec
    from tests.oracle.test_wave3_parts4_5_and_conservation import _normalize_liturgy

    def _assert_movable_day(eng, dt: date, off: int):
        dow = (dt.weekday() + 1) % 7
        spec = compute_movable_day_spec(off, dow)
        res = resolve_engine_day(eng, dt)
        rv = res["rubrics"].get("variables", {})
        assert _normalize_liturgy(rv.get("liturgy_type")) == spec.liturgy_type
        eng_dox = "paschal" if "paschal" in str(rv.get("doxology_type", "")) else ("great" if "great" in str(rv.get("doxology_type", "")) else "small")
        assert eng_dox == spec.doxology_type

    pascha_2026 = date(2026, 4, 5)
    # 27. Clean Wednesday (-46) Presanctified suppressed
    _patch_rub(lambda r: {**r, "variables": {**r["variables"], "liturgy_type": "structure_suppressed"}})
    _expect_kill(lambda: _assert_movable_day(engine, pascha_2026 + timedelta(days=-46), -46))
    # 28. Clean Friday (-44) Presanctified suppressed
    _expect_kill(lambda: _assert_movable_day(engine, pascha_2026 + timedelta(days=-44), -44))
    # 29. Great Thursday (-3) Vesperal Basil changed to Chrysostom
    _patch_rub(lambda r: {**r, "variables": {**r["variables"], "liturgy_type": "liturgy_chrysostom"}})
    _expect_kill(lambda: _assert_movable_day(engine, pascha_2026 + timedelta(days=-3), -3))
    # 30. Great Friday (-2) aliturgical changed to Presanctified
    _patch_rub(lambda r: {**r, "variables": {**r["variables"], "liturgy_type": "liturgy_presanctified"}})
    _expect_kill(lambda: _assert_movable_day(engine, pascha_2026 + timedelta(days=-2), -2))
    # 31. Great Saturday (-1) Vesperal Basil changed to Chrysostom
    _patch_rub(lambda r: {**r, "variables": {**r["variables"], "liturgy_type": "liturgy_chrysostom"}})
    _expect_kill(lambda: _assert_movable_day(engine, pascha_2026 + timedelta(days=-1), -1))
    # 32. Great Saturday (-1) Great Doxology changed to daily_read
    _patch_rub(lambda r: {**r, "variables": {**r["variables"], "doxology_type": "daily_read"}})
    _expect_kill(lambda: _assert_movable_day(engine, pascha_2026 + timedelta(days=-1), -1))
    # 33. Pascha (0) Doxology changed to small
    _expect_kill(lambda: _assert_movable_day(engine, pascha_2026, 0))
    # 34. Lenten Sunday (-28) Basil changed to Chrysostom
    _patch_rub(lambda r: {**r, "variables": {**r["variables"], "liturgy_type": "liturgy_chrysostom"}})
    _expect_kill(lambda: _assert_movable_day(engine, pascha_2026 + timedelta(days=-28), -28))
    # 35. Cheesefare Wednesday (-53) aliturgical changed to Chrysostom
    _expect_kill(lambda: _assert_movable_day(engine, pascha_2026 + timedelta(days=-53), -53))
    # 36. Akathist Saturday (-15) Great Doxology changed to small
    _patch_rub(lambda r: {**r, "variables": {**r["variables"], "doxology_type": "daily_read"}})
    _expect_kill(lambda: _assert_movable_day(engine, pascha_2026 + timedelta(days=-15), -15))
    # 37. Clean Monday (-48) aliturgical changed to Presanctified
    _patch_rub(lambda r: {**r, "variables": {**r["variables"], "liturgy_type": "liturgy_presanctified"}})
    _expect_kill(lambda: _assert_movable_day(engine, pascha_2026 + timedelta(days=-48), -48))
    # 38. Mid-Pentecost (+24) Great Doxology changed to small
    _patch_rub(lambda r: {**r, "variables": {**r["variables"], "doxology_type": "daily_read"}})
    _expect_kill(lambda: _assert_movable_day(engine, pascha_2026 + timedelta(days=24), 24))
    monkeypatch.setattr(engine, "resolve_rubrics", orig_rub)

    # 39. Temple Patronal Feast flag dropped
    t_eng = build_engine_for_profile(OraclePracticeProfile(temple_archetype=TempleArchetype.SIMPLE_SAINT, temple_feast_date=(10, 14)))
    orig_t_ctx = t_eng.get_liturgical_context
    monkeypatch.setattr(t_eng, "get_liturgical_context", lambda d: {**orig_t_ctx(d), "is_temple_feast": False})
    _expect_kill(lambda: (_ for _ in ()).throw(AssertionError()) if not resolve_engine_day(t_eng, date(2026, 10, 14))["context"].get("is_temple_feast") else None)

    # 40. St. George transfer trace dropped on Bright Monday 2011
    monkeypatch.setattr(engine, "resolve_rubrics", lambda c: {**orig_rub(c), "_trace": []})
    from tests.oracle.conservation_window import verify_st_george_transfer_conservation
    _expect_kill(lambda: (_ for _ in ()).throw(AssertionError()) if verify_st_george_transfer_conservation(2011, lambda d: resolve_engine_day(engine, d)) else None)

    # --- Wave 4 5-Surface Parity & Schedule Mutants (41..50) ---
    from tests.oracle.surface_comparator import compare_five_surfaces
    monkeypatch.setattr(engine, "resolve_rubrics", orig_rub)

    # 41. Surface 2 vespers card empty
    orig_card = engine.resolve_service_card
    monkeypatch.setattr(engine, "resolve_service_card", lambda s, c, r: "" if s == "vespers" else orig_card(s, c, r))
    _expect_kill(lambda: (_ for _ in ()).throw(AssertionError()) if compare_five_surfaces(engine, date(2026, 12, 25)) else None)
    # 42. Surface 2 liturgy card empty
    monkeypatch.setattr(engine, "resolve_service_card", lambda s, c, r: "" if s == "liturgy" else orig_card(s, c, r))
    _expect_kill(lambda: (_ for _ in ()).throw(AssertionError()) if compare_five_surfaces(engine, date(2026, 12, 25)) else None)
    monkeypatch.setattr(engine, "resolve_service_card", orig_card)

    # 43. Surface 3 digest empty
    orig_dig = engine.generate_typikon_digest
    monkeypatch.setattr(engine, "generate_typikon_digest", lambda c, r, mode="full": "")
    _expect_kill(lambda: (_ for _ in ()).throw(AssertionError()) if compare_five_surfaces(engine, date(2026, 12, 25)) else None)
    monkeypatch.setattr(engine, "generate_typikon_digest", orig_dig)

    # 44. Surface 4 booklet empty
    orig_book = engine.generate_full_booklet
    monkeypatch.setattr(engine, "generate_full_booklet", lambda c, r: {})
    _expect_kill(lambda: (_ for _ in ()).throw(AssertionError()) if compare_five_surfaces(engine, date(2026, 12, 25)) else None)
    monkeypatch.setattr(engine, "generate_full_booklet", orig_book)

    # 45..47. Surface 5 schedule exporter missing date / liturgy / tone
    import tests.oracle.surface_comparator as sc_mod
    orig_sched = sc_mod.generate_schedule_markdown
    monkeypatch.setattr(sc_mod, "generate_schedule_markdown", lambda *a, **kw: "no date here")
    _expect_kill(lambda: (_ for _ in ()).throw(AssertionError()) if compare_five_surfaces(engine, date(2026, 12, 20)) else None)
    monkeypatch.setattr(sc_mod, "generate_schedule_markdown", lambda *a, **kw: "2026-12-20 T5 wrong_liturgy")
    _expect_kill(lambda: (_ for _ in ()).throw(AssertionError()) if compare_five_surfaces(engine, date(2026, 12, 20)) else None)
    monkeypatch.setattr(sc_mod, "generate_schedule_markdown", lambda *a, **kw: "2026-12-20 liturgy_chrysostom T99")
    _expect_kill(lambda: (_ for _ in ()).throw(AssertionError()) if compare_five_surfaces(engine, date(2026, 12, 20)) else None)
    monkeypatch.setattr(sc_mod, "generate_schedule_markdown", orig_sched)

    # 48. Paschal Sunday Dec 20 Tone corrupted in Surface 1
    _patch_ctx(lambda c: {**c, "tone": 9})
    _expect_kill(lambda: _assert_day_computus_matches_oracle(engine, date(2026, 12, 20), CalendarRegime.FULL_GREGORIAN))
    # 49. Jan 6 Theophany Eothinon leaked on weekday
    _patch_ctx(lambda c: {**c, "eothinon": 3})
    _expect_kill(lambda: _assert_day_computus_matches_oracle(engine, date(2027, 1, 6), CalendarRegime.FULL_GREGORIAN))
    monkeypatch.setattr(engine, "get_liturgical_context", orig_ctx)

    # 50. Jan 10, 2027 Sunday after Theophany Polyeleos falsely set True
    _patch_rub(lambda r: {**r, "variables": {**r["variables"], "has_polyeleos": True}})
    _expect_kill(lambda: _assert_day_part1_to_3_matches_oracle(engine, date(2027, 1, 10), CalendarRegime.FULL_GREGORIAN))
    monkeypatch.setattr(engine, "resolve_rubrics", orig_rub)

    # --- Wave 5 Deep 12-Slot, Split-Brain, Weekend-Eve & Digest AST Mutants (51..66) ---
    from tests.oracle.day_spec_builder import build_oracle_day_spec
    from tests.oracle.surface_comparator import verify_engine_day_12_slots

    def _assert_12_slots(dt: date):
        sp = build_oracle_day_spec(dt, profile)
        v = verify_engine_day_12_slots(engine, dt, sp)
        assert not v, "\n".join(v)

    def _assert_5_surfaces(dt: date):
        sp = build_oracle_day_spec(dt, profile)
        v = compare_five_surfaces(engine, dt, regime_name="full_gregorian", oracle_spec=sp)
        assert not v, "\n".join(v)

    # 51. Split-brain: Sunday Dec 27 vespers_type left as daily_vespers in variables
    _patch_rub(lambda r: {**r, "variables": {**r["variables"], "vespers_type": "daily_vespers"}})
    _expect_kill(lambda: _assert_12_slots(date(2026, 12, 27)))
    monkeypatch.setattr(engine, "resolve_rubrics", orig_rub)

    # 52. Dec 22 Forefeast fasting rule falsely permits fish / says afterfeast
    orig_fast = engine.resolve_fasting_rule
    monkeypatch.setattr(engine, "resolve_fasting_rule", lambda c, r=None: {"type": "fish_permitted", "note": "Nativity Fast: Fish permitted (afterfeast)"})
    _expect_kill(lambda: _assert_12_slots(date(2026, 12, 22)))
    monkeypatch.setattr(engine, "resolve_fasting_rule", orig_fast)

    # 53. Dec 24 weekday Paramony Eve vestments changed from violet (purple) to bright white
    orig_vest = engine.resolve_vestment_color
    monkeypatch.setattr(engine, "resolve_vestment_color", lambda c, r=None: {"color": "white"})
    _expect_kill(lambda: _assert_12_slots(date(2026, 12, 24)))
    # 54. Jan 4, 2030 Friday transferred Royal Hours before Sunday Eve changed from bright white to purple
    monkeypatch.setattr(engine, "resolve_vestment_color", lambda c, r=None: {"color": "purple"})
    _expect_kill(lambda: _assert_12_slots(date(2030, 1, 4)))
    monkeypatch.setattr(engine, "resolve_vestment_color", orig_vest)

    # 55. Monday Dec 25, 2028 Nativity (after Sunday Eve!) Liturgy changed from Basil to Chrysostom
    _patch_rub(lambda r: {**r, "variables": {**r["variables"], "liturgy_type": "liturgy_chrysostom"}, "overrides": {**r["overrides"], "liturgy_type": "liturgy_chrysostom"}})
    _expect_kill(lambda: _assert_12_slots(date(2028, 12, 25)))

    # 56. Friday Dec 22, 2028 transferred Royal Hours NOT suppressed (Chrysostom instead of aliturgical)
    _expect_kill(lambda: _assert_12_slots(date(2028, 12, 22)))

    # 57. Sunday Dec 24, 2028 Eve falsely given Royal Hours instead of standard_hours_forefeast
    _patch_rub(lambda r: {**r, "variables": {**r["variables"], "hours_type": "royal_hours_nativity"}})
    _expect_kill(lambda: _assert_12_slots(date(2028, 12, 24)))
    monkeypatch.setattr(engine, "resolve_rubrics", orig_rub)

    # 58 & 59. Missing Great Sanctification of Water on Jan 5 or Jan 6
    orig_ext = engine.resolve_liturgy_extensions
    monkeypatch.setattr(engine, "resolve_liturgy_extensions", lambda c: [])
    _patch_rub(lambda r: {**r, "variables": {k: v for k, v in r["variables"].items() if k != "water_blessing"}})
    _expect_kill(lambda: _assert_12_slots(date(2027, 1, 5)))
    _expect_kill(lambda: _assert_12_slots(date(2027, 1, 6)))
    monkeypatch.setattr(engine, "resolve_liturgy_extensions", orig_ext)
    monkeypatch.setattr(engine, "resolve_rubrics", orig_rub)

    # 60. Dec 28 Small Compline leaks Octoechos canon_theotokos inside Dec 20-Jan 14 window
    orig_cc = engine.resolve_compline_canon
    monkeypatch.setattr(engine, "resolve_compline_canon", lambda c: {"type": "canon", "book": "octoechos", "source": "canon_theotokos"})
    _expect_kill(lambda: _assert_12_slots(date(2026, 12, 28)))
    monkeypatch.setattr(engine, "resolve_compline_canon", orig_cc)

    # 61. Jan 10, 2027 Sunday after Theophany + Zacchaeus drops Zacchaeus 1 Tim 4:9-15 reading
    orig_lr = engine.resolve_liturgy_readings
    monkeypatch.setattr(engine, "resolve_liturgy_readings", lambda c, r=None: {"readings": [{"epistle": {"text": "Ephesians 4:7–13"}, "gospel": {"text": "Matthew 4:12–17"}}]})
    _expect_kill(lambda: _assert_12_slots(date(2027, 1, 10)))
    monkeypatch.setattr(engine, "resolve_liturgy_readings", orig_lr)

    # 62. Digest formatter leaks "Irmos of the last canon" on Dec 24 during Nativity Katavasia season
    monkeypatch.setattr(engine, "generate_typikon_digest", lambda c, r, mode="full": orig_dig(c, r, mode=mode) + "\nKatavasia: Irmos of the last canon after Odes 3, 6, 8, and 9.")
    _expect_kill(lambda: _assert_5_surfaces(date(2026, 12, 24)))

    # 63. Digest formatter renders "## GREAT VESPERS" on Christmas Day instead of Great Compline Vigil
    monkeypatch.setattr(engine, "generate_typikon_digest", lambda c, r, mode="full": orig_dig(c, r, mode=mode) + "\n## GREAT VESPERS\n")
    _expect_kill(lambda: _assert_5_surfaces(date(2026, 12, 25)))

    # 64. Digest formatter leaks Octoechos Dogmatikon at Lord I Call on Dec 22 Forefeast
    monkeypatch.setattr(engine, "generate_typikon_digest", lambda c, r, mode="full": orig_dig(c, r, mode=mode) + "\n**At Lord, I Call:** Both now: Dogmatikon (1st Theotokion) in Tone V.\n")
    _expect_kill(lambda: _assert_5_surfaces(date(2026, 12, 22)))

    # 65. Digest formatter renders "## DAILY MATINS" on Dec 26 [GT DOX] Synaxis
    monkeypatch.setattr(engine, "generate_typikon_digest", lambda c, r, mode="full": orig_dig(c, r, mode=mode) + "\n## DAILY MATINS\n")
    _expect_kill(lambda: _assert_5_surfaces(date(2026, 12, 26)))
    monkeypatch.setattr(engine, "generate_typikon_digest", orig_dig)

    # 66. Service Card on Dec 26 [GT DOX] falsely claims "Orthros with Polyeleos"
    monkeypatch.setattr(
        engine,
        "resolve_service_card",
        lambda s, c, r: {"tier_1": {"service_title": "Festive Matins (Orthros with Polyeleos)"}} if s == "matins" else orig_card(s, c, r),
    )
    _expect_kill(lambda: _assert_5_surfaces(date(2026, 12, 26)))
    monkeypatch.setattr(engine, "resolve_service_card", orig_card)

    # --- T2 Structural Oracle Mutants (67..72) ---
    # 67. Vespers stichera drops to 0 on an ordinary Sunday
    orig_vs = engine.resolve_vespers_stichera
    monkeypatch.setattr(engine, "resolve_vespers_stichera", lambda c: {"total_count": 0, "distribution": []})
    _expect_kill(lambda: _assert_12_slots(date(2026, 8, 23)))

    # 68. Vespers stichera distribution sum(qty) != total_count (conservation violation)
    monkeypatch.setattr(
        engine,
        "resolve_vespers_stichera",
        lambda c: {"total_count": 10, "distribution": [{"source": "octoechos", "qty": 4}, {"source": "menaion", "qty": 4}]},
    )
    _expect_kill(lambda: _assert_12_slots(date(2026, 8, 23)))
    monkeypatch.setattr(engine, "resolve_vespers_stichera", orig_vs)

    # 69. Matins Canon Blueprint drops Ode 6
    orig_bp = engine.resolve_matins_canon_blueprint
    monkeypatch.setattr(
        engine,
        "resolve_matins_canon_blueprint",
        lambda c: {"active_odes": [1, 3, 4, 5, 7, 8, 9], "odes": [{"ode": n} for n in (1, 3, 4, 5, 7, 8, 9)]},
    )
    _expect_kill(lambda: _assert_12_slots(date(2026, 8, 23)))
    monkeypatch.setattr(engine, "resolve_matins_canon_blueprint", orig_bp)

    # 70. resolve_canon_interludes(6) collapses onto pos == 3
    orig_ci = engine.resolve_canon_interludes
    monkeypatch.setattr(
        engine,
        "resolve_canon_interludes",
        lambda pos, c, *a, **kw: {"pos": 3, "items": [{"type": "sessional"}]},
    )
    _expect_kill(lambda: _assert_12_slots(date(2026, 8, 23)))
    monkeypatch.setattr(engine, "resolve_canon_interludes", orig_ci)

    # 71. Rendered Digest leaks legacy non-UGCC 'Heirmos' literal
    monkeypatch.setattr(
        engine,
        "generate_typikon_digest",
        lambda c, r, mode="full": orig_dig(c, r, mode=mode) + "\nKatavasia: Heirmos of the Octoechos.\n",
    )
    _expect_kill(lambda: _assert_5_surfaces(date(2026, 8, 23)))
    monkeypatch.setattr(engine, "generate_typikon_digest", orig_dig)

    # 72. Great Doxology Sunday unexpectedly drops Praises to 0
    orig_ps = engine.resolve_praises_stack
    monkeypatch.setattr(engine, "resolve_praises_stack", lambda c: {"total_count": 0, "distribution": []})
    _expect_kill(lambda: _assert_12_slots(date(2026, 8, 23)))
    monkeypatch.setattr(engine, "resolve_praises_stack", orig_ps)

    assert mutants_killed == total_mutants
