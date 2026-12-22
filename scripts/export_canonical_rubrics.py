#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Deterministic Layer-1 Canonical Canonical Rubric Exporter.

Generates schema-validated, line-anchored, SHA-256-pinned Canonical Rubric JSON
exports in `Data/Output/canonical_rubric_exports/<service_slug>.json` + `manifest.json`
directly from Typikon Coded's canonical JSON databases (`01*_struct_*.json`,
`02a_logic_general.json`, `service_book_partitions.json`) and verified primary
source line slices (`Final_Dolnytsky_part1_structure.md`,
`Final_Dolnytsky_part2_general_rubrics.md`, `Ordo_Celebrationis_1996_CLEAN.md`).

Zero LLM synthesis. Downstream spokes (e.g., Parish Administration) MUST consume
these exports read-only and verify `export_sha256` against `manifest.json`.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
else:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

EXPORT_DIR = PROJECT_ROOT / "Data" / "Output" / "canonical_rubric_exports"
SCHEMA_PATH = PROJECT_ROOT / "schemas" / "canonical_rubric_export.schema.json"

DOL_PART1_REL = "Data/Service Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part1_structure.md"
DOL_PART2_REL = "Data/Service Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part2_general_rubrics.md"
ORDO_REL = "Data/Service Books/Typikon/Ordo/Ordo_Celebrationis_1996_CLEAN.md"

BANNED_TERMS = (
    "holy doors",
    "sedalion",
    "heirmos",
    "heirmoi",
    "last supper",
    "prokimenon",
    "prokimena",
    "anabathmoi",
)

PROHIBITED_GV_CASES = [
    "CASE_02",
    "CASE_02a",
    "CASE_02b",
    "CASE_03",
    "CASE_03a",
    "CASE_09",
    "CASE_14",
    "CASE_20",
]

AUTHORIZED_GV_CASES = [
    "CASE_01",
    "CASE_01a",
    "CASE_01_6st",
    "CASE_04",
    "CASE_05",
    "CASE_06",
    "CASE_07",
    "CASE_08",
    "CASE_10",
    "CASE_11",
    "CASE_12",
    "CASE_13",
    "CASE_15",
    "CASE_16",
    "CASE_17",
    "CASE_18",
    "CASE_19",
]

AUTHORIZED_DV_CASES = list(PROHIBITED_GV_CASES)
PROHIBITED_DV_CASES = ["CASE_01", "CASE_04", "CASE_05", "CASE_06", "CASE_07", "CASE_10", "CASE_12"]

AUTHORIZED_GM_CASES = [
    "CASE_01",
    "CASE_04",
    "CASE_05",
    "CASE_06",
    "CASE_07",
    "CASE_08",
    "CASE_10",
    "CASE_11",
    "CASE_12",
    "CASE_13",
    "CASE_15",
    "CASE_16",
    "CASE_17",
    "CASE_18",
    "CASE_19",
]
PROHIBITED_GM_CASES = ["CASE_02", "CASE_03", "CASE_09", "CASE_14"]


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_canonical_json(obj: Any) -> str:
    encoded = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return _sha256_bytes(encoded)


def _sha256_file(rel_path: str) -> str:
    full_path = PROJECT_ROOT / rel_path
    if not full_path.is_file():
        raise FileNotFoundError(f"Missing primary source file: {rel_path}")
    return _sha256_bytes(full_path.read_bytes())


def _collect_all_struct_node_ids() -> set[str]:
    node_ids: set[str] = set()
    for p in sorted((PROJECT_ROOT / "json_db").glob("01*_struct_*.json")):
        data = json.loads(p.read_text(encoding="utf-8"))

        def _walk(obj: Any) -> None:
            if isinstance(obj, dict):
                if isinstance(obj.get("id"), str):
                    node_ids.add(obj["id"])
                for v in obj.values():
                    _walk(v)
            elif isinstance(obj, list):
                for item in obj:
                    _walk(item)

        _walk(data)
    return node_ids


def _parse_line_range(source_lines: str) -> Tuple[int, int]:
    m = re.fullmatch(r"L(\d+)(?:-L(\d+))?", source_lines)
    if not m:
        raise ValueError(f"Invalid source_lines format: {source_lines}")
    start = int(m.group(1))
    end = int(m.group(2) or start)
    if start < 1 or end < start:
        raise ValueError(f"Invalid line range bounds: {source_lines}")
    return start, end


def _hash_line_slice(rel_path: str, source_lines: str) -> str:
    full_path = PROJECT_ROOT / rel_path
    if not full_path.is_file():
        raise FileNotFoundError(f"Cited source_file missing on disk: {rel_path}")
    lines = full_path.read_text(encoding="utf-8").splitlines()
    start, end = _parse_line_range(source_lines)
    if end > len(lines):
        raise ValueError(f"Line range {source_lines} exceeds {rel_path} length ({len(lines)} lines)")
    excerpt = "\n".join(lines[start - 1 : end]).strip()
    if not excerpt:
        raise ValueError(f"Empty excerpt at {rel_path}:{source_lines}")
    return _sha256_bytes(excerpt.encode("utf-8"))


def _verify_ordo_refs(ordo_ref: str, ordo_text: str) -> None:
    if ordo_ref == "N/A":
        return
    nums = [int(x) for x in re.findall(r"§(\d+)", ordo_ref)]
    if not nums:
        raise ValueError(f"Unparseable ordo_ref: {ordo_ref}")
    for num in nums:
        if not re.search(rf"^#####\s+{num}\.\s+", ordo_text, re.MULTILINE):
            raise ValueError(f"Ordo §{num} not found in {ORDO_REL}")


def _verify_terminology(entry_id: str, text: str) -> None:
    for banned in BANNED_TERMS:
        if re.search(rf"\b{re.escape(banned)}\b", text, re.IGNORECASE):
            raise ValueError(f"UGCC terminology violation in {entry_id}: found banned term '{banned}'")


def _build_citation(
    source_file: str,
    source_lines: str,
    dolnytsky_section: str,
    ordo_ref: str,
    ordo_text: str,
) -> Dict[str, str]:
    _verify_ordo_refs(ordo_ref, ordo_text)
    return {
        "source_file": source_file,
        "source_lines": source_lines,
        "dolnytsky_section": dolnytsky_section,
        "ordo_ref": ordo_ref,
        "excerpt_sha256": _hash_line_slice(source_file, source_lines),
    }


