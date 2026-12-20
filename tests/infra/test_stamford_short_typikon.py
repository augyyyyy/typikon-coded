# -*- coding: utf-8 -*-
"""
test_stamford_short_typikon.py
==============================
Deterministic test suite for the isolated 2014 Stamford Divine Office
("4. Short Typicon") sidecar compiler (`scripts/stamford_short_typikon/` and
`scripts/compile_stamford_office.py`).

Enforces:
- Zero Hub contamination (strict AST isolation from `engine/`, `digest/`, and `typikon_digest_generator.py`)
- Exact Gregorian & Julian Paschalion equivalence against `RuthenianEngine` and Stamford Supplement 7 (`2012-2030`)
- 366-day Church Calendar completeness (`0101`-`1231` including `0229`), 8 Tones, 11 Eothina, and 0 index ellipses
- All 11 Stamford Short Typicon fixed-cycle cases + seasonal Triodion/Pentecostarion + parish policy flags
- Linear countdown-verse interleaving, verbatim `(name)` editorial notes, all 26 CLI services, and a full 365-day `2026` sweep
"""

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

from engine import RuthenianEngine
from scripts.compile_stamford_office import SUPPORTED_SERVICES
from scripts.stamford_short_typikon import (
    StamfordCorpusLoader,
    StamfordPolicyOptions,
    StamfordShortTypikonCompiler,
    calculate_pascha,
    render_markdown_document,
    resolve_stamford_day_math,
)
from scripts.stamford_short_typikon.corpus_loader import get_stamford_root

PROJECT_ROOT = Path(__file__).resolve().parents[2]
STAMFORD_ROOT = get_stamford_root(PROJECT_ROOT)
CORPUS_PRESENT = (STAMFORD_ROOT / "TXT" / "Cleaned_TXT").is_dir() and (
    STAMFORD_ROOT / "JSON" / "assets"
).is_dir()


@pytest.fixture(scope="module")
def compiler() -> StamfordShortTypikonCompiler:
    if not CORPUS_PRESENT:
        pytest.skip("Gitignored Stamford Divine Office corpus not present on disk.")
    return StamfordShortTypikonCompiler(project_root=PROJECT_ROOT, use_cache=True)


# ---------------------------------------------------------------------------
# 1. Zero-Hub-Contamination & AST Isolation Tests (Always Run)
# ---------------------------------------------------------------------------


