# -*- coding: utf-8 -*-
"""
audit_offload_01.py
Stage 7 (OFFLOAD-01 Step 7A): Deterministic Cold-Archive Inventory, Staged Copy,
and Byte-for-Byte SHA-256 Parity Verification CLI.

CRITICAL SAFETY INVARIANT:
- Strictly NON-DESTRUCTIVE (local_deletions == 0 always; Step 7B is a separate operator prune gate).
- Never modifies or deletes any local source file.
- Strictly excludes live active queues, bridge manifests, pipeline tickets, paratext sidecars,
  and gatekeeper-verified root manifests/corpora inside Data/Inbox/.
- Stdlib-only, UTF-8 everywhere, zero hardcoded absolute user paths.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
ENV_DEST_VAR = "TYPIKON_OFFLOAD_DEST"
CHUNK_SIZE = 1024 * 1024  # 1 MiB streaming SHA-256 chunks

TARGET_ROOTS: tuple[str, ...] = (
    "Data/Inbox",
    "Data/archive",
    "docs/historical_artifacts",
)

# Live active directories inside Data/Inbox/ that MUST NEVER be classified as cold archival files.
# Verified against scripts/audit_inbox_handoffs.py, tests/infra/test_inbox_gatekeeper.py,
# tests/test_session_compliance.py, Data/prototypes/cantor_dashboard/server.py, and
# verify_ecosystem_integrity.py.
LIVE_INBOX_SUBDIRS: dict[str, str] = {
    "spoke_status": "live_spoke_status_queue",
    "cross_spoke_dispatch": "live_cross_spoke_dispatch_queue",
    "ecosystem_hub_bridge": "live_ecosystem_hub_bridge",
    "pipeline_events": "live_pipeline_events_tickets",
    "chant_paratext": "live_chant_paratext_sidecars",
    "festal_propers_comparisons": "live_dispatch_referenced_bridge",
    "parish_schedules": "live_dispatch_referenced_schedule",
    "byzantinoslavica_wing_b_handoff": "live_wing_b_pending_handoff",
}

REPO_SENTINEL_NAMES: frozenset[str] = frozenset({".gitkeep", "desktop.ini"})
NUMBERED_CODEX_MD_RE = re.compile(r"^\d{2}_.+\.md$", re.IGNORECASE)


def sha256_file(path: Path) -> str:
    """Compute hex SHA-256 digest of a file using streaming reads."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def classify_relative_path(rel_posix: str) -> tuple[str, str, str]:
    """
    Deterministically classify a repo-relative POSIX path under TARGET_ROOTS.

    Returns:
        (classification, category, reason)
        classification is either "eligible_cold" or "excluded_live".
    """
    parts = rel_posix.split("/")
    filename = parts[-1]
    filename_low = filename.lower()

    if filename_low in REPO_SENTINEL_NAMES:
        return ("excluded_live", "repo_sentinel", "repo_sentinel")

    if rel_posix.startswith("Data/archive/"):
        return ("eligible_cold", "data_archive", "cold_archive_directory")

    if rel_posix.startswith("docs/historical_artifacts/"):
        return ("eligible_cold", "historical_artifacts", "cold_historical_artifacts")

    if rel_posix.startswith("Data/Inbox/"):
        sub_parts = parts[2:]
        if len(sub_parts) >= 2:
            top_subdir = sub_parts[0]
            if top_subdir in LIVE_INBOX_SUBDIRS:
                return ("excluded_live", f"inbox_{top_subdir}", LIVE_INBOX_SUBDIRS[top_subdir])
            # Remaining top-level subdirectories under Data/Inbox/ are promoted Translation
            # monument mirrors (verified promoted into Data/Service Books/ and upstream Translation/).
            return (
                "eligible_cold",
                "inbox_promoted_monument_mirror",
                "cold_inbox_promoted_monument_mirror",
            )

        # Direct root file inside Data/Inbox/
        if filename_low == "readme.md" or filename_low.startswith("handoff_note"):
            return ("excluded_live", "inbox_root_handoff_note", "live_inbox_handoff_note")

        if filename_low.endswith(".json"):
            return (
                "excluded_live",
                "inbox_root_json",
                "live_inbox_root_json_manifest_or_corpus",
            )

        if NUMBERED_CODEX_MD_RE.match(filename):
            return (
                "eligible_cold",
                "inbox_codex_markdown_mirror",
                "cold_inbox_codex_markdown_mirror",
            )

        # Conservative fail-safe: any unrecognized root file in Data/Inbox/ stays excluded_live
        # so no active live file can ever be misclassified as cold.
        return ("excluded_live", "inbox_root_other", "conservative_live_inbox_root_file")

    return ("excluded_live", "outside_target_scope", "outside_target_scope")


