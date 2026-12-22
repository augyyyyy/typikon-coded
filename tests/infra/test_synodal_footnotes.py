import pytest
from datetime import date
from ruthenian_engine import RuthenianEngine
from digest import TypikonDigestGenerator


@pytest.fixture(scope="module")
def engine():
    return RuthenianEngine(base_dir=".")


@pytest.fixture(scope="module")
def generator(engine):
    return TypikonDigestGenerator(engine)


def test_synodal_footnotes_database_loaded(engine):
    db = engine._ensure_footnotes_loaded()
    assert len(db) >= 780, f"Expected >= 780 footnotes, got {len(db)}"
    assert "6" in db
    assert "9" in db
    assert "66" in db
    assert db["66"]["category"] == "parish_custom"


def test_resolve_synodal_footnotes_christmas(engine):
    ctx = engine.get_liturgical_context(date(2026, 12, 25))
    rub = engine.resolve_rubrics(ctx)
    vespers_fn = engine.resolve_synodal_footnotes(ctx, rub, "Vespers")
    assert len(vespers_fn) > 0
    fn_nums = [f["number"] for f in vespers_fn]
    assert "6" in fn_nums or "9" in fn_nums or "20" in fn_nums


def test_resolve_synodal_footnotes_filtering(engine):
    ctx = engine.get_liturgical_context(date(2026, 12, 25))
    rub = engine.resolve_rubrics(ctx)
    actionable = engine.resolve_synodal_footnotes(ctx, rub, "Vespers", include_academic=False)
    assert all(f["category"] != "historical_apparatus" for f in actionable)

    with_academic = engine.resolve_synodal_footnotes(ctx, rub, "Vespers", include_academic=True)
    assert len(with_academic) >= len(actionable)


def test_digest_contains_synodal_footnotes(engine, generator):
    ctx = engine.get_liturgical_context(date(2026, 12, 25))
    rub = engine.resolve_rubrics(ctx)
    md = generator.generate(ctx, rub, mode="full")
    assert "Dolnytsky Note" in md
    assert "SYNODAL FOOTNOTES & ALTERNATIVE PRACTICES (DOLNYTSKY TYPIKON)" in md


def test_synodal_footnotes_sanitized_and_bijective(engine):
    import re
    db = engine._ensure_footnotes_loaded()
    assert len(db) >= 788, f"Expected >= 788 footnotes (including 380a & 733a), got {len(db)}"

    # 0 unknown typikon_parts
    unknowns = [k for k, v in db.items() if v.get("typikon_part") == "unknown"]
    assert len(unknowns) == 0, f"Found footnotes with unknown typikon_part: {unknowns}"

    # Decontaminated FN 775 and 784 (Stage B1: FN 784 restored to true UKR L794 text, distinct from FN 774)
    assert len(db["775"]["text"]) < 350, f"FN 775 is still overlong: {len(db['775']['text'])} chars"
    assert len(db["784"]["text"]) < 200, f"FN 784 is still overlong: {len(db['784']['text'])} chars"
    assert "Rules for Priests" in db["775"]["text"]
    assert db["784"]["text"] != db["774"]["text"], "FN 784 must not duplicate FN 774"
    assert "not obligatory" in db["784"]["text"]
    assert db["775"]["text_en"] == db["775"]["text"]
    assert db["784"]["text_en"] == db["784"]["text"]

    # Wire dropped footnotes (FN 241–278)
    for i in range(241, 279):
        fn_id = str(i)
        assert fn_id in db, f"FN {fn_id} missing from database"
        assert db[fn_id]["typikon_part"] == "part_3_menaion", f"FN {fn_id} has part {db[fn_id]['typikon_part']}"
        assert len(db[fn_id]["anchors"]) > 0, f"FN {fn_id} has empty anchors"

    # Fix anchor collision for FN 360 (Relocate from Sept 1 to Jan 11)
    fn360 = db["360"]
    assert fn360["typikon_part"] == "part_3_menaion"
    assert "Theodosius" in fn360["section"] or "January" in fn360["section"]
    assert "SEPTEMBER" not in fn360["section"].upper()
    assert any("Theodosius" in a.get("anchor_snippet", "") or "Ecclesiarch" in a.get("anchor_snippet", "") for a in fn360["anchors"])

    # Restored FN 406 (Annunciation Case 4) and FN 502 (Cheesefare)
    fn406 = db["406"]
    assert fn406["typikon_part"] == "part_3_menaion"
    assert "ANNUNCIATION" in fn406["section"].upper()
    assert len(fn406["anchors"]) > 0

    fn502 = db["502"]
    assert fn502["typikon_part"] == "part_4_triodion"
    assert "CHEESEFARE" in fn502["section"].upper() or "COMPLINE" in fn502["section"].upper()
    assert len(fn502["anchors"]) > 0

    # Vocabulary normalization (HD-05): 0 non-UGCC 'Heirmos'/'Heirmoi'/'Heirmologion' in text
    heirmos_matches = [k for k, v in db.items() if re.search(r"\bheirmos\b|\bheirmoi\b|\bheirmologion\b", v.get("text", ""), re.I)]
    assert len(heirmos_matches) == 0, f"Footnotes contain non-UGCC Heirmos/Heirmoi/Heirmologion: {heirmos_matches}"

    # Stage B1 Seam-1 live footnote defect verification
    assert db["406"]["text"] != db["419"]["text"], "FN 406 must not duplicate FN 419"
    assert "not prescribe" in db["382"]["text"], "FN 382 must preserve negation ('do not prescribe')"
    assert "kvalite" not in db["741"]["text"].lower(), "FN 741 must not contain corrupted 'kvalite'"
    assert any("without Afterfeast" in a.get("anchor_snippet", "") for a in db["562"].get("anchors", [])), (
        "FN 562 anchor must read 'without Afterfeast' (not 'without Litiya')"
    )
    assert "380a" in db and len(db["380a"]["text"]) > 20, "Restored subkey 380a missing"
    assert "733a" in db and len(db["733a"]["text"]) > 20, "Restored subkey 733a missing"

    # Vocabulary normalization: no un-glossed 'service book' in text
    service_book_matches = [
        k for k, v in db.items()
        if re.search(r"\bservice\s+books?\b", v.get("text", ""), re.I) and '(lit. "Service Books")' not in v.get("text", "")
    ]
    assert len(service_book_matches) == 0, f"Footnotes contain un-glossed service book: {service_book_matches}"


