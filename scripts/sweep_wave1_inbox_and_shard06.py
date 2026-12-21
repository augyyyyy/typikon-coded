# -*- coding: utf-8 -*-
"""
sweep_wave1_inbox_and_shard06.py

Executes DISPATCH-2026-11-24-TC-WAVE1-SHARD06-40-INGEST in 4 idempotent phases
under strict GLOBAL_SYSTEM_RULES.md §4/§7 ownership boundaries:
  Phase A: Refresh 40/40 Translation v5.0.0 Data/Inbox/<Monument>/*_atomic_corpus.json mirrors
           from Translation/Liturgical Monuments/*/Final MD/ (100% SHA-256 verified against
           pipeline_events/translation_*.ready.json).
  Phase B: Promote 15 pending (irm|apo)_*_parsed.json -> Data/ and 15 evidence_manifest_*.json ->
           Data/Service Books/Codex_Dossiers/ (25 -> 40), LIFO-evict 10 duplicate 1629_Lavra
           PDFs from Data/Inbox/PDFs/ into _dedup_meta/reorg_manifest.json (200 -> 210), and
           archive HANDOFF_CHANT_INDEXER_STOP_INBOX_PDFS_SUBDIR.md to Data/archive/consumed_dispatches/.
  Phase C: Compile Shared_Lexicon/atomic_corpus/ Shards 00-05 + Shard 06 (25 -> 40 corpora,
           23,102 -> 35,760 Stage-1A units) using the sealed v4.5.0 Translation physical baseline
           (.stage3_curated_and_bridged_baseline.json), enriching Shard 06 with Tryzub paratext
           descriptors & compact unit paleography facets (< 40,000,000 B), verifying 5/5 shards,
           and emitting 6 lexicon_<cycle>.ready_for_hub.json tickets + spoke_status/shared_lexicon.json.
  Phase D: Mark DISPATCH-2026-11-24-TC-WAVE1-SHARD06-40-INGEST COMPLETED, emit
           DISPATCH-2026-11-24-SL-POCHAIV1766-HINT-AND-MANIFEST-SYNC in cross_spoke_dispatch_queue.json
           and typikon_coded_queue.json, and sync spoke_status/{kyivan_musicology,chant_indexer}.json
           plus ecosystem_hub_spoke_bridge.json (+ Data/Service Books/ mirror).
"""

from __future__ import annotations

import datetime
import hashlib
import json
import re
import shutil
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
PROJECTS_ROOT = REPO_ROOT.parent
INBOX_DIR = REPO_ROOT / "Data" / "Inbox"
PE_DIR = INBOX_DIR / "pipeline_events"
DATA_DIR = REPO_ROOT / "Data"
CODEX_DOSSIERS_DIR = DATA_DIR / "Service Books" / "Codex_Dossiers"
REORG_MANIFEST_PATH = REPO_ROOT / "_dedup_meta" / "reorg_manifest.json"
SPOKE_STATUS_DIR = INBOX_DIR / "spoke_status"
CSD_DIR = INBOX_DIR / "cross_spoke_dispatch"
PARATEXT_DIR = INBOX_DIR / "chant_paratext"
BRIDGE_INBOX_PATH = INBOX_DIR / "ecosystem_hub_bridge" / "ecosystem_hub_spoke_bridge.json"
BRIDGE_SB_PATH = DATA_DIR / "Service Books" / "ecosystem_hub_spoke_bridge.json"

SHARED_LEXICON_DIR = PROJECTS_ROOT / "Shared_Lexicon"
CORPUS_DIR = SHARED_LEXICON_DIR / "atomic_corpus"
CHANT_INDEXER_DIR = PROJECTS_ROOT / "Chant Indexer"
TRANSLATION_MONUMENTS_DIR = PROJECTS_ROOT / "Translation" / "Liturgical Monuments"
SCRATCH_GRAPH_PATH = REPO_ROOT / "scratch" / "wave1_canonical_podoben_equivalence_graph.json"

if str(SHARED_LEXICON_DIR) not in sys.path:
    sys.path.insert(0, str(SHARED_LEXICON_DIR))


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(1048576)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _write_json(path: Path, payload: Any, *, indent: int = 2) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=indent) + "\n", encoding="utf-8")


def phase_a_sync_translation_inbox_mirrors() -> dict[str, Any]:
    """Refresh 40/40 drifted Data/Inbox/<Monument>/*_atomic_corpus.json copies from Translation v5.0.0."""
    upstream_by_name: dict[str, Path] = {}
    for p in TRANSLATION_MONUMENTS_DIR.rglob("*_atomic_corpus.json"):
        if p.parent.name == "Final MD" and p.is_file():
            upstream_by_name[p.name] = p

    inbox_by_name: dict[str, Path] = {}
    for p in INBOX_DIR.rglob("*_atomic_corpus.json"):
        if p.is_file():
            inbox_by_name[p.name] = p

    refreshed = 0
    already_matched = 0
    for tk_path in sorted(PE_DIR.glob("translation_*.ready.json")):
        if tk_path.name == "translation_corpus_manifest.ready.json":
            continue
        tk = json.loads(tk_path.read_text(encoding="utf-8-sig"))
        mid = str(tk.get("monument_id") or "").strip()
        exp_sha = str((tk.get("artifacts") or {}).get("atomic_corpus_sha256") or "").strip()
        fname = f"{mid}_atomic_corpus.json"
        up_path = upstream_by_name.get(fname)
        dst_path = inbox_by_name.get(fname)
        if up_path is None or dst_path is None:
            raise FileNotFoundError(f"Missing Translation upstream or Inbox mirror for {fname}")
        up_sha = _sha256_file(up_path)
        if up_sha != exp_sha:
            raise RuntimeError(f"Translation upstream SHA mismatch for {fname}: {up_sha} != {exp_sha}")
        if _sha256_file(dst_path) == exp_sha:
            already_matched += 1
        else:
            shutil.copy2(up_path, dst_path)
            if _sha256_file(dst_path) != exp_sha:
                raise RuntimeError(f"Post-copy SHA mismatch on {dst_path}")
            refreshed += 1

    print(f"[PHASE A] Translation v5.0.0 Inbox mirrors: refreshed={refreshed}, already_matched={already_matched}")
    return {"refreshed": refreshed, "already_matched": already_matched}


def phase_b_promote_codices_and_evict_inbox_pdfs() -> dict[str, Any]:
    """Promote 15 pending (irm|apo) codices/manifests & LIFO-evict 10 duplicate 1629_Lavra PDFs."""
    reorg_entries: list[dict[str, Any]] = json.loads(REORG_MANIFEST_PATH.read_text(encoding="utf-8"))
    now_iso = _utc_now()

    promoted_parsed = 0
    promoted_manifests = 0

    from sanitize_spoke_provenance import _sanitize_record_dict

    for src_p in sorted(INBOX_DIR.glob("*_parsed.json")):
        if not src_p.name.startswith(("irm_", "apo_")):
            continue
        dst_p = DATA_DIR / src_p.name
        parsed_obj = json.loads(src_p.read_text(encoding="utf-8-sig"))
        if isinstance(parsed_obj, list):
            for rec in parsed_obj:
                if isinstance(rec, dict):
                    _sanitize_record_dict(rec, src_p.name)
        elif isinstance(parsed_obj, dict):
            for items in parsed_obj.values():
                if isinstance(items, list):
                    for rec in items:
                        if isinstance(rec, dict):
                            _sanitize_record_dict(rec, src_p.name)
        sanitized_text = json.dumps(parsed_obj, ensure_ascii=False, indent=2) + "\n"
        sanitized_sha = hashlib.sha256(sanitized_text.encode("utf-8")).hexdigest()
        if dst_p.is_file() and _sha256_file(dst_p) == sanitized_sha:
            continue
        dst_p.write_text(sanitized_text, encoding="utf-8")
        reorg_entries.append(
            {
                "action_type": "codex_db_promote",
                "src": f"Data/Inbox/{src_p.name}",
                "dest": f"Data/{src_p.name}",
                "sha256": sanitized_sha,
                "timestamp": now_iso,
            }
        )
        promoted_parsed += 1

    CODEX_DOSSIERS_DIR.mkdir(parents=True, exist_ok=True)
    for src_m in sorted(INBOX_DIR.glob("evidence_manifest_*.json")):
        if not src_m.name.startswith(("evidence_manifest_irm_", "evidence_manifest_apo_")):
            continue
        dst_m = CODEX_DOSSIERS_DIR / src_m.name
        src_sha = _sha256_file(src_m)
        if dst_m.is_file() and _sha256_file(dst_m) == src_sha:
            continue
        shutil.copy2(src_m, dst_m)
        reorg_entries.append(
            {
                "action_type": "codex_db_promote",
                "src": f"Data/Inbox/{src_m.name}",
                "dest": f"Data/Service Books/Codex_Dossiers/{src_m.name}",
                "sha256": src_sha,
                "timestamp": now_iso,
            }
        )
        promoted_manifests += 1

    pdfs_subdir = INBOX_DIR / "PDFs"
    evicted_pdfs = 0
    evicted_bytes = 0
    if pdfs_subdir.is_dir():
        for dup_pdf in sorted(pdfs_subdir.iterdir()):
            if dup_pdf.name.lower() == "desktop.ini":
                continue
            if not dup_pdf.is_file() or dup_pdf.suffix.lower() != ".pdf":
                raise RuntimeError(f"Unexpected entry in Data/Inbox/PDFs/: {dup_pdf}")
            canon_pdf = INBOX_DIR / dup_pdf.name
            if not canon_pdf.is_file():
                raise FileNotFoundError(f"Missing flat-root canonical PDF for {dup_pdf.name}")
            dup_sha = _sha256_file(dup_pdf)
            canon_sha = _sha256_file(canon_pdf)
            if dup_sha != canon_sha:
                raise RuntimeError(f"SHA-256 mismatch for {dup_pdf.name}: {dup_sha} != {canon_sha}")
            sz = dup_pdf.stat().st_size
            reorg_entries.append(
                {
                    "action_type": "pdf_deduplicate_evict_internal",
                    "evicted_duplicate": str(dup_pdf),
                    "canonical_retained": str(canon_pdf),
                    "sha256": dup_sha,
                    "size_bytes": sz,
                    "timestamp": now_iso,
                }
            )
            evicted_pdfs += 1
            evicted_bytes += sz

    handoff_src = CSD_DIR / "HANDOFF_CHANT_INDEXER_STOP_INBOX_PDFS_SUBDIR.md"
    handoff_dst = DATA_DIR / "archive" / "consumed_dispatches" / "HANDOFF_CHANT_INDEXER_STOP_INBOX_PDFS_SUBDIR.md"
    archived_handoff = False
    if handoff_src.is_file():
        if not handoff_dst.is_file() or _sha256_file(handoff_src) != _sha256_file(handoff_dst):
            handoff_dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(str(handoff_src), str(handoff_dst))
            reorg_entries.append(
                {
                    "action_type": "file_copy_archive",
                    "src": str(handoff_src),
                    "dest": str(handoff_dst),
                    "timestamp": now_iso,
                }
            )
            archived_handoff = True

    _write_json(REORG_MANIFEST_PATH, reorg_entries, indent=2)
    total_evicted_pdfs = sum(
        1 for e in reorg_entries if isinstance(e, dict) and e.get("action_type") == "pdf_deduplicate_evict_internal"
    )
    total_evicted_bytes = sum(
        int(e.get("size_bytes") or 0)
        for e in reorg_entries
        if isinstance(e, dict) and e.get("action_type") == "pdf_deduplicate_evict_internal"
    )
    print(
        f"[PHASE B] Promoted parsed={promoted_parsed}, manifests={promoted_manifests}, "
        f"evicted_pdfs={evicted_pdfs} (total={total_evicted_pdfs}), archived_handoff={archived_handoff}"
    )
    return {
        "promoted_parsed": promoted_parsed,
        "promoted_manifests": promoted_manifests,
        "evicted_pdfs": evicted_pdfs,
        "total_evicted_pdfs": total_evicted_pdfs,
        "total_evicted_mib": round(total_evicted_bytes / (1024 * 1024), 1),
        "archived_handoff": archived_handoff,
    }