def _finalize_entry(raw_entry: Dict[str, Any], valid_node_ids: set[str], ordo_text: str) -> Dict[str, Any]:
    for nid in raw_entry["json_node_ids"]:
        if nid not in valid_node_ids:
            raise ValueError(f"Unknown json_node_id '{nid}' in {raw_entry['entry_id']}")
    _verify_terminology(raw_entry["entry_id"], raw_entry["text"])
    citations = [
        _build_citation(
            c["source_file"],
            c["source_lines"],
            c["dolnytsky_section"],
            c["ordo_ref"],
            ordo_text,
        )
        for c in raw_entry["citations"]
    ]
    entry: Dict[str, Any] = {
        "entry_id": raw_entry["entry_id"],
        "appendix_id": raw_entry["appendix_id"],
        "appendix_title": raw_entry["appendix_title"],
        "station_id": raw_entry["station_id"],
        "json_node_ids": raw_entry["json_node_ids"],
        "audience": raw_entry["audience"],
        "case_ids": raw_entry["case_ids"],
        "excluded_case_ids": raw_entry["excluded_case_ids"],
        "text": raw_entry["text"],
        "citations": citations,
    }
    if raw_entry.get("non_layer1_boundaries"):
        entry["non_layer1_boundaries"] = raw_entry["non_layer1_boundaries"]
    entry["entry_sha256"] = _sha256_canonical_json(entry)
    return entry


def _build_paradigm_matrix(service_slug: str, partitions: Dict[str, Any], logic_02a: Dict[str, Any]) -> List[Dict[str, Any]]:
    # Map CASE_ID -> (readable_source_file, readable_source_lines, dolnytsky_section)
    meta_by_id: Dict[str, Dict[str, Any]] = {}
    for k, v in logic_02a.get("logic_definitions", {}).items():
        if isinstance(v, dict) and isinstance(v.get("id"), str) and "canonical_export_meta" in v:
            meta_by_id[v["id"]] = v["canonical_export_meta"]

    binder_key = "BINDER_I_VIGIL_FESTAL" if service_slug in ("great_vespers", "great_matins") else "BINDER_II_DAILY_LENTEN"
    svc = partitions["binders"][binder_key]["services"][service_slug]

    matrix: List[Dict[str, Any]] = []
    for status, key in (("authorized", "authorized_paradigms"), ("prohibited", "prohibited_paradigms")):
        for item in svc.get(key, []):
            cid = item["id"]
            base_cid = re.sub(r"([a-z]|_6st)$", "", cid)
            meta = meta_by_id.get(cid) or meta_by_id.get(base_cid)
            if not meta:
                raise ValueError(f"Missing canonical_export_meta in 02a_logic_general.json for {cid}")
            row: Dict[str, Any] = {
                "case_id": cid,
                "status": status,
                "name": item.get("name") or item.get("reason", cid),
                "dolnytsky_section": meta["dolnytsky_section"],
                "source_file": meta["readable_source_file"],
                "source_lines": meta["readable_source_lines"],
            }
            if "day" in item:
                row["day"] = item["day"]
            if "stichera_count_allowed" in item:
                row["stichera_count_allowed"] = item["stichera_count_allowed"]
            elif "stichera_count" in item:
                row["stichera_count_allowed"] = [item["stichera_count"]]
            if status == "prohibited" and "reason" in item:
                row["reason"] = item["reason"]
            # Verify line slice exists
            _hash_line_slice(row["source_file"], row["source_lines"])
            matrix.append(row)
    return matrix


