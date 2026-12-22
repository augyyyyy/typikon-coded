#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Blocking OCR/Text-Hygiene & Canonical Rubric Provenance Gate (can_fail=True).

Aligned with Parent Hub 357984c0 (`ocr_lineage_resume_brief.md`) defect taxonomy:
  - mojibake (UTF-8/CP1251/CP1252 decode garble, Cyrillic-as-Latin OCR, U+FFFD)
  - border_noise (ornamental OCR border gibberish e.g. K35a5a5H5..., DHHSasa...)
  - stray_ocr_I (isolated OCR capital 'I' inside lowercase clauses)
  - raw_pipe_table_leak (leaked `|\\n|` pipes or `<br>` inside prose fields)
  - broken_word / split_italic (`atten § tive`, `re fuge`, split section-sign words)
  - unverified_canonical_rubric_synthesis (CANONICAL_RUBRIC.* lacking SHA-256 export
    provenance, legacy ejected SHORT_TYPIKON.* keys, invalid Dolnytsky/Ordo line slices,
    prohibited Great Vespers paradigms CASE_02b/CASE_20, or fabricated Dolnytsky §1.2 Litiya counts)

Exits 0 on clean pass, 1 on any blocking violation.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
else:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

EXPORT_DIR = PROJECT_ROOT / "Data" / "Output" / "canonical_rubric_exports"
MANIFEST_PATH = EXPORT_DIR / "manifest.json"
ORDO_PATH = PROJECT_ROOT / "Data" / "Service Books" / "Typikon" / "Ordo" / "Ordo_Celebrationis_1996_CLEAN.md"

MOJIBAKE_PATTERNS: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    ("replacement_char", re.compile(r"\ufffd")),
    ("utf8_latin1_mojibake", re.compile(r"(?:Ã[\x80-\xbf]|â€[™œ“”–—]|Ð[\x80-\xbf]|Ñ[\x80-\xbf])")),
    ("cyrillic_as_latin_ocr", re.compile(r"\b(?:Bo>KecTBCHHa|Jliiypria|[A-Za-z]+>[A-Za-z]{4,})\b")),
)

BORDER_NOISE_REGEX = re.compile(
    r"(?:\b[A-Za-z0-9]{1,3}(?:5[A-Za-z]){3,}[A-Za-z0-9]*\b|\bDHHS[A-Za-z0-9]{4,}\b|\b([A-Za-z0-9]{1,2})\1{5,}\b)"
)

PURE_HEX_TOKEN_REGEX = re.compile(r"^[0-9a-fA-F]{6,}$")

STRAY_OCR_I_REGEX = re.compile(
    r"\b(?:and|the|of|to|in|for|with|from|at|by)\s+I\s+(?:his|her|their|the|our|your|lord|god|christ|spirit|church|people|mercy|peace|blessing|name|servants?)\b"
)

BROKEN_WORD_REGEX = re.compile(
    r"(?:\b[a-z]{2,}\s*§\s*[a-z]{2,}\b|\bre\s+fuge\b|\batten\s*§\s*tive\b)",
    re.IGNORECASE,
)

RAW_PIPE_LEAK_REGEX = re.compile(r"\|\s*\n\s*\||<br\s*/?>", re.IGNORECASE)

FABRICATED_LITIYA_COUNT_REGEX = re.compile(
    r"(?:40x\s*,?\s*(?:50x|30x)|50x\s*,?\s*30x|40\s*times.*50\s*times)",
    re.IGNORECASE,
)

PROHIBITED_GV_IDS = {"CASE_02", "CASE_02a", "CASE_02b", "CASE_03", "CASE_03a", "CASE_09", "CASE_14", "CASE_20"}


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_canonical_json(obj: Any) -> str:
    encoded = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return _sha256_bytes(encoded)


