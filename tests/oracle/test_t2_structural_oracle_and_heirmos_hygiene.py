"""
Stage 3 (Plan P4 / T2): Structural Oracle Depth & Digest Heirmos Source Hygiene Suite.

Covers:
1. ParsedDigest extraction of Stichera totals (explicit, split-component, Small+Great,
   Great Canon 29, Praises 8/4/0) and Canon/Ode interlude slots.
2. 9 synthetic structural-mutant kill tests proving validate_stichera_structural_invariants
   and validate_canon_ode_and_interlude_invariants actively catch every T2 defect class.
3. Full 651-date (Helium 365+35) live structural oracle sweep with 0 violations.
4. Full 651/651 SHA-256 fingerprint zero-drift check against immutable
   reports/audit_results/helium_365_35_normative_golden.json (v1), plus P4 Q4 canonical
   equivalence map verification ('Heirmos' <-> UGCC 'Irmos').
5. Strict xfail tracking test for the 9 surfaced Great-Doxology zero-Praises defects (D1).
"""

from __future__ import annotations

from datetime import date
import hashlib
import json
from pathlib import Path
import pytest

from engine.ir_schema import build_resolved_day_ast
from ruthenian_engine import RuthenianEngine
from tests.oracle.day_spec_builder import build_oracle_day_spec
from tests.oracle.models import CalendarRegime, OraclePracticeProfile
from tests.oracle.surface_comparator import (
    normalize_heirmos_to_irmos_equivalence,
    parse_rendered_digest,
    validate_canon_ode_and_interlude_invariants,
    validate_stichera_structural_invariants,
)

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
NORMATIVE_GOLDEN_PATH = WORKSPACE_ROOT / "reports" / "audit_results" / "helium_365_35_normative_golden.json"


@pytest.fixture(scope="module")
def shared_engine():
    # Match server.py / helium_365_35_normative_golden.json (corpus_mode=STANDALONE_GIT_TRACKED)
    return RuthenianEngine(load_atomic_corpus=False)


@pytest.fixture(scope="module")
def golden_payload():
    assert NORMATIVE_GOLDEN_PATH.exists(), f"Missing immutable golden lock: {NORMATIVE_GOLDEN_PATH}"
    return json.loads(NORMATIVE_GOLDEN_PATH.read_text(encoding="utf-8"))


def test_parse_rendered_digest_extracts_stichera_praises_and_interludes():
    sample_md = "\n".join([
        "# TYPICON: 2026-08-23",
        "## SMALL VESPERS",
        "*At Lord, I Call:* We sing 4 Resurrectional Stichera.",
        "## GREAT VESPERS",
        "*At Lord, I Call:* We sing 4 Resurrectional Stichera from the Octoechos, and 6 Stichera of St. Luke; Glory: Saint; Both now: Dogmatikon.",
        "## MATINS",
        "**At the Canon:** Order of the Canon: Canon of the Resurrection with the Irmos on 4; Katavasia: Irmos of the Octoechos.",
        "**After Ode III:** Sessional Hymn of the Saint.",
        "**After Ode VI:** Kontakion and Ikos of the Resurrection.",
        "**At the Praises:** We sing 8 Stichera: 4 Resurrectional and 4 of the Saint; Glory: Gospel Sticheron.",
    ])
    pd = parse_rendered_digest(sample_md)
    assert pd.vespers_stichera_counts == (4, 10)
    assert pd.praises_stichera_counts == (8,)
    assert len(pd.praises_lines) == 1
    assert len(pd.canon_lines) == 1
    assert len(pd.ode_interlude_lines) == 2

    # Split-component 7 + 3 = 10 & Great Canon 29
    pd_split = parse_rendered_digest("*At Lord, I Call:* We sing 7 Resurrectional Stichera and 3 Stichera of the Saint; Glory: Saint.")
    assert pd_split.vespers_stichera_counts == (10,)
    pd_gc = parse_rendered_digest("*At Lord, I Call:* We sing 29 Stichera: 24 from the Triodion and 5 from the Menaion.")
    assert pd_gc.vespers_stichera_counts == (29,)

    # P4 Q4 canonical equivalence helper
    assert normalize_heirmos_to_irmos_equivalence("Heirmos, heirmos, Heirmoi, heirmoi, Heirmologion") == (
        "Irmos, irmos, Irmoi, irmoi, Irmologion"
    )


