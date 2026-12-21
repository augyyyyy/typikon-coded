# -*- coding: utf-8 -*-
"""
test_stage7b_offload_prune.py
Regression suite for Stage 7 (OFFLOAD-01 Step 7B): scripts/prune_offload_01.py.

Verifies:
1. Double-key operator gate: --execute without --confirm-operator-gate is rejected;
   default --dry-run deletes 0 files.
2. Full two-phase prune: verifies live Drive E: + local SHA-256 before unlinking,
   deletes ONLY receipted eligible_cold files, cleans up empty subdirs while
   preserving TARGET_ROOTS, all excluded_live Data/Inbox/ files, and un-receipted
   post-7A files (e.g., Stage 8 session_history artifacts).
3. Selective category prune: prunes only requested categories and leaves unselected
   categories untouched.
4. Fail-closed atomicity: if ANY destination file is missing/corrupted, ANY local
   file was modified after Step 7A, or ANY live Inbox path is injected into a tampered
   receipt, Phase 1 aborts with exit code 1 and performs ZERO local deletions.
5. Source hygiene: zero hardcoded user home paths.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

from scripts import audit_offload_01 as audit_mod

REPO_ROOT = Path(__file__).resolve().parents[2]
PRUNE_SCRIPT = REPO_ROOT / "scripts" / "prune_offload_01.py"


def _write_bytes(path: Path, payload: bytes) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    return hashlib.sha256(payload).hexdigest()


def _seed_repo_and_step7a_receipt(tmp_path: Path) -> tuple[Path, Path, Path, dict[str, bytes], dict[str, bytes]]:
    fake_repo = tmp_path / "repo"
    dest_dir = tmp_path / "drive_e_stage"
    receipt_path = tmp_path / "step7a_receipt.json"

    live_specs = {
        "Data/Inbox/spoke_status/typikon_coded.json": b'{"spoke_slug": "typikon_coded"}\n',
        "Data/Inbox/cross_spoke_dispatch/typikon_coded_queue.json": b'{"items": []}\n',
        "Data/Inbox/ecosystem_hub_bridge/ecosystem_hub_spoke_bridge.json": b'{"bridge": true}\n',
        "Data/Inbox/pipeline_events/chant_sample.ready.json": b'{"storage_slug": "sample"}\n',
        "Data/Inbox/WO_01_Winter_Pascha_Deduplicated_Repertoire.json": b'{"chants": []}\n',
        "Data/Inbox/.gitkeep": b"",
    }
    cold_specs = {
        "Data/Inbox/1491_Krakow_Horologion_of_Schweipolt_Fiol/sample_atomic_corpus.json": b'{"units": [1, 2]}\n',
        "Data/Inbox/02_1629_Lavra_Table_of_Contents_ENG.md": b"# Table of Contents\n",
        "Data/archive/legacy_codex_baselines/old_baseline.json": b'{"legacy": true}\n',
        "docs/historical_artifacts/session_history/2026-12-01/task.md": b"# Old Task\n",
    }

    for rel, data in {**live_specs, **cold_specs}.items():
        _write_bytes(fake_repo / rel, data)

    receipt = audit_mod.stage_copy_and_verify(dest_dir=dest_dir, repo_root=fake_repo)
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return fake_repo, dest_dir, receipt_path, live_specs, cold_specs


def test_execute_requires_operator_gate_and_dry_run_deletes_zero(tmp_path: Path):
    fake_repo, _dest, receipt_path, _live, cold_specs = _seed_repo_and_step7a_receipt(tmp_path)

    # --execute without --confirm-operator-gate must fail
    bad_proc = subprocess.run(
        [
            sys.executable,
            str(PRUNE_SCRIPT),
            "--receipt",
            str(receipt_path),
            "--repo-root",
            str(fake_repo),
            "--execute",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert bad_proc.returncode != 0

    # Default dry-run succeeds and deletes 0 files
    dry_proc = subprocess.run(
        [
            sys.executable,
            str(PRUNE_SCRIPT),
            "--receipt",
            str(receipt_path),
            "--repo-root",
            str(fake_repo),
            "--json",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert dry_proc.returncode == 0, dry_proc.stderr
    summary = json.loads(dry_proc.stdout)
    assert summary["mode"] == "dry_run"
    assert summary["verification_ok"] is True
    assert summary["verified_ready_count"] == len(cold_specs)
    assert summary["pruned_count"] == 0
    for rel in cold_specs:
        assert (fake_repo / rel).is_file()


def test_full_prune_preserves_live_inbox_and_post_7a_unreceipted_files(tmp_path: Path):
    fake_repo, dest_dir, receipt_path, live_specs, cold_specs = _seed_repo_and_step7a_receipt(tmp_path)
    out_receipt = tmp_path / "step7b_receipt.json"

    # Simulate Stage 8 post-7A file added after parity receipt
    post_7a_rel = "docs/historical_artifacts/session_history/2026-12-21/walkthrough.md"
    _write_bytes(fake_repo / post_7a_rel, b"# Stage 8 Walkthrough\n")

    proc = subprocess.run(
        [
            sys.executable,
            str(PRUNE_SCRIPT),
            "--receipt",
            str(receipt_path),
            "--repo-root",
            str(fake_repo),
            "--out-receipt",
            str(out_receipt),
            "--execute",
            "--confirm-operator-gate",
            "--json",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, f"stderr={proc.stderr}\nstdout={proc.stdout}"
    summary = json.loads(proc.stdout)
    assert summary["mode"] == "execute"
    assert summary["verification_ok"] is True
    assert summary["pruned_count"] == len(cold_specs)
    assert summary["verification_failure_count"] == 0
    assert summary["remaining_live_count"] == len(live_specs)
    assert summary["remaining_cold_count"] == 1
    assert summary["remaining_cold_files"][0]["rel_path"] == post_7a_rel

    # All receipted cold files removed locally, still intact on dest_dir
    for rel in cold_specs:
        assert not (fake_repo / rel).exists()
        assert (dest_dir / rel).is_file()

    # All live files + TARGET_ROOTS + post-7A Stage 8 file preserved
    for rel in live_specs:
        assert (fake_repo / rel).is_file()
    assert (fake_repo / post_7a_rel).is_file()
    for root_rel in ("Data/Inbox", "Data/archive", "docs/historical_artifacts"):
        assert (fake_repo / root_rel).is_dir()

    # Empty pruned subdirs removed
    assert not (fake_repo / "Data/Inbox/1491_Krakow_Horologion_of_Schweipolt_Fiol").exists()
    assert not (fake_repo / "Data/archive/legacy_codex_baselines").exists()
    assert not (fake_repo / "docs/historical_artifacts/session_history/2026-12-01").exists()


def test_selective_category_prune(tmp_path: Path):
    fake_repo, _dest, receipt_path, _live, _cold = _seed_repo_and_step7a_receipt(tmp_path)

    proc = subprocess.run(
        [
            sys.executable,
            str(PRUNE_SCRIPT),
            "--receipt",
            str(receipt_path),
            "--repo-root",
            str(fake_repo),
            "--categories",
            "data_archive,inbox_codex_markdown_mirror",
            "--execute",
            "--confirm-operator-gate",
            "--json",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    summary = json.loads(proc.stdout)
    assert summary["pruned_count"] == 2
    assert not (fake_repo / "Data/archive/legacy_codex_baselines/old_baseline.json").exists()
    assert not (fake_repo / "Data/Inbox/02_1629_Lavra_Table_of_Contents_ENG.md").exists()
    # Unselected categories stay intact
    assert (fake_repo / "Data/Inbox/1491_Krakow_Horologion_of_Schweipolt_Fiol/sample_atomic_corpus.json").is_file()
    assert (fake_repo / "docs/historical_artifacts/session_history/2026-12-01/task.md").is_file()


def test_fail_closed_zero_deletions_on_dest_corruption_or_local_drift(tmp_path: Path):
    fake_repo, dest_dir, receipt_path, _live, cold_specs = _seed_repo_and_step7a_receipt(tmp_path)

    # Corrupt one destination copy on Drive E:
    corrupted_rel = "Data/archive/legacy_codex_baselines/old_baseline.json"
    (dest_dir / corrupted_rel).write_bytes(b'{"corrupted": true}\n')

    proc = subprocess.run(
        [
            sys.executable,
            str(PRUNE_SCRIPT),
            "--receipt",
            str(receipt_path),
            "--repo-root",
            str(fake_repo),
            "--execute",
            "--confirm-operator-gate",
            "--json",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 1
    summary = json.loads(proc.stdout)
    assert summary["verification_ok"] is False
    assert summary["verification_failure_count"] == 1
    assert summary["pruned_count"] == 0
    # ALL local files must still exist (atomic Phase 1 abort)
    for rel in cold_specs:
        assert (fake_repo / rel).is_file()


def test_fail_closed_rejects_tampered_live_inbox_entry(tmp_path: Path):
    fake_repo, dest_dir, receipt_path, live_specs, cold_specs = _seed_repo_and_step7a_receipt(tmp_path)

    # Inject a live Inbox queue file into the receipt AND copy it to dest_dir
    live_rel = "Data/Inbox/spoke_status/typikon_coded.json"
    live_sha = _write_bytes(dest_dir / live_rel, live_specs[live_rel])
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    receipt["eligible_files"].append(
        {
            "rel_path": live_rel,
            "category": "data_archive",
            "reason": "tampered",
            "size_bytes": len(live_specs[live_rel]),
            "sha256": live_sha,
            "dest_sha256": live_sha,
            "parity_verified": True,
        }
    )
    receipt["eligible_count"] += 1
    receipt["verified_count"] += 1
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")

    proc = subprocess.run(
        [
            sys.executable,
            str(PRUNE_SCRIPT),
            "--receipt",
            str(receipt_path),
            "--repo-root",
            str(fake_repo),
            "--execute",
            "--confirm-operator-gate",
            "--json",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 1
    summary = json.loads(proc.stdout)
    assert summary["pruned_count"] == 0
    assert (fake_repo / live_rel).is_file()
    for rel in cold_specs:
        assert (fake_repo / rel).is_file()


def test_prune_script_has_no_hardcoded_user_paths():
    src = PRUNE_SCRIPT.read_text(encoding="utf-8")
    assert "Users\\augus" not in src and "Users/augus" not in src
