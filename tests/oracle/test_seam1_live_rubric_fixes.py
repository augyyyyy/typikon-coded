"""
Stage 5 (Plan P5 Stage B1) — Seam-1 Live Body-Rubric & Temple-Case Regression Suite.

Covers all 5 live Seam-1 body-rubric defect chains grounded in the authoritative
2010 Lviv Typikon Ukrainian witness (with 1899 Dolnytsky foil for verified print typos):
  1. W2A4-02 (Palm Sunday): has_litiya=True, no 'without Litiya' label, 10 Vespers stichera
  2. W2B4-03 (Pre-Lenten Temple Litiya case_3): Praises (not Aposticha)
  3. W2B4-04 + D3 (Temple Cross-Veneration & 5th Week):
     - 3rd Sun of Lent (-28, dow=0) -> case_10 (liturgy_basil)
     - Cross-Veneration Wed (-25, dow=3) -> case_14 (liturgy_presanctified)
     - 5th Week Wed (-18, dow=3) -> case_15 (liturgy_presanctified)
     - 5th Week Thu (-17, dow=4) -> case_16 (liturgy_presanctified)
  4. W2B4-02 (Temple Apodosis Vespers): Resurrectional Theotokion clause +
     troparia_end_if_lord_or_theotokos_temple, no doubled 'Glory:'
  5. W2B4-06 + D1 (1901 Metropolitan Great Doxology Decrees):
     Oct 14 (Ven. Paraskeva of Serbia) & Oct 28 (Martyr Paraskeva of Iconium) ->
     rank_doxology, great_doxology, great_matins
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from engine import RuthenianEngine
from engine.ir_schema import build_resolved_day_ast

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def shared_engine() -> RuthenianEngine:
    return RuthenianEngine()


def test_w2a4_02_palm_sunday_litiya_and_ten_vespers_stichera(shared_engine: RuthenianEngine):
    """Palm Sunday (2026-03-29, pascha_offset=-7): Litiya active, 10 Vespers stichera, no 'without Litiya'."""
    d = date(2026, 3, 29)
    ctx = shared_engine.get_liturgical_context(d)
    rub = shared_engine.resolve_rubrics(ctx)
    digest = shared_engine.generate_typikon_digest(ctx, rub, mode="full")
    ast = build_resolved_day_ast(shared_engine, ctx, rub, digest)

    variables = rub.get("variables", {})
    assert ctx["pascha_offset"] == -7
    assert variables.get("vespers_type") == "great_vespers_vigil"
    assert variables.get("is_all_night_vigil") is True
    assert variables.get("has_litiya") is True
    assert variables.get("has_afterfeast") is False

    label = ast["service_combination"]["label"]
    assert "All-Night Vigil" in label
    assert "without Litiya" not in label

    stichera_dist = variables.get("vespers_stichera_distribution", {})
    assert stichera_dist.get("total_count") == 10
    assert sum(int(item.get("qty", 0)) for item in stichera_dist.get("distribution", [])) == 10


def test_w2b4_03_pre_lenten_temple_litiya_praises_not_aposticha():
    """Pre-Lenten Temple Litiya (case_3) takes stichera from Praises, not Aposticha (2010 Lviv Part 5)."""
    data = json.loads((REPO_ROOT / "json_db" / "02d_logic_temple.json").read_text(encoding="utf-8"))
    litiya = data["specific_cases"]["case_3"]["overrides"]["great_vespers"]["litiya"]
    stichera_0 = litiya["stichera"][0]
    both_now = litiya["both_now"]

    assert "Praises" in stichera_0
    assert "Aposticha" not in stichera_0
    assert "Praises" in both_now
    assert "Aposticha" not in both_now


def test_w2b4_02_temple_apodosis_vespers_no_doubled_glory():
    """Temple Apodosis Vespers restores Resurrectional Theotokion & Lord/Theotokos temple clause (1899 foil)."""
    data = json.loads((REPO_ROOT / "json_db" / "02d_logic_temple.json").read_text(encoding="utf-8"))
    vespers = data["system_settings"]["apodosis_rule"]["vespers"]
    troparia_end = vespers["troparia_end"]

    assert "Resurrectional Theotokion" in troparia_end
    assert troparia_end.count("Glory") == 1
    assert "troparia_end_if_lord_or_theotokos_temple" in vespers
    assert "Glory, Both now" in vespers["troparia_end_if_lord_or_theotokos_temple"]


@pytest.mark.parametrize(
    "d,expected_offset,expected_dow,expected_case,expected_liturgy",
    [
        (date(2026, 3, 8), -28, 0, "case_10", "liturgy_basil"),
        (date(2026, 3, 11), -25, 3, "case_14", "liturgy_presanctified"),
        (date(2026, 3, 18), -18, 3, "case_15", "liturgy_presanctified"),
        (date(2026, 3, 19), -17, 4, "case_16", "liturgy_presanctified"),
    ],
)
def test_w2b4_04_and_d3_temple_cross_veneration_and_5th_week_cases(
    shared_engine: RuthenianEngine,
    d: date,
    expected_offset: int,
    expected_dow: int,
    expected_case: str,
    expected_liturgy: str,
):
    """Verify resolve_temple_case() routing for Cross-Veneration Sun/Wed and 5th-Week Wed/Thu."""
    ctx = shared_engine.get_liturgical_context(d)
    assert ctx["pascha_offset"] == expected_offset
    assert ctx["day_of_week"] == expected_dow

    case_id, case_obj = shared_engine.resolve_temple_case(ctx)
    assert case_id == expected_case
    assert case_obj is not None
    if expected_case == "case_14":
        assert case_obj.get("liturgy_type") == expected_liturgy
        assert case_obj.get("variables", {}).get("liturgy_type") == expected_liturgy
        assert "Wednesday" in case_obj.get("title", "")


@pytest.mark.parametrize("d", [date(2026, 10, 14), date(2026, 10, 28)])
def test_w2b4_06_1901_metropolitan_great_doxology_decrees(shared_engine: RuthenianEngine, d: date):
    """1901 Metropolitan Great Doxology decrees: Oct 14 & Oct 28 are rank_doxology + great_matins + great_doxology."""
    ctx = shared_engine.get_liturgical_context(d)
    rub = shared_engine.resolve_rubrics(ctx)
    variables = rub.get("variables", {})

    assert variables.get("rank") == "rank_doxology"
    assert variables.get("doxology_type") == "great_doxology"
    assert variables.get("matins_type") == "great_matins"