def _service_specs() -> Dict[str, Dict[str, Any]]:
    return {
        "great_vespers": {
            "service_name": "Great Vespers (Vesperae magnae)",
            "provenance_files": [
                "json_db/01h_struct_vespers.json",
                "json_db/01j_struct_litiya.json",
                "json_db/02a_logic_general.json",
                "json_db/service_book_partitions.json",
                DOL_PART1_REL,
                DOL_PART2_REL,
                ORDO_REL,
            ],
            "entries": [
                {
                    "entry_id": "CANONICAL_RUBRIC.GREAT_VESPERS.01",
                    "appendix_id": "GV-ST-01",
                    "appendix_title": "Opening Rite, Vesting, & Psalm 103",
                    "station_id": "gv_01_opening",
                    "json_node_ids": ["vesting_rite", "opening_vigil", "horologion.psalm_103_vigil"],
                    "audience": "clergy_ceremonial",
                    "case_ids": AUTHORIZED_GV_CASES,
                    "excluded_case_ids": PROHIBITED_GV_CASES,
                    "text": (
                        "With All-Night Vigil (Ordo §54–§56; Dolnytsky Part I §1.2.1.1–2): The priest vests in epitrachelion "
                        "and phelonion, opens the Royal Doors, performs the Great Incensation (or the deacon censes where "
                        "customary, Ordo §55), and exclaims 'Glory to the Holy, Consubstantial, Life-Creating, and Undivided "
                        "Trinity...' Immediately after 'Come, let us worship' (3x) and the start of Psalm 103, the priest "
                        "closes the Royal Doors, removes the phelonion, and reads the Prayers of Light quietly before the closed "
                        "Royal Doors. Without Vigil (standalone Great Vespers, Ordo §29–§31): Vested in epitrachelion only before "
                        "the closed Royal Doors, the priest exclaims 'Blessed is our God...', introductory prayers are read, and "
                        "Psalm 103 begins while the priest recites the Prayers of Light."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART1_REL,
                            "source_lines": "L26-L73",
                            "dolnytsky_section": "Part I §1.2.1.1-2",
                            "ordo_ref": "Ordo §54, §55, §56",
                        }
                    ],
                },
                {
                    "entry_id": "CANONICAL_RUBRIC.GREAT_VESPERS.02",
                    "appendix_id": "GV-ST-02",
                    "appendix_title": "The Kathisma ('Blessed Is the Man')",
                    "station_id": "gv_04_kathisma",
                    "json_node_ids": ["kathisma_vigil", "small_litany"],
                    "audience": "kliros",
                    "case_ids": AUTHORIZED_GV_CASES,
                    "excluded_case_ids": PROHIBITED_GV_CASES,
                    "text": (
                        "On Saturday evenings for Sunday (CASE_01, 04, 06, 08, 11, 13, 15, 17, 19), the entire First Kathisma "
                        "('Blessed is the man', all three antiphons) is sung, followed by the Small Litany. On weekday evenings "
                        "preceding a Polyeleos or Vigil saint (CASE_05, 07, 16, 18), only the 1st antiphon of Kathisma 1 is sung. "
                        "On weekday Great Feasts of the Lord (CASE_10), the Kathisma is omitted on weekdays (3 antiphons if on "
                        "Saturday evening for Sunday; 1st antiphon if on Sunday evening for Monday). Weekday Great Doxology feasts "
                        "without Polyeleos (CASE_02b) are NOT served at Great Vespers; they follow Daily Vespers."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L310-L312",
                            "dolnytsky_section": "Part II §2.5",
                            "ordo_ref": "Ordo §32",
                        },
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L510-L512",
                            "dolnytsky_section": "Part II §2.10",
                            "ordo_ref": "Ordo §32",
                        },
                    ],
                },
                {
                    "entry_id": "CANONICAL_RUBRIC.GREAT_VESPERS.03",
                    "appendix_id": "GV-ST-03",
                    "appendix_title": "Lord, I Have Cried — Stichera Counts & Paradigm Distribution",
                    "station_id": "gv_06_lucernarium",
                    "json_node_ids": ["censing_lord_i_have_cried", "lord_i_have_cried_10"],
                    "audience": "kliros",
                    "case_ids": AUTHORIZED_GV_CASES,
                    "excluded_case_ids": PROHIBITED_GV_CASES,
                    "text": (
                        "Saturday evenings for Sunday (10 stichera): Ordinary Sunday + 1 Simple Saint = 7 Resurrection + 3 Saint "
                        "(CASE_01); 2 Simple Saints = 4 Res + 3 St1 + 3 St2 (CASE_01a); Saint on 6 = 6 Res + 4 Saint (CASE_01_6st); "
                        "Polyeleos/Vigil/Theotokos Feast/Apodosis = 4 Res + 6 Saint/Feast (CASE_04, 06, 11, 17, 19); Forefeast or "
                        "Afterfeast + Simple Saint = 4 Res + 3 Feast + 3 Saint (CASE_08, 13). Great Feasts of the Lord (CASE_10), "
                        "Weekday Feasts of the Theotokos (CASE_12), and Weekday Vigil Saints (CASE_07): 8 stichera all to the "
                        "Feast/Saint (Afterfeast + Polyeleos/Vigil = 3 Feast + 5 Saint, CASE_16, 18). Weekday Polyeleos Saints "
                        "(CASE_05, lowest weekday rank for Great Vespers): 6 or 8 stichera, all to the saint per the Menaion. "
                        "Service-Rank Exclusion: Weekday Simple Saints, Saints on 6 / Great Doxology without Polyeleos (CASE_02b), "
                        "and Weekday Apodoses (CASE_20) belong strictly to Daily Vespers."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L310-L317",
                            "dolnytsky_section": "Part II §2.5",
                            "ordo_ref": "Ordo §33",
                        },
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L510-L517",
                            "dolnytsky_section": "Part II §2.10",
                            "ordo_ref": "Ordo §33",
                        },
                    ],
                },
                {
                    "entry_id": "CANONICAL_RUBRIC.GREAT_VESPERS.04",
                    "appendix_id": "GV-ST-04",
                    "appendix_title": "Evening Entrance, O Joyful Light, Prokeimenon, & Paremias",
                    "station_id": "gv_07_little_entrance",
                    "json_node_ids": ["censing_entrance", "doors_entrance", "entrance_great", "prokeimenon_readings"],
                    "audience": "clergy_ceremonial",
                    "case_ids": AUTHORIZED_GV_CASES,
                    "excluded_case_ids": PROHIBITED_GV_CASES,
                    "text": (
                        "An Evening Entrance with censer is always made at Great Vespers (Ordo §34, §46; Dolnytsky Part I §1.2.1.3): "
                        "the priest vests in the phelonion, opens the Royal Doors at 'Glory...', exits via the northern door, "
                        "recites the Entrance Prayer quietly, exclaims 'Wisdom! Stand aright!', and enters through the Royal Doors "
                        "during 'O Joyful Light'. On Saturday evenings the Great Prokeimenon 'The Lord reigns' is sung; on weekday "
                        "Polyeleos, Vigil, and Great Feasts, the daily Prokeimenon (Great Prokeimenon on Friday eve for Saturday on "
                        "a Feast of the Lord) is followed by 3 Old Testament readings (Paremias)."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART1_REL,
                            "source_lines": "L104-L148",
                            "dolnytsky_section": "Part I §1.2.1.3-4",
                            "ordo_ref": "Ordo §34, §35, §46, §47",
                        }
                    ],
                },
                {
                    "entry_id": "CANONICAL_RUBRIC.GREAT_VESPERS.05",
                    "appendix_id": "GV-ST-05",
                    "appendix_title": "The Litiya (All-Night Vigil Only)",
                    "station_id": "gv_14_litiya",
                    "json_node_ids": ["litiya_rite", "litiya_procession", "litiya_petitions"],
                    "audience": "clergy_ceremonial",
                    "case_ids": ["CASE_06", "CASE_07", "CASE_10", "CASE_11", "CASE_12", "CASE_17", "CASE_18"],
                    "excluded_case_ids": PROHIBITED_GV_CASES,
                    "non_layer1_boundaries": [
                        "HOROLOGION_CITATION_STATUS: PENDING_ROME_1950_CASOSLOV_VERIFICATION (Neither Dolnytsky Part I §1.2.1.6 nor Ordo §57 prescribes numeric 'Lord, have mercy' counts).",
                        "LAYER_3_SEPARATION: Parish abridged Litiya repetition counts (e.g., 2 petitions with 12x responses) belong strictly to Layer 3 (PARISH_PRACTICE.*) and must never be stamped under Dolnytsky Part I §1.2.",
                    ],
                    "text": (
                        "Celebrated ONLY when Great Vespers is joined to an All-Night Vigil (Ordo §57; Dolnytsky Part I §1.2.1.6); "
                        "omitted at standalone Great Vespers. After 'May the might of Your kingdom...', clergy and choir process "
                        "to the narthex singing the Litiya stichera; after censing, the deacon intones the Litiya petitions "
                        "('O God, save Your people...') and the priest exclaims 'Hear us, O God...', 'Peace be with all', and "
                        "'Sovereign Lord Most Merciful...' before returning to the tetrapod. Neither Dolnytsky Part I §1.2.1.6 "
                        "nor Ordo §57 prescribes numeric 'Lord, have mercy' repetition counts; petition response counts are governed "
                        "by the Horologion / Časoslov (pending local Rome 1950 Časoslov verification), and any parish abridgment "
                        "is a separate Layer-3 adaptation."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART1_REL,
                            "source_lines": "L158-L181",
                            "dolnytsky_section": "Part I §1.2.1.6",
                            "ordo_ref": "Ordo §57",
                        }
                    ],
                },
                {
                    "entry_id": "CANONICAL_RUBRIC.GREAT_VESPERS.06",
                    "appendix_id": "GV-ST-06",
                    "appendix_title": "Aposticha Distribution",
                    "station_id": "gv_15_aposticha",
                    "json_node_ids": ["aposticha"],
                    "audience": "kliros",
                    "case_ids": AUTHORIZED_GV_CASES,
                    "excluded_case_ids": PROHIBITED_GV_CASES,
                    "text": (
                        "On Sundays (CASE_01, 04, 06), sing the 4 Resurrection Aposticha of the Octoechos in the Tone of the Week "
                        "with their refrains; Glory: Saint Doxastikon (if appointed); Both now: Sunday Aposticha Theotokion in "
                        "the tone of the Doxastikon (on Sundays with Forefeast, Afterfeast, or Apodosis — CASE_08, 13, 15, 17, 19 — "
                        "Both now is of the Feast/Forefeast/Afterfeast). On weekday Polyeleos or Vigil saints (CASE_05, 07), sing "
                        "all stichera to the saint with his refrains, Glory: Saint Doxastikon, Both now: Sunday Aposticha "
                        "Theotokion in the tone of the Doxastikon. On Great Feasts of the Lord and Theotokos (CASE_10, 12), sing "
                        "all stichera of the Feast."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L315-L315",
                            "dolnytsky_section": "Part II §2.5",
                            "ordo_ref": "Ordo §38",
                        },
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L366-L366",
                            "dolnytsky_section": "Part II §2.8",
                            "ordo_ref": "Ordo §38",
                        },
                    ],
                },
                {
                    "entry_id": "CANONICAL_RUBRIC.GREAT_VESPERS.07",
                    "appendix_id": "GV-ST-07",
                    "appendix_title": "Dismissal Troparia (Standalone Great Vespers vs. Vigil)",
                    "station_id": "gv_17_dismissal_troparia",
                    "json_node_ids": ["nunc_dimittis_trisagion", "troparia_resurrectional"],
                    "audience": "kliros",
                    "case_ids": AUTHORIZED_GV_CASES,
                    "excluded_case_ids": PROHIBITED_GV_CASES,
                    "text": (
                        "At Standalone Great Vespers (without Vigil / Artoklasia): On Sunday with 1 Saint (CASE_01, 04), sing "
                        "Resurrection Troparion (1x), Glory: Saint (1x), Both now: Sunday Dismissal Theotokion in tone of the "
                        "Saint; with 2 Saints (CASE_01a), Resurrection (1x), First Saint (1x), Glory: Second Saint (1x), Both now: "
                        "Sunday Dismissal Theotokion in tone of the Second Saint. On Weekday Polyeleos (CASE_05), sing Saint "
                        "Troparion (1x), Glory, Both now: Sunday Dismissal Theotokion in tone of the Saint. At Vigil Artoklasia "
                        "(Dolnytsky Part I §1.2.1.7 L198–L202), troparia are sung WITHOUT 'Glory, Both now': Feast of the Lord or "
                        "Theotokos = Festal Troparion (3x); Sunday + Vigil Saint = 'Rejoice, O Virgin Theotokos' (2x) + Saint (1x); "
                        "Weekday + Vigil Saint = Saint (2x) + 'Rejoice, O Virgin Theotokos' (1x)."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART1_REL,
                            "source_lines": "L198-L202",
                            "dolnytsky_section": "Part I §1.2.1.7",
                            "ordo_ref": "Ordo §40, §57",
                        },
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L316-L316",
                            "dolnytsky_section": "Part II §2.5",
                            "ordo_ref": "Ordo §40",
                        },
                    ],
                },
                {
                    "entry_id": "CANONICAL_RUBRIC.GREAT_VESPERS.08",
                    "appendix_id": "GV-ST-08",
                    "appendix_title": "Blessing of Loaves (Artoklasia) & Conclusion / Dismissal",
                    "station_id": "gv_17_dismissal_troparia",
                    "json_node_ids": ["artoklasia_rite", "dismissal_vigil"],
                    "audience": "clergy_ceremonial",
                    "case_ids": AUTHORIZED_GV_CASES,
                    "excluded_case_ids": PROHIBITED_GV_CASES,
                    "text": (
                        "When Great Vespers is served with an All-Night Vigil (Ordo §58–§60; Dolnytsky Part I §1.2.1.8–9), "
                        "the priest censes the tetrapod with five loaves, wheat, wine, and oil during the troparia, lifts one "
                        "loaf while chanting 'O Lord Jesus Christ, our God...', and blesses the loaves, wheat, wine, and oil. "
                        "After 'Blessed be the Name of the Lord' (3x) and Psalm 33 (to 'shall not lack any good thing'), the "
                        "priest blesses with 'The blessing of the Lord be upon you...' and transitions directly to Great Matins "
                        "(closing the Royal Doors and removing the phelonion, Ordo §60). At standalone Great Vespers (without "
                        "Vigil), Artoklasia is omitted and the Great Dismissal concludes the service."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART1_REL,
                            "source_lines": "L204-L233",
                            "dolnytsky_section": "Part I §1.2.1.8-9",
                            "ordo_ref": "Ordo §58, §59, §60",
                        }
                    ],
                },
            ],
        },
        "daily_vespers": {
            "service_name": "Daily Vespers (Vesperae quotidianae)",
            "provenance_files": [
                "json_db/01h_struct_vespers.json",
                "json_db/02a_logic_general.json",
                "json_db/service_book_partitions.json",
                DOL_PART1_REL,
                DOL_PART2_REL,
                ORDO_REL,
            ],
            "entries": [
                {
                    "entry_id": "CANONICAL_RUBRIC.DAILY_VESPERS.01",
                    "appendix_id": "DV-ST-01",
                    "appendix_title": "Opening Rite, Closed Royal Doors, & Psalm 103",
                    "station_id": "dv_01_opening",
                    "json_node_ids": ["beginning_daily", "psalm_103_simple", "great_litany"],
                    "audience": "clergy_ceremonial",
                    "case_ids": AUTHORIZED_DV_CASES,
                    "excluded_case_ids": PROHIBITED_DV_CASES,
                    "text": (
                        "At Daily Vespers, the priest vests in the epitrachelion only (never the phelonion), and the Royal Doors "
                        "remain closed throughout the service (Ordo §29–§31). Standing before the closed Royal Doors, the priest "
                        "exclaims 'Blessed is our God...', Psalm 103 is read simply while the Prayers of Light are recited quietly, "
                        "followed by the Great Litany."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART1_REL,
                            "source_lines": "L10-L18",
                            "dolnytsky_section": "Part I §1.1",
                            "ordo_ref": "Ordo §29, §31",
                        }
                    ],
                },
                {
                    "entry_id": "CANONICAL_RUBRIC.DAILY_VESPERS.02",
                    "appendix_id": "DV-ST-02",
                    "appendix_title": "Current Kathisma & Seasonal Psalter Matrix",
                    "station_id": "dv_03_kathisma",
                    "json_node_ids": ["kathisma_daily", "small_litany"],
                    "audience": "kliros",
                    "case_ids": AUTHORIZED_DV_CASES,
                    "excluded_case_ids": PROHIBITED_DV_CASES,
                    "text": (
                        "The current appointed Kathisma is read (Kathisma 18 on weekday evenings in winter/Lent and Friday "
                        "evenings for Saturday; seasonal rotation Mon–Fri in summer; omitted on Sunday evenings and eves of "
                        "Vigils, Dolnytsky Part II §2.2 L137, §2.3 L208), followed by the Small Litany."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L135-L137",
                            "dolnytsky_section": "Part II §2.2",
                            "ordo_ref": "Ordo §32",
                        },
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L206-L208",
                            "dolnytsky_section": "Part II §2.3",
                            "ordo_ref": "Ordo §32",
                        },
                    ],
                },
                {
                    "entry_id": "CANONICAL_RUBRIC.DAILY_VESPERS.03",
                    "appendix_id": "DV-ST-03",
                    "appendix_title": "Lord, I Have Cried — Always 6 Stichera (Including Great Doxology & Weekday Apodosis)",
                    "station_id": "dv_05_lucernarium",
                    "json_node_ids": ["lord_i_have_cried_6"],
                    "audience": "kliros",
                    "case_ids": AUTHORIZED_DV_CASES,
                    "excluded_case_ids": PROHIBITED_DV_CASES,
                    "text": (
                        "At Daily Vespers, the stichera count is ALWAYS 6: Ordinary Weekday + 1 Simple Saint = 3 Octoechos + "
                        "3 Saint (CASE_02); 2 Simple Saints = 3 First Saint + 3 Second Saint (CASE_02a); Weekday Saint on 6 / "
                        "Great Doxology without Polyeleos = all 6 to the Saint (CASE_02b, Dolnytsky Part II §2.2 L141, L178 — "
                        "remains Daily Vespers, never Great Vespers); Friday Eve for Saturday = 3 Saint + 3 Octoechos with "
                        "Dogmatikon of departing tone (CASE_03, §2.3 L209); Weekday Forefeast/Afterfeast = 3 Feast + 3 Saint "
                        "(CASE_09, 14); Weekday Apodosis = all 6 to the Feast (CASE_20, §2.20 L877). One standard censing occurs "
                        "during 'Lord, I have cried'."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L138-L141",
                            "dolnytsky_section": "Part II §2.2",
                            "ordo_ref": "Ordo §33",
                        },
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L174-L178",
                            "dolnytsky_section": "Part II §2.2 Notes",
                            "ordo_ref": "Ordo §33",
                        },
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L811-L814",
                            "dolnytsky_section": "Part II §2.20",
                            "ordo_ref": "Ordo §33",
                        },
                    ],
                },
                {
                    "entry_id": "CANONICAL_RUBRIC.DAILY_VESPERS.04",
                    "appendix_id": "DV-ST-04",
                    "appendix_title": "No Entrance, O Joyful Light, Daily Prokeimenon, & Vouchsafe",
                    "station_id": "dv_06_no_entrance_prokeimenon",
                    "json_node_ids": ["entrance_suppression", "prokeimenon_daily", "vouchsafe_read"],
                    "audience": "clergy_ceremonial",
                    "case_ids": AUTHORIZED_DV_CASES,
                    "excluded_case_ids": PROHIBITED_DV_CASES,
                    "text": (
                        "There is NO Entrance and NO Old Testament readings (Paremias) at Daily Vespers (including CASE_02b "
                        "Great Doxology and CASE_20 Weekday Apodosis, Dolnytsky Part II §2.20 L878). Before the closed Royal "
                        "Doors, the priest exclaims 'Wisdom! Stand aright!', 'O Joyful Light' is read/sung simply, the daily "
                        "Prokeimenon is chanted, the Litany of Fervent Supplication is omitted here, and 'Vouchsafe, O Lord' "
                        "is read immediately."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L142-L142",
                            "dolnytsky_section": "Part II §2.2",
                            "ordo_ref": "Ordo §35",
                        },
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L814-L814",
                            "dolnytsky_section": "Part II §2.20",
                            "ordo_ref": "Ordo §35",
                        },
                    ],
                },
                {
                    "entry_id": "CANONICAL_RUBRIC.DAILY_VESPERS.05",
                    "appendix_id": "DV-ST-05",
                    "appendix_title": "Aposticha, Canticle of Simeon, & Daily Troparia",
                    "station_id": "dv_08_aposticha_troparia",
                    "json_node_ids": ["aposticha", "nunc_dimittis_read", "trisagion", "troparia_daily"],
                    "audience": "kliros",
                    "case_ids": AUTHORIZED_DV_CASES,
                    "excluded_case_ids": PROHIBITED_DV_CASES,
                    "text": (
                        "Sing Octoechos weekday Aposticha (Martyria on Friday eve for Saturday, CASE_03; proper saint Aposticha "
                        "on CASE_02b Great Doxology; festal Aposticha on CASE_20 Apodosis). After 'Now You may dismiss...' and "
                        "Trisagion, sing the Saint troparion with Glory, Both now: Daily Dismissal Theotokion (Sunday Dismissal "
                        "Theotokion on CASE_02b Great Doxology and CASE_03 Friday eve for Saturday; Festal troparion once on "
                        "CASE_20 Weekday Apodosis)."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L143-L146",
                            "dolnytsky_section": "Part II §2.2",
                            "ordo_ref": "Ordo §38, §39, §40",
                        },
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L815-L816",
                            "dolnytsky_section": "Part II §2.20",
                            "ordo_ref": "Ordo §38, §40",
                        },
                    ],
                },
                {
                    "entry_id": "CANONICAL_RUBRIC.DAILY_VESPERS.06",
                    "appendix_id": "DV-ST-06",
                    "appendix_title": "Short Fervent Litany & Middle Dismissal",
                    "station_id": "dv_10_dismissal",
                    "json_node_ids": ["litany_have_mercy", "dismissal_daily"],
                    "audience": "clergy_ceremonial",
                    "case_ids": AUTHORIZED_DV_CASES,
                    "excluded_case_ids": PROHIBITED_DV_CASES,
                    "text": (
                        "Following the troparia, the shortened Litany 'Have mercy on us, O God...' is recited, followed by the "
                        "Middle Dismissal before the closed Royal Doors (except Friday evening for Saturday CASE_03, which "
                        "takes the Great Dismissal for the leavetaking of the tone, Dolnytsky Part II §2.3 L218)."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L182-L182",
                            "dolnytsky_section": "Part II §2.3",
                            "ordo_ref": "Ordo §40, §49",
                        },
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L816-L816",
                            "dolnytsky_section": "Part II §2.20",
                            "ordo_ref": "Ordo §40",
                        },
                    ],
                },
            ],
        },
        "great_matins": {
            "service_name": "Great Matins (Matutinum festivum)",
            "provenance_files": [
                "json_db/01i_struct_matins.json",
                "json_db/02a_logic_general.json",
                "json_db/service_book_partitions.json",
                DOL_PART1_REL,
                DOL_PART2_REL,
                ORDO_REL,
            ],
            "entries": [
                {
                    "entry_id": "CANONICAL_RUBRIC.GREAT_MATINS.01",
                    "appendix_id": "GM-ST-01",
                    "appendix_title": "Opening Rite (Vigil vs. Standalone) & Six Psalms",
                    "station_id": "gm_01_opening_six_psalms",
                    "json_node_ids": ["matins_opening", "great_litany"],
                    "audience": "clergy_ceremonial",
                    "case_ids": AUTHORIZED_GM_CASES,
                    "excluded_case_ids": PROHIBITED_GM_CASES,
                    "text": (
                        "Joined to All-Night Vigil (Ordo §60): After 'The blessing of the Lord be upon you...', the priest closes "
                        "the Royal Doors, removes the phelonion, and stands before the closed Royal Doors reading the Morning "
                        "Prayers quietly while the reader chants 'Glory to God in the highest' (3x), 'O Lord, open my lips' (2x), "
                        "and the Six Psalms. Standalone Great Matins: Begins with 'Blessed is our God...', introductory prayers, "
                        "Psalms 19–20 with censing, and 'Glory to the Holy, Consubstantial...' before the Six Psalms and Great Litany."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART1_REL,
                            "source_lines": "L226-L233",
                            "dolnytsky_section": "Part I §1.2.1.9",
                            "ordo_ref": "Ordo §60",
                        }
                    ],
                },
                {
                    "entry_id": "CANONICAL_RUBRIC.GREAT_MATINS.02",
                    "appendix_id": "GM-ST-02",
                    "appendix_title": "'God Is the Lord' & Troparia Stack",
                    "station_id": "gm_02_god_is_the_lord",
                    "json_node_ids": ["god_is_the_lord"],
                    "audience": "kliros",
                    "case_ids": AUTHORIZED_GM_CASES,
                    "excluded_case_ids": PROHIBITED_GM_CASES,
                    "text": (
                        "Sunday + 1 Simple Saint (CASE_01): Sunday Troparion (2x), Glory: Saint (1x), Both now: Sunday Theotokion "
                        "in tone of Saint. Sunday + 2 Saints: Sunday (1x), First Saint (1x), Glory: Second Saint (1x), Both now: "
                        "Sunday Theotokion in tone of Second Saint. Weekday Polyeleos/Vigil (CASE_05, 07): Saint Troparion (2x), "
                        "Glory, Both now: Sunday Theotokion in tone of Saint. Feast of the Lord (CASE_10): Festal Troparion (2x), "
                        "Glory, Both now: Festal Troparion (1x)."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L82-L83",
                            "dolnytsky_section": "Part II §2.1",
                            "ordo_ref": "N/A",
                        },
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L325-L325",
                            "dolnytsky_section": "Part II §2.5",
                            "ordo_ref": "N/A",
                        },
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L520-L520",
                            "dolnytsky_section": "Part II §2.10",
                            "ordo_ref": "N/A",
                        },
                    ],
                },
                {
                    "entry_id": "CANONICAL_RUBRIC.GREAT_MATINS.03",
                    "appendix_id": "GM-ST-03",
                    "appendix_title": "Kathismata, Kathisma 17 vs. Polyeleos, & Evlogitaria",
                    "station_id": "gm_03_kathismata_polyeleos",
                    "json_node_ids": ["kathismata_block", "polyeleos_choice"],
                    "audience": "kliros",
                    "case_ids": AUTHORIZED_GM_CASES,
                    "excluded_case_ids": PROHIBITED_GM_CASES,
                    "text": (
                        "Two appointed Kathismata are read/chanted with Sessional Hymns. On ordinary Sundays (CASE_01, Dolnytsky "
                        "Part II §2.1 L85), Kathisma 17 ('The Blameless') is read between the Apodosis of the Exaltation of the "
                        "Cross (Sep 21) and the Forefeast of the Nativity (Dec 20), while Kathisma 19 (Polyeleos) is sung between "
                        "the Apodosis of Theophany (Jan 14) and the 1st Sunday of Great Lent, as well as on every Polyeleos, "
                        "Vigil, or Great Feast. Resurrection Evlogitaria ('The Angelic Host') follow immediately on all Sundays "
                        "except Great Feasts of the Lord (CASE_10)."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L84-L85",
                            "dolnytsky_section": "Part II §2.1",
                            "ordo_ref": "N/A",
                        },
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L279-L281",
                            "dolnytsky_section": "Part II §2.5",
                            "ordo_ref": "N/A",
                        },
                    ],
                },
                {
                    "entry_id": "CANONICAL_RUBRIC.GREAT_MATINS.04",
                    "appendix_id": "GM-ST-04",
                    "appendix_title": "Hypakoe, Polyeleos Sessional Stack, & Gradual",
                    "station_id": "gm_04_graduals",
                    "json_node_ids": ["graduals_block"],
                    "audience": "kliros",
                    "case_ids": AUTHORIZED_GM_CASES,
                    "excluded_case_ids": PROHIBITED_GM_CASES,
                    "text": (
                        "On Sundays (CASE_01), read the Resurrection Hypakoe of the current tone followed by the Gradual of the "
                        "Tone of the Week. On Weekday Polyeleos/Vigil/Great Feasts (CASE_05, 07, 10, 12), sing the post-Polyeleos "
                        "Sessional Hymn of the Saint/Feast followed by Tone 4, 1st Antiphon ('From my youth...') as the Gradual. "
                        "On Sundays with a Polyeleos or Vigil Saint (CASE_04, 06), take both the Resurrection Hypakoe and all "
                        "three Sessional Hymns of the Saint before the Sunday Gradual."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L86-L86",
                            "dolnytsky_section": "Part II §2.1",
                            "ordo_ref": "N/A",
                        },
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L327-L327",
                            "dolnytsky_section": "Part II §2.5",
                            "ordo_ref": "N/A",
                        },
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L370-L370",
                            "dolnytsky_section": "Part II §2.6",
                            "ordo_ref": "N/A",
                        },
                    ],
                },
                {
                    "entry_id": "CANONICAL_RUBRIC.GREAT_MATINS.05",
                    "appendix_id": "GM-ST-05",
                    "appendix_title": "Matins Prokeimenon, Gospel, Psalm 50, & Anointing",
                    "station_id": "gm_05_gospel_rite",
                    "json_node_ids": ["gospel_rite"],
                    "audience": "clergy_ceremonial",
                    "case_ids": AUTHORIZED_GM_CASES,
                    "excluded_case_ids": PROHIBITED_GM_CASES,
                    "text": (
                        "At the end of the Gradual, the priest vests in the phelonion, opens the Royal Doors, censes during "
                        "'Let everything that breathes...', and proclaims the Matins Gospel (one of 11 Sunday Resurrection "
                        "Gospels on Sundays, followed by 'Having beheld the Resurrection of Christ', Psalm 50, and 'Jesus having "
                        "risen from the tomb...'; or festal/saint Gospel on weekday feasts without 'Having beheld'). Anointing "
                        "with blessed oil occurs during the Canon only when Matins is part of an All-Night Vigil."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L87-L89",
                            "dolnytsky_section": "Part II §2.1",
                            "ordo_ref": "N/A",
                        },
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L324-L325",
                            "dolnytsky_section": "Part II §2.6",
                            "ordo_ref": "N/A",
                        },
                    ],
                },
                {
                    "entry_id": "CANONICAL_RUBRIC.GREAT_MATINS.06",
                    "appendix_id": "GM-ST-06",
                    "appendix_title": "Canons, Katavasia, Ode 9, & Exapostilarion",
                    "station_id": "gm_06_canons",
                    "json_node_ids": ["canon_block"],
                    "audience": "kliros",
                    "case_ids": AUTHORIZED_GM_CASES,
                    "excluded_case_ids": PROHIBITED_GM_CASES,
                    "text": (
                        "Canons combine to 14 troparia per ode (Sunday Simple = 4 Res + 3 Cross-Res + 3 Theotokos + 4 Saint; "
                        "Sunday Polyeleos/Vigil = 4 Res + 2 Theotokos + 8 Saint; Weekday Polyeleos/Vigil = 6 Theotokos + 8 Saint; "
                        "Feast of the Lord = 12 troparia with irmoi twice). Seasonal Katavasia is sung after every ode. At Ode 9, "
                        "sing the Magnificat except on Great Feasts of the Lord/Theotokos (where festal refrains replace 'More "
                        "honorable'). After Ode 9: 'Holy is the Lord our God' (3x) + Eothinon Exapostilarion on Sundays; 'It is "
                        "truly meet' + festal/saint Exapostilarion on weekday feasts."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L90-L104",
                            "dolnytsky_section": "Part II §2.1",
                            "ordo_ref": "N/A",
                        },
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L523-L529",
                            "dolnytsky_section": "Part II §2.10",
                            "ordo_ref": "N/A",
                        },
                    ],
                },
                {
                    "entry_id": "CANONICAL_RUBRIC.GREAT_MATINS.07",
                    "appendix_id": "GM-ST-07",
                    "appendix_title": "The Praises (Lauds — Psalms 148–150)",
                    "station_id": "gm_07_praises",
                    "json_node_ids": ["praises"],
                    "audience": "kliros",
                    "case_ids": AUTHORIZED_GM_CASES,
                    "excluded_case_ids": PROHIBITED_GM_CASES,
                    "text": (
                        "On Sundays (CASE_01, 04, 06), sing 8 stichera (8 Resurrection, or 4 Resurrection + 4 Saint on Polyeleos, "
                        "Vigil, or Saint on 6 with Praises), Glory: Eothinon Gospel Sticheron (1–11), Both now: 'Most Blessed are "
                        "You, O Virgin Theotokos...'. On Weekday Polyeleos, Vigil, and Great Feasts (CASE_05, 07, 10, 12), sing "
                        "4 stichera to the Saint or Feast."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L105-L107",
                            "dolnytsky_section": "Part II §2.1",
                            "ordo_ref": "N/A",
                        },
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L335-L335",
                            "dolnytsky_section": "Part II §2.5",
                            "ordo_ref": "N/A",
                        },
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L464-L465",
                            "dolnytsky_section": "Part II §2.10",
                            "ordo_ref": "N/A",
                        },
                    ],
                },
                {
                    "entry_id": "CANONICAL_RUBRIC.GREAT_MATINS.08",
                    "appendix_id": "GM-ST-08",
                    "appendix_title": "Great Doxology, Dismissal Troparion, & Conclusion",
                    "station_id": "gm_08_doxology_dismissal",
                    "json_node_ids": ["great_doxology", "post_doxology_event", "conclusion"],
                    "audience": "kliros",
                    "case_ids": AUTHORIZED_GM_CASES,
                    "excluded_case_ids": PROHIBITED_GM_CASES,
                    "text": (
                        "At Great Matins, the Great Doxology is always sung festively with sung Trisagion. Immediately afterward: "
                        "on Sundays, sing the Sunday Resurrection Dismissal Troparion alone (odd tones 1/3/5/7: 'Today salvation "
                        "has come to the world'; even tones 2/4/6/8: 'Having risen from the tomb'); on Weekday Polyeleos/Vigil, "
                        "Saint troparion with Glory, Both now: Sunday Dismissal Theotokion; on Great Feasts, Festal troparion "
                        "once. Conclude with litanies and Great Dismissal (or proceed directly to First Hour at Vigil)."
                    ),
                    "citations": [
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L108-L111",
                            "dolnytsky_section": "Part II §2.1",
                            "ordo_ref": "N/A",
                        },
                        {
                            "source_file": DOL_PART2_REL,
                            "source_lines": "L336-L337",
                            "dolnytsky_section": "Part II §2.5",
                            "ordo_ref": "N/A",
                        },
                    ],
                },
            ],
        },
    }