def test_stamford_sidecar_zero_hub_imports() -> None:
    """Ensure the Stamford sidecar never imports canonical 2010 Lviv Hub modules."""
    sidecar_dir = PROJECT_ROOT / "scripts" / "stamford_short_typikon"
    cli_script = PROJECT_ROOT / "scripts" / "compile_stamford_office.py"
    py_files = sorted(sidecar_dir.glob("*.py")) + [cli_script]
    assert len(py_files) >= 5

    forbidden_roots = {"engine", "ruthenian_engine", "digest", "typikon_digest_generator"}
    violations: list[str] = []

    for py_path in py_files:
        source = py_path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(py_path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top_pkg = alias.name.split(".")[0]
                    if top_pkg in forbidden_roots:
                        violations.append(f"{py_path.name}: import {alias.name}")
            elif isinstance(node, ast.ImportFrom) and node.module:
                top_pkg = node.module.split(".")[0]
                if top_pkg in forbidden_roots:
                    violations.append(f"{py_path.name}: from {node.module} import ...")

    assert violations == []


# ---------------------------------------------------------------------------
# 2. Paschalion & Movable Calendar Math Tests (Always Run)
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def hub_engines() -> tuple[RuthenianEngine, RuthenianEngine]:
    return (
        RuthenianEngine(paschalion="gregorian"),
        RuthenianEngine(paschalion="julian"),
    )


@pytest.mark.parametrize("year", list(range(2020, 2041)))
def test_gregorian_pascha_matches_ruthenian_engine(
    year: int, hub_engines: tuple[RuthenianEngine, RuthenianEngine]
) -> None:
    """Verify standalone Gregorian & Julian Paschalion matches RuthenianEngine across 2020-2040."""
    eng_greg, eng_jul = hub_engines
    assert calculate_pascha(year, "gregorian") == eng_greg.calculate_pascha(year)
    assert calculate_pascha(year, "julian") == eng_jul.calculate_pascha(year)


def test_paschalia_matches_stamford_supplement_table() -> None:
    """Verify all 38 Gregorian & Julian Paschalia rows (2012-2030) against Stamford Supplement 7."""
    if not CORPUS_PRESENT:
        pytest.skip("Gitignored Stamford Divine Office corpus not present on disk.")

    supp_path = (
        STAMFORD_ROOT
        / "TXT"
        / "Cleaned_TXT"
        / "JERUSALEM MATINS SUPPLEMENTAL.txt"
    )
    lines = supp_path.read_text(encoding="utf-8").splitlines()
    month_map = {
        "Jan.": 1,
        "Feb.": 2,
        "March": 3,
        "April": 4,
        "May": 5,
        "June": 6,
    }
    row_re = re.compile(
        r"^(20\d{2})\*?\t(Jan\.|Feb\.|March)\s+(\d{1,2})\t(March|April|May)\s+(\d{1,2})\t(May|June)\s+(\d{1,2})$"
    )
    cal_mode = "gregorian"
    matched_rows = 0
    for line in lines:
        s = line.strip()
        if "New (Gregorian) Calendar" in s:
            cal_mode = "gregorian"
            continue
        if "Old (Julian) Calendar" in s:
            cal_mode = "julian"
            continue
        m = row_re.match(s)
        if not m:
            continue
        yr = int(m.group(1))
        pub_phar_expected = date(yr, month_map[m.group(2)], int(m.group(3)))
        pascha_expected = date(yr, month_map[m.group(4)], int(m.group(5)))
        pent_expected = date(yr, month_map[m.group(6)], int(m.group(7)))

        pascha_calc = calculate_pascha(yr, cal_mode)
        assert pascha_calc == pascha_expected
        assert pascha_calc - timedelta(days=70) == pub_phar_expected
        assert pascha_calc + timedelta(days=49) == pent_expected
        matched_rows += 1

    assert matched_rows == 38


def test_stamford_movable_offsets_and_policy_flags() -> None:
    """Verify Stamford movable feast offsets (+60/+63, +68, +69, +77), Christ the King, and civil-evening shift."""
    # In 2026 Gregorian Pascha is April 5, 2026
    assert calculate_pascha(2026, "gregorian") == date(2026, 4, 5)

    # Default Holy Eucharist = Thursday +60 (June 4, 2026)
    dm_thu = resolve_stamford_day_math(date(2026, 6, 4), StamfordPolicyOptions())
    assert dm_thu.movable_key == "holy_eucharist"

    # --eucharist-on-sunday moves Holy Eucharist to Sunday +63 (June 7, 2026)
    sunday_euch_opts = StamfordPolicyOptions(eucharist_on_sunday=True)
    assert (
        resolve_stamford_day_math(date(2026, 6, 4), sunday_euch_opts).movable_key
        is None
    )
    assert (
        resolve_stamford_day_math(date(2026, 6, 7), sunday_euch_opts).movable_key
        == "holy_eucharist"
    )

    # Christ Lover of Mankind (+68 = June 12, 2026), Compassion (+69 = June 13, 2026), All Saints Rus'-Ukraine (+77 = June 21, 2026)
    assert (
        resolve_stamford_day_math(
            date(2026, 6, 12), StamfordPolicyOptions()
        ).movable_key
        == "christ_lover_of_mankind"
    )
    assert (
        resolve_stamford_day_math(
            date(2026, 6, 13), StamfordPolicyOptions()
        ).movable_key
        == "compassion_of_theotokos"
    )
    assert (
        resolve_stamford_day_math(
            date(2026, 6, 21), StamfordPolicyOptions()
        ).movable_key
        == "all_saints_rus_ukraine"
    )

    # Christ the King: last Sunday of October (2026-10-25) vs 5th Sunday before Nativity (2026-11-22) vs off
    assert (
        resolve_stamford_day_math(
            date(2026, 10, 25), StamfordPolicyOptions(christ_the_king="october")
        ).menaion_movable_key
        == "christ_the_king"
    )
    assert (
        resolve_stamford_day_math(
            date(2026, 11, 22),
            StamfordPolicyOptions(christ_the_king="fifth-before-nativity"),
        ).menaion_movable_key
        == "christ_the_king"
    )
    assert (
        resolve_stamford_day_math(
            date(2026, 10, 25), StamfordPolicyOptions(christ_the_king="off")
        ).menaion_movable_key
        is None
    )

    # --civil-evening shifts evening services by +1 day, leaving morning services unshifted
    ce_opts = StamfordPolicyOptions(civil_evening=True)
    dm_vesp = resolve_stamford_day_math(
        date(2026, 11, 15), ce_opts, shift_for_vespers=True
    )
    dm_mat = resolve_stamford_day_math(
        date(2026, 11, 15), ce_opts, shift_for_vespers=False
    )
    assert dm_vesp.liturgical_date == date(2026, 11, 16)
    assert dm_mat.liturgical_date == date(2026, 11, 15)


# ---------------------------------------------------------------------------
# 3. 366-Day Calendar & Corpus Index Audit
# ---------------------------------------------------------------------------


def test_corpus_index_366_days_and_zero_ellipses(
    compiler: StamfordShortTypikonCompiler,
) -> None:
    """Verify 366-day calendar alignment (including Feb 29), 8 Tones, 11 Eothina, and 0 index ellipses."""
    loader: StamfordCorpusLoader = compiler.loader
    idx = loader.index

    # Cache must reside inside `short_typikon/`, never inside `JSON/assets/`
    assert loader.cache_path.parent.name == "short_typikon"
    assert not any((STAMFORD_ROOT / "JSON" / "assets").glob("*short_typikon*"))

    cal = idx["calendar_days"]
    assert len(cal) == 366
    assert "0229" in cal
    valid_symbols = {"major", "litiya", "polyeleos", "simple"}
    for mmdd, rec in cal.items():
        assert len(mmdd) == 4
        assert rec["stamford_symbol"] in valid_symbols
        assert bool(rec["calendar_title"].strip())

    assert len(idx["octoechos"]) == 8
    for t_num in range(1, 9):
        t_entry = loader.get_tone(t_num)
        assert len(t_entry["sun_matins"]["praises_stichera"]) == 8
        assert bool(t_entry["dogmatikon"].strip())

    assert len(idx["eothina"]) == 11
    assert len(idx["commons"]) >= 21

    # Zero ellipses and zero {{name}} handlebars across the entire cached index
    serialized = json.dumps(idx, ensure_ascii=False)
    assert "..." not in serialized
    assert "\u2026" not in serialized
    assert "{{name}}" not in serialized


# ---------------------------------------------------------------------------
# 4. All 11 Short Typicon Cases, Linear Countdown Interleaving, & Policy Flags
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("iso_date", "expected_case"),
    [
        ("2026-11-15", "CASE_01_SIMPLE_SAINT_SUNDAY"),
        ("2026-11-17", "CASE_02_SIMPLE_SAINT_WEEKDAY"),
        ("2026-10-18", "CASE_03_POLYELEOS_SUNDAY"),
        ("2026-12-06", "CASE_04_LITIYA_SUNDAY"),
        ("2027-11-21", "CASE_05_THEOTOKOS_FEAST_SUNDAY"),
        ("2026-11-12", "CASE_06_POLYELEOS_OR_LITIYA_WEEKDAY"),
        ("2026-11-21", "CASE_07_LORD_OR_THEOTOKOS_WEEKDAY"),
        ("2025-09-14", "CASE_07_LORD_MAJOR_FEAST"),
        ("2026-11-22", "CASE_08_POSTFEAST_SUNDAY"),
        ("2026-11-23", "CASE_09_POSTFEAST_WEEKDAY"),
        ("2026-08-23", "CASE_10_LEAVETAKING_SUNDAY"),
        ("2026-11-25", "CASE_11_LEAVETAKING_WEEKDAY"),
    ],
)
def test_all_eleven_short_typicon_cases_resolve_and_render(
    compiler: StamfordShortTypikonCompiler, iso_date: str, expected_case: str
) -> None:
    """Verify every Short Typicon fixed-cycle case (Cases 1-11) resolves and renders cleanly."""
    plan = compiler.resolve_only(date.fromisoformat(iso_date), service="daily-office")
    assert plan.short_typicon_case == expected_case

    md_propers, sec_p = render_markdown_document(plan, "propers")
    md_full, sec_f = render_markdown_document(plan, "full")
    assert sec_p > 0
    assert sec_f > sec_p
    assert "..." not in md_propers
    assert "..." not in md_full