def _iter_regular_files(root_dir: Path) -> list[Path]:
    """Deterministically collect all regular, non-symlink files under root_dir."""
    collected: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root_dir, followlinks=False):
        # Prune symlinked subdirectories in-place and sort deterministically
        cur_dir = Path(dirpath)
        dirnames[:] = sorted(
            d for d in dirnames if not (cur_dir / d).is_symlink()
        )
        for fname in sorted(filenames):
            fpath = cur_dir / fname
            if fpath.is_symlink() or not fpath.is_file():
                continue
            collected.append(fpath)
    return collected


def inventory_cold_archive(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """
    Walk TARGET_ROOTS in strictly read-only mode, classify every regular file into
    eligible_cold vs excluded_live, and record exact byte size and SHA-256 digest.
    """
    resolved_root = repo_root.resolve()
    eligible_files: list[dict[str, Any]] = []
    excluded_live_files: list[dict[str, Any]] = []
    roots_scanned: dict[str, dict[str, Any]] = {}

    for rel_root in TARGET_ROOTS:
        target_dir = resolved_root / rel_root
        if not target_dir.is_dir() or target_dir.is_symlink():
            roots_scanned[rel_root] = {
                "exists": False,
                "eligible_count": 0,
                "excluded_live_count": 0,
                "eligible_bytes": 0,
                "excluded_live_bytes": 0,
            }
            continue

        root_elig_cnt = 0
        root_excl_cnt = 0
        root_elig_bytes = 0
        root_excl_bytes = 0

        for fpath in _iter_regular_files(target_dir):
            rel_posix = fpath.relative_to(resolved_root).as_posix()
            classification, category, reason = classify_relative_path(rel_posix)
            size_bytes = fpath.stat().st_size
            digest = sha256_file(fpath)

            record: dict[str, Any] = {
                "rel_path": rel_posix,
                "category": category,
                "reason": reason,
                "size_bytes": size_bytes,
                "sha256": digest,
            }
            if classification == "eligible_cold":
                eligible_files.append(record)
                root_elig_cnt += 1
                root_elig_bytes += size_bytes
            else:
                excluded_live_files.append(record)
                root_excl_cnt += 1
                root_excl_bytes += size_bytes

        roots_scanned[rel_root] = {
            "exists": True,
            "eligible_count": root_elig_cnt,
            "excluded_live_count": root_excl_cnt,
            "eligible_bytes": root_elig_bytes,
            "excluded_live_bytes": root_excl_bytes,
        }

    eligible_files.sort(key=lambda r: r["rel_path"])
    excluded_live_files.sort(key=lambda r: r["rel_path"])

    by_category: dict[str, dict[str, Any]] = {}
    for rec in eligible_files:
        bucket = by_category.setdefault(rec["category"], {"count": 0, "bytes": 0})
        bucket["count"] += 1
        bucket["bytes"] += rec["size_bytes"]
    for bucket in by_category.values():
        bucket["mb"] = round(bucket["bytes"] / (1024 * 1024), 4)

    excluded_by_reason: dict[str, dict[str, Any]] = {}
    for rec in excluded_live_files:
        bucket = excluded_by_reason.setdefault(rec["reason"], {"count": 0, "bytes": 0})
        bucket["count"] += 1
        bucket["bytes"] += rec["size_bytes"]
    for bucket in excluded_by_reason.values():
        bucket["mb"] = round(bucket["bytes"] / (1024 * 1024), 4)

    total_reclaimable_bytes = sum(r["size_bytes"] for r in eligible_files)
    total_excluded_live_bytes = sum(r["size_bytes"] for r in excluded_live_files)

    return {
        "schema_version": "1.0.0",
        "stage": "OFFLOAD-01_STEP_7A",
        "mode": "dry_run",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "repo_root_name": resolved_root.name,
        "dest_dir": None,
        "parity_ok": True,
        "eligible_count": len(eligible_files),
        "excluded_live_count": len(excluded_live_files),
        "verified_count": 0,
        "parity_mismatches": 0,
        "local_deletions": 0,
        "total_reclaimable_bytes": total_reclaimable_bytes,
        "total_reclaimable_mb": round(total_reclaimable_bytes / (1024 * 1024), 4),
        "total_excluded_live_bytes": total_excluded_live_bytes,
        "total_excluded_live_mb": round(total_excluded_live_bytes / (1024 * 1024), 4),
        "roots_scanned": roots_scanned,
        "by_category": by_category,
        "excluded_by_reason": excluded_by_reason,
        "mismatches": [],
        "eligible_files": eligible_files,
        "excluded_live_files": excluded_live_files,
    }


def stage_copy_and_verify(
    dest_dir: Path,
    repo_root: Path = REPO_ROOT,
) -> dict[str, Any]:
    """
    Inventory eligible_cold files, copy each preserving relative subdirectory structure
    into dest_dir, independently re-hash every destination file from disk, and assert
    N/N byte-for-byte SHA-256 parity.

    ZERO local source files are modified or deleted (local_deletions == 0).
    """
    resolved_root = repo_root.resolve()
    resolved_dest = dest_dir.resolve()

    # Safety guard: prevent copying into the repository tree itself
    try:
        resolved_dest.relative_to(resolved_root)
        raise ValueError(
            f"Destination directory must be outside repository root: {resolved_dest}"
        )
    except ValueError as exc:
        if "outside repository root" in str(exc):
            raise

    resolved_dest.mkdir(parents=True, exist_ok=True)
    receipt = inventory_cold_archive(repo_root=resolved_root)
    receipt["mode"] = "copy"
    receipt["dest_dir"] = str(resolved_dest)

    verified_count = 0
    mismatches: list[dict[str, Any]] = []

    for rec in receipt["eligible_files"]:
        rel_posix = rec["rel_path"]
        src_path = resolved_root / Path(rel_posix)
        dst_path = resolved_dest / Path(rel_posix)
        dst_path.parent.mkdir(parents=True, exist_ok=True)

        shutil.copy2(src_path, dst_path)

        # Independently re-read and re-hash the destination file from disk
        dst_size = dst_path.stat().st_size
        dst_sha = sha256_file(dst_path)
        parity_match = (dst_sha == rec["sha256"]) and (dst_size == rec["size_bytes"])

        rec["dest_size_bytes"] = dst_size
        rec["dest_sha256"] = dst_sha
        rec["parity_verified"] = parity_match

        if parity_match:
            verified_count += 1
        else:
            mismatches.append(
                {
                    "rel_path": rel_posix,
                    "src_size_bytes": rec["size_bytes"],
                    "dest_size_bytes": dst_size,
                    "src_sha256": rec["sha256"],
                    "dest_sha256": dst_sha,
                }
            )

    receipt["verified_count"] = verified_count
    receipt["parity_mismatches"] = len(mismatches)
    receipt["mismatches"] = mismatches
    receipt["local_deletions"] = 0
    receipt["parity_ok"] = (
        len(mismatches) == 0 and verified_count == receipt["eligible_count"]
    )
    return receipt


def _compact_summary(receipt: dict[str, Any], receipt_path: Path | None) -> dict[str, Any]:
    """Build concise JSON summary for stdout without dumping thousands of file entries."""
    summary = {
        k: v
        for k, v in receipt.items()
        if k not in ("eligible_files", "excluded_live_files")
    }
    summary["receipt_path"] = str(receipt_path) if receipt_path is not None else None
    return summary


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "OFFLOAD-01 Step 7A: Deterministic cold-archive inventory, staged copy, "
            "and SHA-256 parity verifier (ZERO local deletions)."
        )
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--dry-run",
        action="store_true",
        help="Read-only inventory and SHA-256 hashing without copying any files (default).",
    )
    mode_group.add_argument(
        "--copy",
        action="store_true",
        help="Copy eligible cold files to --dest and independently verify N/N SHA-256 parity.",
    )
    parser.add_argument(
        "--dest",
        type=str,
        default=os.environ.get(ENV_DEST_VAR),
        help=(
            f"Destination directory for staged copy (or set {ENV_DEST_VAR} env var). "
            "Required when --copy is specified."
        ),
    )
    parser.add_argument(
        "--receipt",
        type=str,
        default=None,
        help="Optional path to write full JSON parity receipt (UTF-8).",
    )
    parser.add_argument(
        "--repo-root",
        type=str,
        default=None,
        help="Optional repository root override (defaults to dynamically resolved project root).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="emit_json",
        help="Emit structured JSON summary to stdout.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    repo_root = Path(args.repo_root).resolve() if args.repo_root else REPO_ROOT

    if args.copy:
        if not args.dest:
            parser.error(
                f"--copy requires --dest <path> or environment variable {ENV_DEST_VAR}."
            )
        dest_path = Path(args.dest)
        if not dest_path.is_absolute():
            dest_path = (Path.cwd() / dest_path).resolve()
        receipt = stage_copy_and_verify(dest_dir=dest_path, repo_root=repo_root)
    else:
        receipt = inventory_cold_archive(repo_root=repo_root)

    receipt_path: Path | None = None
    if args.receipt:
        receipt_path = Path(args.receipt)
        if not receipt_path.is_absolute():
            receipt_path = (repo_root / receipt_path).resolve()
        receipt_path.parent.mkdir(parents=True, exist_ok=True)
        receipt_path.write_text(
            json.dumps(receipt, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    summary = _compact_summary(receipt, receipt_path)
    if args.emit_json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        print(
            f"[OFFLOAD-01 Step 7A | mode={receipt['mode']}] "
            f"eligible={receipt['eligible_count']} ({receipt['total_reclaimable_mb']:.2f} MB), "
            f"excluded_live={receipt['excluded_live_count']} ({receipt['total_excluded_live_mb']:.2f} MB), "
            f"verified={receipt['verified_count']}, "
            f"mismatches={receipt['parity_mismatches']}, "
            f"local_deletions={receipt['local_deletions']}, "
            f"parity_ok={receipt['parity_ok']}"
        )
        if receipt_path is not None:
            print(f"Receipt written: {receipt_path}")

    return 0 if receipt["parity_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
