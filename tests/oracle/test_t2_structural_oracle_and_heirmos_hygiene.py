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
    is_quarantined_zero_praises,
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


@pytest.mark.xfail(
    strict=True,
    reason="Tracked T2 surfaced rubric defects (Plan P4 D1): 9 Great-Doxology dates return resolve_praises_stack total_count==0",
)
def test_known_zero_praises_great_doxology_defects_strict_xfail(shared_engine, golden_payload):
    """
    Strictly tracks the 9 quarantined Great-Doxology zero-Praises dates so that any future
    engine remediation immediately turns this xfail into an XPASS alert for un-quarantining.
    """
    entries = golden_payload.get("fingerprints") or golden_payload.get("entries") or golden_payload.get("dates") or {}
    items = list(entries.items()) if isinstance(entries, dict) else [(e["date"], e) for e in entries]
    prof = OraclePracticeProfile(calendar_regime=CalendarRegime.FULL_GREGORIAN)
    zero_praises = []
    for date_str, _ in items:
        d = date.fromisoformat(date_str)
        oracle_spec = build_oracle_day_spec(d, prof)
        if not is_quarantined_zero_praises(oracle_spec) or oracle_spec.doxology_type != "great":
            continue
        ctx = shared_engine.get_liturgical_context(d)
        rub = shared_engine.resolve_rubrics(ctx)
        rv = rub.get("variables", {})
        enriched = {**ctx, **rv, "variables": rv}
        ps = shared_engine.resolve_praises_stack(enriched)
        if (ps or {}).get("total_count", 0) == 0:
            zero_praises.append(date_str)
    assert not zero_praises, f"Quarantined Great-Doxology zero-Praises dates still active ({len(zero_praises)}): {zero_praises}"
