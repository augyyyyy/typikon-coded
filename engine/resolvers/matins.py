from collections.abc import Mapping
from engine.core import liturgical_source
from engine.utils.type_utils import parse_rank_integer
"""
Ruthenian Engine - MatinsMixin
Extracted from ruthenian_engine.py during Phase 1 modularization.
"""

import json
import logging
import os
import re
from datetime import date, timedelta

logger = logging.getLogger(__name__)
import copy


class MatinsMixin:

    """Mixin providing matins methods for RuthenianEngine."""


    def resolve_polyeleos_or_kathisma_17(self, context, rubrics=None):
        """
        NEW-1: Determines whether Polyeleos, Kathisma 17, or Kathisma 19 is sung at Matins.
        
        Citation: Dolnytsky Part II §2.1:953 & Part IV §4.1.2:7021:
        - Feasts with Vigil or Polyeleos always sing Polyeleos.
        - On ordinary Sundays:
          * Sept 22 to Dec 19 -> Kathisma 17 (Part II §2.1:953 supersedes Part I §6.2)
          * Jan 14 to Cheesefare Sunday -> Polyeleos (with Psalm 136 added on Prodigal Son, Meatfare, and Cheesefare Sundays)
          * Other Sundays (Great Lent, post-Theophany before Jan 14, Dec 20 - Jan 13, Summer) -> Kathisma 17
        """
        day_of_week = context.get("day_of_week", 0)
        rank = context.get("dolnytsky_rank", "")
        rank_code = context.get("dolnytsky_rank_code") or context.get("fixed_rank_code") or ""
        
        # 1. Feasts always get Polyeleos
        if (
            rank in ("LORD", "THEOTOKOS", "MOG", "VIGIL", "POLYELEOS")
            or rank_code in ("[LORD]", "[MOG]", "[VIGIL]", "[POL]")
            or context.get("is_temple_feast")
        ):
            return {
                "type": "polyeleos",
                "psalms": [134, 135],
                "citation": "Dolnytsky Part II §2.1:953 — Polyeleos for all feasts with Great Matins"
            }
        
        # 2. Sunday logic: date-dependent window
        if day_of_week == 0:
            date_str = str(context.get("date", "") or "")
            if len(date_str) >= 10:
                mm = int(date_str[5:7])
                dd = int(date_str[8:10])
                mmdd = mm * 100 + dd
                
                # Window: Jan 14 (0114) to Cheesefare Sunday (can fall in Feb or March) -> Polyeleos
                pascha_offset = context.get("pascha_offset")
                if 114 <= mmdd <= 331:
                    if pascha_offset is None and mmdd <= 228:
                        return {
                            "type": "polyeleos",
                            "psalms": [134, 135],
                            "citation": "Dolnytsky Part II §2.1:953 — Polyeleos from Jan 14 to Cheesefare"
                        }
                    elif pascha_offset is not None and pascha_offset <= -49:
                        psalms = [134, 135, 136] if pascha_offset in (-63, -56, -49) else [134, 135]
                        return {
                            "type": "polyeleos",
                            "psalms": psalms,
                            "citation": "Dolnytsky Part II §2.1:953 & Part IV §4.1.2:7021 — Polyeleos from Jan 14 to Cheesefare"
                        }
                
                if 922 <= mmdd <= 1219:
                    return {
                        "type": "kathisma_17",
                        "psalm": 118,
                        "citation": "Dolnytsky Part II §2.1:953 — Kathisma 17 from Sep 22 to Dec 19"
                    }
            
            # Default for Sundays outside Polyeleos window
            return {
                "type": "kathisma_17",
                "psalm": 118,
                "citation": "Dolnytsky Part II §2.1:953 — Kathisma 17 default for Sundays"
            }
        
        # 3. Non-Sunday, non-feast: no polyeleos
        return {
            "type": "none",
            "citation": "Dolnytsky Part II §2.2:1022 — No Polyeleos on weekdays without feast"
        }


    def resolve_daily_matins_praises(self, context, rubrics=None):
        """
        NEW-7: For Daily Matins, the Psalms of the Praises are read simply,
        without singing and without the addition to the first two verses.
        
        Citation: Dolnytsky Part 1 Line 204:
        "The Psalms of the Praises, simply, without singing and without the
         addition to the first two verses of the words: 'Let everything that
         hath breath' and 'To Thee belongs'."
        """
        return {
            "type": "daily_praises",
            "mode": "read",  # Not "sung"
            "first_verse_addition": False,  # No "Let everything that hath breath"
            "doxology_type": "small",  # Read, not sung
            "citation": "Dolnytsky Part 1 Line 204 — Daily Matins Praises read simply"
        }


    def resolve_praises_stack(self, context):
        """
        Implements Logic Gate 10: Praises (Lauds) Stack.
        Determines the distribution of stichera at the Praises (Psalms 148-150).
        """
        # Check for overridden distribution first (e.g. from collisions)
        overridden_dist = context.get("variables", {}).get("praises_distribution")
        if overridden_dist:
            praises_logic = dict(overridden_dist)
            while praises_logic and "inherits" in praises_logic:
                target_id = praises_logic["inherits"]
                cases = self.general_cases.get("logic_definitions", {})
                target_case = None
                for c_k, c_v in cases.items():
                    if isinstance(c_v, Mapping) and (c_v.get("id") == target_id or c_k == target_id):
                        target_case = c_v
                        break
                if target_case:
                    praises_logic = target_case.get("variables", {}).get("praises_distribution", {})
                else:
                    break
            
            # Check for Logic Switch
            if "logic_switch" in praises_logic:
                s_count = len(context.get("saints", []))
                is_apodosis = context.get("period") == "apodosis" or (context.get("is_afterfeast") and context.get("period") == "apodosis")
                if is_apodosis and "6_mixed" in praises_logic["logic_switch"]:
                    switch_key = "6_mixed"
                elif not is_apodosis and "4_saint" in praises_logic["logic_switch"]:
                    switch_key = "4_saint"
                else:
                    switch_key = "1_saint"
                    if s_count >= 2: switch_key = "2_saints"
                sub_rule = praises_logic["logic_switch"].get(switch_key, {})
                res = {
                    "total_count": sub_rule.get("total_count", praises_logic.get("total_count")),
                    "distribution": sub_rule.get("distribution", []),
                    "glory": praises_logic.get("glory"),
                    "both_now": praises_logic.get("both_now"),
                    "case_id": "overridden_collision"
                }
                if praises_logic.get("glory_both_now") is not None:
                    res["glory_both_now"] = praises_logic.get("glory_both_now")
                if praises_logic.get("extra_samohlasen_note") is not None:
                    res["extra_samohlasen_note"] = praises_logic.get("extra_samohlasen_note")
                return res

            res = {
                "total_count": praises_logic.get("total_count", 8),
                "distribution": praises_logic.get("distribution", []),
                "glory": praises_logic.get("glory"),
                "both_now": praises_logic.get("both_now"),
                "case_id": "overridden_collision"
            }
            if praises_logic.get("glory_both_now") is not None:
                res["glory_both_now"] = praises_logic.get("glory_both_now")
            if praises_logic.get("extra_samohlasen_note") is not None:
                res["extra_samohlasen_note"] = praises_logic.get("extra_samohlasen_note")
            return res

        # Logic Gate 10 depends on the general case
        case_def = self.resolve_general_case(context)
        if not case_def:
             return {"error": "No matching general case", "distribution": []}
             
        praises_logic = case_def.get("variables", {}).get("praises_distribution")
        
        while praises_logic and "inherits" in praises_logic:
            target_id = praises_logic["inherits"]
            cases = self.general_cases.get("logic_definitions", {})
            target_case = None
            for c_k, c_v in cases.items():
                if isinstance(c_v, Mapping) and (c_v.get("id") == target_id or c_k == target_id):
                    target_case = c_v
                    break
            if target_case:
                praises_logic = target_case.get("variables", {}).get("praises_distribution", {})
            else:
                break
        
        # If no praises logic is defined for this case (e.g. daily/Lenten cases might behave differently)
        # Default behavior: No praises stichera on simple weekdays (unless festival or §2.2 Note 3)
        if not praises_logic:
             has_note3_praises = (
                 context.get("day_of_week") != 0
                 and (
                     context.get("has_praises_stichera_small_doxology")
                     or any(isinstance(s, Mapping) and s.get("has_praises_stichera_small_doxology") for s in context.get("saints", []))
                 )
             )
             if has_note3_praises:
                 return {
                     "total_count": 4,
                     "distribution": [{"source": "menaion", "type": "saint", "qty": 4}],
                     "glory": "saint_doxastikon",
                     "both_now": "theotokion",
                     "doxology_type": "small_doxology",
                     "case_id": "note_3_praises_small_doxology"
                 }
             return {"total_count": 0, "distribution": [], "note": "No praises defined for this case"}

        # Check for Logic Switch
        if "logic_switch" in praises_logic:
            s_count = len(context.get("saints", []))
            is_apodosis = context.get("period") == "apodosis" or (context.get("is_afterfeast") and context.get("period") == "apodosis")
            if is_apodosis and "6_mixed" in praises_logic["logic_switch"]:
                switch_key = "6_mixed"
            elif not is_apodosis and "4_saint" in praises_logic["logic_switch"]:
                switch_key = "4_saint"
            else:
                switch_key = "1_saint"
                if s_count >= 2: switch_key = "2_saints"
            
            sub_rule = praises_logic["logic_switch"].get(switch_key, {})
            res = {
                "total_count": sub_rule.get("total_count", praises_logic.get("total_count")),
                "distribution": sub_rule.get("distribution", []),
                "glory": praises_logic.get("glory"),
                "both_now": praises_logic.get("both_now"),
                "case_id": case_def.get("id")
            }
            if praises_logic.get("glory_both_now") is not None:
                res["glory_both_now"] = praises_logic.get("glory_both_now")
            if praises_logic.get("extra_samohlasen_note") is not None:
                res["extra_samohlasen_note"] = praises_logic.get("extra_samohlasen_note")
            return res

        res = {
            "total_count": praises_logic.get("total_count", 8),
            "distribution": praises_logic.get("distribution", []),
            "glory": praises_logic.get("glory"),
            "both_now": praises_logic.get("both_now"),
            "case_id": case_def.get("id")
        }
        if praises_logic.get("glory_both_now") is not None:
            res["glory_both_now"] = praises_logic.get("glory_both_now")
        if praises_logic.get("extra_samohlasen_note") is not None:
            res["extra_samohlasen_note"] = praises_logic.get("extra_samohlasen_note")
        return res



    # =========================================================================
    # SPRINT 1: CORE SUNDAY/FEAST LOGIC RESOLVERS
    # =========================================================================


    def resolve_gospel_sticheron_placement(self, context, rubrics=None):
        """
        Gap 1.1: Gospel Sticheron Displacement.
        Citation: Dolnytsky Part II Lines 357, 389, 449, 521.
        
        On Sundays with the Eothinon cycle, the Gospel Sticheron is displaced
        AFTER the dismissal of Matins ONLY when the Praises Glory slot is occupied
        by a Feast/Forefeast/Afterfeast/Temple/Triodion/Fathers Doxastikon.
        Per Dolnytsky §2.4:1159 and §2.6:1246, on ordinary Polyeleos and Vigil Saint
        Sundays (CASE_04 / CASE_06), the Saint's 4 Praises stichera include his
        Doxastikon, and Glory at the Praises is the appointed Gospel Sticheron.
        """
        is_sunday = context.get("day_of_week") == 0 or context.get("is_sunday_vigil")
        period = context.get("period", "normal")
        rank = self._get_rank_id(context)
        season_id = str(context.get("season_id") or context.get("season") or "").lower()
        praises_stack = self.resolve_praises_stack(context)
        praises_glory = praises_stack.get("glory") if isinstance(praises_stack, Mapping) else None
        is_fathers_sunday = any(
            w in str(context.get("title") or context.get("dolnytsky_commemoration") or "").lower()
            for w in ("fathers", "forefathers", "ancestors")
        )
        has_praises_doxastikon_displacement = False if praises_glory == "eothinon_gospel_sticheron" else (
            (praises_glory is not None and praises_glory != "eothinon_gospel_sticheron")
            or context.get("feast_level") == "theotokos"
            or rank == "rank_vigil_theotokos"
            or context.get("is_forefeast")
            or context.get("is_afterfeast")
            or context.get("is_apodosis")
            or context.get("is_temple_feast")
            or is_fathers_sunday
            or period in ("forefeast", "afterfeast", "apodosis", "triodion", "lent", "great_lent")
            or season_id in ("triodion", "pentecostarion", "great_lent", "holy_week")
        )
        
        # Sunday Eothinon cycle: displaced after dismissal only when Praises Glory is occupied
        if is_sunday and period not in ("feast",) and rank not in ("rank_vigil_lord",) and has_praises_doxastikon_displacement:
            gospel_data = self.resolve_matins_gospel(context)
            if not gospel_data:
                return {
                    "type": "none",
                    "note": "No displaced Gospel Sticheron for this day"
                }
            eothinon_num = gospel_data.get("eothinon_number") or context.get("eothinon_number") or context.get("eothinon") or 1
            
            return {
                "type": "sequence",
                "rubric": {
                    "source_ref": "Dolnytsky II:357",
                    "note": "After the dismissal: Glory, Gospel Sticheron; Both now, 'Most Blessed art Thou'"
                },
                "components": [
                    {
                        "type": "stichera_group",
                        "stichera": [
                            {
                                "position": "glory",
                                "ref_key": f"eothinon.eothinon_{eothinon_num}_stichera",
                                "tone": self._get_eothinon_tone(eothinon_num)
                            },
                            {
                                "position": "both_now",
                                "ref_key": "horologion.most_blessed_art_thou"
                            }
                        ]
                    }
                ]
            }
        
        # Great Feasts of the Lord: Gospel Sticheron stays in Praises
        # Handled by resolve_eothinon_doxastikon in Gate 10.
        
        # Non-Sunday / no Gospel Sticheron displacement
        return {
            "type": "none",
            "note": "No displaced Gospel Sticheron for this day"
        }


    def resolve_sidalen_content(self, context):
        """
        Implements the '4 Points' of Sidalen Logic (Dolnytsky).
        Returns the specific content for the Sidalen slots, handling Stacking.
        
        Points:
          I:   After Kathisma 1
          II:  After Kathisma 2
          III: After Polyeleos / Kathisma 19 (Hypakoe / Third Sidalen)
        
        Note: Point IV (After Ode 3) handles the 'Kontakion Shift' and is in resolve_canon_interludes.
        """
        day = context.get("day_of_week", 0)
        rank = self.calculate_rank(context)
        is_sunday = (day == 0)
        
        # Check for Great Feast Supremacy (Scenario 2: rank == 1 or paradigm starts with p_feast)
        paradigm = context.get("paradigm")
        if not paradigm:
            try:
                paradigm = self.identify_paradigm(context)
            except Exception as exc:
                self._handle_resolver_exception("identify_paradigm.matins_sidalen", exc)
                paradigm = "p1_sunday_resurrection"
        
        is_feast = (rank == 1 or paradigm in ["p_feast_lord", "p_feast_theotokos"])
        if is_feast:
             sidalen_1 = ["feast_sidalen_1", {"type": "glory_both_now", "content": "feast_sidalen_1_theotokion"}]
             sidalen_2 = ["feast_sidalen_2", {"type": "glory_both_now", "content": "feast_sidalen_2_theotokion"}]
             sidalen_3 = ["magnification_feast", "feast_sidalen_3", {"type": "glory_both_now", "content": "feast_sidalen_3_theotokion"}]
             return {
                 "sidalen_1": sidalen_1,
                 "sidalen_2": sidalen_2,
                 "sidalen_3": sidalen_3
             }

        # 1. Base Octoechos (Resurrectional)
        sidalen_1 = ["octoechos_sidalen_1", "octoechos_sidalen_1_glory", "octoechos_sidalen_1_theotokion"]
        sidalen_2 = ["octoechos_sidalen_2", "octoechos_sidalen_2_glory", "octoechos_sidalen_2_theotokion"]
        sidalen_3 = [] # Empty by default on weekdays (Kath XIX only)
        
        if is_sunday:
            # Point III is Hypakoe
            sidalen_3 = ["hypakoe_resurrectional"]
            
        # 2. Saint Overrides (Polyeleos+)
        saints = context.get("saints", [])
        has_polyeleos = any(parse_rank_integer(s.get("rank", 5)) <= 3 for s in saints)
        
        if has_polyeleos:
            # Polyeleos Logic (Rank 3+) ... (Existing logic)
            if is_sunday:
                # ... (Double Stack) ...
                sidalen_3 = [
                    "hypakoe_resurrectional",
                    "saint_sidalen_1", "saint_sidalen_2",
                    {"type": "glory", "content": "saint_sidalen_polyeleos"},
                    {"type": "both_now", "content": "saint_theotokion"}
                ]
            else:
                # ... (Saint Supremacy) ...
                sidalen_1 = ["saint_sidalen_1", {"type": "glory", "content": "saint_sidalen_1"}, {"type": "both_now", "content": "saint_theotokion_1"}]
                sidalen_2 = ["saint_sidalen_2", {"type": "glory", "content": "saint_sidalen_2"}, {"type": "both_now", "content": "saint_theotokion_2"}]
                sidalen_3 = ["magnification", "saint_sidalen_polyeleos", {"type": "glory_both_now", "content": "saint_theotokion_polyeleos"}]
                
        # 3. Lenten Weekday Logic (The 3rd Kathisma Rule)
        # ref: Dolnytsky_Typikon_Master.md:4.1.9.1.6
        # "The Sessional Hymns sung after the 1st Kathisma are of the Octoechos...
        #  The Sessional Hymns sung after the 2nd and 3rd Kathismata are of the Triodion."
        
        elif context.get("season") == "lent" and day in [1,2,3,4,5]:
             # Lenten Sidalen Logic
             # Slot 1: Penitential (Octoechos)
             sidalen_1 = ["octoechos_sidalen_penitential_1"]
             
             # Slot 2 & 3: Triodion
             sidalen_2 = ["triodion_sidalen_2"]
             sidalen_3 = ["triodion_sidalen_3"] 
             
             # The Saint's Sidalen is displaced to Ode 3 (See resolve_canon_interludes).

        return {
            "sidalen_1": sidalen_1,
            "sidalen_2": sidalen_2,
            "sidalen_3": sidalen_3
        }


    def resolve_matins_kathisma(self, context):
        """
        Determines the Matins Kathisma readings based on Day of Week and Season
        according to the 4 canonical Psalter schedules in 02h_logic_psalter.json.
        """
        day = context.get("day_of_week", 0)
        pascha_offset = context.get("pascha_offset")
        
        # 1. Pascha / Bright Week suppression
        if context.get("season") in ("bright_week", "pascha") or context.get("season_id") == "pascha" or (pascha_offset is not None and 0 <= pascha_offset <= 6):
            return []
            
        # 2. Determine schedule
        is_lent = (
            context.get("season") in ("great_lent", "lent") or
            context.get("season_id") in ("great_lent", "lent") or
            context.get("period") in ("triodion", "lent", "great_lent") or
            (pascha_offset is not None and -48 <= pascha_offset <= -8)
        )
        
        schedule_key = "summer"
        if is_lent:
            schedule_key = "lent"
        else:
            date_val = context.get("date")
            mmdd = ""
            if hasattr(date_val, "strftime"):
                mmdd = date_val.strftime("%m%d")
            elif isinstance(date_val, str) and len(date_val) >= 10:
                parts = date_val.split("-")
                if len(parts) == 3:
                    mmdd = f"{parts[1]}{parts[2]}"
                    
            if mmdd:
                if "0922" <= mmdd <= "1219":
                    schedule_key = "winter"
                elif "0115" <= mmdd:
                    if pascha_offset is not None and pascha_offset <= -8:
                        schedule_key = "winter"

        # 3. Load from 02h_logic_psalter.json
        psalter_db = getattr(self, "_psalter_db", None)
        if psalter_db is None:
            try:
                base_dir = getattr(self, "base_dir", ".")
                psalter_path = os.path.join(base_dir, "json_db", "02h_logic_psalter.json")
                if not os.path.exists(psalter_path):
                    parent_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
                    psalter_path = os.path.join(parent_dir, "json_db", "02h_logic_psalter.json")
                if os.path.exists(psalter_path):
                    with open(psalter_path, "r", encoding="utf-8") as f:
                        psalter_db = json.load(f)
                    self._psalter_db = psalter_db
            except (OSError, json.JSONDecodeError) as exc:
                self._record_runtime_error("resolve_matins_kathisma.psalter_db", exc)

        if psalter_db and "schedules" in psalter_db and schedule_key in psalter_db["schedules"]:
            nums = list(psalter_db["schedules"][schedule_key].get("matins", {}).get(str(day), []))
            has_poly = bool(context.get("has_polyeleos") or context.get("variables", {}).get("has_polyeleos"))
            if day == 0 and has_poly and 17 in nums:
                nums = [n for n in nums if n != 17]
            # On Afterfeasts / Apodoses or Great Doxology / Polyeleos on weekdays, exactly 2 Kathismata are sung (Dolnytsky §2.14:1547, §2.20:1759)
            is_after_or_apodosis = bool(
                context.get("is_afterfeast") or
                context.get("is_apodosis") or
                context.get("period") in ("afterfeast", "apodosis") or
                context.get("triodion_period") in ("afterfeast", "apodosis") or
                context.get("dolnytsky_rank") in ("afterfeast", "apodosis")
            )
            is_great_matins = (
                context.get("matins_type") == "great_matins" or
                context.get("doxology_type") == "great_doxology" or
                context.get("rank") in (1, 2, 3) or
                "GT DOX" in str(context.get("dolnytsky_rank_code", "")) or
                "POL" in str(context.get("dolnytsky_rank_code", ""))
            )
            if 1 <= day <= 5 and (is_after_or_apodosis or is_great_matins) and len(nums) > 2:
                nums = nums[:2]
            return [f"kathisma_{n}" for n in nums]

        # Canonical Summer fallback
        summer_fallback = {
            0: ["kathisma_2", "kathisma_3"],
            1: ["kathisma_4", "kathisma_5"],
            2: ["kathisma_7", "kathisma_8"],
            3: ["kathisma_10", "kathisma_11"],
            4: ["kathisma_13", "kathisma_14"],
            5: ["kathisma_19", "kathisma_20"],
            6: ["kathisma_16", "kathisma_17"]
        }
        return summer_fallback.get(day, ["kathisma_2", "kathisma_3"])


    def resolve_god_is_the_lord_troparia(self, context):
        """
        Determines the Sequence and Tone of Troparia at 'God is the Lord' (Matins).
        Implements Logic Gate 2 (Dolnytsky Part I Lines 147-154).
        Returns: {
            "tone": <int>, 
            "sequence": [ {slot:1, content:XX, count:Y}, ... ]
        }
        """
        rules = self.god_is_lord_logic.get("troparia_rules", {}).get("conditions", [])
        
        # Pre-calculate boolean flags for readability
        is_sunday = context.get("day_of_week") == 0 or context.get("is_sunday_vigil")
        rank = self.calculate_rank(context)
        
        pascha_offset = context.get("pascha_offset")
        is_fore_after = bool(
            context.get("is_fore_or_afterfeast") or
            context.get("is_afterfeast") or
            context.get("triodion_period") in ["forefeast", "afterfeast", "apodosis"] or
            context.get("dolnytsky_rank") in ["forefeast", "afterfeast", "apodosis"] or
            (pascha_offset is not None and 60 <= pascha_offset <= 67)
        )
        d_title = context.get("dolnytsky_title", "").lower()
        d_commem = context.get("dolnytsky_commemoration", "").lower()
        if any(x in d_title or x in d_commem for x in ["forefeast", "afterfeast", "apodosis"]):
            is_fore_after = True

        is_feast_lord = (context.get("feast_level") == "lord" or rank == 1) and not is_fore_after
        is_feast_theotokos = (context.get("feast_level") == "theotokos") and not is_fore_after
        pass
        
        # Lenten Alleluia Check (Dolnytsky_Typikon_Master.md:4.1.9.1.4)
        # Applied if: Lenten Period + Weekday + Not a Feast/Polyeleos
        # Lenten Alleluia Check (Dolnytsky_Typikon_Master.md:4.1.9.1.4)
        # Applied if: Lenten Period + Weekday + Not a Feast/Polyeleos
        is_lenten_weekday = (context.get("season") == "lent" and not is_sunday and rank > 3)
        
        # FIX: Cheesefare Wed/Fri are also Aliturgical/Alleluia Days (Dolnytsky)
        if context.get("triodion_period") == "cheesefare" and context.get("day_of_week") in [3, 5]:
             is_lenten_weekday = True

        if is_lenten_weekday:
             # Alleluia Logic
             return {
                 "tone": context.get("tone_of_week", 1),
                 "sequence": [
                     {"type": "trinity_hymns", "tone": context.get("tone_of_week", 1)}
                 ],
                 "rule_id": "lenten_alleluia_override",
                 "gradual_type": "alleluia" # Signal to renderer to print Alleluia instead of God is the Lord
             }
        
        # Saints info handling
        saints = context.get("saints", [])
        actual_saints = [
            s for s in saints
            if not any(w in s.get("name", "").lower() for w in ["forefeast", "afterfeast", "prefeast", "postfeast", "apodosis", "meeting", "encounter", "leave-taking"])
        ]
        saint_count = len(actual_saints)
        has_saint_polyeleos = any(parse_rank_integer(s.get("rank", 5)) <= 3 for s in actual_saints)
        
        selected_rule = None
        
        # Scenario Matching Logic
        if is_feast_lord or is_feast_theotokos:
            selected_rule_id = "feast_lord_theotokos"
        elif is_sunday:
            if is_fore_after:
                if saint_count >= 1:
                    selected_rule_id = "sunday_with_feast_and_saint"
                else:
                    selected_rule_id = "sunday_with_feast"
            else:
                if saint_count == 0:
                    selected_rule_id = "sunday_resurrection_only"
                elif saint_count == 1:
                    selected_rule_id = "sunday_with_saint"
                else:
                    selected_rule_id = "sunday_with_two_saints"
        else: # Weekday
            is_apodosis = bool(
                context.get("is_apodosis") or
                context.get("period") == "apodosis" or
                context.get("triodion_period") == "apodosis" or
                context.get("dolnytsky_rank") == "apodosis" or
                "apodosis" in d_title or "leave-taking" in d_title
            )
            if is_apodosis:
                if saint_count >= 2 and not context.get("suppress_menaion_saint"):
                    selected_rule_id = "weekday_feast_and_two_saints"
                elif saint_count == 1 and not context.get("suppress_menaion_saint"):
                    selected_rule_id = "weekday_feast_and_saint"
                elif has_saint_polyeleos or any(parse_rank_integer(s.get("rank", 5)) <= 3 for s in actual_saints):
                    selected_rule_id = "weekday_feast_and_saint"
                else:
                    selected_rule_id = "feast_lord_theotokos"
            elif is_fore_after:
                if saint_count == 1:
                    selected_rule_id = "weekday_feast_and_saint"
                elif saint_count >= 2:
                    selected_rule_id = "weekday_feast_and_two_saints"
                else:
                    selected_rule_id = "feast_lord_theotokos"
            else:
                if saint_count >= 2 and not has_saint_polyeleos:
                    selected_rule_id = "weekday_two_non_polyeleos_saints"
                else:
                    selected_rule_id = "weekday_saint"

        # Find the rule definition
        for r in rules:
            if r["id"] == selected_rule_id:
                selected_rule = r
                break
        
        if not selected_rule:
             return {"tone": context.get("tone_of_week", 1), "sequence": []}

        # Resolve Dynamic Tone
        master_tone_ref = selected_rule.get("master_tone")
        resolved_tone = 1 # Default
        
        if master_tone_ref == "tone_of_week":
             resolved_tone = context.get("tone_of_week", 1)
        elif master_tone_ref == "tone_of_feast":
             resolved_tone = context.get("tone_of_feast", 1)
        elif master_tone_ref == "tone_of_saint":
             if actual_saints:
                 resolved_tone = actual_saints[0].get("troparion_tone") or actual_saints[0].get("tone") or context.get("tone_of_week") or context.get("tone") or 1
        elif master_tone_ref == "tone_of_first_saint":
             if actual_saints:
                 resolved_tone = actual_saints[0].get("troparion_tone") or actual_saints[0].get("tone") or context.get("tone_of_week") or context.get("tone") or 1
        
        return {
            "tone": resolved_tone,
            "sequence": selected_rule["sequence"],
            "rule_id": selected_rule_id
        }


    def resolve_matins_stacking(self, context, slot_id="sidalen_1"):
        """
        Determines if we Stack (Sunday+Saint) or Replace (Saint only).
        Returns a list of keys to fetch.
        """
        rules = self.matins_logic.get("hymn_stacking", {}).get(slot_id, [])
        rank = self.calculate_rank(context)
        day = context["day_of_week"]
        
        # Mapping for condition strings to variables
        # Simple eval-like check for now
        
        for rule in rules:
            cond = rule.get("condition", "")
            if cond == "default": continue 
            
            match = True
            if "day_of_week == 0" in cond and day != 0: match = False
            if "day_of_week != 0" in cond and day == 0: match = False
            if "rank >= 3" in cond and rank > 3: match = False # rank is 1=High, 5=Low
            
            if match:
                action = rule.get("action")
                if action == "stack":
                    return rule.get("components", [])
                elif action == "replace":
                    return [rule.get("target")]
                    
        return ["octoechos_sidalen_1"] # Default


    def resolve_ode_9_logic(self, context, rubrics):
        """
        Determines if Magnificat is sung or replaced (M-C1).
        """
        # Default
        result = {"action": "magnificat", "components": []}
        
        # Check Feasts (Rank 1)
        rank = self.calculate_rank(context)
        
        # Parse date if month/day missing
        month = context.get("month")
        day = context.get("day")
        if month is None and "date" in context:
            try:
                # date "YYYY-MM-DD"
                parts = context["date"].split("-")
                month = int(parts[1])
                day = int(parts[2])
            except (ValueError, IndexError, TypeError, AttributeError) as exc:
                logger.debug("Skipping date parse in resolve_ode_9_logic for %r: %s", context.get("date"), exc)
                
        # Or specific dates (Transfiguration 08-06, Nativity 12-25)
        if month == 8 and day == 6:
            result["action"] = "replace_magnificat"
            result["components"].append("transfiguration_megalynarion")
        elif month == 12 and day == 25:
             result["suppress_magnificat"] = True
            
        return result


    def resolve_matins_structure_order(self, context, rubrics=None):
        """
        Determines the high-level order of sections (M-MC3 & S02).
        """
        order = []
        # S02: Royal Office Suppression (If Vigil -> Skip Royal Psalms)
        if not context.get("is_vigil"):
             order.append("royal_office")
             
        order.append("hexapsalmos")
        order.append("god_is_the_lord")
        order.append("kathismata")
        order.append("polyeleos")
        
        rank = parse_rank_integer(context.get("rank", self.calculate_rank(context)))
        day = context.get("day_of_week", 0) # Default Sunday
        
        if day == 0: # Sunday
            order.append("gospel_rite")
            order.append("canon_block")
        else:
            if rank >= 3: # Polyeleos Feast
                 order.append("canon_block")
                 
        return order


    def resolve_post_doxology_event(self, context, rubrics=None):
        if not rubrics: rubrics = {}
        # 1. Check Logic File Variables
        action_spec = rubrics.get("variables", {}).get("matins_post_doxology_action")
        if action_spec:
            if isinstance(action_spec, Mapping) and action_spec.get("type") == "inject_component":
                return {
                    "type": "component_ref",
                    "ref_key": f"components.{action_spec.get('component_id')}"
                }
            elif isinstance(action_spec, str):
                 # Simple ref
                 return {"type": "fixed_ref", "ref_key": action_spec}

        # 2. Check Context/Rules (e.g. Veneration of Cross Sunday)
        if context.get("title") == "Sunday of the Veneration of the Cross":
             return { "type": "component_ref", "ref_key": "components.procession_cross_veneration" }
             
        return None

    # MILLENNIUM: DIVINE LITURGY LOGIC (Phase 2B)


    def resolve_god_is_the_lord(self, context, rubrics):
        # S03: Lenten Alleluia
        if context.get("is_lent") and context.get("day_of_week") in [1,2,3,4,5]:
            return {"type": "alleluia", "components": ["trinity_hymns"]}
        return {"type": "god_is_the_lord", "components": ["trop_resurrection", "trop_saint"]}


    def resolve_nocturn_content(self, context, rubrics):
        # S05: Sunday Nocturns
        if context.get("day_of_week") == 0:
            return {"type": "canon_trinity"}
        return {"type": "psalm_118"}


    def resolve_matins_kathisma_schedule(self, context, rubrics):
        # S06: Saturday Amomos
        if context.get("day_of_week") == 6:
            return {"kathisma_17": {"refrains": "blessed_art_thou"}}
        return {"kathisma_2": {}, "kathisma_3": {}}


    def resolve_doxology_mode(self, context, rubrics):
        # S08: Doxology Toggle
        # FIX Issue #1: Check lookahead variable first (set by _apply_lookahead)
        # Citation: Dolnytsky_Typikon_Master.md:2.2.2
        doxology_override = rubrics.get("variables", {}).get("doxology_type")
        if doxology_override == "great_doxology":
            return {"mode": "sung"}
        
        # Also check is_sunday_vigil / is_sunday directly
        # Citation: Dolnytsky_Typikon_Master.md:2.2.2
        if context.get("is_sunday_vigil") or context.get("is_sunday"):
            return {"mode": "sung"}

        rank = parse_rank_integer(context.get("rank", self.calculate_rank(context)))
        if rank <= 3:
            return {"mode": "sung"}
        return {"mode": "read"}


    def resolve_matins_both_now_theotokion(self, context, rubrics):
        # H13: Steadfast Protectress Override
        if context.get("is_afterfeast"):
             return {"type": "kontakion", "ref_key": "horologion.kontakion_afterfeast"}
        return {"type": "fixed_ref", "ref_key": "horologion.steadfast_protectress"}


    def resolve_exaposteilarion(self, context, rubrics):
        """
        Specialized/historical resolver for Eothinon Connection.
        Note the spelling ('ei'), distinct from 'resolve_exapostilarion'.
        Used in test_advanced_logic_suite.py.
        """
        # C12: Eothinon Connection
        eothinon = context.get("eothinon_number")
        if eothinon:
            return {"type": "fixed_ref", "ref_key": f"horologion.eothinon_{eothinon:02d}"}
        return {}



    def resolve_matins_praises_ratio(self, context, rubrics):
        # I.12: Praises Ratio
        # Sunday: 4 Res + 4 Saint
        if context.get("day_of_week") == 0:
             return {"resurrection": 4, "saint": 4}
        return {"default": 6}

    # PHASE 4: CANTOR SIGNAL LAYER


    def resolve_graduals(self, context):
        """
        Implements Logic Gate 5: Graduals (Hypakoe vs Anabathmoi).
        Determines the Anabathmoi (Stepenna) and Hypakoe placement.
        Ref: Dolnytsky Part I.
        """
        degree = "anabathmoi_tone_week" # Default: Tone of the Week
        
        paradigm = self.identify_paradigm(context)
        rank = self.calculate_rank(context)
        
        # 1. Great Feasts of Lord (Rank 1): "From my youth" (First Antiphon of Tone 4)
        if paradigm == "p_feast_lord":
            return {
                "anabathmoi": "antiphon_1_tone_4",
                "hypakoe_slot": "ode_3" # Festal Hypakoe moves to Ode 3 often
            }
            
        # 2. Sunday (Rank 2+)
        if paradigm == "p1_sunday_resurrection":
            # Anabathmoi of the Tone
            # Hypakoe is inserted after Anabathmoi (before Prokeimenon)
            return {
                "anabathmoi": f"anabathmoi_tone_{context.get('tone', 1)}",
                "hypakoe_slot": "after_anabathmoi"
            }
            
        # 3. Polyeleos Saint (Weekday)
        if rank <= 3:
             # Often "From my youth" (Tone 4) is used for Polyeleos Saints on weekdays too?
             # Dolnytsky: "If Polyeleos... Anabathmoi Tone 4, Antiphon 1."
             return {
                 "anabathmoi": "antiphon_1_tone_4",
                 "hypakoe_slot": None 
             }
             
        # Simple Weekday
        return {
            "anabathmoi": None, # No Anabathmoi on simple weekdays
            "hypakoe_slot": None
        }


    def check_polyeleos(self, context):
        """
        Gate 4: Polyeleos Switch
        Determines if Polyeleos (Psalm 134/135) should be sung.
        
        Returns: Boolean
        
        Logic (Dolnytsky Part II §2.1:953):
        - True on Sundays from Jan 14 to Cheesefare Sunday
        - True on Major Feasts ([LORD], [MOG], [VIGIL], [POL]) and Temple Feasts
        - False on [GT DOX] and below on weekdays
        """
        rank = parse_rank_integer(context.get('rank', 5))
        d_code = context.get("dolnytsky_rank_code") or context.get("fixed_rank_code") or ""
        d_rank = context.get("dolnytsky_rank") or ""
        if d_code or d_rank:
            if (
                d_code in ("[LORD]", "[MOG]", "[VIGIL]", "[POL]")
                or d_rank in ("LORD", "THEOTOKOS", "MOG", "VIGIL", "POLYELEOS")
                or context.get("is_temple_feast")
            ):
                return True
        else:
            if rank <= 3:
                return True
        
        # Check if Sunday
        if context.get('day_of_week') == 0:  # Sunday
            date_str = str(context.get("date", "") or "")
            if len(date_str) >= 10:
                return self.resolve_polyeleos_or_kathisma_17(context).get("type") == "polyeleos"
            # Legacy synthetic test context without date string
            season = context.get('season_id', '')
            pascha_offset = context.get('pascha_offset', 0)
            if season == 'octoechos':
                if pascha_offset < -48:
                    return True
                elif pascha_offset > 50:
                    return True
            if pascha_offset >= -48 and pascha_offset < 0:
                return rank <= 3
        
        return False


    def resolve_polyeleos(self, context):
        """
        Gate 4: Resolves Polyeleos content.
        
        Returns: dict with Polyeleos structure
        """
        if not self.check_polyeleos(context):
            # Use 17th Kathisma instead
            return {
                "type": "kathisma_17",
                "polyeleos": False,
                "psalm": "kathisma_17"
            }
        
        return {
            "type": "polyeleos",
            "polyeleos": True,
            "psalms": [134, 135],
            "magnification": self._get_magnification(context),
            "sessional": "polyeleos_sessional"
        }


    def _get_magnification(self, context):
        """Helper for Polyeleos magnification text."""
        rank = parse_rank_integer(context.get('rank', 5))
        if rank == 1:  # Great Feast of Lord
            return f"magnification_feast_{context.get('feast_id', 'generic')}"
        elif rank == 2:  # Theotokos Feast
            return "magnification_theotokos"
        else:
            return "magnification_saint"


    def resolve_gospel(self, context):
        """
        Gate 3b: Gospel Selection - Eothinon Cycle
        
        Returns correct Gospel reading:
        - Sunday: 11 Eothinon Gospels (resurrection narratives)
        - Great Feast: Feast-specific Gospel
        - Weekday: Sequential Matthew reading or saint's Gospel
        
        Citation: Dolnytsky Part I Line 157
        """
        day_of_week = context.get('day_of_week', 0)
        rank = parse_rank_integer(context.get('rank', 5))
        eothinon = context.get('eothinon', 1)
        
        # Great Feast overrides
        if rank == 1:
            feast_id = context.get('feast_id', '')
            return {
                "type": "festal_gospel",
                "feast_id": feast_id,
                "gospel_id": f"gospel_{feast_id}",
                "pericope": self._get_festal_gospel_pericope(feast_id)
            }
        
        # Sunday - Eothinon Gospel (11 resurrection narratives)
        if day_of_week == 0:
            # Map Eothinon to Gospel pericopes
            eothinon_gospels = {
                1: {"book": "Matthew", "chapter": 28, "verses": "16-20", "section": 116},
                2: {"book": "Mark", "chapter": 16, "verses": "1-8", "section": 70},
                3: {"book": "Mark", "chapter": 16, "verses": "9-20", "section": 71},
                4: {"book": "Luke", "chapter": 24, "verses": "1-12", "section": 112},
                5: {"book": "Luke", "chapter": 24, "verses": "12-35", "section": 113},
                6: {"book": "Luke", "chapter": 24, "verses": "36-53", "section": 114},
                7: {"book": "John", "chapter": 20, "verses": "1-10", "section": 63},
                8: {"book": "John", "chapter": 20, "verses": "11-18", "section": 64},
                9: {"book": "John", "chapter": 20, "verses": "19-31", "section": 65},
                10: {"book": "John", "chapter": 21, "verses": "1-14", "section": 66},
                11: {"book": "John", "chapter": 21, "verses": "15-25", "section": 67}
            }
            
            gospel_data = eothinon_gospels.get(eothinon, eothinon_gospels[1])
            
            return {
                "type": "eothinon_gospel",
                "eothinon": eothinon,
                "book": gospel_data["book"],
                "chapter": gospel_data["chapter"],
                "verses": gospel_data["verses"],
                "section": gospel_data["section"],
                "gospel_id": f"gospel_eothinon_{eothinon}"
            }
        
        # Weekday or Saint - Check if saint has own Gospel
        saint_gospel = context.get('saint_gospel')
        if saint_gospel:
            return {
                "type": "saint_gospel",
                "gospel_id": saint_gospel,
                "saint_id": context.get('saint_id', '')
            }
        
        # Default: Sequential Matthew reading (not implemented yet)
        return {
            "type": "sequential_gospel",
            "gospel_id": "gospel_sequential_matthew",
            "note": "Sequential reading from Matthew"
        }


    def resolve_post_ode9_hymn(self, context):
        """
        Gate: Post-Ode 9 Hymn Selection
        
        Determines which hymn comes after Ode 9 Katavasia, before Small Litany:
        - Non-Sunday: "It is truly meet" (Достойно є)
        - Sunday: "Holy is the Lord our God" (3x) (Свят Господь Бог наш)
        
        Citation: Dolnytsky Part I Line 176:
        "After the Katavasia of the 9th Ode, according to the Slavonic Typikon, 
        'It is truly meet' is taken, if it is not Sunday. If it is Sunday, 
        'It is truly meet' is not taken, but then...we sing...the troparion 
        'Holy is the Lord our God' (3)."
        """
        day_of_week = context.get('day_of_week', 0)
        rank = parse_rank_integer(context.get('rank', 5))
        season = context.get('season_id', '')
        
        # Special: Bright Week (Paschal season) skips both
        if season == 'bright_week':
            return {
                "type": "paschal_troparion",
                "hymn_id": "paschal_troparion_refrain",
                "note": "During Bright Week, special Paschal refrains are used"
            }
        
        # Special: Major Feasts, Afterfeasts, and Leavetakings (Apodosis) have their own Irmos (Zadostojnyk)
        pascha_offset = context.get("pascha_offset")
        is_fore_after = bool(
            context.get("is_fore_or_afterfeast") or
            context.get("is_afterfeast") or
            context.get("triodion_period") in ["forefeast", "afterfeast", "apodosis"] or
            context.get("dolnytsky_rank") in ["forefeast", "afterfeast", "apodosis"] or
            (pascha_offset is not None and 60 <= pascha_offset <= 67)
        )
        d_title = context.get("dolnytsky_title", "").lower()
        d_commem = context.get("dolnytsky_commemoration", "").lower()
        if any(x in d_title or x in d_commem for x in ["forefeast", "afterfeast", "apodosis"]):
            is_fore_after = True

        if rank == 1 or is_fore_after or context.get("feast_level") in ["lord", "theotokos"] or context.get("dolnytsky_rank") in ["LORD", "THEOTOKOS", "MOG"]:
            feast_id = context.get('feast_id', '')
            return {
                "type": "zadostojnyk",
                "hymn_id": f"zadostojnyk_{feast_id}",
                "note": "Major feasts replace 'It is truly meet' with feast irmos"
            }
        
        # Sunday: "Holy is the Lord our God" (3x)
        if day_of_week == 0:
            return {
                "type": "holy_is_the_lord",
                "hymn_id": "holy_is_the_lord",
                "repetitions": 3,
                "ref_key": "horologion.holy_is_the_lord"
            }
        
        # Non-Sunday: "It is truly meet"
        return {
            "type": "it_is_truly_meet",
            "hymn_id": "it_is_truly_meet",
            "ref_key": "horologion.it_is_truly_meet"
        }


    def resolve_angelic_council(self, context):
        """
        Gate 4a: Angelic Council vs. Magnification
        
        On Polyeleos Sundays, before Polyeleos (Psalms 134-135),
        there is a choice between:
        - "Angelic Council" (Собор Ангельский) - when NO feast
        - "Magnification" (Величание) - when feast is present
        
        Citation: Dolnytsky Part I Line 157
        """
        if not self.check_polyeleos(context):
            return {"type": "none", "text": None}
        
        rank = parse_rank_integer(context.get('rank', 5))
        
        # If Great Feast or Polyeleos Saint, use Magnification
        if rank <= 3:  # Great Feast, Theotokos Feast, Polyeleos Saint
            magnitude_type = self._get_magnification(context)
            return {
                "type": "magnification",
                "magnification_id": magnitude_type,
                "text_id": magnitude_type
            }
        
        # Otherwise, use "Angelic Council" (simple Sunday Polyeleos)
        return {
            "type": "angelic_council",
            "text_id": "angelic_council",
            "psalms": "Angelic Council and Polyeleos"
        }


    def resolve_hypakoe(self, context, **kwargs):
        rank = self.calculate_rank(context)
        is_sunday = context["day_of_week"] == 0 or context.get("is_sunday_vigil")

        if is_sunday:
            tone = self._calculate_tone(context)
            return {"type": "hymn", "id": f"hypakoe_tone_{tone}"}
        
        # Feast Logic (Rank 3+)
        if rank <= 3:
             # Check Menaion for Hypakoe override?
             # For now, if not Sunday, return None unless specific override exists
             return None
             
        return None


    def resolve_anabathmoi(self, context, **kwargs):
        rank = self.calculate_rank(context)
        is_sunday = context["day_of_week"] == 0 or context.get("is_sunday_vigil")
        
        if is_sunday:
            tone = self._calculate_tone(context)
            return {"type": "hymn_group", "id": f"anabathmoi_tone_{tone}"}
            
        # Feast Logic (Rank 3+) -> usually Tone 4 Antiphon 1
        if rank <= 3:
             return {"type": "hymn_group", "id": "anabathmoi_tone_4_antiphon_1", "note": "From my youth (Antiphon 1, Tone 4)"}
             
        return None

    # ========================================================================
    # KATAVASIA SEASON RESOLVER (Dolnytsky_Typikon_Master.md:V)
    # ========================================================================


    def resolve_doxology_type(self, context):
        """
        Gate 11: Doxology Type - Great vs. Small
        
        Determines which Doxology to use at the end of Matins:
        - Great Doxology (sung): Sundays, Great Feasts, Polyeleos Saints
        - Small Doxology (read): Simple weekdays
        
        Citation: Dolnytsky Part I Lines 157-159, Part II Line 267
        """
        rank = parse_rank_integer(context.get('rank', 5))
        day_of_week = context.get('day_of_week', 0)
        
        # Great Feast: Always Great Doxology
        if rank == 1:
            return {
                "type": "fixed_ref",
                "ref_key": "horologion.doxology_great",
                "rubric_note": "Great Feast of the Lord (Sung)"
            }
        
        # Sunday: Always Great Doxology
        if day_of_week == 0:
            return {
                "type": "fixed_ref",
                "ref_key": "horologion.doxology_great",
                "rubric_note": "Sunday Resurrection (Sung)"
            }
        
        # Saturday Vigil (looking ahead to Sunday): Great Doxology
        if context.get('is_sunday_vigil'):
            return {
                "type": "fixed_ref",
                "ref_key": "horologion.doxology_great",
                "rubric_note": "Saturday Vigil (Sunday lookahead) (Sung)"
            }
        
        d_code = context.get("dolnytsky_rank_code") or context.get("fixed_rank_code") or ""
        d_rank = context.get("dolnytsky_rank") or ""
        rank_id = self._get_rank_id(context) if hasattr(self, "_get_rank_id") else ""
        if d_code or d_rank:
            if (
                d_code in ("[LORD]", "[MOG]", "[VIGIL]", "[POL]")
                or d_rank in ("LORD", "THEOTOKOS", "MOG", "VIGIL", "POLYELEOS")
                or rank_id in ("rank_vigil_lord", "rank_vigil_theotokos", "rank_vigil", "rank_polyeleos")
                or context.get("is_temple_feast")
            ):
                return {
                    "type": "fixed_ref",
                    "ref_key": "horologion.doxology_great",
                    "rubric_note": "Polyeleos Saint (Sung)"
                }
            if (
                d_code == "[GT DOX]"
                or d_rank == "GT_DOX"
                or rank_id == "rank_doxology"
            ):
                return {
                    "type": "fixed_ref",
                    "ref_key": "horologion.doxology_great",
                    "rubric_note": "Saint with Doxology (Sung)"
                }
        else:
            # Legacy synthetic test context without dolnytsky_rank_code
            if rank <= 3:
                return {
                    "type": "fixed_ref",
                    "ref_key": "horologion.doxology_great",
                    "rubric_note": "Polyeleos Saint (Sung)"
                }
            if rank == 4:
                return {
                    "type": "fixed_ref",
                    "ref_key": "horologion.doxology_great",
                    "rubric_note": "Saint with Doxology (Sung)"
                }
        
        # Special Lenten Saturdays (Theodore, Akathist, Lazarus) -> Great Doxology
        daily_key = context.get('triodion_key') or context.get('daily_key')
        if daily_key in ['saturday_lent_1', 'saturday_akathist', 'saturday_lazarus']:
            return {
                "type": "fixed_ref",
                "ref_key": "horologion.doxology_great",
                "rubric_note": "Lenten Special Saturday (Sung)"
            }

        # Simple weekday (including [6 SM] per Dolnytsky §2.5:1110-1122): Small Doxology
        return {
            "type": "fixed_ref",
            "ref_key": "horologion.doxology_small",
            "rubric_note": "Simple weekday (Read)"
        }


    def resolve_eothinon_doxastikon(self, context):
        """
        Gate 10: Eothinon Doxastikon (Sunday Gospel Sticheron)
        
        Returns the correct Gospel Sticheron for Sundays (11 cycle):
        - Sung at "Glory" after the Praises
        - Corresponds to the Eothinon Gospel
        
        Citation: Dolnytsky Part I Line 182
        """
        day_of_week = context.get('day_of_week', 0)
        eothinon = context.get('eothinon', 1)
        
        if day_of_week != 0:
            return {"type": "none", "doxastikon_id": None}
        
        # Sunday: Gospel Sticheron based on Eothinon
        return {
            "type": "eothinon_doxastikon",
            "eothinon": eothinon,
            "doxastikon_id": f"gospel_sticheron_eothinon_{eothinon}",
            "position": "glory_after_praises",
            "tone": self._get_eothinon_tone(eothinon)
        }


    def _get_eothinon_tone(self, eothinon):
        """Helper: Returns tone for Eothinon Gospel Sticheron"""
        # Eothinon tones per Stamford text_eothinon.json (1-8 -> 1-8, 9 -> 5, 10 -> 6, 11 -> 8)
        eothinon_tones = {
            1: 1, 2: 2, 3: 3, 4: 4,
            5: 5, 6: 6, 7: 7, 8: 8,
            9: 5, 10: 6, 11: 8
        }
        return eothinon_tones.get(eothinon, 1)


    def resolve_magnificat(self, context):
        """
        Gate 8: Magnificat at Ode 9
        
        Determines what is sung during Ode 9 instead of or with "It is truly meet":
        - Default: "It is truly meet" (Axion Estin)
        - Sunday/Feast: "More honorable" + festal irmos or "Holy is the Lord"
        - Great Feasts: Special Magnificat + "More honorable"
        
        The Magnificat refers to the magnification of the Theotokos during the 9th Ode.
        
        Citation: Dolnytsky Part I Line 157, Appendix Line 205
        """
        rank = parse_rank_integer(context.get('rank', 5))
        day_of_week = context.get('day_of_week', 0)
        feast_id = context.get('feast_id', '')
        season = context.get('season', 'ordinary')
        pascha_offset = context.get('pascha_offset')
        
        # Suppress Magnificat on Lazarus Saturday (pascha_offset == -8)
        if pascha_offset == -8:
            return {
                "type": "suppressed_magnificat",
                "magnificat_id": "suppressed",
                "axion_estin": False,
                "more_honorable": False,
                "text": ""
            }
            
        # Legacy compat check for mock contexts with season='pascha' but no pascha_offset
        if pascha_offset is None and season in ['pascha', 'bright_week']:
            return {
                "type": "paschal_magnificat",
                "magnificat_id": "angel_cried_out",
                "axion_estin": False,
                "more_honorable": False,
                "text": "The Angel cried out to her full of grace"
            }
            
        # Moveable Cycle/Pentecostarion/Eucharist Suppression Rules
        if pascha_offset is not None:
            # 1. Pascha & Bright Week, Sundays of Pascha, and Apodosis of Pascha
            if (0 <= pascha_offset <= 6) or pascha_offset in (7, 14, 21, 28, 35, 38):
                return {
                    "type": "paschal_magnificat",
                    "magnificat_id": "angel_cried_out",
                    "axion_estin": False,
                    "more_honorable": False,
                    "text": "The Angel cried out to her full of grace"
                }
            # 2. Weekdays of Paschal Season (excl. Mid-Pentecost)
            elif (8 <= pascha_offset <= 13) or (15 <= pascha_offset <= 20) or (22 <= pascha_offset <= 23) or (29 <= pascha_offset <= 30) or (32 <= pascha_offset <= 34) or (36 <= pascha_offset <= 37):
                return {
                    "type": "suppressed_magnificat",
                    "magnificat_id": "suppressed",
                    "axion_estin": False,
                    "more_honorable": False,
                    "text": ""
                }
            # 3. Mid-Pentecost and its afterfeasts/Apodosis
            elif 24 <= pascha_offset <= 31:
                return {
                    "type": "festal_magnificat",
                    "magnificat_id": "magnificat_mid_pentecost",
                    "axion_estin": False,
                    "more_honorable": False,
                    "note": "Festal irmos replaces 'It is truly meet'"
                }
            # 4. Ascension and its afterfeasts/Apodosis (except Sunday of the Holy Fathers +42, Dolnytsky §4.2.18:8980)
            elif 39 <= pascha_offset <= 47 and pascha_offset != 42:
                return {
                    "type": "festal_magnificat",
                    "magnificat_id": "magnificat_ascension",
                    "axion_estin": False,
                    "more_honorable": False,
                    "note": "Festal irmos replaces 'It is truly meet'"
                }
            # 5. Pentecost and its afterfeasts/Apodosis
            elif 49 <= pascha_offset <= 55:
                return {
                    "type": "festal_magnificat",
                    "magnificat_id": "magnificat_pentecost",
                    "axion_estin": False,
                    "more_honorable": False,
                    "note": "Festal irmos replaces 'It is truly meet'"
                }
            # 6. Eucharist and its afterfeasts/Apodosis
            elif 60 <= pascha_offset <= 67:
                return {
                    "type": "festal_magnificat",
                    "magnificat_id": "magnificat_eucharist",
                    "axion_estin": False,
                    "more_honorable": False,
                    "note": "Festal irmos replaces 'It is truly meet'"
                }
        
        # Great Feast: Festal irmos instead of "It is truly meet"
        # Great Feast: Festal irmos and refrains replace "More honorable" and "It is truly meet"
        is_fore_after = bool(
            context.get("is_fore_or_afterfeast") or
            context.get("is_forefeast") or
            context.get("is_afterfeast") or
            context.get("is_apodosis") or
            context.get("period") in ("forefeast", "afterfeast", "apodosis")
        )
        if (rank == 1 or context.get('feast_level') in ('lord', 'theotokos') or context.get('dolnytsky_rank') in ('LORD', 'THEOTOKOS')) and (not is_fore_after or (day_of_week != 0 and (context.get("is_apodosis") or context.get("period") == "apodosis"))) and not (day_of_week == 0 and context.get("feast_level") == "theotokos"):
            fid = feast_id or context.get('dolnytsky_title', '').lower().replace(' ', '_')
            return {
                "type": "festal_magnificat",
                "magnificat_id": f"magnificat_{fid}",
                "axion_estin": False,
                "more_honorable": False,
                "note": "Festal refrains and irmos replace 'More honorable than the Cherubim' and 'My soul magnifies the Lord'"
            }
        
        # Sunday: Sing irmos instead of "It is truly meet"
        if day_of_week == 0:
            eothinon = context.get('eothinon', 1)
            octoechos_week = context.get('octoechos_week', 1)
            tone = ((octoechos_week - 1) % 8) + 1
            
            return {
                "type": "sunday_magnificat",
                "magnificat_id": f"irmos_ode_9_tone_{tone}",
                "axion_estin": False,
                "more_honorable": False,
                "irmos_replaces_axion": True,
                "tone": tone
            }
        
        # Polyeleos: Irmos instead of "It is truly meet" (excludes [GT DOX] per Dolnytsky §2.4:1087)
        d_code = context.get("dolnytsky_rank_code") or context.get("fixed_rank_code") or ""
        d_rank = context.get("dolnytsky_rank") or ""
        is_polyeleos_or_vigil = (
            d_code in ("[LORD]", "[MOG]", "[VIGIL]", "[POL]")
            or d_rank in ("LORD", "THEOTOKOS", "MOG", "VIGIL", "POLYELEOS")
            or bool(context.get("has_polyeleos") or context.get("is_temple_feast"))
            or (not d_code and not d_rank and rank <= 3)
        )
        if is_polyeleos_or_vigil:
            return {
                "type": "polyeleos_magnificat",
                "magnificat_id": "irmos_ode_9_last_canon",
                "axion_estin": False,
                "more_honorable": False,
                "note": "Irmos of last canon replaces 'It is truly meet'"
            }
        
        # Simple weekday: "It is truly meet"
        return {
            "type": "default_magnificat",
            "magnificat_id": "it_is_truly_meet",
            "axion_estin": True,
            "more_honorable": False,
            "text": "It is truly meet to bless you, O Theotokos"
        }

    # ========================================================================
    # LENTEN PROPHECY RESOLVERS (Added 2026-02-08)
    # Called by 6th Hour Lenten structure (Clean Week through Week 6)
    # ========================================================================


    def check_magnificat_suppression(self, context):
        """
        Implements Logic Gate 8: Magnificat Suppression (Ode 9).
        Ref: Dolnytsky Part I.
        "My soul magnifies the Lord" is sung unless it is a Great Feast of the Lord or Theotokos.
        """
        rank = self.calculate_rank(context)
        paradigm = self.identify_paradigm(context)
        pascha_offset = context.get('pascha_offset')
        
        # Suppressed on Rank 1 (Great Feasts)
        # Also suppressed on some days of Holy Week etc.
        # Also on Lazarus Saturday (pascha_offset == -8)
        if rank == 1 or paradigm == "p_feast_lord" or pascha_offset == -8:
            return {
                "status": "suppressed",
                "replacement": "megalynaria_refrains" # Zadostoinyk Refrains
            }
            
        # Moveable Cycle/Pentecostarion/Eucharist Suppression Rules (except Sunday of the Holy Fathers +42, Dolnytsky §4.2.18:8980)
        if pascha_offset is not None:
            if ((0 <= pascha_offset <= 55) and pascha_offset != 42) or (60 <= pascha_offset <= 67):
                return {
                    "status": "suppressed",
                    "replacement": "megalynaria_refrains"
                }
            
        return {
            "status": "sung",
            "content": "magnificat_standard"
        }


    def resolve_exapostilarion_matins(self, context):
        """
        Gap 2.8: Exapostilarion & Photagogikon
        Implements Logic Gate 9: Exapostilarion (Eothina Cycle) and Lenten Photagogika.
        Citation: Dolnytsky Part I, Part IV (Triodion Weekdays).
        """
        comps = []
        is_sunday = (context.get("day_of_week") == 0)
        eothinon_idx = context.get("eothinon_number")
        pascha_off = context.get("pascha_offset")
        season_id = context.get("season_id", "") or context.get("season", "")
        season = context.get("season", "") or season_id

        # 0. Holy Week and Great Feast Exaposteilaria
        if pascha_off == -8:
            # Lazarus Saturday: "By Thy word, O Word of God..."
            return {
                "type": "exapostilarion_stack",
                "components": [
                    {
                        "type": "feast_exapostilarion",
                        "ref_key": "triodion.lazarus_saturday_exapostilarion",
                        "note": "Exapostilarion of Lazarus Saturday"
                    }
                ]
            }
        elif pascha_off == -7:
            # Palm Sunday: Exapostilarion of the Feast
            return {
                "type": "exapostilarion_stack",
                "components": [
                    {
                        "type": "feast_exapostilarion",
                        "ref_key": "triodion.palm_sunday_exapostilarion",
                        "note": "Exapostilarion of Palm Sunday"
                    }
                ]
            }
        elif pascha_off == 49:
            # Pentecost: "O All-Holy Spirit..."
            return {
                "type": "exapostilarion_stack",
                "components": [
                    {
                        "type": "feast_exapostilarion",
                        "ref_key": "pentecostarion.pentecost_exapostilarion",
                        "note": "Exapostilarion of Pentecost"
                    }
                ]
            }
        elif season_id == "holy_week" or (pascha_off is not None and -6 <= pascha_off <= -1):
            if pascha_off in (-6, -5, -4, -3):
                # Holy Mon, Tue, Wed, Thu: "Thy bridal chamber I see adorned..."
                return {
                    "type": "exapostilarion_stack",
                    "components": [
                        {
                            "type": "holy_week_exapostilarion",
                            "ref_key": "Thy bridal chamber I see adorned, O my Savior, and I have no wedding garment that I may enter there. O Giver of Light, enlighten the vesture of my soul and save me",
                            "chorus": "twice; Glory, Both now: once more the same"
                        }
                    ]
                }
            elif pascha_off == -2:
                # Holy Friday: "The wise thief..." (3x)
                return {
                    "type": "exapostilarion_stack",
                    "components": [
                        {
                            "type": "holy_week_exapostilarion",
                            "ref_key": "The wise thief in a single moment didst Thou make worthy of paradise, O Lord...",
                            "chorus": "thrice"
                        }
                    ]
                }
            elif pascha_off == -1:
                # Holy Saturday: "Holy is the Lord our God" (Tone 2)
                return {
                    "type": "exapostilarion_stack",
                    "components": [
                        {
                            "type": "holy_week_exapostilarion",
                            "ref_key": "Holy is the Lord our God (Tone 2)",
                            "chorus": "thrice"
                        }
                    ]
                }

        # 1. Lenten Weekday Photagogikon (Hymn of Light)
        if season == "lent" and not is_sunday and context.get("day_of_week") != 6:
             tone = context.get("tone", 1)
             comps.append({
                 "type": "photagogikon",
                 "source": "triodion",
                 "ref_key": f"triodion.photagogikon_tone_{tone}",
                 "count": 3,
                 "note": "Lenten Hymn of Light (Photagogikon) sung thrice"
             })
             return {"type": "exapostilarion_stack", "components": comps}
             
        # 2. Sunday Eothinon (Base)
        if is_sunday and eothinon_idx:
            comps.append({
                "type": "exapostilarion", 
                "source": f"eothinon_{eothinon_idx}", 
                "tone": "variable" # Eothina have their own tones
            })
            
        # 3. Feast Override/Stack
        # If there is a Saint/Feast with Exapostilarion
        saints = context.get("saints", [])
        actual_saints = [s for s in saints if s.get("is_saint", True) and s.get("category") != "Feast"]
        has_feast_exap = any(s.get("rank", 5) <= 3 for s in actual_saints)
        rank = context.get("rank", 5)
        if isinstance(rank, str):
            rank = parse_rank_integer(rank)
        elif not isinstance(rank, int):
            rank = self._safe_calculate_rank(context, default=5)
        is_great_feast = (
            context.get("feast_level") in ("lord", "theotokos")
            or context.get("dolnytsky_rank") in ("LORD", "THEOTOKOS", "MOG")
            or rank <= 2
        ) and not context.get("is_forefeast") and not context.get("is_afterfeast")
        
        if is_great_feast and not actual_saints:
            comps.append({
                "type": "feast_exapostilarion",
                "source": "menaion",
                "count": 3,
                "note": "Festal Exapostilarion (thrice)"
            })
            return {"type": "exapostilarion_stack", "components": comps}
        
        is_after_or_fore = bool(context.get("is_afterfeast") or context.get("is_forefeast") or context.get("is_fore_or_afterfeast") or context.get("period") in ("afterfeast", "forefeast"))
        if not is_sunday and is_after_or_fore:
             # Weekday Afterfeast / Forefeast Exapostilarion (Dolnytsky Part II §2.14:1553, 1554, §2.16:1640, §3.3.3:2286)
             # After Ode 9: Exapostilarion of the saint (twice); Glory, Both now: Feast
             # If two saints occur: Exapostilarion of 1st saint; Glory: 2nd saint; Both now: Feast
             if len(actual_saints) >= 2:
                  comps.append({"type": "exapostilarion", "source": "saint_1", "note": "Exapostilarion of 1st Saint"})
                  comps.append({"type": "glory_exapostilarion", "source": "saint_2", "note": "Glory: Exapostilarion of 2nd Saint"})
                  comps.append({"type": "both_now_exapostilarion", "source": "feast", "note": "Both now: Exapostilarion of the Feast"})
             elif actual_saints:
                  comps.append({"type": "exapostilarion", "source": "saint", "note": "Exapostilarion of the Saint"})
                  comps.append({"type": "glory_both_now_exapostilarion", "source": "feast", "note": "Glory, Both now: Exapostilarion of the Feast"})
             else:
                  comps.append({"type": "feast_exapostilarion", "source": "feast", "count": 3, "note": "Exapostilarion of the Feast"})
        elif is_sunday and is_after_or_fore:
             # Sunday Afterfeast Exapostilarion (Dolnytsky Part II §2.13:1508):
             if actual_saints:
                 comps.append({"type": "glory_exapostilarion", "source": "saint"})
                 comps.append({"type": "both_now_exapostilarion", "source": "feast"})
             else:
                 comps.append({"type": "glory_both_now_exapostilarion", "source": "feast"})
        elif has_feast_exap:
             comps.append({"type": "exapostilarion", "source": "saint", "note": "Exapostilarion of the Saint"})
             comps.append({"type": "glory_exapostilarion", "source": "saint"})
             comps.append({"type": "both_now_exapostilarion", "source": "theotokion"})
        elif is_sunday and not has_feast_exap:
             # Standard Sunday Theotokion Exapostilarion matches the Eothinon
             comps.append({"type": "glory_both_now_exapostilarion", "source": f"eothinon_{eothinon_idx}_theotokion"})
        else:
             # Weekday daily Exapostilarion (Dolnytsky Part II §2.1.4.4)
             comps.append({"type": "exapostilarion", "source": "octoechos", "note": "Exapostilarion of the day from the Octoechos"})
             if len(saints) >= 2:
                  comps.append({"type": "exapostilarion", "source": "saint_1", "note": "Exapostilarion of 1st Saint, if appointed"})
                  comps.append({"type": "glory_exapostilarion", "source": "saint_2", "note": "Glory: Exapostilarion of 2nd Saint, if appointed"})
             elif saints:
                  comps.append({"type": "glory_exapostilarion", "source": "saint", "note": "Glory: Exapostilarion of the Saint, if appointed"})
             comps.append({"type": "both_now_exapostilarion", "source": "theotokion", "note": "Both now: Theotokion"})

        return {
            "type": "exapostilarion_stack",
            "components": comps
        }


    def resolve_matins_dismissal_troparion(self, context):
        """
        Gate 12: Matins Dismissal Troparion
        
        Determines which troparion to use at the dismissal of Matins:
        - Sunday: Resurrectional troparion of the tone
        - Great Feast: Troparion of the feast
        - Saint: Troparion of the saint
        - Multiple: Stacking logic
        
        Citation: Dolnytsky Part I Line 159
        """
        rank = context.get("rank", 5)
        if isinstance(rank, str):
            rank = parse_rank_integer(rank)
        else:
            rank = self._safe_calculate_rank(context, default=rank)
        pascha_offset = context.get("pascha_offset")
        is_fore_after = bool(
            context.get("is_fore_or_afterfeast") or
            context.get("is_afterfeast") or
            context.get("triodion_period") in ["forefeast", "afterfeast", "apodosis"] or
            context.get("dolnytsky_rank") in ["forefeast", "afterfeast", "apodosis"] or
            (pascha_offset is not None and 60 <= pascha_offset <= 67)
        )
        d_title = context.get("dolnytsky_title", "").lower()
        d_commem = context.get("dolnytsky_commemoration", "").lower()
        if any(x in d_title or x in d_commem for x in ["forefeast", "afterfeast", "apodosis"]):
            is_fore_after = True

        day_of_week = context.get('day_of_week', 0)
        
        troparia = []
        
        # Great Feast: Feast troparion dominates
        if (rank == 1 or context.get("dolnytsky_rank") in ["LORD", "THEOTOKOS", "MOG"] or context.get("feast_level") in ["lord", "theotokos"]) and (not is_fore_after or (day_of_week != 0 and (context.get("is_apodosis") or context.get("period") == "apodosis") and rank > 3)):
            feast_id = context.get('feast_id', '')
            troparia.append({
                "type": "festal",
                "troparion_id": f"troparion_{feast_id}",
                "tone": self._get_festal_tone(feast_id)
            })
            return {
                "troparia": troparia,
                "glory_both_now": f"troparion_{feast_id}"
            }
        
        # Sunday + Saint stacking
        if day_of_week == 0:
            octoechos_week = context.get('octoechos_week', 1)
            tone = context.get('tone') or (((octoechos_week - 1) % 8) + 1)
            
            # Resurrectional troparion
            troparia.append({
                "type": "resurrectional",
                "troparion_id": f"troparion_resurrection_tone_{tone}",
                "tone": tone
            })
            
            # If saint present with rank <= 3 (Vigil or Polyeleos)
            saints = context.get("saints", [])
            saint_id = context.get('saint_id') or (saints[0].get("id") if saints and saints[0].get("id") else ("saint" if saints else None))
            if saint_id and rank <= 3:
                troparia.append({
                    "type": "saint",
                    "troparion_id": f"troparion_{saint_id}",
                    "position": "glory"
                })
                
                # Theotokion at Both Now
                return {
                    "troparia": troparia,
                    "glory": f"troparion_{saint_id}",
                    "both_now": f"theotokion_tone_{tone}"
                }
            
            # Sunday alone or Sunday + Saint (rank 4 or below)
            res_troparion = "today_salvation" if tone % 2 != 0 else "having_risen_from_tomb"
            return {
                "troparia": troparia,
                "glory_both_now": res_troparion
            }
        
        # Weekday saint
        saints = context.get("saints", [])
        saint_id = context.get('saint_id') or (saints[0].get("id") if saints and saints[0].get("id") else ("saint" if saints else None))
        if saint_id:
            default_tone = 1 if "saint_id" in context else 4
            saint_tone = (
                context.get('saint_tone')
                or context.get('troparion_tone')
                or context.get('variables', {}).get('saint_tone')
                or context.get('variables', {}).get('troparion_tone')
                or (saints[-1].get("tone") or saints[-1].get("troparion_tone", default_tone) if saints else default_tone)
            )
            if len(saints) >= 2 and "saint_id" not in context:
                for idx, s_obj in enumerate(saints[:2]):
                    s_id = s_obj.get("id", f"saint_{idx+1}")
                    s_t = s_obj.get("tone") or s_obj.get("troparion_tone", 4)
                    entry = {
                        "type": "saint",
                        "troparion_id": f"troparion_{s_id}",
                        "tone": s_t
                    }
                    if idx == 1:
                        entry["glory"] = True
                    troparia.append(entry)
            else:
                troparia.append({
                    "type": "saint",
                    "troparion_id": f"troparion_{saint_id}",
                    "tone": saint_tone
                })
            
            if context.get("is_afterfeast") or context.get("is_forefeast") or is_fore_after or context.get("period") in ("forefeast", "afterfeast", "apodosis"):
                feast_id = context.get('feast_id') or ('eucharist' if 60 <= context.get("pascha_offset", -100) <= 67 else '')
                feast_tone = self._get_festal_tone(feast_id) if feast_id else 4
                f_key = f"troparion_{feast_id}" if feast_id else "troparion_feast"
                if len(saints) >= 2 and "saint_id" not in context:
                    return {
                        "troparia": troparia,
                        "both_now": f_key,
                        "feast_tone": feast_tone
                    }
                return {
                    "troparia": troparia,
                    "glory_both_now": f_key,
                    "feast_tone": feast_tone
                }
            if False:
                feast_id = context.get('feast_id') or ('eucharist' if 60 <= context.get("pascha_offset", -100) <= 67 else '')
                feast_tone = self._get_festal_tone(feast_id) if feast_id else 4
                return {
                    "troparia": troparia,
                    "glory_both_now": f"troparion_{feast_id}" if feast_id else "troparion_feast",
                    "feast_tone": feast_tone
                }
            
            return {
                "troparia": troparia,
                "both_now": f"theotokion_dismissal_tone_{saint_tone}"
            }
        
        # Default weekday
        return {
            "troparia": [],
            "none": True
        }


    def resolve_matins_gospel(self, context):
        """
        Resolves the Gospel Reading for Matins.
        """
        # 1. Check for Feast / Saint Gospel on weekdays
        rank = parse_rank_integer(context.get("rank", self.calculate_rank(context)))
        day_of_week = context.get("day_of_week", 0)
        
        def format_gospel_key(key):
            if not key:
                return ""
            mapping = {
                "john_15_17_16_2": "John 15:17–16:2",
                "luke_1_39_49_56": "Luke 1:39-49, 56",
                "john_21_15_25": "John 21:15-25",
                "luke_1_24_25_57_68": "Luke 1:24-25, 57-68",
                "matthew_10_16_22": "Matthew 10:16-22",
                "matthew_13_24_30": "Matthew 13:24-30",
                "john_10_9_16": "John 10:9-16",
                "matthew_4_18_23": "Matthew 4:18-23",
                "matthew_25_1_13": "Matthew 25:1-13",
                "matthew_1_18_25": "Matthew 1:18-25",
                "mark_1_9_11": "Mark 1:9-11",
                "luke_2_25_32": "Luke 2:25-32",
                "luke_7_17_30": "Luke 7:17-30",
                "luke_21_12_19": "Luke 21:12-19",
                "john_10_1_9": "John 10:1-9",
                "matthew_28_16_20": "Matthew 28:16-20",
                "matthew_11_27_30": "Matthew 11:27-30",
                "luke_4_22_30": "Luke 4:22-30",
                "luke_9_28_36": "Luke 9:28-36",
                "matthew_14_1_13": "Matthew 14:1-13"
            }
            if key in mapping:
                return mapping[key]
            if hasattr(self, "_format_scripture_key"):
                s_res = self._format_scripture_key(key)
                if s_res:
                    return s_res
            parts = key.split('_')
            if len(parts) >= 2:
                book = parts[0].capitalize()
                chap = parts[1]
                verses = parts[2:]
                if len(verses) == 2:
                    return f"{book} {chap}:{verses[0]}–{verses[1]}"
                elif len(verses) == 3:
                    return f"{book} {chap}:{verses[0]}–{verses[1]}:{verses[2]}"
                elif len(verses) > 3:
                    return f"{book} {chap}:{verses[0]}–{verses[1]}, {', '.join(verses[2:])}"
                elif len(verses) == 1:
                    return f"{book} {chap}:{verses[0]}"
            return key.replace('_', ' ').title()

        # Check if Sunday coincides with a Great Feast of the Lord (rank == 1)
        # On Great Feasts of the Lord, festal Gospel replaces the Sunday Eothinon (Dolnytsky Part V)
        is_lord_great_feast = (rank == 1 or context.get("dolnytsky_rank") == "LORD") and not context.get("is_fore_or_afterfeast")

        variables = context.get("variables", {})
        matins_gospel = variables.get("matins_gospel") or context.get("matins_gospel")

        if day_of_week == 0 and is_lord_great_feast and matins_gospel:
            title = "Gospel of the Feast"
            rubrics_title = context.get("rubrics_title")
            if rubrics_title:
                try:
                    res = self.get_text(rubrics_title)
                    res_val = res.get("title") if isinstance(res, Mapping) else res
                    title = f"Gospel of the Feast ({res_val})"
                except Exception as exc:
                    self._handle_resolver_exception(
                        "get_text.matins_gospel_feast",
                        exc,
                        detail=str(rubrics_title),
                    )
            return {
                "type": "feast",
                "title": title,
                "text": format_gospel_key(matins_gospel)
            }

        if day_of_week != 0 and rank <= 2:
            if matins_gospel:
                s_name = ""
                saints = context.get("saints", [])
                if saints:
                    s_name = saints[0].get("name", "")
                rubrics_title = context.get("rubrics_title")
                if rubrics_title:
                    try:
                        res = self.get_text(rubrics_title)
                        res_val = res.get("title") if isinstance(res, Mapping) else res
                        if res_val:
                            s_name = res_val
                    except Exception as exc:
                        self._handle_resolver_exception(
                            "get_text.matins_gospel_saint",
                            exc,
                            detail=str(rubrics_title),
                        )
                
                is_fore_or_after = bool(context.get("is_forefeast") or context.get("is_afterfeast") or context.get("is_fore_or_afterfeast") or context.get("period") in ("forefeast", "afterfeast"))
                is_pure_feast = (context.get("feast_level") in ("lord", "theotokos") or context.get("dolnytsky_rank") in ("LORD", "THEOTOKOS")) and not is_fore_or_after and not saints
                
                if s_name:
                    title = f"Gospel of {s_name}"
                    typ_val = "feast" if is_pure_feast else "saint"
                else:
                    if is_pure_feast:
                        title = "Gospel of the Feast"
                        typ_val = "feast"
                    else:
                        title = "Gospel of the Saint"
                        typ_val = "saint"
                return {
                    "type": typ_val,
                    "title": title,
                    "text": format_gospel_key(matins_gospel)
                }
            
            # Fallback: check saints and liturgy readings
            saints = context.get("saints", [])
            if saints:
                saint_name = saints[0].get("name", "").rstrip('.')
                readings_data = context.get("readings")
                if not readings_data:
                    try:
                        readings_data = self.resolve_liturgy_readings(context)
                    except Exception as exc:
                        self._handle_resolver_exception("resolve_liturgy_readings.matins_gospel", exc)
                        readings_data = None
                
                gospel_text = "Luke 10:16-21"  # Default fallback
                if readings_data:
                    r_list = readings_data.get("readings", []) if isinstance(readings_data, Mapping) else readings_data
                    for r in r_list:
                        g = r.get("gospel", {})
                        if g.get("source") == "menaion" or "saint" in g.get("ref_key", ""):
                            gospel_text = g.get("text", gospel_text)
                            break
                    else:
                        if r_list:
                            gospel_text = r_list[-1].get("gospel", {}).get("text", gospel_text)
                
                if "Apostles" in saint_name:
                    title = f"Gospel to {saint_name}"
                else:
                    title = f"Gospel to Saint {saint_name}"
                return {
                    "type": "saint",
                    "title": title,
                    "text": gospel_text
                }
                
        # 2. Sunday Gospel (Eothinon)
        if day_of_week == 0: # Sunday
            if "eothinon_number" in context:
                eothinon_num = context["eothinon_number"]
            elif "eothinon" in context:
                eothinon_num = context["eothinon"]
            elif hasattr(self, "calendar") and hasattr(self.calendar, "calculate_eothinon_gospel"):
                eothinon_num = self.calendar.calculate_eothinon_gospel(context)
            else:
                eothinon_num = 1

            if eothinon_num is not None:
                return {
                    "reading_key": f"eothinon.gospel_{eothinon_num}",
                    "title": f"Matins Gospel {eothinon_num} (Eothinon)",
                    "eothinon_number": eothinon_num
                }
        
        return None


    def resolve_post_gospel_stichera(self, context):
        """
        Resolves the stichera after Psalm 50.
        Citation: Dolnytsky Part I Line 194.
        """
        day_of_week = context.get("day_of_week")
        season_id = context.get("season_id", "")
        pascha_offset = context.get("pascha_offset", 0)
        
        # From Publican & Pharisee (-70) to 5th Sunday of Lent (-14)
        is_lenten_sunday = day_of_week == 0 and season_id == "triodion" and -70 <= pascha_offset <= -14

        if is_lenten_sunday:
            return [
                "triodion.open_to_me_the_doors_of_repentance",
                "triodion.prepare_for_me_the_ways_of_salvation",
                "triodion.if_i_think_upon_the_multitude"
            ]
            
        if day_of_week == 0: # Sunday
            return [
                {"type": "fixed_ref", "ref_key": "horologion.glory_apostles"},
                {"type": "fixed_ref", "ref_key": "horologion.both_now_theotokos"},
                {"type": "fixed_ref", "ref_key": "horologion.have_mercy"},
                {"type": "fixed_ref", "ref_key": "horologion.jesus_having_risen"}
            ]
        
        # Default/Feast Stub
        return []


    def resolve_exapostilarion(self, context):
        """
        Primary resolver for Exapostilarion and Theotokion (spelled 'i').
        Matched directly by 'resolve_exapostilarion' in JSON struct files.
        """
        day_of_week = context.get("day_of_week")
        pascha_off = context.get("pascha_offset")
        is_feast_of_lord = (
            context.get("feast_level") == "lord" or 
            context.get("dolnytsky_rank") == "LORD" or
            (context.get("suppress_octoechos") and not context.get("is_forefeast") and not context.get("is_afterfeast") and not context.get("is_fore_or_afterfeast") and context.get("period") not in ("forefeast", "afterfeast")) or
            (pascha_off is not None and pascha_off in (-8, -7, 49))
        )
        
        # Festal overrides for Lazarus Saturday, Palm Sunday, and Pentecost
        if pascha_off == -8:
            return [{"type": "fixed_ref", "ref_key": "triodion.lazarus_saturday_exapostilarion"}]
        elif pascha_off == -7:
            return [{"type": "fixed_ref", "ref_key": "triodion.palm_sunday_exapostilarion"}]
        elif pascha_off == 49:
            return [{"type": "fixed_ref", "ref_key": "pentecostarion.pentecost_exapostilarion"}]

        items = []
        
        is_fore_after = bool(context.get("is_forefeast") or context.get("is_afterfeast") or context.get("is_fore_or_afterfeast") or context.get("period") in ("forefeast", "afterfeast"))
        if is_fore_after:
            is_feast_of_lord = False
        # Holy is the Lord (Sunday)
        if day_of_week == 0 and not is_feast_of_lord:
             tone_val = context.get("tone")
             tone = tone_val if isinstance(tone_val, int) else 1
             items.append({"type": "fixed_ref", "ref_key": f"octoechos.holy_is_the_lord_tone_{tone}"})
             
             # Eothinon Exapostilarion (only if eothinon_number is set)
             eothinon_num = context.get("eothinon_number") if context.get("eothinon_number") is not None else (context.get("eothinon") if is_fore_after else None)
             if eothinon_num is not None:
                  items.append({"type": "fixed_ref", "ref_key": f"eothinon.exapostilarion_{eothinon_num}"})
                  if not (is_fore_after and context.get("date")):
                       items.append({"type": "fixed_ref", "ref_key": f"eothinon.exapostilarion_theotokion_{eothinon_num}"})
             
             # Plus any saint exapostilarion on Sunday (Dolnytsky II:970-971, II:1508)
             saints = context.get("saints", [])
             rank = parse_rank_integer(context.get("rank", self.calculate_rank(context)))
             has_sunday_saint_exap = (
                 rank <= 3
                 or context.get("dolnytsky_rank_code") in ("[6 SM]", "[GT DOX]", "[POL]", "[VIGIL]")
                 or any(
                     isinstance(s, Mapping) and (
                         parse_rank_integer(s.get("rank", 5)) <= 3
                         or s.get("rank_code") in ("[6 SM]", "[GT DOX]", "[POL]", "[VIGIL]")
                         or s.get("has_exapostilarion")
                     )
                     for s in saints
                 )
             )
             if is_fore_after and context.get("date"):
                  # On Sunday Afterfeast (Dolnytsky §2.13:1508), saint is taken at Glory: regardless of rank
                  if saints:
                       saint_id = saints[0].get("id")
                       items.append({"type": "glory_exapostilarion", "ref_key": f"menaion.{saint_id}.exapostilarion"})
                  items.append({"type": "fixed_ref", "ref_key": "feast.exapostilarion"})
             elif has_sunday_saint_exap and saints:
                  saint_id = saints[0].get("id")
                  insert_idx = 2 if len(items) >= 2 else len(items)
                  items.insert(insert_idx, {"type": "fixed_ref", "ref_key": f"menaion.{saint_id}.exapostilarion"})
                  
        else:
             # Weekday Feast / Saint exapostilarion
             if not is_fore_after and (context.get("feast_level") in ("lord", "theotokos") or context.get("dolnytsky_rank") in ("LORD", "THEOTOKOS")) and context.get("date"):
                  return [{"type": "fixed_ref", "ref_key": "feast_exapostilarion"}]
             if is_fore_after and context.get("date"):
                  saints = context.get("saints", [])
                  for idx_s, s_obj in enumerate(saints[:2]):
                       exap_type = "glory_exapostilarion" if idx_s == 1 else "fixed_ref"
                       items.append({"type": exap_type, "ref_key": f"menaion.{s_obj.get('id', 'saint')}.exapostilarion"})
                  items.append({"type": "fixed_ref", "ref_key": "feast.exapostilarion"})
                  return items
             rank = parse_rank_integer(context.get("rank", self.calculate_rank(context)))
             saints = context.get("saints", [])
             has_feast_exap = any(s.get("rank", 5) <= 3 for s in saints) or rank <= 2 or is_feast_of_lord
             
             if has_feast_exap:
                  is_afterfeast = context.get("is_afterfeast") or context.get("period") in ("afterfeast", "apodosis")
                  if is_afterfeast:
                       if context.get("period") == "apodosis" or "eucharist" in context.get("period", "") or context.get("pascha_offset") == 60:
                            items.append({"type": "fixed_ref", "ref_key": "pentecostarion.eucharist.exapostilarion"})
                  
                  if saints:
                       saint_id = saints[0].get("id")
                       items.append({"type": "fixed_ref", "ref_key": f"menaion.{saint_id}.exapostilarion"})
                       
                  if is_afterfeast:
                       if context.get("period") == "apodosis" or "eucharist" in context.get("period", "") or context.get("pascha_offset") == 60:
                            items.append({"type": "fixed_ref", "ref_key": "pentecostarion.eucharist.exapostilarion_theotokion"})
                  elif context.get("feast_level") != "lord" and context.get("dolnytsky_rank") != "LORD":
                       items.append({"type": "fixed_ref", "source": "theotokion", "ref_key": "theotokion"})
             
        return items


    def check_gospel_service(self, context):
        """
        Determines if the current service should include the Matins Gospel Rite.
        Returns True for Sundays and Great Feasts.
        Returns False for simple Weekdays (Daily Matins).
        """
        day = context.get("day_of_week") # 0=Sunday
        rank = parse_rank_integer(context.get("rank", self.calculate_rank(context)))
        
        # Sundays always have Gospel
        if day == 0:
            return True
            
        # Feasts of Polyeleos rank or higher (rank 1 = Feast, rank 2 = Vigil/Polyeleos)
        if rank <= 2:
            return True
            
        return False


    def resolve_praises_stichera(self, context):
        """
        Resolves the Psalms of Praise (148-150) and Stichera.
        Refactored to use the Universal Stichera Resolver.
        """
        return self.resolve_stichera_group_universal(context, group_type="matins_praises")


    def resolve_aposticha_matins(self, context):
        """
        Resolves the Aposticha at Matins.
        """
        is_lent = context.get("season") == "lent" or context.get("is_lent")
        if is_lent:
            return self.resolve_lenten_aposticha(context)
            
        # Daily Matins Aposticha on weekdays
        day = context.get("day_of_week", 0)
        rank = parse_rank_integer(context.get("rank", 5))
        is_sunday = day == 0 or context.get("is_sunday_vigil")
        
        # Great Matins with Great Doxology has NO Aposticha (Dolnytsky §1.5.1:670-745, §2.16:1642, §3.3.3:2288-2290)
        is_great_dox = (
            context.get("doxology_type") == "great_doxology"
            or context.get("variables", {}).get("doxology_type") == "great_doxology"
            or context.get("matins_type") == "great_matins"
            or context.get("variables", {}).get("matins_type") == "great_matins"
            or context.get("has_polyeleos")
            or context.get("variables", {}).get("has_polyeleos")
            or "POL" in str(context.get("rank_code", ""))
            or rank <= 3
        )
        if is_great_dox or is_sunday:
            return None

        is_after_or_fore = bool(
            context.get("is_afterfeast") or
            context.get("is_forefeast") or
            context.get("is_fore_or_afterfeast") or
            context.get("period") in ("afterfeast", "forefeast")
        )
        if not is_sunday and is_after_or_fore:
            p_name = "forefeast" if context.get("is_forefeast") else "feast"
            return {
                "type": "aposticha",
                "components": [
                    {"source": "menaion", "id": f"aposticha_{p_name}", "count": 3},
                    {"source": "menaion", "id": "doxastikon_saint", "type": "glory"},
                    {"source": "menaion", "id": f"theotokion_{p_name}", "type": "both_now"}
                ]
            }

        has_note2_aposticha = (
            not is_sunday
            and (
                context.get("has_matins_aposticha_doxastikon")
                or any(isinstance(s, Mapping) and s.get("has_matins_aposticha_doxastikon") for s in context.get("saints", []))
            )
        )
        if has_note2_aposticha:
            return {
                "type": "aposticha",
                "components": [
                    {"source": "octoechos", "id": "aposticha_daily", "count": 2},
                    {"source": "menaion", "id": "aposticha_saint", "count": 1},
                    {"source": "menaion", "id": "doxastikon_saint", "type": "glory"},
                    {"source": "octoechos", "id": "aposticha_theotokion", "type": "both_now"}
                ]
            }

        # On ordinary weekdays (Dolnytsky Part II §2.2:1038) for simple saints / non-polyeleos weekdays:
        # Aposticha is all from Octoechos with Stavrotheotokion on Wed/Fri or Theotokion on other days.
        if not is_sunday and rank >= 4 and not context.get("feast_id"):
            theotokion_id = "aposticha_stavrotheotokion" if day in (3, 5) else "aposticha_theotokion"
            return {
                "type": "aposticha",
                "components": [
                    {"source": "octoechos", "id": "aposticha_daily", "count": 3},
                    {"source": "octoechos", "id": theotokion_id, "type": "glory_both_now"}
                ]
            }
            
        return None


    def resolve_stichera_group_universal(self, context, group_type="matins_praises"):
        """
        Universal Resolver for Stichera Groupings.
        Handles selection from Octoechos, Menaion, and Triodion.
        """
        items = []
        rank = self.calculate_rank(context)
        is_sunday = context.get("day_of_week") == 0 or context.get("is_sunday_vigil")
        tone = context.get("tone", 1)
        
        # 1. Psalms/Intro
        if group_type == "matins_praises":
            # Decide between Read and Sung variant
            if is_sunday or rank <= 3:
                items.append({"type": "fixed_ref", "ref_key": "horologion.psalms_praises_sung"})
            else:
                items.append({"type": "fixed_ref", "ref_key": "horologion.psalms_praises_read"})

        # 2. Distribution (Recipe)
        # For now, we reuse the praises_stack logic if it matches
        stack_recipe = None
        if group_type == "matins_praises":
            stack_recipe = self.resolve_praises_stack(context)
        
        # 3. Apply Recipe
        if stack_recipe and stack_recipe.get("distribution"):
            active_count = 0
            total_needed = stack_recipe.get("total_count", 0)
            
            for dist in stack_recipe["distribution"]:
                source = dist.get("source")
                st_type = dist.get("type", "standard")
                qty = dist.get("qty", 0)
                
                if 60 <= context.get("pascha_offset", -100) <= 67 and st_type == "feast":
                    source = "triodion"
                
                # Semantic Key Mapping
                # Example: octoechos.praises_stichera_tone_1
                # Or: menaion.01_22.stichera_praises
                if source == "octoechos":
                    base_key = f"tone_{tone}.sun_matins.stichera_praises" if group_type == "matins_praises" else f"tone_{tone}.sun_matins.stichera_aposticha"
                elif source == "menaion":
                    month = context.get("month", "01")
                    day = context.get("day", 1)
                    try:
                        day_str_z = str(day).zfill(2)
                    except (ValueError, TypeError, AttributeError) as exc:
                        logger.debug("Fallback day_str_z='01' for day=%r: %s", day, exc)
                        day_str_z = "01"
                    date_key_4 = f"{month}{day_str_z}"
                    section = "matins"
                    base_key = f"menaion.{date_key_4}.{section}.stichera_{group_type.split('_')[-1]}"
                else:
                    base_key = f"{source}.stichera_{group_type}"

                # Fetch Actual Items
                source_data = self.get_text(base_key, context=context)
                if source_data and "_segments" in source_data and len(source_data["_segments"]) > 0:
                    # If the source text is pre-distributed into segments
                    segment_list = source_data["_segments"]
                    for i in range(qty):
                        items.append({
                            "type": "sticheron",
                            "content": segment_list[i % len(segment_list)],
                            "source": source,
                            "st_type": st_type,
                            "addr": f"{base_key}[{i % len(segment_list)}]"
                        })
                        active_count += 1
                else:
                    # Fallback to summary reference if data missing
                    humanized_base = base_key
                    parts = base_key.split(".")
                    if len(parts) >= 3 and parts[0] == "menaion":
                        m_d_part = parts[1]
                        if len(m_d_part) == 4 and m_d_part.isdigit():
                            m_d = [m_d_part[:2], m_d_part[2:]]
                        else:
                            m_d = m_d_part.split("_")
                            
                        if len(m_d) == 2:
                            try:
                                import calendar
                                month_name = calendar.month_abbr[int(m_d[0])]
                                day_num = int(m_d[1])
                                h_name = f"Menaion ({month_name} {day_num})"
                            except (ValueError, IndexError, TypeError) as exc:
                                logger.debug("Fallback h_name='Menaion' for %r: %s", m_d, exc)
                                h_name = "Menaion"
                        else:
                            h_name = "Menaion"
                        
                        h_type = parts[-1].replace("_", " ").title()
                        if "Stichera" in h_type and "Praises" in h_type:
                            h_type = "Praises Stichera"
                        elif "Stichera" in h_type and "Aposticha" in h_type:
                            h_type = "Aposticha Stichera"
                            
                        humanized_base = f"{h_name} {h_type}"
                    elif len(parts) >= 2:
                        humanized_base = " ".join(parts).replace("_", " ").title()
                    else:
                        humanized_base = base_key.replace("_", " ").title()

                    items.append({
                        "type": "stichera_block",
                        "source": source,
                        "st_type": st_type,
                        "qty": qty,
                        "note": f"Sing {qty} Stichera from {humanized_base} (propers missing)"
                    })

            # Glory / Both Now
            eoth_tones = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII", 8: "VIII", 9: "V", 10: "VI", 11: "VIII"}
            rom_nums = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII", 8: "VIII", 9: "IX", 10: "X", 11: "XI"}
            eoth_num = context.get("eothinon_number") or context.get("eothinon") or 1
            eoth_rom = rom_nums.get(eoth_num, str(eoth_num))
            eoth_tone_rom = eoth_tones.get(eoth_num, "I")
            if stack_recipe.get("extra_samohlasen_note"):
                items.append({
                    "type": "fixed_ref",
                    "ref_key": "triodion.praises_extra_samohlasen",
                    "rubric_note": stack_recipe["extra_samohlasen_note"]
                })

            if stack_recipe.get("glory_both_now") and not stack_recipe.get("glory") and not stack_recipe.get("both_now"):
                gbn_key = stack_recipe["glory_both_now"]
                if gbn_key == "triodion.doxasticon":
                    items.append({
                        "type": "fixed_ref",
                        "ref_key": "glory_both_now_triodion_doxastikon",
                        "rubric_note": "Glory, Both now... Doxastikon from the Triodion"
                    })
                elif gbn_key in ("meeting_praises_doxastikon", "feast_doxastikon") or str(gbn_key).endswith("_praises_doxastikon"):
                    items.append({
                        "type": "fixed_ref",
                        "ref_key": "glory_both_now_feast_doxastikon",
                        "rubric_note": "Glory, Both now... Doxastikon of the Feast"
                    })
                else:
                    items.append({
                        "type": "fixed_ref",
                        "ref_key": f"glory_both_now_{gbn_key}",
                        "rubric_note": f"Glory, Both now... {gbn_key}"
                    })

            if stack_recipe.get("glory"):
                glory_key = stack_recipe["glory"]
                if glory_key == "saint_doxastikon":
                    s_name = "the Saint"
                    if context.get("saints"):
                        s0 = context["saints"][0]
                        s_name = s0.get("name") or s_name
                        if s0.get("title"):
                            s_name = f"{s0['title']} {s_name}"
                    items.append({
                        "type": "fixed_ref",
                        "ref_key": "glory_praises_doxastikon",
                        "rubric_note": f"Glory... Doxastikon of {s_name}"
                    })
                elif glory_key == "eothinon_gospel_sticheron":
                    items.append({
                        "type": "fixed_ref",
                        "ref_key": f"eothinon.praises_glory_gospel_{eoth_num}",
                        "rubric_note": f"Glory... Gospel Sticheron {eoth_rom} in Tone {eoth_tone_rom}"
                    })
                elif glory_key == "triodion.doxasticon":
                    items.append({
                        "type": "fixed_ref",
                        "ref_key": "glory_triodion_doxastikon",
                        "rubric_note": "Glory... Doxastikon from the Triodion"
                    })
                elif glory_key == "meeting_praises_doxastikon":
                    items.append({
                        "type": "fixed_ref",
                        "ref_key": "glory_feast_doxastikon",
                        "rubric_note": "Glory... Doxastikon of the Feast"
                    })
                elif glory_key == "triodion.doxasticon_repeat":
                    items.append({
                        "type": "fixed_ref",
                        "ref_key": glory_key,
                        "rubric_note": "Glory... we repeat the same Idiomelon from the Triodion"
                    })
                elif glory_key == "pentecostarion.samaritan.doxasticon":
                    items.append({
                        "type": "fixed_ref",
                        "ref_key": glory_key,
                        "rubric_note": "Glory... Doxastikon of the Samaritan Woman from the Pentecostarion"
                    })
                elif glory_key == "pentecostarion.blind_man.doxasticon":
                    items.append({
                        "type": "fixed_ref",
                        "ref_key": glory_key,
                        "rubric_note": "Glory... Doxastikon of the Blind Man from the Pentecostarion"
                    })
                elif glory_key == "pentecostarion.fathers.doxasticon":
                    items.append({
                        "type": "fixed_ref",
                        "ref_key": glory_key,
                        "rubric_note": "Glory... Doxastikon of the Holy Fathers from the Pentecostarion"
                    })
                else:
                    items.append({"type": "fixed_ref", "ref_key": f"glory_to_god", "rubric_note": "Glory..."})
                
            if stack_recipe.get("both_now"):
                both_now_key = stack_recipe["both_now"]
                if both_now_key == "feast_theotokion":
                    items.append({
                        "type": "fixed_ref",
                        "ref_key": "both_now_feast_theotokion",
                        "rubric_note": "Both now... Theotokion of the Feast"
                    })
                elif both_now_key == "forefeast_theotokion":
                    items.append({
                        "type": "fixed_ref",
                        "ref_key": "both_now_forefeast_theotokion",
                        "rubric_note": "Both now... Theotokion of the Forefeast"
                    })
                elif both_now_key == "most_blessed_art_thou":
                    items.append({
                        "type": "fixed_ref",
                        "ref_key": "horologion.most_blessed_art_thou",
                        "rubric_note": "Both now... Theotokion in Tone II ('Most blessed are you')"
                    })
                elif both_now_key == "theotokion_true_vine":
                    items.append({
                        "type": "fixed_ref",
                        "ref_key": "both_now_theotokion_true_vine",
                        "rubric_note": "Both now... Theotokion ('O Theotokos, thou art the true vine')"
                    })
                elif both_now_key == "triodion.theotokion":
                    items.append({
                        "type": "fixed_ref",
                        "ref_key": "both_now_triodion_theotokion",
                        "rubric_note": "Both now... Theotokion from the Triodion"
                    })
                else:
                    items.append({"type": "fixed_ref", "ref_key": f"now_and_ever", "rubric_note": "Now and ever..."})

        # 4. Sunday Fallback (Atomic Keys)
        elif is_sunday and group_type == "matins_praises":
            is_lord_feast = (
                context.get("feast_level") == "lord" or 
                context.get("dolnytsky_rank") == "LORD" or
                context.get("suppress_octoechos")
            )
            if is_lord_feast:
                items.append({
                    "type": "fixed_ref",
                    "ref_key": "glory_praises_feast_doxastikon",
                    "rubric_note": "Glory... Both now... Doxastikon of the Feast"
                })
            else:
                base_key = f"tone_{tone}.sun_matins.stichera_praises"
                source_data = self.get_text(base_key, context=context)
                if source_data and "_segments" in source_data:
                     for i, seg in enumerate(source_data["_segments"][:8]):
                         items.append({"type": "sticheron", "content": seg, "addr": f"{base_key}[{i}]"})
                
                eoth_tones = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII", 8: "VIII", 9: "V", 10: "VI", 11: "VIII"}
                rom_nums = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII", 8: "VIII", 9: "IX", 10: "X", 11: "XI"}
                eoth_num = context.get("eothinon_number")
                if eoth_num is not None:
                    eoth_rom = rom_nums.get(eoth_num, str(eoth_num))
                    eoth_tone_rom = eoth_tones.get(eoth_num, "I")
                    items.append({
                        "type": "fixed_ref",
                        "ref_key": f"eothinon.praises_glory_gospel_{eoth_num}",
                        "rubric_note": f"Glory... Gospel Sticheron {eoth_rom} in Tone {eoth_tone_rom}"
                    })
                else:
                    items.append({"type": "fixed_ref", "ref_key": "glory_praises_doxastikon", "rubric_note": "Glory... Doxastikon of the Feast"})
                
                tone_val = context.get("tone")
                if tone_val is not None:
                    items.append({
                        "type": "fixed_ref",
                        "ref_key": f"octoechos.praises_both_now_tone_{tone_val}",
                        "rubric_note": "Both now... Theotokion in Tone II ('Most blessed are you')"
                    })
                else:
                    items.append({"type": "fixed_ref", "ref_key": "both_now_feast_theotokion", "rubric_note": "Both now... Theotokion of the Feast"})

        return items

    # ========================================================================
    # LENTEN RESOLVER FUNCTIONS (Added 2026-02-06)
    # These functions handle special Lenten Matins elements
    # ========================================================================


    def resolve_dismissal_theotokion(self, context):
        """
        Dismissal Theotokion at Matins.
        Citation: Dolnytsky Part II — Theotokion Matrix.
        
        The Theotokion sung after the Dismissal Troparion at the end of Matins.
        Rules:
        1. Great Feasts: None (or Festal Theotokion).
        2. Vigil/Polyeleos/Great Doxology: Resurrectional Theotokion in the tone of the preceding Troparion.
        3. Six Stichera / Simple: Daily Theotokion of the current tone and day of week.
        4. Sunday: Resurrectional Theotokion of the tone of the week.
        """
        tone = context.get('tone', context.get('octoechos_tone', 1))
        day_of_week = context.get('day_of_week', 0)
        d_rank = context.get('dolnytsky_rank', '')
        rank = parse_rank_integer(context.get('rank', 5))
        
        # Map day of week to name
        day_names = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday']
        weekday = day_names[day_of_week] if day_of_week < len(day_names) else 'monday'
        
        is_fore_after = bool(
            context.get("is_afterfeast") or
            context.get("is_forefeast") or
            context.get("is_fore_or_afterfeast") or
            context.get("period") in ("afterfeast", "forefeast")
        )
        if is_fore_after and day_of_week != 0:
            # Dolnytsky Part I Line 204:
            # "In the Fore- and Afterfeast the Theotokion is not taken, but instead of it the troparion of the Feast is sung."
            return None

        # 1. Great Feast: Festal Theotokion (if Theotokos feast) or no separate Theotokion
        if d_rank in ("LORD", "THEOTOKOS", "MOG") or rank == 1:
            feast_id = context.get('feast_id', '')
            return {
                "type": "festal_dismissal_theotokion",
                "ref_key": f"menaion.{feast_id}.dismissal_theotokion",
                "tone": tone,
                "rubric_note": "Great Feast Dismissal Theotokion"
            }
        
        # 2. Sunday: Resurrectional Theotokion of the tone
        if day_of_week == 0 or context.get('is_sunday_vigil'):
            return {
                "type": "sunday_dismissal_theotokion",
                "ref_key": f"octoechos.dismissal_theotokion.sunday.tone_{tone}",
                "tone": tone,
                "rubric_note": f"Resurrectional Theotokion (Tone {tone})"
            }

        # 3. Vigil, Polyeleos, Great Doxology on Weekday (Rank 2, 3, 4)
        # Uses Resurrectional Theotokion in the tone of the Saint's Troparion
        rank_id = self._get_rank_id(context)
        if rank <= 4 and rank_id not in ("rank_simple_6", "rank_simple_4", "rank_doxology"):
            saints = context.get("saints", [])
            saint_tone = saints[0].get("tone", 1) if saints else tone
            return {
                "type": "resurrectional_dismissal_theotokion",
                "ref_key": f"octoechos.dismissal_theotokion.sunday.tone_{saint_tone}",
                "tone": saint_tone,
                "rubric_note": f"Resurrectional Theotokion in Tone of Saint (Tone {saint_tone})"
            }

        # 4. Six Stichera / Simple Rank Weekday (Rank 5, 6)
        # Uses the Daily Dismissal Theotokion based on Tone of the Week and Day of Week
        
        # For weekday saints without polyeleos/vigil, use the tone of the saint's troparion
        theotokion_tone = tone
        if rank_id in ("rank_simple_6", "rank_simple_4", "rank_doxology"):
            saints = context.get("saints", [])
            if saints:
                theotokion_tone = saints[0].get("tone") or saints[0].get("troparion_tone") or tone
        
        # Exception for Wednesday and Friday: Stavrotheotokion
        if day_of_week in [3, 5] and not context.get("is_lent"):
            return {
                "type": "weekday_dismissal_stavrotheotokion",
                "ref_key": f"horologion.theotokion_dismissal.tone_{theotokion_tone}.{weekday}",
                "day_of_week": day_of_week,
                "tone": theotokion_tone,
                "rubric_note": f"Dismissal Stavrotheotokion (Tone {theotokion_tone}, {weekday.capitalize()})"
            }

        # Normal Daily Theotokion
        return {
            "type": "weekday_dismissal_theotokion",
            "ref_key": f"horologion.theotokion_dismissal.tone_{theotokion_tone}.{weekday}",
            "day_of_week": day_of_week,
            "tone": theotokion_tone,
            "rubric_note": f"Dismissal Theotokion (Tone {theotokion_tone}, {weekday.capitalize()})"
        }


    # =========================================================================
    # MISSING LENTEN HOOKS (Added Fix 2026-02-06)
    # =========================================================================


    @liturgical_source(dolnytsky="Dolnytsky_Typikon_Master.md:1.1,L244-255")
    def resolve_service_type(self, context):
        """
        Gate 1: Service Structure Type
        """
        return {"scenario": self.identify_scenario(context), "paradigm": self.identify_paradigm(context)}


    @liturgical_source(dolnytsky="Dolnytsky_Typikon_Master.md:1.5.1,L683-693")
    def resolve_god_is_lord_tone(self, context):
        """
        Gate 2: God is the Lord Tone
        """
        if context.get('day_of_week') == 0:
            return context.get('tone', 1)
        # Fallback to saint tone or rank overrides
        return context.get('saint_tone', 1)


    @liturgical_source(dolnytsky="Dolnytsky_Typikon_Master.md:2.2,L717-748,L1025-1047")
    def calculate_canon_ratios(self, context):
        """
        Gate 6: Canon Math - Calculate troparion distribution.
        """
        overridden = context.get("variables", {}).get("matins_canon_distribution")
        if overridden:
            if isinstance(overridden, Mapping):
                dist = overridden.get("distribution") or overridden.get("canons") or []
                if not dist and overridden.get("source"):
                    dist = [{"source": overridden.get("source"), "type": overridden.get("type", "feast"), "qty": overridden.get("qty", overridden.get("total_count", 14))}]
            else:
                dist = overridden
            total = sum(d.get("qty", d.get("count", 0)) for d in dist) if isinstance(dist, (list, tuple)) else 14
            return {"total": total, "distribution": dist}

        day_of_week = context.get('day_of_week', 1)
        from engine.utils.type_utils import parse_rank_integer
        rank = parse_rank_integer(context.get('rank', 5))
        
        if day_of_week == 0:
            if rank == 1:
                return {"total": 16, "resurrection": 4, "feast": 12, "description": "Sunday + Great Feast"}
            elif rank <= 3:
                return {"total": 14, "resurrection": 4, "theotokos": 2, "saint": 8, "description": "Sunday + Polyeleos Saint"}
            elif rank == 4:
                return {"total": 14, "resurrection": 4, "cross_resurrection": 2, "theotokos": 2, "saint": 6, "description": "Sunday + Doxology Saint"}
            else:
                return {"total": 12, "resurrection": 4, "cross_resurrection": 2, "theotokos": 4, "saint": 2, "description": "Simple Sunday"}
        
        if rank <= 3:
            return {"total": 14, "octoechos": 6, "saint": 8, "description": "Weekday + Polyeleos Saint"}
        elif rank == 4:
            return {"total": 14, "octoechos": 8, "saint": 6, "description": "Weekday + Saint on 6"}
        else:
            return {"total": 14, "octoechos": 10, "saint": 4, "description": "Weekday + Simple Saint on 4"}


    @liturgical_source(dolnytsky="Dolnytsky_Typikon_Master.md:2.2,L717-748,L1025-1047")
    def resolve_canon_combination(self, context):
        """
        Gate 6: Resolves exact canons combined.
        """
        ratios = self.calculate_canon_ratios(context)
        return {"canons_combined": True, "ratios": ratios}


    @liturgical_source(dolnytsky="Dolnytsky_Typikon_Master.md:2.3,L735-738,L1097-1116")
    def get_katavasia(self, context):
        """
        Gate 7: Katavasia Selector
        Cites Dolnytsky Part V (Lines 244-273).
        """
        if hasattr(self, 'resolve_katavasia'):
            res = self.resolve_katavasia(context)
            if isinstance(res, Mapping):
                return res.get("katavasia_id") or res.get("id") or "katavasia_generic"
            if isinstance(res, str):
                return res
        return "katavasia_generic"


    @liturgical_source(dolnytsky="Dolnytsky_Typikon_Master.md:1.5.1,L744-755")
    def get_eothinon_exapostilarion(self, eothinon_num):
        """
        Gate 9: Fetch Exapostilarion for Eothinon number (1-11).
        """
        if eothinon_num < 1 or eothinon_num > 11:
            return None
        text_id = f"eothinon_{eothinon_num:02d}.exapostilarion"
        return self.get_text(text_id) if hasattr(self, 'get_text') else text_id


    @liturgical_source(dolnytsky="Dolnytsky_Typikon_Master.md:1.5.1,L744-755")
    def resolve_praises(self, context):
        """
        Gate 10: Praises & Emphasis
        """
        return {"stichera_included": True, "stack": getattr(self, 'resolve_praises_stack', lambda x: {})(context)}


    @liturgical_source(dolnytsky="Dolnytsky_Typikon_Master.md:1.5.1,L749-769")
    def get_eothinon_doxastikon(self, eothinon_num):
        """
        Gate 10: Fetch Praises Doxastikon for Eothinon number.
        """
        if eothinon_num < 1 or eothinon_num > 11:
            return None
        text_id = f"eothinon_{eothinon_num:02d}.doxastikon"
        return self.get_text(text_id) if hasattr(self, 'get_text') else text_id


    @liturgical_source(ordo="Ordo_Celebrationis_1996_CLEAN.md:L698-705,§92", dolnytsky="Dolnytsky_Typikon_Master.md:1.5.1,L755-765")
    def resolve_doxology(self, context):
        """
        Gate 11: Doxology logic and structural wrap.
        """
        mode = getattr(self, 'resolve_doxology_mode', lambda x: {})(context)
        return {"mode": mode, "doors_open": True, "choreography": "Doors opened, first deacon right, second left."}


    @liturgical_source(ordo="Ordo_Celebrationis_1996_CLEAN.md:L641-645,§83-§84", dolnytsky="Dolnytsky_Typikon_Master.md:1.2.2,L515-543")
    def resolve_dismissal(self, context):
        """
        Gate 12: Dismissal & Conclusion
        """
        return {"commemorations": ["saint", "day"], "doors_closed_after": True, "deacon_begins": "Wisdom!"}


    @liturgical_source(dolnytsky="Dolnytsky_Typikon_Master.md:1.2.2,L515-543")
    def resolve_dismissal_troparion(self, context):
        """
        Gate 12: Dismissal Troparion
        """
        return {"troparion": "resurrection_or_saint"}



    @liturgical_source(ordo="Ordo_Celebrationis_1996_CLEAN.md:L618-630,§79", dolnytsky="Dolnytsky_Typikon_Master.md:4.2.5,L8232-8300")
    def resolve_12_passion_gospels(self, context):
        """
        Passion Week: 12 Passion Gospels
        """
        # Intercept Matins logic and return 12 Gospel readings structure
        return {
            "type": "passion_matins",
            "gospels": [
                {"number": 1, "placement": "after_troparion", "toll": True},
                {"number": 2, "placement": "after_sessional_1"},
                {"number": 7, "placement": "after_beatitudes"},
                {"number": 8, "placement": "after_psalm_50"},
                {"number": 9, "placement": "after_exapostilarion"},
                {"number": 10, "placement": "after_praises"},
                {"number": 11, "placement": "after_let_us_complete"},
                {"number": 12, "placement": "after_aposticha"}
            ],
            "bells": "toll after each, clappers after 12th"
        }

    @liturgical_source(dolnytsky="Dolnytsky_Typikon_Master.md:1.2.1,L260-299")
    def check_service_type(self, context, type, rubrics=None):
        """
        Checks if the requested service type matches the context or rubrics variables.
        """
        target_type = type
        
        # Check in context first
        if target_type == "vigil":
            if context.get("is_vigil") or context.get("is_sunday_vigil"):
                return True
        
        # Check in rubrics variables/overrides
        if rubrics:
            variables = rubrics.get("variables", {})
            overrides = rubrics.get("overrides", {})
            
            # Check generic service_type
            if variables.get("service_type") == target_type or overrides.get("service_type") == target_type:
                return True
                
            # Check specific matins_type
            matins_type = variables.get("matins_type") or overrides.get("matins_type")
            if matins_type and target_type in matins_type:
                return True
                
            # Check vespers_type as vigil indicators
            vespers_type = variables.get("vespers_type") or overrides.get("vespers_type")
            if target_type == "vigil" and vespers_type and "vigil" in vespers_type:
                return True

        # Fallback context check
        if context.get("matins_type") == target_type:
            return True
            
        return False

    @liturgical_source(dolnytsky="Dolnytsky_Typikon_Master.md:1.5.1,L711-716,4.1.9,L7574-7615")
    def resolve_psalm_50_intercession(self, context, rubrics=None):
        """
        Resolves the intercession stichera/refrains after Psalm 50 in Matins.
        - Sunday / Great Feast (ordinary): Apostles / Theotokos / Jesus Risen
        - Lenten (Triodion period): Repentance / Salvation / Multitude of evil
        - Holy Week (Bridegroom Matins / Holy Week): Suppressed (no intercessions)
        """
        season_id = context.get("season_id", "") or context.get("season", "")
        pascha_off = context.get("pascha_offset")
        if season_id == "holy_week" or (pascha_off is not None and -6 <= pascha_off <= -1):
            return None

        is_lent = context.get("season") == "lent" or context.get("triodion_period") in ("lent", "triodion")
        
        if is_lent:
            return {
                "type": "lenten_psalm_50_intercession",
                "glory": {
                    "text": "Open to me the doors of repentance, O Giver of Life...",
                    "ref_key": "triodion.repentance_doors"
                },
                "both_now": {
                    "text": "Lead me on the paths of salvation, O Theotokos...",
                    "ref_key": "triodion.salvation_paths"
                },
                "sticheron": {
                    "text": "When I think of the multitude of evil things I have done...",
                    "ref_key": "triodion.multitude_evil"
                }
            }
        else:
            tone_val = context.get("tone")
            tone = tone_val if isinstance(tone_val, int) else 1
            return {
                "type": "standard_psalm_50_intercession",
                "glory": {
                    "text": "Through the prayers of the holy Apostles, O merciful One, blot out the multitude of our offenses.",
                    "ref_key": "horologion.prayers_apostles"
                },
                "both_now": {
                    "text": "Through the prayers of the Mother of God, O merciful One, blot out the multitude of our offenses.",
                    "ref_key": "horologion.prayers_theotokos"
                },
                "sticheron": {
                    "text": "Jesus, having risen from the tomb as He foretold, has given us eternal life and great mercy.",
                    "ref_key": f"octoechos.sticheron_gospel.tone_{tone}"
                }
            }

    def resolve_gradual(self, context, rubrics=None):
        """
        Resolves the gradual antiphons (Anabathmoi) for Matins.
        """
        res = self.resolve_graduals(context)
        return {
            "type": "gradual",
            "anabathmoi": res.get("anabathmoi"),
            "hypakoe_slot": res.get("hypakoe_slot")
        }

    def resolve_matins_prokeimenon(self, context, rubrics=None):
        """
        Resolves the Matins Prokeimenon.
        """
        tone_val = context.get("tone")
        tone = tone_val if isinstance(tone_val, int) else 1
        sunday_prokeimena = {
            1: {"tone": 1, "text": "Arise, Lord, help us, and redeem us for Thy mercy's sake"},
            2: {"tone": 2, "text": "Arise, O Lord my God, in the precept which Thou hast commanded"},
            3: {"tone": 3, "text": "Say among the nations: The Lord is King!"},
            4: {"tone": 4, "text": "Arise, O Lord, help us, and deliver us for Thy name's sake"},
            5: {"tone": 5, "text": "Arise, O Lord my God, let Thy hand be raised, for Thou reignest forever"},
            6: {"tone": 6, "text": "O Lord, stir up Thy strength, and come to save us"},
            7: {"tone": 7, "text": "Arise, O Lord my God, let Thy hand be raised, forget not Thy poor forever"},
            8: {"tone": 8, "text": "The Lord shall reign forever, thy God, O Zion, unto all generations"}
        }
        
        feast_prok = None
        if rubrics:
            feast_prok = rubrics.get("variables", {}).get("matins_prokeimenon") or rubrics.get("overrides", {}).get("matins_prokeimenon")
            
        if feast_prok:
            if isinstance(feast_prok, Mapping):
                return feast_prok
            safe_tone = tone_val if isinstance(tone_val, int) else 4
            return {"tone": safe_tone, "text": str(feast_prok)}

        has_poly = (
            context.get("has_polyeleos")
            or (rubrics and rubrics.get("variables", {}).get("has_polyeleos"))
            or "POL" in str(context.get("rank_code", ""))
            or context.get("rank") in (1, 2, 3, "rank_polyeleos", "rank_vigil")
            or (rubrics and rubrics.get("variables", {}).get("rank") in (1, 2, 3, "rank_polyeleos", "rank_vigil"))
        )
        is_fore_or_after = bool(
            context.get("is_fore_or_afterfeast")
            or context.get("is_afterfeast")
            or context.get("is_forefeast")
            or context.get("is_apodosis")
            or context.get("triodion_period") in ("forefeast", "afterfeast", "apodosis")
            or context.get("dolnytsky_rank") in ("forefeast", "afterfeast", "apodosis")
        )
        has_poly_saint = (
            context.get("has_polyeleos")
            or (rubrics and rubrics.get("variables", {}).get("has_polyeleos"))
            or "POL" in str(context.get("rank_code", ""))
            or context.get("rank") in (2, 3, "rank_polyeleos", "rank_vigil")
            or (rubrics and rubrics.get("variables", {}).get("rank") in (2, 3, "rank_polyeleos", "rank_vigil"))
        )
        # Automatic Theotokos Feast Matins Prokeimenon (Dolnytsky §2.10:1390, §2.12:1464, §3.2.1:2322)
        # Note: On Sundays during an Afterfeast, the Sunday Resurrection Prokeimenon of the Tone governs (Dolnytsky §2.13:1499)
        # On Weekday Afterfeast with Polyeleos saint, the Saint governs (Dolnytsky §2.16:1634, §3.3.3:2280)
        is_theotokos_feast = (
            (context.get("day_of_week", 0) != 0 or not is_fore_or_after)
            and not (is_fore_or_after and has_poly_saint)
            and (
                context.get("feast_level") == "theotokos"
                or context.get("dolnytsky_rank") in ("THEOTOKOS", "MOG")
                or "theotokos" in str(context.get("feast_id", "")).lower()
                or "theotokos" in str(context.get("feast_name", "")).lower()
                or (rubrics and "theotokos" in str(rubrics.get("variables", {}).get("title_key", "")).lower())
                or (rubrics and "theotokos" in str(rubrics.get("variables", {}).get("rank", "")).lower())
            )
        )
        if is_theotokos_feast:
            return {
                "tone": 4,
                "text": "Hear, O daughter, and see, and incline your ear; forget your people and your father's house",
                "verse": "My heart overflows with a good theme; I address my verses to the king",
            }

        if context.get("day_of_week", 0) != 0 and (context.get("feast_level") not in ("lord", "theotokos") or has_poly):
            saints = context.get("saints", [])
            if saints and isinstance(saints[0], Mapping):
                s0 = saints[0]
                s_meta = f"{s0.get('title', '')} {s0.get('category', '')} {s0.get('name', '')}".lower()
                if "apostle" in s_meta or "evangelist" in s_meta:
                    return {
                        "tone": 8,
                        "text": "Their proclamation has gone out into all the earth, and their words to the ends of the universe",
                        "verse": "The heavens declare the glory of God, and the firmament proclaims the work of His hands",
                    }
                if "forerunner" in s_meta or "baptist" in s_meta:
                    return {
                        "tone": 7,
                        "text": "The righteous man shall rejoice in the Lord, and shall hope in Him",
                        "verse": "Hear my voice, O God, when I pray to You",
                    }
                if "martyr" in s_meta or "great-martyr" in s_meta or "great martyr" in s_meta:
                    return {
                        "tone": 4,
                        "text": "God is wonderful in His saints, the God of Israel",
                        "verse": "In the congregations bless God, the Lord from the fountains of Israel",
                    }
                if "hierarch" in s_meta and "hieromartyr" not in s_meta:
                    return {
                        "tone": 1,
                        "text": "My mouth shall speak wisdom, and the meditation of my heart shall be understanding",
                        "verse": "Hear this, all you nations; give ear, all you inhabitants of the world",
                    }
                return {
                    "tone": 7,
                    "text": "Precious in the sight of the Lord is the death of His saints",
                    "verse": "What shall I render to the Lord for all that He has rendered to me?",
                }
            
        return sunday_prokeimena.get(tone, {"tone": tone, "text": f"Resurrectional Prokeimenon of Tone {tone}"})
