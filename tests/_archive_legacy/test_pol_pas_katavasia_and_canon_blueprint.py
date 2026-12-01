"""
Double-Blind TDD Suite for CL-POL-PAS-PARISH-ADMIN-SYNC:
- Dolnytsky Part V (ll. 244-273) 4 Seasonal Katavasia Boundaries
- Dolnytsky Part III §3.6.3 (ll. 2426-2448) Feb 3-9 Meeting Apodosis & Meatfare Remediation
- Canonical resolve_matins_canon_blueprint() (Stage III metadata contract)
- POL-PAS-04 4-Season Ordinary context fields
- Digest mode='full' & mode='maximalist' Katavasia rendering + Gate 34 positive check
"""

import json
from datetime import date
from pathlib import Path
from unittest.mock import patch

import pytest

from ruthenian_engine import RuthenianEngine
from scripts.service_day_multi_auditor import ServiceDayMultiAuditor


@pytest.fixture(scope="module")
def engine():
    return RuthenianEngine()


class TestDolnytskyPartVKatavasiaBoundaries:
    """Enforces Dolnytsky Part V (ll. 244-273) across all 4 CL-POL-PAS-PARISH-ADMIN-SYNC boundaries."""

    def test_boundary_1_meeting_window_and_dolnytsky_3_6_3_apodosis(self, engine):
        # 1. 2026-02-01: Prodigal Son (-63) inside Jan 15 - Feb 9 -> Meeting (Tone 3), after_each_ode
        ctx_0201 = engine.get_liturgical_context(date(2026, 2, 1))
        kat_0201 = engine.resolve_katavasia(ctx_0201)
        assert kat_0201["katavasia_id"] == "katavasia_meeting"
        assert kat_0201["tone"] == 3
        assert kat_0201["frequency"] == "after_each_ode"

        # 2. 2026-02-06: Meatfare Friday -> Apodosis of Meeting (Dolnytsky §3.6.3 Row 1)
        ctx_0206 = engine.get_liturgical_context(date(2026, 2, 6))
        assert ctx_0206.get("is_meeting_afterfeast") is False or ctx_0206.get("period") == "apodosis"

        # 3. 2026-02-08: Meatfare Sunday (-56) -> Post-Apodosis! No phantom Meeting Afterfeast, Tone 6 Meatfare Katavasia
        ctx_0208 = engine.get_liturgical_context(date(2026, 2, 8))
        rub_0208 = engine.resolve_rubrics(ctx_0208)
        assert rub_0208.get("variables", {}).get("is_afterfeast") is False
        assert ctx_0208.get("is_meeting_afterfeast") is False
        assert "AFTERFEAST OF THE ENCOUNTER" not in str(rub_0208.get("variables", {}).get("title", "")).upper()
        kat_0208 = engine.resolve_katavasia(ctx_0208)
        assert kat_0208["katavasia_id"] == "katavasia_meatfare"
        assert kat_0208["tone"] == 6
        assert kat_0208["frequency"] == "after_each_ode"
        assert kat_0208["after_odes"] == [1, 2, 3, 4, 5, 6, 7, 8, 9]

        # 4. 2024-02-04: Meatfare Sunday on Feb 4 (Meeting was Wed Feb 2 -> Apodosis Cheesefare Tue Feb 6)
        #    Retains active Meeting Afterfeast + Meatfare Katavasia Tone 6 (Dolnytsky §3.6.3.I l. 2370)
        #    NOTE: In 2024 Gregorian Pascha is Mar 31, so 2024-02-04 is -56
        ctx_2024 = engine.get_liturgical_context(date(2024, 2, 4))
        assert ctx_2024["pascha_offset"] == -56
        assert ctx_2024.get("is_meeting_afterfeast") is True
        kat_2024 = engine.resolve_katavasia(ctx_2024)
        assert kat_2024["katavasia_id"] == "katavasia_meatfare"
        assert kat_2024["tone"] == 6
        assert kat_2024["frequency"] == "after_each_ode"

        # 5. 2059-02-02: Meatfare Sunday ON Feb 2 Feast of the Meeting -> Feast governs (Tone 3)!
        ctx_2059 = engine.get_liturgical_context(date(2059, 2, 2))
        assert ctx_2059["pascha_offset"] == -56
        kat_2059 = engine.resolve_katavasia(ctx_2059)
        assert kat_2059["katavasia_id"] == "katavasia_meeting"
        assert kat_2059["tone"] == 3
        assert kat_2059["frequency"] == "after_each_ode"

        # 6. 2027-02-07: Cheesefare Sunday (-49) inside Feb 1-9 -> Meeting Tone 3
        ctx_2027 = engine.get_liturgical_context(date(2027, 2, 7))
        assert ctx_2027["pascha_offset"] == -49
        kat_2027 = engine.resolve_katavasia(ctx_2027)
        assert kat_2027["katavasia_id"] == "katavasia_meeting"
        assert kat_2027["tone"] == 3

    def test_boundary_2_triodion_sundays_after_each_ode(self, engine):
        # 2026 Gregorian Pascha = Apr 5
        expected = [
            (date(2026, 2, 15), -49, "katavasia_cheesefare", 6),
            (date(2026, 2, 22), -42, "katavasia_orthodoxy", 4),
            (date(2026, 3, 1), -35, "i_will_open_my_mouth", 4),
            (date(2026, 3, 8), -28, "katavasia_cross", 1),
            (date(2026, 3, 15), -21, "i_will_open_my_mouth", 4),
            (date(2026, 3, 22), -14, "i_will_open_my_mouth", 4),
            (date(2026, 3, 28), -8, "katavasia_lazarus", 8),
            (date(2026, 3, 29), -7, "katavasia_palm_sunday", 4),
        ]
        for dt, exp_off, exp_id, exp_tone in expected:
            ctx = engine.get_liturgical_context(dt)
            assert ctx["pascha_offset"] == exp_off
            kat = engine.resolve_katavasia(ctx)
            assert kat["katavasia_id"] == exp_id, f"{dt}: got {kat['katavasia_id']}"
            assert kat["tone"] == exp_tone, f"{dt}: got tone {kat['tone']}"
            assert kat["frequency"] == "after_each_ode", f"{dt}: got {kat['frequency']}"
            assert kat["after_odes"] == [1, 2, 3, 4, 5, 6, 7, 8, 9]

    def test_boundary_3_pentecost_soul_saturday_and_ascension_tone(self, engine):
        ctx_sat = engine.get_liturgical_context(date(2026, 5, 23))
        assert ctx_sat["pascha_offset"] == 48
        kat_sat = engine.resolve_katavasia(ctx_sat)
        assert kat_sat["katavasia_id"] == "katavasia_sat_of_pentecost"
        assert kat_sat["tone"] == 8
        assert kat_sat["frequency"] == "after_each_ode"
        assert kat_sat["after_odes"] == [1, 2, 3, 4, 5, 6, 7, 8, 9]

        # Ascension (May 14, 2026 = +39): Dolnytsky Part V l. 268 prescribes Pentecost Tone 4 ("Divine")
        ctx_asc = engine.get_liturgical_context(date(2026, 5, 14))
        kat_asc = engine.resolve_katavasia(ctx_asc)
        assert kat_asc["katavasia_id"] == "katavasia_pentecost"
        assert kat_asc["tone"] == 4

    def test_boundary_4_transfiguration_aug_7_to_13_inclusive(self, engine):
        expected = [
            (date(2026, 8, 2), ("katavasia_exaltation", "katavasia_cross"), 8, "after_each_ode"),
            (date(2026, 8, 6), ("katavasia_exaltation", "katavasia_cross"), 8, "after_each_ode"),
            (date(2026, 8, 7), ("katavasia_transfiguration",), 4, "limited_odes"),
            (date(2026, 8, 9), ("katavasia_transfiguration",), 4, "after_each_ode"),
            (date(2026, 8, 13), ("katavasia_transfiguration",), 4, "after_each_ode"),
            (date(2026, 8, 14), ("katavasia_dormition",), 1, "limited_odes"),
            (date(2026, 8, 15), ("katavasia_dormition",), 1, "after_each_ode"),
            (date(2026, 8, 24), ("katavasia_exaltation", "katavasia_cross"), 8, "limited_odes"),
            (date(2026, 8, 30), ("katavasia_exaltation", "katavasia_cross"), 8, "after_each_ode"),
        ]
        for dt, exp_ids, exp_tone, exp_freq in expected:
            ctx = engine.get_liturgical_context(dt)
            kat = engine.resolve_katavasia(ctx)
            assert kat.get("seasonal_katavasia_id") in exp_ids or kat["katavasia_id"] in exp_ids, f"{dt}: got {kat}"
            assert (kat.get("seasonal_tone") or kat.get("tone")) == exp_tone, f"{dt}: got {kat}"
            assert kat["frequency"] == exp_freq, f"{dt}: got {kat['frequency']}"