def test_linear_countdown_interleaving_and_editorial_notes_nov_15(
    compiler: StamfordShortTypikonCompiler,
) -> None:
    """Verify Nov 15, 2026 (Tone 8, Gospel 3) linear countdown verses and Stamford editorial notes."""
    plan = compiler.resolve_only(date(2026, 11, 15), service="daily-office")
    assert plan.day_math.tone == 8
    assert plan.day_math.eothinon == 3
    assert plan.common_used == "confessor"
    assert len(plan.editorial_notes) == 2

    md_full, _ = render_markdown_document(plan, "full")
    assert "> [!NOTE]" in md_full

    # Vespers Lord I have cried must interleave Verse (10) down to Verse (1) in strictly increasing character order
    positions_vesp = [md_full.index(f"**Verse ({n}):**") for n in range(10, 0, -1)]
    assert positions_vesp == sorted(positions_vesp)

    # Sunday Matins Praises (8 Resurrectional stichera) interleaves Verse (6) down to Verse (1)
    mat_plan = compiler.resolve_only(date(2026, 11, 15), service="matins")
    md_mat_full, _ = render_markdown_document(mat_plan, "full")
    positions_pr = [md_mat_full.index(f"**Verse ({n}):**") for n in range(6, 0, -1)]
    assert positions_pr == sorted(positions_pr)


