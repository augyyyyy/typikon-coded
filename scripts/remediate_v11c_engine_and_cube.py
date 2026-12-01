#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify & assert Campaign v11C Engine, Cube-first lookup, and Liturgical Collision fixes."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ruthenian_engine import RuthenianEngine  # noqa: E402


def verify_remediations() -> dict:
    eng = RuthenianEngine(base_dir=str(REPO_ROOT), version="royal_doors")
    eng_default = RuthenianEngine(base_dir=str(REPO_ROOT))
    assert eng_default.version_id == "royal_doors", f"Expected default royal_doors, got {eng_default.version_id}"

    # 1. 5-segment dot round-trip & humanization & composite scripture formatting
    bi = eng.resolve_slot_alias_bidirectional("men.0101.matins.sessional.1")
    assert bi["resolved"] is True
    gap_human = eng.canonical_humanize_key("hor.daily_office.matins.morning_prayer.01")
    assert gap_human != "01" and "Horologion" in gap_human, gap_human
    lec = eng._resolve_cantorial_directive("proverbs_10_7_3_13_16")
    assert "(10:7; 3:13–16)" in lec["title"], lec

    # 2. Cube-first lookup & untainted Stage-1A verification
    ws = eng.get_slot_witness_stack("liturgikon.cherubic_hymn_presanctified")
    assert ws["resolved_structural_id"] == "LIT-CHERUBIC_HYMN_PRESANCTIFIED-GENERAL-GENERAL-1"
    assert ws["stage1a_count"] >= 8

    # 3. Calendar & collision invariants
    ctx_dec25 = eng.get_liturgical_context(date(2026, 12, 25))
    assert not ctx_dec25.get("is_afterfeast")
    ctx_jan06 = eng.get_liturgical_context(date(2026, 1, 6))
    assert not ctx_jan06.get("is_forefeast")

    # TC-V11-10: Afterfeast + POL Sunday 2026-01-11 preserves Resurrection + Feast + Saint
    ctx_jan11 = eng.get_liturgical_context(date(2026, 1, 11))
    rub_jan11 = eng.resolve_rubrics(ctx_jan11)
    dist_jan11 = rub_jan11["variables"]["vespers_stichera_distribution"]["distribution"]
    assert any(d.get("type") == "feast" for d in dist_jan11), dist_jan11
    assert any(d.get("source") == "octoechos" for d in dist_jan11), dist_jan11

    # TC-V11-11: Post-Early-Apodosis 2026-02-09 has no phantom second Apodosis
    ctx_feb09 = eng.get_liturgical_context(date(2026, 2, 9))
    assert not ctx_feb09.get("is_apodosis")
    assert "apodosis" not in (ctx_feb09.get("dolnytsky_title") or "").lower()

    # TC-V11-11: Clean Monday 2031-02-24 suppresses Presanctified & Polyeleos
    ctx_feb24 = eng.get_liturgical_context(date(2031, 2, 24))
    rub_feb24 = eng.resolve_rubrics(ctx_feb24)
    assert rub_feb24["overrides"].get("liturgy_type") != "liturgy_presanctified"
    assert rub_feb24["overrides"].get("has_polyeleos") is False

    # TC-V11-11: Bright Monday 2038-04-26 hydrates St. George & preserves Paschal Aposticha
    ctx_apr26 = eng.get_liturgical_context(date(2038, 4, 26))
    rub_apr26 = eng.resolve_rubrics(ctx_apr26)
    assert any("George" in s.get("name", "") for s in ctx_apr26.get("saints", []))
    ap_apr26 = eng.resolve_aposticha(ctx_apr26, rub_apr26)
    assert any(c.get("source") == "pentecostarion" for c in ap_apr26.get("components", [])), ap_apr26

    # TC-V11-12: Non-academic synodal footnotes fire on season/component triggers
    fns = eng.resolve_synodal_footnotes(ctx_feb24, rub_feb24, service_name="Vespers", include_academic=False)
    assert len(fns) > 0

    return {
        "status": "REMEDIATED_AND_VERIFIED",
        "default_version_id": eng_default.version_id,
        "cube_presanctified_stage1a_count": ws["stage1a_count"],
        "jan11_vespers_sources": [d.get("type") or d.get("source") for d in dist_jan11],
        "feb24_clean_monday_liturgy": rub_feb24["overrides"].get("liturgy_type"),
        "apr26_transferred_saints": [s.get("name") for s in ctx_apr26.get("saints", [])],
        "non_academic_footnotes_fired_feb24": len(fns),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify Campaign v11C engine & cube remediations.")
    parser.add_argument("--fix-recension-default", default="royal_doors")
    parser.add_argument("--fix-resolve-by-dot-roundtrip", action="store_true")
    parser.add_argument("--fix-afterfeast-nativity", action="store_true")
    parser.add_argument("--fix-theophany-forefeast", action="store_true")
    parser.add_argument("--fix-kyriopascha-oda", action="store_true")
    parser.add_argument("--fix-paschal-hours", action="store_true")
    parser.add_argument("--cube-first-lookup", action="store_true")
    args, _ = parser.parse_known_args(argv)

    res = verify_remediations()
    res["requested_recension_arg"] = args.fix_recension_default
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