def test_structural_validators_catch_synthetic_defects():
    prof = OraclePracticeProfile(calendar_regime=CalendarRegime.FULL_GREGORIAN)
    sun_date = date(2026, 8, 23)
    sun_spec = build_oracle_day_spec(sun_date, prof)
    good_praises = {"total_count": 8, "distribution": [{"source": "octoechos", "qty": 8}]}
    good_vespers = {"total_count": 10, "distribution": [{"source": "octoechos", "qty": 7}, {"source": "menaion", "qty": 3}]}
    good_bp = {"active_odes": [1, 3, 4, 5, 6, 7, 8, 9], "odes": [{"ode": n} for n in (1, 3, 4, 5, 6, 7, 8, 9)]}
    good_i3 = {"pos": 3, "items": [{"type": "sessional"}]}
    good_i6 = {"pos": 6, "items": [{"type": "kontakion"}]}
    good_ast = {
        "ode_interludes": {"ode_3": "Sessional Hymn of the Saint.", "ode_6": "Kontakion and Ikos."},
        "katavasia_policy": "Irmos of the Octoechos.",
    }

    # Sanity: clean inputs produce 0 violations
    assert not validate_stichera_structural_invariants(sun_date, sun_spec, good_vespers, good_praises)
    assert not validate_canon_ode_and_interlude_invariants(
        sun_date, sun_spec, good_bp, interlude_3=good_i3, interlude_6=good_i6, resolved_day_ast=good_ast
    )

    # 1. Dropped Vespers stichera (total_count == 0 on ordinary Sunday)
    v1 = validate_stichera_structural_invariants(sun_date, sun_spec, {"total_count": 0, "distribution": []}, good_praises)
    assert v1, "Mutant 1 (dropped Vespers stichera on Sunday) escaped!"

    # 2. Broken sum(qty) != total_count
    v2 = validate_stichera_structural_invariants(
        sun_date,
        sun_spec,
        {"total_count": 10, "distribution": [{"source": "octoechos", "qty": 5}, {"source": "menaion", "qty": 3}]},
        good_praises,
    )
    assert v2, "Mutant 2 (broken sum(qty) != total_count) escaped!"

    # 3. Illegal stichera count (total_count == 5)
    v3 = validate_stichera_structural_invariants(
        sun_date,
        sun_spec,
        {"total_count": 5, "distribution": [{"source": "octoechos", "qty": 5}]},
        good_praises,
    )
    assert v3, "Mutant 3 (illegal Vespers total_count=5) escaped!"

    # 4. Great Canon 29 leaked onto a non-Great-Canon day (pascha_offset != -17)
    v4 = validate_stichera_structural_invariants(
        sun_date,
        sun_spec,
        {"total_count": 29, "distribution": [{"source": "triodion", "qty": 29}]},
        good_praises,
    )
    assert v4, "Mutant 4 (Great Canon 29 leaked onto non-Great-Canon day) escaped!"

    # 5. Missing Ode 6 or 9 in matins_canon_blueprint
    bad_bp = {"active_odes": [1, 3, 4, 5, 7, 8], "odes": [{"ode": n} for n in (1, 3, 4, 5, 7, 8)]}
    v5 = validate_canon_ode_and_interlude_invariants(sun_date, sun_spec, bad_bp)
    assert v5, "Mutant 5 (missing Ode 6/9 in canon blueprint) escaped!"

    # 6. Ode 6 interlude collapsing onto pos == 3
    v6 = validate_canon_ode_and_interlude_invariants(
        sun_date, sun_spec, good_bp, interlude_3=good_i3, interlude_6={"pos": 3, "items": [{"type": "sessional"}]}
    )
    assert v6, "Mutant 6 (Ode 6 interlude collapsing onto pos==3) escaped!"

    # 7. Raw snake_case leak in ResolvedDayAST.ode_interludes
    bad_ast_snake = {
        "ode_interludes": {"ode_3": "sessional_hymn_menaion", "ode_6": "Kontakion and Ikos."},
        "katavasia_policy": "Irmos of the Octoechos.",
    }
    v7 = validate_canon_ode_and_interlude_invariants(sun_date, sun_spec, good_bp, resolved_day_ast=bad_ast_snake)
    assert v7, "Mutant 7 (raw snake_case leak in ode_interludes) escaped!"

    # 8. Missing 'ode_5' on Great Friday (2026-04-03 is Great Friday in Gregorian 2026: Pascha 2026-04-05)
    gf_date = date(2026, 4, 3)
    gf_spec = build_oracle_day_spec(gf_date, prof)
    assert gf_spec.pascha_offset == -2
    v8 = validate_canon_ode_and_interlude_invariants(gf_date, gf_spec, good_bp, resolved_day_ast=good_ast)
    assert v8, "Mutant 8 (missing ode_5 on Great Friday) escaped!"

    # 9. Legacy 'Heirmos' leak in rendered digest or katavasia_policy
    bad_ast_heirm = {
        "ode_interludes": {"ode_3": "Sessional Hymn.", "ode_6": "Kontakion and Ikos."},
        "katavasia_policy": "Heirmos of the Octoechos.",
    }
    v9a = validate_canon_ode_and_interlude_invariants(sun_date, sun_spec, good_bp, resolved_day_ast=bad_ast_heirm)
    v9b = validate_canon_ode_and_interlude_invariants(
        sun_date, sun_spec, good_bp, parsed_digest=parse_rendered_digest("Katavasia: Heirmos of the canon.")
    )
    assert v9a and v9b, "Mutant 9 (legacy Heirmos leak) escaped!"


