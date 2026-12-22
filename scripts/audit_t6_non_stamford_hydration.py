#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage 4 (Plan P6 / T6) — Non-Stamford Corpus Hydration & Recension Provenance Auditor.

Capabilities:
1. `--hydrate`:
   - Hydrates verified, non-gap Sheptytsky 2021 propers from
     `../Festal Propers Comparisons/data/databases/text_sheptytsky.json` into
     `Data/Service Books/Recensions/Sheptytsky 2021/JSON/assets/text_menaion.json`
     and `text_pentecostarion.json` (zero fabrication; skips all `[UNRESOLVED_CANONICAL_GAP` stubs).
   - Generates pointer-only `json_db/lviv/lviv_witness_key_map.json` (zero hardcoded
     liturgical text strings per Master Rule 7) mapping verified Hub keys to
     `Shared_Lexicon` `galician_synodal_critical` / `kyivan_prenikonian_critical` SIDs.
   - Leaves all 6 Royal Doors `documented_source_absent` `{}` shards untouched
     (zero Stamford copy-paste per ZERO-GEN-01..04).
2. `--census`:
   - Sweeps the exact 651-date Helium 365+35 calendar matrix (`helium_365_35_normative_golden.json`)
     across `royal_doors`, `lviv`, `sheptytsky_2021`, and `stamford_2014` (`strict=True` and
     `strict=False`) in lean mode (`load_atomic_corpus=False`), recording exact `N / Total`
     native, explicit-fallback, historical-witness, silent-fallback (must be `0`), and
     `TYPED_CORPUS_GAP` counts into `--out`.
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import date, datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ruthenian_engine import RuthenianEngine

GOLDEN_PATH = REPO_ROOT / "reports" / "audit_results" / "helium_365_35_normative_golden.json"
DEFAULT_OUT = REPO_ROOT / "reports" / "audit_results" / "t6_recension_coverage_baseline.json"
FPC_SHEPTYTSKY_PATH = REPO_ROOT.parent / "Festal Propers Comparisons" / "data" / "databases" / "text_sheptytsky.json"
SHEPTYTSKY_ASSETS_DIR = REPO_ROOT / "Data" / "Service Books" / "Recensions" / "Sheptytsky 2021" / "JSON" / "assets"
LVIV_KEY_MAP_PATH = REPO_ROOT / "json_db" / "lviv" / "lviv_witness_key_map.json"
SL_DIR = REPO_ROOT.parent / "Shared_Lexicon" / "atomic_corpus"


def load_helium_651_dates() -> list[date]:
    if GOLDEN_PATH.is_file():
        data = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
        entries = data.get("dates") or data.get("entries") or data.get("results") or {}
        if isinstance(entries, dict):
            parsed = []
            for k in entries:
                if len(k) == 10 and k[4] == "-" and k[7] == "-":
                    parsed.append(date.fromisoformat(k))
            if parsed:
                return sorted(set(parsed))
        elif isinstance(entries, list):
            parsed = [date.fromisoformat(str(e["date"])) for e in entries if isinstance(e, dict) and e.get("date")]
            if parsed:
                return sorted(set(parsed))
    # Fallback: full 2026 calendar year
    from datetime import timedelta
    d0 = date(2026, 1, 1)
    return [d0 + timedelta(days=i) for i in range(365)]