def scan_text_for_ocr_defects(text: str, location: str, *, is_markdown: bool = False) -> List[Dict[str, Any]]:
    """Scan text string for blocking OCR/mojibake/pipe-leak defects."""
    defects: List[Dict[str, Any]] = []

    for sub_kind, pat in MOJIBAKE_PATTERNS:
        for m in pat.finditer(text):
            if sub_kind == "cyrillic_as_latin_ocr":
                start = m.start()
                if (start >= 1 and text[start - 1] == "<") or (start >= 2 and text[start - 2 : start] == "</"):
                    continue
            defects.append({
                "defect_class": "mojibake",
                "subtype": sub_kind,
                "location": location,
                "snippet": m.group(0)[:60],
            })
            break

    for m_border in BORDER_NOISE_REGEX.finditer(text):
        if PURE_HEX_TOKEN_REGEX.fullmatch(m_border.group(0)):
            continue
        defects.append({
            "defect_class": "border_noise",
            "location": location,
            "snippet": m_border.group(0)[:60],
        })
        break

    m_stray = STRAY_OCR_I_REGEX.search(text)
    if m_stray:
        defects.append({
            "defect_class": "stray_ocr_I",
            "location": location,
            "snippet": m_stray.group(0)[:60],
        })

    m_broken = BROKEN_WORD_REGEX.search(text)
    if m_broken:
        defects.append({
            "defect_class": "broken_word",
            "location": location,
            "snippet": m_broken.group(0)[:60],
        })

    if not is_markdown:
        m_pipe = RAW_PIPE_LEAK_REGEX.search(text)
        if m_pipe:
            defects.append({
                "defect_class": "raw_pipe_table_leak",
                "location": location,
                "snippet": m_pipe.group(0)[:40],
            })

    return defects


def _verify_line_slice(rel_path: str, source_lines: str, expected_sha256: str) -> Optional[str]:
    full_path = PROJECT_ROOT / rel_path
    if not full_path.is_file():
        return f"Cited source_file missing on disk: {rel_path}"
    m = re.fullmatch(r"L(\d+)(?:-L(\d+))?", source_lines)
    if not m:
        return f"Invalid source_lines syntax: {source_lines}"
    start, end = int(m.group(1)), int(m.group(2) or m.group(1))
    lines = full_path.read_text(encoding="utf-8").splitlines()
    if start < 1 or end < start or end > len(lines):
        return f"source_lines {source_lines} out of range for {rel_path} ({len(lines)} lines)"
    excerpt = "\n".join(lines[start - 1 : end]).strip()
    actual_sha = _sha256_bytes(excerpt.encode("utf-8"))
    if actual_sha != expected_sha256:
        return f"excerpt_sha256 mismatch at {rel_path}:{source_lines} (got {actual_sha[:12]}, expected {expected_sha256[:12]})"
    return None


def _load_manifest_entry_hashes(manifest_path: Path) -> Tuple[Dict[str, str], Dict[str, str]]:
    """Return (service_slug -> export_sha256, entry_id -> entry_sha256)."""
    svc_hashes: Dict[str, str] = {}
    entry_hashes: Dict[str, str] = {}
    if not manifest_path.is_file():
        return svc_hashes, entry_hashes
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for slug, info in manifest.get("services", {}).items():
        svc_hashes[slug] = info.get("export_sha256", "")
        exp_path = PROJECT_ROOT / info.get("path", "")
        if exp_path.is_file():
            exp_data = json.loads(exp_path.read_text(encoding="utf-8"))
            for e in exp_data.get("entries", []):
                if isinstance(e, dict) and e.get("entry_id") and e.get("entry_sha256"):
                    entry_hashes[e["entry_id"]] = e["entry_sha256"]
    return svc_hashes, entry_hashes