def test_case_04_patron_override_and_palamas_toggle(
    compiler: StamfordShortTypikonCompiler,
) -> None:
    """Verify --patron swaps Sunday Matins Gospel in Case 4 and --no-palamas toggles 2nd Lenten Sunday."""
    d_nick = date(2026, 12, 6)  # St. Nicholas (+) on Sunday -> Case 4
    plan_std = compiler.resolve_only(
        d_nick, service="matins", options=StamfordPolicyOptions(is_patron_feast=False)
    )
    plan_pat = compiler.resolve_only(
        d_nick, service="matins", options=StamfordPolicyOptions(is_patron_feast=True)
    )
    titles_std = [s.title for s in plan_std.services[0].propers_slots]
    titles_pat = [s.title for s in plan_pat.services[0].propers_slots]
    assert any("Resurrectional Matins Gospel" in t for t in titles_std)
    assert any("Patron Saint Override" in t for t in titles_pat)

    # 2nd Sunday of Great Fast 2026 = March 1, 2026
    d_lent2 = date(2026, 3, 1)
    md_with_pal, _ = render_markdown_document(
        compiler.resolve_only(
            d_lent2, "matins", StamfordPolicyOptions(include_palamas=True)
        ),
        "propers",
    )
    md_no_pal, _ = render_markdown_document(
        compiler.resolve_only(
            d_lent2, "matins", StamfordPolicyOptions(include_palamas=False)
        ),
        "propers",
    )
    assert len(md_with_pal) > len(md_no_pal)


# ---------------------------------------------------------------------------
# 5. All 26 Services, CLI Subprocess Receipt, & Full 365-Day 2026 Sweep
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("service_name", list(SUPPORTED_SERVICES))
def test_all_supported_services_compile_cleanly(
    compiler: StamfordShortTypikonCompiler, service_name: str
) -> None:
    """Verify every one of the 26 CLI services resolves and renders both modes cleanly."""
    anchor_map = {
        "passion-matins": date(2026, 4, 3),
        "royal-hours": date(2026, 4, 3),
        "shroud-vespers": date(2026, 4, 3),
        "jerusalem-matins": date(2026, 4, 4),
        "paschal-matins": date(2026, 4, 5),
        "paschal-hours": date(2026, 4, 5),
        "kneeling-vespers": date(2026, 5, 24),
        "matins-with-prostrations": date(2026, 3, 19),
    }
    target = anchor_map.get(service_name, date(2026, 11, 15))
    plan = compiler.resolve_only(target, service=service_name)
    md_p, sp = render_markdown_document(plan, "propers")
    md_f, sf = render_markdown_document(plan, "full")
    assert sp >= 1
    assert sf >= 1
    assert "..." not in md_p
    assert "..." not in md_f