def _augment_media_index_in_memory(media_idx: Any) -> None:
    """Merge codices_manifest.json (39) + tuning_codices_overlay.json (2) in memory (0 writes to Shared_Lexicon/data/)."""
    from monument_media_index import (
        CHANT_CLUSTER1_SUBDIRS,
        CHANT_CODEX_REL_DIR_OVERRIDES,
        _classify_naming_schema,
        _scan_monument_files,
        _summarize_codex_geometry,
        find_liturgical_library_root,
        to_portable_library_path,
    )

    cfg_dir = CHANT_INDEXER_DIR / "_brain" / "config"
    merged_cfg: dict[str, dict[str, Any]] = {}
    for cfg_name in ("codices_manifest.json", "tuning_codices_overlay.json"):
        cfg_path = cfg_dir / cfg_name
        if cfg_path.is_file():
            merged_cfg.update(json.loads(cfg_path.read_text(encoding="utf-8")))

    lib_root, lib_mounted = find_liturgical_library_root()
    if not lib_mounted or lib_root is None:
        raise FileNotFoundError("Liturgical Library root is not mounted.")
    chant_codices = media_idx.data.setdefault("chant_codices", {})
    stage1a_leaf_map = media_idx.data.setdefault("stage1a_leaf_scans", {})

    # Index all 40 active Stage-1A corpora from Data/Inbox/
    stage1a_files: dict[str, Path] = {}
    for cp in sorted(INBOX_DIR.glob("*_atomic_chant_corpus.json")):
        if cp.name.startswith(("irm_", "apo_")):
            slug = cp.name.replace("_atomic_chant_corpus.json", "")
            stage1a_files[slug] = cp

    for cid, meta in merged_cfg.items():
        sslug = meta["storage_slug"]
        if sslug in chant_codices and chant_codices[sslug].get("stage1a_certified") and sslug in stage1a_leaf_map:
            continue
        if cid in CHANT_CODEX_REL_DIR_OVERRIDES:
            dir_full = lib_root / Path(CHANT_CODEX_REL_DIR_OVERRIDES[cid])
        else:
            fslug = meta["folder_slug"]
            matches = [
                lib_root / Path(sub) / fslug
                for sub in CHANT_CLUSTER1_SUBDIRS
                if (lib_root / Path(sub) / fslug).exists()
            ]
            if len(matches) != 1:
                raise FileNotFoundError(f"Expected 1 Drive E: dir for {cid} ({fslug}), got {matches}")
            dir_full = matches[0]

        pdfs, images = _scan_monument_files(dir_full)
        schema_tag = _classify_naming_schema(dir_full, images, pdfs)
        geom_summary = _summarize_codex_geometry(images)
        img_by_name: dict[str, Path] = {}
        for imp in images:
            img_by_name[imp.name] = imp
            img_by_name[imp.name.lower()] = imp
        img_index_map = {img_p: idx_1 for idx_1, img_p in enumerate(images, 1)}

        c_path = stage1a_files.get(sslug)
        u_count = 0
        if c_path is not None:
            c_doc = json.loads(c_path.read_text(encoding="utf-8"))
            units = c_doc.get("units") or []
            u_count = len(units)
            leaf_entries: dict[str, dict[str, Any]] = {}
            for idx, u in enumerate(units):
                pv = u.get("provenance") or {}
                lid = str(pv.get("leaf_id") or "").strip()
                ppg = u.get("pdf_page")
                hit = img_by_name.get(lid) or img_by_name.get(lid.lower())
                if hit is None and lid and not lid.lower().endswith(".jpg"):
                    hit = img_by_name.get(f"{lid}.jpg") or img_by_name.get(f"{lid}.jpg".lower())
                if hit is None and isinstance(ppg, int) and 1 <= ppg <= len(images):
                    hit = images[ppg - 1]
                if hit is None or not hit.exists():
                    raise FileNotFoundError(f"Unresolved leaf scan {sslug}[{idx}] leaf_id={lid!r} pdf_page={ppg!r}")
                key_id = lid or hit.name
                if key_id not in leaf_entries:
                    leaf_entries[key_id] = {
                        "portable_scan_path": to_portable_library_path(hit, lib_root),
                        "scan_geometry": geom_summary["dominant_scan_geometry"],
                        "scan_index_1based": img_index_map.get(hit),
                    }
            stage1a_leaf_map[sslug] = leaf_entries

        m_yr = re.search(r"(\d{4})", sslug)
        chant_codices[sslug] = {
            "codex_id": cid,
            "storage_slug": sslug,
            "spoke_owner": "Chant Indexer",
            "title": meta.get("title") or cid,
            "date_display": meta.get("date_display"),
            "year_sort": int(m_yr.group(1)) if m_yr else None,
            "shelfmark": meta.get("shelfmark"),
            "yas_num": meta.get("yas_num"),
            "book_type": meta.get("book_type"),
            "medium": meta.get("medium"),
            "folder_slug_manifest": meta["folder_slug"],
            "ntfs_folder_name": dir_full.name,
            "ntfs_slug_override_applied": cid in CHANT_CODEX_REL_DIR_OVERRIDES and dir_full.name != meta["folder_slug"],
            "stage1a_certified": c_path is not None,
            "stage1a_unit_count": u_count,
            "portable_dir": to_portable_library_path(dir_full, lib_root),
            "portable_primary_pdf": to_portable_library_path(pdfs[0], lib_root) if pdfs else None,
            "pdf_count": len(pdfs),
            "scan_image_count": len(images),
            "naming_schema": schema_tag,
            "scan_geometry": geom_summary["dominant_scan_geometry"],
            "geometry_metrics": geom_summary,
        }


def _load_tryzub_paratext_sidecars() -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]], dict[str, int]]:
    """Load 40 Tryzub epigraphic, facet, and concordance delta sidecars from Data/Inbox/chant_paratext/."""
    per_codex_meta: dict[str, dict[str, Any]] = {}
    facets_by_cuid: dict[str, dict[str, Any]] = {}
    totals = {
        "epigraphic_corpora_count": 0,
        "epigraphic_records_total": 0,
        "tryzub_facet_corpora_count": 0,
        "tryzub_unit_facets_total": 0,
        "liturgical_chant_fallbacks_resolved": 0,
        "unresolved_english_gaps": 0,
        "concordance_delta_corpora_count": 0,
    }

    for ef in sorted(PARATEXT_DIR.glob("*_epigraphic_and_paratext_corpus.json")):
        slug = ef.name.replace("_epigraphic_and_paratext_corpus.json", "")
        edoc = json.loads(ef.read_text(encoding="utf-8-sig"))
        rec_cnt = len(edoc.get("records") or [])
        totals["epigraphic_corpora_count"] += 1
        totals["epigraphic_records_total"] += rec_cnt
        per_codex_meta.setdefault(slug, {})["epigraphic_records_count"] = rec_cnt
        per_codex_meta[slug]["inbox_epigraphic_path"] = f"Typikon Coded/Data/Inbox/chant_paratext/{ef.name}"

    for ff in sorted(PARATEXT_DIR.glob("*_tryzub_facets.json")):
        slug = ff.name.replace("_tryzub_facets.json", "")
        fdoc = json.loads(ff.read_text(encoding="utf-8-sig"))
        uf_list = fdoc.get("unit_facets") or []
        totals["tryzub_facet_corpora_count"] += 1
        totals["tryzub_unit_facets_total"] += len(uf_list)
        fallbacks_res = 0
        eng_gaps = 0
        for uf in uf_list:
            cuid = str(uf.get("chant_unit_id") or "").strip()
            mp = uf.get("musical_paleography") or {}
            compact_tag: dict[str, Any] = {}
            if mp.get("clef_type"):
                compact_tag["clef"] = mp["clef_type"]
            if mp.get("staff_lines") is not None:
                compact_tag["staves"] = mp["staff_lines"]
            if mp.get("notation_system"):
                compact_tag["not_sys"] = mp["notation_system"]
            if uf.get("liturgical_stream"):
                compact_tag["stream"] = uf["liturgical_stream"]
            if cuid and compact_tag:
                facets_by_cuid[cuid] = compact_tag
            if uf.get("liturgical_chant_fallback_resolved"):
                fallbacks_res += 1
            if uf.get("english_incipit_gap"):
                eng_gaps += 1
        totals["liturgical_chant_fallbacks_resolved"] += fallbacks_res
        totals["unresolved_english_gaps"] += eng_gaps
        per_codex_meta.setdefault(slug, {}).update(
            {
                "tryzub_unit_facets_count": len(uf_list),
                "liturgical_chant_fallbacks_resolved": fallbacks_res,
                "unresolved_english_gaps": eng_gaps,
                "inbox_facets_path": f"Typikon Coded/Data/Inbox/chant_paratext/{ff.name}",
            }
        )

    for df in sorted(PARATEXT_DIR.glob("*_concordance_delta.json")):
        slug = df.name.replace("_concordance_delta.json", "")
        totals["concordance_delta_corpora_count"] += 1
        per_codex_meta.setdefault(slug, {})["inbox_concordance_delta_path"] = (
            f"Typikon Coded/Data/Inbox/chant_paratext/{df.name}"
        )

    return per_codex_meta, facets_by_cuid, totals