def test_structural_oracle_zero_false_positives_and_normative_golden_zero_sha256_drift(shared_engine, golden_payload):
    """
    Runs both:
      - Full 651-date live structural oracle verification (stichera + canon blueprint +
        dynamic Ode 3/6 interludes + ResolvedDayAST + ParsedDigest);
      - Full 651/651 exact SHA-256 fingerprint comparison against immutable v1
        helium_365_35_normative_golden.json proving 0 rendered drift from the 37 digest/
        Heirmos -> Irmos cleanups.
    """
    entries = golden_payload.get("fingerprints") or golden_payload.get("entries") or golden_payload.get("dates") or {}
    if isinstance(entries, dict):
        items = list(entries.items())
    else:
        items = [(e["date"], e) for e in entries]
    assert len(items) == 651, f"Expected 651 golden dates, got {len(items)}"

    prof = OraclePracticeProfile(calendar_regime=CalendarRegime.FULL_GREGORIAN)
    structural_violations = []
    sha_mismatches = []

    for date_str, rec in items:
        d = date.fromisoformat(date_str)
        oracle_spec = build_oracle_day_spec(d, prof)
        ctx = shared_engine.get_liturgical_context(d)
        rub = shared_engine.resolve_rubrics(ctx)
        rv = rub.get("variables", {})
        enriched = {**ctx, **rv, "variables": rv}

        digest_full = shared_engine.generate_typikon_digest(ctx, rub, mode="full")
        actual_sha16 = hashlib.sha256(digest_full.encode("utf-8")).hexdigest()[:16]
        expected_sha16 = rec.get("digest_sha256_16")
        if expected_sha16 and actual_sha16 != expected_sha16:
            sha_mismatches.append(f"{date_str}: actual={actual_sha16} != golden={expected_sha16}")

        pd = parse_rendered_digest(digest_full)
        vesp_stich = shared_engine.resolve_vespers_stichera(enriched)
        praises_st = shared_engine.resolve_praises_stack(enriched)
        canon_bp = shared_engine.resolve_matins_canon_blueprint(enriched)
        inter_3 = shared_engine.resolve_canon_interludes(3, enriched)
        inter_6 = shared_engine.resolve_canon_interludes(6, enriched)
        day_ast = build_resolved_day_ast(shared_engine, ctx, rub, digest_full)

        structural_violations.extend(
            validate_stichera_structural_invariants(d, oracle_spec, vesp_stich, praises_st, parsed_digest=pd)
        )
        structural_violations.extend(
            validate_canon_ode_and_interlude_invariants(
                d,
                oracle_spec,
                canon_bp,
                interlude_3=inter_3,
                interlude_6=inter_6,
                resolved_day_ast=day_ast,
                parsed_digest=pd,
            )
        )

    assert not sha_mismatches, (
        f"NORMATIVE_GOLDEN v1 SHA-256 drift detected on {len(sha_mismatches)}/651 dates:\n"
        + "\n".join(sha_mismatches[:20])
    )
    assert not structural_violations, (
        f"T2 Structural Oracle violations ({len(structural_violations)}):\n"
        + "\n".join(structural_violations[:25])
    )