class TestPolPas04AndCanonBlueprint:
    """Verifies POL-PAS-04 4-season ordinary metadata & canonical Stage III Matins blueprint."""

    def test_pol_pas_04_ordinary_season_boundaries(self, engine):
        cases = [
            # Early Pascha (2026 Apr 5 -> Publican & Pharisee is Jan 25 = -70):
            # Season IV holds through Feb 2 inclusive!
            (date(2026, 1, 25), 4, "season_4_winter_nativity_theophany"),
            (date(2026, 2, 2), 4, "season_4_winter_nativity_theophany"),
            (date(2026, 2, 3), 1, "season_1_triodion_lent"),
            (date(2026, 4, 12), 2, "season_2_pentecostarion_paschaltide"),
            (date(2026, 5, 31), 3, "season_3_post_pentecost_octoechos"),  # All Saints (+56 is Pentecost+7? Wait: All Saints is +56!)
            (date(2026, 7, 12), 3, "season_3_post_pentecost_octoechos"),
            (date(2026, 11, 14), 3, "season_3_post_pentecost_octoechos"),
            (date(2026, 11, 15), 4, "season_4_winter_nativity_theophany"),
            # Late Pascha (2025 Apr 20 -> Publican & Pharisee is Feb 9): Feb 5 is ordinary -> Season III
            (date(2025, 2, 5), 3, "season_3_post_pentecost_octoechos"),
        ]
        for dt, exp_idx, exp_id in cases:
            if dt == date(2026, 5, 31):
                # 2026-05-31 is +56 (All Saints Sunday, still Season II); 2026-06-01 (+57) is Season III
                ctx_56 = engine.get_liturgical_context(date(2026, 5, 31))
                assert ctx_56["ordinary_season_index"] == 2
                assert ctx_56["ordinary_season_id"] == "season_2_pentecostarion_paschaltide"
                ctx_57 = engine.get_liturgical_context(date(2026, 6, 1))
                assert ctx_57["ordinary_season_index"] == 3
                assert ctx_57["ordinary_season_id"] == "season_3_post_pentecost_octoechos"
                continue
            ctx = engine.get_liturgical_context(dt)
            assert ctx.get("ordinary_season_index") == exp_idx, f"{dt}: got {ctx.get('ordinary_season_index')}"
            assert ctx.get("ordinary_season_id") == exp_id, f"{dt}: got {ctx.get('ordinary_season_id')}"
            assert ctx.get("ordinary_season_label")

    def test_resolve_matins_canon_blueprint_canonical_stage3_contract(self, engine):
        # Sunday Meatfare (2026-02-08)
        ctx_sun = engine.get_liturgical_context(date(2026, 2, 8))
        bp = engine.resolve_matins_canon_blueprint(ctx_sun)
        assert bp["canonical_stage"] == "stage_3_full"
        assert bp["active_odes"] == [1, 3, 4, 5, 6, 7, 8, 9]
        assert bp["katavasia"]["katavasia_id"] == "katavasia_meatfare"
        assert len(bp["odes"]) == 8
        ode3 = next(o for o in bp["odes"] if o["ode_number"] == 3)
        assert ode3["lead_irmos"]["irmos"] is True
        assert ode3["closing_katavasia"]["present"] is True
        assert ode3["closing_katavasia"]["katavasia_id"] == "katavasia_meatfare"
        assert ode3["post_ode_interlude"] is not None
        ode9 = next(o for o in bp["odes"] if o["ode_number"] == 9)
        assert ode9["magnificat"] is not None
        assert ode9["post_ode9_hymn"] is not None

        # Lenten Tuesday (2026-02-24, Clean Week Tuesday): Ode 2 active!
        ctx_tue = engine.get_liturgical_context(date(2026, 2, 24))
        bp_tue = engine.resolve_matins_canon_blueprint(ctx_tue)
        assert 2 in bp_tue["active_odes"]


