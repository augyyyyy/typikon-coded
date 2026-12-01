#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Campaign v11C Stage-1A & Inbox Cell-Membrane Quarantine (`EVICT_AND_REDO`).

Quarantines tainted `pre-sme03-*-flash-*` paratext sidecars and orphan Stage-1A
ready tickets (whose corpora were evicted by Chant Indexer) into
`_antigravity_cold_evictions/tc_v11_quarantine/`, aligns active `chant_*.ready.json`
tickets with the 42 live untainted `Data/Inbox/*_atomic_chant_corpus.json` files,
and records tainted `DR1_PRE_HYDROGEN_BOOKEND` Translation corpora in `redo_queue.json`.
"""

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

from engine.genome_bridge import (  # noqa: E402
    compute_bytes_sha256,
    is_process_epoch_tainted,
    load_json_bom_safe,
    verify_packet_untainted,
)


def _extract_epoch_label(obj: dict[str, Any]) -> str:
    gme = obj.get("google_model_epoch")
    if isinstance(gme, dict):
        parts = [
            str(gme.get("calibration_bench_id") or "").strip(),
            str(gme.get("model_id") or "").strip(),
            str(gme.get("thinking_tier") or "").strip(),
        ]
        joined = " | ".join(p for p in parts if p)
        if joined:
            return joined
    return str(obj.get("process_epoch") or obj.get("epoch") or "").strip()


def _move_to_quarantine(src: Path, quarantine_root: Path, rel_base: Path) -> dict[str, Any]:
    raw = src.read_bytes()
    sha = compute_bytes_sha256(raw)
    rel = src.relative_to(rel_base)
    dst = quarantine_root / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(raw)
    if compute_bytes_sha256(dst.read_bytes()) != sha:
        raise RuntimeError(f"QUARANTINE_SHA_MISMATCH: {src} -> {dst}")
    src.unlink()
    return {
        "rel_path": rel.as_posix(),
        "quarantine_path": str(dst),
        "sha256": sha,
        "bytes": len(raw),
    }


def _sync_active_chant_tickets(
    inbox_dir: Path,
    pe_dir: Path,
) -> dict[str, int]:
    """Synchronize `chant_*.ready.json` & `chant_omr_*.ready.json` for active untainted corpora."""
    corpora = sorted(inbox_dir.glob("*_atomic_chant_corpus.json"))
    active_slugs: set[str] = set()
    synced = 0
    created = 0
    now_iso = datetime.now(timezone.utc).isoformat()

    for cpath in corpora:
        raw_bytes = cpath.read_bytes()
        sha = compute_bytes_sha256(raw_bytes)
        data = json.loads(raw_bytes.decode("utf-8-sig"))
        slug = str(data.get("storage_slug") or cpath.name.replace("_atomic_chant_corpus.json", "")).strip()
        active_slugs.add(slug)
        codex_id = str(data.get("codex_id") or slug.upper()).strip()
        unit_count = int(data.get("total_units") or len(data.get("units") or data.get("chant_units") or []))
        gme = data.get("google_model_epoch") if isinstance(data.get("google_model_epoch"), dict) else {}
        src_cache = str(data.get("source_cache_file") or f"Chant Indexer/Data/cache/master_incipit_index_{slug}.json")
        src_cache_sha = str(data.get("source_cache_sha256") or "")

        for prefix, ev_type, target_consumer in (
            ("chant_", "CHANT_CORPUS_READY", "Festal Propers Comparisons"),
            ("chant_omr_", "CHANT_OMR_CORPUS_READY", "Chant Laboratory"),
        ):
            tk_path = pe_dir / f"{prefix}{slug}.ready.json"
            if tk_path.is_file():
                tk_obj = load_json_bom_safe(tk_path)
            else:
                tk_obj = {}
                created += 1
            tk_obj.update(
                {
                    "schema_version": str(data.get("schema_version") or "4.0.0"),
                    "event_type": ev_type,
                    "producer_spoke": "Chant Indexer",
                    "target_consumer": target_consumer,
                    "target_consumers": [target_consumer],
                    "codex_id": codex_id,
                    "storage_slug": slug,
                    "yas_num": data.get("yas_num"),
                    "artifact_path": f"Chant Indexer/Data/corpora/{cpath.name}",
                    "atomic_corpus_path": f"Chant Indexer/Data/corpora/{cpath.name}",
                    "artifact_sha256": sha,
                    "atomic_corpus_sha256": sha,
                    "sha256": sha,
                    "unit_count": unit_count,
                    "entry_count": unit_count,
                    "source_cache_file": src_cache,
                    "source_cache_sha256": src_cache_sha,
                    "sgc02_verified": bool(data.get("sgc02_verified", True)),
                    "sgc06_tabula_rasa_verified": bool(data.get("sgc06_tabula_rasa_verified", True)),
                    "google_model_epoch": gme,
                    "verification_tier": str(data.get("verification_tier") or "schema_valid"),
                    "emitted_at_utc": str(tk_obj.get("emitted_at_utc") or now_iso),
                    "status": "READY",
                    "dot_spine_version": str(data.get("dot_spine_version") or "v11a"),
                }
            )
            tk_path.write_text(json.dumps(tk_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            synced += 1

    return {"active_corpora": len(active_slugs), "tickets_synced": synced, "tickets_created": created}


def run_quarantine(
    *,
    pattern: str = "pre-sme03-*-flash-*",
    quarantine_dir: Path,
    redo_queue_path: Path,
) -> dict[str, Any]:
    inbox_dir = REPO_ROOT / "Data" / "Inbox"
    pe_dir = inbox_dir / "pipeline_events"
    paratext_dir = inbox_dir / "chant_paratext"
    quarantine_dir.mkdir(parents=True, exist_ok=True)

    active_chant_slugs = {
        p.name.replace("_atomic_chant_corpus.json", "")
        for p in inbox_dir.glob("*_atomic_chant_corpus.json")
    }

    quarantined_items: list[dict[str, Any]] = []
    redo_entries: list[dict[str, Any]] = []

    # 1. Check Data/Inbox/*_atomic_chant_corpus.json via verify_packet_untainted
    for cpath in sorted(inbox_dir.glob("*_atomic_chant_corpus.json")):
        obj = load_json_bom_safe(cpath)
        epoch_str = _extract_epoch_label(obj)
        ok, reason = verify_packet_untainted(
            {
                "process_epoch": epoch_str,
                "verification_tier": obj.get("verification_tier") or "schema_valid",
            }
        )
        if not ok or is_process_epoch_tainted(epoch_str):
            moved = _move_to_quarantine(cpath, quarantine_dir, REPO_ROOT)
            moved["reason"] = reason
            moved["epoch"] = epoch_str
            quarantined_items.append(moved)
            active_chant_slugs.discard(cpath.name.replace("_atomic_chant_corpus.json", ""))
            redo_entries.append(
                {
                    "kind": "stage1a_chant_corpus",
                    "slug": cpath.name.replace("_atomic_chant_corpus.json", ""),
                    "tainted_epoch": epoch_str,
                    "required_model": "gemini-4-hydrogen-medium",
                    "status": "QUEUED_FOR_REEXTRACTION",
                }
            )

    # 2. Quarantine tainted or orphan Data/Inbox/chant_paratext/*.json
    if paratext_dir.is_dir():
        for pt_path in sorted(paratext_dir.glob("*.json")):
            obj = load_json_bom_safe(pt_path)
            epoch_str = _extract_epoch_label(obj) if isinstance(obj, dict) else ""
            slug = pt_path.name
            for suf in (
                "_epigraphic_and_paratext_corpus.json",
                "_tryzub_facets.json",
                "_concordance_delta.json",
            ):
                if slug.endswith(suf):
                    slug = slug[: -len(suf)]
                    break
            is_tainted = bool(epoch_str and is_process_epoch_tainted(epoch_str))
            is_orphan = slug.startswith(("irm_", "apo_", "lit_", "osm_")) and slug not in active_chant_slugs
            if is_tainted or is_orphan:
                moved = _move_to_quarantine(pt_path, quarantine_dir, REPO_ROOT)
                reason = "TAINTED_PRE_SME03_EPOCH" if is_tainted else "ORPHAN_EVICTED_CODEX_SIDECAR"
                moved["reason"] = reason
                moved["epoch"] = epoch_str
                quarantined_items.append(moved)
                redo_entries.append(
                    {
                        "kind": "chant_paratext_sidecar",
                        "slug": slug,
                        "file": moved["rel_path"],
                        "tainted_epoch": epoch_str or None,
                        "reason": reason,
                        "required_model": "gemini-4-hydrogen-medium",
                        "status": "QUEUED_FOR_REEXTRACTION",
                    }
                )

    # 3. Quarantine orphan Data/Inbox/pipeline_events/chant_*.ready.json tickets
    if pe_dir.is_dir():
        for tk_path in sorted(pe_dir.glob("chant_*.ready.json")):
            tk_obj = load_json_bom_safe(tk_path)
            tk_slug = str(tk_obj.get("storage_slug") or "").strip()
            tk_epoch = _extract_epoch_label(tk_obj)
            if tk_slug not in active_chant_slugs or is_process_epoch_tainted(tk_epoch):
                moved = _move_to_quarantine(tk_path, quarantine_dir, REPO_ROOT)
                moved["reason"] = (
                    "ORPHAN_TICKET_FOR_EVICTED_CORPUS"
                    if tk_slug not in active_chant_slugs
                    else "TAINTED_TICKET_EPOCH"
                )
                moved["epoch"] = tk_epoch
                quarantined_items.append(moved)

    # 4. Sync tickets for remaining active untainted Stage-1A corpora
    ticket_sync_stats = _sync_active_chant_tickets(inbox_dir, pe_dir)

    # 5. Record disqualified DR1_PRE_HYDROGEN_BOOKEND Translation corpora in redo_queue.json
    #    (kept staged until Translation spoke re-extracts on Hydrogen Medium so manifest parity remains intact)
    for m_corpus in sorted(inbox_dir.glob("*/*_atomic_corpus.json")):
        m_obj = load_json_bom_safe(m_corpus)
        ep = _extract_epoch_label(m_obj)
        if is_process_epoch_tainted(ep):
            redo_entries.append(
                {
                    "kind": "translation_monument_corpus",
                    "monument_id": m_obj.get("monument_id") or m_corpus.parent.name,
                    "rel_path": m_corpus.relative_to(REPO_ROOT).as_posix(),
                    "tainted_epoch": ep,
                    "required_model": "gemini-4-hydrogen-medium",
                    "status": "PENDING_TRANSLATION_SPOKE_REEXTRACTION",
                }
            )

    redo_doc = {
        "schema_version": "1.0.0",
        "campaign_id": "campaign_v11c_fleet_eviction_modular_remediation_and_vision",
        "spoke": "Typikon Coded",
        "pattern": pattern,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "quarantined_files_count": len(quarantined_items),
        "redo_queue_count": len(redo_entries),
        "ticket_sync": ticket_sync_stats,
        "quarantined_files": quarantined_items,
        "redo_queue": redo_entries,
    }
    redo_queue_path.parent.mkdir(parents=True, exist_ok=True)
    redo_queue_path.write_text(json.dumps(redo_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {
        "status": "QUARANTINED",
        "quarantined_files_count": len(quarantined_items),
        "redo_queue_count": len(redo_entries),
        "ticket_sync": ticket_sync_stats,
        "redo_queue_path": str(redo_queue_path),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Quarantine tainted Stage-1A references into cold vault + redo_queue.")
    parser.add_argument("--pattern", default="pre-sme03-*-flash-*")
    parser.add_argument("--quarantine-dir", default="_antigravity_cold_evictions/tc_v11_quarantine")
    parser.add_argument("--redo-queue", default="_antigravity_cold_evictions/tc_v11_quarantine/redo_queue.json")
    args = parser.parse_args(argv)

    res = run_quarantine(
        pattern=args.pattern,
        quarantine_dir=(REPO_ROOT / args.quarantine_dir).resolve(),
        redo_queue_path=(REPO_ROOT / args.redo_queue).resolve(),
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
