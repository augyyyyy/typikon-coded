# -*- coding: utf-8 -*-
"""Stage 5 (Plan P5 Stage B1) Track B Seam-1 infrastructure guards (D8a readable_parts & D8b 02l preflight)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def test_zero_active_runtime_references_to_readable_parts():
    """D8a: verify 0 active runtime references to truncated readable_parts/ in json_db, engine, digest, and active scripts."""
    targets = [
        REPO_ROOT / "json_db" / "02a_logic_general.json",
        REPO_ROOT / "scripts" / "export_canonical_rubrics.py",
        REPO_ROOT / "scripts" / "run_inbox_ingestion.py",
    ]
    for path in targets:
        text = path.read_text(encoding="utf-8")
        assert "readable_parts" not in text, f"Active runtime reference to readable_parts/ remains in {path}"

    for subdir in ("engine", "digest"):
        for py_file in sorted((REPO_ROOT / subdir).rglob("*.py")):
            text = py_file.read_text(encoding="utf-8")
            assert "readable_parts" not in text, f"Active runtime reference to readable_parts/ remains in {py_file}"

    dep_notice = REPO_ROOT / "Data" / "Service Books" / "Typikon" / "readable_parts" / "DEPRECATED_TRUNCATED_MIRROR.md"
    assert dep_notice.is_file(), "Missing DEPRECATED_TRUNCATED_MIRROR.md notice in readable_parts/"
    notice_txt = dep_notice.read_text(encoding="utf-8")
    assert "Monuments/2010_Lviv_Typikon" in notice_txt


def test_02l_verify_integrity_and_hard_fail_preflight_guard():
    """D8b: verify --verify-02l-integrity read-only audit & default hard-fail guard (--allow-drifted override)."""
    from scripts import ingest_monument_corpora as imc

    report = imc.verify_02l_integrity(max_drift_pct=5.0)
    assert report["mode"] == "verify-02l-integrity"
    assert report["target_monuments_checked"] == 10
    assert "2010_lviv_typikon" in report["per_monument"]
    for mid in imc.CEREMONIAL_TARGET_MONUMENTS:
        entry = report["per_monument"][mid]
        assert "resolved_02l_ids" in entry and "total_02l_ids" in entry
        assert "nw_drift_pct" in entry

    drifted_mock = {
        "mode": "verify-02l-integrity",
        "max_drift_pct_threshold": 5.0,
        "target_monuments_checked": 10,
        "all_passed": False,
        "failed_monuments": ["2010_lviv_typikon"],
        "per_monument": {},
    }
    with patch.object(imc, "verify_02l_integrity", return_value=drifted_mock):
        with pytest.raises(RuntimeError, match="D8b PREFLIGHT GUARD BLOCKED 02l WRITE"):
            imc._preflight_02l_guard(allow_drifted=False, max_drift_pct=5.0)
        res = imc._preflight_02l_guard(allow_drifted=True, max_drift_pct=5.0)
        assert res["all_passed"] is False
