import pytest
from datetime import date
from ruthenian_engine import RuthenianEngine


@pytest.fixture(scope="module")
def engine():
    return RuthenianEngine()


class TestSeasonalKatavasiaPerOdeCycles:
    def test_meatfare_sunday_returns_8_distinct_per_ode_heirmoi(self, engine):
        ctx = engine.get_liturgical_context(date(2026, 2, 8))
        kat = engine.resolve_katavasia(ctx)
        assert kat["katavasia_id"] == "katavasia_meatfare"
        assert "odes" in kat, "resolve_katavasia() must return per-ode 'odes' map"
        odes = kat["odes"]
        for ode in (1, 3, 4, 5, 6, 7, 8, 9):
            assert str(ode) in odes or ode in odes, f"Missing Ode {ode} in Meatfare katavasia"
        o1 = odes.get("1") or odes.get(1)
        o3 = odes.get("3") or odes.get(3)
        o9 = odes.get("9") or odes.get(9)
        assert o1["incipit"] != o3["incipit"]
        assert o1["incipit"] != o9["incipit"]
        assert "helper" in o1["incipit"].lower()
        assert "establish" in o3["incipit"].lower() or "rock" in o3["incipit"].lower()

    def test_general_marian_nativity_pascha_pentecost_have_8_distinct_odes(self, engine):
        cases = [
            (date(2026, 7, 12), "i_will_open_my_mouth", "open"),
            (date(2025, 12, 25), "katavasia_nativity", "born"),
            (date(2026, 4, 5), "katavasia_pascha", "resurrection"),
            (date(2026, 5, 24), "katavasia_pentecost", "divine"),
        ]
        for dt, exp_id, o1_kw in cases:
            ctx = engine.get_liturgical_context(dt)
            kat = engine.resolve_katavasia(ctx)
            assert kat["katavasia_id"] == exp_id, f"{dt}: got {kat['katavasia_id']}"
            odes = kat.get("odes", {})
            assert len(odes) >= 8, f"{dt} ({exp_id}): expected >=8 odes, got {len(odes)}"
            incipits = [ (odes.get(str(o)) or odes.get(o))["incipit"] for o in (1, 3, 4, 5, 6, 7, 8, 9) ]
            assert len(set(incipits)) == 8, f"{dt} ({exp_id}): duplicate incipits across Odes 1..9: {incipits}"
            assert o1_kw in incipits[0].lower()

    def test_resolve_matins_canon_blueprint_includes_per_ode_katavasia_and_ode8_refrain(self, engine):
        ctx = engine.get_liturgical_context(date(2026, 2, 8))
        bp = engine.resolve_matins_canon_blueprint(ctx)
        odes_by_num = {o["ode_number"]: o for o in bp["odes"]}
        assert odes_by_num[1]["closing_katavasia"]["ode_incipit"] != odes_by_num[3]["closing_katavasia"]["ode_incipit"]
        assert odes_by_num[1]["closing_katavasia"]["ode_incipit"] != odes_by_num[9]["closing_katavasia"]["ode_incipit"]
        assert odes_by_num[8].get("pre_katavasia_refrain"), "Ode 8 must include Dolnytsky 1.5.1 praise refrain"
        assert "praise" in odes_by_num[8]["pre_katavasia_refrain"].lower()

    def test_full_digest_renders_distinct_ode_katavasia_incipits_and_ode8_refrain(self, engine):
        ctx = engine.get_liturgical_context(date(2026, 2, 8))
        rub = engine.resolve_rubrics(ctx)
        md = engine.generate_typikon_digest(ctx, rub, mode="full")
        assert '*End of Ode I:* Katavasia (Ode I, Tone VI):' in md
        assert '*End of Ode III:* Katavasia (Ode III, Tone VI):' in md
        assert '*End of Ode IX:* Katavasia (Ode IX, Tone VI):' in md
        assert 'We praise, we bless, and we worship the Lord' in md
        # Ode I and Ode III must NOT print the exact same Ode text
        ode1_line = next(l for l in md.splitlines() if "*End of Ode I:*" in l)
        ode3_line = next(l for l in md.splitlines() if "*End of Ode III:*" in l)
        assert ode1_line.split(":", 2)[-1].strip() != ode3_line.split(":", 2)[-1].strip()

    def test_daily_matins_no_duplicate_katavasia_lines(self, engine):
        # Ordinary weekday (e.g. 2026-07-08 Wednesday, rank 5)
        ctx = engine.get_liturgical_context(date(2026, 7, 8))
        rub = engine.resolve_rubrics(ctx)
        md = engine.generate_typikon_digest(ctx, rub, mode="full")
        kat_lines = [l for l in md.splitlines() if "Katavasia" in l and "Ode" in l]
        # Should not emit duplicate lines for Ode 3, 6, 8, 9
        ode3_lines = [l for l in md.splitlines() if "Ode III" in l and "Katavasia" in l]
        assert len(ode3_lines) <= 1, f"Duplicate Ode 3 Katavasia lines: {ode3_lines}"
