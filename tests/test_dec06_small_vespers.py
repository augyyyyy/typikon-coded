from datetime import date
import json
from pathlib import Path

from ruthenian_engine import RuthenianEngine
from typikon_digest_generator import TypikonDigestGenerator


def test_dec06_small_vespers_weekday_vigil_case07():
    engine = RuthenianEngine()
    ctx = engine.get_liturgical_context(date(2024, 12, 6))
    rub = engine.resolve_rubrics(ctx)

    sv_ctx = ctx.copy()
    sv_ctx["is_small_vespers"] = True
    sv_ctx["variables"] = rub.get("variables", {})

    res = engine.resolve_small_vespers_stichera(sv_ctx)
    assert res["total_count"] == 4
    assert res["distribution"] == [{"source": "menaion", "type": "saint", "qty": 4}]
    assert res["tone"] == 4
    assert res["podoben"] == "POD.T4.YAKO_DOBLYA"
    assert res["podoben_incipit_slavonic"] == "Яко добля"
    assert res["glory_tone"] == 6
    assert res["glory_incipit_slavonic"] == "Восія якоже слнце світлая память"
    assert res["both_now_incipit_slavonic"] == "Никтоже притікаяй к Тебі"
    assert len(res.get("witness_attestation", [])) == 3


def test_dec06_small_vespers_sunday_vigil_case06_preserved():
    engine = RuthenianEngine()
    ctx = engine.get_liturgical_context(date(2026, 12, 6))
    rub = engine.resolve_rubrics(ctx)

    sv_ctx = ctx.copy()
    sv_ctx["is_small_vespers"] = True
    sv_ctx["variables"] = rub.get("variables", {})

    res = engine.resolve_small_vespers_stichera(sv_ctx)
    assert res["total_count"] == 4
    assert res["distribution"] == [{"source": "octoechos", "type": "resurrection", "qty": 4}]
    assert res["glory"] == "saint"
    assert res["both_now"] == "dogmatikon"
    assert "podoben" not in res


def test_dec06_communion_concert_context_sgc06b_segregation():
    dec_path = Path("json_db/02b_04_december.json")
    with dec_path.open("r", encoding="utf-8") as f:
        dec_data = json.load(f)

    variables = dec_data["month_settings"]["days"]["06"]["variables"]
    assert variables["communion_hymn"] == "righteous_memory"

    concert = variables["communion_concert_context"]
    assert concert["sgc_06b_segregation"] == "paraliturgical_concertato_partesny_non_rubric"
    assert concert["wing_b_item_id"] == "item_90"
    assert concert["youtube_id"] == "Z02w2t9hPq0"
    assert "Услишах, Николає, чудеса твої" in concert["title_slavonic"]


def test_dec06_small_vespers_digest_formatter():
    engine = RuthenianEngine()
    gen = TypikonDigestGenerator(engine)
    ctx = engine.get_liturgical_context(date(2024, 12, 6))
    rub = engine.resolve_rubrics(ctx)

    sv_ctx = {**ctx, **rub.get("variables", {}), "variables": rub.get("variables", {}), "is_small_vespers": True}
    res = gen.engine.resolve_vespers_stichera(sv_ctx)
    formatted = gen._format_resolve_vespers_stichera(res, sv_ctx)

    assert "Tone IV" in formatted
    assert "Яко добля" in formatted
    assert "Tone VI" in formatted
    assert "Восія якоже слнце світлая память" in formatted
    assert "Никтоже притікаяй к Тебі" in formatted