class TestDigestKatavasiaAndMultiAuditorGate34:
    """Verifies mode='full', mode='maximalist', single-call caching, and Gate 34."""

    def test_full_digest_emits_katavasia_summary_and_per_ode_lines_once(self, engine):
        ctx = engine.get_liturgical_context(date(2026, 2, 8))
        rub = engine.resolve_rubrics(ctx)
        with patch.object(engine, "resolve_katavasia", wraps=engine.resolve_katavasia) as spy:
            md = engine.generate_typikon_digest(ctx, rub, mode="full")
            assert spy.call_count <= 1
        assert "Katavasia:" in md
        assert "He is my helper and protector" in md
        assert "Katavasia (Ode I, Tone VI)" in md or "Katavasia (Tone VI)" in md

    def test_maximalist_service_card_resolves_katavasia(self, engine):
        ctx = engine.get_liturgical_context(date(2026, 8, 9))
        rub = engine.resolve_rubrics(ctx)
        md = engine.generate_typikon_digest(ctx, rub, mode="maximalist")
        assert "The choirs of Israel" in md or "Katavasia" in md

    def test_gate34_catches_missing_katavasia_on_sunday(self, engine):
        auditor = ServiceDayMultiAuditor(2026)
        dt = date(2026, 2, 8)
        ctx = engine.get_liturgical_context(dt)
        rub = engine.resolve_rubrics(ctx)
        errs = auditor.gate34_katavasia_seasonal_matrix(
            dt, "Matins", ctx, rub, "## Matins\n**Canon:** Resurrection 4\n"
        )
        assert any("Katavasia" in e for e in errs)
