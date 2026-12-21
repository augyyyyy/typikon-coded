# -*- coding: utf-8 -*-
"""
test_inbox_gatekeeper.py
Tests the Read-Only Multi-Schema Hub Inbox Provenance Gatekeeper (scripts/audit_inbox_handoffs.py):
- Accepts a spoke handoff payload whose provenance block passes runtime SGC-02
  verification against HOROLOGION.txt.
- Accepts a spoke handoff payload with an explicit SGC-04 gap marker.
- Deterministically rejects a synthetic Potemkin payload with fabricated verbatim_source
  or missing provenance.
- Verifies 100% pass parity across Data/Inbox/ (>= 108 root JSONs, >= 25 Chant Indexer Stage-1A
  corpora >= 23,102 units, >= 40 Translation corpora >= 183,087 units, >= 4 spoke_status/*.json,
  and >= 2 cross_spoke_dispatch/*_queue.json) with strict byte-for-byte SHA-256 invariance.
- Proves via synthetic tmp_path fixtures that _audit_spoke_status_dir and _audit_cross_spoke_dispatch_dir
  deterministically reject tampered artifact hashes, mismatched spoke_slug stems, corrupted Wing B .md
  files, and clobbered foreign dispatch items.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from scripts.audit_inbox_handoffs import audit_handoff_payload, audit_inbox_directory

REPO_ROOT = Path(__file__).resolve().parents[2]
INBOX_DIR = REPO_ROOT / "Data" / "Inbox"
HOROLOGION_REL = "Typikon Coded/Data/Service Books/Recensions/Stamford Divine Office/TXT/Cleaned_TXT/HOROLOGION.txt"
HOROLOGION_ABS = (
    REPO_ROOT
    / "Data"
    / "Service Books"
    / "Recensions"
    / "Stamford Divine Office"
    / "TXT"
    / "Cleaned_TXT"
    / "HOROLOGION.txt"
)


def test_inbox_gatekeeper_accepts_verified_and_gap_payloads():
    raw_bytes = HOROLOGION_ABS.read_bytes()
    sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
    lines = raw_bytes.decode("utf-8").splitlines()
    assert "Bless the Lord, O my soul!" in lines[44]

    payload = {
        "records": [
            {
                "id": "HOR-DAILY_OFFICE-VESPERS-ORDINARY-PSALM_103",
                "provenance_status": "VERIFIED_PRIMARY_SOURCE",
                "provenance": {
                    "source_file": HOROLOGION_REL,
                    "source_sha256": sha256_hex,
                    "source_format": "TEXT_LINES",
                    "start_line": 43,
                    "end_line": 84,
                    "verbatim_source": "Bless the Lord, O my soul!",
                },
            },
            {
                "id": "TRI-PUB_PHAR-MATINS-CURATED_CANON-ODE1_8_GAP",
                "provenance_status": "CORPUS_GAP_UNVERIFIED_PRIMARY_SOURCE",
                "gap_marker": "[UNRESOLVED_CANONICAL_GAP: Stamford Abridged Lenten Triodion omits Odes 1-8]",
            },
        ]
    }
    ok, errs = audit_handoff_payload(payload)
    assert ok is True, f"Valid handoff payload failed gatekeeper: {errs}"


def test_inbox_gatekeeper_rejects_potemkin_and_preserves_sha256_invariance():
    raw_bytes = HOROLOGION_ABS.read_bytes()
    sha256_hex = hashlib.sha256(raw_bytes).hexdigest()

    fake_payload = {
        "records": [
            {
                "id": "FAKE.SYNTHETIC.ITEM",
                "provenance_status": "VERIFIED_PRIMARY_SOURCE",
                "provenance": {
                    "source_file": HOROLOGION_REL,
                    "source_sha256": sha256_hex,
                    "source_format": "TEXT_LINES",
                    "start_line": 1,
                    "end_line": 10,
                    "verbatim_source": "FABRICATED_NONEXISTENT_LITURGICAL_TEXT_999",
                },
            }
        ]
    }
    ok, errs = audit_handoff_payload(fake_payload)
    assert ok is False
    assert any("SGC-02" in e for e in errs)

    # Snapshot SHA-256 of all root Inbox JSONs, spoke_status/*.json, and cross_spoke_dispatch/*.json BEFORE audit
    before_root_hashes = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(INBOX_DIR.glob("*.json"))
    }
    before_status_hashes = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted((INBOX_DIR / "spoke_status").glob("*.json"))
    }
    before_dispatch_hashes = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted((INBOX_DIR / "cross_spoke_dispatch").glob("*.json"))
    }
    assert len(before_root_hashes) >= 108
    assert len(before_status_hashes) >= 4
    assert len(before_dispatch_hashes) >= 3

    dir_ok, report = audit_inbox_directory()
    assert dir_ok is True, f"Inbox directory audit failed: {report.get('violations')}"
    assert report["violations"] == {}
    assert report["read_only_verified"] is True
    assert report["files_checked"] >= len(before_root_hashes)
    assert report["chant_atomic_corpora_checked"] >= 25
    assert report["chant_stage1a_units_verified"] >= 23102
    assert 40 <= report["chant_parsed_codices_checked"] <= report["chant_atomic_corpora_checked"]
    assert report["chant_parsed_codices_promoted"] >= 25
    assert 47 <= report["chant_evidence_manifests_checked"] <= report["chant_atomic_corpora_checked"]
    assert report["chant_evidence_manifests_promoted"] >= 25
    assert report["legacy_v4_manifests_checked"] >= 23
    assert report["repertoire_and_catalogue_handoffs_checked"] >= 8
    assert report["translation_corpora_checked"] >= 40
    assert report["translation_units_verified"] >= 183087
    assert report["spoke_status_files_checked"] >= len(before_status_hashes)
    assert report["spoke_status_artifacts_verified"] >= 25
    assert report["dispatch_queue_files_checked"] >= 2
    assert report["dispatch_auxiliary_json_checked"] >= 1
    assert report["dispatch_ready_items_by_target_spoke"].get("Typikon Coded", 0) >= 10

    # Assert byte-for-byte SHA-256 invariance across all pre-existing Inbox JSON files AFTER audit
    after_root_hashes = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(INBOX_DIR.glob("*.json"))
    }
    after_status_hashes = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted((INBOX_DIR / "spoke_status").glob("*.json"))
    }
    after_dispatch_hashes = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted((INBOX_DIR / "cross_spoke_dispatch").glob("*.json"))
    }
    for fname, sha_before in before_root_hashes.items():
        assert after_root_hashes.get(fname) == sha_before, f"audit_inbox_directory() mutated Data/Inbox/{fname}!"
    for fname, sha_before in before_status_hashes.items():
        assert after_status_hashes.get(fname) == sha_before, f"audit_inbox_directory() mutated spoke_status/{fname}!"
    for fname, sha_before in before_dispatch_hashes.items():
        assert after_dispatch_hashes.get(fname) == sha_before, f"audit_inbox_directory() mutated cross_spoke_dispatch/{fname}!"


def test_spoke_status_gatekeeper_rejects_tampering_and_slug_mismatch(tmp_path: Path):
    inbox = tmp_path / "Inbox"
    st_dir = inbox / "spoke_status"
    st_dir.mkdir(parents=True)

    art1 = tmp_path / "Sample Spoke" / "data" / "db.json"
    art2 = tmp_path / "Sample Spoke" / "data" / "shard01.json"
    art1.parent.mkdir(parents=True)
    art1.write_bytes(b'{"entries": 42}\n')
    art2.write_bytes(b'{"shard": 1}\n')

    valid_status = {
        "schema_version": "1.0.0",
        "spoke": "Sample Spoke",
        "spoke_slug": "sample_spoke",
        "updated_at": "2026-11-20T12:00:00+00:00",
        "metrics": {"entries": 42},
        "artifacts": {
            "primary_db": {
                "path": "Sample Spoke/data/db.json",
                "sha256": hashlib.sha256(art1.read_bytes()).hexdigest(),
                "size_bytes": art1.stat().st_size,
            },
            "shards": {
                "01_shard": {
                    "path": "Sample Spoke/data/shard01.json",
                    "sha256": hashlib.sha256(art2.read_bytes()).hexdigest(),
                }
            },
        },
    }
    st_path = st_dir / "sample_spoke.json"
    st_path.write_text(json.dumps(valid_status, indent=2), encoding="utf-8")

    ok1, rep1 = audit_inbox_directory(inbox, base_root=tmp_path)
    assert ok1 is True, f"Valid nested spoke_status failed: {rep1}"
    assert rep1["spoke_status_files_checked"] == 1
    assert rep1["spoke_status_artifacts_verified"] == 2

    # 1. Tamper artifact bytes on disk -> must fail runtime SGC-02 SHA-256 and size_bytes checks
    art1.write_bytes(b'{"entries": 999999}\n')
    ok2, rep2 = audit_inbox_directory(inbox, base_root=tmp_path)
    assert ok2 is False
    st_errs = rep2["violations"].get("spoke_status/sample_spoke.json", [])
    assert any("SHA-256 mismatch" in e for e in st_errs)
    assert any("size_bytes mismatch" in e for e in st_errs)

    # Restore artifact, then test spoke_slug mismatch vs filename stem
    art1.write_bytes(b'{"entries": 42}\n')
    bad_slug_obj = dict(valid_status, spoke_slug="wrong_spoke_slug")
    st_path.write_text(json.dumps(bad_slug_obj, indent=2), encoding="utf-8")
    ok3, rep3 = audit_inbox_directory(inbox, base_root=tmp_path)
    assert ok3 is False
    assert any("spoke_slug" in e for e in rep3["violations"].get("spoke_status/sample_spoke.json", []))

    # 3. Reverse-sealed S -> M deliverables_manifest.json: accepted when manifest seals st_path's live SHA-256
    #    and all inner reports match disk, rejected if an inner report is tampered
    dm_dir = tmp_path / "Sample Spoke" / "_brain"
    dm_dir.mkdir(parents=True)
    rep_md = tmp_path / "Sample Spoke" / "reports" / "audit.md"
    rep_md.parent.mkdir(parents=True)
    rep_md.write_bytes(b"# Verified Report\n")
    dm_path = dm_dir / "deliverables_manifest.json"
    dm_path.write_bytes(b"{}\n")
    pre_dm_sha = hashlib.sha256(dm_path.read_bytes()).hexdigest()

    reverse_status = dict(valid_status)
    reverse_status["artifacts"] = dict(
        valid_status["artifacts"],
        deliverables_manifest={
            "path": "Sample Spoke/_brain/deliverables_manifest.json",
            "sha256": pre_dm_sha,
        },
    )
    st_path.write_text(json.dumps(reverse_status, indent=2), encoding="utf-8")
    st_live_sha = hashlib.sha256(st_path.read_bytes()).hexdigest()

    dm_sealed = {
        "schema_version": "2.0.0",
        "reports_index": [
            {
                "path": "reports/audit.md",
                "sha256": hashlib.sha256(rep_md.read_bytes()).hexdigest(),
                "size_bytes": rep_md.stat().st_size,
            }
        ],
        "wave3_verified_artifacts": {
            "../Inbox/spoke_status/sample_spoke.json": {
                "sha256": st_live_sha,
                "size_bytes": st_path.stat().st_size,
            }
        },
    }
    dm_path.write_text(json.dumps(dm_sealed, indent=2), encoding="utf-8")
    ok4, rep4 = audit_inbox_directory(inbox, base_root=tmp_path)
    assert ok4 is True, f"Valid S->M reverse-sealed deliverables_manifest rejected: {rep4}"

    # Tamper inner report referenced inside reverse-sealed deliverables_manifest -> must fail SGC-02
    rep_md.write_bytes(b"# Tampered Report\n")
    ok5, rep5 = audit_inbox_directory(inbox, base_root=tmp_path)
    assert ok5 is False
    assert "spoke_status/sample_spoke.json" in rep5["violations"]

    # Blanked sha256 ("") on tampered report must NOT bypass _verify_reverse_sealed_manifest
    dm_blank_sha = dict(
        dm_sealed,
        reports_index=[{"path": "reports/audit.md", "sha256": "", "size_bytes": rep_md.stat().st_size}],
    )
    dm_path.write_text(json.dumps(dm_blank_sha, indent=2), encoding="utf-8")
    ok6, rep6 = audit_inbox_directory(inbox, base_root=tmp_path)
    assert ok6 is False
    assert "spoke_status/sample_spoke.json" in rep6["violations"]

    # Custom nested dict/list key holding SHA-256 entry + missing string deliverable path -> rejected on tampering,
    # accepted when base_root-relative "Inbox/spoke_status/sample_spoke.json" & outer size_bytes shift are valid
    rep_md.write_bytes(b"# Verified Report\n")
    reverse_status_with_size = dict(valid_status)
    reverse_status_with_size["artifacts"] = dict(
        valid_status["artifacts"],
        deliverables_manifest={
            "path": "Sample Spoke/_brain/deliverables_manifest.json",
            "sha256": pre_dm_sha,
            "size_bytes": 3,
        },
    )
    st_path.write_text(json.dumps(reverse_status_with_size, indent=2), encoding="utf-8")
    st_live_sha2 = hashlib.sha256(st_path.read_bytes()).hexdigest()

    dm_custom_bad = {
        "schema_version": "2.0.0",
        "canonical_reports": ["reports/audit.md"],
        "custom_sealed_bundle": [
            {"path": "reports/audit.md", "sha256": "0" * 64}
        ],
        "wave3_verified_artifacts": {
            "Inbox/spoke_status/sample_spoke.json": {
                "sha256": st_live_sha2,
                "size_bytes": st_path.stat().st_size,
            }
        },
    }
    dm_path.write_text(json.dumps(dm_custom_bad, indent=2), encoding="utf-8")
    ok7, rep7 = audit_inbox_directory(inbox, base_root=tmp_path)
    assert ok7 is False
    assert "spoke_status/sample_spoke.json" in rep7["violations"]

    dm_custom_missing_str = {
        "schema_version": "2.0.0",
        "canonical_reports": ["reports/nonexistent_report.md"],
        "wave3_verified_artifacts": {
            "Inbox/spoke_status/sample_spoke.json": {
                "sha256": st_live_sha2,
                "size_bytes": st_path.stat().st_size,
            }
        },
    }
    dm_path.write_text(json.dumps(dm_custom_missing_str, indent=2), encoding="utf-8")
    ok8, rep8 = audit_inbox_directory(inbox, base_root=tmp_path)
    assert ok8 is False
    assert "spoke_status/sample_spoke.json" in rep8["violations"]

    dm_custom_valid = {
        "schema_version": "2.0.0",
        "canonical_reports": ["reports/audit.md"],
        "custom_sealed_bundle": [
            {
                "path": "reports/audit.md",
                "sha256": hashlib.sha256(rep_md.read_bytes()).hexdigest(),
                "size_bytes": rep_md.stat().st_size,
            }
        ],
        "wave3_verified_artifacts": {
            "Inbox/spoke_status/sample_spoke.json": {
                "sha256": st_live_sha2,
                "size_bytes": st_path.stat().st_size,
            }
        },
    }
    dm_path.write_text(json.dumps(dm_custom_valid, indent=2), encoding="utf-8")
    ok9, rep9 = audit_inbox_directory(inbox, base_root=tmp_path)
    assert ok9 is True, f"Valid base_root-relative reverse-sealed manifest with outer size shift rejected: {rep9}"


def test_cross_spoke_dispatch_gatekeeper_rejects_md_corruption_and_clobbering(tmp_path: Path):
    inbox = tmp_path / "Inbox"
    st_dir = inbox / "spoke_status"
    csd_dir = inbox / "cross_spoke_dispatch"
    st_dir.mkdir(parents=True)
    csd_dir.mkdir(parents=True)

    wb_folder = "31 Ignatenko - Sample Lecture (2026)"
    portal_folder = tmp_path / "Kyivan Musicology" / "Academics" / "Wing_B_Translations_Portal" / wb_folder
    portal_folder.mkdir(parents=True)
    md_path = portal_folder / "lecture_en.md"
    md_bytes = b"# Sample Wing B Translation\nVerified primary text.\n"
    md_path.write_bytes(md_bytes)
    md_sha = hashlib.sha256(md_bytes).hexdigest()
    foreign_sha = "7" * 64

    # Spoke status recording foreign staged item 69
    km_dummy_art = tmp_path / "Kyivan Musicology" / "manifest.json"
    km_dummy_art.write_bytes(b"{}\n")
    (st_dir / "kyivan_musicology.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0.0",
                "spoke": "Kyivan Musicology",
                "spoke_slug": "kyivan_musicology",
                "updated_at": "2026-11-20T12:00:00+00:00",
                "metrics": {"items": 1},
                "inbound_handoffs": {
                    "foreign_staged_dispatch_items": [
                        {"item_number": "69", "dispatch_status": "READY_FOR_DOWNSTREAM_SYNC"}
                    ]
                },
                "artifacts": {
                    "manifest": {
                        "path": "Kyivan Musicology/manifest.json",
                        "sha256": hashlib.sha256(km_dummy_art.read_bytes()).hexdigest(),
                    }
                },
            }
        ),
        encoding="utf-8",
    )

    item_31 = {
        "item_number": "31",
        "wing_b_folder": wb_folder,
        "originating_spoke": "Kyivan Musicology",
        "translation_sha256": md_sha,
        "target_spokes": ["Liturgical Aggregator", "Typikon Coded"],
        "dispatch_status": "SYNCHRONIZED",
    }
    item_69_foreign = {
        "item_number": "69",
        "wing_b_folder": "69 Staged Foreign Anthology (2024)",
        "translation_sha256": foreign_sha,
        "target_spokes": ["Liturgical Aggregator", "Typikon Coded"],
        "dispatch_status": "READY_FOR_DOWNSTREAM_SYNC",
    }

    (csd_dir / "kyivan_musicology_queue.json").write_text(
        json.dumps(
            {
                "schema_version": "1.1.0",
                "originating_spoke": "Kyivan Musicology",
                "spoke_slug": "kyivan_musicology",
                "wing_b_items": [item_31],
            }
        ),
        encoding="utf-8",
    )
    shared_q_path = csd_dir / "cross_spoke_dispatch_queue.json"
    shared_q_path.write_text(
        json.dumps(
            {
                "schema_version": "1.1.0",
                "originating_spoke": "Kyivan Musicology",
                "foreign_preserved_items_count": 1,
                "total_wing_b_items_31_plus": 2,
                "wing_b_items": [item_31, item_69_foreign],
            }
        ),
        encoding="utf-8",
    )
    (csd_dir / "stepan_strilchuk_channel_census.json").write_text(
        json.dumps({"schema_version": "1.0.0", "total_videos": 1, "videos": [{"video_id": "abc"}]}),
        encoding="utf-8",
    )

    ok1, rep1 = audit_inbox_directory(inbox, base_root=tmp_path)
    assert ok1 is True, f"Valid dispatch directory failed: {rep1}"
    assert rep1["dispatch_queue_files_checked"] == 2
    assert rep1["dispatch_auxiliary_json_checked"] == 1
    assert rep1["dispatch_ready_items_by_target_spoke"] == {"Liturgical Aggregator": 1, "Typikon Coded": 1}

    # 1. Corrupt Wing B .md file on disk -> must fail SGC-02
    md_path.write_bytes(b"# Tampered translation text\n")
    ok2, rep2 = audit_inbox_directory(inbox, base_root=tmp_path)
    assert ok2 is False
    assert any(
        "SGC-02 SHA-256 mismatch" in e
        for e in rep2["violations"].get("cross_spoke_dispatch/kyivan_musicology_queue.json", [])
    )

    # Restore .md file, then clobber foreign item 69 out of cross_spoke_dispatch_queue.json
    md_path.write_bytes(md_bytes)
    shared_q_path.write_text(
        json.dumps(
            {
                "schema_version": "1.1.0",
                "originating_spoke": "Kyivan Musicology",
                "foreign_preserved_items_count": 1,
                "total_wing_b_items_31_plus": 1,
                "wing_b_items": [item_31],
            }
        ),
        encoding="utf-8",
    )
    ok3, rep3 = audit_inbox_directory(inbox, base_root=tmp_path)
    assert ok3 is False
    clobber_errs = rep3["violations"].get("cross_spoke_dispatch/cross_spoke_dispatch_queue.json", [])
    assert any("clobbered" in e.lower() for e in clobber_errs)

    # Restore item 69, then verify:
    # (a) an omitted item from originating spoke's own queue (kyivan_musicology_queue.json) is rejected, and
    # (b) a collision-free foreign spoke queue (chant_laboratory_queue.json) with explicit bridge_artifact_path
    #     is independently validated via runtime SGC-02 without requiring mutation of cross_spoke_dispatch_queue.json!
    item_32 = dict(item_31, item_number="32")
    (csd_dir / "kyivan_musicology_queue.json").write_text(
        json.dumps(
            {
                "schema_version": "1.1.0",
                "originating_spoke": "Kyivan Musicology",
                "spoke_slug": "kyivan_musicology",
                "wing_b_items": [item_31, item_32],
            }
        ),
        encoding="utf-8",
    )
    shared_q_path.write_text(
        json.dumps(
            {
                "schema_version": "1.1.0",
                "originating_spoke": "Kyivan Musicology",
                "foreign_preserved_items_count": 1,
                "total_wing_b_items_31_plus": 2,
                "wing_b_items": [item_31, item_69_foreign],
            }
        ),
        encoding="utf-8",
    )
    ok4, rep4 = audit_inbox_directory(inbox, base_root=tmp_path)
    assert ok4 is False
    sup_errs = rep4["violations"].get("cross_spoke_dispatch/cross_spoke_dispatch_queue.json", [])
    assert any("kyivan_musicology_queue.json" in e for e in sup_errs)

    # Restore kyivan_musicology_queue.json parity and add independent foreign chant_laboratory_queue.json -> passes,
    # then tamper bridge_artifact_path -> must fail SGC-02
    (csd_dir / "kyivan_musicology_queue.json").write_text(
        json.dumps(
            {
                "schema_version": "1.1.0",
                "originating_spoke": "Kyivan Musicology",
                "spoke_slug": "kyivan_musicology",
                "wing_b_items": [item_31],
            }
        ),
        encoding="utf-8",
    )
    bridge_art = tmp_path / "Chant Laboratory" / "bridge.json"
    bridge_art.parent.mkdir(parents=True)
    bridge_art.write_bytes(b'{"stage1c": true}\n')
    bridge_sha = hashlib.sha256(bridge_art.read_bytes()).hexdigest()
    item_cl = {
        "item_id": "CL-STAGE1C-70",
        "originating_spoke": "Chant Laboratory",
        "bridge_artifact_path": "Chant Laboratory/bridge.json",
        "bridge_artifact_sha256": bridge_sha,
        "target_spokes": ["Typikon Coded"],
        "dispatch_status": "READY_FOR_DOWNSTREAM_SYNC",
    }
    (csd_dir / "chant_laboratory_queue.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0.0",
                "originating_spoke": "Chant Laboratory",
                "spoke_slug": "chant_laboratory",
                "items": [item_cl],
            }
        ),
        encoding="utf-8",
    )
    ok5, rep5 = audit_inbox_directory(inbox, base_root=tmp_path)
    assert ok5 is True, f"Valid collision-free foreign spoke dispatch queue failed: {rep5}"
    assert rep5["dispatch_ready_items_by_target_spoke"] == {"Liturgical Aggregator": 1, "Typikon Coded": 2}

    bridge_art.write_bytes(b'{"stage1c": false}\n')
    ok6, rep6 = audit_inbox_directory(inbox, base_root=tmp_path)
    assert ok6 is False
    assert any(
        "SGC-02 SHA-256 mismatch" in e
        for e in rep6["violations"].get("cross_spoke_dispatch/chant_laboratory_queue.json", [])
    )

    # Restore bridge_art and verify:
    # (c) clobbering foreign item 69 is STILL caught even when spoke_status has no inbound_handoffs
    #     AND own item 31 omits optional per-item 'originating_spoke'
    bridge_art.write_bytes(b'{"stage1c": true}\n')
    (st_dir / "kyivan_musicology.json").unlink()
    item_31_no_orig = {k: v for k, v in item_31.items() if k != "originating_spoke"}
    (csd_dir / "kyivan_musicology_queue.json").write_text(
        json.dumps(
            {
                "schema_version": "1.1.0",
                "originating_spoke": "Kyivan Musicology",
                "spoke_slug": "kyivan_musicology",
                "wing_b_items": [item_31_no_orig],
            }
        ),
        encoding="utf-8",
    )
    shared_q_path.write_text(
        json.dumps(
            {
                "schema_version": "1.1.0",
                "originating_spoke": "Kyivan Musicology",
                "foreign_preserved_items_count": 1,
                "total_wing_b_items_31_plus": 1,
                "wing_b_items": [item_31_no_orig],
            }
        ),
        encoding="utf-8",
    )
    ok7, rep7 = audit_inbox_directory(inbox, base_root=tmp_path)
    assert ok7 is False
    assert any(
        "clobbered" in e.lower()
        for e in rep7["violations"].get("cross_spoke_dispatch/cross_spoke_dispatch_queue.json", [])
    )

    # Restore shared queue with foreign item 69, then test direct_score_concordances SGC-04 gap_marker,
    # downstream_consumption_check.artifact_parity SHA-256, and malformed/orphan chant_*.ready.json tickets
    shared_q_path.write_text(
        json.dumps(
            {
                "schema_version": "1.1.0",
                "originating_spoke": "Kyivan Musicology",
                "foreign_preserved_items_count": 1,
                "total_wing_b_items_31_plus": 2,
                "wing_b_items": [item_31_no_orig, item_69_foreign],
            }
        ),
        encoding="utf-8",
    )
    (csd_dir / "chant_laboratory_queue.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0.0",
                "originating_spoke": "Chant Laboratory",
                "spoke_slug": "chant_laboratory",
                "items": [item_cl],
                "direct_score_concordances": [
                    {
                        "score_id": "score_bad_gap",
                        "target_spokes": ["Cantor Work Orders"],
                        "dispatch_status": "READY_FOR_DOWNSTREAM_SYNC",
                        "gap_marker": "BAD_NON_SGC04_MARKER",
                    }
                ],
                "downstream_consumption_check": {
                    "artifact_parity": {
                        "Chant Laboratory/bridge.json": {"live_sha256": "0" * 64}
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    pe_dir = inbox / "pipeline_events"
    pe_dir.mkdir(parents=True)
    (pe_dir / "chant_corrupted.ready.json").write_text("{broken json", encoding="utf-8")
    (pe_dir / "chant_orphan.ready.json").write_text(
        json.dumps({"storage_slug": "irm_missing_orphan", "artifact_sha256": "a" * 64}),
        encoding="utf-8",
    )
    ok8, rep8 = audit_inbox_directory(inbox, base_root=tmp_path)
    assert ok8 is False
    cl_errs = rep8["violations"].get("cross_spoke_dispatch/chant_laboratory_queue.json", [])
    assert any("gap_marker" in e for e in cl_errs)
    assert any("artifact_parity" in e for e in cl_errs)
    assert "pipeline_events/chant_corrupted.ready.json" in rep8["violations"]
    assert "pipeline_events/chant_orphan.ready.json" in rep8["violations"]


def test_inbox_gatekeeper_accepts_deferred_next_epoch_advisory_and_rejects_malformed(tmp_path: Path):
    """Verify DEFERRED_NEXT_EPOCH_ADVISORY items staged by --stage-advisory pass with summary+originating_spoke and fail when malformed."""
    inbox = tmp_path / "Data" / "Inbox"
    csd_dir = inbox / "cross_spoke_dispatch"
    csd_dir.mkdir(parents=True)

    advisory_q = csd_dir / "translation_queue.json"
    advisory_q.write_text(
        json.dumps(
            {
                "schema_version": "1.0.0",
                "originating_spoke": "Translation",
                "spoke_slug": "translation",
                "items": [
                    {
                        "dispatch_id": "TC-ADV-TEST-001",
                        "originating_spoke": "Typikon Coded",
                        "caller_rank": 8,
                        "target_rank": 2,
                        "target_spokes": ["Translation"],
                        "dispatch_status": "DEFERRED_NEXT_EPOCH_ADVISORY",
                        "summary": "Upstream advisory staged for next Translation epoch.",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    ok_valid, rep_valid = audit_inbox_directory(inbox, base_root=tmp_path)
    assert ok_valid is True, f"Valid DEFERRED_NEXT_EPOCH_ADVISORY failed: {rep_valid.get('violations')}"

    advisory_q.write_text(
        json.dumps(
            {
                "schema_version": "1.0.0",
                "originating_spoke": "Translation",
                "spoke_slug": "translation",
                "items": [
                    {
                        "dispatch_id": "TC-ADV-TEST-002",
                        "target_spokes": ["Translation"],
                        "dispatch_status": "DEFERRED_NEXT_EPOCH_ADVISORY",
                        "summary": "",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    ok_bad, rep_bad = audit_inbox_directory(inbox, base_root=tmp_path)
    assert ok_bad is False
    errs = rep_bad["violations"].get("cross_spoke_dispatch/translation_queue.json", [])
    assert any("summary" in e for e in errs)