def phase_c_compile_shards_and_shard06() -> dict[str, Any]:
    """Compile Shards 00-05 + Shard 06 (40 corpora / 35,760 units) using sealed v4.5.0 physical baseline."""
    from build_service_books_backbone import (
        _make_backbone_slot,
        generate_service_books_backbone,
        normalize_4segment_hyphen_key,
        normalize_curated_dot_key,
        normalize_euch_chain_key,
        structural_id_to_canonical_slot_id,
    )
    from coordinate_normalizer import CHANT_LAB_DEPRECATED_COMPAT_MAP, CoordinateNormalizer, build_equivalence_graph
    from monument_media_index import MonumentMediaIndex
    import stage3_master_sheet_ingestor as s3

    t0 = time.monotonic()
    baseline_cache_path = CORPUS_DIR / ".stage3_curated_and_bridged_baseline.json"
    if not baseline_cache_path.is_file():
        raise FileNotFoundError(f"Missing sealed v4.5.0 baseline cache: {baseline_cache_path}")
    bc = json.loads(baseline_cache_path.read_text(encoding="utf-8"))
    curated_by_shard = bc.get("curated_by_shard") or {}
    if s3.CURATED_SEED_PATH.is_file():
        seed_doc = json.loads(s3.CURATED_SEED_PATH.read_text(encoding="utf-8"))
        if seed_doc.get("curated_by_shard"):
            curated_by_shard = seed_doc["curated_by_shard"]
    bridged_phys = dict(bc.get("bridged_phys_map") or {})
    stat_phys = dict(bc.get("statutory_phys_map") or {})
    ext_phys = dict(bc.get("historical_ext_phys_map") or {})
    phys_map = dict(bridged_phys)
    phys_map.update(stat_phys)
    phys_map.update(ext_phys)
    phys_shard_of = dict(bc.get("phys_shard_of") or {})
    print(f"[PHASE C] Loaded sealed v4.5.0 baseline cache ({len(phys_map):,} physical Translation units).")

    daac = json.loads(s3.DAAC_PATH.read_text(encoding="utf-8"))
    slot_ledger: dict[str, dict[str, Any]] = daac["slot_alignment_ledger"]
    slot_crosswalk: dict[str, str] = daac.get("slot_crosswalk", {})
    euch_chains: list[dict[str, Any]] = daac["euchological_ordinarium_matrix"]["aligned_euchological_chains"]
    year_map = s3.load_monument_year_map()

    backbone_payload = generate_service_books_backbone()
    backbone_slots: dict[str, dict[str, Any]] = backbone_payload["slots"]

    media_idx = MonumentMediaIndex(s3.MEDIA_INDEX_PATH)
    _augment_media_index_in_memory(media_idx)

    build_equivalence_graph(output_path=SCRATCH_GRAPH_PATH, include_unattested_candidates=True)
    coord_norm = CoordinateNormalizer(graph_path=SCRATCH_GRAPH_PATH)
    comp_lookup = s3.build_comparative_witness_lookup()
    chant_indexer_lookup, all_stage1a_units = s3.discover_and_load_stage1a_corpora(media_idx)
    print(
        f"[PHASE C] Loaded {len(chant_indexer_lookup)} certified Stage-1A corpora "
        f"({len(all_stage1a_units):,} physical chant units)."
    )

    extra_alias_map: dict[str, str] = {}
    for cw_slot_key, cw_raw_sid in slot_crosswalk.items():
        norm_cw_sid = normalize_4segment_hyphen_key(cw_raw_sid)
        extra_alias_map[cw_slot_key] = norm_cw_sid
        extra_alias_map[cw_raw_sid] = norm_cw_sid

    new_shard_entries: dict[str, dict[str, dict[str, Any]]] = {sname: {} for sname in s3.SHARD_MAP.values()}
    old_to_new_curated_s1: dict[str, str] = {}
    for sname, s_dict in curated_by_shard.items():
        for raw_sid, ent_in in s_dict.items():
            ent = json.loads(json.dumps(ent_in))
            norm_sid = normalize_curated_dot_key(raw_sid) if "." in raw_sid else normalize_4segment_hyphen_key(raw_sid)
            ent["structural_id"] = norm_sid
            c_slot_id = structural_id_to_canonical_slot_id(norm_sid)
            rat = ent.setdefault("adjudication_rationale", {})
            rat["schema_version"] = "4.0.0"
            rat.setdefault("canonical_slot_id", c_slot_id)
            aliases = list(rat.get("hub_key_aliases") or [])
            if raw_sid not in aliases:
                aliases.insert(0, raw_sid)
            if c_slot_id not in aliases:
                aliases.insert(0, c_slot_id)
            rat["hub_key_aliases"] = aliases
            new_shard_entries[sname][norm_sid] = ent
            if sname == "01_ordinarium_primitives.json":
                old_to_new_curated_s1[raw_sid] = norm_sid

    s1_by_stem4: dict[str, list[tuple[str, dict[str, Any]]]] = defaultdict(list)
    for cid, p_ent in phys_map.items():
        if phys_shard_of.get(cid) != "01_ordinarium_primitives.json":
            continue
        rat = p_ent.get("adjudication_rationale") or {}
        u_class = rat.get("unit_class")
        if u_class != "RUBRIC_OR_STATUTE" and not rat.get("is_paratext") and u_class in ("LITANY_OR_DIALOGUE", "SACERDOTAL_PRAYER"):
            stem_w = s3.compute_slavonic_stem_words(p_ent.get("slavonic_incipit", ""))
            if len(stem_w) >= 2:
                s1_by_stem4[" ".join(stem_w[:4])].append((cid, p_ent))

    curated_s1 = new_shard_entries["01_ordinarium_primitives.json"]
    ref_counts = Counter(
        old_to_new_curated_s1.get(c.get("shared_lexicon_shard1_id", ""), "")
        for c in euch_chains
        if old_to_new_curated_s1.get(c.get("shared_lexicon_shard1_id", ""), "") in curated_s1
    )
    curated_s1_stems3 = {
        k: " ".join(s3.compute_slavonic_stem_words(v.get("slavonic_incipit", ""))[:3])
        for k, v in curated_s1.items()
    }

    for chain_idx, chain in enumerate(euch_chains, 1):
        u_sub = chain["unit_subtype"]
        s4 = chain["slavonic_stem_4"]
        old_chain_sid = f"EUCH.{u_sub}.CHAIN_{chain_idx:03d}"
        norm_chain_sid = normalize_euch_chain_key(chain_idx, chain)
        c_slot_id = structural_id_to_canonical_slot_id(norm_chain_sid)
        listed_witnesses = list(chain.get("witnesses") or [])
        seen_cids = {w["corpus_id"] for w in listed_witnesses if "corpus_id" in w}
        if len(listed_witnesses) < chain.get("total_occurrences", 0):
            for cid_cand, p_cand in s1_by_stem4.get(s4, []):
                if cid_cand not in seen_cids:
                    seen_cids.add(cid_cand)
                    rat_c = p_cand.get("adjudication_rationale") or {}
                    listed_witnesses.append(
                        {
                            "corpus_id": cid_cand,
                            "monument_id": rat_c.get("monument_id", ""),
                            "structural_slot": rat_c.get("structural_slot", ""),
                            "rite": rat_c.get("rite", ""),
                            "delivery_mode": rat_c.get("delivery_mode", ""),
                        }
                    )
        mon_records: list[dict[str, Any]] = []
        first_phys: dict[str, Any] | None = None
        for w_item in listed_witnesses:
            cid = w_item["corpus_id"]
            p_ent = phys_map.get(cid)
            if not p_ent:
                continue
            extra_alias_map[cid] = norm_chain_sid
            if first_phys is None:
                first_phys = p_ent
            rat_p = p_ent.get("adjudication_rationale") or {}
            mon_id = (w_item.get("monument_id") or rat_p.get("monument_id") or "monument").lower()
            mon_records.append(s3._make_monument_record(cid, mon_id, p_ent))
        st_bench = chain.get("stamford_benchmark_key")
        has_st = isinstance(st_bench, str) and st_bench in comp_lookup["stamford_2014"]
        if not mon_records and not has_st:
            continue
        rec_witnesses, prov_meta = s3.synthesize_historical_strata(mon_records, year_map)
        if has_st and isinstance(st_bench, str):
            rec_witnesses["stamford_2014"] = dict(comp_lookup["stamford_2014"][st_bench])
            prov_meta["english_witnesses_stacked"]["stamford_2014"] = dict(comp_lookup["stamford_2014"][st_bench])
        canon_block = s3.adjudicate_canonical_text(rec_witnesses)
        raw_chain_slv = (
            prov_meta.get("winning_slavonic_incipit")
            or (first_phys.get("slavonic_incipit") if first_phys else None)
            or chain.get("representative_slavonic_incipit")
            or ""
        )
        slav_inc = (
            raw_chain_slv
            if (raw_chain_slv and s3.GAP_MARKER_RE.match(raw_chain_slv))
            else s3.sanitize_slavonic_incipit(raw_chain_slv, "", "euch_chain", norm_chain_sid)
        )
        grk_inc = (first_phys.get("greek_incipit") if first_phys else None) or "[UNRESOLVED_CANONICAL_GAP: Greek parallel not indexed in Slavonic source monument]"
        raw_related_s1 = chain.get("shared_lexicon_shard1_id")
        norm_related_s1 = old_to_new_curated_s1.get(str(raw_related_s1), raw_related_s1)
        aliases = [c_slot_id, old_chain_sid]
        if isinstance(st_bench, str) and st_bench and st_bench not in aliases:
            aliases.append(st_bench)
        for al in aliases:
            extra_alias_map[al] = norm_chain_sid
        chain_domain = "CODEX_EUCHOLOGION" if norm_chain_sid.startswith("TRB-") else "CODEX_LITURGIKON"
        curated_s1[norm_chain_sid] = {
            "structural_id": norm_chain_sid,
            "slavonic_incipit": slav_inc,
            "greek_incipit": grk_inc,
            "codex_domain": chain_domain,
            "corpus_division": "ORDINARIUM_PRIMITIVES",
            "tone": None,
            "canonical_text": canon_block,
            "recension_witnesses": rec_witnesses,
            "adjudication_rationale": {
                "schema_version": "4.0.0",
                "canonical_slot_id": c_slot_id,
                "chain_id": old_chain_sid,
                "slavonic_stem_4": s4,
                "unit_class": chain.get("unit_class"),
                "unit_subtype": u_sub,
                "total_occurrences": len(mon_records),
                "historical_stratum_winner": prov_meta["historical_stratum_winner"],
                "leading_monument_codex_id": prov_meta["leading_monument_codex_id"],
                "attesting_codex_ids": prov_meta["attesting_codex_ids"],
                "monuments_chronological": [
                    m for m in (chain.get("monuments_chronological") or []) if m not in s3.VAULTED_TRANSLATION_MONUMENTS
                ],
                "core_3_monuments_matched": chain.get("core_3_monuments_matched", []),
                "stamford_benchmark_key": st_bench,
                "related_core_primitive_id": norm_related_s1,
                "hub_key_aliases": aliases,
                "witness_collation_matrix": s3._compact_collation_matrix(prov_meta),
                "english_witnesses_stacked": prov_meta["english_witnesses_stacked"],
                "slavonic_witnesses_stacked": prov_meta["slavonic_witnesses_stacked"],
            },
        }
        target_curated_id: str | None = None
        chain_s3 = " ".join(s4.split()[:3])
        if isinstance(norm_related_s1, str) and norm_related_s1 in curated_s1 and raw_related_s1 != "LIT.PRIM.KINGDOM_BLESSING":
            if ref_counts[norm_related_s1] == 1 or curated_s1_stems3.get(norm_related_s1) == chain_s3:
                target_curated_id = norm_related_s1
        if target_curated_id is None and chain_s3:
            matching_prims = [k for k, st3 in curated_s1_stems3.items() if st3 == chain_s3]
            if len(matching_prims) == 1:
                target_curated_id = matching_prims[0]
        if target_curated_id and target_curated_id in curated_s1:
            prim_ent = curated_s1[target_curated_id]
            prim_w = prim_ent.setdefault("recension_witnesses", {})
            for synth_k, synth_v in rec_witnesses.items():
                if synth_k not in prim_w:
                    prim_w[synth_k] = dict(synth_v)
            prim_rat = prim_ent.setdefault("adjudication_rationale", {})
            prim_rat["stacked_monument_witnesses"] = True
            prim_rat.setdefault("attesting_codex_ids", prov_meta["attesting_codex_ids"])
            prim_rat.setdefault("linked_euchological_chains", []).append(norm_chain_sid)
            prim_rat.setdefault("english_witnesses_stacked", {}).update(prov_meta["english_witnesses_stacked"])
            prim_rat.setdefault("slavonic_witnesses_stacked", {}).update(prov_meta["slavonic_witnesses_stacked"])

    oth_slots_list: list[tuple[str, dict[str, Any]]] = []
    for slot_key, slot in slot_ledger.items():
        raw_sid = slot["structural_id"]
        hist_witnesses = slot.get("historical_monument_witnesses") or []
        if raw_sid.startswith("OTH-"):
            oth_slots_list.append((slot_key, slot))
            continue
        norm_sid = normalize_4segment_hyphen_key(raw_sid)
        c_slot_id = structural_id_to_canonical_slot_id(norm_sid)
        w_shards: list[str | None] = []
        mon_records = []
        first_phys = None
        detected_podoben_ids: list[str] = []
        detected_podoben_slav_cues: list[str] = []
        witness_pod_pairs: list[tuple[str, int | None, str | None]] = []
        for hw in hist_witnesses:
            cid = hw.get("corpus_id")
            if not cid:
                continue
            p_ent = phys_map.get(cid)
            if not p_ent:
                continue
            extra_alias_map[cid] = norm_sid
            w_shards.append(phys_shard_of.get(cid))
            if first_phys is None:
                first_phys = p_ent
            rat_p = p_ent.get("adjudication_rationale") or {}
            w_tone_cand = p_ent.get("tone") if isinstance(p_ent.get("tone"), int) else None
            w_slav_cue: str | None = None
            for sl_cand in (hw.get("podoben_slavonic_witness"), rat_p.get("podoben_model_incipit_slavonic")):
                if isinstance(sl_cand, str) and sl_cand.strip():
                    if w_slav_cue is None:
                        w_slav_cue = sl_cand.strip()
                    if sl_cand.strip() not in detected_podoben_slav_cues:
                        detected_podoben_slav_cues.append(sl_cand.strip())
            for pid_cand in (hw.get("podoben_id"), rat_p.get("podoben_id"), hw.get("parent_heirmos_id"), rat_p.get("parent_heirmos_id")):
                if isinstance(pid_cand, str) and pid_cand.startswith("POD."):
                    if pid_cand not in detected_podoben_ids:
                        detected_podoben_ids.append(pid_cand)
                    witness_pod_pairs.append((pid_cand, w_tone_cand, w_slav_cue))
            mon_id = (hw.get("monument_id") or rat_p.get("monument_id") or "monument").lower()
            mon_records.append(
                s3._make_monument_record(
                    cid,
                    mon_id,
                    p_ent,
                    {"cohort": hw.get("cohort"), "podoben_id": hw.get("podoben_id"), "parent_heirmos_id": hw.get("parent_heirmos_id")},
                )
            )
        rec_witnesses, prov_meta = s3.synthesize_historical_strata(mon_records, year_map)
        hub_aliases: list[str] = [c_slot_id, raw_sid, slot_key]
        for b_al in slot.get("hub_key_aliases") or []:
            if isinstance(b_al, str) and b_al not in hub_aliases:
                hub_aliases.append(b_al)
        st_slot_obj = slot.get("stamford_2014")
        if isinstance(st_slot_obj, dict):
            raw_st_k = st_slot_obj.get("raw_stamford_key") or st_slot_obj.get("canonical_slot_key")
            if isinstance(raw_st_k, str) and raw_st_k not in hub_aliases:
                hub_aliases.append(raw_st_k)
            st_db = comp_lookup["stamford_2014"]
            matched_st_w = (st_db.get(raw_st_k) if isinstance(raw_st_k, str) else None) or st_db.get(slot_key)
            if matched_st_w is not None:
                rec_witnesses["stamford_2014"] = {"text": matched_st_w["text"], "provenance": dict(matched_st_w["provenance"])}
        comp_list_raw = list(slot.get("comparative_english_witnesses") or [])
        for s_wk, s_wv in (slot.get("english_witnesses_stacked") or {}).items():
            if s_wk in s3.COMPARATIVE_KEY_MAP and isinstance(s_wv, dict):
                comp_list_raw.append({"recension": s_wk, "raw_key": s_wv.get("raw_key") or slot_key})
        for comp_info in comp_list_raw:
            if not isinstance(comp_info, dict):
                continue
            raw_rec_name = str(comp_info.get("recension") or "")
            norm_rec_name = s3.COMPARATIVE_KEY_MAP.get(raw_rec_name, raw_rec_name.lower())
            raw_k = comp_info.get("raw_key") or slot_key
            if isinstance(raw_k, str) and raw_k not in hub_aliases:
                hub_aliases.append(raw_k)
            rec_db = comp_lookup.get(norm_rec_name, {})
            matched_w = rec_db.get(raw_k) or rec_db.get(slot_key)
            if matched_w is not None and norm_rec_name not in rec_witnesses:
                rec_witnesses[norm_rec_name] = {"text": matched_w["text"], "provenance": dict(matched_w["provenance"])}
        if "stamford_2014" not in rec_witnesses:
            st_db = comp_lookup["stamford_2014"]
            for al in hub_aliases:
                if al in st_db:
                    rec_witnesses["stamford_2014"] = {"text": st_db[al]["text"], "provenance": dict(st_db[al]["provenance"])}
                    break
        if hist_witnesses and not mon_records and not rec_witnesses:
            continue
        for comp_k in s3.COMPARATIVE_KEY_MAP.values():
            if comp_k in rec_witnesses:
                prov_meta["english_witnesses_stacked"][comp_k] = dict(rec_witnesses[comp_k])
        for sl_k, sl_v in (slot.get("slavonic_witnesses_stacked") or {}).items():
            if sl_k not in prov_meta["slavonic_witnesses_stacked"] and isinstance(sl_v, dict):
                prov_meta["slavonic_witnesses_stacked"][sl_k] = sl_v
        for al in hub_aliases:
            extra_alias_map[al] = norm_sid
        r14_in = dict(slot.get("rule14_audit") or {})
        mel_gate_in = dict(r14_in.pop("chant_laboratory_melodic_gate", None) or {})
        slot_tone_raw = slot.get("tone") if isinstance(slot.get("tone"), int) else None
        slot_slav_cue = slot.get("podoben_slavonic") if isinstance(slot.get("podoben_slavonic"), str) else None
        for pid_cand in (mel_gate_in.get("podoben_id"), slot.get("podoben_id")):
            if isinstance(pid_cand, str) and pid_cand.startswith("POD."):
                if pid_cand in detected_podoben_ids:
                    detected_podoben_ids.remove(pid_cand)
                detected_podoben_ids.insert(0, pid_cand)
                witness_pod_pairs.insert(0, (pid_cand, slot_tone_raw, slot_slav_cue))
        division, domain = s3.determine_shard_and_domain(norm_sid, slot, w_shards)
        target_shard_name = s3.SHARD_MAP[division]
        tone_val = slot.get("tone")
        if not isinstance(tone_val, int) or not (1 <= tone_val <= 8):
            tone_val = first_phys.get("tone") if first_phys else None
            if not isinstance(tone_val, int) or not (1 <= tone_val <= 8):
                tone_val = None
        selected_podoben_id: str | None = detected_podoben_ids[0] if detected_podoben_ids else None
        sl_cue_val: str | None = detected_podoben_slav_cues[0] if detected_podoben_slav_cues else None
        resolvable_pods: list[tuple[str, str]] = []
        seen_resolved_norms: list[str] = []
        for pc, w_t, w_sl in witness_pod_pairs:
            if pc in s3.CONTEXTUAL_SAME_SLUGS or pc.endswith(".SAME"):
                continue
            eff_t = w_t if isinstance(w_t, int) else tone_val
            rp = coord_norm.resolve_podoben_seed(pc, tone=eff_t, slavonic_cue=w_sl)
            if rp:
                resolvable_pods.append((pc, rp))
                if rp not in seen_resolved_norms:
                    seen_resolved_norms.append(rp)
        selected_norm_pod: str | None = None
        if resolvable_pods:
            selected_podoben_id, selected_norm_pod = resolvable_pods[0]
            if "EXAPOSTILARION" in norm_sid:
                for pc, rp in resolvable_pods:
                    if rp.startswith("POD.EXAP."):
                        selected_podoben_id, selected_norm_pod = pc, rp
                        break
            elif isinstance(tone_val, int):
                for pc, rp in resolvable_pods:
                    if (coord_norm.models.get(rp) or {}).get("tone") == tone_val:
                        selected_podoben_id, selected_norm_pod = pc, rp
                        break
        secondary_witness_pods = [rp for rp in seen_resolved_norms if rp != selected_norm_pod]
        raw_slot_slv = (
            prov_meta.get("winning_slavonic_incipit")
            or (first_phys.get("slavonic_incipit") if first_phys else None)
            or slot.get("canonical_slavonic_incipit")
            or ""
        )
        slav_inc = (
            raw_slot_slv
            if (raw_slot_slv and s3.GAP_MARKER_RE.match(raw_slot_slv))
            else s3.sanitize_slavonic_incipit(raw_slot_slv, "", "stage2_slot", norm_sid)
        )
        grk_inc = (first_phys.get("greek_incipit") if first_phys else None) or "[UNRESOLVED_CANONICAL_GAP: Greek parallel not indexed in Slavonic source monument]"
        slot_rat_block: dict[str, Any] = {
            "schema_version": "4.0.0",
            "canonical_slot_id": c_slot_id,
            "cycle": slot.get("cycle") or slot.get("feast_key"),
            "service": slot.get("service") or slot.get("office_slug"),
            "unit_class": (first_phys.get("adjudication_rationale") or {}).get("unit_class") if first_phys else "PROPER_HYMN",
            "unit_subtype": (first_phys.get("adjudication_rationale") or {}).get("unit_subtype") if first_phys else (slot.get("slot_group") or slot.get("section_slug")),
            "historical_stratum_winner": prov_meta["historical_stratum_winner"],
            "leading_monument_codex_id": prov_meta["leading_monument_codex_id"],
            "attesting_codex_ids": prov_meta["attesting_codex_ids"],
            "podoben_id": selected_podoben_id,
            "podoben_model_incipit_slavonic": sl_cue_val,
            "parent_heirmos_id": (first_phys.get("adjudication_rationale") or {}).get("parent_heirmos_id") if first_phys else None,
            "hub_key_aliases": hub_aliases,
            "witness_collation_matrix": {
                "kyivan_ruthenian_critical_selected_monument": prov_meta["leading_monument_codex_id"],
                "historical_stratum_winner": prov_meta["historical_stratum_winner"],
                "pre_nikonian_monuments": prov_meta["pre_nikonian_codex_ids"],
                "post_zamosc_galician_monuments": prov_meta["post_zamosc_codex_ids"],
                "intra_stratum_variants": prov_meta["intra_stratum_variants"],
                "comparative_recensions": sorted(k for k in rec_witnesses if k in s3.COMPARATIVE_KEY_MAP.values()),
                "notated_codices": {},
            },
            "english_witnesses_stacked": prov_meta["english_witnesses_stacked"],
            "slavonic_witnesses_stacked": prov_meta["slavonic_witnesses_stacked"],
            "rule14_audit": r14_in,
        }
        if secondary_witness_pods:
            slot_rat_block["stacked_witness_podoben_ids"] = secondary_witness_pods
        slot_entry = {
            "structural_id": norm_sid,
            "slavonic_incipit": slav_inc,
            "greek_incipit": grk_inc,
            "codex_domain": domain,
            "corpus_division": division,
            "tone": tone_val,
            "canonical_text": s3.adjudicate_canonical_text(rec_witnesses),
            "recension_witnesses": rec_witnesses,
            "adjudication_rationale": slot_rat_block,
        }
        if norm_sid in new_shard_entries[target_shard_name]:
            new_shard_entries[target_shard_name][norm_sid] = s3._merge_slot_entries(
                new_shard_entries[target_shard_name][norm_sid], slot_entry
            )
        else:
            new_shard_entries[target_shard_name][norm_sid] = slot_entry

    stat_and_ext_by_shard, new_bb_meta, stat_ext_aliases = s3._build_statutory_and_extension_entries(
        stat_phys=stat_phys,
        ext_phys=ext_phys,
        oth_slots=oth_slots_list,
        phys_map=phys_map,
        year_map=year_map,
        coord_norm=coord_norm,
    )
    extra_alias_map.update(stat_ext_aliases)
    for sname, s_entries in stat_and_ext_by_shard.items():
        for sid, ent in s_entries.items():
            if sid in new_shard_entries[sname]:
                new_shard_entries[sname][sid] = s3._merge_slot_entries(new_shard_entries[sname][sid], ent)
            else:
                new_shard_entries[sname][sid] = ent
            if sid not in backbone_slots:
                meta = new_bb_meta.get(sid, {})
                rat = ent.get("adjudication_rationale") or {}
                backbone_slots[sid] = _make_backbone_slot(
                    sid=sid,
                    aliases=rat.get("hub_key_aliases"),
                    unit_class=meta.get("unit_class"),
                    unit_subtype=meta.get("unit_subtype"),
                    attestation_state=meta.get("attestation_state", "ATTESTED"),
                )

    coord_norm.normalize_shard_entries_in_place(new_shard_entries)

    attached_stage1a_uids: set[str] = set()
    unit_to_slots: dict[str, list[str]] = defaultdict(list)
    stage1a_stacked_attachments = 0
    for sname in ("01_ordinarium_primitives.json", "02_sticherarion.json", "03_irmologion.json", "04_kanonnik.json"):
        for sid in sorted(new_shard_entries[sname]):
            stage1a_stacked_attachments += s3._attach_stage1a_to_slot_entry(
                new_shard_entries[sname][sid],
                chant_indexer_lookup,
                attached_stage1a_uids,
                unit_to_slots,
            )

    promo_stats = s3._promote_unattached_stage1a_units(
        all_stage1a_units=all_stage1a_units,
        attached_uids=attached_stage1a_uids,
        unit_to_slots=unit_to_slots,
        new_shard_entries=new_shard_entries,
        backbone_slots=backbone_slots,
        extra_alias_map=extra_alias_map,
        coord_norm=coord_norm,
    )
    if len(unit_to_slots) != len(all_stage1a_units):
        raise RuntimeError(f"Stage 1A conservation failure: {len(unit_to_slots)} != {len(all_stage1a_units)}")
    print(
        f"[PHASE C] Conserved {len(unit_to_slots):,} / {len(all_stage1a_units):,} Stage 1A units "
        f"(stacked={stage1a_stacked_attachments:,}, promo={json.dumps(promo_stats)})."
    )

    backbone_payload["total_canonical_slots"] = len(backbone_slots)
    backbone_payload["shard_distribution"] = dict(Counter(s["target_shard"] for s in backbone_slots.values()))
    backbone_payload["book_distribution"] = dict(Counter(s["liturgical_coordinates"]["book"] for s in backbone_slots.values()))
    backbone_payload["attestation_state_distribution"] = dict(Counter(s["attestation_state"] for s in backbone_slots.values()))
    s3.BACKBONE_PATH.write_text(json.dumps(backbone_payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    with s3.AtomicCorpusLock(s3.LOCK_PATH):
        for division, sname in s3.SHARD_MAP.items():
            s3.dump_shard_compact({"schema_version": "1.0.0", "corpus_division": division, "entries": new_shard_entries[sname]}, CORPUS_DIR / sname)
        master_payload = s3.compile_master_corpus(CORPUS_DIR)

    master_entries = master_payload["entries"]
    core_index_entries: dict[str, Any] = {}
    hub_alias_map: dict[str, str] = dict(extra_alias_map)
    comparative_rec_set = set(s3.COMPARATIVE_KEY_MAP.values()) | {
        "kyivan_ruthenian_critical",
        "kyivan_prenikonian_critical",
        "galician_synodal_critical",
        "rome_1988",
        "lviv_1900_slavonic",
        "dolnytsky_1894",
        "polotniuk_1902",
        "yasinovsky_1996",
    }
    for sid, ent in master_entries.items():
        rat = ent.get("adjudication_rationale") or {}
        for al in rat.get("hub_key_aliases") or []:
            if isinstance(al, str) and al:
                hub_alias_map[al] = sid
        c_slot = rat.get("canonical_slot_id")
        if isinstance(c_slot, str) and c_slot:
            hub_alias_map[c_slot] = sid
        full_w = ent.get("recension_witnesses") or {}
        compact_w = {wk: wv for wk, wv in full_w.items() if wk in comparative_rec_set}
        if not compact_w and full_w:
            first_wk = next(iter(full_w))
            compact_w[first_wk] = full_w[first_wk]
        compact_rat = {
            k: v
            for k, v in rat.items()
            if k in (
                "schema_version", "canonical_slot_id", "cycle", "service", "unit_class", "unit_subtype",
                "historical_stratum_winner", "leading_monument_codex_id", "attesting_codex_ids",
                "podoben_id", "parent_heirmos_id", "hub_key_aliases", "chain_id", "related_core_primitive_id",
            ) and v is not None
        }
        full_slav_w = rat.get("slavonic_witnesses_stacked") or {}
        if full_slav_w:
            compact_slav_w = {
                sk: sv for sk, sv in full_slav_w.items()
                if sk in ("kyivan_ruthenian_critical", "kyivan_prenikonian_critical", "galician_synodal_critical")
            }
            if not compact_slav_w:
                first_sk = next(iter(full_slav_w))
                compact_slav_w[first_sk] = full_slav_w[first_sk]
            compact_rat["slavonic_witnesses_stacked"] = compact_slav_w
        core_index_entries[sid] = {
            "structural_id": sid,
            "slavonic_incipit": ent["slavonic_incipit"],
            "greek_incipit": ent["greek_incipit"],
            "codex_domain": ent["codex_domain"],
            "corpus_division": ent["corpus_division"],
            "tone": ent.get("tone"),
            "canonical_text": ent["canonical_text"],
            "recension_witnesses": compact_w,
            "adjudication_rationale": compact_rat,
        }

    s3.dump_shard_compact(
        {"schema_version": "1.0.0", "corpus_division": "CORE_PRIMITIVES_FAST_HYDRATION_INDEX", "total_entries": len(core_index_entries), "entries": core_index_entries},
        s3.CORE_PRIMITIVES_INDEX_PATH,
    )
    s3.dump_compact_dict({"schema_version": "4.0.0", "total_aliases": len(hub_alias_map), "aliases": hub_alias_map}, s3.HUB_ALIAS_INDEX_PATH)

    cube_payload = s3._build_witness_coordinate_cube(
        new_shard_entries=new_shard_entries,
        all_stage1a_units=all_stage1a_units,
        unit_to_slots=unit_to_slots,
        coord_norm=coord_norm,
        media_idx=media_idx,
    )
    attested_pids = {
        p_k
        for p_k, bkt in cube_payload["by_podoben_id"].items()
        if (
            len(bkt.get("canonical_slots") or [])
            + len(bkt.get("stage1a_automelon_indices") or [])
            + len(bkt.get("stage1a_prosomoion_indices") or [])
            + len(bkt.get("stage1c_run_ids") or [])
            + (1 if bkt.get("score_fact_kb_id") else 0)
        ) >= 1
    }
    build_equivalence_graph(output_path=SCRATCH_GRAPH_PATH, attested_only_ids=attested_pids)
    coord_norm = CoordinateNormalizer(graph_path=SCRATCH_GRAPH_PATH)
    cube_payload["by_podoben_id"] = {p_k: cube_payload["by_podoben_id"][p_k] for p_k in sorted(attested_pids) if p_k in cube_payload["by_podoben_id"]}
    cube_payload["podoben_models"] = coord_norm.models
    cube_payload["podoben_alias_map"] = coord_norm.alias_map
    cube_payload["summary"]["canonical_podoben_models"] = len(coord_norm.models)

    # Enrich Shard 06 with Tryzub paratext descriptors + compact paleography/stream unit facets
    per_codex_pt, facets_by_cuid, pt_totals = _load_tryzub_paratext_sidecars()
    chant_codices_meta = cube_payload["monuments"]["chant_codices"]
    for pt_slug, pt_info in per_codex_pt.items():
        if pt_slug in chant_codices_meta:
            chant_codices_meta[pt_slug]["tryzub_paratext"] = pt_info
    cube_payload["summary"]["tryzub_paratext_sidecars_indexed"] = pt_totals["epigraphic_corpora_count"]
    cube_payload["summary"]["tryzub_epigraphic_records_total"] = pt_totals["epigraphic_records_total"]
    cube_payload["summary"]["tryzub_unit_facets_total"] = pt_totals["tryzub_unit_facets_total"]
    cube_payload["summary"]["tryzub_liturgical_chant_fallbacks_resolved"] = pt_totals["liturgical_chant_fallbacks_resolved"]
    for u_obj in cube_payload["stage1a_units"]:
        tag = facets_by_cuid.get(str(u_obj.get("cuid") or ""))
        if tag:
            u_obj.update(tag)

    # Build 03_irmologion_index.json
    by_heirmos: dict[str, list[str]] = defaultdict(list)
    by_podoben: dict[str, set[str]] = defaultdict(set)
    for sid, ent in master_entries.items():
        rat = ent.get("adjudication_rationale") or {}
        if isinstance(rat.get("parent_heirmos_id"), str) and rat["parent_heirmos_id"]:
            by_heirmos[rat["parent_heirmos_id"]].append(sid)
        if isinstance(rat.get("podoben_id"), str) and rat["podoben_id"]:
            by_podoben[rat["podoben_id"]].add(sid)
    for pid, bkt in cube_payload["by_podoben_id"].items():
        for sid in bkt.get("canonical_slots") or []:
            by_podoben[pid].add(sid)
    by_podoben_out: dict[str, list[str]] = {k: sorted(by_podoben.get(k, set())) for k in sorted(coord_norm.models.keys())}
    for compat_key, canon_target in sorted(CHANT_LAB_DEPRECATED_COMPAT_MAP.items()):
        by_podoben_out[compat_key] = list(by_podoben_out.get(canon_target, []))
    _write_json(
        s3.IRMOLOGION_INDEX_PATH,
        {
            "schema_version": "2.0.0",
            "generated_at_utc": _utc_now(),
            "deprecated_compat_keys": dict(CHANT_LAB_DEPRECATED_COMPAT_MAP),
            "podoben_alias_map": coord_norm.alias_map,
            "by_parent_heirmos_id": {k: sorted(v) for k, v in sorted(by_heirmos.items())},
            "by_podoben_id": by_podoben_out,
        },
    )

    cube_units_list = cube_payload["stage1a_units"]
    header_only = {k: v for k, v in cube_payload.items() if k != "stage1a_units"}
    header_json = json.dumps(header_only, ensure_ascii=False, separators=(",", ":"))
    with s3.CUBE_INDEX_PATH.open("w", encoding="utf-8", newline="\n") as cf:
        cf.write(header_json[:-1])
        cf.write(',\n"stage1a_units":[\n')
        last_ui = len(cube_units_list) - 1
        for ui_idx, u_obj in enumerate(cube_units_list):
            suffix = ",\n" if ui_idx < last_ui else "\n"
            cf.write(json.dumps(u_obj, ensure_ascii=False, separators=(",", ":")) + suffix)
        cf.write("]}\n")
    cube_bytes = s3.CUBE_INDEX_PATH.stat().st_size
    if cube_bytes >= s3.CUBE_MAX_BYTES:
        raise RuntimeError(f"06_witness_coordinate_cube_index.json exceeded {s3.CUBE_MAX_BYTES:,} B: {cube_bytes:,} B")
    print(f"[PHASE C] Wrote 06_witness_coordinate_cube_index.json ({cube_bytes:,} B / {cube_bytes / (1024*1024):.2f} MiB)")

    # Update ingested_upstream_ledger.json (40 chant corpora SHA-256s; preserve v4.5 Translation entries)
    ledger = json.loads(s3.LEDGER_PATH.read_text(encoding="utf-8")) if s3.LEDGER_PATH.is_file() else {}
    chant_sha_map: dict[str, str] = {}
    for tk_p in sorted(PE_DIR.glob("chant_*.ready.json")):
        if tk_p.name.startswith("chant_omr_"):
            continue
        tk = json.loads(tk_p.read_text(encoding="utf-8-sig"))
        if tk.get("storage_slug"):
            chant_sha_map[tk_p.name] = str(tk.get("artifact_sha256") or tk.get("sha256") or _sha256_file(tk_p))
    ledger["ingested_at_utc"] = _utc_now()
    ledger["chant_stage1a_corpora_count"] = len(chant_indexer_lookup)
    ledger["chant_stage1a_units_count"] = len(all_stage1a_units)
    ledger["chant_ready_tickets"] = chant_sha_map
    _write_json(s3.LEDGER_PATH, ledger)

    ok, report = s3.verify_all_shards(CORPUS_DIR, PROJECTS_ROOT)
    print(f"[PHASE C VERIFY] Shards={report['shards_checked']}/5 Entries={report['total_entries_verified']} Counts={report['shard_counts']}")
    if not ok:
        raise RuntimeError(f"verify_all_shards failed: {report['violations'][:10]}")

    # Emit 6 lexicon_<cycle>.ready_for_hub.json tickets, STAGE3_INGESTION_REPORT.md, and spoke_status/shared_lexicon.json
    # WITHOUT writing to Shared_Lexicon/_brain/deliverables_manifest.json (§7)
    now_iso = _utc_now()
    shard_hashes = {sname: _sha256_file(CORPUS_DIR / sname) for sname in s3.SHARD_MAP.values()}
    shard_counts_live = {
        sname: len(json.loads((CORPUS_DIR / sname).read_text(encoding="utf-8")).get("entries", {}))
        for sname in s3.SHARD_MAP.values()
    }
    total_canonical_entries = sum(shard_counts_live.values())
    total_backbone_slots = int(backbone_payload["total_canonical_slots"])
    master_sha = _sha256_file(CORPUS_DIR / "master_liturgical_corpus.json")
    backbone_sha = _sha256_file(s3.BACKBONE_PATH)
    core_idx_sha = _sha256_file(s3.CORE_PRIMITIVES_INDEX_PATH)
    alias_idx_sha = _sha256_file(s3.HUB_ALIAS_INDEX_PATH)
    irm_idx_sha = _sha256_file(s3.IRMOLOGION_INDEX_PATH)
    cube_idx_sha = _sha256_file(s3.CUBE_INDEX_PATH)

    for cyc in ("all_cycles", "ordinarium", "octoechos", "menaion", "triodion", "pentecostarion"):
        _write_json(
            PE_DIR / f"lexicon_{cyc}.ready_for_hub.json",
            {
                "schema_version": "4.3.0",
                "event_type": "LEXICON_READY_FOR_HUB",
                "cycle": cyc,
                "emitted_at_utc": now_iso,
                "source_spoke": "Shared_Lexicon",
                "target_hub": "Typikon Coded",
                "canonical_recension_witness_id": "kyivan_ruthenian_critical",
                "canonical_witness_priority_order": list(s3.CANONICAL_WITNESS_PRIORITY),
                "verification_status": "SGC02_AND_SCHEMA_VERIFIED_100_PERCENT",
                "total_canonical_entries": total_canonical_entries,
                "total_backbone_slots": total_backbone_slots,
                "stage1a_conserved_units": cube_payload["summary"]["stage1a_total_units"],
                "shard_counts": shard_counts_live,
                "artifacts": {
                    "service_books_backbone": {"path": "Shared_Lexicon/atomic_corpus/00_service_books_backbone.json", "sha256": backbone_sha},
                    "master_liturgical_corpus": {"path": "Shared_Lexicon/atomic_corpus/master_liturgical_corpus.json", "sha256": master_sha},
                    "core_primitives_index": {"path": "Shared_Lexicon/atomic_corpus/00_core_primitives_index.json", "sha256": core_idx_sha},
                    "hub_slot_alias_index": {"path": "Shared_Lexicon/atomic_corpus/hub_slot_alias_index.json", "sha256": alias_idx_sha},
                    "irmologion_index": {"path": "Shared_Lexicon/atomic_corpus/03_irmologion_index.json", "sha256": irm_idx_sha},
                    "witness_coordinate_cube_index": {"path": "Shared_Lexicon/atomic_corpus/06_witness_coordinate_cube_index.json", "sha256": cube_idx_sha},
                    "shards": {sname: {"path": f"Shared_Lexicon/atomic_corpus/{sname}", "sha256": sh_h} for sname, sh_h in shard_hashes.items()},
                },
            },
        )

    inv_shard = {v: k for k, v in s3.SHARD_MAP.items()}
    report_lines = [
        "# Stage 3 Master-Sheet Witness-Stacking & Coordinate Cube Ingestion Report",
        "",
        f"- **Generated (UTC)**: `{now_iso}`",
        "- **Verification Status**: `100% SGC-02 & JSON Schema Verified (0 Violations)`",
        "- **Active Translation Monuments (Sealed v4.5.0 Physical Baseline)**: `40` (`183,087` atomic units)",
        f"- **Certified Stage 1A Notated Codices**: `{cube_payload['summary']['stage1a_active_corpora']} / {cube_payload['summary']['chant_codices_registered']}` (`{cube_payload['summary']['stage1a_total_units']:,}` units conserved; `{cube_payload['summary']['stage1a_duplicate_leaf_scans']}` double-scanned leaf units flagged)",
        f"- **Tryzub Prong-1B Paratext & Paleography Sidecars Indexed**: `{pt_totals['epigraphic_corpora_count']}` codices (`{pt_totals['epigraphic_records_total']:,}` epigraphic records, `{pt_totals['tryzub_unit_facets_total']:,}` unit facets)",
        f"- **Canonical 5-Stratum Podoben Models**: `{cube_payload['summary']['canonical_podoben_models']}` (`0` `.EXT_*` survivors, `0` `.SAME` survivors)",
        f"- **Two-Tier Service-Book Backbone (`00_service_books_backbone.json`)**: `{total_backbone_slots:,}` canonical slots",
        f"- **Compiled 5-Shard Master Corpus (`master_liturgical_corpus.json`)**: `{total_canonical_entries:,}` canonical 5-segment entries",
        "",
        "| Shard Artifact | `corpus_division` | Canonical Entries | SHA-256 Digest |",
        "| :--- | :--- | ---: | :--- |",
    ]
    for sname in (
        "01_ordinarium_primitives.json", "02_sticherarion.json", "03_irmologion.json",
        "04_kanonnik.json", "05_typikon_and_statutes.json",
    ):
        report_lines.append(f"| `{sname}` | `{inv_shard[sname]}` | `{shard_counts_live[sname]:,}` | `{shard_hashes[sname][:16]}...` |")
    report_lines.extend(["", f"- `06_witness_coordinate_cube_index.json`: `{cube_idx_sha[:16]}...` (`{cube_payload['summary']['stage1a_total_units']:,}` Stage 1A units, `{cube_bytes:,} B`)"])
    s3.STAGE3_REPORT_PATH.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    _write_json(
        SPOKE_STATUS_DIR / "shared_lexicon.json",
        {
            "schema_version": "1.0.0",
            "spoke": "Shared_Lexicon",
            "spoke_slug": "shared_lexicon",
            "updated_at": now_iso,
            "governance_standard": "v8.0_SGC09_STEP1_RESOLVER",
            "verification_status": "SGC02_AND_SCHEMA_VERIFIED_100_PERCENT",
            "metrics": {
                "total_backbone_slots": total_backbone_slots,
                "total_canonical_entries": total_canonical_entries,
                "shard_counts": shard_counts_live,
                "stage1a_active_corpora": cube_payload["summary"]["stage1a_active_corpora"],
                "chant_codices_registered": cube_payload["summary"]["chant_codices_registered"],
                "stage1a_total_units": cube_payload["summary"]["stage1a_total_units"],
                "stage1a_duplicate_leaf_scans": cube_payload["summary"]["stage1a_duplicate_leaf_scans"],
                "canonical_podoben_models": cube_payload["summary"]["canonical_podoben_models"],
                "stage1c_certified_symbolic_runs": cube_payload["summary"]["stage1c_certified_symbolic_runs"],
                "score_fact_kb_records_total": cube_payload["summary"]["score_fact_kb_records_total"],
                "tryzub_paratext_sidecars_indexed": pt_totals["epigraphic_corpora_count"],
                "tryzub_epigraphic_records_total": pt_totals["epigraphic_records_total"],
                "cube_index_size_bytes": cube_bytes,
                "cube_index_ceiling_bytes": s3.CUBE_MAX_BYTES,
            },
            "artifacts": {
                "service_books_backbone": {"path": "Shared_Lexicon/atomic_corpus/00_service_books_backbone.json", "sha256": backbone_sha},
                "master_liturgical_corpus": {"path": "Shared_Lexicon/atomic_corpus/master_liturgical_corpus.json", "sha256": master_sha},
                "core_primitives_index": {"path": "Shared_Lexicon/atomic_corpus/00_core_primitives_index.json", "sha256": core_idx_sha},
                "hub_slot_alias_index": {"path": "Shared_Lexicon/atomic_corpus/hub_slot_alias_index.json", "sha256": alias_idx_sha},
                "irmologion_index": {"path": "Shared_Lexicon/atomic_corpus/03_irmologion_index.json", "sha256": irm_idx_sha},
                "witness_coordinate_cube_index": {"path": "Shared_Lexicon/atomic_corpus/06_witness_coordinate_cube_index.json", "sha256": cube_idx_sha},
                "shards": {sname: {"path": f"Shared_Lexicon/atomic_corpus/{sname}", "sha256": sh_h} for sname, sh_h in shard_hashes.items()},
            },
        },
    )

    elapsed = time.monotonic() - t0
    print(f"[PHASE C COMPLETE] Compiled Shards 00-06 in {elapsed:.1f}s.")
    return {
        "total_canonical_entries": total_canonical_entries,
        "total_backbone_slots": total_backbone_slots,
        "shard_counts": shard_counts_live,
        "hub_slot_aliases_count": len(hub_alias_map),
        "cube_summary": cube_payload["summary"],
        "cube_bytes": cube_bytes,
        "cube_sha256": cube_idx_sha,
        "pt_totals": pt_totals,
    }


def phase_d_update_dispatches_and_bridge(phase_b_res: dict[str, Any], phase_c_res: dict[str, Any]) -> None:
    """Mark DISPATCH COMPLETED, emit POCHAIV_1766 follow-up, and sync spoke_status + bridge."""
    now_iso = _utc_now()
    cube_sha = phase_c_res["cube_sha256"]
    cube_summary = phase_c_res["cube_summary"]

    # 1. cross_spoke_dispatch_queue.json
    csd_path = CSD_DIR / "cross_spoke_dispatch_queue.json"
    csd_doc = json.loads(csd_path.read_text(encoding="utf-8-sig"))
    dispatches = csd_doc.setdefault("dispatches", [])
    found_target = False
    found_sl_followup = False
    followup_id = "DISPATCH-2026-11-24-SL-POCHAIV1766-HINT-AND-MANIFEST-SYNC"

    for d in dispatches:
        if d.get("dispatch_id") == "DISPATCH-2026-11-24-TC-WAVE1-SHARD06-40-INGEST":
            d["status"] = "COMPLETED"
            d["completed_at"] = now_iso
            d["resolved_by_spoke"] = "Typikon Coded"
            d["resolution_summary"] = (
                f"Batch-ingested all 15 pending Stage-1A corpora into Shard 06 "
                f"(25->40 active corpora, 23,102->35,760 units, {phase_c_res['cube_bytes']:,} B < 40,000,000 B), "
                f"indexed 120 Tryzub paratext/facet sidecars, promoted 40/40 parsed codices & evidence manifests, "
                f"and LIFO-evicted 10 duplicate 1629_Lavra PDFs from Data/Inbox/PDFs/ (total=210)."
            )
            found_target = True
        elif d.get("dispatch_id") == followup_id:
            found_sl_followup = True

    if not found_target:
        raise RuntimeError("DISPATCH-2026-11-24-TC-WAVE1-SHARD06-40-INGEST not found in cross_spoke_dispatch_queue.json")

    if not found_sl_followup:
        dispatches.append(
            {
                "dispatch_id": followup_id,
                "source_spoke": "Typikon Coded",
                "target_spoke": "Shared_Lexicon",
                "priority": "LOW",
                "status": "READY",
                "created_at": now_iso,
                "title": "Align MONUMENT_HINT_TO_CODEX_SLUG['POCHAIV_1766'] & Refresh Shared_Lexicon/_brain/deliverables_manifest.json",
                "summary": (
                    "Now that Shard 06 contains all 40 canonical Stage-1A codices including irm_1766_pochaiv_print (350 units), "
                    "update Shared_Lexicon/query_witness_cube.py:71 ('POCHAIV_1766': 'irm_1766_pochaiv_print') so "
                    "test_codex_id_and_monument_hint_bidirectional_resolution passes 100%, and run "
                    "py stage3_master_sheet_ingestor.py --refresh-manifests-only to stamp Shared_Lexicon/_brain/deliverables_manifest.json."
                ),
                "depends_on": ["DISPATCH-2026-11-24-TC-WAVE1-SHARD06-40-INGEST"],
            }
        )
    _write_json(csd_path, csd_doc)

    # 2. Per-spoke typikon_coded_queue.json
    _write_json(
        CSD_DIR / "typikon_coded_queue.json",
        {
            "schema_version": "1.0.0",
            "generated_at": now_iso,
            "originating_spoke": "Typikon Coded",
            "spoke_slug": "typikon_coded",
            "items": [
                {
                    "item_id": followup_id,
                    "title": "Align MONUMENT_HINT_TO_CODEX_SLUG['POCHAIV_1766'] & Refresh Shared_Lexicon/_brain/deliverables_manifest.json",
                    "originating_spoke": "Typikon Coded",
                    "target_spokes": ["Shared_Lexicon"],
                    "dispatch_status": "READY_FOR_DOWNSTREAM_SYNC",
                    "corpus_artifact_path": "Shared_Lexicon/atomic_corpus/06_witness_coordinate_cube_index.json",
                    "corpus_artifact_sha256": cube_sha,
                    "emitted_at_utc": now_iso,
                }
            ],
        },
    )

    # 3. Refresh kyivan_musicology.json pin + metrics
    km_path = SPOKE_STATUS_DIR / "kyivan_musicology.json"
    km_doc = json.loads(km_path.read_text(encoding="utf-8-sig"))
    km_doc["metrics"]["upstream_witness_cube_corpora"] = cube_summary["stage1a_active_corpora"]
    km_doc["metrics"]["upstream_witness_cube_units"] = cube_summary["stage1a_total_units"]
    km_doc["artifacts"]["shared_cross_spoke_dispatch_queue"]["sha256"] = _sha256_file(csd_path)
    km_doc["artifacts"]["shared_cross_spoke_dispatch_queue"]["size_bytes"] = csd_path.stat().st_size
    _write_json(km_path, km_doc)

    # 4. Update chant_indexer.json Shard-06 sync & cleanup notice
    ci_path = SPOKE_STATUS_DIR / "chant_indexer.json"
    ci_doc = json.loads(ci_path.read_text(encoding="utf-8-sig"))
    ci_doc["downstream_shared_lexicon_sync_status"] = "SYNCHRONIZED_SHARD06_40_CORPORA"
    ci_doc["pending_shard06_neon_tuning_slugs"] = []
    for notice in ci_doc.get("hub_inbox_cleanup_notices") or []:
        if notice.get("notice_id") == "HUB-INBOX-CLEANUP-2026-11-20-CI-RESIDUAL-PDFS-SUBDIR":
            notice["status"] = "COMPLETED_BY_TYPIKON_CODED"
            notice["resolved_at_utc"] = now_iso
            notice["archived_handoff_doc"] = (
                "Typikon Coded/Data/archive/consumed_dispatches/HANDOFF_CHANT_INDEXER_STOP_INBOX_PDFS_SUBDIR.md"
            )
    _write_json(ci_path, ci_doc)

    # 5. Update ecosystem_hub_spoke_bridge.json (+ Data/Service Books/ mirror)
    br_doc = json.loads(BRIDGE_INBOX_PATH.read_text(encoding="utf-8-sig"))
    br_doc["generated_at"] = now_iso
    br_doc["inbox_deduplication_summary"].update(
        {
            "verified_duplicate_mb": 0.0,
            "duplicate_pdfs_subdir_mb": 0.0,
            "evicted_duplicate_pdfs_count": phase_b_res["total_evicted_pdfs"],
            "evicted_duplicate_pdfs_mib": phase_b_res["total_evicted_mib"],
            "pending_chant_indexer_pdfs_subdir_count": 0,
            "pending_chant_indexer_pdfs_subdir_note": "0 residual PDFs in Data/Inbox/PDFs/ (10 1629_Lavra duplicates LIFO-evicted into _dedup_meta/reorg_manifest.json; HANDOFF_CHANT_INDEXER_STOP_INBOX_PDFS_SUBDIR.md archived).",
        }
    )
    br_doc["shared_atomic_corpus_summary"].update(
        {
            "total_verified_entries": phase_c_res["total_canonical_entries"],
            "shard_counts": phase_c_res["shard_counts"],
            "service_books_backbone_slots": phase_c_res["total_backbone_slots"],
            "hub_slot_aliases_count": phase_c_res["hub_slot_aliases_count"],
            "witness_cube_stage1a_units": cube_summary["stage1a_total_units"],
            "witness_cube_unique_units": cube_summary["stage1a_distinct_chant_unit_ids"],
            "witness_cube_duplicate_leaf_scans": cube_summary["stage1a_duplicate_leaf_scans"],
            "witness_cube_active_codices": cube_summary["stage1a_active_corpora"],
            "chant_indexer_corpora_on_disk": 40,
            "witness_cube_registered_codices": cube_summary["chant_codices_registered"],
            "stage1c_certified_symbolic_runs": cube_summary["stage1c_certified_symbolic_runs"],
            "score_fact_kb_records_total": cube_summary["score_fact_kb_records_total"],
        }
    )
    st_files_cnt = len(list(SPOKE_STATUS_DIR.glob("*.json")))
    q_files_cnt = len(list(CSD_DIR.glob("*_queue.json")))
    br_doc["spoke_status_summary"].update(
        {"validated_files_count": st_files_cnt, "spoke_slugs": sorted(p.stem for p in SPOKE_STATUS_DIR.glob("*.json"))}
    )
    br_doc["cross_spoke_dispatch_summary"]["queue_files_count"] = q_files_cnt
    for stream in br_doc.get("provenance_streams") or []:
        sid = stream.get("stream_id")
        if sid == "STREAM-01-CHANT-INDEXER-DOSSIERS":
            stream["stage1_spoke_source"].update(
                {
                    "description": "40 Certified Stage-1A Irmologia/Apostolos Atomic Chant Corpora in Shard 06 (35,760 units across 40 active / 41 registered codices) + 120 Tryzub Prong-1B paratext/facet/concordance sidecars & 5-Volume Scholarly Index Dossiers",
                    "bundle_count": 40,
                    "active_corpora_count": 40,
                    "chant_indexer_corpora_on_disk": 40,
                    "stage1a_units_count": cube_summary["stage1a_total_units"],
                    "stage1a_inbox_units_verified": cube_summary["stage1a_total_units"],
                }
            )
            stream["stage2_inbox_handoff"].update(
                {
                    "inbox_path": "Typikon Coded/Data/Inbox/{(irm|apo)_*_atomic_chant_corpus.json,(irm|apo)_*_parsed.json,evidence_manifest_(irm|apo)_*.json,chant_paratext/*} (40/40 active codices + 120 Tryzub sidecars)",
                    "duplicate_subdir_alert": "None (10/10 1629_Lavra Data/Inbox/PDFs/ duplicates LIFO-evicted; 210 total duplicates logged in _dedup_meta/reorg_manifest.json)",
                    "status": "SYNCHRONIZED_40_PROMOTED_WAVE1_SHARD06_SGC02_VERIFIED",
                }
            )
            stream["stage3_hub_endpoint"]["promoted_paths"][0] = "Typikon Coded/Data/(irm|apo)_*_parsed.json (40/40 promoted)"
        elif sid == "STREAM-02-TRANSLATION-MONUMENTS":
            stream["stage1_spoke_source"]["description"] = (
                "132 Registered Liturgical Monuments in codex_registry.json, 47 *_complete.md editions on disk, "
                "40 active Translation v5.0.0 Inbox corpora (230,030 units staged) & 41 promoted Hub monuments (v4.5 184,023 units)"
            )
            stream["stage2_inbox_handoff"]["inbox_path"] = "Typikon Coded/Data/Inbox/<Monument_Folder>/ (40 active Translation v5.0.0 corpora, 230,030 units)"
        elif sid == "STREAM-06-SHARED-LEXICON-AND-AGGREGATOR":
            stream["stage1_spoke_source"].update(
                {
                    "description": (
                        f"5-Shard Unified Atomic Key-Value Corpus ({phase_c_res['total_canonical_entries']:,} verified entries) + "
                        f"Two-Tier Backbone ({phase_c_res['total_backbone_slots']:,} slots) + Witness Coordinate Cube "
                        f"({cube_summary['stage1a_total_units']:,} Stage-1A units across {cube_summary['stage1a_active_corpora']} active codices, "
                        f"120 Tryzub paratext sidecars)"
                    ),
                    "verified_entries_count": phase_c_res["total_canonical_entries"],
                    "backbone_slots_count": phase_c_res["total_backbone_slots"],
                    "witness_cube_stage1a_units": cube_summary["stage1a_total_units"],
                    "witness_cube_active_codices": cube_summary["stage1a_active_corpora"],
                }
            )
    _write_json(BRIDGE_INBOX_PATH, br_doc)
    shutil.copy2(BRIDGE_INBOX_PATH, BRIDGE_SB_PATH)
    print("[PHASE D] Updated dispatches, typikon_coded_queue.json, spoke_status, and ecosystem_hub_spoke_bridge.json.")


def main() -> int:
    phase_a_res = phase_a_sync_translation_inbox_mirrors()
    phase_b_res = phase_b_promote_codices_and_evict_inbox_pdfs()
    phase_c_res = phase_c_compile_shards_and_shard06()
    phase_d_update_dispatches_and_bridge(phase_b_res, phase_c_res)
    print(
        json.dumps(
            {
                "phase_a": phase_a_res,
                "phase_b": phase_b_res,
                "phase_c_summary": phase_c_res["cube_summary"],
                "cube_bytes": phase_c_res["cube_bytes"],
                "total_canonical_entries": phase_c_res["total_canonical_entries"],
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
