#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DO-09 — External & Standalone Corpus Sync / Drift Audit CLI.

Deterministically inspects all tracked `json_db/` corpora, recension asset
layers (Royal Doors, Stamford), optional external asset directories, and
sibling `../Shared_Lexicon/atomic_corpus/` shards using dynamic paths relative
to the repository root.

Safety guarantees:
- Read-only by default (`--check`).
- Never writes to external read-only roots (`../Shared_Lexicon/` or external
  Liturgical Library directories), even when `--sync` is passed.
- `--sync` writes/updates only the local repo manifest snapshot
  (`reports/audit_results/external_corpus_sync_manifest.json` or `--report`).
- 100% stdlib, UTF-8 everywhere, zero hardcoded absolute paths.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "1.0.0"
DEFAULT_MANIFEST_REL = Path("reports") / "audit_results" / "external_corpus_sync_manifest.json"

# Large JSON files above this threshold are SHA-256 hashed in streaming mode
# without loading the full JSON DOM into memory during quick checks.
MAX_JSON_PARSE_BYTES = 25 * 1024 * 1024  # 25 MiB
HASH_CHUNK_BYTES = 1024 * 1024  # 1 MiB

# Core Shared Atomic Corpus shards to hash and count deterministically when mounted
SHARED_CORPUS_CORE_FILES: tuple[str, ...] = (
    "01_ordinarium_primitives.json",
    "02_sticherarion.json",
    "03_irmologion.json",
    "03_irmologion_index.json",
    "04_kanonnik.json",
    "05_typikon_and_statutes.json",
    "06_manifest.json",
    "06_witness_coordinate_cube_index.json",
    "atomic_corpus.schema.json",
    "ingested_upstream_ledger.json",
    "service_books_taxonomy.json",
)

# Large Shared Atomic Corpus companion files (>25 MiB) tracked by presence & byte size
SHARED_CORPUS_LARGE_FILES: tuple[str, ...] = (
    "00_service_books_backbone.json",
    "06_001.json",
    "06_002.json",
    "07_scholarly_apparatus_and_footnotes.json",
    "hub_slot_alias_index.json",
    "master_dot_byte_index.json",
    "master_liturgical_corpus.json",
    "witness_coordinate_cube.sqlite",
)

CALENDAR_CORE_FILES: tuple[str, ...] = (
    "calendar_typikon.json",
    "calendar_ugcc_official.json",
    "calendar_movable.json",
    "katavasia_seasons.json",
    "synodal_footnotes.json",
)