def compile_exports(services: List[str]) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, Any]]:
    valid_node_ids = _collect_all_struct_node_ids()
    ordo_text = (PROJECT_ROOT / ORDO_REL).read_text(encoding="utf-8")
    partitions = json.loads((PROJECT_ROOT / "json_db" / "service_book_partitions.json").read_text(encoding="utf-8"))
    logic_02a = json.loads((PROJECT_ROOT / "json_db" / "02a_logic_general.json").read_text(encoding="utf-8"))
    specs = _service_specs()

    exports: Dict[str, Dict[str, Any]] = {}
    manifest_services: Dict[str, Dict[str, Any]] = {}

    for slug in services:
        if slug not in specs:
            raise ValueError(f"Unsupported service_slug: {slug}. Available: {sorted(specs.keys())}")
        spec = specs[slug]
        provenance = [{"path": p, "sha256": _sha256_file(p)} for p in spec["provenance_files"]]
        entries = [_finalize_entry(e, valid_node_ids, ordo_text) for e in spec["entries"]]
        matrix = _build_paradigm_matrix(slug, partitions, logic_02a)

        body = {
            "schema_version": "1.0.0",
            "layer": "LAYER_1_TYPIKON_STRUCTURAL_LAW",
            "service_slug": slug,
            "service_name": spec["service_name"],
            "deconflation_contract": {
                "owner_spoke": "Typikon Coded",
                "consumer_policy": "READ_ONLY_SHA256_PINNED",
                "prohibited_mixing": [
                    "LAYER_2_ORDINARIUM_CONSENSUS",
                    "LAYER_3_PARISH_DOCX_QUARRY",
                    "LAYER_4_STAMFORD_2014_VERBATIM",
                ],
            },
            "source_provenance": provenance,
            "entries": entries,
            "paradigm_matrix": matrix,
        }
        export_sha256 = _sha256_canonical_json(body)
        payload = dict(body)
        payload["export_sha256"] = export_sha256
        exports[slug] = payload
        manifest_services[slug] = {
            "path": f"Data/Output/canonical_rubric_exports/{slug}.json",
            "service_name": spec["service_name"],
            "entry_count": len(entries),
            "entry_ids": [e["entry_id"] for e in entries],
            "paradigm_count": len(matrix),
            "export_sha256": export_sha256,
        }

    manifest = {
        "schema_version": "1.0.0",
        "layer": "LAYER_1_TYPIKON_STRUCTURAL_LAW",
        "owner_spoke": "Typikon Coded",
        "schema_path": "schemas/canonical_rubric_export.schema.json",
        "schema_sha256": _sha256_file("schemas/canonical_rubric_export.schema.json"),
        "services": manifest_services,
    }
    return exports, manifest


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compile or verify canonical Layer-1 Canonical Rubric exports.")
    parser.add_argument(
        "--services",
        nargs="+",
        default=["great_vespers", "daily_vespers", "great_matins"],
        choices=["great_vespers", "daily_vespers", "great_matins"],
        help="Services to compile or verify.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Compile & validate in memory without writing files.")
    parser.add_argument("--check", action="store_true", help="Verify on-disk exports match deterministic compilation.")
    args = parser.parse_args(argv)

    exports, manifest = compile_exports(args.services)

    # Validate against JSON Schema if jsonschema is installed
    try:
        import jsonschema

        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        for slug, payload in exports.items():
            jsonschema.validate(instance=payload, schema=schema)
    except ImportError:
        pass

    if args.dry_run:
        print(
            json.dumps(
                {
                    "status": "DRY_RUN",
                    "services": {k: v["export_sha256"] for k, v in exports.items()},
                },
                ensure_ascii=False,
            )
        )
        return 0

    if args.check:
        mismatches: List[str] = []
        for slug, payload in exports.items():
            target = EXPORT_DIR / f"{slug}.json"
            if not target.is_file():
                mismatches.append(f"Missing export file: {target}")
                continue
            on_disk = json.loads(target.read_text(encoding="utf-8"))
            if on_disk != payload:
                mismatches.append(
                    f"Drift detected in {slug}.json (disk={on_disk.get('export_sha256')} vs expected={payload['export_sha256']})"
                )
        m_path = EXPORT_DIR / "manifest.json"
        if not m_path.is_file():
            mismatches.append(f"Missing manifest: {m_path}")
        else:
            if json.loads(m_path.read_text(encoding="utf-8")) != manifest:
                mismatches.append("Drift detected in manifest.json")
        if mismatches:
            print(json.dumps({"status": "FAIL", "mismatches": mismatches}, ensure_ascii=False))
            return 1
        print(
            json.dumps(
                {
                    "status": "PASS",
                    "checked_services": len(exports),
                    "hashes": {k: v["export_sha256"][:16] for k, v in exports.items()},
                },
                ensure_ascii=False,
            )
        )
        return 0

    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    for slug, payload in exports.items():
        (EXPORT_DIR / f"{slug}.json").write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    (EXPORT_DIR / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "status": "WRITTEN",
                "export_dir": str(EXPORT_DIR.relative_to(PROJECT_ROOT)).replace("\\", "/"),
                "services": {k: v["export_sha256"][:16] for k, v in exports.items()},
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
