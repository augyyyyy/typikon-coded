#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Relocate/archive Drive-C binary scans/PDFs out of workspace into cold vault & update deliverables_manifest."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.genome_bridge import compute_bytes_sha256, load_json_bom_safe  # noqa: E402


def relocate_binary_scans(archive_dir: Path, manifest_path: Path) -> dict[str, Any]:
    archive_dir.mkdir(parents=True, exist_ok=True)
    moved_records: list[dict[str, Any]] = []
    moved_bytes = 0

    # 1. Check legacy src/ directory if present (0 files expected in Typikon Coded)
    src_dir = REPO_ROOT / "src"
    src_scans: list[Path] = []
    if src_dir.is_dir():
        for ext in ("*.jpg", "*.jpeg", "*.png", "*.tif", "*.tiff", "*.pdf"):
            src_scans.extend(sorted(src_dir.rglob(ext)))

    # 2. Collect Drive-C binary PDFs under Data/ (TC-V11-03: 790 Data/Inbox/*.pdf + 777 Recensions PDFs + Data/ root PDF)
    drive_c_pdfs: list[Path] = []
    data_dir = REPO_ROOT / "Data"
    if data_dir.is_dir():
        for pdf in sorted(data_dir.rglob("*.pdf")):
            if "_antigravity_cold_evictions" in pdf.parts:
                continue
            drive_c_pdfs.append(pdf)

    targets = src_scans + drive_c_pdfs
    for fpath in targets:
        raw = fpath.read_bytes()
        sha = compute_bytes_sha256(raw)
        rel = fpath.relative_to(REPO_ROOT)
        dst = archive_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(raw)
        if compute_bytes_sha256(dst.read_bytes()) != sha:
            raise RuntimeError(f"ARCHIVE_SHA_MISMATCH: {fpath} -> {dst}")
        moved_bytes += len(raw)
        moved_records.append(
            {
                "rel_path": rel.as_posix(),
                "archive_path": str(dst),
                "sha256": sha,
                "bytes": len(raw),
            }
        )
        fpath.unlink()

    # Prune empty PDF folders under Data/Service Books/Recensions/*/PDF*
    for pdf_sub in sorted((REPO_ROOT / "Data" / "Service Books" / "Recensions").rglob("*"), reverse=True):
        if pdf_sub.is_dir():
            items = [p for p in pdf_sub.iterdir() if p.name.lower() != "desktop.ini"]
            if not items:
                for ini in pdf_sub.iterdir():
                    ini.unlink(missing_ok=True)
                try:
                    pdf_sub.rmdir()
                except OSError:
                    pass

    tombstone_path = archive_dir / "tombstone_manifest.json"
    tombstone_doc = {
        "schema_version": "1.0.0",
        "spoke": "Typikon Coded",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "src_dir_exists": src_dir.is_dir(),
        "src_scans_relocated": len(src_scans),
        "drive_c_pdfs_archived": len(drive_c_pdfs),
        "total_files_archived": len(moved_records),
        "total_bytes_archived": moved_bytes,
        "records": moved_records,
    }
    tombstone_path.write_text(json.dumps(tombstone_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Update _brain/deliverables_manifest.json (deregister any archived binaries & refresh timestamps/hashes)
    if manifest_path.is_file():
        manifest = load_json_bom_safe(manifest_path)
        archived_rels = {r["rel_path"] for r in moved_records}
        for section_key in ("canonical_deliverables", "reports_index"):
            items = manifest.get(section_key)
            if isinstance(items, list):
                kept = []
                for it in items:
                    p_val = str(it.get("path") or "").replace("\\", "/") if isinstance(it, dict) else ""
                    if p_val in archived_rels:
                        continue
                    if isinstance(it, dict) and p_val and (REPO_ROOT / p_val).is_file() and "sha256" in it:
                        raw_b = (REPO_ROOT / p_val).read_bytes()
                        it["sha256"] = compute_bytes_sha256(raw_b)
                        if "size_bytes" in it:
                            it["size_bytes"] = len(raw_b)
                    kept.append(it)
                manifest[section_key] = kept
        manifest["updated_at"] = datetime.now(timezone.utc).isoformat()
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return {
        "status": "ARCHIVED",
        "src_scans_relocated": len(src_scans),
        "drive_c_pdfs_archived": len(drive_c_pdfs),
        "total_bytes_archived": moved_bytes,
        "tombstone_manifest": str(tombstone_path),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Relocate binary scans/PDFs out of workspace into cold vault.")
    parser.add_argument(
        "--archive-dir",
        default="E:/_Antigravity_Cold_Evictions/campaign_v11c_fleet_eviction_modular_remediation_and_vision/typikon_coded/src_scans",
    )
    parser.add_argument("--update-manifest", default="_brain/deliverables_manifest.json")
    args = parser.parse_args(argv)

    res = relocate_binary_scans(
        archive_dir=Path(args.archive_dir),
        manifest_path=(REPO_ROOT / args.update_manifest).resolve(),
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
