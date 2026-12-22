# -*- coding: utf-8 -*-
"""
HD-08 Canonical Audit Regression Locks (12 Canonical Anchors + A1-A3 + 1966 UGCC Fasting).

Locks every P0_RUBRIC, P1_RUBRIC, and A1-A3 fix verified against the 2010 Lviv Typikon
(Final_Dolnytsky_*.md) prior to NORMATIVE_GOLDEN promotion.
"""

from __future__ import annotations

import json
import re
from datetime import date

import pytest

from engine import RuthenianEngine
from engine.ir_schema import build_resolved_day_ast


RAW_SNAKE_RE = re.compile(r"\b[a-z]+_[a-z_]+\b")


@pytest.fixture(scope="module")
def eng() -> RuthenianEngine:
    return RuthenianEngine()


def _resolve_ast(eng: RuthenianEngine, dt: date, temple_feast_date: str | None = None) -> tuple[dict, dict, dict, str]:
    ctx = eng.get_liturgical_context(dt)
    if temple_feast_date:
        ctx["temple_feast_date"] = temple_feast_date
        ctx["is_temple_feast"] = True
    rub = eng.resolve_rubrics(ctx)
    digest = eng.generate_typikon_digest(ctx, rub, mode="quick_reference")
    fasting = eng.resolve_fasting_rule(ctx, rub)
    vestment = eng.resolve_vestment_color(ctx, rub)
    kat = eng.resolve_katavasia(ctx)
    ast = build_resolved_day_ast(
        engine=eng,
        context=ctx,
        rubrics=rub,
        digest=digest,
        booklet=None,
        fasting=fasting,
        vestment=vestment,
        katavasia=kat,
    )
    return ctx, rub, ast, digest


def test_a1_a2_a3_zero_regressions_across_all_12_anchors(eng: RuthenianEngine):
    anchors = [
        (date(2026, 4, 5), None),   # 01 Pascha
        (date(2026, 4, 3), None),   # 02 Great Friday
        (date(2026, 3, 29), None),  # 03 Palm Sunday
        (date(2026, 5, 24), None),  # 04 Pentecost
        (date(2026, 12, 25), None), # 05 Nativity
        (date(2026, 1, 6), None),   # 06 Theophany
        (date(2026, 3, 25), None),  # 07 Annunciation (Lenten Wed)
        (date(2026, 8, 6), None),   # 08 Transfiguration
        (date(2026, 8, 15), None),  # 09 Dormition
        (date(2026, 10, 18), None), # 10 Ordinary Sun + St. Luke [POL]
        (date(2026, 8, 7), None),   # 11 Weekday Afterfeast Fri
        (date(2026, 12, 6), "12-06"), # 12 Temple Feast on Sun (St. Nicholas)
    ]
    for dt, temple in anchors:
        _, _, ast, _ = _resolve_ast(eng, dt, temple)
        # A1: Zero raw snake_case tokens in ode_interludes
        for k, v in ast["ode_interludes"].items():
            assert not RAW_SNAKE_RE.search(str(v)), f"{dt} ode_interludes.{k} leaked raw token: {v!r}"
        # A2: Zero 'Heirmos' spelling in katavasia_policy
        assert "heirmos" not in json.dumps(ast["katavasia_policy"]).lower(), f"{dt} leaked Heirmos in katavasia_policy"
        # A3: Non-empty fasting_summary on all anchors
        assert ast["fasting_summary"].strip(), f"{dt} emitted empty fasting_summary"


def test_p0_anchor_01_pascha_ode3_hypakoe_and_ode6_verses(eng: RuthenianEngine):
    _, _, ast, _ = _resolve_ast(eng, date(2026, 4, 5))
    assert "Hypakoe" in ast["ode_interludes"]["ode_3"]
    assert "Sessional" not in ast["ode_interludes"]["ode_3"]
    assert "Resurrection of Christ" in ast["ode_interludes"]["ode_6"]
    assert "Jesus having risen" in ast["ode_interludes"]["ode_6"]
    assert "1966 UGCC Norms" in ast["fasting_summary"]


