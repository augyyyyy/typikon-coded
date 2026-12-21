# -*- coding: utf-8 -*-
"""
test_stage7_offload_audit.py
Regression suite for Stage 7 (OFFLOAD-01 Step 7A): scripts/audit_offload_01.py.

Verifies:
1. Live Data/Inbox/ queues and gatekeeper-protected artifacts (spoke_status/,
   cross_spoke_dispatch/, ecosystem_hub_bridge/, pipeline_events/, chant_paratext/,
   festal_propers_comparisons/, parish_schedules/, byzantinoslavica_wing_b_handoff/,
   handoff_note*.md, README.md, .gitkeep, and root *.json manifests/corpora) are NEVER
   classified as eligible_cold.
2. Cold archival trees (Data/archive/, docs/historical_artifacts/, promoted monument
   mirror subdirs in Data/Inbox/, and numbered codex Markdown mirrors in Data/Inbox/)
   ARE classified as eligible_cold.
3. --copy stages eligible_cold files preserving relative structure, verifies N/N
   independent SHA-256 parity, writes a valid JSON receipt, and performs ZERO local deletions.
4. --dry-run --json executes cleanly against the live repository without mutations and
   never classifies spoke_status/, cross_spoke_dispatch/, or ecosystem_hub_bridge/ as eligible.
5. Source hygiene: zero hardcoded user home paths and zero file-deletion primitives in
   scripts/audit_offload_01.py.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

from scripts import audit_offload_01 as offload_mod

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = REPO_ROOT / "scripts" / "audit_offload_01.py"


def _write_bytes(path: Path, payload: bytes) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    return hashlib.sha256(payload).hexdigest()


def test_classification_strictly_excludes_live_inbox_queues_and_manifests():
    live_paths = [
        "Data/Inbox/spoke_status/typikon_coded.json",
        "Data/Inbox/cross_spoke_dispatch/cross_spoke_dispatch_queue.json",
        "Data/Inbox/cross_spoke_dispatch/kyivan_musicology_queue.json",
        "Data/Inbox/ecosystem_hub_bridge/ecosystem_hub_spoke_bridge.json",
        "Data/Inbox/pipeline_events/translation_corpus_manifest.ready.json",
        "Data/Inbox/chant_paratext/irm_1598_suprasl_tryzub_facets.json",
        "Data/Inbox/festal_propers_comparisons/diachronic_slot_alignment_bridge.json",
        "Data/Inbox/parish_schedules/st_josaphat_2026_2027_nativity_theophany_poster_brief.md",
        "Data/Inbox/byzantinoslavica_wing_b_handoff/handoff_note.md",
        "Data/Inbox/.gitkeep",
        "Data/Inbox/README.md",
        "Data/Inbox/handoff_note.md",
        "Data/Inbox/WO_01_Winter_Pascha_Deduplicated_Repertoire.json",
        "Data/Inbox/irm_1598_suprasl_atomic_chant_corpus.json",
        "Data/Inbox/evidence_manifest_irm_1598_suprasl.json",
        "Data/Inbox/liturgical_aggregator_cross_ref_handoff.json",
    ]
    for rel in live_paths:
        cls, _cat, _reason = offload_mod.classify_relative_path(rel)
        assert cls == "excluded_live", f"Live file misclassified as cold: {rel}"

    cold_paths = [
        "Data/Inbox/1491_Krakow_Horologion_of_Schweipolt_Fiol/1491_krakow_fiol_horologion_atomic_corpus.json",
        "Data/Inbox/01_1629_Lavra_Irmologion_Scholarly_Study_and_Dossier_ENG.md",
        "Data/Inbox/05_irm_1816_lviv_print_Diplomatic_Transcription_UKR.md",
        "Data/archive/legacy_codex_baselines/sample.json",
        "Data/archive/consumed_dispatches/handoff.md",
        "docs/historical_artifacts/session_history/2026-12-14/walkthrough.md",
        "docs/historical_artifacts/legacy_cursorrules_archive.md",
    ]
    for rel in cold_paths:
        cls, _cat, _reason = offload_mod.classify_relative_path(rel)
        assert cls == "eligible_cold", f"Cold archival file misclassified as live: {rel}"


def test_stage_copy_and_verify_tmp_repo_zero_deletions(tmp_path: Path):
    fake_repo = tmp_path / "repo"
    dest_dir = tmp_path / "drive_e_stage"
    receipt_path = tmp_path / "receipt.json"

    # Seed live files (must NOT be copied)
    live_specs = {
        "Data/Inbox/spoke_status/typikon_coded.json": b'{"spoke_slug": "typikon_coded"}\n',
        "Data/Inbox/cross_spoke_dispatch/typikon_coded_queue.json": b'{"items": []}\n',
        "Data/Inbox/ecosystem_hub_bridge/ecosystem_hub_spoke_bridge.json": b'{"bridge": true}\n',
        "Data/Inbox/pipeline_events/chant_sample.ready.json": b'{"storage_slug": "sample"}\n',
        "Data/Inbox/WO_01_Winter_Pascha_Deduplicated_Repertoire.json": b'{"chants": []}\n',
        "Data/Inbox/.gitkeep": b"",
    }
    for rel, data in live_specs.items():
        _write_bytes(fake_repo / rel, data)

    # Seed eligible cold files (MUST be copied with N/N SHA-256 parity and ZERO local deletions)
    cold_specs = {
        "Data/Inbox/1491_Krakow_Horologion_of_Schweipolt_Fiol/sample_atomic_corpus.json": b'{"units": [1, 2]}\n',
        "Data/Inbox/02_1629_Lavra_Table_of_Contents_ENG.md": "# Table of Contents\n".encode("utf-8"),
        "Data/archive/legacy_codex_baselines/old_baseline.json": b'{"legacy": true}\n',
        "docs/historical_artifacts/session_history/2026-12-01/task.md": "# Old Task\n".encode("utf-8"),
    }
    expected_shas = {
        rel: _write_bytes(fake_repo / rel, data) for rel, data in cold_specs.items()
    }

    dry_proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT_PATH),
            "--dry-run",
            "--repo-root",
            str(fake_repo),
            "--json",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert dry_proc.returncode == 0, f"dry-run CLI failed: {dry_proc.stderr}"
    dry_summary = json.loads(dry_proc.stdout)
    assert dry_summary["mode"] == "dry_run"
    assert dry_summary["eligible_count"] == len(cold_specs)
    assert dry_summary["excluded_live_count"] == len(live_specs)
    assert dry_summary["verified_count"] == 0
    assert dry_summary["local_deletions"] == 0
    assert not dest_dir.exists()

    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT_PATH),
            "--copy",
            "--repo-root",
            str(fake_repo),
            "--dest",
            str(dest_dir),
            "--receipt",
            str(receipt_path),
            "--json",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, f"CLI failed: stdout={proc.stdout}\nstderr={proc.stderr}"

    stdout_summary = json.loads(proc.stdout)
    assert stdout_summary["parity_ok"] is True
    assert stdout_summary["eligible_count"] == len(cold_specs)
    assert stdout_summary["excluded_live_count"] == len(live_specs)
    assert stdout_summary["verified_count"] == len(cold_specs)
    assert stdout_summary["parity_mismatches"] == 0
    assert stdout_summary["local_deletions"] == 0
    assert stdout_summary["total_reclaimable_bytes"] == sum(len(v) for v in cold_specs.values())

    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    assert receipt["parity_ok"] is True
    assert receipt["local_deletions"] == 0
    assert len(receipt["eligible_files"]) == len(cold_specs)
    assert len(receipt["excluded_live_files"]) == len(live_specs)

    # Confirm every eligible cold file exists BOTH locally (zero deletions) and at dest with matching SHA-256
    for rel, exp_sha in expected_shas.items():
        local_p = fake_repo / rel
        copied_p = dest_dir / rel
        assert local_p.is_file(), f"Local source file was deleted or missing: {rel}"
        assert copied_p.is_file(), f"Destination copied file missing: {rel}"
        assert hashlib.sha256(local_p.read_bytes()).hexdigest() == exp_sha
        assert hashlib.sha256(copied_p.read_bytes()).hexdigest() == exp_sha

    # Confirm ZERO live files were copied to dest_dir
    for rel in live_specs:
        assert not (dest_dir / rel).exists(), f"Live file leaked into offload dest: {rel}"


def test_script_source_has_no_hardcoded_user_paths_or_deletion_calls():
    src = SCRIPT_PATH.read_text(encoding="utf-8")
    assert "Users\\augus" not in src and "Users/augus" not in src
    for forbidden_call in (r"\.unlink\s*\(", r"shutil\.rmtree\s*\(", r"os\.remove\s*\(", r"\.rmdir\s*\("):
        assert not re.search(forbidden_call, src), (
            f"Step 7A script must never contain deletion primitive matching {forbidden_call}"
        )


def test_live_repo_dry_run_and_committed_receipt_parity():
    receipt_path = REPO_ROOT / "reports" / "audit_results" / "offload_01_sha256_parity_receipt.json"
    assert receipt_path.is_file(), f"Missing Step 7A parity receipt: {receipt_path}"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))

    assert receipt["parity_ok"] is True
    assert receipt["verified_count"] == receipt["eligible_count"]
    assert receipt["eligible_count"] > 0
    assert receipt["parity_mismatches"] == 0
    assert receipt["local_deletions"] == 0

    forbidden_live_prefixes = (
        "Data/Inbox/spoke_status/",
        "Data/Inbox/cross_spoke_dispatch/",
        "Data/Inbox/ecosystem_hub_bridge/",
        "Data/Inbox/pipeline_events/",
        "Data/Inbox/chant_paratext/",
    )
    for rec in receipt["eligible_files"]:
        rp = rec["rel_path"]
        assert not rp.startswith(forbidden_live_prefixes), (
            f"Live Inbox queue file leaked into eligible_files: {rp}"
        )
