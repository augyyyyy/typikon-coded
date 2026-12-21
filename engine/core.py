"""
Ruthenian Engine - EngineCore
Extracted from ruthenian_engine.py during Phase 1 modularization.
"""

import json
import os
import re
from datetime import date, timedelta
import copy
import functools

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
        self.modern_english_profiles = self._load_json("json_db/modern_english_profiles.json") or {}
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
        self.hierarchy = hierarchy or {}
        self.trace_log = []
        self._almanacs = {}
        self.calendar_source = calendar_source
        
        # Instantiate resolver registry for logic safety
        from engine.resolver_registry import ResolverRegistry
        self.resolver_registry = ResolverRegistry(self.base_dir)

        self.assets_map = self._load_json("json_db/03_assets_map.json")
        _comp_data = self._load_json("json_db/00_components.json")
        self.components = _comp_data.get("components", {}) # Unwrapped
        for k, v in _comp_data.items():
            if k.startswith("components."):
                name = k.split("components.", 1)[1]
                if name not in self.components:
                    self.components[name] = v
        self.rank_taxonomy = _comp_data.get("system_definitions", {}).get("rank_taxonomy", {})
        self.scenario_registry = self._load_json("json_db/00_master_scenario_registry.json")
        self.triodion_logic = self._load_json("json_db/02c_logic_triodion.json")
        self.vespers_logic = self._load_json("json_db/04_logic_vespers.json")
        self.small_vespers_logic = self._load_json("json_db/04_logic_small_vespers.json")
        self.matins_logic = self._load_json("json_db/02e_logic_matins.json")
        self.temple_logic = self._load_json("json_db/02d_logic_temple.json")
        self.liturgy_logic = self._load_json("json_db/02f_logic_liturgy.json")
        self.ceremonial_logic = self._load_json("json_db/02g_logic_ceremonial.json")
        self.monument_ceremonial_index = self._load_json("json_db/02l_monument_ceremonial_index.json")
        self.monument_corpora_registry = (self.monument_ceremonial_index or {}).get("monument_registry", {})
        self.presanctified_logic = self._load_json("json_db/02g_logic_presanctified.json")
        self.hours_logic = self._load_json("json_db/02h_logic_hours.json")
        self.compline_logic = self._load_json("json_db/02i_logic_compline.json")
        self.hours_structures = {
            1: self._load_json("json_db/01a_struct_hour_1.json"),
            3: self._load_json("json_db/01b_struct_hour_3.json"),
            6: self._load_json("json_db/01c_struct_hour_6.json"),
            9: self._load_json("json_db/01d_struct_hour_9.json")
        }
        self.menaion_logic = {}
        self._load_menaion_files()
        self.midnight_logic = self._load_json("json_db/02j_logic_midnight.json")
        self.god_is_lord_logic = self._load_json("json_db/02c_logic_troparia_god_is_lord.json")
        self.general_cases = self._load_json("json_db/02a_logic_general.json")
        self.collision_db = self._load_json("json_db/02k_logic_collisions.json")
        
        # Load Text Databases (Multi-Layer Modular Per-Book Strategy)
        self.royal_doors_db = {}
        self.royal_doors_ordinaries_db = {}
        self.royal_doors_propers_db = {}
        self.stamford_db = {}
        self.stamford_ordinaries_db = {}
        self.stamford_propers_db = {}
        self.st_sergius_ordinaries_db = {}
        self.st_sergius_propers_db = {}
        self.sheptytsky_ordinaries_db = {}
        self.sheptytsky_propers_db = {}
        self.text_db = {}
        self.recension_book_shards = {
            "royal_doors": {},
            "stamford_2014": {},
            "st_sergius": {},
            "sheptytsky_2021": {},
        }
        
        # Set primary and backup database references
        if self.version_id == "royal_doors":
            self.primary_db = self.royal_doors_db
            self.backup_db = {} if self.strict_corpus_mode else self.stamford_db
        elif self.version_id == "stamford_2014":
            self.primary_db = self.stamford_db
            self.backup_db = {} if self.strict_corpus_mode else self.royal_doors_db
        else:
            # Custom version selection (fallback to Royal Doors & Stamford unless strict_corpus_mode)
            self.primary_db = self.text_db
            self.backup_db = {} if self.strict_corpus_mode else self.stamford_db

        # 1. Load Modular Per-Book Shards across all Recensions (Auto-discovered + canonical order)
        rd_dir = "Data/Service Books/Recensions/Royal Doors/JSON/assets"
        stam_dir = "Data/Service Books/Recensions/Stamford Divine Office/JSON/assets"
        self._load_recension_book_shards(
            rd_dir,
            combined_db=self.royal_doors_db,
            ordinaries_db=self.royal_doors_ordinaries_db,
            propers_db=self.royal_doors_propers_db,
            recension_key="royal_doors"
        )
        self._load_recension_book_shards(
            stam_dir,
            combined_db=self.stamford_db,
            ordinaries_db=self.stamford_ordinaries_db,
            propers_db=self.stamford_propers_db,
            recension_key="stamford_2014"
        )

        # 3. Load other common/shared texts
        self._load_versioned_texts("json_db/text_pentecostarion_pascha.json")
        self._load_versioned_texts()
        
        # 4. Load General Menaion databases
        self.general_menaion_db = self._load_json("json_db/common/text_general_menaion.json")
        # Overlay Stamford General Menaion (backup)
        stam_common_path = os.path.abspath(os.path.join(self.base_dir, f"{stam_dir}/text_general_menaion.json"))
        if os.path.exists(stam_common_path):
            self.general_menaion_db.update(self._load_json(stam_common_path))
        # Overlay Royal Doors General Menaion (primary)
        rd_common_path = os.path.abspath(os.path.join(self.base_dir, f"{rd_dir}/text_general_menaion.json"))
        if os.path.exists(rd_common_path):
            self.general_menaion_db.update(self._load_json(rd_common_path))
        
        # Load External Assets (Fixed and Variable Recensions)
        if self.fixed_recension_path and os.path.exists(self.fixed_recension_path):
            self._load_external_assets(self.fixed_recension_path, "Fixed")
        if self.variable_recension_path and os.path.exists(self.variable_recension_path):
            self._load_external_assets(self.variable_recension_path, "Variable")
        elif self.external_assets_dir and os.path.exists(self.external_assets_dir):
            # Legacy single-path fallback
            self._load_external_assets(self.external_assets_dir, "Legacy")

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

        self.dolnytsky_fixed = self._load_json(calendar_file)
        self.dolnytsky_movable = self._load_json("json_db/calendar_movable.json")
        self.katavasia_seasons = self._load_json("json_db/katavasia_seasons.json")
        
        # Validation
        if not self.dolnytsky_fixed:
             print(f"WARNING: Failed to load '{calendar_file}'. Fixed calendar overrides disabled.")
        if not self.dolnytsky_movable:
             print("WARNING: Failed to load 'calendar_movable.json'. Movable calendar overrides disabled.")
        if not self.katavasia_seasons:
             print("WARNING: Failed to load 'katavasia_seasons.json'. Katavasia lookup disabled.")
        
        # Load St. Sergius Unabridged Data (Full Corpus + Tone 1 Refined)
        self.st_sergius_db = {}
        st_serg_full = self._load_json("json_db/st_sergius/text_st_sergius.json")
        if isinstance(st_serg_full, dict):
            self.st_sergius_db.update(st_serg_full)
        st_serg_t1 = self._load_json("json_db/st_sergius/octoechos_tone_1_refined.json")
        if isinstance(st_serg_t1, dict):
            self.st_sergius_db.update(st_serg_t1)

        # Load Multi-Recension Comparisons (English-First Focus)
        self.pure_typikon_db = self._load_json("json_db/propers_comparisons/festal_propers_pure_typikon_database.json") or {}
        self.propers_web_db = self._load_json("json_db/propers_comparisons/festal_propers_database.json") or {}

        # Index Daily Office Translation Drift Mapping
        self.royal_doors_drift_db = {}
        drift_list = self._load_json("json_db/propers_comparisons/royaldoors_daily_drift_mapping.json") or []
        for item in drift_list:
            mm_dd = item.get("mm_dd")
            element = item.get("element")
            if mm_dd and element:
                self.royal_doors_drift_db[(mm_dd, element)] = item.get("pairs", [])

        # Populate dynamic recension attribute databases
        self.sheptytsky_printed_db = {k[:-3]: v for k, v in self.pure_typikon_db.items() if k.endswith("_en")}
        for ss_dir in (
            "Data/Service Books/Recensions/St Sergius/JSON/assets",
            "Data/Service Books/Recensions/St. Sergius/JSON/assets",
        ):
            self._load_recension_book_shards(
                ss_dir,
                combined_db=self.st_sergius_db,
                ordinaries_db=self.st_sergius_ordinaries_db,
                propers_db=self.st_sergius_propers_db,
                recension_key="st_sergius"
            )
        for sh_dir in (
            "Data/Service Books/Recensions/Sheptytsky 2021/JSON/assets",
            "Data/Service Books/Recensions/Sheptytsky/JSON/assets",
        ):
            self._load_recension_book_shards(
                sh_dir,
                combined_db=self.sheptytsky_printed_db,
                ordinaries_db=self.sheptytsky_ordinaries_db,
                propers_db=self.sheptytsky_propers_db,
                recension_key="sheptytsky_2021"
            )
        self.sheptytsky_2021_db = dict(self.sheptytsky_printed_db)
        self.stamford_2014_db = self.stamford_db
        # HD-09: Quarantine _uk Lviv 2010 propers into dedicated lviv_2010_uk bucket;
        # remove cross-wiring of Ukrainian Lviv propers into stamford_printed_db.
        self.lviv_2010_uk_db = {k[:-3]: v for k, v in self.pure_typikon_db.items() if k.endswith("_uk")}
        self.stamford_printed_db = {}
        self.royal_doors_web_db = {k[:-3]: v for k, v in self.propers_web_db.items() if k.endswith("_en")}
        self.stamford_web_2026_db = {k[:-3]: v for k, v in self.propers_web_db.items() if k.endswith("_uk")}

        # Load 5-Shard Unified Atomic Key-Value Liturgical Corpus only when opted in
        # (web/dashboard mode passes load_atomic_corpus=False to cap PeakWorkingSet <= 450 MB).
        self.atomic_corpus_db = {}
        self.atomic_corpus_aliases = {}
        if self.load_atomic_corpus and hasattr(self, "_load_atomic_corpus"):
            self._load_atomic_corpus()
        self.corpus_mode = (
            "FULL_LOCAL_CORPUS"
            if (self.load_atomic_corpus and len(self.atomic_corpus_db) > 0)
            else "STANDALONE_GIT_TRACKED"
        )

        # Define the Daily Cycle (Standard Sequence)
        self.daily_cycle = [
            {"name": "Vespers", "type_key": "vespers_type", "root": "daily_vespers", "file": "json_db/01h_struct_vespers.json"},
            {"name": "Compline", "type_key": "compline_type", "root": "small_compline", "file": "json_db/01f_struct_compline.json"},
            {"name": "Midnight Office", "type_key": "midnight_type", "root": "midnight_daily", "file": "json_db/01g_struct_midnight.json"},
            {"name": "Matins", "type_key": "matins_type", "root": "daily_matins", "file": "json_db/01i_struct_matins.json"},
            {"name": "First Hour", "type_key": "hours_type_1", "root": "structure_standard", "file": "json_db/01a_struct_hour_1.json"},
            {"name": "Third Hour", "type_key": "hours_type_3", "root": "structure_standard", "file": "json_db/01b_struct_hour_3.json"},
            {"name": "Sixth Hour", "type_key": "hours_type_6", "root": "structure_standard", "file": "json_db/01c_struct_hour_6.json"},
            {"name": "Ninth Hour", "type_key": "hours_type_9", "root": "structure_standard", "file": "json_db/01d_struct_hour_9.json"},
            {"name": "Liturgy", "type_key": "liturgy_type", "root": "liturgy_chrysostom", "file": "json_db/01j_struct_liturgy.json"}
        ]
        # ...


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