def verify_canonical_rubric_provenance(
    payload: Any,
    location: str,
    manifest_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """Verify Layer-1 Canonical Rubric export OR downstream KV JSON against Typikon Coded provenance."""
    defects: List[Dict[str, Any]] = []
    m_path = manifest_path or MANIFEST_PATH
    svc_hashes, entry_hashes = _load_manifest_entry_hashes(m_path)
    ordo_text = ORDO_PATH.read_text(encoding="utf-8") if ORDO_PATH.is_file() else ""

    if not isinstance(payload, dict):
        return defects

    # Case A: Canonical Rubric Export file (entries is a list)
    if payload.get("layer") == "LAYER_1_TYPIKON_STRUCTURAL_LAW" and isinstance(payload.get("entries"), list):
        slug = str(payload.get("service_slug", ""))
        body = {k: v for k, v in payload.items() if k != "export_sha256"}
        recomputed = _sha256_canonical_json(body)
        if payload.get("export_sha256") != recomputed:
            defects.append({
                "defect_class": "unverified_canonical_rubric_synthesis",
                "location": location,
                "reason": "export_sha256 tamper/mismatch against canonical payload",
            })
        if slug in svc_hashes and svc_hashes[slug] != payload.get("export_sha256"):
            defects.append({
                "defect_class": "unverified_canonical_rubric_synthesis",
                "location": location,
                "reason": f"export_sha256 does not match manifest.json for '{slug}'",
            })

        # Verify Great Vespers paradigm matrix prohibitions
        if slug == "great_vespers":
            for row in payload.get("paradigm_matrix", []):
                cid = row.get("case_id", "")
                if row.get("status") == "authorized" and cid in PROHIBITED_GV_IDS:
                    defects.append({
                        "defect_class": "unverified_canonical_rubric_synthesis",
                        "location": f"{location}:paradigm_matrix:{cid}",
                        "reason": f"Prohibited Daily Vespers paradigm '{cid}' authorized in great_vespers",
                    })
                if row.get("status") == "authorized" and cid == "CASE_10":
                    allowed = row.get("stichera_count_allowed", [])
                    if allowed != [8]:
                        defects.append({
                            "defect_class": "unverified_canonical_rubric_synthesis",
                            "location": f"{location}:paradigm_matrix:CASE_10",
                            "reason": f"CASE_10 Feast of the Lord must be [8], got {allowed}",
                        })

        for entry in payload.get("entries", []):
            eid = entry.get("entry_id", "UNKNOWN")
            eloc = f"{location}:{eid}"
            e_body = {k: v for k, v in entry.items() if k != "entry_sha256"}
            if entry.get("entry_sha256") != _sha256_canonical_json(e_body):
                defects.append({
                    "defect_class": "unverified_canonical_rubric_synthesis",
                    "location": eloc,
                    "reason": "entry_sha256 tamper/mismatch",
                })
            text = str(entry.get("text", ""))
            defects.extend(scan_text_for_ocr_defects(text, eloc, is_markdown=False))
            if FABRICATED_LITIYA_COUNT_REGEX.search(text):
                defects.append({
                    "defect_class": "unverified_canonical_rubric_synthesis",
                    "location": eloc,
                    "reason": "Unanchored numeric Litiya repetition counts (40x/50x/30x) prohibited in Layer-1 Dolnytsky/Ordo export",
                })
            for idx, cit in enumerate(entry.get("citations", [])):
                err = _verify_line_slice(
                    cit.get("source_file", ""),
                    cit.get("source_lines", ""),
                    cit.get("excerpt_sha256", ""),
                )
                if err:
                    defects.append({
                        "defect_class": "unverified_canonical_rubric_synthesis",
                        "location": f"{eloc}:citations[{idx}]",
                        "reason": err,
                    })
                ordo_ref = str(cit.get("ordo_ref", ""))
                if ordo_ref and ordo_ref != "N/A":
                    for num in re.findall(r"§(\d+)", ordo_ref):
                        if not re.search(rf"^#####\s+{num}\.\s+", ordo_text, re.MULTILINE):
                            defects.append({
                                "defect_class": "unverified_canonical_rubric_synthesis",
                                "location": f"{eloc}:citations[{idx}]",
                                "reason": f"Ordo §{num} not found in Ordo_Celebrationis_1996_CLEAN.md",
                            })
        return defects

    # Case B: Downstream KV JSON (e.g., Parish Administration rubric_and_choreography_kv.json)
    entries_obj = payload.get("entries") if isinstance(payload.get("entries"), dict) else payload
    if isinstance(entries_obj, dict):
        for k, v in entries_obj.items():
            k_str = str(k)
            if k_str.startswith("SHORT_TYPIKON."):
                defects.append({
                    "defect_class": "unverified_canonical_rubric_synthesis",
                    "location": f"{location}:{k}",
                    "reason": f"Deprecated ejected key prefix in {k}; migrate to CANONICAL_RUBRIC.*",
                })
                continue
            if not k_str.startswith("CANONICAL_RUBRIC.") or not isinstance(v, dict):
                continue
            eloc = f"{location}:{k}"
            text = str(v.get("text") or v.get("content") or "")
            defects.extend(scan_text_for_ocr_defects(text, eloc, is_markdown=False))

            # Must carry verified entry_sha256 pinned to Typikon Coded manifest
            pinned_hash = v.get("entry_sha256") or (v.get("metadata", {}).get("entry_sha256") if isinstance(v.get("metadata"), dict) else None)
            expected_hash = entry_hashes.get(k)
            if not pinned_hash or (expected_hash and pinned_hash != expected_hash):
                defects.append({
                    "defect_class": "unverified_canonical_rubric_synthesis",
                    "location": eloc,
                    "reason": (
                        f"Downstream {k} lacks verified Typikon Coded entry_sha256 pin "
                        f"(source_id={v.get('source_id')!r}, section={v.get('section')!r}); "
                        "consume Data/Output/canonical_rubric_exports/<service_slug>.json read-only."
                    ),
                })

            # Hard-block fabricated Litiya counts tagged under Dolnytsky Part 1
            if str(v.get("source_id", "")).upper().startswith("DOLNYTSKY") and FABRICATED_LITIYA_COUNT_REGEX.search(text):
                defects.append({
                    "defect_class": "unverified_canonical_rubric_synthesis",
                    "location": eloc,
                    "reason": "Fabricated Litiya counts (40x/50x/30x) stamped under Dolnytsky source_id",
                })

    return defects


def audit_target_path(target: Path) -> List[Dict[str, Any]]:
    defects: List[Dict[str, Any]] = []
    if target.is_dir():
        files = sorted(list(target.rglob("*.json")) + list(target.rglob("*.md")))
    else:
        files = [target]

    for fp in files:
        rel = str(fp)
        try:
            rel = str(fp.resolve().relative_to(PROJECT_ROOT)).replace("\\", "/")
        except ValueError:
            rel = str(fp.resolve()).replace("\\", "/")

        if fp.suffix.lower() == ".md":
            txt = fp.read_text(encoding="utf-8", errors="replace")
            defects.extend(scan_text_for_ocr_defects(txt, rel, is_markdown=True))
        elif fp.suffix.lower() == ".json":
            if fp.name == "manifest.json":
                continue
            try:
                data = json.loads(fp.read_text(encoding="utf-8"))
            except Exception as e:
                defects.append({"defect_class": "json_parse_error", "location": rel, "reason": str(e)})
                continue
            defects.extend(verify_canonical_rubric_provenance(data, rel))
            # Recursively scan string fields in non-export JSON files
            if data.get("layer") != "LAYER_1_TYPIKON_STRUCTURAL_LAW":
                def _walk(obj: Any, path_str: str) -> None:
                    if isinstance(obj, dict):
                        for dk, dv in obj.items():
                            _walk(dv, f"{path_str}.{dk}" if path_str else dk)
                    elif isinstance(obj, list):
                        for idx, item in enumerate(obj):
                            _walk(item, f"{path_str}[{idx}]")
                    elif isinstance(obj, str) and len(obj) >= 4:
                        defects.extend(scan_text_for_ocr_defects(obj, f"{rel}:{path_str}", is_markdown=False))

                _walk(data, "")

    return defects


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Blocking OCR/Text-Hygiene & Canonical Rubric Provenance Gate.")
    parser.add_argument(
        "--target",
        nargs="+",
        help="Optional target file(s) or directory(ies) to audit. Defaults to Canonical Rubric exports + Rubrics/*.md.",
    )
    args = parser.parse_args(argv)

    targets = (
        [Path(t) for t in args.target]
        if args.target
        else [EXPORT_DIR, PROJECT_ROOT / "Rubrics"]
    )
    all_defects: List[Dict[str, Any]] = []
    for t in targets:
        if not t.exists():
            all_defects.append({"defect_class": "missing_target", "location": str(t), "reason": "Path does not exist"})
            continue
        all_defects.extend(audit_target_path(t))

    summary = {
        "status": "PASS" if not all_defects else "FAIL",
        "can_fail": True,
        "defect_count": len(all_defects),
        "defects_sample": all_defects[:10],
    }
    print(json.dumps(summary, ensure_ascii=False))
    return 0 if not all_defects else 1


if __name__ == "__main__":
    raise SystemExit(main())
