# -*- coding: utf-8 -*-
"""
ingest_monument_corpora.py
Promotes and synchronizes the 41 {monument_id}_atomic_corpus.json,
33 {monument_id}_propers_corpus.json, and 31 {monument_id}_podoben_grid.json
deliverables from Data/Inbox/*/ into
Data/Service Books/Typikon/Monuments/ and Data/Service Books/Monuments/,
reconciles Octoechos propers schemas, stamps deterministic SACRAMENTAL_CAUTELA
and 2010 Lviv COLLISION_MARKIAN_RULE subtypes, and compiles the 10-monument
Ceremonial State Machine Index at Data/databases/json_db/02l_monument_ceremonial_index.json.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.genome_bridge import (  # noqa: E402
    is_process_epoch_tainted,
    load_json_bom_safe,
    normalize_slavonic_stem,
)

INBOX_DIR = REPO_ROOT / "Data" / "Inbox"
SERVICE_BOOKS_DIR = REPO_ROOT / "Data" / "Service Books"
TYPIKON_MONUMENTS_DIR = SERVICE_BOOKS_DIR / "Typikon" / "Monuments"
LITURGICAL_MONUMENTS_DIR = SERVICE_BOOKS_DIR / "Monuments"
CEREMONIAL_INDEX_PATH = REPO_ROOT / "Data" / "databases" / "json_db" / "02l_monument_ceremonial_index.json"

TYPIKON_MONUMENT_IDS: set[str] = {
    "2010_lviv_typikon",
    "1899_dolnytsky_typikon",
    "1901_mikita_typikon",
    "1852_doskovsky_typikon",
    "1888_violakis_typikon",
    "1910_skaballanovich_typikon",
    "1891_lviv_synod",
    "1895_dmitrievsky_vol1",
}

CEREMONIAL_TARGET_MONUMENTS: tuple[str, ...] = (
    "2010_lviv_typikon",
    "1899_dolnytsky_typikon",
    "1901_mikita_typikon",
    "1852_doskovsky_typikon",
    "1888_violakis_typikon",
    "1910_skaballanovich_typikon",
    "1891_lviv_synod",
    "1491_krakow_fiol_horologion",
    "1604_striatyn_balaban_liturgikon",
    "1606_striatyn_balaban_trebnyk",
)

MONUMENT_AUTHORITY_TIERS: dict[str, dict[str, Any]] = {
    "2010_lviv_typikon": {
        "tier": "NORMATIVE_UGCC",
        "priority_rank": 1,
        "label": "2010 Lviv Typikon",
        "normative_for_ugcc": True,
    },
    "1899_dolnytsky_typikon": {
        "tier": "CANONICAL_DOLNYTSKY",
        "priority_rank": 2,
        "label": "1899 Dolnytsky Typikon",
        "normative_for_ugcc": True,
    },
    "1891_lviv_synod": {
        "tier": "SYNODAL_STATUTE",
        "priority_rank": 3,
        "label": "1891 Lviv Synod",
        "normative_for_ugcc": False,
    },
    "1901_mikita_typikon": {
        "tier": "COMPARATIVE_TYPIKON",
        "priority_rank": 4,
        "label": "1901 Mikita Typikon",
        "normative_for_ugcc": False,
    },
    "1852_doskovsky_typikon": {
        "tier": "COMPARATIVE_TYPIKON",
        "priority_rank": 5,
        "label": "1852 Doskovsky Typikon",
        "normative_for_ugcc": False,
    },
    "1888_violakis_typikon": {
        "tier": "COMPARATIVE_TYPIKON",
        "priority_rank": 6,
        "label": "1888 Violakis Typikon",
        "normative_for_ugcc": False,
    },
    "1910_skaballanovich_typikon": {
        "tier": "COMPARATIVE_TYPIKON",
        "priority_rank": 7,
        "label": "1910 Skaballanovich Typikon",
        "normative_for_ugcc": False,
    },
    "1491_krakow_fiol_horologion": {
        "tier": "HISTORICAL_EUCHOLOGICAL_MONUMENT",
        "priority_rank": 8,
        "label": "1491 Fiol Horologion",
        "normative_for_ugcc": False,
    },
    "1604_striatyn_balaban_liturgikon": {
        "tier": "HISTORICAL_EUCHOLOGICAL_MONUMENT",
        "priority_rank": 9,
        "label": "1604 Striatyn Liturgikon",
        "normative_for_ugcc": False,
    },
    "1606_striatyn_balaban_trebnyk": {
        "tier": "HISTORICAL_EUCHOLOGICAL_MONUMENT",
        "priority_rank": 10,
        "label": "1606 Striatyn Trebnyk",
        "normative_for_ugcc": False,
    },
}

ACTOR_ROLE_MAPPING: dict[str, str] = {
    "Priest": "celebrant",
    "Bishop": "celebrant",
    "Hierarch": "celebrant",
    "Superior": "celebrant",
    "Deacon": "deacon",
    "Reader": "reader",
    "Canonarch": "reader",
    "Choir": "choir",
    "People": "people",
    "Ecclesiarch": "ecclesiarch",
    "Penitent": "sacramental_recipient",
    "Catechumen": "sacramental_recipient",
    "Sponsor": "sacramental_sponsor",
}

REALIA_CATEGORY_MAPPING: dict[str, str] = {
    "Epitrachelion": "vestment",
    "Phelonion": "vestment",
    "Sticharion": "vestment",
    "Orarion": "vestment",
    "Mitre": "vestment",
    "Polystavrion": "vestment",
    "Chalice": "eucharistic_vessel",
    "Diskos": "eucharistic_vessel",
    "Asterisk": "eucharistic_vessel",
    "Lance": "eucharistic_vessel",
    "Sponge": "eucharistic_vessel",
    "Aer": "eucharistic_vessel",
    "Zeon": "eucharistic_vessel",
    "Antimension": "eucharistic_vessel",
    "Censer": "processional_or_altar_implement",
    "Cross": "processional_or_altar_implement",
    "Gospel": "processional_or_altar_implement",
    "Tetrapod": "processional_or_altar_implement",
    "Plashchanytsia": "processional_or_altar_implement",
    "Klepalo": "processional_or_altar_implement",
    "Litiya": "sacramental_or_blessing_matter",
    "Artos": "sacramental_or_blessing_matter",
    "Kolyvo": "sacramental_or_blessing_matter",
    "Chrism": "sacramental_or_blessing_matter",
    "Sluzhebnik": "service_book_or_rubric",
    "Cinnabar": "service_book_or_rubric",
}

EXPLICIT_SACRAMENTAL_CAUTELA_IDS: set[str] = {
    # 1604 Striatyn Balaban Liturgikon: St. Basil Instruction unto Priests & Holy Lamb Immolation/Preservation/Fraction
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C001.P0006.U004",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C001.P0006.U005",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C001.P0006.U006",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C001.P0007.U001",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C001.P0007.U002",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C001.P0007.U003",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C001.P0007.U004",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C001.P0008.U001",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C001.P0008.U002",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C001.P0008.U004",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C001.P0008.U005",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C001.P0008.U006",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C001.P0008.U007",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C001.P0009.U001",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C001.P0009.U002",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C001.P0009.U003",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C001.P0009.U004",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C001.P0009.U005",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C001.P0009.U006",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C011.P0101.U010",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C011.P0101.U011",
    # 1606 Striatyn Balaban Trebnyk: Emergency/Sick Infant Baptism, Sick Communion in Haste, & Sacerdotal Cautelae
    "TRE.1606_STRIATYN_BALABAN_TREBNYK.C003.P0029.U004",
    "TRE.1606_STRIATYN_BALABAN_TREBNYK.C004.P0037.U004",
    "TRE.1606_STRIATYN_BALABAN_TREBNYK.C004.P0037.U006",
    "TRE.1606_STRIATYN_BALABAN_TREBNYK.C005.P0042.U002",
    "TRE.1606_STRIATYN_BALABAN_TREBNYK.C005.P0043.U003",
    "TRE.1606_STRIATYN_BALABAN_TREBNYK.C005.P0044.U003",
    "TRE.1606_STRIATYN_BALABAN_TREBNYK.C005.P0044.U005",
    "TRE.1606_STRIATYN_BALABAN_TREBNYK.C005.P0045.U003",
    "TRE.1606_STRIATYN_BALABAN_TREBNYK.C011.P0110.U002",
    "TRE.1606_STRIATYN_BALABAN_TREBNYK.C044.P0436.U002",
    "TRE.1606_STRIATYN_BALABAN_TREBNYK.C044.P0439.U002",
    "TRE.1606_STRIATYN_BALABAN_TREBNYK.C113.P1126.U001",
    "TRE.1606_STRIATYN_BALABAN_TREBNYK.C114.P1138.U002",
    "TRE.1606_STRIATYN_BALABAN_TREBNYK.C114.P1139.U005",
    "TRE.1606_STRIATYN_BALABAN_TREBNYK.C114.P1140.U001",
    "TRE.1606_STRIATYN_BALABAN_TREBNYK.C139.P1382.U010",
    # 1891 Lviv Synod: Titles V-VI Sacramental Reservation, Sick Communion & Cautelae
    "SYN.1891_LVIV_SYNOD.C003.P0042.U012",
    "SYN.1891_LVIV_SYNOD.C005.P0096.U003",
    "SYN.1891_LVIV_SYNOD.C005.P0097.U002",
    "SYN.1891_LVIV_SYNOD.C005.P0098.U002",
}

EXPLICIT_MARKIAN_RULE_IDS: set[str] = {
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C013.P0121.U002",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C013.P0126.U012",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C013.P0126.U015",
    "LIT.1604_STRIATYN_BALABAN_LITURGIKON.C013.P0127.U002",
}


def compute_slavonic_stem_tier2(text: str) -> str:
    """Computes a normalized 6-word Tier-2 Slavonic stem via shared `ecosystem_genome.normalize_slavonic_stem()`."""
    if not text:
        return ""
    s = normalize_slavonic_stem(text, strip_editorial_brackets=True)
    words = [w for w in s.split() if len(w) > 1]
    return " ".join(words[:6])


def classify_condition_category(english_text: str, structural_slot: str) -> str:
    """Categorizes a conditional rubric into a deterministic ceremonial state-machine trigger."""
    txt = ((english_text or "") + " " + (structural_slot or "")).lower()
    if any(k in txt for k in ["pascha", "bright week", "pentecost", "thomas sunday", "ascension"]):
        return "paschal_or_pentecostarion_season"
    if any(k in txt for k in ["great fast", "lent", "presanctified", "holy week", "great thursday", "great friday", "alleluia"]):
        return "lenten_or_fasting_regime"
    if any(k in txt for k in ["sick", "danger of death", "baptiz", "communion in haste", "tabernacle", "holy lamb", "temptation"]):
        return "sacramental_or_euchological_cautela"
    if any(k in txt for k in ["deacon", "bishop", "hierarch", "priest alone", "without a deacon"]):
        return "clergy_or_hierarchical_availability"
    if any(k in txt for k in ["polyeleos", "vigil", "great feast", "doxology", "temple feast", "litiya"]):
        return "festal_rank_or_vigil_escalation"
    if any(k in txt for k in ["sunday", "saturday", "weekday"]):
        return "sunday_saturday_or_weekday_cycle"
    return "general_rubrical_condition"


def should_stamp_sacramental_cautela(unit: dict[str, Any]) -> bool:
    cid = unit.get("corpus_id", "")
    if cid in EXPLICIT_SACRAMENTAL_CAUTELA_IDS:
        return True
    if unit.get("unit_subtype") == "SACRAMENTAL_CAUTELA":
        return True
    mid = unit.get("monument_id", "")
    if mid == "1891_lviv_synod" and unit.get("unit_class") == "RUBRIC_OR_STATUTE":
        txt = (unit.get("english_text") or "").lower()
        if any(
            phrase in txt
            for phrase in (
                "sub conditione",
                "in danger of death",
                "reservation of the most holy",
                "reposed into the tabernacle",
                "communion of the sick",
                "if the house of the sick",
            )
        ):
            return True
    return False


def should_stamp_markian_collision(unit: dict[str, Any]) -> bool:
    cid = unit.get("corpus_id", "")
    if cid in EXPLICIT_MARKIAN_RULE_IDS:
        return True
    if unit.get("unit_subtype") == "COLLISION_MARKIAN_RULE":
        return True
    mid = unit.get("monument_id", "")
    if mid == "2010_lviv_typikon" and unit.get("unit_class") == "RUBRIC_OR_STATUTE":
        if unit.get("unit_subtype") in ("CEREMONIAL_ACTION", "HYMNOGRAPHIC_PRESCRIPTION", "CANONICAL_STATUTE"):
            txt = (unit.get("english_text") or "").lower()
            if any(
                phrase in txt
                for phrase in (
                    "falls on a sunday",
                    "falls on a weekday",
                    "falls on saturday",
                    "falls on lazarus",
                    "falls on palm",
                    "falls on great",
                    "falls in bright week",
                    "coincides with",
                    "if the temple feast falls",
                    "if the feast of the annunciation falls",
                )
            ):
                return True
    return False


def normalize_monument_folder_name(inbox_rel_dir: str) -> str:
    """Normalizes nested Inbox paths such as '1606_Striatyn_Euchologion_/_Trebnyk_of_Teodor_&_Hedeon_Balaban'."""
    return inbox_rel_dir.replace("_/_", "_").replace("/", "_")


def reconcile_propers_with_atomic(
    propers_data: dict[str, Any],
    atomic_data: dict[str, Any],
) -> tuple[dict[str, Any], int]:
    """
    Cross-links {monument_id}_propers_corpus.json items with {monument_id}_atomic_corpus.json
    PROPER_HYMN units so Gate 7D Octoechos items carry atomic_corpus_id, per-section
    stamford_slug_suffix, day_or_date, slavonic_stem_tier2, and SGC-02 provenance.
    """
    items = propers_data.get("items", [])
    if not isinstance(items, list) or not items:
        return propers_data, 0

    def _norm_leaf(val: Any) -> str:
        s = str(val or "").strip().lower()
        s = re.sub(r"^(p\.|pp\.|fol\.|f\.)\s*", "", s)
        return s.lstrip("0") or "0"

    def _norm_hymn_text(val: Any) -> str:
        s = str(val or "").replace("*", " ")
        return re.sub(r"\s+", " ", s).strip().lower()

    def _first_complete_clause(val: Any) -> str:
        cleaned = re.sub(r"\([^)]*\):?", " ", str(val or "")).replace("*", " ")
        for part in re.split(r"[.!?;:\n]+", cleaned):
            norm_p = re.sub(r"\s+", " ", part).strip().lower()
            if len(norm_p) >= 12:
                return norm_p
        return re.sub(r"\s+", " ", cleaned).strip().lower()

    atomic_units = atomic_data.get("units", [])
    by_corpus_id: dict[str, dict[str, Any]] = {}
    by_cohort_leaf: dict[tuple[Any, str], list[dict[str, Any]]] = defaultdict(list)
    by_cohort_eng: dict[tuple[Any, str], list[dict[str, Any]]] = defaultdict(list)
    by_cohort_clause: dict[tuple[Any, str], list[dict[str, Any]]] = defaultdict(list)
    proper_hymn_units: list[dict[str, Any]] = []

    for u in atomic_units:
        cid = u.get("corpus_id")
        if cid:
            by_corpus_id[cid] = u
        if u.get("unit_class") == "PROPER_HYMN":
            proper_hymn_units.append(u)
            by_cohort_leaf[(u.get("cohort"), _norm_leaf(u.get("leaf")))].append(u)
            eng_key = _norm_hymn_text(u.get("english_text"))
            if eng_key:
                by_cohort_eng[(u.get("cohort"), eng_key)].append(u)
            clause_key = _first_complete_clause(u.get("english_text"))
            if clause_key:
                by_cohort_clause[(u.get("cohort"), clause_key)].append(u)

    linked_count = 0
    used_atomic_ids: set[str] = set()

    for idx_i, item in enumerate(items):
        item_cid = item.get("item_id") or item.get("propers_item_id") or item.get("corpus_id", "")
        matched_unit = by_corpus_id.get(item.get("corpus_id", "")) or by_corpus_id.get(item_cid)

        if matched_unit is None:
            candidates = by_cohort_leaf.get((item.get("cohort"), _norm_leaf(item.get("leaf"))), [])
            item_eng = _norm_hymn_text(item.get("english_text"))
            item_clause = _first_complete_clause(item.get("english_text"))
            for cand in candidates:
                if cand["corpus_id"] in used_atomic_ids:
                    continue
                cand_eng = _norm_hymn_text(cand.get("english_text"))
                cand_clause = _first_complete_clause(cand.get("english_text"))
                if item_eng and cand_eng and (
                    item_eng == cand_eng
                    or (item_clause and cand_clause and item_clause == cand_clause)
                ):
                    matched_unit = cand
                    break
            if matched_unit is None and candidates:
                for cand in candidates:
                    if cand["corpus_id"] not in used_atomic_ids:
                        matched_unit = cand
                        break

        if matched_unit is None:
            eng_key = _norm_hymn_text(item.get("english_text"))
            for cand in by_cohort_eng.get((item.get("cohort"), eng_key), []):
                if cand["corpus_id"] not in used_atomic_ids:
                    matched_unit = cand
                    break

        if matched_unit is None:
            clause_key = _first_complete_clause(item.get("english_text"))
            for cand in by_cohort_clause.get((item.get("cohort"), clause_key), []):
                if cand["corpus_id"] not in used_atomic_ids:
                    matched_unit = cand
                    break

        if matched_unit is None and idx_i < len(proper_hymn_units):
            cand = proper_hymn_units[idx_i]
            if cand["corpus_id"] not in used_atomic_ids:
                matched_unit = cand

        if matched_unit is not None:
            ac_id = matched_unit["corpus_id"]
            used_atomic_ids.add(ac_id)
            linked_count += 1
            item["atomic_corpus_id"] = ac_id
            item["item_id"] = item_cid or ac_id
            if item_cid and item_cid != ac_id:
                item["propers_item_id"] = item_cid
                hm = matched_unit.setdefault("hymnographic_metadata", {})
                hm["propers_item_id"] = item_cid

            coords = matched_unit.get("coordinates") or {}
            hm = matched_unit.get("hymnographic_metadata") or {}
            if not item.get("day_or_date"):
                item["day_or_date"] = coords.get("day_or_date") or "General"
            if not item.get("season_or_tone"):
                item["season_or_tone"] = coords.get("season_or_tone")
            if hm.get("stamford_slug_suffix"):
                item["stamford_slug_suffix"] = hm.get("stamford_slug_suffix")
            elif not item.get("stamford_slug_suffix"):
                item["stamford_slug_suffix"] = "stichera_lord_i_call"
            if not item.get("slavonic_stem_tier2"):
                item["slavonic_stem_tier2"] = matched_unit.get("slavonic_stem_tier2") or compute_slavonic_stem_tier2(
                    item.get("slavonic_text") or matched_unit.get("slavonic_text") or ""
                )
            if not item.get("provenance") and matched_unit.get("provenance"):
                item["provenance"] = matched_unit.get("provenance")
        else:
            item["item_id"] = item_cid
            if not item.get("day_or_date"):
                item["day_or_date"] = "General"
            if not item.get("stamford_slug_suffix"):
                item["stamford_slug_suffix"] = "stichera_lord_i_call"
            if not item.get("slavonic_stem_tier2"):
                item["slavonic_stem_tier2"] = compute_slavonic_stem_tier2(item.get("slavonic_text") or "")

    return propers_data, linked_count


def ingest_all_monuments() -> dict[str, Any]:
    TYPIKON_MONUMENTS_DIR.mkdir(parents=True, exist_ok=True)
    LITURGICAL_MONUMENTS_DIR.mkdir(parents=True, exist_ok=True)
    CEREMONIAL_INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Promote ecosystem_hub_spoke_bridge.json if staged in Data/Inbox/
    bridge_inbox = INBOX_DIR / "ecosystem_hub_bridge" / "ecosystem_hub_spoke_bridge.json"
    if bridge_inbox.is_file():
        shutil.copy2(bridge_inbox, SERVICE_BOOKS_DIR / "ecosystem_hub_spoke_bridge.json")

    atomic_files = sorted(INBOX_DIR.rglob("*_atomic_corpus.json"))
    if not atomic_files:
        raise RuntimeError(f"No *_atomic_corpus.json files found in {INBOX_DIR}")

    inbox_seen_mids = {p.name[: -len("_atomic_corpus.json")] for p in atomic_files}
    source_entries: list[tuple[Path, bool]] = [(p, True) for p in atomic_files]
    for retained_root in (TYPIKON_MONUMENTS_DIR, LITURGICAL_MONUMENTS_DIR):
        if retained_root.is_dir():
            for rp in sorted(retained_root.rglob("*_atomic_corpus.json")):
                rmid = rp.name[: -len("_atomic_corpus.json")]
                if rmid not in inbox_seen_mids:
                    source_entries.append((rp, False))
                    inbox_seen_mids.add(rmid)

    monument_registry: dict[str, dict[str, Any]] = {}
    conditional_rubrics_list: list[dict[str, Any]] = []
    conditional_by_monument: dict[str, list[str]] = defaultdict(list)
    conditional_by_category: dict[str, list[str]] = defaultdict(list)

    actors_index: dict[str, dict[str, Any]] = {}
    realia_index: dict[str, dict[str, Any]] = {}
    special_subtypes_index: dict[str, list[dict[str, Any]]] = {
        "COLLISION_MARKIAN_RULE": [],
        "NOMOCANON_CANON_OR_DEGREE": [],
        "SACRAMENTAL_CAUTELA": [],
        "PASCHAL_ODE_EKTENIA_EXCLAMATION": [],
    }
    podoben_models_index: dict[str, dict[str, Any]] = {}

    total_atomic_units = 0
    total_target_rubrics = 0
    total_target_conditional = 0
    total_target_actor_units = 0
    total_target_realia_units = 0
    latest_generated_at = "2026-10-30T21:52:03.606407+00:00"

    for atomic_inbox_path, is_from_inbox in source_entries:
        inbox_mon_dir = atomic_inbox_path.parent
        if is_from_inbox:
            rel_inbox_dir = inbox_mon_dir.relative_to(INBOX_DIR).as_posix()
            norm_folder_name = normalize_monument_folder_name(rel_inbox_dir)
        else:
            norm_folder_name = inbox_mon_dir.name

        atomic_data = json.loads(atomic_inbox_path.read_text(encoding="utf-8"))
        monument_id = atomic_data["monument_id"]
        if atomic_data.get("generated_at", "") > latest_generated_at:
            latest_generated_at = atomic_data["generated_at"]

        is_typikon_monument = monument_id in TYPIKON_MONUMENT_IDS
        dest_base_dir = TYPIKON_MONUMENTS_DIR if is_typikon_monument else LITURGICAL_MONUMENTS_DIR
        dest_mon_dir = dest_base_dir / norm_folder_name if is_from_inbox else inbox_mon_dir
        dest_mon_dir.mkdir(parents=True, exist_ok=True)

        # Evict any superseded legacy-spelled sibling directory for the same monument_id (e.g., Pochayiv -> Pochaiv)
        # Uses PowerShell Remove-Item per ECOSYSTEM_ARCHITECTURAL_STANDARD.md §5 (shutil.rmtree prohibited on synced dirs).
        if is_from_inbox and dest_base_dir.is_dir():
            for sib in list(dest_base_dir.iterdir()):
                if sib.is_dir() and sib.resolve() != dest_mon_dir.resolve():
                    if (sib / f"{monument_id}_atomic_corpus.json").is_file():
                        import subprocess
                        subprocess.run(
                            [
                                "powershell",
                                "-NoProfile",
                                "-Command",
                                "Remove-Item -LiteralPath $args[0] -Force -Recurse",
                                str(sib),
                            ],
                            check=True,
                        )

        # Copy all Markdown and auxiliary JSON files from the Inbox folder (except handoff_note.md)
        if is_from_inbox:
            for src_file in sorted(inbox_mon_dir.iterdir()):
                if not src_file.is_file() or src_file.name.lower() == "handoff_note.md":
                    continue
                if src_file.name.endswith("_atomic_corpus.json") or src_file.name.endswith("_propers_corpus.json"):
                    continue
                shutil.copy2(src_file, dest_mon_dir / src_file.name)

        # Stamp deterministic SACRAMENTAL_CAUTELA and COLLISION_MARKIAN_RULE subtypes
        subtype_counter: Counter[str] = Counter()
        class_counter: Counter[str] = Counter()
        stamped_cautela = 0
        stamped_markian = 0

        for unit in atomic_data.get("units", []):
            if should_stamp_sacramental_cautela(unit):
                if unit.get("unit_subtype") != "SACRAMENTAL_CAUTELA":
                    unit["raw_unit_subtype"] = unit.get("unit_subtype")
                    unit["unit_subtype"] = "SACRAMENTAL_CAUTELA"
                    stamped_cautela += 1
            elif should_stamp_markian_collision(unit):
                if unit.get("unit_subtype") != "COLLISION_MARKIAN_RULE":
                    unit["raw_unit_subtype"] = unit.get("unit_subtype")
                    unit["unit_subtype"] = "COLLISION_MARKIAN_RULE"
                    stamped_markian += 1

            u_class = unit.get("unit_class", "UNKNOWN")
            u_sub = unit.get("unit_subtype", "UNKNOWN")
            class_counter[u_class] += 1
            subtype_counter[u_sub] += 1

            if u_sub in special_subtypes_index:
                special_subtypes_index[u_sub].append(
                    {
                        "corpus_id": unit["corpus_id"],
                        "monument_id": monument_id,
                        "unit_class": u_class,
                        "unit_subtype": u_sub,
                        "raw_unit_subtype": unit.get("raw_unit_subtype", u_sub),
                        "leaf": unit.get("leaf"),
                        "locus": unit.get("locus"),
                        "english_excerpt": (unit.get("english_text") or "")[:200],
                    }
                )

        # Reconcile propers_corpus if present
        propers_inbox_path = inbox_mon_dir / f"{monument_id}_propers_corpus.json"
        has_propers = propers_inbox_path.is_file()
        propers_count = 0
        if has_propers:
            propers_data = json.loads(propers_inbox_path.read_text(encoding="utf-8"))
            propers_data, _ = reconcile_propers_with_atomic(propers_data, atomic_data)
            propers_count = len(propers_data.get("items", []))
            propers_json_text = json.dumps(propers_data, ensure_ascii=False, indent=2) + "\n"
            (dest_mon_dir / propers_inbox_path.name).write_text(propers_json_text, encoding="utf-8")

        # Load podoben_grid if present
        podoben_inbox_path = inbox_mon_dir / f"{monument_id}_podoben_grid.json"
        has_podoben_grid = podoben_inbox_path.is_file()
        podoben_invocations_count = 0
        if has_podoben_grid:
            podoben_data = json.loads(podoben_inbox_path.read_text(encoding="utf-8"))
            podoben_invocations_count = len(podoben_data.get("invocations", []))
            for fam in (podoben_data.get("summary") or {}).get("families", []):
                mid_key = fam.get("model_id")
                if not mid_key:
                    continue
                entry = podoben_models_index.setdefault(
                    mid_key,
                    {
                        "model_id": mid_key,
                        "tone": fam.get("tone"),
                        "prescribed_model": fam.get("prescribed_model"),
                        "byzantine_greek_automelon": fam.get("byzantine_greek_automelon"),
                        "total_invocations_across_monuments": 0,
                        "monuments": {},
                    },
                )
                inv_c = int(fam.get("total_invocations", 0))
                entry["total_invocations_across_monuments"] += inv_c
                entry["monuments"][monument_id] = {
                    "total_invocations": inv_c,
                    "first_locus": fam.get("first_locus"),
                    "attested_loci": fam.get("attested_loci", []),
                }

        # Update summary counts in atomic_data and write to promoted destination only (Data/Inbox/ is read-only)
        atomic_data.setdefault("summary", {})["counts_by_subtype"] = dict(
            sorted(subtype_counter.items(), key=lambda kv: (-kv[1], kv[0]))
        )
        atomic_json_text = json.dumps(atomic_data, ensure_ascii=False, indent=2) + "\n"
        dest_atomic_path = dest_mon_dir / atomic_inbox_path.name
        dest_atomic_path.write_text(atomic_json_text, encoding="utf-8")

        units_list = atomic_data.get("units", [])
        unit_count = len(units_list)
        total_atomic_units += unit_count

        # Index ceremonial metadata for the 10 target monuments
        mon_rubric_count = 0
        mon_cond_count = 0
        mon_actor_unit_count = 0
        mon_realia_unit_count = 0

        if monument_id in CEREMONIAL_TARGET_MONUMENTS:
            auth_info = MONUMENT_AUTHORITY_TIERS[monument_id]
            for unit in units_list:
                if unit.get("unit_class") != "RUBRIC_OR_STATUTE":
                    continue
                mon_rubric_count += 1
                total_target_rubrics += 1
                cid = unit["corpus_id"]
                em = unit.get("euchological_and_rubrical_metadata") or {}
                is_cond = bool(em.get("is_conditional"))
                actors = em.get("actors_referenced") or []
                realia = em.get("realia_referenced") or []
                rite = em.get("rite")
                slot = em.get("structural_slot")
                lxx = em.get("lxx_or_biblical_ref")
                eng = unit.get("english_text") or ""

                if is_cond:
                    mon_cond_count += 1
                    total_target_conditional += 1
                    cond_cat = classify_condition_category(eng, slot or "")
                    conditional_by_monument[monument_id].append(cid)
                    conditional_by_category[cond_cat].append(cid)
                    conditional_rubrics_list.append(
                        {
                            "corpus_id": cid,
                            "monument_id": monument_id,
                            "authority_tier": auth_info["tier"],
                            "priority_rank": auth_info["priority_rank"],
                            "unit_subtype": unit.get("unit_subtype"),
                            "rite": rite,
                            "structural_slot": slot,
                            "condition_category": cond_cat,
                            "actors_referenced": actors,
                            "realia_referenced": realia,
                            "lxx_or_biblical_ref": lxx,
                            "english_excerpt": eng[:240],
                        }
                    )

                if actors:
                    mon_actor_unit_count += 1
                    total_target_actor_units += 1
                    for actor in actors:
                        a_entry = actors_index.setdefault(
                            actor,
                            {
                                "actor": actor,
                                "ceremonial_role": ACTOR_ROLE_MAPPING.get(actor, "other"),
                                "total_units": 0,
                                "conditional_units": 0,
                                "by_monument_counts": Counter(),
                                "by_monument_corpus_ids": defaultdict(list),
                            },
                        )
                        a_entry["total_units"] += 1
                        if is_cond:
                            a_entry["conditional_units"] += 1
                        a_entry["by_monument_counts"][monument_id] += 1
                        a_entry["by_monument_corpus_ids"][monument_id].append(cid)

                if realia:
                    mon_realia_unit_count += 1
                    total_target_realia_units += 1
                    for item_realia in realia:
                        r_entry = realia_index.setdefault(
                            item_realia,
                            {
                                "realia": item_realia,
                                "ceremonial_category": REALIA_CATEGORY_MAPPING.get(item_realia, "liturgical_object"),
                                "total_units": 0,
                                "conditional_units": 0,
                                "by_monument_counts": Counter(),
                                "by_monument_corpus_ids": defaultdict(list),
                            },
                        )
                        r_entry["total_units"] += 1
                        if is_cond:
                            r_entry["conditional_units"] += 1
                        r_entry["by_monument_counts"][monument_id] += 1
                        r_entry["by_monument_corpus_ids"][monument_id].append(cid)

        monument_registry[monument_id] = {
            "monument_id": monument_id,
            "monument_title": atomic_data.get("monument_title", monument_id),
            "monument_type": atomic_data.get("monument_type", ""),
            "corpus_schema": atomic_data.get("corpus_schema", "3.0.0"),
            "is_typikon_monument": is_typikon_monument,
            "is_ceremonial_target": monument_id in CEREMONIAL_TARGET_MONUMENTS,
            "authority_tier": MONUMENT_AUTHORITY_TIERS.get(monument_id, {}).get("tier", "HISTORICAL_SERVICE_BOOK"),
            "promoted_dir": dest_mon_dir.relative_to(REPO_ROOT).as_posix(),
            "atomic_corpus_path": dest_atomic_path.relative_to(REPO_ROOT).as_posix(),
            "has_propers_corpus": has_propers,
            "propers_corpus_path": (
                (dest_mon_dir / f"{monument_id}_propers_corpus.json").relative_to(REPO_ROOT).as_posix()
                if has_propers
                else None
            ),
            "has_podoben_grid": has_podoben_grid,
            "podoben_grid_path": (
                (dest_mon_dir / f"{monument_id}_podoben_grid.json").relative_to(REPO_ROOT).as_posix()
                if has_podoben_grid
                else None
            ),
            "total_atomic_units": unit_count,
            "propers_items_count": propers_count,
            "propers_units_count": propers_count,
            "podoben_invocations_count": podoben_invocations_count,
            "counts_by_unit_class": dict(class_counter),
            "counts_by_subtype": dict(subtype_counter),
            "stamped_sacramental_cautela": stamped_cautela,
            "stamped_collision_markian": stamped_markian,
            "ceremonial_rubric_stats": (
                {
                    "rubric_or_statute_units": mon_rubric_count,
                    "is_conditional_units": mon_cond_count,
                    "units_with_actors_referenced": mon_actor_unit_count,
                    "units_with_realia_referenced": mon_realia_unit_count,
                }
                if monument_id in CEREMONIAL_TARGET_MONUMENTS
                else None
            ),
        }

    # Finalize serializable actors_index and realia_index
    serialized_actors: dict[str, dict[str, Any]] = {}
    for actor, data in sorted(actors_index.items(), key=lambda kv: (-kv[1]["total_units"], kv[0])):
        serialized_actors[actor] = {
            "actor": actor,
            "ceremonial_role": data["ceremonial_role"],
            "total_units": data["total_units"],
            "conditional_units": data["conditional_units"],
            "by_monument_counts": dict(data["by_monument_counts"]),
            "by_monument_corpus_ids": dict(data["by_monument_corpus_ids"]),
        }

    serialized_realia: dict[str, dict[str, Any]] = {}
    for realia_name, data in sorted(realia_index.items(), key=lambda kv: (-kv[1]["total_units"], kv[0])):
        serialized_realia[realia_name] = {
            "realia": realia_name,
            "ceremonial_category": data["ceremonial_category"],
            "total_units": data["total_units"],
            "conditional_units": data["conditional_units"],
            "by_monument_counts": dict(data["by_monument_counts"]),
            "by_monument_corpus_ids": dict(data["by_monument_corpus_ids"]),
        }

    target_monuments_summary: dict[str, dict[str, Any]] = {}
    for mid in CEREMONIAL_TARGET_MONUMENTS:
        reg = monument_registry[mid]
        auth = MONUMENT_AUTHORITY_TIERS[mid]
        target_monuments_summary[mid] = {
            "monument_id": mid,
            "label": auth["label"],
            "authority_tier": auth["tier"],
            "priority_rank": auth["priority_rank"],
            "normative_for_ugcc": auth["normative_for_ugcc"],
            "total_atomic_units": reg["total_atomic_units"],
            **(reg["ceremonial_rubric_stats"] or {}),
        }

    compiled_index = {
        "schema_version": "3.0.0",
        "synchronized_at": latest_generated_at,
        "hierarchy_of_authority_law": "Ordo Celebrationis > 2010 Lviv Typikon / 1899 Dolnytsky Parts II-V > Liturgicon > Dolnytsky Part I > Comparative Monuments (SGC-06b)",
        "totals": {
            "registered_monuments": len(monument_registry),
            "total_atomic_units": total_atomic_units,
            "ceremonial_target_monuments": len(CEREMONIAL_TARGET_MONUMENTS),
            "target_rubric_or_statute_units": total_target_rubrics,
            "target_is_conditional_units": total_target_conditional,
            "target_units_with_actors_referenced": total_target_actor_units,
            "target_units_with_realia_referenced": total_target_realia_units,
            "distinct_actors_referenced": len(serialized_actors),
            "distinct_realia_referenced": len(serialized_realia),
            "special_subtypes_counts": {k: len(v) for k, v in special_subtypes_index.items()},
            "distinct_podoben_models": len(podoben_models_index),
        },
        "monument_registry": monument_registry,
        "ceremonial_state_machine": {
            "target_monuments": target_monuments_summary,
            "conditional_rubrics_index": {
                "total_conditional_units": total_target_conditional,
                "by_monument_counts": {mid: len(conditional_by_monument.get(mid, [])) for mid in CEREMONIAL_TARGET_MONUMENTS},
                "by_category_counts": {cat: len(cids) for cat, cids in sorted(conditional_by_category.items())},
                "by_monument_corpus_ids": {mid: conditional_by_monument.get(mid, []) for mid in CEREMONIAL_TARGET_MONUMENTS},
                "by_category_corpus_ids": dict(sorted(conditional_by_category.items())),
                "records": conditional_rubrics_list,
            },
            "actors_index": serialized_actors,
            "realia_index": serialized_realia,
        },
        "special_subtypes_index": special_subtypes_index,
        "podoben_models_index": podoben_models_index,
    }

    CEREMONIAL_INDEX_PATH.write_text(
        json.dumps(compiled_index, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (SERVICE_BOOKS_DIR / "monument_registry.json").write_text(
        json.dumps(
            {
                "schema_version": "4.0.0",
                "synchronized_at": latest_generated_at,
                "totals": compiled_index["totals"],
                "monument_registry": monument_registry,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return compiled_index["totals"]


def verify_02l_integrity(max_drift_pct: float = 5.0) -> dict[str, Any]:
    """Read-only D8b integrity audit of 02l_monument_ceremonial_index.json across all 10 target monuments."""
    if not CEREMONIAL_INDEX_PATH.is_file():
        raise FileNotFoundError(f"Missing ceremonial index: {CEREMONIAL_INDEX_PATH}")

    idx_doc = load_json_bom_safe(CEREMONIAL_INDEX_PATH)
    reg = idx_doc.get("monument_registry", {})
    records = idx_doc.get("ceremonial_state_machine", {}).get("conditional_rubrics_index", {}).get("records", [])

    records_by_monument: dict[str, list[str]] = defaultdict(list)
    for rec in records:
        mid = rec.get("monument_id")
        cid = rec.get("corpus_id")
        if mid and cid:
            records_by_monument[mid].append(str(cid))

    per_monument: dict[str, dict[str, Any]] = {}
    failed_monuments: list[str] = []

    for mid in CEREMONIAL_TARGET_MONUMENTS:
        reg_entry = reg.get(mid, {})
        rel_corpus_path = reg_entry.get("atomic_corpus_path")
        corpus_path = (REPO_ROOT / rel_corpus_path) if rel_corpus_path else None
        if not corpus_path or not corpus_path.is_file():
            per_monument[mid] = {
                "corpus_found": False,
                "atomic_corpus_path": rel_corpus_path,
                "resolved_02l_ids": 0,
                "total_02l_ids": len(records_by_monument.get(mid, [])),
                "id_resolution_rate_pct": 0.0,
                "total_atomic_units": 0,
                "drifted_units": 0,
                "nw_drift_pct": 100.0,
                "passed": False,
            }
            failed_monuments.append(mid)
            continue

        corpus_doc = load_json_bom_safe(corpus_path)
        units = corpus_doc.get("units", corpus_doc if isinstance(corpus_doc, list) else [])
        valid_ids: set[str] = set()
        drifted_units = 0
        for u in units:
            if not isinstance(u, dict):
                continue
            for id_key in ("corpus_id", "physical_unit_id"):
                val = u.get(id_key)
                if val:
                    valid_ids.add(str(val))
            align_m = str(u.get("alignment_method", "") or "").upper()
            src_txt = str(u.get("verbatim_source_text") or u.get("slavonic_text") or "").strip()
            eng_txt = str(u.get("english_text") or u.get("english_cohort_translation") or "").strip()
            if "UNALIGNED" in align_m or "SUSPICIOUS" in align_m or "DRIFT" in align_m or (src_txt and not eng_txt):
                drifted_units += 1

        cids = records_by_monument.get(mid, [])
        resolved = sum(1 for cid in cids if cid in valid_ids)
        total_cids = len(cids)
        res_pct = round((resolved / total_cids) * 100.0, 2) if total_cids else 100.0
        total_units = len(units)
        drift_pct = round((drifted_units / total_units) * 100.0, 2) if total_units else 0.0
        passed = (res_pct == 100.0) and (drift_pct <= max_drift_pct)
        if not passed:
            failed_monuments.append(mid)

        per_monument[mid] = {
            "corpus_found": True,
            "atomic_corpus_path": rel_corpus_path,
            "resolved_02l_ids": resolved,
            "total_02l_ids": total_cids,
            "id_resolution_rate_pct": res_pct,
            "total_atomic_units": total_units,
            "drifted_units": drifted_units,
            "nw_drift_pct": drift_pct,
            "passed": passed,
        }

    return {
        "mode": "verify-02l-integrity",
        "max_drift_pct_threshold": max_drift_pct,
        "target_monuments_checked": len(CEREMONIAL_TARGET_MONUMENTS),
        "all_passed": len(failed_monuments) == 0,
        "failed_monuments": failed_monuments,
        "per_monument": per_monument,
    }


def _preflight_02l_guard(allow_drifted: bool = False, max_drift_pct: float = 5.0) -> dict[str, Any]:
    """D8b hard-fail preflight guard before writing 02l_monument_ceremonial_index.json."""
    if not CEREMONIAL_INDEX_PATH.is_file():
        return {"skipped": True, "reason": "02l_monument_ceremonial_index.json not yet present"}
    report = verify_02l_integrity(max_drift_pct=max_drift_pct)
    if not report["all_passed"] and not allow_drifted:
        raise RuntimeError(
            "D8b PREFLIGHT GUARD BLOCKED 02l WRITE: target monuments failed integrity/drift threshold "
            f"(max_drift_pct={max_drift_pct}%, required id_resolution=100%): {report['failed_monuments']}. "
            "Pass --allow-drifted to override explicitly."
        )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Ingest promoted monument corpora and compile 02l_monument_ceremonial_index.json."
    )
    parser.add_argument(
        "--verify-02l-integrity",
        action="store_true",
        help="Read-only D8b audit of 02l physical_unit_id/corpus_id resolution and NW drift across all 10 target monuments.",
    )
    parser.add_argument(
        "--allow-drifted",
        action="store_true",
        help="Explicitly override the D8b hard-fail preflight guard when writing 02l_monument_ceremonial_index.json.",
    )
    parser.add_argument(
        "--max-drift-pct",
        type=float,
        default=5.0,
        help="Maximum allowed NW alignment drift percentage per target monument (default: 5.0).",
    )
    args = parser.parse_args(argv)

    if args.verify_02l_integrity:
        report = verify_02l_integrity(max_drift_pct=args.max_drift_pct)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    _preflight_02l_guard(allow_drifted=args.allow_drifted, max_drift_pct=args.max_drift_pct)
    totals = ingest_all_monuments()
    print("[INGEST MONUMENT CORPORA] Completed successfully:")
    print(json.dumps(totals, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