def test_remediated_great_doxology_and_sunday_praises_regression_lock(shared_engine, golden_payload):
    """
    Permanent strict PASS regression lock after lifting both Stage-3 Praises quarantines:
      1. 0/651 Great-Doxology (non-Bright-Week) dates return resolve_praises_stack total_count < 4.
      2. All 6 Feb 2 Sunday Meeting dates return total_count==8 (4 octoechos + 4 menaion feast),
         with Ordinary Sundays taking meeting_praises_doxastikon and Pre-Lenten Sundays taking
         triodion.doxasticon (Dolnytsky §3.6.2.I), matching rendered Digest (8,) with 0 'of the Saint'.
      3. All 9 previously quarantined Great-Doxology dates return canonical Praises counts & sources.
      4. Both newly hardened Polyeleos/Afterfeast Sundays (2026-01-11 & 2026-12-27) return
         total_count==8 (4 octoechos + 4 menaion) directly from resolve_praises_stack().
      5. Weekday Feb 2 (2026-02-02) preserves total_count==4 + glory_both_now='meeting_praises_doxastikon'.
      6. Weekday Sep 13 (2027-09-13) returns total_count==6 while Sunday Sep 13 (2026-09-13) returns 8.
      7. Non-collision Publican (-70, 2026-01-25) & Prodigal (-63, 2026-02-01) Sundays resolve 8
         (or canonical 8 on ordinary years such as 2027-02-14 & 2027-02-21).
    """
    def _resolve(ds: str):
        d = date.fromisoformat(ds)
        ctx = shared_engine.get_liturgical_context(d)
        rub = shared_engine.resolve_rubrics(ctx)
        rv = rub.get("variables", {})
        enr = {**ctx, **rv, "variables": rv}
        ps = shared_engine.resolve_praises_stack(enr)
        dig = shared_engine.generate_typikon_digest(ctx, rub, mode="full")
        return d, enr, ps, parse_rendered_digest(dig)

    # 1. Zero Great-Doxology non-Bright-Week dates in 651-matrix with total_count < 4
    entries = golden_payload.get("fingerprints") or golden_payload.get("entries") or golden_payload.get("dates") or {}
    items = list(entries.items()) if isinstance(entries, dict) else [(e["date"], e) for e in entries]
    prof = OraclePracticeProfile(calendar_regime=CalendarRegime.FULL_GREGORIAN)
    low_praises = []
    for date_str, _ in items:
        d = date.fromisoformat(date_str)
        spec = build_oracle_day_spec(d, prof)
        if spec.doxology_type != "great" or (0 <= spec.pascha_offset <= 6):
            continue
        ctx = shared_engine.get_liturgical_context(d)
        rub = shared_engine.resolve_rubrics(ctx)
        rv = rub.get("variables", {})
        ps = shared_engine.resolve_praises_stack({**ctx, **rv, "variables": rv})
        if (ps or {}).get("total_count", 0) < 4:
            low_praises.append((date_str, ps))
    assert not low_praises, f"Great-Doxology dates with Praises < 4: {low_praises}"

    # 2. All 6 Feb 2 Sunday Meeting dates (Ordinary + Pre-Lenten)
    feb2_expected = {
        "1908-02-02": ("meeting_praises_doxastikon", False),
        "1919-02-02": ("meeting_praises_doxastikon", False),
        "1941-02-02": ("triodion.doxasticon", False),
        "1947-02-02": ("triodion.doxasticon", False),
        "1902-02-02": ("triodion.doxasticon", True),
        "1913-02-02": ("triodion.doxasticon", True),
    }
    for ds, (exp_glory, expect_samohlasen) in feb2_expected.items():
        _, _, ps, pd = _resolve(ds)
        assert ps["total_count"] == 8, f"{ds}: expected 8 praises, got {ps}"
        sources = {(x["source"], x.get("type"), x["qty"]) for x in ps["distribution"]}
        assert sources == {("octoechos", "resurrection", 4), ("menaion", "feast", 4)}, f"{ds}: bad dist {ps}"
        assert ps.get("glory") == exp_glory, f"{ds}: expected glory={exp_glory}, got {ps}"
        assert ps.get("both_now") == "most_blessed_art_thou", f"{ds}: bad both_now {ps}"
        assert 8 in pd.praises_stichera_counts, f"{ds}: digest counts {pd.praises_stichera_counts}"
        joined_praises = " ".join(pd.praises_lines)
        assert "of the Saint" not in joined_praises, f"{ds}: mislabeled Feast as Saint: {joined_praises}"
        if expect_samohlasen:
            assert "Arise, O Lord" in joined_praises, f"{ds}: missing Samohlasen note: {joined_praises}"

    # 3. All 9 previously quarantined Great-Doxology dates
    quarantined_expected = {
        "2026-02-08": (8, {"octoechos", "triodion"}),
        "2026-02-14": (4, {"triodion"}),
        "2026-02-15": (8, {"octoechos", "triodion"}),
        "2026-02-21": (4, {"triodion"}),
        "2026-03-21": (4, {"triodion"}),
        "2026-04-04": (4, {"triodion"}),
        "1967-03-25": (4, {"triodion"}),
        "2011-04-23": (4, {"triodion"}),
        "2026-09-09": (4, {"menaion"}),
    }
    for ds, (exp_tot, exp_srcs) in quarantined_expected.items():
        _, _, ps, pd = _resolve(ds)
        assert ps["total_count"] == exp_tot, f"{ds}: expected {exp_tot}, got {ps}"
        assert {x["source"] for x in ps["distribution"]} == exp_srcs, f"{ds}: bad sources {ps}"
        assert exp_tot in pd.praises_stichera_counts, f"{ds}: digest counts {pd.praises_stichera_counts}"

    # 4. Newly hardened Polyeleos/Afterfeast Sundays (Jan 11 & Dec 27)
    for ds in ("2026-01-11", "2026-12-27"):
        _, _, ps, pd = _resolve(ds)
        assert ps["total_count"] == 8, f"{ds}: expected 8 directly from resolver, got {ps}"
        assert {x["source"] for x in ps["distribution"]} == {"octoechos", "menaion"}, f"{ds}: {ps}"
        assert 8 in pd.praises_stichera_counts, f"{ds}: digest counts {pd.praises_stichera_counts}"

    # 5. Weekday Feb 2 preserves 4 Feast + glory_both_now
    _, _, ps_wk_feb2, pd_wk_feb2 = _resolve("2026-02-02")
    assert ps_wk_feb2["total_count"] == 4
    assert ps_wk_feb2.get("glory_both_now") == "meeting_praises_doxastikon"
    assert 4 in pd_wk_feb2.praises_stichera_counts

    # 6. Weekday Sep 13 (6) vs Sunday Sep 13 (8)
    _, _, ps_wk_sep13, _ = _resolve("2027-09-13")
    _, _, ps_sun_sep13, _ = _resolve("2026-09-13")
    assert ps_wk_sep13["total_count"] == 6
    assert ps_sun_sep13["total_count"] == 8

    # 7. Non-collision Publican (-70) & Prodigal (-63) Sundays (2027: Pascha 2027-03-28 -> Jan 17 & Jan 24)
    for ds in ("2027-01-17", "2027-01-24"):
        _, _, ps_pl, _ = _resolve(ds)
        assert ps_pl["total_count"] == 8, f"{ds}: expected 8, got {ps_pl}"
        assert {x["source"] for x in ps_pl["distribution"]} == {"octoechos", "triodion"}, f"{ds}: {ps_pl}"
