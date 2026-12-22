"""
Ruthenian Engine - EngineCore
Extracted from ruthenian_engine.py during Phase 1 modularization.
"""
from collections.abc import Mapping

import json
import os
import re
from datetime import date, timedelta
import copy
import functools

from engine.immutable_store import EMPTY_MAPPING, freeze_nested, get_corpus_store
from engine.utils.diagnostics import (
    handle_resolver_exception,
    record_runtime_error,
    safe_calculate_rank,
)
from typikon_digest_generator import TypikonDigestGenerator

def liturgical_source(ordo=None, dolnytsky=None, other=None):
    """
    Strict decorator to enforce explicit grounding of liturgical logic in primary sources.
    - ordo: Citation from Ordo Celebrationis (1996) for physical choreography.
    - dolnytsky: Citation from Dolnytsky Typikon (1899) for variable textual content.
    """
    def decorator(func):
        func.__liturgical_source__ = {
            "ordo": ordo,
            "dolnytsky": dolnytsky,
            "other": other
        }
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            return func(*args, **kwargs)
        return wrapper
    return decorator


class EngineCore:

    """Mixin providing core methods for RuthenianEngine."""

    def _record_runtime_error(self, component, exc, *, detail=""):
        return record_runtime_error(self, component, exc, detail=detail)

    def _handle_resolver_exception(self, component, exc, *, detail=""):
        return handle_resolver_exception(self, component, exc, detail=detail)

    def _safe_calculate_rank(self, context, default=5):
        return safe_calculate_rank(self, context, default=default)


    def __init__(self, base_dir=".", temple_feast_date=None, temple_patron=None, temple_type="saint", parish_profile=None, hierarchy=None, version="royal_doors", paschalion="gregorian", fixed_recension_path=None, variable_recension_path=None, external_assets_dir=None, calendar_source=None, calendar_regime=None, use_almanac_cache=False, ordinaries_recension=None, propers_recension=None, strict_corpus_mode=False, load_atomic_corpus=True):
        self.base_dir = base_dir
        self.use_almanac_cache = use_almanac_cache
        self.load_atomic_corpus = bool(load_atomic_corpus)
        self.json_db = os.path.join(base_dir, "json_db")
        self.paschalion = paschalion # 'gregorian' or 'julian'
        print(f"Engine: Paschalion -> [{self.paschalion.upper()}]")
        
        # Recension Architecture (Dual-Path)
        self.fixed_recension_path = fixed_recension_path
        self.variable_recension_path = variable_recension_path
        
        # Legacy/Single-Path Backward Compatibility & External Boundary
        self.external_assets_dir = external_assets_dir if external_assets_dir else variable_recension_path

        if self.fixed_recension_path:
             print(f"Engine: Fixed Recension -> [{self.fixed_recension_path}]")
        if self.variable_recension_path:
             print(f"Engine: Variable Recension -> [{self.variable_recension_path}]")
        
        self.version_map = {
            "stamford": "stamford_2014",
            "stamford_2014": "stamford_2014",
            "royal_doors": "royal_doors",
            "lviv": "lviv",
            "lviv_2010": "lviv",
            "st_sergius": "st_sergius",
            "sheptytsky": "sheptytsky_2021",
            "sheptytsky_2021": "sheptytsky_2021",
            "sheptytsky_printed": "sheptytsky_2021"
        }
        self.folder_map = {
             "stamford_2014": "stamford",
             "royal_doors": "stamford",
             "lviv": "lviv",
             "st_sergius": "st_sergius",
             "sheptytsky_2021": "stamford"
        }
        
        self.version_id = self.version_map.get(version, version)
        self.version = self.version_id
        self.ordinaries_recension = self.version_map.get(ordinaries_recension, ordinaries_recension) if ordinaries_recension else self.version_id
        self.propers_recension = self.version_map.get(propers_recension, propers_recension) if propers_recension else self.version_id
        self.strict_corpus_mode = bool(strict_corpus_mode)
        # Default internal folder if no external path provided
        self.content_folder = self.folder_map.get(self.version_id, "stamford")
        
        print(f"Engine Init: Logic=[{self.version_id}] | Ordinaries=[{self.ordinaries_recension}] | Propers=[{self.propers_recension}] | Strict=[{self.strict_corpus_mode}] | Internal Content=[json_db/{self.content_folder}]")

        self.temple_feast_date = temple_feast_date
        self.temple_patron = temple_patron
        self.temple_type = temple_type
        self.hierarchy = hierarchy or {}
        self.trace_log = []
        self._almanacs = {}
        self._last_unresolved_refs = []
        self._last_runtime_errors = []
        self.calendar_source = calendar_source

        # Instantiate resolver registry for logic safety
        from engine.resolver_registry import ResolverRegistry
        self.resolver_registry = ResolverRegistry(self.base_dir)

        # Primary Source: Unified Calendar Data (Fixed & Movable)
        # HD-02: Expose calendar_ugcc_official.json as an explicit selectable calendar_regime="ugcc_official"
        # alongside default "typikon_2010" (preserving 13 synodal overrides & 5 lviv_1899_transfer_to_sunday rules).
        if calendar_regime is not None:
            _norm_regime = str(calendar_regime).strip().lower()
            self.calendar_regime = "ugcc_official" if _norm_regime in ("ugcc_official", "ugcc") else "typikon_2010"
        else:
            self.calendar_regime = "typikon_2010"

        calendar_file = (
            "json_db/calendar_ugcc_official.json"
            if self.calendar_regime == "ugcc_official"
            else "json_db/calendar_typikon.json"
        )
        if calendar_source:
            self.calendar_source = calendar_source
        else:
            self.calendar_source = "typikon" if self.version_id in ("lviv", "lviv_1899") else "ugcc_official"

        # DO-11 / Locked G3: Load recursively deep-frozen STANDALONE_GIT_TRACKED corpus & calendar stores
        # from the process-singleton ImmutableCorpusStore so multi-config cached engines share read-only memory.
        store = get_corpus_store()
        abs_base_dir = os.path.abspath(self.base_dir)
        bundle = store.get_or_load_standalone_bundle(
            abs_base_dir,
            self.content_folder,
            self._build_standalone_corpus_bundle,
        )

        self.modern_english_profiles = bundle["modern_english_profiles"]
        self.parish_profile = dict(parish_profile or {})
        _default_modern_prof = self.modern_english_profiles.get("default_profile", "st_josaphat_parish")
        _modern_prof_ids = set(self.modern_english_profiles.get("modern_english_profiles") or [
            "st_josaphat_parish", "royal_doors", "stamford_2014", "sheptytsky_2021", "st_sergius"
        ])
        if self.version_id in _modern_prof_ids:
            self.parish_profile.setdefault("pointing_profile", _default_modern_prof)
            self.parish_profile.setdefault("doxology_pointing", _default_modern_prof)
            _prof_cfg = (self.modern_english_profiles.get("profiles") or {}).get(
                self.version_id, (self.modern_english_profiles.get("profiles") or {}).get(_default_modern_prof, {})
            )
            self.parish_profile.setdefault(
                "terminology_glossary", _prof_cfg.get("terminology_glossary", "ugcc_royal_doors_modern_en")
            )

        self.assets_map = bundle["assets_map"]
        self.components = bundle["components"]
        self.rank_taxonomy = bundle["rank_taxonomy"]
        self.scenario_registry = bundle["scenario_registry"]
        self.triodion_logic = bundle["triodion_logic"]
        self.vespers_logic = bundle["vespers_logic"]
        self.small_vespers_logic = bundle["small_vespers_logic"]
        self.matins_logic = bundle["matins_logic"]
        self.temple_logic = bundle["temple_logic"]
        self.liturgy_logic = bundle["liturgy_logic"]
        self.ceremonial_logic = bundle["ceremonial_logic"]
        self.monument_ceremonial_index = bundle["monument_ceremonial_index"]
        self.monument_corpora_registry = bundle["monument_corpora_registry"]
        self.presanctified_logic = bundle["presanctified_logic"]
        self.hours_logic = bundle["hours_logic"]
        self.compline_logic = bundle["compline_logic"]
        self.hours_structures = bundle["hours_structures"]
        self.midnight_logic = bundle["midnight_logic"]
        self.god_is_lord_logic = bundle["god_is_lord_logic"]
        self.general_cases = bundle["general_cases"]
        self.collision_db = bundle["collision_db"]

        self.royal_doors_db = bundle["royal_doors_db"]
        self.royal_doors_ordinaries_db = bundle["royal_doors_ordinaries_db"]
        self.royal_doors_propers_db = bundle["royal_doors_propers_db"]
        self.stamford_db = bundle["stamford_db"]
        self.stamford_ordinaries_db = bundle["stamford_ordinaries_db"]
        self.stamford_propers_db = bundle["stamford_propers_db"]
        self.st_sergius_db = bundle["st_sergius_db"]
        self.st_sergius_ordinaries_db = bundle["st_sergius_ordinaries_db"]
        self.st_sergius_propers_db = bundle["st_sergius_propers_db"]
        self.sheptytsky_printed_db = bundle["sheptytsky_printed_db"]
        self.sheptytsky_2021_db = bundle["sheptytsky_2021_db"]
        self.sheptytsky_ordinaries_db = bundle["sheptytsky_ordinaries_db"]
        self.sheptytsky_propers_db = bundle["sheptytsky_propers_db"]
        self.recension_book_shards = bundle["recension_book_shards"]
        self.general_menaion_db = bundle["general_menaion_db"]
        self.dolnytsky_movable = bundle["dolnytsky_movable"]
        self.katavasia_seasons = bundle["katavasia_seasons"]
        self.pure_typikon_db = bundle["pure_typikon_db"]
        self.propers_web_db = bundle["propers_web_db"]
        self.royal_doors_drift_db = bundle["royal_doors_drift_db"]
        self.stamford_2014_db = self.stamford_db
        # HD-09: Quarantine _uk Lviv 2010 propers into dedicated lviv_2010_uk bucket;
        # remove cross-wiring of Ukrainian Lviv propers into stamford_printed_db.
        self.lviv_2010_uk_db = bundle["lviv_2010_uk_db"]
        self.stamford_printed_db = bundle["stamford_printed_db"]
        self.royal_doors_web_db = bundle["royal_doors_web_db"]
        self.stamford_web_2026_db = bundle["stamford_web_2026_db"]
        self.daily_cycle = bundle["daily_cycle"]

        # Load External Assets (Fixed and Variable Recensions) into a dedicated frozen text_db when configured
        has_external = bool(
            (self.fixed_recension_path and os.path.exists(self.fixed_recension_path))
            or (self.variable_recension_path and os.path.exists(self.variable_recension_path))
            or (self.external_assets_dir and os.path.exists(self.external_assets_dir))
        )
        if has_external:
            self.text_db = dict(bundle["text_db"])
            if self.fixed_recension_path and os.path.exists(self.fixed_recension_path):
                self._load_external_assets(self.fixed_recension_path, "Fixed")
            if self.variable_recension_path and os.path.exists(self.variable_recension_path):
                self._load_external_assets(self.variable_recension_path, "Variable")
            elif self.external_assets_dir and os.path.exists(self.external_assets_dir):
                # Legacy single-path fallback
                self._load_external_assets(self.external_assets_dir, "Legacy")
            self.text_db = freeze_nested(self.text_db)
        else:
            self.text_db = bundle["text_db"]

        # Set primary and backup database references
        if self.version_id == "royal_doors":
            self.primary_db = self.royal_doors_db
            self.backup_db = EMPTY_MAPPING if self.strict_corpus_mode else self.stamford_db
        elif self.version_id == "stamford_2014":
            self.primary_db = self.stamford_db
            self.backup_db = EMPTY_MAPPING if self.strict_corpus_mode else self.royal_doors_db
        else:
            # Custom version selection (fallback to Royal Doors & Stamford unless strict_corpus_mode)
            self.primary_db = self.text_db
            self.backup_db = EMPTY_MAPPING if self.strict_corpus_mode else self.stamford_db

        # Shared deep-frozen version-specific Menaion logic and regime-specific fixed calendar
        self.menaion_logic = store.get_or_load_menaion_logic(
            abs_base_dir,
            self.version_id,
            self._build_menaion_logic_dict,
        )
        self.dolnytsky_fixed = store.get_or_load_calendar_fixed(
            abs_base_dir,
            self.calendar_regime,
            lambda: self._load_json(calendar_file),
        )

        # Validation
        if not self.dolnytsky_fixed:
            print(f"WARNING: Failed to load '{calendar_file}'. Fixed calendar overrides disabled.")
        if not self.dolnytsky_movable:
            print("WARNING: Failed to load 'calendar_movable.json'. Movable calendar overrides disabled.")
        if not self.katavasia_seasons:
            print("WARNING: Failed to load 'katavasia_seasons.json'. Katavasia lookup disabled.")

        # Load 5-Shard Unified Atomic Key-Value Liturgical Corpus only when opted in
        # (web/dashboard mode passes load_atomic_corpus=False to cap PeakWorkingSet <= 450 MB).
        # Locked G3: top-level MappingProxyType frozen via ImmutableCorpusStore.
        self.atomic_corpus_db = EMPTY_MAPPING
        self.atomic_corpus_aliases = EMPTY_MAPPING
        if self.load_atomic_corpus and hasattr(self, "_load_atomic_corpus"):
            self._load_atomic_corpus()
        self.corpus_mode = (
            "FULL_LOCAL_CORPUS"
            if (self.load_atomic_corpus and len(self.atomic_corpus_db) > 0)
            else "STANDALONE_GIT_TRACKED"
        )

    def _build_menaion_logic_dict(self):
        """Build mutable menaion_logic dict once for ImmutableCorpusStore freezing."""
        prev = getattr(self, "menaion_logic", None)
        self.menaion_logic = {}
        try:
            self._load_menaion_files()
            return self.menaion_logic
        finally:
            if prev is not None:
                self.menaion_logic = prev

    def _build_standalone_corpus_bundle(self):
        """Load all standalone JSON logic, calendar, and recension corpora once for deep-freezing."""
        modern_english_profiles = self._load_json("json_db/modern_english_profiles.json") or {}
        assets_map = self._load_json("json_db/03_assets_map.json")
        _comp_data = self._load_json("json_db/00_components.json")
        components = dict(_comp_data.get("components", {}))
        for k, v in _comp_data.items():
            if k.startswith("components."):
                name = k.split("components.", 1)[1]
                if name not in components:
                    components[name] = v
        rank_taxonomy = _comp_data.get("system_definitions", {}).get("rank_taxonomy", {})
        scenario_registry = self._load_json("json_db/00_master_scenario_registry.json")
        triodion_logic = self._load_json("json_db/02c_logic_triodion.json")
        vespers_logic = self._load_json("json_db/04_logic_vespers.json")
        small_vespers_logic = self._load_json("json_db/04_logic_small_vespers.json")
        matins_logic = self._load_json("json_db/02e_logic_matins.json")
        temple_logic = self._load_json("json_db/02d_logic_temple.json")
        liturgy_logic = self._load_json("json_db/02f_logic_liturgy.json")
        ceremonial_logic = self._load_json("json_db/02g_logic_ceremonial.json")
        monument_ceremonial_index = self._load_json("json_db/02l_monument_ceremonial_index.json")
        monument_corpora_registry = (monument_ceremonial_index or {}).get("monument_registry", {})
        presanctified_logic = self._load_json("json_db/02g_logic_presanctified.json")
        hours_logic = self._load_json("json_db/02h_logic_hours.json")
        compline_logic = self._load_json("json_db/02i_logic_compline.json")
        hours_structures = {
            1: self._load_json("json_db/01a_struct_hour_1.json"),
            3: self._load_json("json_db/01b_struct_hour_3.json"),
            6: self._load_json("json_db/01c_struct_hour_6.json"),
            9: self._load_json("json_db/01d_struct_hour_9.json"),
        }
        midnight_logic = self._load_json("json_db/02j_logic_midnight.json")
        god_is_lord_logic = self._load_json("json_db/02c_logic_troparia_god_is_lord.json")
        general_cases = self._load_json("json_db/02a_logic_general.json")
        collision_db = self._load_json("json_db/02k_logic_collisions.json")

        royal_doors_db = {}
        royal_doors_ordinaries_db = {}
        royal_doors_propers_db = {}
        stamford_db = {}
        stamford_ordinaries_db = {}
        stamford_propers_db = {}
        st_sergius_ordinaries_db = {}
        st_sergius_propers_db = {}
        sheptytsky_ordinaries_db = {}
        sheptytsky_propers_db = {}
        lviv_db = {}
        lviv_ordinaries_db = {}
        lviv_propers_db = {}
        text_db = {}
        recension_book_shards = {
            "royal_doors": {},
            "stamford_2014": {},
            "st_sergius": {},
            "sheptytsky_2021": {},
            "lviv": {},
        }
        # Temporarily bind recension_book_shards so _load_recension_book_shards populates the fresh dict
        self.recension_book_shards = recension_book_shards

        rd_dir = "Data/Service Books/Recensions/Royal Doors/JSON/assets"
        stam_dir = "Data/Service Books/Recensions/Stamford Divine Office/JSON/assets"
        self._load_recension_book_shards(
            rd_dir,
            combined_db=royal_doors_db,
            ordinaries_db=royal_doors_ordinaries_db,
            propers_db=royal_doors_propers_db,
            recension_key="royal_doors",
        )
        self._load_recension_book_shards(
            stam_dir,
            combined_db=stamford_db,
            ordinaries_db=stamford_ordinaries_db,
            propers_db=stamford_propers_db,
            recension_key="stamford_2014",
        )

        self._load_versioned_texts("json_db/text_pentecostarion_pascha.json", target_db=text_db)
        self._load_versioned_texts(target_db=text_db)

        general_menaion_db = self._load_json("json_db/common/text_general_menaion.json") or {}
        stam_common_path = os.path.abspath(os.path.join(self.base_dir, f"{stam_dir}/text_general_menaion.json"))
        if os.path.exists(stam_common_path):
            general_menaion_db.update(self._load_json(stam_common_path))
        rd_common_path = os.path.abspath(os.path.join(self.base_dir, f"{rd_dir}/text_general_menaion.json"))
        if os.path.exists(rd_common_path):
            general_menaion_db.update(self._load_json(rd_common_path))

        dolnytsky_movable = self._load_json("json_db/calendar_movable.json")
        katavasia_seasons = self._load_json("json_db/katavasia_seasons.json")

        st_sergius_db = {}
        st_serg_full = self._load_json("json_db/st_sergius/text_st_sergius.json")
        if isinstance(st_serg_full, Mapping):
            st_sergius_db.update(st_serg_full)
        st_serg_t1 = self._load_json("json_db/st_sergius/octoechos_tone_1_refined.json")
        if isinstance(st_serg_t1, Mapping):
            st_sergius_db.update(st_serg_t1)

        pure_typikon_db = self._load_json("json_db/propers_comparisons/festal_propers_pure_typikon_database.json") or {}
        propers_web_db = self._load_json("json_db/propers_comparisons/festal_propers_database.json") or {}

        royal_doors_drift_db = {}
        drift_list = self._load_json("json_db/propers_comparisons/royaldoors_daily_drift_mapping.json") or []
        for item in drift_list:
            mm_dd = item.get("mm_dd")
            element = item.get("element")
            if mm_dd and element:
                royal_doors_drift_db[(mm_dd, element)] = item.get("pairs", [])

        sheptytsky_printed_db = {k[:-3]: v for k, v in pure_typikon_db.items() if k.endswith("_en")}
        for ss_dir in (
            "Data/Service Books/Recensions/St Sergius/JSON/assets",
            "Data/Service Books/Recensions/St. Sergius/JSON/assets",
        ):
            self._load_recension_book_shards(
                ss_dir,
                combined_db=st_sergius_db,
                ordinaries_db=st_sergius_ordinaries_db,
                propers_db=st_sergius_propers_db,
                recension_key="st_sergius",
            )
        for sh_dir in (
            "Data/Service Books/Recensions/Sheptytsky 2021/JSON/assets",
            "Data/Service Books/Recensions/Sheptytsky/JSON/assets",
        ):
            self._load_recension_book_shards(
                sh_dir,
                combined_db=sheptytsky_printed_db,
                ordinaries_db=sheptytsky_ordinaries_db,
                propers_db=sheptytsky_propers_db,
                recension_key="sheptytsky_2021",
            )
        sheptytsky_2021_db = dict(sheptytsky_printed_db)
        lviv_2010_uk_db = {k[:-3]: v for k, v in pure_typikon_db.items() if k.endswith("_uk")}
        for lv_dir in (
            "Data/Service Books/Recensions/Lviv/JSON/assets",
            "Data/Service Books/Recensions/Lviv 2010/JSON/assets",
        ):
            self._load_recension_book_shards(
                lv_dir,
                combined_db=lviv_db,
                ordinaries_db=lviv_ordinaries_db,
                propers_db=lviv_propers_db,
                recension_key="lviv",
            )
        lviv_witness_key_map_raw = self._load_json("json_db/lviv/lviv_witness_key_map.json") or {}
        lviv_witness_key_map = (
            lviv_witness_key_map_raw.get("mappings", lviv_witness_key_map_raw)
            if isinstance(lviv_witness_key_map_raw, Mapping)
            else {}
        )
        stamford_printed_db = {}
        royal_doors_web_db = {k[:-3]: v for k, v in propers_web_db.items() if k.endswith("_en")}
        stamford_web_2026_db = {k[:-3]: v for k, v in propers_web_db.items() if k.endswith("_uk")}

        daily_cycle = [
            {"name": "Vespers", "type_key": "vespers_type", "root": "daily_vespers", "file": "json_db/01h_struct_vespers.json"},
            {"name": "Compline", "type_key": "compline_type", "root": "small_compline", "file": "json_db/01f_struct_compline.json"},
            {"name": "Midnight Office", "type_key": "midnight_type", "root": "midnight_daily", "file": "json_db/01g_struct_midnight.json"},
            {"name": "Matins", "type_key": "matins_type", "root": "daily_matins", "file": "json_db/01i_struct_matins.json"},
            {"name": "First Hour", "type_key": "hours_type_1", "root": "structure_standard", "file": "json_db/01a_struct_hour_1.json"},
            {"name": "Third Hour", "type_key": "hours_type_3", "root": "structure_standard", "file": "json_db/01b_struct_hour_3.json"},
            {"name": "Sixth Hour", "type_key": "hours_type_6", "root": "structure_standard", "file": "json_db/01c_struct_hour_6.json"},
            {"name": "Ninth Hour", "type_key": "hours_type_9", "root": "structure_standard", "file": "json_db/01d_struct_hour_9.json"},
            {"name": "Liturgy", "type_key": "liturgy_type", "root": "liturgy_chrysostom", "file": "json_db/01j_struct_liturgy.json"},
        ]

        return {
            "modern_english_profiles": modern_english_profiles,
            "assets_map": assets_map,
            "components": components,
            "rank_taxonomy": rank_taxonomy,
            "scenario_registry": scenario_registry,
            "triodion_logic": triodion_logic,
            "vespers_logic": vespers_logic,
            "small_vespers_logic": small_vespers_logic,
            "matins_logic": matins_logic,
            "temple_logic": temple_logic,
            "liturgy_logic": liturgy_logic,
            "ceremonial_logic": ceremonial_logic,
            "monument_ceremonial_index": monument_ceremonial_index,
            "monument_corpora_registry": monument_corpora_registry,
            "presanctified_logic": presanctified_logic,
            "hours_logic": hours_logic,
            "compline_logic": compline_logic,
            "hours_structures": hours_structures,
            "midnight_logic": midnight_logic,
            "god_is_lord_logic": god_is_lord_logic,
            "general_cases": general_cases,
            "collision_db": collision_db,
            "royal_doors_db": royal_doors_db,
            "royal_doors_ordinaries_db": royal_doors_ordinaries_db,
            "royal_doors_propers_db": royal_doors_propers_db,
            "stamford_db": stamford_db,
            "stamford_ordinaries_db": stamford_ordinaries_db,
            "stamford_propers_db": stamford_propers_db,
            "st_sergius_db": st_sergius_db,
            "st_sergius_ordinaries_db": st_sergius_ordinaries_db,
            "st_sergius_propers_db": st_sergius_propers_db,
            "sheptytsky_printed_db": sheptytsky_printed_db,
            "sheptytsky_2021_db": sheptytsky_2021_db,
            "sheptytsky_ordinaries_db": sheptytsky_ordinaries_db,
            "sheptytsky_propers_db": sheptytsky_propers_db,
            "text_db": text_db,
            "recension_book_shards": recension_book_shards,
            "general_menaion_db": general_menaion_db,
            "dolnytsky_movable": dolnytsky_movable,
            "katavasia_seasons": katavasia_seasons,
            "pure_typikon_db": pure_typikon_db,
            "propers_web_db": propers_web_db,
            "royal_doors_drift_db": royal_doors_drift_db,
            "lviv_2010_uk_db": lviv_2010_uk_db,
            "lviv_db": lviv_db,
            "lviv_ordinaries_db": lviv_ordinaries_db,
            "lviv_propers_db": lviv_propers_db,
            "lviv_witness_key_map": lviv_witness_key_map,
            "stamford_printed_db": stamford_printed_db,
            "royal_doors_web_db": royal_doors_web_db,
            "stamford_web_2026_db": stamford_web_2026_db,
            "daily_cycle": daily_cycle,
        }


    def log(self, message):
        self.trace_log.append(message)


    def get_debug_report(self):
        return "\n".join(self.trace_log)


    def _get_almanac(self, year):
        if not getattr(self, "use_almanac_cache", False):
            return None
        # Bypass almanac if calendar_source is overridden from the version's default calendar
        default_source = "typikon" if self.version_id == "lviv" else "ugcc_official"
        if getattr(self, "calendar_source", default_source) != default_source:
            return None

        paschalion = getattr(self, "paschalion", "gregorian")
        cache_key = (year, paschalion)
        if cache_key not in self._almanacs:
            pasch_suffix = f"_{paschalion}" if paschalion != "gregorian" else ""
            # Check for version-specific almanac first
            version_almanac = f"annual_almanac_{self.version_id}_{year}{pasch_suffix}.json"
            almanac_path = os.path.join(self.json_db, "almanac", version_almanac)
            
            # Fallback for lviv to the default pre-computed almanac
            if not os.path.exists(almanac_path) and self.version_id == "lviv":
                almanac_path = os.path.join(self.json_db, "almanac", f"annual_almanac_{year}{pasch_suffix}.json")
                
            if os.path.exists(almanac_path):
                try:
                    with open(almanac_path, "r", encoding="utf-8") as f:
                        self._almanacs[cache_key] = json.load(f)
                    print(f"Engine: Loaded pre-computed almanac for year {year} ({os.path.basename(almanac_path)})")
                except Exception as e:
                    print(f"WARNING: Failed to load almanac {almanac_path}: {e}")
                    self._almanacs[cache_key] = None
            else:
                self._almanacs[cache_key] = None
        return self._almanacs[cache_key]