def test_p0_anchor_02_great_friday_3ode_canon_typika_violet_fasting(eng: RuthenianEngine):
    _, _, ast, digest = _resolve_ast(eng, date(2026, 4, 3))
    assert "3-ode canon" in ast["ode_interludes"]["ode_3"]
    assert "Ode V" in ast["ode_interludes"].get("ode_5", "")
    assert "3-ode canon" in ast["ode_interludes"]["ode_6"]
    assert "Violet" in ast["vestment_line"]
    assert "Black" not in ast["vestment_line"]
    assert "meat and dairy" in ast["fasting_summary"].lower()
    assert "complete abstinence from food" not in ast["fasting_summary"].lower()
    section_titles = [s["title"] for s in ast["sections"]]
    assert any("TYPIKA" in t.upper() for t in section_titles), f"Missing Typika section: {section_titles}"
    assert "Irmos" in ast["katavasia_policy"]["incipit"]


def test_p0_anchor_03_palm_sunday_and_04_pentecost_vigil_and_tone(eng: RuthenianEngine):
    ctx_palm, rub_palm, ast_palm, _ = _resolve_ast(eng, date(2026, 3, 29))
    assert ctx_palm["tone"] is None
    assert ast_palm["service_combination"]["is_all_night_vigil"] is True
    assert "All-Night Vigil" in ast_palm["service_combination"]["label"]
    assert "without Litiya" not in ast_palm["service_combination"]["label"]
    assert rub_palm["variables"].get("has_litiya") is True

    ctx_pent, _, ast_pent, _ = _resolve_ast(eng, date(2026, 5, 24))
    assert ctx_pent["tone"] is None
    assert ast_pent["service_combination"]["is_all_night_vigil"] is True
    assert "All-Night Vigil" in ast_pent["service_combination"]["label"]
    assert "Kneeling Vespers" in ast_pent["service_combination"]["label"]


def test_p0_anchor_07_lenten_wed_annunciation_great_compline_vigil_and_katavasia(eng: RuthenianEngine):
    _, rub, ast, _ = _resolve_ast(eng, date(2026, 3, 25))
    assert rub["overrides"].get("compline_type") == "great_compline_vigil"
    assert ast["service_combination"]["is_all_night_vigil"] is True
    assert "Great Compline" in ast["service_combination"]["label"]
    section_titles = [s["title"] for s in ast["sections"]]
    assert any("GREAT COMPLINE" in t.upper() for t in section_titles), f"Missing Great Compline: {section_titles}"
    assert "three-ode canon" in ast["katavasia_policy"]["incipit"].lower()


def test_p1_anchors_05_06_09_great_feasts_ode3_hypakoe(eng: RuthenianEngine):
    for dt, tone_str in [
        (date(2026, 12, 25), "Tone VIII"),
        (date(2026, 1, 6), "Tone V"),
        (date(2026, 8, 15), "Tone VIII"),
    ]:
        _, _, ast, _ = _resolve_ast(eng, dt)
        assert "Hypakoe" in ast["ode_interludes"]["ode_3"], f"{dt} Ode III: {ast['ode_interludes']['ode_3']}"
        assert tone_str in ast["ode_interludes"]["ode_3"], f"{dt} Ode III tone: {ast['ode_interludes']['ode_3']}"


def test_p0_anchor_11_afterfeast_fri_fasting_and_katavasia_incipit(eng: RuthenianEngine):
    _, _, ast, _ = _resolve_ast(eng, date(2026, 8, 7))
    # P0: Friday in Dormition Fast / ordinary Friday -> abstinence from meat (no fake afterfeast relaxation)
    assert "abstinence from meat" in ast["fasting_summary"].lower()
    assert "afterfeast relaxation" not in ast["fasting_summary"].lower()
    # P1: irmos_last_canon must not conflate seasonal Transfiguration incipit
    assert ast["katavasia_policy"]["katavasia_id"] == "irmos_last_canon"
    assert "people of israel" not in ast["katavasia_policy"]["incipit"].lower()
    assert "last canon" in ast["katavasia_policy"]["incipit"].lower()


