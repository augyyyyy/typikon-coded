# -*- coding: utf-8 -*-
"""
prune_offload_01.py
Stage 7 (OFFLOAD-01 Step 7B): Receipt-Locked, Two-Phase Re-Hashed Local Cold-Archive Pruner.

SAFETY INVARIANTS:
- Default mode is strictly --dry-run (0 deletions).
- Actual deletion requires BOTH --execute AND --confirm-operator-gate.
- Phase 1 verifies 100% of selected candidates BEFORE unlinking a single file:
  1. Step 7A parity receipt must declare parity_ok == True, parity_mismatches == 0,
     and verified_count == eligible_count.
  2. Every candidate path must still classify as "eligible_cold" under
     scripts.audit_offload_01.classify_relative_path (live Data/Inbox/ queues,
     .gitkeep, root JSON manifests, and non-target paths are rejected).
  3. Every candidate must be strictly inside repo_root (no symlinks / path escapes),
     non-git-tracked (unless --allow-tracked is explicitly passed), and exist on
     both local disk and dest_dir with live re-computed SHA-256 and byte size
     matching the Step 7A parity receipt.
  4. Any single verification failure aborts with exit code 1 and 0 local deletions.
- Phase 2 unlinks only Phase-1-verified local files, then removes empty subdirectories
  strictly below TARGET_ROOTS while preserving TARGET_ROOTS themselves, live files,
  and any un-receipted files created after Step 7A (e.g., Stage 8 session artifacts).
- Stdlib-only, UTF-8 everywhere, zero hardcoded absolute user paths.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.audit_offload_01 import (  # noqa: E402
    TARGET_ROOTS,
    classify_relative_path,
    sha256_file,
)

DEFAULT_RECEIPT_REL = Path("reports") / "audit_results" / "offload_01_sha256_parity_receipt.json"
VALID_CATEGORIES: tuple[str, ...] = (
    "inbox_promoted_monument_mirror",
    "inbox_codex_markdown_mirror",
    "data_archive",
    "historical_artifacts",
)


def _is_within(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def _get_git_tracked_paths(repo_root: Path) -> set[str]:
    if not (repo_root / ".git").exists():
        return set()
    proc = subprocess.run(
        ["git", "-C", str(repo_root), "ls-files", "-z"],
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        return set()
    return {
        p for p in proc.stdout.decode("utf-8", errors="replace").split("\x00") if p
    }


def _parse_categories(raw: str | None) -> list[str]:
    if not raw or raw.strip().lower() == "all":
        return list(VALID_CATEGORIES)
    selected: list[str] = []
    for token in raw.split(","):
        cat = token.strip()
        if not cat:
            continue
        if cat not in VALID_CATEGORIES:
            raise ValueError(
                f"Unknown category '{cat}'. Valid categories: {', '.join(VALID_CATEGORIES)}"
            )
        if cat not in selected:
            selected.append(cat)
    if not selected:
        raise ValueError("No valid categories selected.")
    return selected


def _cleanup_empty_dirs(repo_root: Path) -> list[str]:
    """Remove empty non-symlink subdirectories strictly below TARGET_ROOTS."""
    removed: list[str] = []
    resolved_root = repo_root.resolve()
    for rel_root in TARGET_ROOTS:
        root_dir = resolved_root / rel_root
        if not root_dir.is_dir() or root_dir.is_symlink():
            continue
        for dirpath, _dirnames, _filenames in os.walk(root_dir, topdown=False, followlinks=False):
            cur = Path(dirpath)
            if cur.resolve() == root_dir.resolve() or cur.is_symlink():
                continue
            try:
                if not any(cur.iterdir()):
                    cur.rmdir()
                    removed.append(cur.relative_to(resolved_root).as_posix())
            except OSError:
                continue
    removed.sort()
    return removed


def _find_remaining_target_files(repo_root: Path) -> list[dict[str, Any]]:
    """List regular files still present under TARGET_ROOTS after pruning."""
    resolved_root = repo_root.resolve()
    remaining: list[dict[str, Any]] = []
    for rel_root in TARGET_ROOTS:
        root_dir = resolved_root / rel_root
        if not root_dir.is_dir() or root_dir.is_symlink():
            continue
        for dirpath, dirnames, filenames in os.walk(root_dir, followlinks=False):
            cur = Path(dirpath)
            dirnames[:] = sorted(d for d in dirnames if not (cur / d).is_symlink())
            for fname in sorted(filenames):
                fpath = cur / fname
                if fpath.is_symlink() or not fpath.is_file():
                    continue
                rel_posix = fpath.relative_to(resolved_root).as_posix()
                classification, category, reason = classify_relative_path(rel_posix)
                remaining.append(
                    {
                        "rel_path": rel_posix,
                        "classification": classification,
                        "category": category,
                        "reason": reason,
                        "size_bytes": fpath.stat().st_size,
                    }
                )
    return remaining


def prune_from_receipt(
    receipt_path: Path,
    repo_root: Path = REPO_ROOT,
    dest_dir_override: Path | None = None,
    categories: list[str] | None = None,
    execute: bool = False,
    allow_tracked: bool = False,
) -> dict[str, Any]:
    """
    Two-phase, receipt-locked local cold-archive pruner.

    Phase 1 re-hashes every selected candidate on both local disk and dest_dir.
    Phase 2 unlinks verified local files ONLY when execute=True and Phase 1
    recorded zero verification failures.
    """
    resolved_root = repo_root.resolve()
    resolved_receipt = receipt_path.resolve()
    if not resolved_receipt.is_file():
        raise FileNotFoundError(f"Step 7A parity receipt not found: {resolved_receipt}")

    step7a_receipt_sha256 = sha256_file(resolved_receipt)
    receipt = json.loads(resolved_receipt.read_text(encoding="utf-8"))

    # Gate 1: Validate Step 7A parity receipt header
    if (
        receipt.get("parity_ok") is not True
        or receipt.get("parity_mismatches") != 0
        or receipt.get("verified_count") != receipt.get("eligible_count")
        or int(receipt.get("eligible_count", 0)) <= 0
    ):
        raise ValueError(
            "Refusing to prune: Step 7A parity receipt does not satisfy "
            "parity_ok==True, parity_mismatches==0, and verified_count==eligible_count>0."
        )

    dest_raw = str(dest_dir_override) if dest_dir_override is not None else receipt.get("dest_dir")
    if not dest_raw:
        raise ValueError("No destination archive directory in receipt or --dest.")
    resolved_dest = Path(dest_raw).resolve()
    if not resolved_dest.is_dir():
        raise FileNotFoundError(f"Verified archive destination directory not found: {resolved_dest}")
    if _is_within(resolved_dest, resolved_root):
        raise ValueError(
            f"Refusing to prune: archive destination is inside repo_root: {resolved_dest}"
        )

    selected_categories = list(categories) if categories else list(VALID_CATEGORIES)
    selected_set = set(selected_categories)
    tracked_paths = set() if allow_tracked else _get_git_tracked_paths(resolved_root)

    candidates = [
        rec
        for rec in receipt.get("eligible_files", [])
        if rec.get("category") in selected_set
    ]

    verified_targets: list[tuple[dict[str, Any], Path, Path]] = []
    verification_failures: list[dict[str, Any]] = []
    already_absent_local: list[str] = []

    # Phase 1: Full live verification pass (ZERO deletions)
    for rec in candidates:
        rel_posix = str(rec.get("rel_path", "")).replace("\\", "/")
        expected_sha = rec.get("sha256")
        expected_dest_sha = rec.get("dest_sha256", expected_sha)
        expected_size = int(rec.get("size_bytes", -1))

        # 1a. Defense-in-depth classification check
        classification, _cat, reason = classify_relative_path(rel_posix)
        if classification != "eligible_cold":
            verification_failures.append(
                {
                    "rel_path": rel_posix,
                    "error": f"reclassification_rejected:{classification}:{reason}",
                }
            )
            continue

        # 1b. Path containment & git-tracking check
        local_path = resolved_root / Path(rel_posix)
        dest_path = resolved_dest / Path(rel_posix)
        if not _is_within(local_path, resolved_root) or not _is_within(dest_path, resolved_dest):
            verification_failures.append(
                {"rel_path": rel_posix, "error": "path_escape_rejected"}
            )
            continue

        if rel_posix in tracked_paths:
            verification_failures.append(
                {"rel_path": rel_posix, "error": "git_tracked_file_rejected"}
            )
            continue

        # 1c. Live Drive E: destination verification
        if dest_path.is_symlink() or not dest_path.is_file():
            verification_failures.append(
                {"rel_path": rel_posix, "error": "dest_missing_or_symlink"}
            )
            continue

        dest_size = dest_path.stat().st_size
        dest_sha = sha256_file(dest_path)
        if dest_size != expected_size or dest_sha != expected_sha or dest_sha != expected_dest_sha:
            verification_failures.append(
                {
                    "rel_path": rel_posix,
                    "error": "dest_hash_or_size_mismatch",
                    "expected_size": expected_size,
                    "dest_size": dest_size,
                    "expected_sha256": expected_sha,
                    "dest_sha256": dest_sha,
                }
            )
            continue

        # 1d. Live local file verification
        if not local_path.exists():
            already_absent_local.append(rel_posix)
            continue
        if local_path.is_symlink() or not local_path.is_file():
            verification_failures.append(
                {"rel_path": rel_posix, "error": "local_not_regular_file"}
            )
            continue

        local_size = local_path.stat().st_size
        local_sha = sha256_file(local_path)
        if local_size != expected_size or local_sha != expected_sha:
            verification_failures.append(
                {
                    "rel_path": rel_posix,
                    "error": "local_modified_since_step7a",
                    "expected_size": expected_size,
                    "local_size": local_size,
                    "expected_sha256": expected_sha,
                    "local_sha256": local_sha,
                }
            )
            continue

        verified_targets.append((rec, local_path, dest_path))

    # Phase 2: Execute deletions ONLY if execute=True AND 0 Phase-1 verification failures
    pruned_paths: list[str] = []
    pruned_by_category: dict[str, dict[str, Any]] = {}
    pruned_bytes = 0
    empty_dirs_removed: list[str] = []

    if execute and len(verification_failures) == 0:
        for rec, local_path, _dest_path in verified_targets:
            local_path.unlink()
            rel_posix = rec["rel_path"]
            sz = int(rec["size_bytes"])
            cat = rec["category"]
            pruned_paths.append(rel_posix)
            pruned_bytes += sz
            bucket = pruned_by_category.setdefault(cat, {"count": 0, "bytes": 0})
            bucket["count"] += 1
            bucket["bytes"] += sz
        for bucket in pruned_by_category.values():
            bucket["mb"] = round(bucket["bytes"] / (1024 * 1024), 4)
        empty_dirs_removed = _cleanup_empty_dirs(resolved_root)

    remaining_files = _find_remaining_target_files(resolved_root)
    remaining_live = [f for f in remaining_files if f["classification"] == "excluded_live"]
    remaining_cold = [f for f in remaining_files if f["classification"] == "eligible_cold"]

    manifest_hasher = hashlib.sha256()
    for rp in pruned_paths:
        manifest_hasher.update((rp + "\n").encode("utf-8"))

    ok = len(verification_failures) == 0
    return {
        "schema_version": "1.0.0",
        "stage": "OFFLOAD-01_STEP_7B",
        "mode": "execute" if execute else "dry_run",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "repo_root_name": resolved_root.name,
        "step7a_receipt_rel": (
            resolved_receipt.relative_to(resolved_root).as_posix()
            if _is_within(resolved_receipt, resolved_root)
            else resolved_receipt.name
        ),
        "step7a_receipt_sha256": step7a_receipt_sha256,
        "dest_dir": str(resolved_dest),
        "selected_categories": selected_categories,
        "verification_ok": ok,
        "candidate_count": len(candidates),
        "verified_ready_count": len(verified_targets),
        "already_absent_local_count": len(already_absent_local),
        "verification_failure_count": len(verification_failures),
        "pruned_count": len(pruned_paths),
        "pruned_bytes": pruned_bytes,
        "pruned_mb": round(pruned_bytes / (1024 * 1024), 4),
        "pruned_by_category": pruned_by_category,
        "pruned_paths_sha256": manifest_hasher.hexdigest(),
        "empty_dirs_removed_count": len(empty_dirs_removed),
        "remaining_live_count": len(remaining_live),
        "remaining_live_mb": round(
            sum(f["size_bytes"] for f in remaining_live) / (1024 * 1024), 4
        ),
        "remaining_cold_count": len(remaining_cold),
        "remaining_cold_files": remaining_cold,
        "verification_failures": verification_failures,
        "already_absent_local": already_absent_local,
        "empty_dirs_removed": empty_dirs_removed,
        "pruned_rel_paths": pruned_paths,
    }


def _compact_summary(report: dict[str, Any], out_receipt_path: Path | None) -> dict[str, Any]:
    omit = {"pruned_rel_paths", "empty_dirs_removed", "already_absent_local"}
    summary = {k: v for k, v in report.items() if k not in omit}
    summary["out_receipt_path"] = str(out_receipt_path) if out_receipt_path is not None else None
    return summary


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "OFFLOAD-01 Step 7B: Receipt-locked, two-phase live SHA-256 re-verified "
            "local cold-archive pruner."
        )
    )
    parser.add_argument(
        "--receipt",
        type=str,
        default=None,
        help="Path to Step 7A parity receipt JSON (default: reports/audit_results/offload_01_sha256_parity_receipt.json).",
    )
    parser.add_argument(
        "--dest",
        type=str,
        default=None,
        help="Optional override for Drive E: archive directory (defaults to receipt dest_dir).",
    )
    parser.add_argument(
        "--categories",
        type=str,
        default="all",
        help="Comma-separated cold categories to prune, or 'all' (default: all).",
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Perform actual local deletions after Phase 1 passes with 0 failures (requires --confirm-operator-gate).",
    )
    parser.add_argument(
        "--confirm-operator-gate",
        action="store_true",
        help="Required explicit operator gate acknowledgement alongside --execute.",
    )
    parser.add_argument(
        "--allow-tracked",
        action="store_true",
        help="Allow pruning git-tracked files (disabled by default for safety).",
    )
    parser.add_argument(
        "--out-receipt",
        type=str,
        default=None,
        help="Optional path to write Step 7B prune receipt JSON (UTF-8).",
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
        help="Emit compact JSON summary to stdout.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    if args.execute and not args.confirm_operator_gate:
        parser.error("--execute requires --confirm-operator-gate.")

    repo_root = Path(args.repo_root).resolve() if args.repo_root else REPO_ROOT
    receipt_path = (
        Path(args.receipt)
        if args.receipt
        else (repo_root / DEFAULT_RECEIPT_REL)
    )
    if not receipt_path.is_absolute():
        receipt_path = (repo_root / receipt_path).resolve()

    dest_override = Path(args.dest).resolve() if args.dest else None
    categories = _parse_categories(args.categories)

    report = prune_from_receipt(
        receipt_path=receipt_path,
        repo_root=repo_root,
        dest_dir_override=dest_override,
        categories=categories,
        execute=args.execute,
        allow_tracked=args.allow_tracked,
    )

    out_receipt_path: Path | None = None
    if args.out_receipt:
        out_receipt_path = Path(args.out_receipt)
        if not out_receipt_path.is_absolute():
            out_receipt_path = (repo_root / out_receipt_path).resolve()
        out_receipt_path.parent.mkdir(parents=True, exist_ok=True)
        out_receipt_path.write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    summary = _compact_summary(report, out_receipt_path)
    if args.emit_json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        print(
            f"[OFFLOAD-01 Step 7B | mode={report['mode']}] "
            f"candidates={report['candidate_count']}, "
            f"verified_ready={report['verified_ready_count']}, "
            f"failures={report['verification_failure_count']}, "
            f"pruned={report['pruned_count']} ({report['pruned_mb']:.2f} MB), "
            f"empty_dirs_removed={report['empty_dirs_removed_count']}, "
            f"remaining_live={report['remaining_live_count']}, "
            f"remaining_cold={report['remaining_cold_count']}"
        )
        if out_receipt_path is not None:
            print(f"Step 7B receipt written: {out_receipt_path}")

    return 0 if report["verification_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
