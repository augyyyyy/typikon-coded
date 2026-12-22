#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Deterministic regression tests for Layer-1 Canonical Canonical Rubric Exports,
Service-Rank Partition Invariants (CASE_02b / CASE_05 / CASE_10 / CASE_20),
and Blocking OCR / Canonical Rubric Provenance Gates.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from scripts.audit_service_booklet import CanonicalBookletAuditor
from scripts.export_canonical_rubrics import EXPORT_DIR, SCHEMA_PATH, compile_exports
from scripts.ocr_and_rubric_hygiene_gate import (
    scan_text_for_ocr_defects,
    verify_canonical_rubric_provenance,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_canonical_rubric_exports_exist_and_match_deterministic_compile():
    services = ["great_vespers", "daily_vespers", "great_matins"]
    exports, manifest = compile_exports(services)

    on_disk_manifest = json.loads((EXPORT_DIR / "manifest.json").read_text(encoding="utf-8"))
    assert on_disk_manifest == manifest

    try:
        import jsonschema

        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    except ImportError:
        schema = None

    for slug in services:
        path = EXPORT_DIR / f"{slug}.json"
        assert path.is_file(), f"Missing canonical export: {path}"
        on_disk = json.loads(path.read_text(encoding="utf-8"))
        assert on_disk == exports[slug], f"Export drift detected in {slug}.json"
        if schema is not None:
            jsonschema.validate(instance=on_disk, schema=schema)
        assert verify_canonical_rubric_provenance(on_disk, str(path)) == []


def test_great_vespers_vs_daily_vespers_partition_invariants():
    gv = json.loads((EXPORT_DIR / "great_vespers.json").read_text(encoding="utf-8"))
    dv = json.loads((EXPORT_DIR / "daily_vespers.json").read_text(encoding="utf-8"))

    gv_by_id = {row["case_id"]: row for row in gv["paradigm_matrix"]}
    dv_by_id = {row["case_id"]: row for row in dv["paradigm_matrix"]}

    # Weekday Great Doxology (CASE_02b) & Weekday Apodosis (CASE_20) strictly Daily Vespers
    assert gv_by_id["CASE_02b"]["status"] == "prohibited"
    assert gv_by_id["CASE_20"]["status"] == "prohibited"
    assert dv_by_id["CASE_02b"]["status"] == "authorized"
    assert dv_by_id["CASE_20"]["status"] == "authorized"
    assert dv_by_id["CASE_02b"]["stichera_count_allowed"] == [6]
    assert dv_by_id["CASE_20"]["stichera_count_allowed"] == [6]

    # Lowest weekday rank for Great Vespers: CASE_05 (6 or 8)
    assert gv_by_id["CASE_05"]["status"] == "authorized"
    assert gv_by_id["CASE_05"]["stichera_count_allowed"] == [6, 8]

    # Great Feast of the Lord: CASE_10 strictly 8 stichera (Dolnytsky Part II §2.10 L513)
    assert gv_by_id["CASE_10"]["status"] == "authorized"
    assert gv_by_id["CASE_10"]["stichera_count_allowed"] == [8]


def test_booklet_auditor_rejects_case_02b_and_case_20_in_great_vespers(tmp_path: Path):
    auditor = CanonicalBookletAuditor(service_type="great_vespers")
    bad_booklet = tmp_path / "bad_gv.md"
    bad_booklet.write_text(
        "# Great Vespers Test\n"
        "## Appendix\n"
        "| **CASE_02b** | Weekday Great Doxology | **6** |\n"
        "| **CASE_20** | Weekday Apodosis | **8** |\n"
        "| **CASE_10** | Feast of the Lord | **10** |\n"
        "| **CASE_05** | Weekday Polyeleos | **6 or 8** |\n",
        encoding="utf-8",
    )
    report = auditor.audit_file(bad_booklet)
    discrepancies = report["layer_3_appendix"]["database_discrepancies"]
    joined = "\n".join(discrepancies)
    assert "CASE_02b" in joined
    assert "CASE_20" in joined
    assert "CASE_10" in joined
    assert "CASE_05" not in joined


def test_hygiene_gate_blocks_ocr_defects_and_unverified_canonical_rubric():
    # 1. OCR / mojibake / border noise / stray I / pipe leak detectors
    assert any(d["defect_class"] == "mojibake" for d in scan_text_for_ocr_defects("Bo>KecTBCHHa Jliiypria", "test"))
    assert any(d["defect_class"] == "border_noise" for d in scan_text_for_ocr_defects("K35a5a5H5E5 text", "test"))
    assert any(d["defect_class"] == "stray_ocr_I" for d in scan_text_for_ocr_defects("pray for and I his people", "test"))
    assert any(d["defect_class"] == "broken_word" for d in scan_text_for_ocr_defects("Let us be atten § tive!", "test"))
    assert any(d["defect_class"] == "raw_pipe_table_leak" for d in scan_text_for_ocr_defects("Prayer |\n| continued", "test"))
    assert scan_text_for_ocr_defects("Lord, I have cried to You, hear me. Part I.", "test") == []

    # 1b. SGC-13 FP exclusions: pure hex tokens & HTML/XML <tag>word / </tag>word
    assert scan_text_for_ocr_defects("sha256: a5a5a5a5a5a5a5a5deadbeef0123456789abcdef 00000000000000", "test") == []
    assert scan_text_for_ocr_defects("<span>Kyrie</span>eleison <div>hello</div>world", "test") == []
    # True defects appearing after excluded tokens must still be caught
    assert any(
        d["defect_class"] == "border_noise"
        for d in scan_text_for_ocr_defects("a5a5a5a5a5a5 K35a5a5H5E5", "test")
    )
    assert any(
        d["defect_class"] == "mojibake"
        for d in scan_text_for_ocr_defects("<span>clean</span>word Foo>BarBaz", "test")
    )

    # 2. Tampered Layer-1 export fails provenance check
    gv = json.loads((EXPORT_DIR / "great_vespers.json").read_text(encoding="utf-8"))
    tampered = copy.deepcopy(gv)
    tampered["entries"][0]["text"] += " TAMPERED"
    tamper_defects = verify_canonical_rubric_provenance(tampered, "tampered_gv.json")
    assert any(d["defect_class"] == "unverified_canonical_rubric_synthesis" for d in tamper_defects)

    # 3. Downstream LLM-synthesized CANONICAL_RUBRIC entry without SHA-256 pin & with fabricated Dolnytsky Litiya counts fails
    fake_kv = {
        "entries": {
            "CANONICAL_RUBRIC.GREAT_VESPERS.05": {
                "source_id": "DOLNYTSKY_PART1_STRUCTURE",
                "section": "§1.2",
                "text": "Respond Lord, have mercy (40x, 50x, 30x, 3x).",
            }
        }
    }
    kv_defects = verify_canonical_rubric_provenance(fake_kv, "fake_kv.json")
    assert len(kv_defects) >= 2
    assert all(d["defect_class"] == "unverified_canonical_rubric_synthesis" for d in kv_defects)