def test_cantor_dashboard_synodal_footnotes_filter_contract():
    import ast
    import glob
    from pathlib import Path

    root = Path(".")
    index_html = (root / "Data/prototypes/cantor_dashboard/index.html").read_text(encoding="utf-8")
    main_js = (root / "Data/prototypes/cantor_dashboard/main.js").read_text(encoding="utf-8")

    # 1. Verify View Office dropdown contains "Synodal Footnotes" option
    assert '<option value="Synodal Footnotes">Synodal Footnotes &amp; Notes</option>' in index_html

    # 2. Verify server-side ResolvedDayAST (engine/ir_schema.py) maps FOOTNOTE / SYNODAL / NOTES -> "Synodal Footnotes"
    #    and declarative main.js filters & renders the server-emitted AST without legacy Markdown scraping (DO-08)
    from engine.ir_schema import (
        _SERVICE_ORDER,
        _generic_service_name,
        _service_order_weight,
        build_resolved_day_ast,
    )

    assert "Synodal Footnotes" in _SERVICE_ORDER
    assert _generic_service_name("SYNODAL FOOTNOTES & ALTERNATIVE PRACTICES (DOLNYTSKY TYPIKON)") == "Synodal Footnotes"
    assert _generic_service_name("FOOTNOTE") == "Synodal Footnotes"
    assert _generic_service_name("COLLISION NOTES") == "Synodal Footnotes"
    assert _service_order_weight("Synodal Footnotes") == _SERVICE_ORDER.index("Synodal Footnotes")

    eng = RuthenianEngine(base_dir=".", load_atomic_corpus=False)
    gen = TypikonDigestGenerator(eng)
    ctx_nat = eng.get_liturgical_context(date(2026, 12, 25))
    rub_nat = eng.resolve_rubrics(ctx_nat)
    md_nat = gen.generate(ctx_nat, rub_nat, mode="full")
    ast_nat = build_resolved_day_ast(
        engine=eng,
        context=ctx_nat,
        rubrics=rub_nat,
        digest=md_nat,
        booklet="",
        katavasia=eng.resolve_katavasia(ctx_nat),
    )
    synodal_sections = [s for s in ast_nat["sections"] if s.get("generic_name") == "Synodal Footnotes"]
    assert len(synodal_sections) >= 1, "Expected ResolvedDayAST to emit a 'Synodal Footnotes' section on Nativity"
    assert len(ast_nat.get("synodal_footnotes", [])) >= 1, "Expected structured synodal_footnotes entries in ResolvedDayAST"

    assert 'selected === "Synodal Footnotes"' in main_js
    assert 'filterAstSectionsByOffice' in main_js
    assert 'No Synodal footnotes or collision notes are appointed on this day.' in main_js

    # 3. Verify 0 duplicate method definitions across all digest/**/*.py files via AST
    duplicates = []
    for py_path in sorted(glob.glob("digest/**/*.py", recursive=True)):
        source = Path(py_path).read_text(encoding="utf-8")
        tree = ast.parse(source, filename=py_path)
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                seen = {}
                for item in node.body:
                    if isinstance(item, ast.FunctionDef):
                        if item.name in seen:
                            duplicates.append((py_path, node.name, item.name, seen[item.name], item.lineno))
                        seen[item.name] = item.lineno
    assert duplicates == [], f"Found duplicate method definitions in digest/: {duplicates}"


def test_cantor_dashboard_server_single_resolver_memoization():
    from pathlib import Path
    from unittest.mock import patch

    server_py = Path("Data/prototypes/cantor_dashboard/server.py").read_text(encoding="utf-8")
    assert "_engine_cache" in server_py
    assert "_ENGINE_CACHE_LOCK" in server_py
    # DO-01: _make_memo monkey-patching was proven to corrupt Odes 3/6 and leak across threads; forbid its reintroduction
    assert "_make_memo" not in server_py

    eng = RuthenianEngine(base_dir=".", load_atomic_corpus=False)
    gen = TypikonDigestGenerator(eng)

    for test_date in (date(2026, 10, 25), date(2026, 10, 29)):
        ctx = eng.get_liturgical_context(test_date)
        rub = eng.resolve_rubrics(ctx)
        with patch.object(eng, "resolve_liturgy_readings", wraps=eng.resolve_liturgy_readings) as spy_readings, \
             patch.object(eng, "resolve_katavasia", wraps=eng.resolve_katavasia) as spy_katavasia:
            md = gen.generate(ctx, rub, mode="full")
            assert len(md) > 500
            assert spy_readings.call_count <= 1, f"Expected <= 1 resolve_liturgy_readings call on {test_date}, got {spy_readings.call_count}"
            assert spy_katavasia.call_count <= 1, f"Expected <= 1 resolve_katavasia call on {test_date}, got {spy_katavasia.call_count}"