def test_cli_compile_stamford_office_end_to_end(tmp_path: Path) -> None:
    """Verify CLI writes both Propers and Full booklets to --output-dir and emits pure JSON receipt."""
    if not CORPUS_PRESENT:
        pytest.skip("Gitignored Stamford Divine Office corpus not present on disk.")

    cmd = [
        sys.executable,
        str(PROJECT_ROOT / "scripts" / "compile_stamford_office.py"),
        "--date",
        "2026-11-15",
        "--service",
        "matins",
        "--mode",
        "both",
        "--output-dir",
        str(tmp_path),
    ]
    res = subprocess.run(
        cmd,
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    receipt = json.loads(res.stdout)
    assert receipt["short_typicon_case"] == "CASE_01_SIMPLE_SAINT_SUNDAY"
    assert receipt["tone"] == 8
    assert receipt["eothinon"] == 3
    assert len(receipt["outputs"]) == 2
    for out_item in receipt["outputs"]:
        assert out_item["ellipsis_count"] == 0
        written_file = Path(out_item["absolute_path"])
        assert written_file.is_file()
        assert written_file.stat().st_size == out_item["bytes"]


def test_full_2026_year_and_leap_day_sweep(
    compiler: StamfordShortTypikonCompiler,
) -> None:
    """Compile both Propers and Full Markdown across all 365 days of 2026 + Leap Day 2024-02-29."""
    cur = date(2026, 1, 1)
    end = date(2026, 12, 31)
    rendered_docs = 0
    while cur <= end:
        plan = compiler.resolve_only(cur, service="daily-office")
        _, sp = render_markdown_document(plan, "propers")
        _, sf = render_markdown_document(plan, "full")
        assert sp >= 1
        assert sf >= 1
        rendered_docs += 2
        cur += timedelta(days=1)

    leap_plan = compiler.resolve_only(date(2024, 2, 29), service="daily-office")
    _, lp = render_markdown_document(leap_plan, "propers")
    _, lf = render_markdown_document(leap_plan, "full")
    assert lp >= 1
    assert lf >= 1
    assert rendered_docs == 730


def test_nov_2026_to_jan_2027_nine_consecutive_sunday_matins_fidelity(
    compiler: StamfordShortTypikonCompiler,
) -> None:
    """Verify Sunday Matins fidelity for 2026-11-22 through 2027-01-17 (9 consecutive Sundays)."""
    sundays = [date(2026, 11, 22) + timedelta(days=7 * i) for i in range(9)]
    docs: dict[str, tuple[str, str]] = {}
    for d in sundays:
        plan = compiler.resolve_only(d, service="matins")
        md_p, sp = render_markdown_document(plan, "propers")
        md_f, sf = render_markdown_document(plan, "full")
        assert sp >= 10, f"{d} Propers had {sp} sections"
        assert sf >= 20, f"{d} Full had {sf} sections"
        assert "..." not in md_p and "\u2026" not in md_p
        assert "..." not in md_f and "\u2026" not in md_f
        for stub in (
            "All the rest is resurrectional",
            "The rest of the service is resurrectional",
            "Everything resurrectional to Psalm 50",
        ):
            assert stub not in md_f, f"Unexpanded rubric stub '{stub}' in {d}"
        docs[d.isoformat()] = (md_p, md_f)

    # 2026-11-22 (Case 8: Entrance Postfeast + Sts. Philemon & companions)
    p1122, _ = docs["2026-11-22"]
    assert "Holy apostles, intercede with the merciful God" in p1122
    assert "Today is the prelude of the benevolence of God" in p1122
    assert p1122.index("Holy apostles, intercede") < p1122.index("Today is the prelude")

    # 2026-12-06 (Case 4: St. Nicholas on Sunday)
    _, f1206 = docs["2026-12-06"]
    assert "Let all the faithful devoutly praise Nicholas" in f1206
    assert "God and Lord, Son of the Father without beginning" in f1206

    # 2026-12-13 (Sunday of the Holy Forefathers on Dec 13 Martyrs)
    p1213, _ = docs["2026-12-13"]
    assert "O Lord our God, Your holy martyrs" in p1213
    assert "Through faith, O Christ, You justified the patriarchs" in p1213
    assert "Like lampstands the Fathers and patriarchs" in p1213
    assert "Today from the ark of the Old Testament Church" in p1213
    assert "Come, let us faithfully celebrate" in p1213

    # 2026-12-20 (Sunday before Christmas + Prefeast)
    p1220, _ = docs["2026-12-20"]
    assert "Great are the deeds performed with faith" in p1220
    assert "Bethlehem, make ready" in p1220
    assert "In these latter times, the pure Mother" in p1220
    assert "The prophecy of Isaiah is being fulfilled" in p1220

    # 2026-12-27 (Case 8 + Sunday after Christmas + St. Stephen)
    p1227, f1227 = docs["2026-12-27"]
    assert "O first-martyr and apostle of Christ" in p1227
    assert "O Joseph, announce to David" in p1227
    assert "Your birth, O Christ our God" in p1227
    assert "O holy ones, be happy" in p1227
    assert "O martyr (name)" not in f1227

    # 2027-01-03 (Prefeast of Theophany on Sunday)
    p0103, _ = docs["2027-01-03"]
    assert "As we celebrate the memory of Your prophet (name)" in p0103
    assert "Make ready, O Zabulon" in p0103
    assert "The voice of one crying out in the wilderness thundered" in p0103

    # 2027-01-10 (Case 8: Postfeast of Theophany on Sunday)
    p0110, f0110 = docs["2027-01-10"]
    assert "The truth of your deeds made you" in p0110
    assert "At Your baptism in the Jordan, O Lord" in p0110
    assert "Christ our God is revealed today" in p0110
    assert "In Your humanity You presented Yourself" not in f0110
    assert "THE GREAT BLESSING OF WATER" not in f0110

    # 2027-01-17 (Publican and Pharisee + St. Anthony the Great)
    p0117, _ = docs["2027-01-17"]
    assert "Though the stone was sealed by the Jews" in p0117
    assert "Father Anthony, you imitated Elijah" in p0117
    assert "Open to me the doors of repentance" in p0117
    assert "Let us bring to the Lord the sighs of the publican" in p0117
    assert "For humanity it is impossible to see God" in p0117
    assert "Let us cast far from us the pride of the pharisee" in p0117
    assert "O faithful, let us not pray as the Pharisee" in p0117


def test_wednesday_evening_nov_25_2026_daily_vespers_fidelity(
    compiler: StamfordShortTypikonCompiler,
) -> None:
    """Verify Wednesday evening Nov 25, 2026 (--civil-evening -> Thu Nov 26) Daily Vespers & 8-Tone Theotokia."""
    for t_num in range(1, 9):
        th = compiler.loader.get_tone(t_num)["theotokia"]
        for slot_k in (
            "sun_eve_mon_morn",
            "mon_eve_tue_morn",
            "tue_thu_eve_wed_fri_morn",
            "wed_eve_thu_morn",
            "fri_eve_sat_morn",
        ):
            assert th.get(slot_k, "").strip(), f"Tone {t_num} missing {slot_k}"

    plan = compiler.resolve_only(
        date(2026, 11, 25),
        "vespers",
        StamfordPolicyOptions(civil_evening=True),
    )
    assert plan.day_math.liturgical_date == date(2026, 11, 26)
    assert plan.day_math.day_of_week == 4
    assert plan.day_math.tone == 1
    assert plan.short_typicon_case == "CASE_02_SIMPLE_SAINT_WEEKDAY"
    assert plan.common_used == "venerable"

    md_p, _ = render_markdown_document(plan, "propers")
    md_f, _ = render_markdown_document(plan, "full")
    assert "..." not in md_p and "..." not in md_f
    assert "Vespers without Nocturnal Vigil (Litiya)" in md_f
    assert "Vespers with Nocturnal Vigil (Litiya)" not in md_f
    assert "O glorious apostles of Christ" in md_f
    assert "your feastday has arrived, o god-bearer" in md_f.lower()
    assert "We honor you, O our father (name)" in md_f
    assert "Tossed about by an overwhelming ocean of sinfulness" in md_f
    assert "On Wednesday Evening: Ps. 53 (Tone 5)" in md_f
    assert md_f.index("O Lord, save me by Your name") < md_f.index("Deign, O Lord")
    assert "Let us all say with our whole soul" not in md_f[: md_f.index("Deign, O Lord")]
    assert "The lyre of the apostles" in md_f
    assert "O Mother of God, most pure Virgin" in md_f
    assert "Venerable father, having renounced the world" not in md_f
    assert "The divine image was faithfully preserved in you" in md_f
    assert "O pure Mother of God, you are the gate of spiritual life" in md_f
    assert "Having found through you a safe harbor" not in md_f
    assert "Have mercy on us, O God, in the greatness of Your compassion" in md_f
    assert "Nicholas, archbishop, wonderworker of Myra in Lycia" in md_f
    assert "O Lady, receive the prayers of your servants" in md_f
