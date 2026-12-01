"""
Rollback Script for Typikon Coded 6-Tier Reorganization
Reads _dedup_meta/reorg_manifest.json in LIFO order to revert file moves, junctions,
promoted codex copies, and internal duplicate PDF evictions.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = REPO_ROOT / "_dedup_meta" / "reorg_manifest.json"


def _resolve_manifest_path(raw_path: str, repo_root: Path) -> Path:
    p = Path(raw_path)
    if p.is_absolute():
        return p
    return repo_root / p


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def rollback(manifest_path: Path = MANIFEST_PATH, repo_root: Path = REPO_ROOT) -> dict[str, int]:
    if not manifest_path.exists():
        print(f"No manifest found at {manifest_path}")
        return {"processed": 0, "reverted": 0, "skipped_informational": 0}

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    print(f"Beginning LIFO rollback of {len(manifest)} actions...")
    reverted = 0
    skipped_info = 0

    for entry in reversed(manifest):
        action = entry.get("action_type") or entry.get("action")
        if action == "junction_create":
            link = _resolve_manifest_path(entry["link"], repo_root)
            if link.exists():
                print(f"Removing junction: {link}")
                # For Windows junction, rmdir removes the link without touching contents
                cmd = ["cmd", "/c", "rmdir", str(link)]
                subprocess.run(cmd, check=False)
                reverted += 1
        elif action == "file_move":
            src = _resolve_manifest_path(entry["src"], repo_root)
            dest = _resolve_manifest_path(entry["dest"], repo_root)
            if dest.exists():
                print(f"Reverting: {dest} -> {src}")
                src.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(dest), str(src))
                reverted += 1
            else:
                print(f"Warning: Destination missing: {dest}")
        elif action == "pdf_deduplicate_evict_internal":
            raw_evicted = entry.get("evicted_duplicate") or entry.get("src", "")
            raw_canon = entry.get("canonical_retained") or entry.get("dest", "")
            evicted_src = _resolve_manifest_path(raw_evicted, repo_root)
            retained_canon = _resolve_manifest_path(raw_canon, repo_root)
            if retained_canon.is_file() and not evicted_src.exists():
                print(f"Restoring internal duplicate PDF: {retained_canon} -> {evicted_src}")
                evicted_src.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(retained_canon), str(evicted_src))
                reverted += 1
            elif not retained_canon.is_file():
                print(f"Warning: Canonical PDF missing during rollback: {retained_canon}")
        elif action == "codex_db_promote":
            src = _resolve_manifest_path(entry["src"], repo_root)
            dest = _resolve_manifest_path(entry["dest"], repo_root)
            if dest.is_file() and src.is_file():
                # Remove promoted derivative only when upstream Inbox source remains intact
                dest.unlink()
                reverted += 1
        elif action in (
            "superseded_monument_dir_evict",
            "monument_ingest",
            "musicology_promote_normalized",
            "database_promote",
            "repertoire_promote",
            "pdf_deduplicate_evict",
            "pdf_route_to_incoming_inbox",
            "consumed_duplicate_remove",
        ):
            skipped_info += 1

    print(f"Rollback complete: reverted={reverted}, skipped_informational={skipped_info}.")
    return {
        "processed": len(manifest),
        "reverted": reverted,
        "skipped_informational": skipped_info,
    }


if __name__ == "__main__":
    rollback()
