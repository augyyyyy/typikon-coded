#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Permanent Hub ratchet test for Track 1/2.1/3.1-3.2 (Campaign 2 / Plan 6b2b5647):
- Asserts 0 ejected Short Typikon sidecar files or imports remain in Typikon Coded.
- Asserts 0 active short_typikon / SHORT_TYPIKON. symbols in engine/, scripts/, schemas/, .agents/skills/.
- Asserts 2014 Stamford DEPRECATED_WITNESS_ONLY quarantine notice, runtime deprecation_status,
  and Cantor Dashboard UI removal + warning badge.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from ruthenian_engine import RuthenianEngine

REPO_ROOT = Path(__file__).resolve().parent.parent.parent

EXCLUDED_TOP_DIRS = {
    ".git",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    "scratch",
}
EXCLUDED_REL_PREFIXES = (
    "reports/archive_cold",
    "reports/_archive",
    "docs/historical_artifacts",
)


def _iter_repo_files():
    for root, dirs, files in os.walk(REPO_ROOT):
        rel_root = Path(root).relative_to(REPO_ROOT).as_posix()
        dirs[:] = [
            d
            for d in dirs
            if d not in EXCLUDED_TOP_DIRS
            and not any(
                (f"{rel_root}/{d}" if rel_root != "." else d).startswith(pref)
                for pref in EXCLUDED_REL_PREFIXES
            )
        ]
        for fname in files:
            p = Path(root) / fname
            yield p, p.relative_to(REPO_ROOT).as_posix()


def test_zero_ejected_short_typikon_files_remain():
    forbidden_name_fragments = (
        "stamford_short_typikon",
        "compile_stamford_office",
        "short_typikon_exports",
    )
    hits = []
    for _p, rel in _iter_repo_files():
        low = rel.lower()
        if any(frag in low for frag in forbidden_name_fragments):
            hits.append(rel)
    assert not hits, f"Ejected Short Typikon files still present in Typikon Coded: {hits}"


def test_zero_imports_from_ejected_short_typikon():
    import_pat = re.compile(
        r"(?:\.\./Short\s+Typikon|scripts\.stamford_short_typikon|scripts\.compile_stamford_office)"
    )
    hits = []
    for subdir in ("engine", "digest", "scripts", "tests", "Data/prototypes"):
        base = REPO_ROOT / subdir
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*.py")):
            if p.name == Path(__file__).name:
                continue
            txt = p.read_text(encoding="utf-8", errors="replace")
            if import_pat.search(txt):
                hits.append(p.relative_to(REPO_ROOT).as_posix())
    assert not hits, f"Forbidden imports referencing ejected Short Typikon found in: {hits}"


def test_zero_active_short_typikon_symbols_in_hub_code_and_skills():
    # Allow explicit rejection literal in ocr_and_rubric_hygiene_gate.py Case B guard
    hits = []
    scan_dirs = ("engine", "scripts", "Data/schemas/schemas", ".agents/skills")
    sym_pat = re.compile(r"\b(?:short_typikon|SHORT_TYPIKON\.)")
    for subdir in scan_dirs:
        base = REPO_ROOT / subdir
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in (".py", ".json", ".md"):
                continue
            if "__pycache__" in p.parts:
                continue
            rel = p.relative_to(REPO_ROOT).as_posix()
            txt = p.read_text(encoding="utf-8", errors="replace")
            for idx, line in enumerate(txt.splitlines(), 1):
                if sym_pat.search(line):
                    # Permit the blocking deprecation detector in ocr_and_rubric_hygiene_gate.py
                    if rel == "scripts/ocr_and_rubric_hygiene_gate.py" and (
                        'startswith("SHORT_TYPIKON.")' in line
                        or "legacy ejected SHORT_TYPIKON.* keys" in line
                    ):
                        continue
                    hits.append(f"{rel}:{idx}: {line.strip()[:120]}")
    assert not hits, f"Active short_typikon/SHORT_TYPIKON symbols found:\n" + "\n".join(hits)


def test_stamford_deprecated_witness_banner_and_canonical_exports_exist():
    banner = REPO_ROOT / "Data" / "Service Books" / "Recensions" / "Stamford Divine Office" / "DEPRECATED_WITNESS_ONLY.md"
    assert banner.is_file(), "Missing DEPRECATED_WITNESS_ONLY.md quarantine notice"
    banner_txt = banner.read_text(encoding="utf-8")
    assert "DEPRECATED_WITNESS_ONLY" in banner_txt

    manifest_path = REPO_ROOT / "Data" / "Output" / "canonical_rubric_exports" / "manifest.json"
    assert manifest_path.is_file(), "Missing Data/Output/canonical_rubric_exports/manifest.json"
    manifest_raw = manifest_path.read_text(encoding="utf-8")
    assert "CANONICAL_RUBRIC." in manifest_raw
    assert "SHORT_TYPIKON." not in manifest_raw
    manifest = json.loads(manifest_raw)
    assert manifest.get("services"), "manifest.json has no services"


def test_cantor_dashboard_ui_removes_stamford_primary_and_renders_badge():
    index_html = (REPO_ROOT / "Data" / "prototypes" / "cantor_dashboard" / "index.html").read_text(encoding="utf-8")
    assert 'value="stamford_2014"' not in index_html, "stamford_2014 must not be a primary selectable option"
    assert "[DEPRECATED 2014 STAMFORD FALLBACK]" in index_html, "Missing [DEPRECATED 2014 STAMFORD FALLBACK] badge"


def test_engine_stamford_fallback_emits_deprecation_status():
    eng = RuthenianEngine(version="royal_doors", strict_corpus_mode=False, load_atomic_corpus=False)
    # Find a key present in stamford_db that is absent/stubbed in royal_doors_db
    fallback_hit = None
    for k in sorted((getattr(eng, "stamford_db", {}) or {}).keys()):
        res = eng.get_text(k)
        if isinstance(res, dict) and res.get("recension_resolved") in ("stamford_2014", "stamford"):
            fallback_hit = (k, res)
            break
    assert fallback_hit is not None, "Expected at least one non-strict Stamford fallback key for deprecation check"
    key_used, rec = fallback_hit
    assert rec.get("deprecation_status") == "DEPRECATED_WITNESS_ONLY", (
        f"Expected deprecation_status='DEPRECATED_WITNESS_ONLY' for Stamford fallback key {key_used}, got {rec.get('deprecation_status')!r}"
    )