def hydrate_sheptytsky_from_fpc(dry_run: bool = False) -> dict:
    if not FPC_SHEPTYTSKY_PATH.is_file():
        return {"status": "SKIPPED_MISSING_FPC", "menaion_added": 0, "pentecostarion_added": 0}
    eng = RuthenianEngine(base_dir=str(REPO_ROOT), version="sheptytsky_2021", load_atomic_corpus=False)
    existing_keys = set(eng.sheptytsky_printed_db.keys())
    fpc_data = json.loads(FPC_SHEPTYTSKY_PATH.read_text(encoding="utf-8"))

    menaion_out = {
        "file_metadata": {
            "recension": "Sheptytsky 2021",
            "source": "Festal Propers Comparisons/data/databases/text_sheptytsky.json",
            "generated_by": "scripts/audit_t6_non_stamford_hydration.py",
            "policy": "Verified non-gap entries only (ZERO-GEN-01..04; SGC-04 gap stubs excluded)",
        }
    }
    pent_out = {
        "file_metadata": {
            "recension": "Sheptytsky 2021",
            "source": "Festal Propers Comparisons/data/databases/text_sheptytsky.json",
            "generated_by": "scripts/audit_t6_non_stamford_hydration.py",
            "policy": "Verified non-gap entries only (ZERO-GEN-01..04; SGC-04 gap stubs excluded)",
        }
    }

    skipped_gaps = 0
    for k, v in sorted(fpc_data.items()):
        if k == "file_metadata":
            continue
        norm_k = k[:-3] if k.endswith("_en") else k
        if norm_k in existing_keys:
            continue
        txt = v.get("content", "") if isinstance(v, dict) else str(v)
        if not txt.strip() or "[UNRESOLVED_CANONICAL_GAP" in txt or "[TYPED_CORPUS_GAP" in txt:
            skipped_gaps += 1
            continue
        rec = dict(v) if isinstance(v, dict) else {"content": txt}
        rec["id"] = norm_k
        rec.setdefault("source", "Sheptytsky Institute Anthology (FPC Verified)")
        if norm_k.startswith("pentecostarion."):
            pent_out[norm_k] = rec
        else:
            menaion_out[norm_k] = rec

    menaion_count = len(menaion_out) - 1
    pent_count = len(pent_out) - 1
    if not dry_run:
        SHEPTYTSKY_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
        if menaion_count > 0:
            (SHEPTYTSKY_ASSETS_DIR / "text_menaion.json").write_text(
                json.dumps(menaion_out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
        if pent_count > 0:
            (SHEPTYTSKY_ASSETS_DIR / "text_pentecostarion.json").write_text(
                json.dumps(pent_out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
    return {
        "status": "DRY_RUN" if dry_run else "HYDRATED",
        "menaion_added": menaion_count,
        "pentecostarion_added": pent_count,
        "skipped_gap_stubs": skipped_gaps,
    }


def build_lviv_witness_key_map(dry_run: bool = False) -> dict:
    """
    Build pointer-only json_db/lviv/lviv_witness_key_map.json (zero hardcoded liturgical text)
    mapping verified Hub keys to Shared_Lexicon SIDs that genuinely hold galician_synodal_critical
    or kyivan_prenikonian_critical / 1617 Kopystensky / 1491 Fiol witnesses.
    """
    db_path = SL_DIR / "witness_coordinate_cube.sqlite"
    idx_path = SL_DIR / "master_dot_byte_index.json"
    corpus_path = SL_DIR / "master_liturgical_corpus.json"
    if not (db_path.is_file() and idx_path.is_file() and corpus_path.is_file()):
        return {"status": "SKIPPED_MISSING_SHARED_LEXICON", "mapped_keys": 0}

    idx = json.loads(idx_path.read_text(encoding="utf-8"))
    sid_to_loc = {v[0]: (int(v[1]), int(v[2])) for v in (idx.get("dots") or {}).values() if isinstance(v, list) and len(v) >= 3}
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    cur = con.cursor()
    # Query Hub-style dot keys (horologion.*, liturgikon.*, octoechos.*, menaion.*, triodion.*, pentecostarion.*)
    rows = cur.execute(
        "SELECT alias_key, canonical_slot_id FROM hub_slot_aliases "
        "WHERE alias_key LIKE 'horologion.%' OR alias_key LIKE 'liturgikon.%' "
        "OR alias_key LIKE 'octoechos.%' OR alias_key LIKE 'menaion.%' "
        "OR alias_key LIKE 'triodion.%' OR alias_key LIKE 'pentecostarion.%'"
    ).fetchall()
    con.close()

    mappings: dict[str, str] = {}
    checked_sids: dict[str, bool] = {}
    with open(corpus_path, "rb") as fh:
        for alias_k, sid in rows:
            if alias_k in mappings or sid not in sid_to_loc:
                continue
            if ".vespers." in alias_k and "little_vespers" not in alias_k and any(
                b in sid for b in ("-LITTLE_VESPERS-", "-LITURGY-", "-MATINS-")
            ):
                continue
            if ".matins." in alias_k and any(b in sid for b in ("-LITTLE_VESPERS-", "-VESPERS-", "-LITURGY-")):
                continue
            if sid not in checked_sids:
                off, length = sid_to_loc[sid]
                fh.seek(off)
                obj = json.loads(fh.read(length).decode("utf-8"))
                ew = obj.get("english_reception_witnesses") or obj.get("recension_witnesses") or {}
                hw = obj.get("historical_source_witnesses") or {}
                has_lviv = any(
                    isinstance(ew.get(wk), dict) and bool((ew.get(wk).get("text") or "").strip())
                    for wk in ("galician_synodal_critical", "lviv_2010", "lviv")
                ) or any(
                    isinstance((ew.get(hk) or hw.get(hk)), dict)
                    and bool(((ew.get(hk) or hw.get(hk)).get("text") or "").strip())
                    for hk in ("1617_kyiv_kopystensky_horologion", "1491_krakow_fiol_horologion", "kyivan_prenikonian_critical")
                )
                checked_sids[sid] = has_lviv
            if checked_sids[sid]:
                mappings[alias_k] = sid

    payload = {
        "schema_version": "1.0.0",
        "recension": "lviv",
        "policy": "Pointer-only key->structural_id map (zero hardcoded liturgical text per Master Rule 7)",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_mapped_keys": len(mappings),
        "mappings": dict(sorted(mappings.items())),
    }
    if not dry_run:
        LVIV_KEY_MAP_PATH.parent.mkdir(parents=True, exist_ok=True)
        LVIV_KEY_MAP_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"status": "DRY_RUN" if dry_run else "GENERATED", "mapped_keys": len(mappings)}


def run_census(dates: list[date], recensions: list[str]) -> dict:
    results = {}
    for rec in recensions:
        strict_modes = [True] if rec == "stamford_2014" else [True, False]
        for strict in strict_modes:
            eng = RuthenianEngine(
                base_dir=str(REPO_ROOT),
                version=rec,
                strict_corpus_mode=strict,
                load_atomic_corpus=False,
            )
            orig_get_text = eng.get_text
            stats = {
                "recension": rec,
                "strict_corpus_mode": strict,
                "dates_swept": len(dates),
                "total_get_text_calls": 0,
                "native_hits": 0,
                "explicit_fallback": 0,
                "historical_witness": 0,
                "silent_fallback": 0,
                "typed_corpus_gap": 0,
                "fallback_sources": Counter(),
                "unique_keys": set(),
                "unique_gaps": set(),
            }

            def tracked_get_text(text_id, *args, **kwargs):
                res = orig_get_text(text_id, *args, **kwargs)
                stats["total_get_text_calls"] += 1
                stats["unique_keys"].add(str(text_id))
                if not isinstance(res, dict):
                    return res
                if res.get("is_missing") or res.get("is_canonical_gap") or res.get("slot_provenance") == "TYPED_CORPUS_GAP":
                    stats["typed_corpus_gap"] += 1
                    stats["unique_gaps"].add(str(text_id))
                elif res.get("slot_provenance") == "HISTORICAL_WITNESS":
                    stats["historical_witness"] += 1
                elif res.get("is_fallback"):
                    if res.get("provenance_pill"):
                        stats["explicit_fallback"] += 1
                        stats["fallback_sources"][str(res.get("recension_resolved") or "unknown")] += 1
                    else:
                        stats["silent_fallback"] += 1
                else:
                    rr = str(res.get("recension_resolved") or rec).lower()
                    if rr not in (rec.lower(), "system", "directive", ""):
                        stats["silent_fallback"] += 1
                    else:
                        stats["native_hits"] += 1
                return res

            eng.get_text = tracked_get_text
            for d in dates:
                ctx = eng.get_liturgical_context(d)
                rub = eng.resolve_rubrics(ctx)
                eng.generate_full_booklet(ctx, rub)

            key = f"{rec}__strict_{str(strict).lower()}"
            total = max(1, stats["total_get_text_calls"])
            results[key] = {
                "recension": rec,
                "strict_corpus_mode": strict,
                "dates_swept": stats["dates_swept"],
                "total_get_text_calls": stats["total_get_text_calls"],
                "native_hits": stats["native_hits"],
                "native_pct": round(100.0 * stats["native_hits"] / total, 2),
                "explicit_fallback": stats["explicit_fallback"],
                "explicit_fallback_pct": round(100.0 * stats["explicit_fallback"] / total, 2),
                "historical_witness": stats["historical_witness"],
                "silent_fallback": stats["silent_fallback"],
                "typed_corpus_gap": stats["typed_corpus_gap"],
                "typed_corpus_gap_pct": round(100.0 * stats["typed_corpus_gap"] / total, 2),
                "fallback_sources": dict(stats["fallback_sources"]),
                "unique_keys_count": len(stats["unique_keys"]),
                "unique_gaps_count": len(stats["unique_gaps"]),
            }
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="T6 Non-Stamford Corpus Hydration & Provenance Auditor")
    parser.add_argument("--hydrate", action="store_true", help="Hydrate verified Sheptytsky 2021 shards & Lviv pointer map")
    parser.add_argument("--census", action="store_true", help="Run 651-date coverage & zero-silent-fallback census")
    parser.add_argument("--dry-run", action="store_true", help="Dry-run without writing hydration shards")
    parser.add_argument("--limit-dates", type=int, default=0, help="Optional date cap for quick smoke tests")
    parser.add_argument("--out", type=str, default=str(DEFAULT_OUT), help="Output JSON report path")
    args = parser.parse_args()

    report = {
        "schema_version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "hydration": {},
        "census": {},
    }

    if args.hydrate:
        report["hydration"]["sheptytsky_2021"] = hydrate_sheptytsky_from_fpc(dry_run=args.dry_run)
        report["hydration"]["lviv_witness_key_map"] = build_lviv_witness_key_map(dry_run=args.dry_run)

    if args.census:
        dates = load_helium_651_dates()
        if args.limit_dates > 0:
            dates = dates[: args.limit_dates]
        report["dates_count"] = len(dates)
        report["census"] = run_census(dates, ["royal_doors", "lviv", "sheptytsky_2021", "stamford_2014"])
        total_silent = sum(v["silent_fallback"] for v in report["census"].values())
        report["total_silent_fallbacks"] = total_silent
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps(report, indent=2, ensure_ascii=False))
    if args.census and report.get("total_silent_fallbacks", 0) > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
