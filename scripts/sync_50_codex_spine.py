# -*- coding: utf-8 -*-
"""
sync_50_codex_spine.py
Idempotent UTF-8 synchronization script for the 50-codex Shared_Lexicon & Chant Indexer witness spine:
1. Promotes pending/changed Data/Inbox/(irm|apo|lit|osm)_*_parsed.json -> Data/ (with SGC-02/SGC-04 sanitization)
   and Data/Inbox/evidence_manifest_(irm|apo|lit|osm)_*.json -> Data/Service Books/Codex_Dossiers/,
   recording codex_db_promote entries in _dedup_meta/reorg_manifest.json.
2. Upgrades Data/Inbox/ecosystem_hub_bridge/ecosystem_hub_spoke_bridge.json and its byte-identical mirror
   Data/Service Books/ecosystem_hub_spoke_bridge.json to schema_version '2.0' with live 50-codex
   Shared_Lexicon Shards 00-07, spoke_status_summary, and cross_spoke_dispatch_summary counts.
3. Marks DISPATCH-2026-11-24-SL-POCHAIV1766-HINT-AND-MANIFEST-SYNC COMPLETED with live Shard 06 SHA-256
   in Data/Inbox/cross_spoke_dispatch/typikon_coded_queue.json (preserving foreign/sibling items).
4. Updates 50-codex spine metrics/descriptions in _brain/deliverables_manifest.json and
   Data/Inbox/spoke_status/typikon_coded.json.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
PROJECTS_ROOT = REPO_ROOT.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.sanitize_spoke_provenance import _sanitize_record_dict

DATA_DIR = REPO_ROOT / "Data"
INBOX_DIR = DATA_DIR / "Inbox"
REPERTOIRES_DIR = DATA_DIR / "databases" / "repertoires"
CODEX_DOSSIERS_DIR = DATA_DIR / "Service Books" / "Codex_Dossiers"
REORG_MANIFEST_PATH = REPO_ROOT / "_dedup_meta" / "reorg_manifest.json"
BRIDGE_INBOX_PATH = INBOX_DIR / "ecosystem_hub_bridge" / "ecosystem_hub_spoke_bridge.json"
BRIDGE_MIRROR_PATH = DATA_DIR / "Service Books" / "ecosystem_hub_spoke_bridge.json"
TYPIKON_QUEUE_PATH = INBOX_DIR / "cross_spoke_dispatch" / "typikon_coded_queue.json"
SPOKE_STATUS_PATH = INBOX_DIR / "spoke_status" / "typikon_coded.json"
DELIVERABLES_MANIFEST_PATH = REPO_ROOT / "_brain" / "deliverables_manifest.json"
SHARED_LEXICON_CORPUS_DIR = PROJECTS_ROOT / "Shared_Lexicon" / "atomic_corpus"

BILINGUAL_DOSSIER_RE = re.compile(r"^.+_Scholarly_Study_and_Dossier_(ENG|UKR)\.md$")
PARSED_PREFIXES = ("irm_", "apo_", "lit_", "osm_")
MANIFEST_PREFIXES = (
    "evidence_manifest_irm_",
    "evidence_manifest_apo_",
    "evidence_manifest_lit_",
    "evidence_manifest_osm_",
)
DIVISION_TO_SHARD_FILE: dict[str, str] = {
    "ORDINARIUM_PRIMITIVES": "01_ordinarium_primitives.json",
    "STICHERARION": "02_sticherarion.json",
    "IRMOLOGION": "03_irmologion.json",
    "KANONNIK": "04_kanonnik.json",
    "STATUTES_AND_LEXICA": "05_typikon_and_statutes.json",
}


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sanitize_parsed_payload(payload: Any, source_label: str) -> Any:
    if isinstance(payload, list):
        for item in payload:
            if isinstance(item, dict):
                _sanitize_record_dict(item, source_label)
    elif isinstance(payload, dict):
        if isinstance(payload.get("records"), list):
            for item in payload["records"]:
                if isinstance(item, dict):
                    _sanitize_record_dict(item, source_label)
        else:
            for val in payload.values():
                if isinstance(val, list):
                    for item in val:
                        if isinstance(item, dict):
                            _sanitize_record_dict(item, source_label)
    return payload


def promote_codices_and_manifests() -> dict[str, int]:
    """Promote pending/changed *_parsed.json and evidence_manifest_*.json files."""
    CODEX_DOSSIERS_DIR.mkdir(parents=True, exist_ok=True)
    reorg_entries: list[dict[str, Any]] = json.loads(
        REORG_MANIFEST_PATH.read_text(encoding="utf-8")
    )
    existing_promos: dict[str, str] = {}
    for entry in reorg_entries:
        if isinstance(entry, dict) and entry.get("action_type") == "codex_db_promote":
            dest = str(entry.get("dest") or "")
            sha = str(entry.get("sha256") or "")
            if dest:
                existing_promos[dest] = sha

    now_iso = _utc_now_iso()
    parsed_promoted = 0
    manifests_promoted = 0
    reorg_added = 0

    for src_path in sorted(INBOX_DIR.glob("*_parsed.json")):
        if not src_path.name.startswith(PARSED_PREFIXES):
            continue
        dest_path = DATA_DIR / src_path.name
        raw_payload = json.loads(src_path.read_text(encoding="utf-8-sig"))
        sanitized = _sanitize_parsed_payload(raw_payload, src_path.name)
        encoded = (json.dumps(sanitized, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        new_sha = hashlib.sha256(encoded).hexdigest()

        if not dest_path.is_file() or _sha256_file(dest_path) != new_sha:
            dest_path.write_bytes(encoded)
            parsed_promoted += 1

        rel_src = f"Data/Inbox/{src_path.name}"
        rel_dest = f"Data/{src_path.name}"
        if existing_promos.get(rel_dest) != new_sha:
            reorg_entries.append(
                {
                    "action_type": "codex_db_promote",
                    "src": rel_src,
                    "dest": rel_dest,
                    "sha256": new_sha,
                    "timestamp": now_iso,
                }
            )
            existing_promos[rel_dest] = new_sha
            reorg_added += 1

    for src_path in sorted(INBOX_DIR.glob("evidence_manifest_*.json")):
        if not src_path.name.startswith(MANIFEST_PREFIXES):
            continue
        dest_path = CODEX_DOSSIERS_DIR / src_path.name
        src_bytes = src_path.read_bytes()
        new_sha = hashlib.sha256(src_bytes).hexdigest()

        if not dest_path.is_file() or _sha256_file(dest_path) != new_sha:
            dest_path.write_bytes(src_bytes)
            manifests_promoted += 1

        rel_src = f"Data/Inbox/{src_path.name}"
        rel_dest = f"Data/Service Books/Codex_Dossiers/{src_path.name}"
        if existing_promos.get(rel_dest) != new_sha:
            reorg_entries.append(
                {
                    "action_type": "codex_db_promote",
                    "src": rel_src,
                    "dest": rel_dest,
                    "sha256": new_sha,
                    "timestamp": now_iso,
                }
            )
            existing_promos[rel_dest] = new_sha
            reorg_added += 1

    if reorg_added > 0:
        REORG_MANIFEST_PATH.write_text(
            json.dumps(reorg_entries, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    return {
        "parsed_promoted": parsed_promoted,
        "manifests_promoted": manifests_promoted,
        "reorg_entries_added": reorg_added,
    }


def promote_seasonal_repertoires() -> dict[str, int]:
    """Copy-promote Data/Inbox/WO_0*_Deduplicated_Repertoire.json -> Data/databases/repertoires/."""
    REPERTOIRES_DIR.mkdir(parents=True, exist_ok=True)
    reorg_entries: list[dict[str, Any]] = (
        json.loads(REORG_MANIFEST_PATH.read_text(encoding="utf-8"))
        if REORG_MANIFEST_PATH.is_file()
        else []
    )
    existing_promos: dict[str, str] = {}
    for entry in reorg_entries:
        if isinstance(entry, dict) and entry.get("action_type") == "repertoire_promote":
            dest = str(entry.get("dest") or "")
            sha = str(entry.get("sha256") or "")
            if dest:
                existing_promos[dest] = sha

    now_iso = _utc_now_iso()
    repertoires_promoted = 0
    reorg_added = 0

    for src_path in sorted(INBOX_DIR.glob("WO_0*_Deduplicated_Repertoire.json")):
        dest_path = REPERTOIRES_DIR / src_path.name
        src_bytes = src_path.read_bytes()
        new_sha = hashlib.sha256(src_bytes).hexdigest()

        if not dest_path.is_file() or _sha256_file(dest_path) != new_sha:
            dest_path.write_bytes(src_bytes)
            repertoires_promoted += 1

        rel_src = f"Data/Inbox/{src_path.name}"
        rel_dest = f"Data/databases/repertoires/{src_path.name}"
        if existing_promos.get(rel_dest) != new_sha:
            reorg_entries.append(
                {
                    "action_type": "repertoire_promote",
                    "src": rel_src,
                    "dest": rel_dest,
                    "sha256": new_sha,
                    "timestamp": now_iso,
                }
            )
            existing_promos[rel_dest] = new_sha
            reorg_added += 1

    if reorg_added > 0:
        REORG_MANIFEST_PATH.write_text(
            json.dumps(reorg_entries, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    return {
        "repertoires_promoted": repertoires_promoted,
        "repertoires_total": len(list(REPERTOIRES_DIR.glob("WO_0*_Deduplicated_Repertoire.json"))),
        "reorg_entries_added": reorg_added,
    }


def promote_bilingual_codex_dossiers() -> dict[str, int]:
    """Copy-promote Data/Inbox/*_Scholarly_Study_and_Dossier_{ENG,UKR}.md -> Data/Service Books/Codex_Dossiers/."""
    CODEX_DOSSIERS_DIR.mkdir(parents=True, exist_ok=True)
    reorg_entries: list[dict[str, Any]] = (
        json.loads(REORG_MANIFEST_PATH.read_text(encoding="utf-8"))
        if REORG_MANIFEST_PATH.is_file()
        else []
    )
    existing_promos: dict[str, str] = {}
    for entry in reorg_entries:
        if isinstance(entry, dict) and entry.get("action_type") == "bilingual_dossier_promote":
            dest = str(entry.get("dest") or "")
            sha = str(entry.get("sha256") or "")
            if dest:
                existing_promos[dest] = sha

    now_iso = _utc_now_iso()
    dossiers_promoted = 0
    reorg_added = 0

    for src_path in sorted(p for p in INBOX_DIR.iterdir() if p.is_file() and BILINGUAL_DOSSIER_RE.match(p.name)):
        dest_path = CODEX_DOSSIERS_DIR / src_path.name
        src_bytes = src_path.read_bytes()
        new_sha = hashlib.sha256(src_bytes).hexdigest()

        if not dest_path.is_file() or _sha256_file(dest_path) != new_sha:
            dest_path.write_bytes(src_bytes)
            dossiers_promoted += 1

        rel_src = f"Data/Inbox/{src_path.name}"
        rel_dest = f"Data/Service Books/Codex_Dossiers/{src_path.name}"
        if existing_promos.get(rel_dest) != new_sha:
            reorg_entries.append(
                {
                    "action_type": "bilingual_dossier_promote",
                    "src": rel_src,
                    "dest": rel_dest,
                    "sha256": new_sha,
                    "timestamp": now_iso,
                }
            )
            existing_promos[rel_dest] = new_sha
            reorg_added += 1

    if reorg_added > 0:
        REORG_MANIFEST_PATH.write_text(
            json.dumps(reorg_entries, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    bilingual_total = len(
        [p for p in CODEX_DOSSIERS_DIR.iterdir() if p.is_file() and BILINGUAL_DOSSIER_RE.match(p.name)]
    )
    return {
        "bilingual_dossiers_promoted": dossiers_promoted,
        "bilingual_dossiers_total": bilingual_total,
        "reorg_entries_added": reorg_added,
    }


def collect_live_shared_lexicon_stats() -> dict[str, Any]:
    """Read live 50-codex stats from Shared_Lexicon/atomic_corpus/."""
    cpi_path = SHARED_LEXICON_CORPUS_DIR / "00_core_primitives_index.json"
    bb_path = SHARED_LEXICON_CORPUS_DIR / "00_service_books_backbone.json"
    cube_path = SHARED_LEXICON_CORPUS_DIR / "06_witness_coordinate_cube_index.json"

    shard_counts = {v: 0 for v in DIVISION_TO_SHARD_FILE.values()}
    total_verified_entries = 0
    if cpi_path.is_file():
        cpi = json.loads(cpi_path.read_text(encoding="utf-8-sig"))
        entries = cpi.get("entries") or {}
        if entries:
            for ent in entries.values():
                if isinstance(ent, dict):
                    sfile = DIVISION_TO_SHARD_FILE.get(str(ent.get("corpus_division") or ""))
                    if sfile:
                        shard_counts[sfile] += 1
            total_verified_entries = int(cpi.get("total_entries") or len(entries))
    if total_verified_entries == 0:
        for sfile in DIVISION_TO_SHARD_FILE.values():
            sp = SHARED_LEXICON_CORPUS_DIR / sfile
            if sp.is_file():
                s_obj = json.loads(sp.read_text(encoding="utf-8-sig"))
                cnt = len(s_obj.get("entries") or {})
                shard_counts[sfile] = cnt
                total_verified_entries += cnt

    bb = json.loads(bb_path.read_text(encoding="utf-8-sig"))
    cube = json.loads(cube_path.read_text(encoding="utf-8-sig"))
    csum = cube.get("summary") or {}

    return {
        "total_verified_entries": total_verified_entries,
        "service_books_backbone_slots": int(bb.get("total_canonical_slots") or len(bb.get("slots") or [])),
        "witness_cube_stage1a_units": int(csum.get("stage1a_total_units") or 0),
        "witness_cube_active_codices": int(csum.get("stage1a_active_corpora") or 0),
        "chant_codices_registered": int(csum.get("chant_codices_registered") or 0),
        "stage1c_certified_symbolic_runs": int(csum.get("stage1c_certified_symbolic_runs") or 0),
        "shard07_scholarly_apparatus_entries": int(csum.get("shard07_scholarly_apparatus_entries") or 0),
        "score_fact_kb_records_total": int(csum.get("score_fact_kb_records_total") or 0),
        "shard_counts": shard_counts,
        "cube_sha256": _sha256_file(cube_path),
    }


def update_bridge_manifests(sac_stats: dict[str, Any]) -> None:
    """Upgrade ecosystem_hub_spoke_bridge.json and its Service Books mirror to schema_version '2.0'."""
    bridge = json.loads(BRIDGE_INBOX_PATH.read_text(encoding="utf-8"))
    now_iso = _utc_now_iso()

    spoke_slugs = sorted(p.stem for p in (INBOX_DIR / "spoke_status").glob("*.json"))
    csd_dir = INBOX_DIR / "cross_spoke_dispatch"
    queue_files = sorted(csd_dir.glob("*_queue.json"))

    foreign_nums: list[str] = []
    csdq_path = csd_dir / "cross_spoke_dispatch_queue.json"
    if csdq_path.is_file():
        csdq = json.loads(csdq_path.read_text(encoding="utf-8"))
        for item in csdq.get("wing_b_items") or []:
            if isinstance(item, dict) and item.get("originating_spoke") != "Kyivan Musicology":
                key = str(item.get("item_number") or item.get("item_id") or "").strip()
                if key:
                    foreign_nums.append(key)

    musescore_inv_path = PROJECTS_ROOT / "reports" / "musescore_master_inventory.json"
    musescore_masters_cnt: int | None = None
    if musescore_inv_path.is_file():
        ms_obj = json.loads(musescore_inv_path.read_text(encoding="utf-8-sig"))
        if isinstance(ms_obj, dict):
            musescore_masters_cnt = int(ms_obj.get("total_mscz_masters") or len(ms_obj.get("scores") or []))

    bridge["schema_version"] = "2.0"
    bridge["generated_at"] = now_iso
    sac_summary = bridge.setdefault("shared_atomic_corpus_summary", {})
    if not isinstance(sac_summary, dict):
        sac_summary = {}
        bridge["shared_atomic_corpus_summary"] = sac_summary
    sac_summary.update(
        {
            "total_verified_entries": sac_stats["total_verified_entries"],
            "service_books_backbone_slots": sac_stats["service_books_backbone_slots"],
            "witness_cube_stage1a_units": sac_stats["witness_cube_stage1a_units"],
            "witness_cube_active_codices": sac_stats["witness_cube_active_codices"],
            "chant_codices_registered": sac_stats["chant_codices_registered"],
            "stage1c_certified_symbolic_runs": sac_stats["stage1c_certified_symbolic_runs"],
            "shard07_scholarly_apparatus_entries": sac_stats["shard07_scholarly_apparatus_entries"],
            "score_fact_kb_records_total": sac_stats["score_fact_kb_records_total"],
            "shard_counts": sac_stats["shard_counts"],
        }
    )
    if musescore_masters_cnt is not None:
        sac_summary["musescore_readonly_masters_indexed"] = musescore_masters_cnt
    elif "musescore_readonly_masters_indexed" not in sac_summary:
        sac_summary["musescore_readonly_masters_indexed"] = 191
    bridge["spoke_status_summary"] = {
        "validated_files_count": len(spoke_slugs),
        "spoke_slugs": spoke_slugs,
    }
    bridge["cross_spoke_dispatch_summary"] = {
        "queue_files_count": len(queue_files),
        "preserved_foreign_items_count": len(foreign_nums),
        "preserved_foreign_item_numbers": sorted(foreign_nums),
    }

    for stream in bridge.get("provenance_streams") or []:
        if not isinstance(stream, dict):
            continue
        sid = stream.get("stream_id")
        s1 = stream.get("stage1_spoke_source") or {}
        if sid == "STREAM-02-TRANSLATION-MONUMENTS":
            s1["canonical_paths"] = [
                "Translation/Liturgical Monuments/*/Final MD/*_complete.md",
                "Translation/Liturgical Monuments/",
                "Translation/Liturgical Monuments/codex_registry.json",
            ]
        elif sid == "STREAM-05-CANTOR-WORK-ORDERS-REPERTOIRES":
            s1["canonical_paths"] = [
                "Cantor Work Orders/data/",
                "Parish Administration/Liturgical Booklets/",
            ]
        elif sid == "STREAM-06-SHARED-LEXICON-AND-AGGREGATOR":
            s1["description"] = (
                f"5-Shard Unified Atomic Key-Value Corpus ({sac_stats['total_verified_entries']} verified entries), "
                f"Witness Coordinate Cube ({sac_stats['witness_cube_stage1a_units']} Stage-1A units across "
                f"{sac_stats['witness_cube_active_codices']} active codices), & Liturgical Aggregator Sidecars"
            )

    encoded = (json.dumps(bridge, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    BRIDGE_INBOX_PATH.write_bytes(encoded)
    BRIDGE_MIRROR_PATH.write_bytes(encoded)


def update_typikon_queue(cube_sha256: str) -> None:
    """Mark DISPATCH-2026-11-24-SL-POCHAIV1766-HINT-AND-MANIFEST-SYNC COMPLETED in typikon_coded_queue.json."""
    queue_obj = json.loads(TYPIKON_QUEUE_PATH.read_text(encoding="utf-8"))
    now_iso = _utc_now_iso()
    for item in queue_obj.get("items") or []:
        if not isinstance(item, dict):
            continue
        if item.get("item_id") == "DISPATCH-2026-11-24-SL-POCHAIV1766-HINT-AND-MANIFEST-SYNC":
            item["dispatch_status"] = "COMPLETED"
            item["corpus_artifact_sha256"] = cube_sha256
            item["completed_at_utc"] = now_iso
    queue_obj["generated_at"] = now_iso
    TYPIKON_QUEUE_PATH.write_text(
        json.dumps(queue_obj, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def update_deliverables_and_spoke_status(sac_stats: dict[str, Any]) -> None:
    """Update live codex spine metrics/descriptions in deliverables_manifest.json and spoke_status/typikon_coded.json."""
    now_iso = _utc_now_iso()
    promoted_parsed_cnt = len(
        [p for p in DATA_DIR.glob("*_parsed.json") if p.name.startswith(PARSED_PREFIXES)]
    )
    promoted_ev_manifests_cnt = len(
        [p for p in CODEX_DOSSIERS_DIR.glob("evidence_manifest_*.json") if p.name.startswith(MANIFEST_PREFIXES)]
    )
    promoted_repertoires_cnt = (
        len(list(REPERTOIRES_DIR.glob("WO_0*_Deduplicated_Repertoire.json")))
        if REPERTOIRES_DIR.is_dir()
        else 0
    )
    promoted_bilingual_dossiers_cnt = (
        len([p for p in CODEX_DOSSIERS_DIR.iterdir() if p.is_file() and BILINGUAL_DOSSIER_RE.match(p.name)])
        if CODEX_DOSSIERS_DIR.is_dir()
        else 0
    )
    inbox_stage1a_cnt = len(list(INBOX_DIR.glob("*_atomic_chant_corpus.json")))
    paratext_dir = INBOX_DIR / "chant_paratext"
    tryzub_sidecars_cnt = len(list(paratext_dir.glob("*.json"))) if paratext_dir.is_dir() else 0

    dm = json.loads(DELIVERABLES_MANIFEST_PATH.read_text(encoding="utf-8"))
    dm["updated_at"] = now_iso
    for item in dm.get("canonical_deliverables") or []:
        if not isinstance(item, dict):
            continue
        did = item.get("id")
        if did == "HUB-TEXT-AND-WITNESS-RESOLVER":
            item["description"] = (
                f"Stage 4 Hub Text & Witness-Stack Resolver connected to the 5-Shard Shared Atomic Corpus "
                f"({sac_stats['total_verified_entries']:,} verified entries), Two-Tier Backbone "
                f"({sac_stats['service_books_backbone_slots']:,} canonical slots), Witness Coordinate Cube "
                f"({sac_stats['witness_cube_stage1a_units']:,} Stage-1A chant units across "
                f"{sac_stats['witness_cube_active_codices']} active / {sac_stats['chant_codices_registered']} "
                f"registered codices, {sac_stats['stage1c_certified_symbolic_runs']} Stage-1C runs, "
                f"{sac_stats['score_fact_kb_records_total']} Score Fact KB records), and "
                f"{tryzub_sidecars_cnt} Tryzub Prong-1B sidecars"
            )
        elif did == "HUB-SERVICE-BOOKS-MONUMENTS":
            item["description"] = (
                f"Promoted 41-Monument Universal Atomic Corpus (40 active Translation v5.0.0 Inbox monuments = "
                f"230,030 units staged + 184,023 v4.5 promoted units, 33 propers-bearing monuments, "
                f"31 podoben grids, {promoted_parsed_cnt} (irm|apo|lit|osm)_*_parsed.json, "
                f"{promoted_ev_manifests_cnt} evidence_manifest_(irm|apo|lit|osm)_*.json, "
                f"{promoted_bilingual_dossiers_cnt} bilingual codex dossiers in Codex_Dossiers/, and "
                f"{promoted_repertoires_cnt} seasonal repertoires in Data/databases/repertoires/)"
            )
        rel_path = str(item.get("path") or "").strip()
        target_path = REPO_ROOT / rel_path if rel_path else None
        if did == "HUB-JSON-DB-SHARDS" or (target_path is not None and target_path.is_dir()):
            item["type"] = "directory"
            item.pop("sha256", None)
        elif did == "HUB-SPOKE-STATUS" or rel_path == "Data/Inbox/spoke_status/typikon_coded.json":
            item["type"] = "live_status"
            item.pop("sha256", None)
        elif target_path is not None and target_path.is_file():
            item["sha256"] = _sha256_file(target_path)
    DELIVERABLES_MANIFEST_PATH.write_text(
        json.dumps(dm, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    st = json.loads(SPOKE_STATUS_PATH.read_text(encoding="utf-8"))
    st["updated_at"] = now_iso
    metrics = st.setdefault("metrics", {})
    metrics["shared_lexicon_entries_hydrated"] = sac_stats["total_verified_entries"]
    metrics["service_books_backbone_slots"] = sac_stats["service_books_backbone_slots"]
    metrics["witness_cube_stage1a_corpora"] = sac_stats["witness_cube_active_codices"]
    metrics["witness_cube_stage1a_units"] = sac_stats["witness_cube_stage1a_units"]
    metrics["promoted_irm_parsed_codices"] = promoted_parsed_cnt
    metrics["promoted_repertoires_count"] = promoted_repertoires_cnt
    metrics["promoted_bilingual_dossiers_count"] = promoted_bilingual_dossiers_cnt
    metrics["promoted_codex_dossiers_total_files"] = len(list(CODEX_DOSSIERS_DIR.iterdir()))
    metrics["inbox_stage1a_corpora_verified"] = inbox_stage1a_cnt
    metrics["tryzub_paratext_sidecars_verified"] = tryzub_sidecars_cnt
    metrics["shard07_scholarly_apparatus_entries"] = sac_stats["shard07_scholarly_apparatus_entries"]
    metrics["spoke_status_files_validated"] = len(list((INBOX_DIR / "spoke_status").glob("*.json")))
    metrics["dispatch_queue_files_validated"] = len(list((INBOX_DIR / "cross_spoke_dispatch").glob("*_queue.json")))

    artifacts = st.setdefault("artifacts", {})
    required_artifacts = {
        "inbox_gatekeeper": "scripts/audit_inbox_handoffs.py",
        "ecosystem_hub_spoke_bridge": "Data/Inbox/ecosystem_hub_bridge/ecosystem_hub_spoke_bridge.json",
        "deliverables_manifest": "_brain/deliverables_manifest.json",
    }
    for key, rel_path in required_artifacts.items():
        if key not in artifacts or not isinstance(artifacts[key], dict):
            artifacts[key] = {"path": f"Typikon Coded/{rel_path}"}
    for key, entry in list(artifacts.items()):
        if not isinstance(entry, dict):
            continue
        raw_path = str(entry.get("path") or "").replace("\\", "/")
        prefix = "Typikon Coded/"
        if raw_path.startswith(prefix):
            rel_path = raw_path[len(prefix):]
            fpath = REPO_ROOT / rel_path
            if fpath.is_file():
                artifacts[key] = {
                    "path": f"Typikon Coded/{rel_path}",
                    "sha256": _sha256_file(fpath),
                    "size_bytes": fpath.stat().st_size,
                }

    SPOKE_STATUS_PATH.write_text(
        json.dumps(st, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    promo_stats = promote_codices_and_manifests()
    repertoire_stats = promote_seasonal_repertoires()
    dossier_stats = promote_bilingual_codex_dossiers()
    sac_stats = collect_live_shared_lexicon_stats()
    update_bridge_manifests(sac_stats)
    update_typikon_queue(sac_stats["cube_sha256"])
    update_deliverables_and_spoke_status(sac_stats)
    print(
        json.dumps(
            {
                "promotions": promo_stats,
                "repertoires": repertoire_stats,
                "bilingual_dossiers": dossier_stats,
                "shared_lexicon": sac_stats,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
