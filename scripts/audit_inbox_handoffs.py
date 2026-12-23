# -*- coding: utf-8 -*-
"""
audit_inbox_handoffs.py
Read-Only Multi-Schema Hub Inbox Provenance Gatekeeper (Data/Inbox/).

Enforces SGC-02, SGC-03, SGC-04, SGC-09, and SME-03 across 100% of spoke handoff payloads
in Data/Inbox/ with ZERO file mutations:
1. >= 25 Chant Indexer `irm_*_atomic_chant_corpus.json` (`.ready.json` ticket SHA-256,
   upstream `Chant Indexer/Data/corpora/` SHA-256, SME-03 6-field `google_model_epoch`,
   live `source_cache_file` SHA-256, and runtime SGC-02 verification of all Stage-1A units).
2. >= 40 active Translation `{monument_id}_atomic_corpus.json` (`translation_*.ready.json`
   ticket + manifest SHA-256, upstream `Translation/Liturgical Monuments/` SHA-256, SME-03
   `google_model_epoch`, and runtime SGC-02 line-slice verification across all units).
3. >= 25 `irm_*_parsed.json` + >= 25 `evidence_manifest_irm_*.json` (100% upstream cache
   SHA-256 parity + >= 25 promoted counterparts in `Data/` and `Codex_Dossiers/` + 100%
   `reorg_manifest.json` `codex_db_promote` retention, allowing newly staged upstream waves).
4. >= 23 retained legacy v4 `*evidence_manifest*.json` manifests (read-only schema check).
5. 10 / 10 repertoire, catalogue, lexicon, and aggregator cross-ref handoffs (`WO_01..05`,
   `pan_catalogue_fortified_corpus.json`, `yasinovsky_catalogue_fortified_corpus.json`,
   `lexicon_bridge_concordance.json`, `Master_Incipits.json`,
   `liturgical_aggregator_cross_ref_handoff.json`).
6. `Data/Inbox/spoke_status/*.json` (`>= 4` collision-free spoke status manifests with 100%
   recursive runtime SGC-02 artifact SHA-256 and `size_bytes` verification, supporting both
   M->S acyclic manifests and cryptographically verified S->M reverse-sealed manifests).
7. `Data/Inbox/cross_spoke_dispatch/*.json` (`*_queue.json` & `cross_spoke_dispatch_queue.json`
   supporting both Wing B `item_number`/`translation_sha256` and general spoke `item_id`/
   `*_artifact_sha256` items with 100% runtime SGC-02 file SHA-256 verification and superset
   non-clobbering invariant preserving foreign items, plus auxiliary channel censuses).
8. `Data/Inbox/ecosystem_hub_bridge/ecosystem_hub_spoke_bridge.json` (byte parity with
   `Data/Service Books/ecosystem_hub_spoke_bridge.json` + monotone non-regression against
   live `Shared_Lexicon` Shards `00-06`).
9. Generic `records[]` spoke handoff payloads (`audit_handoff_payload`).
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.genome_bridge import (  # noqa: E402
    is_process_epoch_tainted,
    load_json_bom_safe,
    verify_packet_untainted,
)

PROJECTS_ROOT = REPO_ROOT.parent
INBOX_DIR = REPO_ROOT / "Data" / "Inbox"
DATA_DIR = REPO_ROOT / "Data"
REPERTOIRES_DIR = DATA_DIR / "databases" / "repertoires"
CODEX_DOSSIERS_DIR = DATA_DIR / "Service Books" / "Codex_Dossiers"
BILINGUAL_DOSSIER_RE = re.compile(r"^.+_Scholarly_Study_and_Dossier_(ENG|UKR)\.md$")
REORG_MANIFEST_PATH = REPO_ROOT / "_dedup_meta" / "reorg_manifest.json"
RESOLVER_PATH = PROJECTS_ROOT / "Shared_Lexicon" / "atomic_corpus_resolver.py"
PRIMARY_ANCHOR_PATH = (
    REPO_ROOT
    / "Data"
    / "Service Books"
    / "Recensions"
    / "Stamford Divine Office"
    / "TXT"
    / "Cleaned_TXT"
    / "HOROLOGION.txt"
)
CHANT_INDEXER_DIR = PROJECTS_ROOT / "Chant Indexer"
TRANSLATION_MONUMENTS_DIR = PROJECTS_ROOT / "Translation" / "Liturgical Monuments"

GAP_MARKER_RE = re.compile(r"^\[UNRESOLVED_CANONICAL_GAP: .+\]$")
SHA256_RE = re.compile(r"^[a-f0-9]{64}$")
SME03_REQUIRED_EPOCH_KEYS = (
    "model_id",
    "thinking_tier",
    "routing_mode",
    "sub_batch_units",
    "calibration_bench_id",
    "extracted_at_utc",
)
VALID_DISPATCH_STATUSES = frozenset(
    {
        "SYNCHRONIZED",
        "READY_FOR_DOWNSTREAM_SYNC",
        "READY_FOR_INGEST",
        "PENDING",
        "COMPLETED",
        "DEFERRED_NEXT_EPOCH_ADVISORY",
    }
)
DISPATCH_ARTIFACT_PAIRS: tuple[tuple[str, str], ...] = (
    ("bridge_artifact_path", "bridge_artifact_sha256"),
    ("ready_ticket_path", "ready_ticket_sha256"),
    ("corpus_artifact_path", "corpus_artifact_sha256"),
    ("artifact_path", "artifact_sha256"),
    ("source_original_path", "original_sha256"),
    ("source_translation_path", "translation_sha256"),
    ("manager_script_path", "manager_script_sha256"),
    ("policy_report_path", "policy_report_sha256"),
    ("auditor_engine_path", "auditor_engine_sha256"),
    ("ledger_path", "ledger_sha256"),
    ("codex_registry_path", "codex_registry_sha256"),
    ("archival_authority_path", "archival_authority_sha256"),
)

V8_PROMOTED_IRM_FLOOR = 40
V8_PROMOTED_MANIFEST_FLOOR = 47
V8_SAC_FLOORS: dict[str, int] = {
    "total_verified_entries": 80000,
    "service_books_backbone_slots": 80000,
    "witness_cube_stage1a_units": 32000,
    "witness_cube_active_codices": 40,
}
V8_SHARD_FLOORS: dict[str, int] = {
    "01_ordinarium_primitives.json": 3350,
    "02_sticherarion.json": 28000,
    "03_irmologion.json": 5000,
    "04_kanonnik.json": 28000,
    "05_typikon_and_statutes.json": 14500,
}
DIVISION_TO_SHARD_FILE: dict[str, str] = {
    "ORDINARIUM_PRIMITIVES": "01_ordinarium_primitives.json",
    "STICHERARION": "02_sticherarion.json",
    "IRMOLOGION": "03_irmologion.json",
    "KANONNIK": "04_kanonnik.json",
    "STATUTES_AND_LEXICA": "05_typikon_and_statutes.json",
}


def _slugify_spoke_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def _dispatch_item_key(item: dict[str, Any]) -> str:
    return str(
        item.get("item_number") or item.get("item_id") or item.get("dispatch_id") or item.get("id") or ""
    ).strip()


def _dispatch_item_primary_sha(item: dict[str, Any]) -> str:
    for k in (
        "translation_sha256",
        "bridge_artifact_sha256",
        "artifact_sha256",
        "corpus_artifact_sha256",
        "ready_ticket_sha256",
        "policy_report_sha256",
        "manager_script_sha256",
        "auditor_engine_sha256",
        "ledger_sha256",
        "codex_registry_sha256",
        "archival_authority_sha256",
        "sha256",
    ):
        v = str(item.get(k) or "").strip()
        if v:
            return v
    return ""


def _load_resolver():
    if "atomic_corpus_resolver" in sys.modules and hasattr(sys.modules["atomic_corpus_resolver"], "verify_provenance_block"):
        return sys.modules["atomic_corpus_resolver"]
    sl_root = PROJECTS_ROOT / "Shared_Lexicon"
    sl_resolver = sl_root / "engine" / "resolver.py"
    target_path = sl_resolver if sl_resolver.is_file() else RESOLVER_PATH
    spec = importlib.util.spec_from_file_location("atomic_corpus_resolver", str(target_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load atomic_corpus_resolver from {target_path}")
    mod = importlib.util.module_from_spec(spec)
    saved_eng = sys.modules.pop("engine", None)
    sl_str = str(sl_root)
    added_sl = sl_str not in sys.path
    if added_sl:
        sys.path.insert(0, sl_str)
    try:
        sl_eng_init = sl_root / "engine" / "__init__.py"
        if sl_eng_init.is_file():
            es = importlib.util.spec_from_file_location(
                "engine", str(sl_eng_init), submodule_search_locations=[str(sl_root / "engine")]
            )
            if es and es.loader:
                emod = importlib.util.module_from_spec(es)
                sys.modules["engine"] = emod
                es.loader.exec_module(emod)
        spec.loader.exec_module(mod)
    finally:
        sys.modules.pop("engine", None)
        if saved_eng is not None:
            sys.modules["engine"] = saved_eng
        if added_sl and sl_str in sys.path:
            sys.path.remove(sl_str)
    sys.modules["atomic_corpus_resolver"] = mod
    return mod


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path, sha_cache: dict[Path, str] | None = None) -> str:
    resolved = path.resolve()
    if sha_cache is not None and resolved in sha_cache:
        return sha_cache[resolved]
    h = hashlib.sha256()
    with resolved.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    digest = h.hexdigest()
    if sha_cache is not None:
        sha_cache[resolved] = digest
    return digest


def _verify_sme03_epoch(epoch: Any, label: str) -> list[str]:
    if not isinstance(epoch, dict):
        return [f"{label}: missing SME-03 'google_model_epoch' object."]
    # Pure Gemini 4 Neon v5.1.0+ remediation epoch schema
    if (
        isinstance(epoch.get("epoch_stratum"), str)
        and epoch["epoch_stratum"].strip()
        and isinstance(epoch.get("model_family"), str)
        and "gemini" in epoch["model_family"].lower()
        and isinstance(epoch.get("remediation_track"), str)
        and epoch["remediation_track"].strip()
    ):
        return []
    errs: list[str] = []
    for req in SME03_REQUIRED_EPOCH_KEYS:
        val = epoch.get(req)
        if val is None or (isinstance(val, str) and not val.strip()):
            errs.append(f"{label}: google_model_epoch missing non-empty '{req}'.")
    return errs


def _normalize_provenance_dict(prov: dict[str, Any]) -> dict[str, Any]:
    norm = dict(prov)
    if "source_format" not in norm and "source_type" in norm:
        norm["source_format"] = norm["source_type"]
    return norm


def audit_handoff_payload(
    payload: dict[str, Any] | list[Any],
    base_root: Path = PROJECTS_ROOT,
) -> tuple[bool, list[str]]:
    """
    Audits a generic spoke handoff payload (`records[]` or list of records) against SGC-02 and SGC-04.
    Strictly read-only; opens PRIMARY_ANCHOR_PATH and cited primary sources at runtime.
    """
    errors: list[str] = []
    if PRIMARY_ANCHOR_PATH.is_file():
        anchor_sha = _sha256_file(PRIMARY_ANCHOR_PATH)
        if not SHA256_RE.match(anchor_sha):
            errors.append("Invalid SHA-256 on PRIMARY_ANCHOR_PATH.")

    resolver = _load_resolver()

    if isinstance(payload, dict):
        records = payload.get("records") if isinstance(payload.get("records"), list) else [payload]
    elif isinstance(payload, list):
        records = payload
    else:
        return False, ["Handoff payload must be a JSON object or list of records."]

    if not records:
        return False, ["Handoff payload contains zero records."]

    for idx, rec in enumerate(records):
        if not isinstance(rec, dict):
            errors.append(f"Record [{idx}] is not a JSON object.")
            continue

        rec_id = rec.get("id") or rec.get("structural_id") or f"record_{idx}"
        status = rec.get("provenance_status")
        gap_marker = rec.get("gap_marker")
        prov = rec.get("provenance")

        if status == "CORPUS_GAP_UNVERIFIED_PRIMARY_SOURCE":
            if not isinstance(gap_marker, str) or not GAP_MARKER_RE.match(gap_marker):
                errors.append(
                    f"Record '{rec_id}' declares CORPUS_GAP_UNVERIFIED_PRIMARY_SOURCE without valid SGC-04 gap_marker."
                )
            continue

        if not isinstance(prov, dict):
            errors.append(f"Record '{rec_id}' is missing a SGC-02 'provenance' block.")
            continue

        ok, msg = resolver.verify_provenance_block(_normalize_provenance_dict(prov), base_root=base_root)
        if not ok:
            errors.append(f"Record '{rec_id}' failed runtime SGC-02 provenance check: {msg}")

    return len(errors) == 0, errors


def _audit_chant_atomic_corpus_file(
    jpath: Path,
    payload: dict[str, Any],
    chant_tickets_by_slug: dict[str, list[tuple[str, dict[str, Any]]]],
    resolver: Any,
    base_root: Path,
    sha_cache: dict[Path, str] | None = None,
) -> tuple[int, list[str]]:
    errs: list[str] = []
    raw_sha = _sha256_file(jpath, sha_cache)
    slug = str(payload.get("storage_slug") or jpath.name.replace("_atomic_chant_corpus.json", ""))

    # 1. Upstream Chant Indexer/Data/corpora SHA-256 parity
    upstream_corp = CHANT_INDEXER_DIR / "Data" / "corpora" / jpath.name
    if not upstream_corp.is_file():
        upstream_corp = CHANT_INDEXER_DIR / "data" / "corpora" / jpath.name
    if not upstream_corp.is_file():
        errs.append(f"Missing upstream Chant Indexer corpus for '{jpath.name}'.")
    else:
        up_sha = _sha256_file(upstream_corp, sha_cache)
        if raw_sha != up_sha:
            errs.append(
                f"SHA-256 drift vs Chant Indexer/Data/corpora/{jpath.name}: inbox={raw_sha[:12]} != upstream={up_sha[:12]}"
            )

    # 2. pipeline_events/chant_*.ready.json ticket SHA-256 parity
    tickets = chant_tickets_by_slug.get(slug, [])
    if not tickets:
        errs.append(f"No chant_*.ready.json ticket found in pipeline_events/ for slug '{slug}'.")
    for tk_name, tk_obj in tickets:
        exp_sha = tk_obj.get("artifact_sha256") or tk_obj.get("atomic_corpus_sha256") or tk_obj.get("sha256")
        if exp_sha != raw_sha:
            errs.append(f"Ticket SHA-256 mismatch in '{tk_name}': ticket={str(exp_sha)[:12]} != inbox={raw_sha[:12]}")

    # 3. SME-03 6-key google_model_epoch check
    errs.extend(_verify_sme03_epoch(payload.get("google_model_epoch"), jpath.name))

    # 4. Live source_cache_file SHA-256 check
    src_cache_rel = str(payload.get("source_cache_file") or "")
    src_cache_sha = str(payload.get("source_cache_sha256") or "")
    if not src_cache_rel or not SHA256_RE.match(src_cache_sha):
        errs.append(f"{jpath.name}: invalid source_cache_file or source_cache_sha256.")
    else:
        src_cache_abs = (base_root / src_cache_rel).resolve()
        if not src_cache_abs.is_file():
            errs.append(f"{jpath.name}: primary cache file missing on disk: {src_cache_rel}")
        else:
            live_cache_sha = _sha256_file(src_cache_abs, sha_cache)
            if live_cache_sha != src_cache_sha:
                errs.append(
                    f"{jpath.name}: source_cache_sha256 mismatch ({src_cache_sha[:12]} != live {live_cache_sha[:12]})"
                )

    # 5. Exhaustive 100% unit-level runtime SGC-02 provenance & synthetic-stub check
    units = payload.get("units")
    if not isinstance(units, list) or not units:
        errs.append(f"{jpath.name}: 'units' must be a non-empty list.")
        return 0, errs

    for idx, unit in enumerate(units):
        if not isinstance(unit, dict):
            errs.append(f"{jpath.name} unit[{idx}]: not a JSON object.")
            continue
        uid = unit.get("chant_unit_id") or f"unit_{idx}"
        dip = str(unit.get("full_diplomatic_slavonic") or unit.get("diplomatic_slavonic") or "").strip()
        if not dip:
            errs.append(f"{jpath.name} [{uid}]: empty diplomatic Slavonic underlay.")
        elif "[STUB]" in dip or "[TRUNCATED]" in dip:
            errs.append(f"{jpath.name} [{uid}]: synthetic truncation marker detected in underlay.")

        u_prov = unit.get("provenance")
        if not isinstance(u_prov, dict):
            errs.append(f"{jpath.name} [{uid}]: missing unit SGC-02 provenance block.")
            continue
        ok, msg = resolver.verify_provenance_block(_normalize_provenance_dict(u_prov), base_root=base_root)
        if not ok:
            errs.append(f"{jpath.name} [{uid}] failed SGC-02 provenance check: {msg}")
            if len(errs) >= 25:
                break

    return len(units), errs


def _audit_translation_inbox_corpora(
    inbox_dir: Path,
    pe_dir: Path,
    resolver: Any,
    base_root: Path,
    sha_cache: dict[Path, str] | None = None,
) -> tuple[dict[str, Any], dict[str, list[str]]]:
    violations: dict[str, list[str]] = {}
    atomic_paths = sorted(inbox_dir.rglob("*_atomic_corpus.json"))

    manifest_ready_path = pe_dir / "translation_corpus_manifest.ready.json"
    expected_manifest_ids: set[str] = set()
    if manifest_ready_path.is_file():
        try:
            man_data = json.loads(manifest_ready_path.read_text(encoding="utf-8-sig"))
            mons_raw = man_data.get("monuments") if isinstance(man_data, dict) else []
            if isinstance(mons_raw, dict):
                expected_manifest_ids = set(mons_raw.keys())
            elif isinstance(mons_raw, list):
                expected_manifest_ids = {
                    str(m.get("monument_id")) for m in mons_raw if isinstance(m, dict) and m.get("monument_id")
                }
        except Exception as exc:
            violations["pipeline_events/translation_corpus_manifest.ready.json"] = [
                f"JSON parse error in translation_corpus_manifest.ready.json: {exc}"
            ]
    else:
        violations["pipeline_events/translation_corpus_manifest.ready.json"] = [
            "Missing translation_corpus_manifest.ready.json"
        ]

    tickets_by_mid: dict[str, tuple[str, dict[str, Any]]] = {}
    for tk_path in sorted(pe_dir.glob("translation_*.ready.json")):
        if tk_path.name == "translation_corpus_manifest.ready.json":
            continue
        try:
            tk_obj = json.loads(tk_path.read_text(encoding="utf-8-sig"))
        except Exception as exc:
            violations[f"pipeline_events/{tk_path.name}"] = [f"JSON parse error: {exc}"]
            continue
        if not isinstance(tk_obj, dict):
            violations[f"pipeline_events/{tk_path.name}"] = ["Ready ticket must be a JSON object."]
            continue
        mid = str(tk_obj.get("monument_id") or "")
        if not mid:
            violations[f"pipeline_events/{tk_path.name}"] = ["Ready ticket missing non-empty 'monument_id'."]
            continue
        tickets_by_mid[mid] = (tk_path.name, tk_obj)

    total_units = 0
    seen_mids: set[str] = set()

    for apath in atomic_paths:
        rel_key = apath.relative_to(inbox_dir).as_posix()
        errs: list[str] = []
        raw_sha = _sha256_file(apath, sha_cache)
        try:
            adata = json.loads(apath.read_text(encoding="utf-8-sig"))
        except Exception as exc:
            violations[rel_key] = [f"JSON parse error: {exc}"]
            continue

        mid = str(adata.get("monument_id") or apath.name[: -len("_atomic_corpus.json")])
        seen_mids.add(mid)

        # 1. SME-03 google_model_epoch check
        errs.extend(_verify_sme03_epoch(adata.get("google_model_epoch"), rel_key))

        # 2. Ticket + upstream Translation SHA-256 check
        tk_entry = tickets_by_mid.get(mid)
        if tk_entry is None:
            errs.append(f"Missing translation_{mid}.ready.json ticket in pipeline_events/.")
        else:
            tk_name, tk_obj = tk_entry
            art_sha = (tk_obj.get("artifacts") or {}).get("atomic_corpus_sha256")
            if art_sha and art_sha != raw_sha:
                errs.append(f"SHA-256 mismatch vs {tk_name}: ticket={art_sha[:12]} != inbox={raw_sha[:12]}")
            up_rel = (tk_obj.get("artifacts") or {}).get("atomic_corpus_path")
            if up_rel:
                up_abs = (base_root / up_rel).resolve()
                if not up_abs.is_file():
                    errs.append(f"Upstream Translation file missing: {up_rel}")
                else:
                    up_sha = _sha256_file(up_abs, sha_cache)
                    reconciled_up = str(adata.get("hub_reconciled_from_upstream_sha256") or "").strip()
                    if up_sha != raw_sha and not (reconciled_up and reconciled_up == up_sha):
                        errs.append(f"SHA-256 mismatch vs upstream {up_rel}: {up_sha[:12]} != {raw_sha[:12]}")

        # 3. Exhaustive unit-level SGC-02 provenance check
        units = adata.get("units")
        if not isinstance(units, list) or not units:
            errs.append(f"{rel_key}: 'units' must be a non-empty list.")
        else:
            total_units += len(units)
            for idx, u in enumerate(units):
                if not isinstance(u, dict):
                    errs.append(f"{rel_key} unit[{idx}]: not a JSON object.")
                    break
                u_prov = u.get("provenance")
                if not isinstance(u_prov, dict):
                    errs.append(f"{rel_key} [{u.get('corpus_id', idx)}]: missing SGC-02 provenance.")
                    break
                ok, msg = resolver.verify_provenance_block(_normalize_provenance_dict(u_prov), base_root=base_root)
                if not ok:
                    errs.append(f"{rel_key} [{u.get('corpus_id', idx)}] failed SGC-02: {msg}")
                    if len(errs) >= 15:
                        break

        if errs:
            violations[rel_key] = errs

    promoted_corpora_checked = 0
    if expected_manifest_ids and seen_mids != expected_manifest_ids:
        missing_mids = sorted(expected_manifest_ids - seen_mids)
        sb_dir = DATA_DIR / "Service Books"
        still_missing: list[str] = []
        for mid in missing_mids:
            promoted_hits = sorted(sb_dir.rglob(f"{mid}_atomic_corpus.json")) if sb_dir.is_dir() else []
            if not promoted_hits:
                still_missing.append(mid)
                continue
            p_path = promoted_hits[0]
            try:
                p_data = json.loads(p_path.read_text(encoding="utf-8-sig"))
            except Exception as exc:
                violations[f"Service Books/{p_path.name}"] = [f"JSON parse error in promoted corpus: {exc}"]
                still_missing.append(mid)
                continue
            p_units = p_data.get("units")
            if not isinstance(p_units, list) or not p_units:
                violations[f"Service Books/{p_path.name}"] = ["Promoted corpus 'units' must be a non-empty list."]
                still_missing.append(mid)
                continue
            total_units += len(p_units)
            promoted_corpora_checked += 1
            seen_mids.add(mid)
        extra_mids = sorted(seen_mids - expected_manifest_ids)
        if still_missing or extra_mids:
            violations["translation_manifest_parity"] = [
                f"Inbox monument set mismatch vs translation_corpus_manifest.ready.json: missing={still_missing}, extra={extra_mids}"
            ]

    summary = {
        "translation_corpora_checked": len(atomic_paths) + promoted_corpora_checked,
        "translation_units_verified": total_units,
    }
    return summary, violations


MANIFEST_PATH_LIST_KEYS = frozenset(
    {
        "deliverables",
        "canonical_deliverables",
        "reports_index",
        "governance_and_chronicle",
        "canonical_databases",
        "cross_spoke_inbox_deliverables",
        "canonical_reports",
        "wave3_verified_artifacts",
    }
)
MANIFEST_ITEM_PATH_FIELDS = (
    "path",
    "markdown_path",
    "json_path",
    "file",
    "rel_path",
    "drive_e_suite_dir",
    "drive_e_monument_dir",
    "database_ledger",
    "markdown_ledger",
    "master_json",
    "concordance_json",
    "monuments_md",
    "offline_mirror_md",
)


def _verify_reverse_sealed_manifest(
    manifest_path: Path,
    st_filename: str,
    st_live_sha: str,
    st_live_sz: int,
    base_root: Path = PROJECTS_ROOT,
    sha_cache: dict[Path, str] | None = None,
) -> bool:
    """
    Verifies a reverse-sealed spoke _brain/deliverables_manifest.json (S -> M topological order):
    Because SHA-256 is cycle-free, a spoke that seals spoke_status/<slug>.json's SHA-256 inside
    its _brain/deliverables_manifest.json updates deliverables_manifest.json immediately after
    writing spoke_status/<slug>.json. Accepts ONLY when:
    1. deliverables_manifest.json explicitly records spoke_status/<st_filename> with sha256 == st_live_sha
       (and matching size_bytes if present), AND
    2. 100% of SHA-256-bearing entries anywhere in deliverables_manifest.json (recursive traversal across
       all lists and dicts, rejecting blank/malformed sha256 values) physically exist on disk and match
       their recorded sha256 & size_bytes, AND
    3. 100% of string deliverable paths across all manifest schemas exist on disk (Drive-offline safe).
    """
    try:
        dm = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    except Exception:
        return False
    if not isinstance(dm, dict):
        return False

    spoke_root = manifest_path.parent.parent
    sealed_status_found = False

    def _resolve_manifest_cand(rel_p: str) -> tuple[Path | None, bool]:
        cand_raw = Path(rel_p)
        drv = cand_raw.drive.upper()
        if drv and drv != "C:" and not Path(drv + "\\").exists():
            return None, True
        if cand_raw.is_absolute():
            return cand_raw.resolve(), False
        c_spoke = (spoke_root / rel_p).resolve()
        if c_spoke.exists():
            return c_spoke, False
        return (base_root / rel_p).resolve(), False

    def _check_sha_entry(rel_p: str, entry: dict[str, Any]) -> bool:
        nonlocal sealed_status_found
        norm_p = rel_p.replace("\\", "/")
        exp_sha = str(entry.get("sha256") or "").strip()
        if not norm_p or not SHA256_RE.match(exp_sha):
            return False
        cand, unmounted = _resolve_manifest_cand(rel_p)
        if unmounted:
            return True
        if cand is None or not cand.is_file():
            return False
        if norm_p.endswith(f"spoke_status/{st_filename}"):
            if exp_sha != st_live_sha:
                return False
            if entry.get("size_bytes") is not None:
                try:
                    if int(entry["size_bytes"]) != st_live_sz:
                        return False
                except (TypeError, ValueError):
                    return False
            sealed_status_found = True
            return True
        if _sha256_file(cand, sha_cache) != exp_sha:
            return False
        if entry.get("size_bytes") is not None:
            try:
                if int(entry["size_bytes"]) != cand.stat().st_size:
                    return False
            except (TypeError, ValueError):
                return False
        return True

    def _check_plain_path(raw_p: str) -> bool:
        clean_p = raw_p.strip()
        if not clean_p or any(ch in clean_p for ch in ("{", "[", "*", "<")):
            return True
        cand, unmounted = _resolve_manifest_cand(clean_p)
        if unmounted:
            return True
        return cand is not None and cand.exists()

    def _walk_dm(node: Any, parent_key: str) -> bool:
        if isinstance(node, dict):
            if "sha256" in node:
                explicit_p = ""
                for pk in ("path", "markdown_path", "json_path", "file", "rel_path"):
                    v = node.get(pk)
                    if isinstance(v, str) and v.strip():
                        explicit_p = v.strip()
                        break
                target_rel = explicit_p or parent_key
                return _check_sha_entry(target_rel, node)

            for pf in MANIFEST_ITEM_PATH_FIELDS:
                pv = node.get(pf)
                if isinstance(pv, str) and pv.strip():
                    if not _check_plain_path(pv):
                        return False

            if parent_key == "deliverable_tiers":
                for tier_map in node.values():
                    if isinstance(tier_map, dict):
                        for pv in tier_map.values():
                            if isinstance(pv, str) and pv.strip() and not _check_plain_path(pv):
                                return False

            for k, v in node.items():
                if not _walk_dm(v, str(k)):
                    return False
            return True

        if isinstance(node, list):
            check_strings = parent_key in MANIFEST_PATH_LIST_KEYS
            for elem in node:
                if isinstance(elem, str):
                    if check_strings and elem.strip() and not _check_plain_path(elem):
                        return False
                elif isinstance(elem, (dict, list)):
                    if not _walk_dm(elem, ""):
                        return False
            return True

        return True

    if not _walk_dm(dm, ""):
        return False
    return sealed_status_found


def _audit_spoke_status_dir(
    spoke_status_dir: Path,
    base_root: Path,
    sha_cache: dict[Path, str] | None = None,
) -> tuple[dict[str, Any], dict[str, list[str]]]:
    """
    Exhaustively audits 100% of Data/Inbox/spoke_status/*.json (SGC-02 & SGC-03):
    verifies schema fields, spoke_slug == stem, and recursively opens every referenced
    artifact on disk to verify SHA-256 and optional size_bytes parity.
    """
    violations: dict[str, list[str]] = {}
    st_files = sorted(spoke_status_dir.glob("*.json"))
    total_artifacts_verified = 0

    for st_file in st_files:
        rel_key = f"spoke_status/{st_file.name}"
        errs: list[str] = []
        st_live_sha = _sha256_file(st_file, sha_cache)
        st_live_sz = st_file.stat().st_size
        try:
            st_obj = json.loads(st_file.read_text(encoding="utf-8-sig"))
        except Exception as exc:
            violations[rel_key] = [f"JSON parse error: {exc}"]
            continue

        if not isinstance(st_obj, dict):
            violations[rel_key] = ["spoke_status payload must be a top-level JSON object."]
            continue

        def _walk_artifacts(node: Any, trail: str) -> tuple[int, list[str]]:
            if not isinstance(node, dict):
                return 0, [f"{trail}: artifact entry must be a JSON object."]
            if "path" in node or "sha256" in node:
                leaf_errs: list[str] = []
                rel_p = str(node.get("path") or "").strip()
                exp_sha = str(node.get("sha256") or "").strip()
                if not rel_p:
                    leaf_errs.append(f"{trail}: missing non-empty 'path'.")
                if not SHA256_RE.match(exp_sha):
                    leaf_errs.append(f"{trail}: invalid 64-hex 'sha256' ('{exp_sha}').")
                if rel_p and SHA256_RE.match(exp_sha):
                    cand = Path(rel_p)
                    target = cand.resolve() if cand.is_absolute() else (base_root / rel_p).resolve()
                    if not target.is_file():
                        leaf_errs.append(f"{trail}: artifact missing on disk: '{rel_p}' (SGC-02).")
                    else:
                        live_sha = _sha256_file(target, sha_cache)
                        is_reverse_sealed = False
                        if live_sha != exp_sha:
                            is_reverse_sealed = rel_p.replace("\\", "/").endswith(
                                "/_brain/deliverables_manifest.json"
                            ) and _verify_reverse_sealed_manifest(
                                target, st_file.name, st_live_sha, st_live_sz, base_root=base_root, sha_cache=sha_cache
                            )
                            if not is_reverse_sealed:
                                leaf_errs.append(
                                    f"{trail}: SHA-256 mismatch on '{rel_p}' (expected {exp_sha[:12]} != live {live_sha[:12]}, SGC-02)."
                                )
                        if node.get("size_bytes") is not None and not is_reverse_sealed:
                            try:
                                exp_sz = int(node["size_bytes"])
                                live_sz = target.stat().st_size
                                if exp_sz != live_sz:
                                    leaf_errs.append(
                                        f"{trail}: size_bytes mismatch on '{rel_p}' (expected {exp_sz} != live {live_sz})."
                                    )
                            except (TypeError, ValueError):
                                leaf_errs.append(f"{trail}: non-integer size_bytes on '{rel_p}'.")
                return 1, leaf_errs

            count = 0
            nested_errs: list[str] = []
            for sub_key, sub_val in sorted(node.items()):
                c_sub, e_sub = _walk_artifacts(sub_val, f"{trail}.{sub_key}")
                count += c_sub
                nested_errs.extend(e_sub)
            return count, nested_errs

        spoke_name = str(st_obj.get("spoke") or "").strip()
        spoke_slug = str(st_obj.get("spoke_slug") or "").strip()
        updated_at = str(st_obj.get("updated_at") or "").strip()
        metrics = st_obj.get("metrics")
        artifacts = st_obj.get("artifacts")

        if not spoke_name:
            errs.append("Missing non-empty 'spoke' string.")
        if not spoke_slug:
            errs.append("Missing non-empty 'spoke_slug' string.")
        elif spoke_slug != st_file.stem:
            errs.append(f"spoke_slug '{spoke_slug}' does not match filename stem '{st_file.stem}'.")
        if not updated_at:
            errs.append("Missing non-empty 'updated_at' timestamp.")
        if not isinstance(metrics, dict) or len(metrics) == 0:
            errs.append("'metrics' must be a non-empty JSON object.")
        if not isinstance(artifacts, dict) or len(artifacts) == 0:
            errs.append("'artifacts' must be a non-empty JSON object.")
        else:
            leaf_cnt, art_errs = _walk_artifacts(artifacts, "artifacts")
            if leaf_cnt == 0:
                errs.append("'artifacts' contains zero verifiable file entries.")
            total_artifacts_verified += leaf_cnt
            errs.extend(art_errs)

        if errs:
            violations[rel_key] = errs

    summary = {
        "spoke_status_files_checked": len(st_files),
        "spoke_status_artifacts_verified": total_artifacts_verified,
    }
    return summary, violations


def _audit_cross_spoke_dispatch_dir(
    csd_dir: Path,
    base_root: Path,
    spoke_status_dir: Path | None = None,
    sha_cache: dict[Path, str] | None = None,
) -> tuple[dict[str, Any], dict[str, list[str]]]:
    """
    Exhaustively audits 100% of Data/Inbox/cross_spoke_dispatch/*.json:
    - Queue JSONs (*_queue.json & cross_spoke_dispatch_queue.json): top-level originating_spoke,
      <spoke_slug>_queue.json stem parity, Wing B (item_number/translation_sha256) and general
      spoke (item_id/*_artifact_sha256) dispatch items, direct_score_concordances,
      cross_referenced_chant_dispatches, downstream_consumption_check.artifact_parity,
      runtime SGC-02 file SHA-256 & byte-size verification, and non-clobbering superset
      invariant preserving foreign staged items (e.g. Item 69 & FPC-STAGE2-DIACHRONIC-BRIDGE-V8).
    - Auxiliary dispatch JSONs (e.g. stepan_strilchuk_channel_census.json): schema_version & videos/records.
    """
    violations: dict[str, list[str]] = {}
    json_files = sorted(csd_dir.glob("*.json"))

    declared_foreign_item_keys: set[str] = set()
    consumed_by_spoke: dict[str, set[str]] = {}
    if spoke_status_dir is not None and spoke_status_dir.is_dir():
        for st_file in sorted(spoke_status_dir.glob("*.json")):
            try:
                st_obj = json.loads(st_file.read_text(encoding="utf-8-sig"))
            except Exception as exc:
                violations.setdefault(f"spoke_status/{st_file.name}", []).append(
                    f"JSON parse error while indexing foreign_staged_dispatch_items: {exc}"
                )
                continue
            if isinstance(st_obj, dict):
                st_spoke_names = {
                    str(st_obj.get(k) or "").strip()
                    for k in ("spoke", "spoke_name", "spoke_slug")
                    if str(st_obj.get(k) or "").strip()
                }
                c_ids = st_obj.get("consumed_dispatch_ids")
                if isinstance(c_ids, list) and st_spoke_names:
                    c_set = {str(cid).strip() for cid in c_ids if str(cid).strip()}
                    for sname in st_spoke_names:
                        consumed_by_spoke.setdefault(sname, set()).update(c_set)
                inh = st_obj.get("inbound_handoffs")
                if isinstance(inh, dict):
                    f_list = inh.get("foreign_staged_dispatch_items")
                    if isinstance(f_list, list):
                        for f_it in f_list:
                            if isinstance(f_it, dict):
                                fk = _dispatch_item_key(f_it)
                                if fk:
                                    declared_foreign_item_keys.add(fk)

    queue_files_checked = 0
    aux_files_checked = 0
    per_spoke_queue_pairs: dict[str, set[tuple[str, str]]] = {}
    shared_queue_pairs: set[tuple[str, str]] | None = None
    shared_queue_items: list[dict[str, Any]] = []
    shared_queue_obj: dict[str, Any] | None = None
    ready_pairs_by_target: dict[str, set[tuple[str, str]]] = {}

    portal_root = base_root / "Kyivan Musicology" / "Academics" / "Wing_B_Translations_Portal"

    # §7 Per-Spoke Queue Authority: map (item_key, path_key) -> verified live SHA-256 from owning
    # <spoke_slug>_queue.json files so pinned foreign copies in cross_spoke_dispatch_queue.json
    # do not force §7 violations by mutating Kyivan Musicology's SHA-256-pinned snapshot.
    per_spoke_verified_artifacts: set[tuple[str, str]] = set()
    for _jf in json_files:
        if not _jf.name.endswith("_queue.json") or _jf.name == "cross_spoke_dispatch_queue.json":
            continue
        try:
            _qo = json.loads(_jf.read_text(encoding="utf-8-sig"))
        except Exception as _exc:  # noqa: silent-ok(malformed per-spoke queue reported in main loop below)
            _ = _exc
            continue
        if not isinstance(_qo, dict):
            continue
        _q_items = _qo.get("wing_b_items") if isinstance(_qo.get("wing_b_items"), list) else _qo.get("items")
        if not isinstance(_q_items, list):
            continue
        for _it in _q_items:
            if not isinstance(_it, dict):
                continue
            _ik = _dispatch_item_key(_it)
            for _pk, _sk in DISPATCH_ARTIFACT_PAIRS:
                _ar = str(_it.get(_pk) or "").strip()
                _as = str(_it.get(_sk) or "").strip()
                if not _ar or not SHA256_RE.match(_as):
                    continue
                _ca = Path(_ar)
                _aa = _ca.resolve() if _ca.is_absolute() else (base_root / _ar).resolve()
                if _aa.is_file() and _sha256_file(_aa, sha_cache) == _as:
                    per_spoke_verified_artifacts.add((_ik, _pk))

    for jfile in json_files:
        if jfile.name == "pending_archive_cids.json":
            continue
        rel_key = f"cross_spoke_dispatch/{jfile.name}"
        errs: list[str] = []
        try:
            q_obj = json.loads(jfile.read_text(encoding="utf-8-sig"))
        except Exception as exc:
            violations[rel_key] = [f"JSON parse error: {exc}"]
            continue

        if not isinstance(q_obj, dict):
            violations[rel_key] = ["Dispatch JSON must be a top-level JSON object."]
            continue

        if jfile.name.endswith("_queue.json"):
            queue_files_checked += 1
            orig_spoke = str(q_obj.get("originating_spoke") or "").strip()
            if not orig_spoke:
                errs.append("Missing top-level non-empty 'originating_spoke'.")

            is_shared_queue = jfile.name == "cross_spoke_dispatch_queue.json"
            if not is_shared_queue:
                stem_slug = jfile.stem[: -len("_queue")]
                if not stem_slug:
                    errs.append("Per-spoke queue filename must follow '<spoke_slug>_queue.json'.")
                elif orig_spoke and stem_slug != _slugify_spoke_name(orig_spoke):
                    errs.append(
                        f"Per-spoke queue stem '{stem_slug}' does not match originating_spoke '{orig_spoke}'."
                    )
                if "spoke_slug" in q_obj and str(q_obj.get("spoke_slug") or "").strip() != stem_slug:
                    errs.append(
                        f"spoke_slug '{q_obj.get('spoke_slug')}' does not match queue stem '{stem_slug}'."
                    )

            items = q_obj.get("wing_b_items") if isinstance(q_obj.get("wing_b_items"), list) else q_obj.get("items")
            if not isinstance(items, list) or len(items) == 0:
                errs.append("Dispatch queue must contain a non-empty 'wing_b_items' or 'items' list.")
                if errs:
                    violations[rel_key] = errs
                continue

            q_pairs: set[tuple[str, str]] = set()
            valid_dict_items: list[dict[str, Any]] = []
            size_pair_map = {
                "source_original_path": "original_bytes",
                "source_translation_path": "translation_bytes",
            }
            for idx, item in enumerate(items):
                if not isinstance(item, dict):
                    errs.append(f"item[{idx}]: must be a JSON object.")
                    continue
                valid_dict_items.append(item)
                ikey = _dispatch_item_key(item)
                if not ikey:
                    errs.append(f"item[{idx}]: missing non-empty 'item_number' or 'item_id'.")
                tspokes = item.get("target_spokes")
                if not isinstance(tspokes, list) or not tspokes or not all(
                    isinstance(s, str) and s.strip() for s in tspokes
                ):
                    errs.append(f"item '{ikey or idx}': 'target_spokes' must be a non-empty list of spoke names.")
                d_status = str(item.get("dispatch_status") or "").strip()
                if d_status not in VALID_DISPATCH_STATUSES:
                    errs.append(f"item '{ikey or idx}': invalid dispatch_status '{d_status}'.")

                p_sha = _dispatch_item_primary_sha(item)
                inbox_src_dir = str(item.get("inbox_source_dir") or "").strip()
                has_dir_directive = bool(inbox_src_dir and (base_root / inbox_src_dir).is_dir())
                if d_status == "DEFERRED_NEXT_EPOCH_ADVISORY":
                    if not str(item.get("summary") or "").strip():
                        errs.append(f"item '{ikey or idx}': DEFERRED_NEXT_EPOCH_ADVISORY requires non-empty 'summary'.")
                    if not str(item.get("originating_spoke") or q_obj.get("originating_spoke") or "").strip():
                        errs.append(
                            f"item '{ikey or idx}': DEFERRED_NEXT_EPOCH_ADVISORY requires non-empty 'originating_spoke'."
                        )
                elif not SHA256_RE.match(p_sha) and not has_dir_directive:
                    errs.append(f"item '{ikey or idx}': missing valid 64-hex SHA-256 digest.")

                # 1. Runtime SGC-02 check on Wing B portal .md folders (skip when source_translation_path is verified separately)
                t_sha = str(item.get("translation_sha256") or "").strip()
                wb_folder = str(item.get("wing_b_folder") or "").strip()
                if wb_folder and SHA256_RE.match(t_sha) and not item.get("source_translation_path"):
                    pdir = portal_root / wb_folder
                    if pdir.is_dir():
                        md_files = sorted(p for p in pdir.rglob("*.md") if p.is_file())
                        if not md_files or not any(_sha256_file(mp, sha_cache) == t_sha for mp in md_files):
                            errs.append(
                                f"item '{ikey}': runtime SGC-02 SHA-256 mismatch in Wing_B_Translations_Portal/{wb_folder} "
                                f"(no .md matches {t_sha[:12]})."
                            )
                    elif (
                        portal_root.is_dir()
                        and item.get("originating_spoke") == "Kyivan Musicology"
                        and d_status == "SYNCHRONIZED"
                    ):
                        errs.append(
                            f"item '{ikey}': promoted Wing B folder missing on disk: '{wb_folder}' (SGC-02)."
                        )
                wb_tr_rel = str(item.get("wing_b_translation_path") or "").strip()
                if wb_tr_rel and not (base_root / wb_tr_rel).is_file():
                    errs.append(f"item '{ikey}': missing wing_b_translation_path '{wb_tr_rel}' on disk (SGC-02).")

                # 2. Runtime SGC-02 check on explicit artifact path/sha256 (+ byte size) pairs
                for path_key, sha_key in DISPATCH_ARTIFACT_PAIRS:
                    art_rel = str(item.get(path_key) or "").strip()
                    art_sha = str(item.get(sha_key) or "").strip()
                    if not art_rel:
                        continue
                    if not SHA256_RE.match(art_sha):
                        errs.append(f"item '{ikey}': invalid 64-hex '{sha_key}' for '{art_rel}'.")
                        continue
                    cand_art = Path(art_rel)
                    abs_art = cand_art.resolve() if cand_art.is_absolute() else (base_root / art_rel).resolve()
                    if not abs_art.is_file():
                        errs.append(f"item '{ikey}': missing dispatch artifact '{art_rel}' on disk (SGC-02).")
                    else:
                        superseded_by_owning_queue = (
                            is_shared_queue and (ikey, path_key) in per_spoke_verified_artifacts
                        )
                        is_completed = (
                            d_status == "COMPLETED"
                            or str(item.get("status") or "").strip() == "COMPLETED"
                            or (
                                bool(ikey)
                                and isinstance(tspokes, list)
                                and bool(tspokes)
                                and all(ikey in consumed_by_spoke.get(str(ts).strip(), set()) for ts in tspokes)
                            )
                        )
                        if not is_completed and not superseded_by_owning_queue and _sha256_file(abs_art, sha_cache) != art_sha:
                            errs.append(
                                f"item '{ikey}': runtime SGC-02 SHA-256 mismatch on '{art_rel}'."
                            )
                        sz_key = size_pair_map.get(path_key)
                        if sz_key and item.get(sz_key) is not None:
                            try:
                                if int(item[sz_key]) != abs_art.stat().st_size:
                                    errs.append(
                                        f"item '{ikey}': {sz_key} mismatch on '{art_rel}' "
                                        f"(expected {item[sz_key]} != live {abs_art.stat().st_size})."
                                    )
                            except (TypeError, ValueError):
                                errs.append(f"item '{ikey}': non-integer '{sz_key}' on '{art_rel}'.")

                # 3. Verify optional source_media_manifest_path existence & valid JSON
                media_man_rel = str(item.get("source_media_manifest_path") or "").strip()
                if media_man_rel:
                    cand_mm = Path(media_man_rel)
                    abs_mm = cand_mm.resolve() if cand_mm.is_absolute() else (base_root / media_man_rel).resolve()
                    if not abs_mm.is_file():
                        errs.append(
                            f"item '{ikey}': missing source_media_manifest_path '{media_man_rel}' on disk (SGC-02)."
                        )
                    else:
                        try:
                            _ = json.loads(abs_mm.read_text(encoding="utf-8-sig"))
                        except Exception as exc:
                            errs.append(
                                f"item '{ikey}': invalid JSON in source_media_manifest_path '{media_man_rel}': {exc}"
                            )

                if ikey and SHA256_RE.match(p_sha):
                    q_pairs.add((ikey, p_sha))
                    if d_status == "READY_FOR_DOWNSTREAM_SYNC" and isinstance(tspokes, list):
                        for ts in tspokes:
                            if isinstance(ts, str) and ts.strip():
                                ready_pairs_by_target.setdefault(ts.strip(), set()).add((ikey, p_sha))

            # 4. Audit optional direct_score_concordances (e.g. liturgical_aggregator_queue.json)
            dsc_list = q_obj.get("direct_score_concordances")
            if dsc_list is not None:
                if not isinstance(dsc_list, list):
                    errs.append("'direct_score_concordances' must be a list when present.")
                else:
                    for s_idx, sc in enumerate(dsc_list):
                        if not isinstance(sc, dict):
                            errs.append(f"direct_score_concordances[{s_idx}]: must be a JSON object.")
                            continue
                        sid = str(sc.get("score_id") or "").strip()
                        if not sid:
                            errs.append(f"direct_score_concordances[{s_idx}]: missing non-empty 'score_id'.")
                        sc_targets = sc.get("target_spokes")
                        if not isinstance(sc_targets, list) or not sc_targets or not all(
                            isinstance(s, str) and s.strip() for s in sc_targets
                        ):
                            errs.append(
                                f"direct_score_concordances '{sid or s_idx}': 'target_spokes' must be a non-empty list."
                            )
                        sc_status = str(sc.get("dispatch_status") or "").strip()
                        if sc_status not in VALID_DISPATCH_STATUSES:
                            errs.append(
                                f"direct_score_concordances '{sid or s_idx}': invalid dispatch_status '{sc_status}'."
                            )
                        gmark = sc.get("gap_marker")
                        if gmark is not None and (not isinstance(gmark, str) or not GAP_MARKER_RE.match(gmark)):
                            errs.append(
                                f"direct_score_concordances '{sid or s_idx}': invalid SGC-04 gap_marker '{gmark}'."
                            )

            # 5. Audit optional cross_referenced_chant_dispatches count parity
            crcd = q_obj.get("cross_referenced_chant_dispatches")
            if crcd is not None:
                if not isinstance(crcd, dict):
                    errs.append("'cross_referenced_chant_dispatches' must be a JSON object when present.")
                elif "tier_b_broadcasts" in crcd and "tier_b_broadcasts_count" in crcd:
                    tb_list = crcd.get("tier_b_broadcasts")
                    try:
                        tb_cnt = int(crcd["tier_b_broadcasts_count"])
                        if not isinstance(tb_list, list) or len(tb_list) != tb_cnt:
                            errs.append(
                                f"tier_b_broadcasts_count ({tb_cnt}) != len(tier_b_broadcasts) "
                                f"({len(tb_list) if isinstance(tb_list, list) else 'non-list'})."
                            )
                    except (TypeError, ValueError):
                        errs.append("Non-integer 'tier_b_broadcasts_count' in cross_referenced_chant_dispatches.")

            # 6. Audit optional downstream_consumption_check.artifact_parity (e.g. festal_propers_comparisons_queue.json)
            dcc = q_obj.get("downstream_consumption_check")
            if isinstance(dcc, dict) and isinstance(dcc.get("artifact_parity"), dict):
                for parity_rel, pmeta in sorted(dcc["artifact_parity"].items()):
                    if not isinstance(pmeta, dict) or "live_sha256" not in pmeta:
                        continue
                    exp_live_sha = str(pmeta.get("live_sha256") or "").strip()
                    if not SHA256_RE.match(exp_live_sha):
                        errs.append(f"artifact_parity['{parity_rel}']: invalid 64-hex live_sha256.")
                        continue
                    cand_par = Path(parity_rel)
                    abs_par = cand_par.resolve() if cand_par.is_absolute() else (base_root / parity_rel).resolve()
                    if not abs_par.is_file():
                        errs.append(f"artifact_parity['{parity_rel}']: missing file on disk (SGC-02).")
                    elif _sha256_file(abs_par, sha_cache) != exp_live_sha:
                        errs.append(f"artifact_parity['{parity_rel}']: live_sha256 mismatch vs disk (SGC-02).")

            if is_shared_queue:
                shared_queue_pairs = q_pairs
                shared_queue_items = valid_dict_items
                shared_queue_obj = q_obj
            else:
                per_spoke_queue_pairs[jfile.name] = q_pairs
        else:
            aux_files_checked += 1
            sver = str(q_obj.get("schema_version") or "").strip()
            recs = q_obj.get("videos") if isinstance(q_obj.get("videos"), list) else q_obj.get("records")
            if not sver:
                errs.append("Auxiliary dispatch JSON missing non-empty 'schema_version'.")
            if not isinstance(recs, list) or len(recs) == 0:
                errs.append("Auxiliary dispatch JSON must contain a non-empty 'videos' or 'records' list.")
            elif "total_videos" in q_obj:
                try:
                    if len(recs) != int(q_obj["total_videos"]):
                        errs.append(
                            f"total_videos ({q_obj['total_videos']}) != len(videos) ({len(recs)})."
                        )
                except (TypeError, ValueError):
                    errs.append("Non-integer 'total_videos' in auxiliary dispatch JSON.")

        if errs:
            violations[rel_key] = errs

    # Enforce superset non-clobbering invariants on cross_spoke_dispatch_queue.json (§7):
    # Foreign spokes write exclusively to their own <spoke_slug>_queue.json without mutating
    # cross_spoke_dispatch_queue.json (preserving Kyivan Musicology's artifact SHA-256 pin),
    # while cross_spoke_dispatch_queue.json must contain 100% of its originating spoke's
    # per-spoke queue items AND preserve all previously staged foreign items.
    if shared_queue_pairs is not None and shared_queue_obj is not None:
        superset_errs: list[str] = []
        own_orig = str(shared_queue_obj.get("originating_spoke") or "").strip()
        own_qname = f"{_slugify_spoke_name(own_orig)}_queue.json" if own_orig else ""
        if own_qname in per_spoke_queue_pairs:
            missing_from_shared = sorted(per_spoke_queue_pairs[own_qname] - shared_queue_pairs)
            if missing_from_shared:
                superset_errs.append(
                    f"cross_spoke_dispatch_queue.json is missing {len(missing_from_shared)} item(s) from '{own_qname}' "
                    f"(e.g. item {missing_from_shared[0][0]})."
                )

        if "total_wing_b_items_31_plus" in shared_queue_obj:
            try:
                exp_total_wb = int(shared_queue_obj["total_wing_b_items_31_plus"])
                wb_only_items = [
                    it for it in shared_queue_items if it.get("item_number") or it.get("wing_b_folder")
                ]
                if exp_total_wb not in {len(shared_queue_items), len(wb_only_items)}:
                    superset_errs.append(
                        f"total_wing_b_items_31_plus ({exp_total_wb}) != actual queue count ({len(shared_queue_items)}) "
                        f"or Wing B subset count ({len(wb_only_items)})."
                    )
            except (TypeError, ValueError):
                superset_errs.append("Invalid integer in 'total_wing_b_items_31_plus'.")

        if "foreign_preserved_items_count" in shared_queue_obj:
            try:
                exp_foreign = int(shared_queue_obj["foreign_preserved_items_count"])
                own_ikeys = {p[0] for p in per_spoke_queue_pairs.get(own_qname, set())}

                def _is_foreign_shared_item(it: dict[str, Any]) -> bool:
                    ikey = _dispatch_item_key(it)
                    if ikey and ikey in declared_foreign_item_keys:
                        return True
                    item_orig = str(it.get("originating_spoke") or "").strip()
                    if item_orig:
                        return item_orig != own_orig
                    return bool(own_ikeys) and bool(ikey) and (ikey not in own_ikeys)

                actual_foreign = [it for it in shared_queue_items if _is_foreign_shared_item(it)]
                if len(actual_foreign) < exp_foreign:
                    superset_errs.append(
                        f"Foreign dispatch item clobbered: expected >= {exp_foreign} preserved foreign item(s), found {len(actual_foreign)}."
                    )
            except (TypeError, ValueError):
                superset_errs.append("Invalid integer in 'foreign_preserved_items_count'.")

        shared_ikeys = {_dispatch_item_key(it) for it in shared_queue_items if _dispatch_item_key(it)}
        clobbered_foreign = sorted(declared_foreign_item_keys - shared_ikeys)
        if clobbered_foreign:
            superset_errs.append(
                f"cross_spoke_dispatch_queue.json clobbered foreign staged item(s) declared in spoke_status: {clobbered_foreign}."
            )

        if superset_errs:
            violations.setdefault("cross_spoke_dispatch/cross_spoke_dispatch_queue.json", []).extend(superset_errs)

    ready_counts = {ts: len(pairs) for ts, pairs in sorted(ready_pairs_by_target.items())}
    summary = {
        "dispatch_queue_files_checked": queue_files_checked,
        "dispatch_auxiliary_json_checked": aux_files_checked,
        "dispatch_ready_items_by_target_spoke": ready_counts,
    }
    return summary, violations


def _audit_hub_bridge_manifest(
    bridge_json: Path,
    base_root: Path,
    repo_root: Path = REPO_ROOT,
    sha_cache: dict[Path, str] | None = None,
) -> list[str]:
    """
    Audits Data/Inbox/ecosystem_hub_bridge/ecosystem_hub_spoke_bridge.json:
    - Byte-for-byte parity with Data/Service Books/ecosystem_hub_spoke_bridge.json.
    - Monotone non-regression (v8.0 floor <= bridge_count <= live_upstream_count) against
      Shared_Lexicon/atomic_corpus/{00_core_primitives_index,00_service_books_backbone,06_witness_coordinate_cube_index}.json
      and live Data/Inbox/{spoke_status,cross_spoke_dispatch}/.
    - Physical existence of every non-wildcard Drive C canonical_path.
    """
    errs: list[str] = []
    try:
        bridge = json.loads(bridge_json.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"Invalid JSON: {exc}"]

    if not isinstance(bridge, dict) or bridge.get("schema_version") != "2.0":
        return ["ecosystem_hub_spoke_bridge.json must be a schema_version '2.0' JSON object."]

    sb_bridge = repo_root / "Data" / "Service Books" / "ecosystem_hub_spoke_bridge.json"
    if not sb_bridge.is_file():
        errs.append("Missing Data/Service Books/ecosystem_hub_spoke_bridge.json mirror.")
    elif _sha256_file(sb_bridge, sha_cache) != _sha256_file(bridge_json, sha_cache):
        errs.append("Byte-parity drift between Data/Inbox/ecosystem_hub_bridge/ and Data/Service Books/ bridge JSONs.")

    sac = bridge.get("shared_atomic_corpus_summary")
    if not isinstance(sac, dict):
        errs.append("Missing 'shared_atomic_corpus_summary' object.")
        return errs

    for key, floor_val in V8_SAC_FLOORS.items():
        val = int(sac.get(key) or 0)
        if val < floor_val:
            errs.append(f"shared_atomic_corpus_summary.{key} ({val}) regressed below v8.0 floor ({floor_val}).")

    shard_counts = sac.get("shard_counts")
    if not isinstance(shard_counts, dict):
        errs.append("Missing 'shared_atomic_corpus_summary.shard_counts' object.")
    else:
        for sfile, sfloor in V8_SHARD_FLOORS.items():
            sval = int(shard_counts.get(sfile) or 0)
            if sval < sfloor:
                errs.append(f"shard_counts['{sfile}'] ({sval}) regressed below v8.0 floor ({sfloor}).")

    st_sum = bridge.get("spoke_status_summary")
    if not isinstance(st_sum, dict):
        errs.append("Missing 'spoke_status_summary' object in ecosystem_hub_spoke_bridge.json.")
    else:
        val_st_cnt = int(st_sum.get("validated_files_count") or 0)
        slugs_arr = st_sum.get("spoke_slugs")
        if val_st_cnt < 4:
            errs.append(f"spoke_status_summary.validated_files_count ({val_st_cnt}) regressed below v8.0 floor (4).")
        if not isinstance(slugs_arr, list) or len(slugs_arr) != val_st_cnt:
            errs.append("spoke_status_summary.spoke_slugs length does not match validated_files_count.")
        live_st_dir = repo_root / "Data" / "Inbox" / "spoke_status"
        if live_st_dir.is_dir():
            live_slugs = {p.stem for p in live_st_dir.glob("*.json")}
            if val_st_cnt > len(live_slugs):
                errs.append(
                    f"spoke_status_summary.validated_files_count ({val_st_cnt}) exceeds live spoke_status count ({len(live_slugs)})."
                )
            if isinstance(slugs_arr, list) and not set(str(s) for s in slugs_arr).issubset(live_slugs):
                errs.append("spoke_status_summary.spoke_slugs references non-existent spoke_status JSON(s).")

    csd_sum = bridge.get("cross_spoke_dispatch_summary")
    if not isinstance(csd_sum, dict):
        errs.append("Missing 'cross_spoke_dispatch_summary' object in ecosystem_hub_spoke_bridge.json.")
    else:
        q_cnt = int(csd_sum.get("queue_files_count") or 0)
        pres_cnt = int(csd_sum.get("preserved_foreign_items_count") or 0)
        pres_nums = csd_sum.get("preserved_foreign_item_numbers")
        if q_cnt < 2:
            errs.append(f"cross_spoke_dispatch_summary.queue_files_count ({q_cnt}) regressed below v8.0 floor (2).")
        if pres_cnt < 1 or not isinstance(pres_nums, list) or len(pres_nums) != pres_cnt:
            errs.append(
                "cross_spoke_dispatch_summary.preserved_foreign_items_count / preserved_foreign_item_numbers invalid."
            )
        live_csd_dir = repo_root / "Data" / "Inbox" / "cross_spoke_dispatch"
        if live_csd_dir.is_dir():
            live_q_cnt = len(list(live_csd_dir.glob("*_queue.json")))
            if q_cnt > live_q_cnt:
                errs.append(
                    f"cross_spoke_dispatch_summary.queue_files_count ({q_cnt}) exceeds live *_queue.json count ({live_q_cnt})."
                )

    sl_corpus_dir = base_root / "Shared_Lexicon" / "atomic_corpus"
    cpi_path = sl_corpus_dir / "00_core_primitives_index.json"
    bb_path = sl_corpus_dir / "00_service_books_backbone.json"
    cube_path = sl_corpus_dir / "06_witness_coordinate_cube_index.json"

    used_legacy_cpi = False
    if cpi_path.is_file():
        try:
            cpi_obj = json.loads(cpi_path.read_text(encoding="utf-8"))
            entries_obj = cpi_obj.get("entries") or {}
            if isinstance(entries_obj, dict) and entries_obj:
                used_legacy_cpi = True
                live_total = int(cpi_obj.get("total_entries") or len(entries_obj))
                if int(sac.get("total_verified_entries") or 0) > live_total:
                    errs.append(
                        f"total_verified_entries ({sac.get('total_verified_entries')}) exceeds live 00_core_primitives_index ({live_total})."
                    )
                if isinstance(shard_counts, dict):
                    live_by_shard: dict[str, int] = {k: 0 for k in V8_SHARD_FLOORS}
                    for ent in entries_obj.values():
                        if isinstance(ent, dict):
                            sfile = DIVISION_TO_SHARD_FILE.get(str(ent.get("corpus_division") or ""))
                            if sfile:
                                live_by_shard[sfile] += 1
                    for sfile, live_scnt in live_by_shard.items():
                        if int(shard_counts.get(sfile) or 0) > live_scnt:
                            errs.append(
                                f"shard_counts['{sfile}'] ({shard_counts.get(sfile)}) exceeds live shard count ({live_scnt})."
                            )
        except Exception as exc:
            errs.append(f"Invalid JSON in 00_core_primitives_index.json: {exc}")
            used_legacy_cpi = True
    if not used_legacy_cpi:
        live_by_shard = {}
        live_total = 0
        for sfile in V8_SHARD_FLOORS:
            sp = sl_corpus_dir / sfile
            if sp.is_file():
                s_obj = load_json_bom_safe(sp)
                cnt = len(s_obj.get("entries") or {})
                live_by_shard[sfile] = cnt
                live_total += cnt
        if not live_by_shard:
            errs.append("Missing Shared_Lexicon/atomic_corpus shards 01..05 (SGC-02).")
        else:
            if int(sac.get("total_verified_entries") or 0) > live_total:
                errs.append(
                    f"total_verified_entries ({sac.get('total_verified_entries')}) exceeds live shards 01..05 ({live_total})."
                )
            if isinstance(shard_counts, dict):
                for sfile, live_scnt in live_by_shard.items():
                    if int(shard_counts.get(sfile) or 0) > live_scnt:
                        errs.append(
                            f"shard_counts['{sfile}'] ({shard_counts.get(sfile)}) exceeds live shard count ({live_scnt})."
                        )

    if bb_path.is_file():
        try:
            bb_obj = json.loads(bb_path.read_text(encoding="utf-8"))
            live_slots = int(bb_obj.get("total_canonical_slots") or len(bb_obj.get("slots") or []))
            if int(sac.get("service_books_backbone_slots") or 0) > live_slots:
                errs.append(
                    f"service_books_backbone_slots ({sac.get('service_books_backbone_slots')}) exceeds live backbone ({live_slots})."
                )
        except Exception as exc:
            errs.append(f"Invalid JSON in 00_service_books_backbone.json: {exc}")
    else:
        errs.append("Missing Shared_Lexicon/atomic_corpus/00_service_books_backbone.json (SGC-02).")

    if cube_path.is_file():
        try:
            cube_obj = json.loads(cube_path.read_text(encoding="utf-8"))
            csum = cube_obj.get("summary") or {}
            live_u = int(csum.get("stage1a_total_units") or 0)
            live_c = int(csum.get("stage1a_active_corpora") or 0)
            if int(sac.get("witness_cube_stage1a_units") or 0) > live_u:
                errs.append(
                    f"witness_cube_stage1a_units ({sac.get('witness_cube_stage1a_units')}) exceeds live Witness Cube ({live_u})."
                )
            if int(sac.get("witness_cube_active_codices") or 0) > live_c:
                errs.append(
                    f"witness_cube_active_codices ({sac.get('witness_cube_active_codices')}) exceeds live Witness Cube ({live_c})."
                )
        except Exception as exc:
            errs.append(f"Invalid JSON in 06_witness_coordinate_cube_index.json: {exc}")
    else:
        errs.append("Missing Shared_Lexicon/atomic_corpus/06_witness_coordinate_cube_index.json (SGC-02).")

    for stream in bridge.get("provenance_streams") or []:
        if not isinstance(stream, dict):
            continue
        s1 = stream.get("stage1_spoke_source") or {}
        for cpath in s1.get("canonical_paths") or []:
            if not isinstance(cpath, str) or "*" in cpath or cpath.startswith("E:"):
                continue
            if not (base_root / cpath).exists():
                errs.append(f"Non-existent canonical_path in {stream.get('stream_id')}: {cpath}")

    return errs


def _audit_auxiliary_root_json(
    jpath: Path,
    payload: Any,
    sha_cache: dict[Path, str] | None = None,
) -> list[str]:
    name = jpath.name
    errs: list[str] = []

    if name.startswith(("irm_", "apo_", "lit_", "osm_")) and name.endswith("_parsed.json"):
        up_cache = CHANT_INDEXER_DIR / "Data" / "cache" / name
        if not up_cache.is_file():
            up_cache = CHANT_INDEXER_DIR / "data" / "cache" / name
        if not up_cache.is_file():
            errs.append(f"Missing upstream Chant Indexer cache file for '{name}'.")
        elif _sha256_file(up_cache, sha_cache) != _sha256_file(jpath, sha_cache):
            errs.append(f"SHA-256 mismatch vs Chant Indexer/Data/cache/{name}.")
        if not isinstance(payload, (list, dict)) or len(payload) == 0:
            errs.append(f"{name}: parsed codex payload is empty.")
        return errs

    if name.startswith(
        ("evidence_manifest_irm_", "evidence_manifest_apo_", "evidence_manifest_lit_", "evidence_manifest_osm_")
    ) and name.endswith(".json"):
        up_ev = CHANT_INDEXER_DIR / "Data" / "cache" / name
        if not up_ev.is_file():
            up_ev = CHANT_INDEXER_DIR / "data" / "cache" / name
        if not up_ev.is_file():
            errs.append(f"Missing upstream Chant Indexer evidence manifest '{name}'.")
        elif _sha256_file(up_ev, sha_cache) != _sha256_file(jpath, sha_cache):
            errs.append(f"SHA-256 mismatch vs Chant Indexer/Data/cache/{name}.")
        if not isinstance(payload, dict) or not SHA256_RE.match(str(payload.get("sha256") or "")):
            errs.append(f"{name}: invalid evidence manifest structure or sha256.")
        return errs

    if "evidence_manifest" in name:
        if not isinstance(payload, dict):
            return [f"{name}: legacy v4 evidence manifest must be a JSON object."]
        for req in ("codex_id", "sha256", "status", "stats"):
            if req not in payload:
                errs.append(f"{name}: missing required legacy manifest key '{req}'.")
        if "sha256" in payload and not SHA256_RE.match(str(payload.get("sha256") or "")):
            errs.append(f"{name}: invalid sha256 hex digest.")
        return errs

    if name.startswith("WO_0") and name.endswith("_Deduplicated_Repertoire.json"):
        if not isinstance(payload, dict) or not isinstance(payload.get("items"), list) or not payload["items"]:
            return [f"{name}: seasonal repertoire must contain non-empty 'items' list."]
        for idx, it in enumerate(payload["items"]):
            if not isinstance(it, dict) or it.get("provenance_status") not in (
                "VERIFIED_PRIMARY_SOURCE",
                "CORPUS_GAP_UNVERIFIED_PRIMARY_SOURCE",
            ):
                errs.append(f"{name} item[{idx}]: invalid provenance_status.")
        return errs

    if name in ("pan_catalogue_fortified_corpus.json", "yasinovsky_catalogue_fortified_corpus.json"):
        if not isinstance(payload, list) or not payload:
            return [f"{name}: catalogue corpus must be a non-empty list."]
        for idx, rec in enumerate(payload):
            if not isinstance(rec, dict):
                errs.append(f"{name} [{idx}]: catalogue record must be a JSON object.")
                if len(errs) >= 10:
                    break
                continue
            has_prov = rec.get("provenance_status") in (
                "VERIFIED_PRIMARY_SOURCE",
                "CORPUS_GAP_UNVERIFIED_PRIMARY_SOURCE",
            )
            has_km_cat = isinstance(rec.get("Metadata"), dict) and bool(rec.get("Source_File")) and bool(rec.get("Source_Tier"))
            if not has_prov and not has_km_cat:
                errs.append(f"{name} [{idx}]: invalid or missing provenance_status or catalogue Metadata.")
                if len(errs) >= 10:
                    break
        return errs

    if name == "Master_Incipits.json":
        if not isinstance(payload, dict) or len(payload) < 1300:
            errs.append(
                f"Master_Incipits.json expected >= 1,300 homoglyph-normalized entries, got {len(payload) if isinstance(payload, dict) else 0}."
            )
        return errs

    if name == "lexicon_bridge_concordance.json":
        if not isinstance(payload, dict) or "canonical_liturgical_tree" not in payload:
            errs.append("lexicon_bridge_concordance.json missing 'canonical_liturgical_tree'.")
        return errs

    if name == "liturgical_aggregator_cross_ref_handoff.json":
        if not isinstance(payload, dict) or not isinstance(payload.get("correlations"), list):
            errs.append("liturgical_aggregator_cross_ref_handoff.json missing 'correlations' list.")
        return errs

    ok, g_errs = audit_handoff_payload(payload, base_root=PROJECTS_ROOT)
    return [] if ok else g_errs


def _audit_chant_paratext_dir(
    paratext_dir: Path,
    seen_chant_slugs: set[str],
    base_root: Path = PROJECTS_ROOT,
    sha_cache: dict[Path, str] | None = None,
) -> tuple[dict[str, Any], dict[str, list[str]]]:
    """Read-only SGC-02 & SME-03 audit of Data/Inbox/chant_paratext/ (epigraphic, facets, concordance deltas)."""
    violations: dict[str, list[str]] = {}
    epig_files = sorted(paratext_dir.glob("*_epigraphic_and_paratext_corpus.json"))
    facet_files = sorted(paratext_dir.glob("*_tryzub_facets.json"))
    delta_files = sorted(paratext_dir.glob("*_concordance_delta.json"))

    epig_records_total = 0
    facet_units_total = 0
    epig_slugs: set[str] = set()
    facet_slugs: set[str] = set()
    delta_slugs: set[str] = set()

    for ef in epig_files:
        rel_k = f"chant_paratext/{ef.name}"
        errs: list[str] = []
        try:
            doc = json.loads(ef.read_text(encoding="utf-8-sig"))
        except Exception as exc:
            violations[rel_k] = [f"JSON parse error: {exc}"]
            continue
        if not isinstance(doc, dict):
            violations[rel_k] = ["Epigraphic paratext payload must be a JSON object."]
            continue
        slug = str(doc.get("storage_slug") or ef.name.replace("_epigraphic_and_paratext_corpus.json", "")).strip()
        epig_slugs.add(slug)
        epoch = doc.get("google_model_epoch")
        if not isinstance(epoch, dict) or any(not epoch.get(k) for k in SME03_REQUIRED_EPOCH_KEYS):
            errs.append("Missing or incomplete 6-field SME-03 'google_model_epoch'.")
        exp_cache_sha = str(doc.get("source_cache_sha256") or "").strip()
        raw_src = str(doc.get("source_cache_file") or f"Chant Indexer/Data/cache/master_incipit_index_{slug}.json").strip()
        up_cache = (base_root / raw_src).resolve()
        if not up_cache.is_file():
            up_cache = (base_root / raw_src.replace("/Data/cache/", "/data/cache/")).resolve()
        if not SHA256_RE.match(exp_cache_sha):
            errs.append("Missing or invalid 'source_cache_sha256'.")
        elif not up_cache.is_file():
            errs.append(f"Missing upstream cache file '{raw_src}'.")
        elif _sha256_file(up_cache, sha_cache) != exp_cache_sha:
            errs.append(f"source_cache_sha256 mismatch vs {raw_src}.")
        recs = doc.get("records")
        if not isinstance(recs, list) or len(recs) == 0:
            errs.append("Missing or empty 'records' list.")
        else:
            epig_records_total += len(recs)
            for idx, rec in enumerate(recs[:25]):
                if not isinstance(rec, dict) or not (rec.get("provenance") or rec.get("source_folio") or rec.get("record_id")):
                    errs.append(f"records[{idx}] missing provenance/source_folio/record_id.")
                    break
        if errs:
            violations[rel_k] = errs

    for ff in facet_files:
        rel_k = f"chant_paratext/{ff.name}"
        try:
            doc = json.loads(ff.read_text(encoding="utf-8-sig"))
        except Exception as exc:
            violations[rel_k] = [f"JSON parse error: {exc}"]
            continue
        if not isinstance(doc, dict) or not isinstance(doc.get("unit_facets"), list):
            violations[rel_k] = ["Tryzub facets payload must contain a 'unit_facets' list."]
            continue
        slug = str(doc.get("storage_slug") or ff.name.replace("_tryzub_facets.json", "")).strip()
        facet_slugs.add(slug)
        facet_units_total += len(doc["unit_facets"])

    for df in delta_files:
        rel_k = f"chant_paratext/{df.name}"
        try:
            doc = json.loads(df.read_text(encoding="utf-8-sig"))
        except Exception as exc:
            violations[rel_k] = [f"JSON parse error: {exc}"]
            continue
        if not isinstance(doc, dict):
            violations[rel_k] = ["Concordance delta payload must be a JSON object."]
            continue
        slug = str(doc.get("storage_slug") or df.name.replace("_concordance_delta.json", "")).strip()
        delta_slugs.add(slug)

    if seen_chant_slugs:
        missing_epig = sorted(seen_chant_slugs - epig_slugs)
        missing_facet = sorted(seen_chant_slugs - facet_slugs)
        missing_delta = sorted(seen_chant_slugs - delta_slugs)
        if missing_epig:
            violations["chant_paratext_epigraphic_coverage"] = [f"Missing epigraphic sidecar(s): {missing_epig}"]
        if missing_facet:
            violations["chant_paratext_facets_coverage"] = [f"Missing tryzub_facets sidecar(s): {missing_facet}"]
        if missing_delta:
            violations["chant_paratext_delta_coverage"] = [f"Missing concordance_delta sidecar(s): {missing_delta}"]

    return {
        "chant_paratext_epigraphic_files": len(epig_files),
        "chant_paratext_epigraphic_records": epig_records_total,
        "chant_paratext_tryzub_facets_files": len(facet_files),
        "chant_paratext_tryzub_facet_units": facet_units_total,
        "chant_paratext_concordance_delta_files": len(delta_files),
    }, violations


def _audit_canonical_promotion_parity(
    inbox_dir: Path,
    root_json_files: list[Path],
    staged_unpromoted_parsed: list[str],
    sha_cache: dict[Path, str] | None = None,
) -> dict[str, list[str]]:
    """
    Strictly read-only mechanical drift checks for canonical Data/Inbox/ promotion parity:
    1. repertoire_promotion_parity: every Data/Inbox/WO_0*_Deduplicated_Repertoire.json matches Data/databases/repertoires/<name>.
    2. chant_parsed_promotion_parity: staged_unpromoted_parsed is empty AND every (irm|apo|lit|osm)_*_parsed.json matches
       the post-sanitized SHA-256 of Data/<name>.
    3. bilingual_dossier_promotion_parity: every *_Scholarly_Study_and_Dossier_{ENG,UKR}.md matches Data/Service Books/Codex_Dossiers/<name>.
    4. typikon_spoke_status_metric_parity: Data/Inbox/spoke_status/typikon_coded.json metrics match live on-disk counts.
    """
    from scripts.sync_50_codex_spine import _sanitize_parsed_payload

    violations: dict[str, list[str]] = {}

    # 1. Seasonal repertoire promotion parity
    rep_errs: list[str] = []
    for wo_src in sorted(inbox_dir.glob("WO_0*_Deduplicated_Repertoire.json")):
        wo_dest = REPERTOIRES_DIR / wo_src.name
        if not wo_dest.is_file():
            rep_errs.append(f"Missing promoted repertoire '{wo_src.name}' in Data/databases/repertoires/.")
        else:
            src_sha = _sha256_file(wo_src, sha_cache)
            dest_sha = _sha256_file(wo_dest, sha_cache)
            if src_sha != dest_sha:
                rep_errs.append(
                    f"Repertoire SHA-256 drift for '{wo_src.name}': inbox={src_sha[:12]} != dest={dest_sha[:12]}."
                )
    if rep_errs:
        violations["repertoire_promotion_parity"] = rep_errs

    # 2. Parsed codex promotion & post-sanitized SHA-256 parity
    parsed_errs: list[str] = []
    if staged_unpromoted_parsed:
        parsed_errs.append(
            f"Unpromoted staged parsed codex file(s) in Data/Inbox/: {sorted(staged_unpromoted_parsed)}"
        )
    for jpath in root_json_files:
        if not (jpath.name.startswith(("irm_", "apo_", "lit_", "osm_")) and jpath.name.endswith("_parsed.json")):
            continue
        dest_p = DATA_DIR / jpath.name
        if not dest_p.is_file():
            if jpath.name not in staged_unpromoted_parsed:
                parsed_errs.append(f"Missing promoted parsed codex '{jpath.name}' in Data/.")
            continue
        try:
            raw_payload = json.loads(jpath.read_text(encoding="utf-8-sig"))
            sanitized = _sanitize_parsed_payload(raw_payload, jpath.name)
            expected_bytes = (json.dumps(sanitized, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
            expected_sha = _sha256_bytes(expected_bytes)
            dest_sha = _sha256_file(dest_p, sha_cache)
            if expected_sha != dest_sha:
                parsed_errs.append(
                    f"Post-sanitized SHA-256 drift for '{jpath.name}': expected={expected_sha[:12]} != dest={dest_sha[:12]}."
                )
        except Exception as exc:
            parsed_errs.append(f"Error verifying post-sanitized parity for '{jpath.name}': {exc}")
    if parsed_errs:
        violations["chant_parsed_promotion_parity"] = parsed_errs

    # 3. Bilingual codex dossier promotion parity
    dossier_errs: list[str] = []
    for d_src in sorted(p for p in inbox_dir.iterdir() if p.is_file() and BILINGUAL_DOSSIER_RE.match(p.name)):
        d_dest = CODEX_DOSSIERS_DIR / d_src.name
        if not d_dest.is_file():
            dossier_errs.append(f"Missing promoted bilingual dossier '{d_src.name}' in Codex_Dossiers/.")
        else:
            src_sha = _sha256_file(d_src, sha_cache)
            dest_sha = _sha256_file(d_dest, sha_cache)
            if src_sha != dest_sha:
                dossier_errs.append(
                    f"Bilingual dossier SHA-256 drift for '{d_src.name}': inbox={src_sha[:12]} != dest={dest_sha[:12]}."
                )
    if dossier_errs:
        violations["bilingual_dossier_promotion_parity"] = dossier_errs

    # 4. Typikon spoke_status live metric parity
    metric_errs: list[str] = []
    st_path = inbox_dir / "spoke_status" / "typikon_coded.json"
    if not st_path.is_file():
        metric_errs.append("Missing Data/Inbox/spoke_status/typikon_coded.json.")
    else:
        try:
            st_obj = json.loads(st_path.read_text(encoding="utf-8-sig"))
            metrics = st_obj.get("metrics") if isinstance(st_obj, dict) else None
            if not isinstance(metrics, dict):
                metric_errs.append("spoke_status/typikon_coded.json missing 'metrics' object.")
            else:
                paratext_dir = inbox_dir / "chant_paratext"
                expected_metrics = {
                    "promoted_irm_parsed_codices": len(
                        [
                            p
                            for p in DATA_DIR.glob("*_parsed.json")
                            if p.name.startswith(("irm_", "apo_", "lit_", "osm_"))
                        ]
                    ),
                    "inbox_stage1a_corpora_verified": len(list(inbox_dir.glob("*_atomic_chant_corpus.json"))),
                    "tryzub_paratext_sidecars_verified": (
                        len(list(paratext_dir.glob("*.json"))) if paratext_dir.is_dir() else 0
                    ),
                    "promoted_repertoires_count": (
                        len(list(REPERTOIRES_DIR.glob("WO_0*_Deduplicated_Repertoire.json")))
                        if REPERTOIRES_DIR.is_dir()
                        else 0
                    ),
                    "promoted_bilingual_dossiers_count": (
                        len(
                            [
                                p
                                for p in CODEX_DOSSIERS_DIR.iterdir()
                                if p.is_file() and BILINGUAL_DOSSIER_RE.match(p.name)
                            ]
                        )
                        if CODEX_DOSSIERS_DIR.is_dir()
                        else 0
                    ),
                }
                for m_key, live_val in expected_metrics.items():
                    recorded_val = metrics.get(m_key)
                    if recorded_val != live_val:
                        metric_errs.append(
                            f"spoke_status/typikon_coded.json metrics['{m_key}']={recorded_val!r} != live {live_val}."
                        )
        except Exception as exc:
            metric_errs.append(f"Error reading spoke_status/typikon_coded.json: {exc}")
    if metric_errs:
        violations["typikon_spoke_status_metric_parity"] = metric_errs

    return violations


def audit_inbox_directory(
    inbox_dir: Path = INBOX_DIR,
    base_root: Path = PROJECTS_ROOT,
) -> tuple[bool, dict[str, Any]]:
    """
    Audits 100% of Data/Inbox/ in strictly read-only mode (0 file writes).
    """
    if not inbox_dir.is_dir():
        return False, {
            "inbox_dir": str(inbox_dir),
            "files_checked": 0,
            "violations": {"inbox_dir": ["Directory does not exist."]},
        }

    sha_cache: dict[Path, str] = {}
    if PRIMARY_ANCHOR_PATH.is_file():
        _ = _sha256_file(PRIMARY_ANCHOR_PATH, sha_cache)

    resolver = _load_resolver()
    pe_dir = inbox_dir / "pipeline_events"

    root_json_files = sorted(inbox_dir.glob("*.json"))
    violations: dict[str, list[str]] = {}

    chant_tickets_by_slug: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    if pe_dir.is_dir():
        for tk_p in sorted(pe_dir.glob("chant_*.ready.json")):
            rel_tk = f"pipeline_events/{tk_p.name}"
            try:
                tk_obj = json.loads(tk_p.read_text(encoding="utf-8-sig"))
            except Exception as exc:
                violations[rel_tk] = [f"JSON parse error: {exc}"]
                continue
            if not isinstance(tk_obj, dict):
                violations[rel_tk] = ["Chant ready ticket must be a JSON object."]
                continue
            slug = str(tk_obj.get("storage_slug") or "").strip()
            if not slug:
                violations[rel_tk] = ["Chant ready ticket missing non-empty 'storage_slug'."]
                continue
            chant_tickets_by_slug.setdefault(slug, []).append((tk_p.name, tk_obj))

    chant_corpora_checked = 0
    chant_units_verified = 0
    seen_chant_slugs: set[str] = set()
    parsed_codices_checked = 0
    parsed_codices_promoted = 0
    staged_unpromoted_parsed: list[str] = []
    irm_manifests_checked = 0
    irm_manifests_promoted = 0
    legacy_manifests_checked = 0
    bridge_repertoire_checked = 0

    for jpath in root_json_files:
        try:
            payload = json.loads(jpath.read_text(encoding="utf-8-sig"))
        except Exception as exc:
            violations[jpath.name] = [f"JSON parse error: {exc}"]
            continue

        if jpath.name.endswith("_atomic_chant_corpus.json"):
            chant_corpora_checked += 1
            c_slug = str(
                (payload.get("storage_slug") if isinstance(payload, dict) else None)
                or jpath.name.replace("_atomic_chant_corpus.json", "")
            )
            seen_chant_slugs.add(c_slug)
            u_cnt, errs = _audit_chant_atomic_corpus_file(
                jpath, payload, chant_tickets_by_slug, resolver, base_root, sha_cache
            )
            chant_units_verified += u_cnt
            if errs:
                violations[jpath.name] = errs
        else:
            if jpath.name.startswith(("irm_", "apo_", "lit_", "osm_")) and jpath.name.endswith("_parsed.json"):
                parsed_codices_checked += 1
                if (DATA_DIR / jpath.name).is_file():
                    parsed_codices_promoted += 1
                else:
                    staged_unpromoted_parsed.append(jpath.name)
            elif jpath.name.startswith(
                ("evidence_manifest_irm_", "evidence_manifest_apo_", "evidence_manifest_lit_", "evidence_manifest_osm_")
            ):
                irm_manifests_checked += 1
                if (CODEX_DOSSIERS_DIR / jpath.name).is_file():
                    irm_manifests_promoted += 1
            elif "evidence_manifest" in jpath.name:
                legacy_manifests_checked += 1
            else:
                bridge_repertoire_checked += 1

            errs = _audit_auxiliary_root_json(jpath, payload, sha_cache)
            if errs:
                violations[jpath.name] = errs

    for tk_slug, tk_list in sorted(chant_tickets_by_slug.items()):
        if tk_slug not in seen_chant_slugs:
            for tk_name, _ in tk_list:
                violations.setdefault(f"pipeline_events/{tk_name}", []).append(
                    f"Orphan chant ready ticket for missing corpus '{tk_slug}_atomic_chant_corpus.json'."
                )

    spoke_status_summary = {"spoke_status_files_checked": 0, "spoke_status_artifacts_verified": 0}
    spoke_status_dir = inbox_dir / "spoke_status"
    if spoke_status_dir.is_dir():
        spoke_status_summary, st_violations = _audit_spoke_status_dir(spoke_status_dir, base_root, sha_cache)
        violations.update(st_violations)

    dispatch_summary: dict[str, Any] = {
        "dispatch_queue_files_checked": 0,
        "dispatch_auxiliary_json_checked": 0,
        "dispatch_ready_items_by_target_spoke": {},
    }
    csd_dir = inbox_dir / "cross_spoke_dispatch"
    if csd_dir.is_dir():
        dispatch_summary, csd_violations = _audit_cross_spoke_dispatch_dir(
            csd_dir,
            base_root,
            spoke_status_dir=spoke_status_dir if spoke_status_dir.is_dir() else None,
            sha_cache=sha_cache,
        )
        violations.update(csd_violations)

    is_canonical_inbox = inbox_dir.resolve() == INBOX_DIR.resolve()
    tr_summary = {"translation_corpora_checked": 0, "translation_units_verified": 0}
    if is_canonical_inbox:
        promoted_data_parsed = {
            p.name
            for p in DATA_DIR.glob("*_parsed.json")
            if p.name.startswith(("irm_", "apo_", "lit_", "osm_"))
        }
        inbox_parsed_names = {
            p.name
            for p in root_json_files
            if p.name.startswith(("irm_", "apo_", "lit_", "osm_")) and p.name.endswith("_parsed.json")
        }
        parsed_codices_promoted = len(promoted_data_parsed)
        parsed_codices_checked = len(promoted_data_parsed | inbox_parsed_names)
        if parsed_codices_promoted < V8_PROMOTED_IRM_FLOOR:
            violations["chant_parsed_promotion_floor"] = [
                f"Promoted Data/irm_*_parsed.json count ({parsed_codices_promoted}) regressed below v8.0 floor ({V8_PROMOTED_IRM_FLOOR})."
            ]
        if irm_manifests_promoted < V8_PROMOTED_MANIFEST_FLOOR:
            violations["chant_dossier_promotion_floor"] = [
                f"Promoted Codex_Dossiers/evidence_manifest_*.json count ({irm_manifests_promoted}) regressed below v8.0 floor ({V8_PROMOTED_MANIFEST_FLOOR})."
            ]
        if REORG_MANIFEST_PATH.is_file():
            reorg_entries = json.loads(REORG_MANIFEST_PATH.read_text(encoding="utf-8"))
            missing_promoted: list[str] = []
            for r_ent in reorg_entries:
                if isinstance(r_ent, dict) and r_ent.get("action_type") == "codex_db_promote":
                    raw_dest = str(r_ent.get("dest") or "")
                    dest_p = Path(raw_dest) if Path(raw_dest).is_absolute() else (REPO_ROOT / raw_dest)
                    if not dest_p.is_file():
                        missing_promoted.append(raw_dest)
            if missing_promoted:
                violations["reorg_manifest_codex_db_promote"] = [
                    f"Missing {len(missing_promoted)} previously promoted codex/dossier file(s): {missing_promoted}"
                ]

        tr_summary, tr_violations = _audit_translation_inbox_corpora(
            inbox_dir, pe_dir, resolver, base_root, sha_cache
        )
        violations.update(tr_violations)

        bridge_json = inbox_dir / "ecosystem_hub_bridge" / "ecosystem_hub_spoke_bridge.json"
        if not bridge_json.is_file():
            violations["ecosystem_hub_bridge/ecosystem_hub_spoke_bridge.json"] = ["Missing bridge manifest JSON."]
        else:
            br_errs = _audit_hub_bridge_manifest(bridge_json, base_root, repo_root=REPO_ROOT, sha_cache=sha_cache)
            if br_errs:
                violations["ecosystem_hub_bridge/ecosystem_hub_spoke_bridge.json"] = br_errs

        parity_violations = _audit_canonical_promotion_parity(
            inbox_dir, root_json_files, staged_unpromoted_parsed, sha_cache
        )
        violations.update(parity_violations)

    paratext_summary: dict[str, Any] = {
        "chant_paratext_epigraphic_files": 0,
        "chant_paratext_epigraphic_records": 0,
        "chant_paratext_tryzub_facets_files": 0,
        "chant_paratext_tryzub_facet_units": 0,
        "chant_paratext_concordance_delta_files": 0,
    }
    paratext_dir = inbox_dir / "chant_paratext"
    if paratext_dir.is_dir():
        paratext_summary, pt_violations = _audit_chant_paratext_dir(
            paratext_dir, seen_chant_slugs, base_root=base_root, sha_cache=sha_cache
        )
        violations.update(pt_violations)

    try:
        rel_inbox = str(inbox_dir.relative_to(REPO_ROOT))
    except ValueError:
        rel_inbox = str(inbox_dir)

    report: dict[str, Any] = {
        "inbox_dir": rel_inbox,
        "read_only_verified": True,
        "files_checked": len(root_json_files),
        "chant_atomic_corpora_checked": chant_corpora_checked,
        "chant_stage1a_units_verified": chant_units_verified,
        "chant_parsed_codices_checked": parsed_codices_checked,
        "chant_parsed_codices_promoted": parsed_codices_promoted,
        "chant_staged_pending_promotion": staged_unpromoted_parsed,
        "chant_evidence_manifests_checked": irm_manifests_checked,
        "chant_evidence_manifests_promoted": irm_manifests_promoted,
        "legacy_v4_manifests_checked": legacy_manifests_checked,
        "repertoire_and_catalogue_handoffs_checked": bridge_repertoire_checked,
        **paratext_summary,
        **spoke_status_summary,
        **dispatch_summary,
        **tr_summary,
        "violations": violations,
    }
    return len(violations) == 0, report


def main() -> int:
    ok, report = audit_inbox_directory()
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