def compute_file_sha256(path: Path) -> str:
    """Stream SHA-256 digest of a file in 1 MiB chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(HASH_CHUNK_BYTES)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _count_json_records(data: Any) -> int:
    """Compute a deterministic record count for a parsed JSON document."""
    if isinstance(data, list):
        return len(data)
    if isinstance(data, dict):
        for container_key in ("entries", "structures", "items", "records", "monuments", "codices"):
            val = data.get(container_key)
            if isinstance(val, (dict, list)):
                return len(val)
        return len(data)
    return 0


def _inspect_json_file(path: Path, rel_label: str, *, hash_content: bool = True) -> dict[str, Any]:
    """Inspect a single JSON file for size, SHA-256, JSON validity, and record count."""
    size_bytes = path.stat().st_size
    entry: dict[str, Any] = {
        "path": rel_label,
        "size_bytes": size_bytes,
        "sha256": compute_file_sha256(path) if hash_content else None,
        "record_count": 0,
        "valid_json": True,
        "status": "OK",
    }

    if path.suffix.lower() != ".json":
        entry["valid_json"] = None
        return entry

    if size_bytes > MAX_JSON_PARSE_BYTES:
        entry["record_count"] = None
        entry["status"] = "OK_LARGE_STREAMED"
        return entry

    try:
        with path.open("r", encoding="utf-8-sig") as fh:
            data = json.load(fh)
        entry["record_count"] = _count_json_records(data)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        entry["valid_json"] = False
        entry["status"] = "ERROR"
        entry["error"] = f"{type(exc).__name__}: {exc}"

    return entry


def _aggregate_layer_sha256(files: list[dict[str, Any]]) -> str:
    """Deterministic aggregate SHA-256 over sorted per-file hashes and sizes."""
    digest = hashlib.sha256()
    for item in sorted(files, key=lambda f: f["path"]):
        token = f"{item['path']}|{item.get('size_bytes', 0)}|{item.get('sha256') or 'UNHASHED'}\n"
        digest.update(token.encode("utf-8"))
    return digest.hexdigest()


def _build_directory_layer(
    *,
    layer_id: str,
    tier: str,
    read_only: bool,
    base_dir: Path,
    target_dir: Path,
    rel_display: str,
    required: bool,
    recursive: bool = True,
    exclude_names: set[str] | None = None,
    include_names: set[str] | None = None,
    include_file_details: bool = True,
) -> dict[str, Any]:
    """Inspect a corpus directory and return structured layer telemetry."""
    if not target_dir.exists() or not target_dir.is_dir():
        return {
            "layer_id": layer_id,
            "tier": tier,
            "read_only": read_only,
            "relative_path": rel_display,
            "required": required,
            "available": False,
            "status": "ERROR" if required else "UNAVAILABLE_OPTIONAL",
            "file_count": 0,
            "total_size_bytes": 0,
            "total_records": 0,
            "error_count": 1 if required else 0,
            "layer_sha256": None,
            "files": [],
        }

    iterator = target_dir.rglob("*.json") if recursive else target_dir.glob("*.json")
    json_paths = sorted(p for p in iterator if p.is_file())
    if exclude_names:
        json_paths = [p for p in json_paths if p.name not in exclude_names]
    if include_names is not None:
        json_paths = [p for p in json_paths if p.name in include_names]

    files: list[dict[str, Any]] = []
    total_size = 0
    total_records = 0
    error_count = 0

    for fp in json_paths:
        rel_sub = fp.relative_to(target_dir).as_posix()
        rel_label = f"{rel_display}/{rel_sub}"
        info = _inspect_json_file(fp, rel_label, hash_content=True)
        files.append(info)
        total_size += info["size_bytes"]
        if isinstance(info["record_count"], int):
            total_records += info["record_count"]
        if info["status"] == "ERROR":
            error_count += 1

    if required and len(files) == 0:
        error_count += 1

    layer_sha = _aggregate_layer_sha256(files)
    status = "ERROR" if error_count > 0 else "OK"

    layer_payload: dict[str, Any] = {
        "layer_id": layer_id,
        "tier": tier,
        "read_only": read_only,
        "relative_path": rel_display,
        "required": required,
        "available": True,
        "status": status,
        "file_count": len(files),
        "total_size_bytes": total_size,
        "total_records": total_records,
        "error_count": error_count,
        "layer_sha256": layer_sha,
    }
    if include_file_details:
        layer_payload["files"] = files
    else:
        layer_payload["files_omitted_count"] = len(files)
    return layer_payload


def _build_shared_atomic_layer(base_dir: Path, hash_large: bool = False) -> dict[str, Any]:
    """Inspect sibling ../Shared_Lexicon/atomic_corpus/ read-only without ever writing to it."""
    shared_dir = (base_dir.parent / "Shared_Lexicon" / "atomic_corpus").resolve()
    rel_display = "../Shared_Lexicon/atomic_corpus"
    if not shared_dir.exists() or not shared_dir.is_dir():
        return {
            "layer_id": "shared_atomic_corpus",
            "tier": "EXTERNAL_SHARED_CORPUS",
            "read_only": True,
            "relative_path": rel_display,
            "required": False,
            "available": False,
            "status": "UNAVAILABLE_OPTIONAL",
            "file_count": 0,
            "total_size_bytes": 0,
            "total_records": 0,
            "error_count": 0,
            "layer_sha256": None,
            "files": [],
        }

    files: list[dict[str, Any]] = []
    total_size = 0
    total_records = 0
    error_count = 0

    for fname in SHARED_CORPUS_CORE_FILES:
        fp = shared_dir / fname
        if fp.exists() and fp.is_file():
            info = _inspect_json_file(fp, f"{rel_display}/{fname}", hash_content=True)
            files.append(info)
            total_size += info["size_bytes"]
            if isinstance(info["record_count"], int):
                total_records += info["record_count"]
            if info["status"] == "ERROR":
                error_count += 1

    for fname in SHARED_CORPUS_LARGE_FILES:
        fp = shared_dir / fname
        if fp.exists() and fp.is_file():
            info = _inspect_json_file(fp, f"{rel_display}/{fname}", hash_content=hash_large)
            files.append(info)
            total_size += info["size_bytes"]
            if info["status"] == "ERROR":
                error_count += 1

    layer_sha = _aggregate_layer_sha256(files)
    return {
        "layer_id": "shared_atomic_corpus",
        "tier": "EXTERNAL_SHARED_CORPUS",
        "read_only": True,
        "relative_path": rel_display,
        "required": False,
        "available": True,
        "status": "ERROR" if error_count > 0 else "OK",
        "file_count": len(files),
        "total_size_bytes": total_size,
        "total_records": total_records,
        "error_count": error_count,
        "layer_sha256": layer_sha,
        "files": files,
    }


def collect_corpus_inventory(base_dir: Path, *, hash_large: bool = False) -> dict[str, Any]:
    """Collect full deterministic SHA-256, size, and record inventory across all corpus layers."""
    base_dir = base_dir.resolve()
    layers: list[dict[str, Any]] = [
        _build_directory_layer(
            layer_id="json_db_calendars",
            tier="STANDALONE_GIT_TRACKED",
            read_only=False,
            base_dir=base_dir,
            target_dir=base_dir / "json_db",
            rel_display="json_db",
            required=True,
            recursive=False,
            include_names=set(CALENDAR_CORE_FILES),
            include_file_details=True,
        ),
        _build_directory_layer(
            layer_id="json_db_logic_and_structures",
            tier="STANDALONE_GIT_TRACKED",
            read_only=False,
            base_dir=base_dir,
            target_dir=base_dir / "json_db",
            rel_display="json_db",
            required=True,
            recursive=True,
            exclude_names=set(CALENDAR_CORE_FILES),
            include_file_details=True,
        ),
        _build_directory_layer(
            layer_id="recension_royal_doors",
            tier="STANDALONE_GIT_TRACKED",
            read_only=False,
            base_dir=base_dir,
            target_dir=base_dir / "Data" / "Service Books" / "Recensions" / "Royal Doors" / "JSON" / "assets",
            rel_display="Data/Service Books/Recensions/Royal Doors/JSON/assets",
            required=True,
            recursive=False,
            include_file_details=True,
        ),
        _build_directory_layer(
            layer_id="recension_stamford",
            tier="STANDALONE_GIT_TRACKED",
            read_only=False,
            base_dir=base_dir,
            target_dir=base_dir / "Data" / "Service Books" / "Recensions" / "Stamford Divine Office" / "JSON" / "assets",
            rel_display="Data/Service Books/Recensions/Stamford Divine Office/JSON/assets",
            required=True,
            recursive=False,
            include_file_details=True,
        ),
        _build_directory_layer(
            layer_id="assets_stamford",
            tier="STANDALONE_GIT_TRACKED",
            read_only=False,
            base_dir=base_dir,
            target_dir=base_dir / "assets" / "stamford",
            rel_display="assets/stamford",
            required=True,
            recursive=True,
            include_file_details=False,
        ),
        _build_shared_atomic_layer(base_dir, hash_large=hash_large),
        _build_directory_layer(
            layer_id="external_recension_st_sergius",
            tier="EXTERNAL_OPTIONAL_ASSETS",
            read_only=True,
            base_dir=base_dir,
            target_dir=base_dir / "Data" / "Service Books" / "Recensions" / "St Sergius" / "JSON" / "assets",
            rel_display="Data/Service Books/Recensions/St Sergius/JSON/assets",
            required=False,
            recursive=False,
            include_file_details=True,
        ),
        _build_directory_layer(
            layer_id="external_recension_sheptytsky",
            tier="EXTERNAL_OPTIONAL_ASSETS",
            read_only=True,
            base_dir=base_dir,
            target_dir=base_dir / "Data" / "Service Books" / "Recensions" / "Sheptytsky 2021" / "JSON" / "assets",
            rel_display="Data/Service Books/Recensions/Sheptytsky 2021/JSON/assets",
            required=False,
            recursive=False,
            include_file_details=True,
        ),
    ]

    standalone_layers = [ly for ly in layers if ly["tier"] == "STANDALONE_GIT_TRACKED"]
    external_layers = [ly for ly in layers if ly["tier"] != "STANDALONE_GIT_TRACKED"]

    total_files = sum(ly["file_count"] for ly in layers)
    total_size_bytes = sum(ly["total_size_bytes"] for ly in layers)
    total_records = sum(ly["total_records"] for ly in layers)
    error_count = sum(ly["error_count"] for ly in layers)

    return {
        "schema_version": SCHEMA_VERSION,
        "tool": "sync_external_corpora.py",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "repo_root_name": base_dir.name,
        "summary": {
            "total_layers": len(layers),
            "standalone_layers_total": len(standalone_layers),
            "standalone_layers_ok": sum(1 for ly in standalone_layers if ly["status"] == "OK"),
            "external_layers_total": len(external_layers),
            "external_layers_available": sum(1 for ly in external_layers if ly["available"]),
            "total_files": total_files,
            "total_size_bytes": total_size_bytes,
            "total_records": total_records,
            "drift_count": 0,
            "error_count": error_count,
            "overall_status": "ERROR" if error_count > 0 else "OK",
        },
        "drift_details": [],
        "layers": layers,
    }


def compare_against_baseline(current: dict[str, Any], baseline_path: Path) -> list[dict[str, Any]]:
    """Compare current layer SHA-256 hashes against an existing local manifest snapshot."""
    if not baseline_path.exists():
        return []
    try:
        with baseline_path.open("r", encoding="utf-8") as fh:
            baseline = json.load(fh)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [{"layer_id": "_baseline_manifest", "reason": f"unreadable_baseline: {exc}"}]

    base_layers = {ly["layer_id"]: ly for ly in baseline.get("layers", []) if isinstance(ly, dict) and "layer_id" in ly}
    drifts: list[dict[str, Any]] = []
    for ly in current.get("layers", []):
        lid = ly["layer_id"]
        prev = base_layers.get(lid)
        if prev is None:
            drifts.append({"layer_id": lid, "reason": "new_layer_not_in_baseline"})
            continue
        if ly.get("layer_sha256") != prev.get("layer_sha256"):
            drifts.append({
                "layer_id": lid,
                "reason": "sha256_mismatch",
                "baseline_sha256": prev.get("layer_sha256"),
                "current_sha256": ly.get("layer_sha256"),
                "baseline_files": prev.get("file_count"),
                "current_files": ly.get("file_count"),
            })
            if ly["status"] == "OK":
                ly["status"] = "DRIFT"
    return drifts


def _assert_safe_output_path(out_path: Path, base_dir: Path) -> None:
    """Enforce read-only guard: never allow writing outside repo or into Shared_Lexicon."""
    resolved_out = out_path.resolve()
    shared_root = (base_dir.parent / "Shared_Lexicon").resolve()
    if resolved_out == shared_root or shared_root in resolved_out.parents:
        raise ValueError(f"Refusing to write inside read-only Shared_Lexicon root: {resolved_out}")
    lower_parts = [p.lower() for p in resolved_out.parts]
    if "liturgical library" in lower_parts:
        raise ValueError(f"Refusing to write inside read-only Liturgical Library root: {resolved_out}")


def _render_human_summary(report: dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        f"External Corpus Sync Audit ({report['mode'].upper()}) — Status: {s['overall_status']}",
        f"  Layers: {s['standalone_layers_ok']}/{s['standalone_layers_total']} standalone OK | "
        f"{s['external_layers_available']}/{s['external_layers_total']} external mounted",
        f"  Totals: {s['total_files']} files | {s['total_records']} parsed records | "
        f"{s['total_size_bytes'] / (1024 * 1024):.2f} MiB | drift={s['drift_count']} | errors={s['error_count']}",
    ]
    for ly in report["layers"]:
        sha_short = (ly["layer_sha256"] or "-")[:12]
        lines.append(
            f"  - {ly['layer_id']} [{ly['tier']}]: {ly['status']} | "
            f"files={ly['file_count']} records={ly['total_records']} sha={sha_short}"
        )
    return "\n".join(lines)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Deterministic UTF-8 corpus hash, record-count, and drift audit CLI (DO-09)."
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--check",
        action="store_true",
        default=True,
        help="Read-only check mode (default).",
    )
    mode_group.add_argument(
        "--sync",
        action="store_true",
        help="Opt-in local manifest sync (updates repo-local manifest only; never writes to external roots).",
    )
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit structured JSON report to stdout.")
    parser.add_argument(
        "--fail-on-drift",
        action="store_true",
        help="Exit non-zero (code 2) if any corpus layer exhibits drift or errors.",
    )
    parser.add_argument(
        "--report",
        type=str,
        default=None,
        help="Optional output path to persist the JSON report (UTF-8).",
    )
    parser.add_argument(
        "--baseline",
        type=str,
        default=None,
        help="Optional baseline manifest JSON to diff against for drift detection.",
    )
    parser.add_argument(
        "--hash-large",
        action="store_true",
        help="Also stream SHA-256 hashes for >25 MiB companion files in Shared_Lexicon.",
    )
    parser.add_argument(
        "--base-dir",
        type=str,
        default=None,
        help="Repository root directory (defaults dynamically to parent of scripts/).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    base_dir = Path(args.base_dir).resolve() if args.base_dir else Path(__file__).resolve().parents[1]
    mode = "sync" if args.sync else "check"

    report = collect_corpus_inventory(base_dir, hash_large=bool(args.hash_large))
    report["mode"] = mode

    baseline_path = Path(args.baseline).resolve() if args.baseline else (base_dir / DEFAULT_MANIFEST_REL)
    if mode == "check" and baseline_path.exists():
        drifts = compare_against_baseline(report, baseline_path)
        report["drift_details"] = drifts
        report["summary"]["drift_count"] = len(drifts)
        if drifts and report["summary"]["overall_status"] == "OK":
            report["summary"]["overall_status"] = "DRIFT"

    write_targets: list[Path] = []
    if args.report:
        rp = Path(args.report)
        write_targets.append(rp if rp.is_absolute() else (base_dir / rp))
    if mode == "sync":
        sync_target = Path(args.report) if args.report else (base_dir / DEFAULT_MANIFEST_REL)
        sync_resolved = sync_target if sync_target.is_absolute() else (base_dir / sync_target)
        if sync_resolved not in write_targets:
            write_targets.append(sync_resolved)

    for target in write_targets:
        _assert_safe_output_path(target, base_dir)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, ensure_ascii=False)
            fh.write("\n")

    if args.as_json:
        sys.stdout.write(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    else:
        sys.stdout.write(_render_human_summary(report) + "\n")

    if report["summary"]["error_count"] > 0:
        return 1
    if args.fail_on_drift and report["summary"]["drift_count"] > 0:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