def test_p1_anchor_12_sunday_temple_vigil_suppresses_compline_and_has_two_sessionals(eng: RuthenianEngine):
    _, _, ast, _ = _resolve_ast(eng, date(2026, 12, 6), temple_feast_date="12-06")
    assert ast["service_combination"]["is_all_night_vigil"] is True
    section_titles = [s["title"].upper() for s in ast["sections"]]
    assert not any("COMPLINE" in t for t in section_titles), f"Vigil emitted Compline: {section_titles}"
    assert not any("MIDNIGHT" in t for t in section_titles), f"Vigil emitted Midnight Office: {section_titles}"
    assert "2nd Sessional" in ast["ode_interludes"]["ode_3"]


def test_2010_lviv_typikon_1966_ugcc_fasting_norms(eng: RuthenianEngine):
    # Clean Monday & Great Friday -> meat and dairy
    for dt in (date(2026, 2, 16), date(2026, 4, 3)):
        f = eng.resolve_fasting_rule(eng.get_liturgical_context(dt))
        assert f["type"] == "strict_fast"
        assert "1966 UGCC Norms" in f["citation"]
    # Dec 24, Jan 5, Aug 29, Sep 14 -> fast_single_meal
    for dt in (date(2026, 12, 24), date(2026, 1, 5), date(2026, 8, 29), date(2026, 9, 14)):
        f = eng.resolve_fasting_rule(eng.get_liturgical_context(dt))
        assert f["type"] == "fast_single_meal"
        assert "1966 UGCC Norms" in f["citation"]
    # Zero fabricated "Dolnytsky Appendix" citations
    for dt in (date(2026, 3, 28), date(2026, 3, 29), date(2026, 4, 3), date(2026, 8, 6), date(2026, 8, 7), date(2026, 12, 6)):
        f = eng.resolve_fasting_rule(eng.get_liturgical_context(dt))
        assert "Dolnytsky Appendix" not in f.get("citation", "")


def test_normative_golden_12_anchor_fingerprint_lock(eng: RuthenianEngine):
    import hashlib
    from pathlib import Path

    golden_path = Path("reports/audit_results/helium_365_35_normative_golden.json")
    assert golden_path.is_file(), "Missing immutable NORMATIVE_GOLDEN artifact"
    golden = json.loads(golden_path.read_text(encoding="utf-8"))
    assert golden.get("oracle_status") == "NORMATIVE_GOLDEN"
    assert golden.get("promotion_receipt", {}).get("canonical_anchors_verified") == 12
    assert golden.get("matrix_counts", {}).get("unique_dates_total") == 651
    assert golden.get("oracle_parity", {}).get("total_violations") == 0
    assert golden.get("playwright_dom_24", {}).get("pass") is True

    fps = golden["fingerprints"]
    anchor_dates = [
        "2026-04-05", "2026-04-03", "2026-03-29", "2026-05-24",
        "2026-12-25", "2026-01-06", "2026-03-25", "2026-08-06",
        "2026-08-15", "2026-10-18", "2026-08-07", "2026-12-06",
    ]
    for ds in anchor_dates:
        assert ds in fps, f"Anchor {ds} missing from NORMATIVE_GOLDEN fingerprints"
        ctx = eng.get_liturgical_context(date.fromisoformat(ds))
        rub = eng.resolve_rubrics(ctx)
        digest = eng.generate_typikon_digest(ctx, rub, mode="full")
        live_sha16 = hashlib.sha256(digest.encode("utf-8")).hexdigest()[:16]
        assert live_sha16 == fps[ds]["digest_sha256_16"], (
            f"NORMATIVE_GOLDEN drift on {ds}: live={live_sha16} != golden={fps[ds]['digest_sha256_16']}"
        )

