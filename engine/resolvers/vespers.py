from collections.abc import Mapping
from engine.core import liturgical_source
from engine.utils.type_utils import parse_rank_integer
"""
Ruthenian Engine - VespersMixin
Extracted from ruthenian_engine.py during Phase 1 modularization.
"""

import json
import logging
import os
import re
from datetime import date, timedelta

logger = logging.getLogger(__name__)
import copy


class VespersMixin:

    """Mixin providing vespers methods for RuthenianEngine."""


    def resolve_evening_service_type(self, context):
        """
        Determines the main evening service type.
        Standard: 'great_vespers' or 'daily_vespers'.
        Hybrid: 'vesperal_liturgy_basil' or 'vesperal_liturgy_chrysostom'.
        """
        # First, check overrides and variables for explicit vesperal liturgies
        overrides = context.get("overrides", {})
        variables = context.get("variables", {})
        liturgy = overrides.get("liturgy_type") or variables.get("liturgy_type") or ""
        
        if "vesperal" in liturgy or "merge_logic" in liturgy:
            if "basil" in liturgy or context.get("liturgy_type") == "basil" or context.get("pascha_offset") == -1:
                return "vesperal_liturgy_basil"
            if "chrysostom" in liturgy or context.get("liturgy_type") == "chrysostom" or context.get("pascha_offset") == -2:
                return "vesperal_liturgy_chrysostom"
            return "vesperal_liturgy_basil"

        # 1. Check for specific dates (Theophany Eve, Nativity Eve)
        # Note: context['date'] is a string "YYYY-MM-DD"
        day_of_week = context.get("day_of_week")
        
        if context.get("date", "").endswith("-01-05"):
            if day_of_week in [0, 6]:
                return "great_vespers_simple"
            return "vesperal_liturgy_basil"
            
        if context.get("date", "").endswith("-12-24"):
            if day_of_week in [0, 6]:
                return "great_vespers_simple"
            return "vesperal_liturgy_basil"
            
        # 3. Holy Saturday (Vespers + Basil Liturgy) vs Pascha (Paschal Vespers)
        t_period = context.get("triodion_period", "")
        if t_period == "holy_saturday":
             return "vesperal_liturgy_basil"
        
        if t_period in ["pascha", "bright_week"]:
             return "paschal_vespers"

        # 2. Check Rubrics or Next Day Rank
        rank_val = context.get("rank")
        if rank_val is None:
            rank_val = self.calculate_rank(context)
        rank = parse_rank_integer(rank_val)
        
        day = context.get("day_of_week")
        
        has_poly = context.get("has_polyeleos") is not False and context.get("variables", {}).get("has_polyeleos") is not False
        if rank <= 3 and (has_poly or rank <= 2): 
            return "great_vespers_vigil" if context.get("is_vigil") else "great_vespers_simple"
            
        if day == 0: 
            # Sunday (Sat Eve) - Default to Vigil if not specified? 
            # Actually, standard parish practice is often Great Vespers without Litiya/Vigil.
            # But the "Type" is Great Vespers.
            return "great_vespers_vigil" if context.get("is_vigil") else "great_vespers_simple"
            
        if context.get("is_vigil"): 
            return "great_vespers_vigil"
            
        return "daily_vespers"


    def _saint_has_appointed_doxastikon(self, saint, context):
        if not saint:
            return False
        if saint.get("has_doxastikon"):
            return True
        rank = parse_rank_integer(saint.get("rank", 5))
        if rank <= 3:
            return True
        rank_code = str(saint.get("rank_code", "")).strip()
        if rank_code in ("[GT DOX]", "[4 A+G]", "[6 SM]", "[DOX]"):
            return True
        if context.get("variables", {}).get("doxology_type") == "great_doxology":
            return True
        if context.get("has_polyeleos"):
            return True
        return False


    def _saint_has_vespers_aposticha_doxastikon(self, saint, context):
        if not saint:
            return False
        if saint.get("has_vespers_aposticha_doxastikon") is False or context.get("has_vespers_aposticha_doxastikon") is False:
            return False
        if saint.get("has_vespers_aposticha_doxastikon") is True:
            return True
        if saint.get("has_doxastikon"):
            return True
        rank = parse_rank_integer(saint.get("rank", 5))
        if rank <= 3:
            return True
        rank_code = str(saint.get("rank_code") or context.get("dolnytsky_rank_code") or "").strip()
        if rank_code in ("[VIGIL]", "[POL]", "[GT DOX]", "[6 SM]", "[DOX]"):
            return True
        if context.get("variables", {}).get("doxology_type") == "great_doxology":
            return True
        if context.get("has_polyeleos"):
            return True
        return False


    def resolve_vespers_stichera(self, context):
        """
        Determines the Vespers Stichera distribution using the unified General Cases.
        Replaces legacy logic from 04_logic_vespers.json.
        """
        if context.get("is_small_vespers"):
            return self.resolve_small_vespers_stichera(context)

        overridden_dist = (
            context.get("vespers_stichera_distribution")
            or context.get("variables", {}).get("vespers_stichera_distribution")
            or context.get("lord_i_call_stichera_distribution")
            or context.get("variables", {}).get("lord_i_call_stichera_distribution")
        )
        if overridden_dist and isinstance(overridden_dist, Mapping):
            vespers_logic = overridden_dist
            count = vespers_logic.get("total_count", 0)
            if "logic_switch" in vespers_logic:
                s_count = len(context.get("saints", []))
                switch_key = "1_saint"
                if s_count >= 2:
                    switch_key = "2_saints"
                else:
                    rank_id = self._get_rank_id(context)
                    if rank_id == "rank_doxology" or (rank_id == "rank_simple_6" and not (context.get("is_forefeast") or context.get("is_afterfeast") or context.get("is_fore_or_afterfeast") or context.get("period") in ("forefeast", "afterfeast"))):
                        switch_key = "saint_on_6_doxology" if "saint_on_6_doxology" in vespers_logic["logic_switch"] else "saint_on_6"
                sub_rule = vespers_logic["logic_switch"].get(switch_key, vespers_logic["logic_switch"].get("1_saint", {}))
                dist = sub_rule.get("distribution", [])
            else:
                dist = vespers_logic.get("distribution", [])
                if not dist and vespers_logic.get("source") and count > 0:
                    dist = [{"source": vespers_logic.get("source"), "type": vespers_logic.get("type", "feast"), "qty": count}]
                if (
                    len(dist) == 1
                    and dist[0].get("source") == "menaion"
                    and dist[0].get("type") == "saint"
                    and dist[0].get("qty") == 6
                    and len(context.get("saints", [])) >= 2
                    and 0 < context.get("day_of_week", 0) <= 5
                    and context.get("dolnytsky_rank_code") in ("[4 TR]", "[4 A+G]", "[4 NO]")
                    and not (
                        context.get("is_fore_or_afterfeast")
                        or context.get("is_afterfeast")
                        or context.get("is_forefeast")
                        or context.get("is_apodosis")
                    )
                ):
                    dist = [
                        {"source": "menaion", "type": "saint_1", "qty": 3},
                        {"source": "menaion", "type": "saint_2", "qty": 3},
                    ]
            glory = vespers_logic.get("glory")
            both_now = vespers_logic.get("both_now")
            glory_both_now = vespers_logic.get("glory_both_now")
            if glory_both_now:
                if glory is None:
                    glory = glory_both_now
                if both_now is None:
                    both_now = glory_both_now
            
            if glory is None or both_now is None:
                base_context = context.copy()
                base_context.pop("season_id", None)
                base_context.pop("pascha_offset", None)
                base_case = self._get_base_general_case(base_context)
                if base_case:
                    base_vespers = base_case.get("variables", {}).get("vespers_stichera_distribution", {})
                    if glory is None:
                        glory = base_vespers.get("glory")
                    if both_now is None:
                        both_now = base_vespers.get("both_now")
            
            if glory is None:
                glory = "saint_doxastikon_if_present"
            if context.get("day_of_week") == 0:
                both_now = f"octoechos.dogmatikon_tone_{context.get('tone', 1)}"
            elif 60 <= context.get("pascha_offset", -100) <= 67 and context.get("is_afterfeast"):
                both_now = "pentecostarion.eucharist.vespers.theotokion_lord_i_call"
            elif context.get("is_fore_or_afterfeast") or context.get("is_afterfeast"):
                both_now = "feast_theotokion"
            elif both_now is None:
                day_of_week = context.get("day_of_week", 0)
                is_lord_or_theotokos = (
                    context.get("dolnytsky_rank") in ("LORD", "THEOTOKOS")
                    or context.get("feast_level") in ("lord", "theotokos")
                    or context.get("rank") == 1
                    or context.get("variables", {}).get("suppress_octoechos")
                )
                if is_lord_or_theotokos and day_of_week != 0:
                    both_now = "feast_theotokion"
                elif day_of_week == 0 or context.get("is_sunday_vigil"):
                    both_now = "dogmatikon_current_tone"
                elif day_of_week in (3, 5):
                    both_now = "stavrotheotokion"
                else:
                    both_now = "theotokion_daily"
            
            day_of_week = context.get("day_of_week", 0)
            if both_now == "theotokion_daily" and day_of_week in (3, 5):
                both_now = "stavrotheotokion"
            
            def resolve_hymn_key(key, context):
                if key == "dogmatikon_tone_week" or key == "dogmatikon_current_tone":
                    tone = context.get("tone", 1)
                    return f"octoechos.dogmatikon_tone_{tone}"
                if key == "theotokion_daily":
                     if 60 <= context.get("pascha_offset", -100) <= 67 and context.get("is_afterfeast"):
                          return "pentecostarion.eucharist.vespers.theotokion_lord_i_call"
                     return "octoechos.theotokion_daily"
                if key in ("cross_doxastikon", "cross_praises_doxastikon"):
                     return "menaion.cross.doxastikon"
                if (key == "saint" or key in ("saint_doxastikon_if_present", "saint_doxastikon_if_appointed", "saint_doxastikon")):
                     saints_list = context.get("saints", [])
                     is_wk_fore_after = (
                         0 < context.get("day_of_week", 0) <= 6
                         and (
                             context.get("is_forefeast")
                             or context.get("is_afterfeast")
                             or context.get("is_fore_or_afterfeast")
                             or context.get("period") in ("forefeast", "afterfeast")
                         )
                     )
                     rank_id_cur = self._get_rank_id(context)
                     if is_wk_fore_after and len(saints_list) >= 2 and rank_id_cur not in ("rank_doxology", "rank_polyeleos", "rank_vigil") and key != "saint":
                          return "(No Saint Doxastikon)"
                     if context.get("saints"):
                          s = context["saints"][0]
                          if key == "saint" or self._saint_has_appointed_doxastikon(s, context):
                               return f"menaion.{s.get('id')}.glory"
                     return "menaion.general.doxastikon" if key == "saint" else "(No Saint Doxastikon)"
                if key in ("saint_doxastikon_if_appointed_else_feast", "saint_doxastikon_if_appointed_else_forefeast"):
                     saints_list = context.get("saints", [])
                     rank_id_cur = self._get_rank_id(context)
                     if len(saints_list) >= 2 and rank_id_cur not in ("rank_doxology", "rank_polyeleos", "rank_vigil"):
                          return "menaion.feast.doxastikon" if "feast" in key else "menaion.forefeast.doxastikon"
                     if context.get("saints") and self._saint_has_appointed_doxastikon(context["saints"][0], context):
                          return f"menaion.{context['saints'][0].get('id')}.glory"
                     return "menaion.feast.doxastikon" if "feast" in key else "menaion.forefeast.doxastikon"
                if key == "feast_doxastikon":
                     return "menaion.feast.doxastikon"
                if key == "feast_theotokion":
                     return "menaion.feast.theotokion"
                if key == "forefeast_theotokion":
                     return "menaion.forefeast.theotokion"
                return key

            def expand_distribution(dist_list, context):
                 expanded = []
                 tone = context.get("tone", 1)
                 for group in dist_list:
                      source = group.get("source", group.get("type", "unknown"))
                      qty = group.get("qty", group.get("count", 0))
                      if 60 <= context.get("pascha_offset", -100) <= 67 and group.get("type") == "feast":
                           group["source"] = "triodion"
                           for i in range(1, qty + 1):
                                expanded.append("pentecostarion.eucharist.vespers.stichera_lord_i_call")
                      elif source == "octoechos" or source == "resurrection":
                           dow_val = context.get("day_of_week", 0)
                           is_res = (dow_val == 0 or source == "resurrection" or group.get("type") == "resurrection")
                           for i in range(1, qty + 1):
                                if is_res:
                                     expanded.append(f"octoechos.tone_{tone}.res_{i}")
                                else:
                                     expanded.append(f"octoechos.tone_{tone}.weekday_{dow_val}_stichera_{i}")
                      elif source == "menaion" or source == "saint":
                           g_type = str(group.get("type", "")).lower()
                           if "feast" in g_type or "afterfeast" in g_type or "forefeast" in g_type:
                               f_id = context.get("feast_id") or "feast"
                               for i in range(1, qty + 1):
                                   expanded.append(f"menaion.{f_id}.stichera_{i}")
                           else:
                               s_id = "saint"
                               saints_list = context.get("saints", [])
                               if saints_list:
                                   s2_matched = False
                                   if len(saints_list) >= 2:
                                       s2_id = str(saints_list[1].get("id", "")).lower()
                                       s2_name = str(saints_list[1].get("name", "")).lower()
                                       if "2" in g_type or (g_type and (g_type in s2_id or g_type in s2_name)):
                                           s_id = saints_list[1].get("id", "saint_2")
                                           s2_matched = True
                                   if not s2_matched:
                                       s_id = saints_list[0].get("id", "saint")
                               for i in range(1, qty + 1):
                                   expanded.append(f"menaion.{s_id}.stichera_{i}")
                      elif source == "triodion":
                           for i in range(1, qty + 1):
                                expanded.append(f"triodion.stichera_{i}")
                      else:
                           for i in range(1, qty + 1):
                                expanded.append(f"{source}.stichera_{i}")
                 return expanded

            resolved_glory = resolve_hymn_key(glory, context)
            if resolved_glory == "(No Saint Doxastikon)" and (context.get("day_of_week") == 0 or context.get("is_sunday_vigil")) and context.get("pascha_offset") is not None:
                resolved_glory = "triodion.doxasticon"

            resolved_both_now = resolve_hymn_key(both_now, context)
            if (not resolved_both_now or resolved_both_now == "None") and (context.get("day_of_week") == 0 or context.get("is_sunday_vigil")):
                resolved_both_now = f"octoechos.dogmatikon_tone_{context.get('tone', 1)}"

            expanded_items = expand_distribution(dist, context)

            res_dict = {
                "total_count": count,
                "distribution": dist,
                "items": expanded_items,
                "glory": resolved_glory,
                "both_now": resolved_both_now,
                "case_id": "overridden_collision"
            }
            if glory_both_now:
                res_dict["glory_both_now"] = resolve_hymn_key(glory_both_now, context)
            return res_dict

        # RULE: Lenten Sunday Evening Override
        # Citation: Dolnytsky Part IV (2nd and 5th Sunday Evening Vespers rubrics)
        # Even Sundays (2nd, 4th): 6 Octoechos + 4 Menaion
        # Odd Sundays (1st, 3rd, 5th): 4 Octoechos (Penitential) + 3 Triodion + 3 Menaion
        if context.get("is_lent") and context.get("day_of_week") == 0:
            offset = context.get("pascha_offset", 0)
            is_odd = offset in [-42, -28, -14]
            if is_odd:
                return {
                    "total": 10,
                    "counts": [
                        {"type": "octoechos", "subtype": "penitential", "qty": 4},
                        {"type": "triodion", "qty": 3},
                        {"type": "menaion", "qty": 3}
                    ],
                    "both_now": "menaion.theotokion"
                }
            else:
                return {
                    "total": 10,
                    "counts": [
                        {"type": "octoechos", "subtype": "resurrection", "qty": 6},
                        {"type": "menaion", "qty": 4}
                    ],
                    "both_now": "octoechos.dogmatikon"
                }

        # FIX: For Saturday Vigil, use Sunday's stichera distribution (10 stichera)
        # Citation: Dolnytsky_Typikon_Master.md:2.1.3.7
        lookup_context = context.copy()
        if context.get("is_sunday_vigil") and context.get("day_of_week") == 6:
            lookup_context["day_of_week"] = 0  # Pretend it's Sunday for case matching
            
        case_def = self.resolve_general_case(lookup_context)
        if not case_def:
            # Fallback to legacy behavior if no case matches
            return {"total": 6, "counts": [{"type": "octoechos", "qty": 3}, {"type": "saint", "qty": 3}]}
            
        # Helper to resolve dynamic keys
        def resolve_hymn_key(key, context):
            if key == "dogmatikon_tone_week" or key == "dogmatikon_current_tone":
                tone = context.get("tone", 1)
                return f"octoechos.dogmatikon_tone_{tone}"
            if key == "theotokion_daily":
                 if 60 <= context.get("pascha_offset", -100) <= 67 and context.get("is_afterfeast"):
                      return "pentecostarion.eucharist.vespers.theotokion_lord_i_call"
                 return "octoechos.theotokion_daily"
            if (key == "saint" or key in ("saint_doxastikon_if_present", "saint_doxastikon_if_appointed", "saint_doxastikon")):
                 if context.get("saints"):
                      s = context["saints"][0]
                      if key == "saint" or self._saint_has_appointed_doxastikon(s, context):
                           return f"menaion.{s.get('id')}.glory"
                 # Fallback if no saint or saint has no appointed doxastikon
                 return "menaion.general.doxastikon" if key == "saint" else "(No Saint Doxastikon)"
            if key in ("saint_doxastikon_if_appointed_else_feast", "saint_doxastikon_if_appointed_else_forefeast"):
                 if context.get("saints") and self._saint_has_appointed_doxastikon(context["saints"][0], context):
                      return f"menaion.{context['saints'][0].get('id')}.glory"
                 return "menaion.feast.doxastikon" if "feast" in key else "menaion.forefeast.doxastikon"
            if key == "feast_doxastikon":
                 return "menaion.feast.doxastikon"
            if key == "feast_theotokion":
                 return "menaion.feast.theotokion"
            if key == "forefeast_theotokion":
                 return "menaion.forefeast.theotokion"
            return key

        # Helper to expand counts to items
        def expand_distribution(dist_list, context):
             expanded = []
             tone = context.get("tone", 1)
             
             for group in dist_list:
                  source = group.get("source", group.get("type", "unknown"))
                  qty = group.get("qty", group.get("count", 0))
                  
                  if 60 <= context.get("pascha_offset", -100) <= 67 and group.get("type") == "feast":
                       group["source"] = "triodion"
                       for i in range(1, qty + 1):
                            expanded.append("pentecostarion.eucharist.vespers.stichera_lord_i_call")
                  elif source == "octoechos" or source == "resurrection":
                       # Generate IDs: octoechos.tone_X.res_1 ... res_N
                       for i in range(1, qty + 1):
                            expanded.append(f"octoechos.tone_{tone}.res_{i}")
                  elif source == "menaion" or source == "saint":
                       g_type = str(group.get("type", "")).lower()
                       s_id = "saint"
                       saints_list = context.get("saints", [])
                       if saints_list:
                           s2_matched = False
                           if len(saints_list) >= 2:
                               s2_id = str(saints_list[1].get("id", "")).lower()
                               s2_name = str(saints_list[1].get("name", "")).lower()
                               if "2" in g_type or (g_type and (g_type in s2_id or g_type in s2_name)):
                                   s_id = saints_list[1].get("id", "saint_2")
                                   s2_matched = True
                           if not s2_matched:
                               s_id = saints_list[0].get("id", "saint")
                       for i in range(1, qty + 1):
                            expanded.append(f"menaion.{s_id}.stichera_{i}")
                  elif source == "triodion":
                       # Specific logic needed for Triodion, placeholder for now
                       for i in range(1, qty + 1):
                            expanded.append(f"triodion.stichera_{i}")
                  else:
                       # Generic fill
                       for i in range(1, qty + 1):
                            expanded.append(f"{source}.stichera_{i}")
             return expanded

        vespers_logic = case_def.get("variables", {}).get("vespers_stichera_distribution", {})
        if not isinstance(vespers_logic, Mapping):
            vespers_logic = {}
    
        # BUG-1 FIX: If matched case (typically Triodion overlay) has no vespers_stichera_distribution,
        # fall back to the base general case for this day type.
        # Citation: Dolnytsky Part II — Triodion Sundays follow the Sunday paradigm (Case 01) for
        # stichera structure, with Triodion-specific text overlays.
        if not vespers_logic or vespers_logic.get("total_count", 0) == 0:
            base_context = context.copy()
            # Remove season_id to prevent Triodion cases from matching again
            base_context.pop("season_id", None)
            base_context.pop("pascha_offset", None)
            base_case = self._get_base_general_case(base_context)
            if base_case:
                vespers_logic = base_case.get("variables", {}).get("vespers_stichera_distribution", {})
    
        count = vespers_logic.get("total_count", 0)
        dist = []
        glory = vespers_logic.get("glory")
        both_now = vespers_logic.get("both_now")

        # BUG-3 FIX: If glory/both_now are missing even though distribution exists,
        # inherit them from the base general case.
        # Citation: Dolnytsky Part II — During Triodion Sundays, the Dogmatikon and
        # Glory/Both Now assignments follow the standard Sunday paradigm.
        if glory is None or both_now is None:
            base_context = context.copy()
            base_context.pop("season_id", None)
            base_context.pop("pascha_offset", None)
            base_case = self._get_base_general_case(base_context)
            if base_case:
                base_vespers = base_case.get("variables", {}).get("vespers_stichera_distribution", {})
                if glory is None:
                    glory = base_vespers.get("glory")
                if both_now is None:
                    both_now = base_vespers.get("both_now")
        
        # Absolute fallback: if still None after all lookups, use safe Dolnytsky defaults
        if glory is None:
            glory = "saint_doxastikon_if_present"
        if both_now is None:
            day_of_week = context.get("day_of_week", 0)
            if day_of_week == 0 or context.get("is_sunday_vigil"):
                both_now = "dogmatikon_current_tone"
            else:
                both_now = "theotokion_daily"

        day_of_week = context.get("day_of_week", 0)
        if both_now == "theotokion_daily" and day_of_week in (3, 5):
            both_now = "stavrotheotokion"

    
        # Check for Logic Switch
        if "logic_switch" in vespers_logic:
            s_count = len(context.get("saints", []))
            switch_key = "1_saint"
            if s_count >= 2: 
                switch_key = "2_saints"
            else:
                rank_id = self._get_rank_id(context)
                if rank_id == "rank_doxology" or (rank_id == "rank_simple_6" and not (context.get("is_forefeast") or context.get("is_afterfeast") or context.get("is_fore_or_afterfeast") or context.get("period") in ("forefeast", "afterfeast"))):
                    switch_key = "saint_on_6_doxology"
        
            sub_rule = vespers_logic["logic_switch"].get(
                switch_key,
                vespers_logic["logic_switch"].get("1_saint", next(iter(vespers_logic["logic_switch"].values())) if vespers_logic["logic_switch"] else {})
            )
            dist = sub_rule.get("distribution", [])
        else:
            dist = vespers_logic.get("distribution", [])

        # RESOLVE
        resolved_glory = resolve_hymn_key(glory, context)
        if resolved_glory == "(No Saint Doxastikon)" and (context.get("day_of_week") == 0 or context.get("is_sunday_vigil")) and context.get("pascha_offset") is not None:
            resolved_glory = "triodion.doxasticon"

        resolved_both_now = resolve_hymn_key(both_now, context)
        if context.get("day_of_week") == 0:
            resolved_both_now = f"octoechos.dogmatikon_tone_{context.get('tone', 1)}"
        elif 60 <= context.get("pascha_offset", -100) <= 67 and context.get("is_afterfeast"):
            resolved_both_now = "pentecostarion.eucharist.vespers.theotokion_lord_i_call"
        elif context.get("is_fore_or_afterfeast") or context.get("is_afterfeast"):
            resolved_both_now = "feast_theotokion"

        expanded_items = expand_distribution(dist, context)

        return {
            "total_count": count,
            "distribution": dist, # Keep original structure for summary
            "items": expanded_items, # New detailed list
            "glory": resolved_glory,
            "both_now": resolved_both_now,
            "case_id": case_def.get("id")
        }


    def resolve_litya_content(self, context, rubrics=None):
        """
        Gap 1.2: Litiya Content Resolver.
        Citation: Dolnytsky Part II Lines 32-34, 225, 245.
        
        The Litiya (procession to narthex with prayers for the departed and 
        the living) occurs at All-Night Vigil and certain festal Vespers.
        
        Structure: Litiya Stichera → Litiya Prayer → Glory/Both now
        
        Returns:
            dict with stichera distribution and prayer text references.
        """
        rank = self._get_rank_id(context)
        period = context.get("period", "normal")
        is_vigil = rank in ("rank_vigil", "rank_vigil_lord")
        
        # Litiya only at Vigil services (or explicit override)
        if not is_vigil and not context.get("force_litiya"):
            return {"included": False, "reason": "No Litiya — not a Vigil service"}
        
        # Determine stichera source
        feast_level = context.get("feast_level", "unknown")
        stichera = []
        glory = None
        both_now = None
        
        if feast_level == "lord":
            # Great Feast of the Lord: all stichera from feast
            stichera = [
                {"source": "menaion", "type": "litiya_feast", "qty": 5,
                 "note": "Litiya stichera of the feast"}
            ]
            glory = "menaion.feast.litiya.glory"
            both_now = "menaion.feast.litiya.both_now"
            
        elif feast_level == "theotokos":
            # Great Feast of Theotokos: all from feast
            stichera = [
                {"source": "menaion", "type": "litiya_feast", "qty": 5}
            ]
            glory = "menaion.feast.litiya.glory"
            both_now = "menaion.feast.litiya.both_now"
            
        elif period in ("afterfeast",) and is_vigil:
            # Vigil Saint during Afterfeast: saint + feast stichera
            stichera = [
                {"source": "menaion", "type": "litiya_saint", "qty": 3,
                 "note": "Litiya of the saint"},
                {"source": "menaion", "type": "litiya_feast", "qty": 2,
                 "note": "Litiya from the feast"}
            ]
            glory = "menaion.saint.litiya.glory"
            both_now = "menaion.feast.litiya.both_now"
                
        else:
            # Regular Vigil Saint (normal period): saint's own Litiya
            saints = context.get("saints", [])
            saint_id = saints[0].get("id", "saint") if saints else "saint"
            stichera = [
                {"source": "menaion", "type": "litiya_saint", "qty": 5,
                 "note": f"Litiya of {saint_id}"}
            ]
            glory = f"menaion.{saint_id}.litiya.glory"
            both_now = "menaion.saint.litiya.theotokion"
        
        return {
            "included": True,
            "stichera": stichera,
            "glory": glory,
            "both_now": both_now,
            "prayer": "horologion.litiya_prayer",
            "rubric": "Dolnytsky II:32-34 — Procession to narthex for Litiya",
            "roles": {
                "deacon": "Lead procession to narthex. Sing Litiya petitions.",
                "priest": "Read Litiya prayer with head bowed.",
                "choir": "Sing Litiya stichera."
            }
        }


    def resolve_litiya_stichera(self, context, rubrics=None, **kwargs):
        """
        Canonical hook for components.litiya_procession ('resolve_litiya_stichera').
        Delegates to resolve_litya_content, ensuring Great Compline Vigil (Dec 25, Jan 6)
        forces Litiya inclusion per Dolnytsky §1.3.3 & §3.4.8.
        """
        enriched = dict(context)
        if (
            context.get("compline_type") == "great_compline_vigil"
            or context.get("variables", {}).get("compline_type") == "great_compline_vigil"
            or (isinstance(rubrics, Mapping) and rubrics.get("variables", {}).get("compline_type") == "great_compline_vigil")
        ):
            enriched["force_litiya"] = True
        return self.resolve_litya_content(enriched)


    @liturgical_source(ordo="Ordo_Celebrationis_1996_CLEAN.md:L491-505,§63")
    def resolve_artoklasia(self, context, rubrics=None, moment=None):
        """
        Gap 1.2 (continued): Blessing of Loaves (Artoklasia).
        Citation: Dolnytsky Part I — Vigil Order; Ordo Celebrationis §58/§63.
        
        Occurs after Litiya at All-Night Vigil. Priest blesses five loaves,
        wheat, wine, and oil. Troparia distribution varies by rank:
          - Great Feast (Rank 1): Feast troparion ×3
          - Sunday + Saint (Rank 2+): "Rejoice, O Virgin" ×2 + Saint troparion ×1
          - Other Vigil: "Rejoice, O Virgin" ×3
        
        Returns:
            dict with artoklasia content, troparia distribution, and roles.
        """
        if moment is not None:
            return {
                "action": "Priest censes the five loaves, wheat, wine, and oil in the form of a cross (three times), then reads the prayer of blessing.",
                "ordo_ref": "§63"
            }
        rank = self._get_rank_id(context)
        is_vigil = rank in ("rank_vigil", "rank_vigil_lord")
        
        # Also detect vigil from service_type or raw rank integer
        if not is_vigil:
            is_vigil = context.get("service_type") == "vigil"
        
        if not is_vigil and not context.get("force_litiya"):
            return {"included": False}
        
        # Troparia distribution per Ordo_Celebrationis_1996_CLEAN.md:L453
        rank_num = parse_rank_integer(context.get("rank"))
        day_of_week = context.get("day_of_week")
        
        if rank_num == 1:
            # Great Feast: feast troparion ×3
            troparia = [{"ref_key": "feast_troparion", "source": "feast", "count": 3}]
        elif day_of_week == 0 and rank_num and rank_num >= 2:
            # Sunday + Saint: Rejoice ×2 + Saint ×1
            troparia = [
                {"ref_key": "rejoice_o_virgin", "source": "theotokos", "count": 2},
                {"ref_key": "saint_troparion", "source": "saint", "count": 1}
            ]
        elif day_of_week != 0 and rank_num and rank_num >= 2:
            # Weekday Vigil Saint per Dolnytsky Part II §2.7: Troparion of the saint twice, and "Rejoice, O Virgin Theotokos" once
            troparia = [
                {"ref_key": "saint_troparion", "source": "saint", "count": 2},
                {"ref_key": "rejoice_o_virgin", "source": "theotokos", "count": 1}
            ]
        else:
            # Default Vigil: Rejoice ×3
            troparia = [{"ref_key": "rejoice_o_virgin", "source": "theotokos", "count": 3}]
        
        return {
            "included": True,
            "prayer": "horologion.artoklasia_prayer",
            "troparia": troparia,
            "troparion": {
                "key": "horologion.theotokion_virgin_rejoice",
                "count": 3,
                "note": "Sung three times after the blessing (default; overridden by troparia array)"
            },
            "rubric": "Priest blesses five loaves, wheat, wine, and oil",
            "ordo_ref": "§58",
            "roles": {
                "priest": "Stand before the table with loaves. Read the Artoklasia prayer. Sign the loaves crosswise with one loaf.",
                "deacon": "Cense the loaves during the prayer.",
                "choir": "Sing troparia as prescribed."
            }
        }


    def resolve_small_vespers_needed(self, context, rubrics=None):
        """
        Gap 1.5: Small Vespers.
        Citation: Dolnytsky Part I Lines 45-62.
        
        Small Vespers is served in the afternoon BEFORE an All-Night Vigil. 
        It is an abbreviated Vespers with Psalm 103 (read, not chanted), 
        "Lord I have cried" on 4, Aposticha, "Now lettest Thou", Troparion.
        
        Returns:
            dict indicating if Small Vespers should occur and its structure.
        """
        t_period = context.get("triodion_period", "")
        if t_period in ("pascha", "bright_week") or context.get("season") == "pascha":
            return {"needed": False, "reason": "No Small Vespers during the Paschal season"}

        rank = self._get_rank_id(context)
        is_vigil = rank in ("rank_vigil", "rank_vigil_lord")
        
        if not is_vigil:
            return {"needed": False, "reason": "No Small Vespers — not a Vigil day"}
        
        # Determine stichera source
        saints = context.get("saints", [])
        saint_id = saints[0].get("id", "saint") if saints else "saint"
        feast_level = context.get("feast_level", "unknown")
        
        stichera_source = "menaion" if feast_level not in ("lord", "theotokos") else "feast"
        
        return {
            "needed": True,
            "structure": {
                "psalm_103": {"mode": "read", "note": "Read, not chanted"},
                "lord_i_have_cried": {
                    "total_count": 4,
                    "distribution": [
                        {"source": stichera_source, "type": "saint", "qty": 4}
                    ],
                    "glory_both_now": "theotokion"
                },
                "aposticha": {
                    "source": stichera_source,
                    "note": "From Menaion or feast Aposticha"
                },
                "now_lettest_thou": {"key": "horologion.now_lettest_thou"},
                "troparion": {"source": stichera_source},
                "dismissal": {"type": "small"}
            },
            "rubric": "Dolnytsky I:45-62 — Small Vespers before Vigil",
            "timing": "Served in afternoon, before All-Night Vigil begins"
        }


    def resolve_vespers_both_now(self, context, rubrics):
        # H20 & C03: Dogmatikon Logic
        tone = context.get("tone", 0)
        rank = context.get("rank", self.calculate_rank(context))
        
        # C03: Rank 2 Feast on Sunday -> Swap Tone
        if context.get("day_of_week") == 0 and rank <= 2 and "feast_tone" in context:
             tone = context["feast_tone"]
             
        return {"type": "dogmatikon", "tone": tone}


    def resolve_aposticha_theotokion(self, context, rubrics):
        # H19: Stavrotheotokion
        day = context.get("day_of_week")
        if day in [3, 5] and not context.get("is_lent"): 
             return {"type": "stavrotheotokion"}
        return {"type": "theotokion"}


    def resolve_aposticha_type(self, context, rubrics=None):
        """
        Determines the Aposticha type (Resurrectional vs Weekday vs Martyria vs Lenten).
        
        Citations (Dolnytsky Part II):
        - Line 40:  Sunday -> "stichera of the resurrection of the current tone"
        - Line 86:  Weekday -> "all stichera from the Octoechos"
        - Line 135: Saturday -> "3 Martyria stichera of the Octoechos"
        - Line 170: Polyeleos Sunday -> "stichera of the Sunday Octoechos"
        - Line 196: Polyeleos weekday -> "Aposticha whole to the saint"
        - Line 226: All-Night Vigil Sunday -> "stichera of the Sunday tone"
        - Line 246: All-Night Vigil weekday -> "all stichera to the saint"
        
        FIX Issue #4: Check the lookahead variable set by _apply_lookahead
        """
        # 1. Check rubrics override (set by _apply_lookahead for Sunday Vigil)
        if rubrics:
            aposticha_var = rubrics.get("variables", {}).get("aposticha_type")
            if aposticha_var == "sunday_aposticha":
                return {"type": "resurrection_aposticha", "source": "octoechos",
                        "reason": "Sunday Vigil (Dolnytsky II:40)"}
        
        # 2. Check context directly
        if context.get("is_sunday_vigil") or context.get("is_sunday") or context.get("day_of_week") == 0:
            return {"type": "resurrection_aposticha", "source": "octoechos",
                    "reason": "Sunday (Dolnytsky II:40)"}
        
        # 3. Lenten Aposticha
        if context.get("is_lent") and context.get("day_of_week") in [1, 2, 3, 4, 5]:
            return {"type": "lenten_aposticha", "source": "triodion",
                    "reason": "Lenten weekday"}
        
        # Dolnytsky_Typikon_Master.md:2.6.1.2
        if context.get("day_of_week") == 6:
            return {"type": "martyria_aposticha", "source": "octoechos",
                    "reason": "Saturday (Dolnytsky II:135)"}
        
        # 5. Polyeleos/Vigil weekday -> saint-specific
        rank = context.get("rank", 99)
        if rank <= 2:  # Polyeleos or Vigil
            return {"type": "saint_aposticha", "source": "menaion",
                    "reason": "Polyeleos/Vigil weekday (Dolnytsky II:196)"}
        
        # Dolnytsky_Typikon_Master.md:2.3.2
        return {"type": "weekday_aposticha", "source": "octoechos",
                "reason": "Standard weekday (Dolnytsky II:86)"}


    def resolve_vigil_troparion(self, context, rubrics=None):
        """
        Great Compline Vigil: Troparion Selection.
        Citation: Dolnytsky Part I (Compline at Vigil)
        
        RULE: On eve of Great Feast, the Feast troparion replaces
        the standard Lenten/weekday troparia.
        """
        rank = context.get("rank", 5)
        feast_id = context.get("feast_id", None)
        paradigm = context.get("paradigm", "")
        saints = context.get("saints", [])
        
        # RULE: Great Feast - Feast troparion
        if rank == 1 or paradigm in ["p_feast_lord", "p_feast_theotokos"]:
            return {
                "type": "troparion",
                "source": "feast",
                "ref_key": f"menaion.{feast_id}.troparion" if feast_id else "feast.troparion"
            }
        
        # RULE: Polyeleos Saint
        if rank <= 3 and saints:
            saint_id = saints[0].get("id", "saint")
            return {
                "type": "troparion",
                "source": "saint",
                "ref_key": f"menaion.{saint_id}.troparion"
            }
        
        # DEFAULT: Weekday from Octoechos (shouldn't happen for Vigil)
        tone = context.get("tone", 1)
        return {
            "type": "troparion",
            "source": "octoechos",
            "ref_key": f"octoechos.troparion.weekday.tone_{tone}"
        }


    def resolve_vigil_kontakion(self, context, rubrics=None):
        """
        Great Compline Vigil: Kontakion Selection.
        Citation: Dolnytsky Part I (Compline at Vigil)
        
        RULE: On eve of Great Feast, the Feast kontakion is sung
        after the second Trisagion, replacing Lenten kontakion.
        """
        rank = context.get("rank", 5)
        feast_id = context.get("feast_id", None)
        paradigm = context.get("paradigm", "")
        saints = context.get("saints", [])
        
        # RULE: Great Feast - Feast kontakion
        if rank == 1 or paradigm in ["p_feast_lord", "p_feast_theotokos"]:
            return {
                "type": "kontakion",
                "source": "feast",
                "ref_key": f"menaion.{feast_id}.kontakion" if feast_id else "feast.kontakion",
                "glory_both_now": True  # Glory/Both now: Feast kontakion
            }
        
        # RULE: Polyeleos Saint
        if rank <= 3 and saints:
            saint_id = saints[0].get("id", "saint")
            return {
                "type": "kontakion",
                "source": "saint",
                "ref_key": f"menaion.{saint_id}.kontakion",
                "glory_both_now": True
            }
        
        # DEFAULT: Lenten kontakion (shouldn't happen for Vigil)
        return {
            "type": "kontakion",
            "source": "lenten",
            "ref_key": "horologion.kontakion_have_mercy_on_us"
        }

    # PHASE 7: MIDNIGHT OFFICE (EXTREME)


    def resolve_vespers_entrance(self, context, rubrics):
        """
        Vespers Entrance Toggle.
        Citation: Dolnytsky Part I Lines 23-28
        
        RULE: Entrance is made if:
        - Vigil
        - Polyeleos rank or higher
        - Readings are present
        - Saturday evening (parish practice)
        """
        rank = parse_rank_integer(context.get("rank", 5))
        is_vigil = context.get("is_vigil", False)
        day_of_week = context.get("day_of_week", 0)
        has_readings = context.get("has_readings", False)
        service_type = self.resolve_evening_service_type(context)
        
        # RULE: Always entrance on Vigil
        if is_vigil:
            return {"type": "component_ref", "ref_key": "components.entrance_great"}
        
        # RULE: Polyeleos or higher
        if rank <= 3:
            return {"type": "component_ref", "ref_key": "components.entrance_great"}
        
        # RULE: Daily Vespers has no entrance (Dolnytsky Part I)
        if service_type == "daily_vespers":
            return None
        
        # RULE: Saturday evening
        if day_of_week == 6:  # Saturday = 6
            return {"type": "component_ref", "ref_key": "components.entrance_great"}
            
        # RULE: Lenten Sunday evening
        # Suppress Entrance for Sunday Evening during Lent as per structural suppressions
        if context.get("is_lent") and day_of_week == 0:
            return None
        
        # RULE: Has readings (e.g., during Lent)
        if has_readings:
            return {"type": "component_ref", "ref_key": "components.entrance_with_censer"}
        
        # Default: No entrance for Daily Vespers
        return None


    def resolve_small_vespers_prokeimenon(self, context, rubrics=None):
        # Saturday evening (for Sunday): Ps 92 Fixed
        day_of_week = context.get("day_of_week", 0)
        if day_of_week == 0 or context.get("is_sunday_vigil") or (day_of_week == 6 and not context.get("month")):
            return {
                "type": "prokeimenon",
                "ref_key": "psalm_92_lord_is_king",
                "tone": 6,
                "text": "The Lord is King, He is clothed in majesty."
            }
        # On other days, the daily prokeimenon of the eve
        return self.resolve_vespers_prokeimenon(context, rubrics)


    def resolve_small_vespers_case(self, context):
        """
        Returns the small vespers case definition from 04_logic_small_vespers.json
        based on the resolved general case ID.
        """
        if not hasattr(self, "small_vespers_logic") or not self.small_vespers_logic:
            return None
        lookup_context = context.copy()
        if context.get("is_sunday_vigil") and context.get("day_of_week") == 6:
            lookup_context["day_of_week"] = 0
            
        general_case = self.resolve_general_case(lookup_context)
        if not general_case:
            return None
        case_id = general_case.get("id")
        id_map = {
            "CASE_06": "case_06_sunday_vigil",
            "CASE_07": "case_07_weekday_vigil",
            "CASE_10": "case_10_feast_lord",
            "CASE_11": "case_11_theotokos_sunday",
            "CASE_12": "case_12_theotokos_weekday",
            "CASE_17": "case_17_afterfeast_sunday_vigil",
            "CASE_18": "case_18_afterfeast_weekday_vigil",
            "sunday_palm": "case_10_feast_lord",
            "saturday_lazarus": "case_10_feast_lord"
        }
        is_lord_feast = (
            context.get("feast_level") == "lord" or 
            context.get("dolnytsky_rank") == "LORD" or
            case_id in ("sunday_palm", "saturday_lazarus")
        )
        if is_lord_feast:
            mapped_id = "case_10_feast_lord"
        else:
            mapped_id = id_map.get(case_id, case_id)
        dist_map = self.small_vespers_logic.get("small_vespers_distribution", {})
        
        # Check direct match
        case_def = dist_map.get(mapped_id)
        if not case_def:
            # Safe fallbacks if case_id not explicitly mapped
            day = context.get("day_of_week", 0)
            if day == 0 or context.get("is_sunday_vigil"):
                mapped_id = "case_06_sunday_vigil"
            else:
                mapped_id = "case_07_weekday_vigil"
            case_def = dist_map.get(mapped_id)
            
        visited = set()
        while case_def and "inherits" in case_def:
            inherit_target = case_def["inherits"]
            if inherit_target in visited:
                break
            visited.add(inherit_target)
            next_def = dist_map.get(inherit_target)
            if not next_def:
                # Fallback if inherited target doesn't exist
                if "sunday" in inherit_target or "case_01" in inherit_target:
                    next_def = dist_map.get("case_06_sunday_vigil")
                else:
                    next_def = dist_map.get("case_07_weekday_vigil")
            case_def = next_def
            
        return case_def


    def resolve_small_vespers_stichera(self, context):
        """
        Resolves stichera for Small Vespers.
        """
        case_def = self.resolve_small_vespers_case(context)
        if not case_def or "lord_i_have_cried" not in case_def:
            return {
                "total_count": 4,
                "distribution": [{"source": "menaion", "type": "saint", "qty": 4}],
                "glory": "saint",
                "both_now": "theotokion"
            }
            
        lc = case_def["lord_i_have_cried"]
        counts = []
        for dist in lc.get("distribution", []):
            counts.append({
                "source": dist.get("source"),
                "type": dist.get("type"),
                "qty": dist.get("qty")
            })
            
        res = {
            "total_count": lc.get("total_count", 4),
            "distribution": counts,
            "glory": lc.get("glory"),
            "both_now": lc.get("both_now")
        }

        sv_override = (
            context.get("small_vespers_stichera_distribution")
            or context.get("variables", {}).get("small_vespers_stichera_distribution")
        )
        weekday_vigil_def = self.small_vespers_logic.get("small_vespers_distribution", {}).get("case_07_weekday_vigil")
        is_weekday_vigil = (
            case_def is weekday_vigil_def
            and context.get("day_of_week", 1) != 0
            and not context.get("is_sunday_vigil")
        )
        if is_weekday_vigil and isinstance(sv_override, Mapping):
            if sv_override.get("tone") is not None:
                res["tone"] = sv_override["tone"]
            if sv_override.get("podoben"):
                res["podoben"] = sv_override["podoben"]
            if sv_override.get("podoben_incipit_slavonic"):
                res["podoben_incipit_slavonic"] = sv_override["podoben_incipit_slavonic"]
            if sv_override.get("glory"):
                res["glory"] = sv_override["glory"]
            if sv_override.get("glory_tone") is not None:
                res["glory_tone"] = sv_override["glory_tone"]
            if sv_override.get("glory_incipit_slavonic"):
                res["glory_incipit_slavonic"] = sv_override["glory_incipit_slavonic"]
            if sv_override.get("both_now"):
                res["both_now"] = sv_override["both_now"]
            if sv_override.get("both_now_incipit_slavonic"):
                res["both_now_incipit_slavonic"] = sv_override["both_now_incipit_slavonic"]
            if sv_override.get("witness_attestation"):
                res["witness_attestation"] = sv_override["witness_attestation"]

        return res


    def resolve_small_vespers_aposticha(self, context):
        case_def = self.resolve_small_vespers_case(context)
        if not case_def or "aposticha" not in case_def:
            return {
                "type": "aposticha",
                "components": [
                    {"source": "octoechos", "id": "aposticha_daily", "count": 3},
                    {"source": "octoechos", "id": "aposticha_theotokion", "type": "glory_both_now"}
                ]
            }
        
        ac = case_def["aposticha"]
        components = []
        for group in ac.get("distribution", []):
            source = group.get("source")
            b_type = group.get("type", "resurrection")
            qty = group.get("qty", 1)
            for i in range(1, qty + 1):
                item_id = f"aposticha_{b_type}_{i}"
                components.append({"source": source, "id": item_id, "count": 1})
                
        glory_type = ac.get("glory", "none")
        if glory_type != "none":
            components.append({
                "source": "menaion" if "saint" in glory_type or "feast" in glory_type else "octoechos",
                "id": glory_type,
                "type": "glory"
            })
            
        both_now_type = ac.get("both_now", "none")
        if both_now_type != "none":
            components.append({
                "source": "menaion" if "forefeast" in both_now_type or "feast" in both_now_type or "afterfeast" in both_now_type else "octoechos",
                "id": both_now_type,
                "type": "both_now" if glory_type != "none" else "glory_both_now"
            })
            
        return {
            "type": "aposticha",
            "components": components
        }


    def resolve_small_vespers_troparia(self, context):
        case_def = self.resolve_small_vespers_case(context)
        if not case_def or "troparia" not in case_def:
            return {
                "type": "troparia_stack",
                "components": [
                    {"type": "fixed_ref", "ref_key": "feast.troparion"},
                    {"type": "glory_both_now", "ref_key": "feast.theotokion"}
                ]
            }
        
        tc = case_def["troparia"]
        saints = context.get("saints", [])
        tone = context.get("tone", 1)
        day_of_week = context.get("day_of_week", 0)
        
        components = []
        troparion_val = tc.get("troparion")
        if troparion_val == "saint" and saints:
            components.append({"type": "saint", "ref_key": f"menaion.{saints[0].get('id', 'saint')}.troparion"})
        elif troparion_val == "feast":
            components.append({"type": "feast", "ref_key": "feast.troparion"})
        elif troparion_val == "sunday":
            components.append({"type": "resurrectional", "ref_key": f"octoechos.troparion.tone_{tone}"})
            
        glory_val = tc.get("glory", "none")
        if glory_val == "saint" and saints:
            components.append({"type": "glory", "ref_key": f"menaion.{saints[0].get('id', 'saint')}.troparion"})
        elif glory_val == "feast":
            components.append({"type": "glory", "ref_key": "feast.troparion"})
            
        both_now_val = tc.get("both_now", "none")
        if both_now_val == "resurrection_theotokion":
            target_tone = tone
            if (day_of_week != 0 or glory_val == "saint") and saints:
                target_tone = (
                    saints[-1].get("troparion_tone")
                    or saints[-1].get("tone")
                    or context.get("saint_tone")
                    or context.get("troparion_tone")
                    or context.get("variables", {}).get("saint_tone")
                    or context.get("variables", {}).get("troparion_tone")
                    or tone
                )
            if target_tone is not None:
                components.append({"type": "both_now", "ref_key": f"octoechos.theotokion_dismissal.tone_{target_tone}"})
            else:
                components.append({"type": "both_now", "ref_key": "feast.theotokion"})
        elif both_now_val == "theotokion":
            components.append({"type": "both_now", "ref_key": f"horologion.theotokion_dismissal.day_{day_of_week}"})
        elif both_now_val == "dogmatikon":
            components.append({"type": "both_now", "ref_key": f"octoechos.dogmatikon.tone_{tone}"})
        elif both_now_val == "feast":
            components.append({"type": "both_now", "ref_key": "feast.theotokion"})
            
        if glory_val == "none" and len(components) == 2:
            components[1]["type"] = "glory_both_now"
            
        return {
            "type": "troparia_stack",
            "components": components
        }


    def resolve_vespers_troparia_simple(self, context, rubrics):
        """
        Small/Daily Vespers Troparia after Nunc Dimittis.
        Citation: Dolnytsky Part I Lines 30-35 (Troparia after Now Lettest)
        
        Structure:
        - Sunday: Resurrection troparion, Glory: Saint, Both now: Theotokion of tone
        - Feast: Feast troparion, Glory/Both now: Feast Theotokion
        - Weekday: Saint troparion, Glory/Both now: Dismissal Theotokion
        """
        if context.get("is_small_vespers"):
            return self.resolve_small_vespers_troparia(context)
        paradigm = context.get("paradigm")
        if not paradigm:
            paradigm = self.identify_paradigm(context)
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

        tone = context.get("tone", 1)
        day_of_week = context.get("day_of_week", 0)
        saints = context.get("saints", [])
        
        result = {
            "type": "troparia_stack",
            "components": []
        }
        
        # RULE: Great Feast - Feast supremacy
        if (paradigm == "p_feast_lord" or rank == 1) and not is_fore_after:
            result["components"] = [
                {"type": "fixed_ref", "ref_key": "feast.troparion"},
                {"type": "glory_both_now", "ref_key": "feast.troparion"}
            ]
            return result
        
        # RULE: Theotokos Feast
        if paradigm == "p_feast_theotokos" and not is_fore_after:
            result["components"] = [
                {"type": "fixed_ref", "ref_key": "feast.troparion"},
                {"type": "glory_both_now", "ref_key": "feast.troparion"}
            ]
            return result

        # RULE: Forefeasts, Afterfeasts, and Apodoses on Weekdays & Saturdays (Dolnytsky Part II, Cases 8–20)
        if is_fore_after and day_of_week != 0:
            feast_key = "feast.troparion"
            if 60 <= context.get("pascha_offset", -100) <= 67:
                feast_key = "pentecostarion.eucharist.troparion"

            has_retained_saint = bool(
                saints and (
                    len(saints) >= 2 or
                    any(s.get("rank", 5) <= 3 for s in saints) or
                    context.get("_collision_variables") or
                    context.get("has_polyeleos")
                ) and not context.get("suppress_menaion_saint")
            )
            is_no_troparion = not saints or (
                not has_retained_saint and (
                    context.get("is_apodosis") or
                    context.get("period") == "apodosis" or
                    context.get("dolnytsky_rank") == "apodosis"
                )
            )
            if not is_no_troparion and saints:
                if len(saints) >= 2:
                    result["components"] = [
                        {"type": "saint", "ref_key": f"menaion.{saints[0].get('id', 'saint')}.troparion"},
                        {"type": "glory", "ref_key": f"menaion.{saints[1].get('id', 'saint')}.troparion"},
                        {"type": "both_now", "ref_key": feast_key}
                    ]
                else:
                    result["components"] = [
                        {"type": "saint", "ref_key": f"menaion.{saints[0].get('id', 'saint')}.troparion"},
                        {"type": "glory_both_now", "ref_key": feast_key}
                    ]
            else:
                result["components"] = [
                    {"type": "fixed_ref", "ref_key": feast_key}
                ]
            return result
        
        # RULE: Sunday
        if day_of_week == 0 or paradigm == "p1_sunday_resurrection":
            is_fore_after = bool(context.get("is_forefeast") or context.get("is_afterfeast") or context.get("is_fore_or_afterfeast") or context.get("period") in ("forefeast", "afterfeast"))
            if is_fore_after and context.get("date"):
                if len(saints) >= 2:
                    result["components"] = [
                        {"type": "resurrectional", "tone": tone, "ref_key": f"octoechos.troparion.tone_{tone}"},
                        {"type": "saint", "ref_key": f"menaion.{saints[0].get('id', 'saint')}.troparion"},
                        {"type": "glory", "ref_key": f"menaion.{saints[1].get('id', 'saint')}.troparion"},
                        {"type": "both_now", "ref_key": "feast.troparion"}
                    ]
                elif saints:
                    result["components"] = [
                        {"type": "resurrectional", "tone": tone, "ref_key": f"octoechos.troparion.tone_{tone}"},
                        {"type": "glory", "ref_key": f"menaion.{saints[0].get('id', 'saint')}.troparion"},
                        {"type": "both_now", "ref_key": "feast.troparion"}
                    ]
                else:
                    result["components"] = [
                        {"type": "resurrectional", "tone": tone, "ref_key": f"octoechos.troparion.tone_{tone}"},
                        {"type": "glory_both_now", "ref_key": "feast.troparion"}
                    ]
                return result
            if len(saints) >= 2:
                # Sunday + Two Saints
                # Resurrection, first saint, Glory: second saint, Both now: Theotokion of tone of second saint
                saint2_tone = saints[1].get("troparion_tone") or saints[1].get("tone") or tone
                result["components"] = [
                    {"type": "resurrectional", "tone": tone, "ref_key": f"octoechos.troparion.tone_{tone}"},
                    {"type": "saint", "ref_key": f"menaion.{saints[0].get('id', 'saint')}.troparion"},
                    {"type": "glory", "ref_key": f"menaion.{saints[1].get('id', 'saint')}.troparion"},
                    {"type": "both_now", "ref_key": f"octoechos.theotokion_dismissal.tone_{saint2_tone}"}
                ]
            elif saints:
                # Sunday + Saint
                saint_tone = saints[0].get("troparion_tone") or saints[0].get("tone") or tone
                result["components"] = [
                    {"type": "resurrectional", "tone": tone, "ref_key": f"octoechos.troparion.tone_{tone}"},
                    {"type": "glory", "ref_key": f"menaion.{saints[0].get('id', 'saint')}.troparion"},
                    {"type": "both_now", "ref_key": f"octoechos.theotokion_dismissal.tone_{saint_tone}"}
                ]
            else:
                # Sunday alone
                result["components"] = [
                    {"type": "resurrectional", "tone": tone, "ref_key": f"octoechos.troparion.tone_{tone}"},
                    {"type": "glory_both_now", "ref_key": f"octoechos.theotokion_dismissal.tone_{tone}"}
                ]
            return result
        
        # RULE: Polyeleos saint
        if rank <= 3 and saints:
            if context.get("is_afterfeast") or context.get("period") in ("afterfeast", "apodosis"):
                feast_key = "feast.troparion"
                if 60 <= context.get("pascha_offset", -100) <= 67:
                    feast_key = "pentecostarion.eucharist.troparion"
                result["components"] = [
                    {"type": "saint", "ref_key": f"menaion.{saints[0].get('id', 'saint')}.troparion"},
                    {"type": "glory_both_now", "ref_key": feast_key}
                ]
            else:
                result["components"] = [
                    {"type": "saint", "ref_key": f"menaion.{saints[0].get('id', 'saint')}.troparion"},
                    {"type": "glory_both_now", "ref_key": f"menaion.{saints[0].get('id', 'saint')}.theotokion"}
                ]
            return result
        
        # DEFAULT: Weekday with saint
        if saints:
            # Under Ruthenian (Dolnytsky) practice, simple saints (including [4 NO]) who have troparia
            # are prioritized over weekday Octoechos troparia.
            last_saint_tone = saints[-1].get("troparion_tone") or saints[-1].get("tone") or context.get("saint_tone") or tone
            if len(saints) >= 2:
                result["components"] = [
                    {"type": "saint", "ref_key": f"menaion.{saints[0].get('id', 'saint')}.troparion"},
                    {"type": "glory", "ref_key": f"menaion.{saints[1].get('id', 'saint')}.troparion"},
                    {"type": "both_now", "tone": last_saint_tone, "ref_key": f"horologion.theotokion_dismissal.day_{day_of_week}"}
                ]
            else:
                result["components"] = [
                    {"type": "saint", "ref_key": f"menaion.{saints[0].get('id', 'saint')}.troparion"},
                    {"type": "glory_both_now", "tone": last_saint_tone, "ref_key": f"horologion.theotokion_dismissal.day_{day_of_week}"}
                ]
        else:
            # No saint - weekday tone from Octoechos
            result["components"] = [
                {"type": "weekday", "ref_key": f"octoechos.troparion.weekday.day_{day_of_week}"},
                {"type": "glory_both_now", "ref_key": f"horologion.theotokion_dismissal.day_{day_of_week}"}
            ]
        
        return result

    # PHASE 9: LENTEN MATINS (EXTREME)


    def resolve_vigil_opening(self, context, rubrics):
        # "Glory to the Holy, Consubstantial..."
        return {"type": "fixed_ref", "ref_key": "liturgikon.glory_to_the_holy_trinity"}



    # MODULE A2: LENTEN HOURS ENGINE
    # ref: Dolnytsky Part III (Triodion)


    def resolve_litya_artoklasia(self, context):
        """
        Implements Logic Gate A8: Vigil Commons.
        Calculates Litya Stichera stack and Artoklasia content.
        """
        from engine.utils.type_utils import parse_rank_integer
        rank = parse_rank_integer(context.get("rank", 5))
        paradigm = context.get("paradigm", "")
        day_of_week = context.get("day_of_week", 0)
        
        is_vigil = (rank <= 2) or (day_of_week == 0 and context.get("vigil_served", False))
        
        if not is_vigil:
             return None # No Litya/Artoklasia on non-vigil days
             
        # Litya Stichera Logic
        stichera = []
        if rank == 1 or paradigm in ["p_feast_lord", "p_feast_theotokos"]:
             stichera.append({"source": "feast", "count": "all"})
        else:
             # Standard Vigil (Sunday + Saint)
             if day_of_week == 0:
                  stichera.append({"source": "temple_patron", "count": 1})
                  stichera.append({"source": "saint", "count": 3})
             else:
                  stichera.append({"source": "saint", "count": "all"})
             
        # Artoklasia Logic
        # Common Ruthenian: Rejoice O Virgin x3 (Major Feasts: Troparion x3)
        artoklasia = {"mode": "rejoice_o_virgin_3x"}
        if rank == 1 or paradigm in ["p_feast_lord", "p_feast_theotokos"]:
             artoklasia = {"mode": "festal_troparion_3x"}
             
        return {
            "type": "vigil_commons",
            "litya_stichera": stichera,
            "artoklasia": artoklasia
        }

    # MODULE A7: ROYAL HOURS TRIGGERS
    # ref: Dolnytsky_Typikon_Master.md:3.4.7


    def resolve_prokeimenon(self, context):
        """
        Gate 3a: Prokeimenon Selection
        
        Returns the correct Prokeimenon based on:
        - Sunday: 11-week Eothinon cycle (rotates with Gospel)
        - Feast: Feast-specific prokeimenon
        - Weekday: Daily prokeimenon
        
        Citation: Dolnytsky Part I Lines 157-159
        """
        # Check for special weekday vigil feasts (June 24, June 29, August 29)
        month = context.get("month")
        day = context.get("day")
        day_of_week = context.get("day_of_week")
        if day_of_week != 0:
            if month == 6 and day == 24:
                return {
                    "type": "prokeimenon",
                    "tone": 7,
                    "text": "The righteous man shall rejoice in the Lord, and shall hope in Him.",
                    "prokeimenon_id": "prokeimenon_nativity_john_baptist",
                    "ref_key": "menaion.jun_24.nativity_john_baptist.prokeimenon"
                }
            elif month == 6 and day == 29:
                return {
                    "type": "prokeimenon",
                    "tone": 8,
                    "text": "Their sound hath gone forth into all the earth, and their words unto the ends of the world.",
                    "prokeimenon_id": "prokeimenon_peter_paul",
                    "ref_key": "menaion.jun_29.peter_and_paul.prokeimenon"
                }
            elif month == 8 and day == 29:
                return {
                    "type": "prokeimenon",
                    "tone": 7,
                    "text": "The righteous man shall rejoice in the Lord, and shall hope in Him.",
                    "prokeimenon_id": "prokeimenon_beheading_john_baptist",
                    "ref_key": "menaion.aug_29.beheading_john_baptist.prokeimenon"
                }

        day_of_week = context.get('day_of_week', 0)  # 0 = Sunday
        from engine.utils.type_utils import parse_rank_integer
        rank = parse_rank_integer(context.get('rank', 5))
        eothinon = context.get('eothinon', 1)  # 1-11 cycle
        
        # Great Feast overrides all on feast day evening / Sunday eve
        if rank == 1 and (day_of_week == 0 or context.get("is_feast_day_evening")):
            feast_id = context.get('feast_id', '')
            return {
                "type": "festal_prokeimenon",
                "feast_id": feast_id,
                "prokeimenon_id": f"prokeimenon_{feast_id}",
                "tone": self._get_festal_tone(feast_id)
            }
        
        # Saturday Evening Great Vespers (preceding Sunday) - Tone VI "The Lord reigns" (Dolnytsky Part I §1.2.2.4:157)
        if day_of_week == 0:
            return {
                "type": "saturday_evening_prokeimenon",
                "tone": 6,
                "text": "The Lord reigns, He is clothed in majesty.",
                "prokeimenon_id": "prokeimenon_weekday_tone_6_sat",
                "ref_key": "prokeimenon.weekday_tone_6_sat"
            }
        
        # Weekday - fixed daily prokeimena
        weekday_prokeimena = {
            0: {"tone": 8, "text": "Behold now, bless the Lord, all ye servants of the Lord.", "prokeimenon_id": "prokeimenon_weekday_tone_8"},
            1: {"tone": 4, "text": "The Lord hears me when I cry out to Him.", "prokeimenon_id": "prokeimenon_weekday_tone_4"},
            2: {"tone": 1, "text": "Thy mercy, O Lord, shall follow me all the days of my life.", "prokeimenon_id": "prokeimenon_weekday_tone_1"},
            3: {"tone": 5, "text": "Save me, O God, by Thy name, and judge me by Thy strength.", "prokeimenon_id": "prokeimenon_weekday_tone_5"},
            4: {"tone": 6, "text": "My help cometh from the Lord, Who hath made heaven and earth.", "prokeimenon_id": "prokeimenon_weekday_tone_6"},
            5: {"tone": 7, "text": "O God, Thou art my defender, and Thy mercy shall go before me.", "prokeimenon_id": "prokeimenon_weekday_tone_7"},
            6: {"tone": 6, "text": "The Lord reigns, He is clothed in majesty.", "prokeimenon_id": "prokeimenon_weekday_tone_6_sat"}
        }
        
        eve_index = (day_of_week - 1) % 7
        data = weekday_prokeimena.get(eve_index, {"tone": 4, "text": "The Lord hears me when I cry out to Him.", "prokeimenon_id": "prokeimenon_weekday_tone_4"})
        return {
            "type": "daily_prokeimenon",
            "tone": data["tone"],
            "text": data["text"],
            "prokeimenon_id": data["prokeimenon_id"],
            "ref_key": f"prokeimenon.weekday_tone_{data['tone']}"
        }


    def resolve_vespers_prokeimenon(self, context, rubrics=None):
        """
        Resolves the prokeimenon for Vespers.
        """
        res = self.resolve_vespers_readings_logic(context, rubrics)
        if res and isinstance(res, (list, tuple)) and len(res) > 0:
            return res[0]
            
        # Fallback to daily weekday prokeimenon (Vespers standard)
        day_of_week = (context.get('day_of_week', 0) - 1) % 7
        weekday_prokeimena = {
            0: {"tone": 8, "text": "Behold now, bless the Lord, all ye servants of the Lord.", "prokeimenon_id": "prokeimenon_weekday_tone_8"},
            1: {"tone": 4, "text": "The Lord hears me when I cry out to Him.", "prokeimenon_id": "prokeimenon_weekday_tone_4"},
            2: {"tone": 1, "text": "Thy mercy, O Lord, shall follow me all the days of my life.", "prokeimenon_id": "prokeimenon_weekday_tone_1"},
            3: {"tone": 5, "text": "Save me, O God, by Thy name, and judge me by Thy strength.", "prokeimenon_id": "prokeimenon_weekday_tone_5"},
            4: {"tone": 6, "text": "My help cometh from the Lord, Who hath made heaven and earth.", "prokeimenon_id": "prokeimenon_weekday_tone_6"},
            5: {"tone": 7, "text": "O God, Thou art my defender, and Thy mercy shall go before me.", "prokeimenon_id": "prokeimenon_weekday_tone_7"},
            6: {"tone": 6, "text": "The Lord reigns, He is clothed in majesty.", "prokeimenon_id": "prokeimenon_weekday_tone_6_sat"}
        }
        data = weekday_prokeimena.get(day_of_week, {"tone": 4, "text": "The Lord hears me when I cry out to Him.", "prokeimenon_id": "prokeimenon_weekday_tone_4"})
        return {
            "type": "daily_prokeimenon",
            "tone": data["tone"],
            "text": data["text"],
            "prokeimenon_id": data["prokeimenon_id"],
            "ref_key": f"prokeimenon.weekday_tone_{data['tone']}"
        }


    def resolve_vespers_readings_logic(self, context, rubrics=None):
        """
        Resolves the Prokeimenon and Old Testament Readings for Vespers.
        """
        # 1. Prokeimenon
        day = context.get("day_of_week")
        offset = context.get("pascha_offset")
        is_lent = context.get("season") == "lent" or context.get("is_lent") or (offset is not None and -48 <= offset <= -8)
        rank = parse_rank_integer(context.get("rank", 5))
        paradigm = self.identify_paradigm(context)
        prokeimenon = None
        
        # Check for Great Prokeimenon Precedence (Rule 1)
        if is_lent and day == 1: # Sunday evening in Great Lent (liturgically Monday)
             prokeimenon = {
                  "type": "prokeimenon",
                  "variant": "great",
                  "ref_key": "triodion.great_prokeimenon_sunday_lent",
                  "content": "Turn not away Thy face from Thy servant..."
              }
        elif offset is not None and 0 <= offset <= 6: # Bright Week daily
             bright_tones = {0: 8, 1: 7, 2: 8, 3: 7, 4: 8, 5: 7, 6: 8}
             t = bright_tones.get(offset, 8)
             prokeimenon = {
                  "type": "prokeimenon",
                  "variant": "great",
                  "ref_key": f"pentecostarion.great_prokeimenon_bright_week_tone_{t}",
                  "content": "Who is so great a God as our God..." if t == 8 else "Our God is in heaven and on earth..."
              }
        elif (
            (context.get("is_feast_evening") and (paradigm == "p_feast_lord" or rank == 1))
            or (offset is not None and offset == 60 and day == 4)
            or ((context.get("month"), context.get("day")) in ((12, 26), (1, 7)) and day != 0)
        ):
             prokeimenon = {
                  "type": "prokeimenon",
                  "variant": "great",
                  "ref_key": "menaion.great_prokeimenon_feast_evening",
                  "tone": 7,
                  "text": "Who is so great a God as our God? You are the God Who works wonders.",
                  "content": "Who is so great a God as our God? Thou art the God Who workest wonders."
              }
        elif day == 0 or context.get("is_sunday_vigil"): # Sunday (Sat Eve)
             prokeimenon = {
                  "type": "prokeimenon",
                  "source": "horologion_saturday_evening",
                  "ref_key": "prokeimenon.saturday_evening",
                  "content": "The Lord is King, He is clothed with majesty."
              }
        else:
             # Daily Prokeimenon - Vespers always uses the daily weekday prokeimenon directly
             weekday_prokeimena = {
                 0: {"tone": 8, "text": "Behold now, bless the Lord, all ye servants of the Lord.", "prokeimenon_id": "prokeimenon_weekday_tone_8"},
                 1: {"tone": 4, "text": "The Lord hears me when I cry out to Him.", "prokeimenon_id": "prokeimenon_weekday_tone_4"},
                 2: {"tone": 1, "text": "Thy mercy, O Lord, shall follow me all the days of my life.", "prokeimenon_id": "prokeimenon_weekday_tone_1"},
                 3: {"tone": 5, "text": "Save me, O God, by Thy name, and judge me by Thy strength.", "prokeimenon_id": "prokeimenon_weekday_tone_5"},
                 4: {"tone": 6, "text": "My help cometh from the Lord, Who hath made heaven and earth.", "prokeimenon_id": "prokeimenon_weekday_tone_6"},
                 5: {"tone": 7, "text": "O God, Thou art my defender, and Thy mercy shall go before me.", "prokeimenon_id": "prokeimenon_weekday_tone_7"},
                 6: {"tone": 6, "text": "The Lord reigns, He is clothed in majesty.", "prokeimenon_id": "prokeimenon_weekday_tone_6_sat"}
             }
             data = weekday_prokeimena.get((day - 1) % 7, {"tone": 4, "text": "The Lord hears me when I cry out to Him.", "prokeimenon_id": "prokeimenon_weekday_tone_4"})
             prokeimenon = {
                 "type": "daily_prokeimenon",
                 "tone": data["tone"],
                 "text": data["text"],
                 "prokeimenon_id": data["prokeimenon_id"],
                 "ref_key": f"prokeimenon.weekday_tone_{data['tone']}"
             }

        # 2. Readings
        readings = []
        r_overrides = None
        if rubrics:
             overrides = {**rubrics.get("variables", {}), **rubrics.get("overrides", {})}
             r_overrides = overrides.get("vespers_readings")
        if not r_overrides:
             r_overrides = context.get("variables", {}).get("vespers_readings") or context.get("vespers_readings")

        # Fallback Old Testament Paremias for Vigil and Polyeleos feasts
        if not r_overrides:
            is_vigil = context.get("is_vigil") or (rank <= 2) or context.get("has_polyeleos") or context.get("has_readings")
            is_afterfeast = context.get("is_afterfeast")
            is_forefeast = context.get("is_forefeast")
            month = context.get("month")
            day_num = context.get("day")
            # Nativity (Dec 25) and Theophany (Jan 6) have their paremias on the eve at Vesperal Liturgy
            has_eve_vesperal_paremias = (month == 12 and day_num == 25) or (month == 1 and day_num == 6)
            has_poly_saint = (
                context.get("has_polyeleos")
                or context.get("variables", {}).get("has_polyeleos")
                or "POL" in str(context.get("rank_code", ""))
                or rank <= 3
            )
            if is_vigil and (not is_afterfeast and not is_forefeast or has_poly_saint) and not has_eve_vesperal_paremias: 
                s_name = (context.get("title") or "").lower()
                s_commem = (context.get("dolnytsky_commemoration") or "").lower()
                saints_list = context.get("saints", [])
                s_names = " ".join(s.get("name", "") for s in saints_list if isinstance(s, Mapping)).lower()
                s_cats = " ".join(f"{s.get('category', '')} {s.get('title', '')}" for s in saints_list if isinstance(s, Mapping)).lower()
                combined_info = f"{s_name} {s_commem} {s_names} {s_cats}"
                if any(w in combined_info for w in ["hierarch", "bishop", "chrysostom", "basil", "nicholas", "spyridon", "wonderworker", "merciful"]) and "hieromartyr" not in s_cats:
                    r_overrides = ["proverbs_10_7_3_13_16", "proverbs_10_31_11_12", "wisdom_4_7_15"]
                elif any(w in combined_info for w in ["apostle", "theologian", "evangelist", "peter", "paul", "andrew", "james", "philip", "bartholomew", "thomas", "matthew", "luke", "mark"]):
                    r_overrides = ["1_peter_1_3_9", "1_peter_1_13_19", "1_peter_2_11_24"]
                elif any(w in combined_info for w in ["theotokos", "conception", "dormition", "annunciation", "nativity_theotokos", "entry_theotokos", "protection"]):
                    r_overrides = ["genesis_28_10_17", "ezekiel_43_27_44_4", "proverbs_9_1_11"]
                else:
                    # Venerable, Martyrs, and General Polyeleos
                    r_overrides = ["wisdom_3_1_9", "wisdom_5_15_6_3", "wisdom_4_7_15"]
             
        if r_overrides:
             paremia_titles = {
                 "exodus_15": "Exodus 15:22–16:1",
                 "proverbs_3": "Proverbs 3:11–18",
                 "isaiah_60": "Isaiah 60:11–16",
                 "genesis_17": "Genesis 17:1–9",
                 "exodus_3_1_8": "Exodus 3:1–8",
                 "exodus_24_12_18": "Exodus 24:12–18",
                 "exodus_33_11_23": "Exodus 33:11–23",
                 "exodus_40": "Exodus 40:1–5, 9–10, 16, 34–35",
                 "wisdom_3_1_9": "Wisdom 3:1–9",
                 "wisdom_5_15_6_3": "Wisdom 5:15–6:3",
                 "wisdom_4_7_15": "Wisdom 4:7–15",
                 "1_peter_1_3_9": "1 Peter 1:3–9",
                 "1_peter_1_13_19": "1 Peter 1:13–19",
                 "1_peter_2_11_24": "1 Peter 2:11–24",
                 "genesis_28_10_17": "Genesis 28:10–17",
                 "ezekiel_43_27_44_4": "Ezekiel 43:27–44:4",
                 "proverbs_9_1_11": "Proverbs 9:1–11",
                 "proverbs_10_7_3_13_16": "Composite Proverbs (Prov 10:7; 3:13–16)",
                 "proverbs_10_31_11_12": "Proverbs 10:31–11:12"
             }
             for key in r_overrides:
                 text_item = self.get_text(key, context=context)
                 content_str = ""
                 title_str = paremia_titles.get(key)
                 if not title_str:
                     formatted = self._format_scripture_key(key)
                     if formatted and formatted != key:
                         title_str = formatted
                     else:
                         title_str = key.replace("_", " ").title()
                 if text_item and not (isinstance(text_item, Mapping) and text_item.get("is_missing")):
                     content_str = text_item.get("content", "")
                     if text_item.get("title"):
                         title_str = text_item.get("title")
                 readings.append({
                     "type": "reading",
                     "ref_key": key,
                     "title": title_str,
                     "content": content_str
                 })
         
        return [prokeimenon] + readings


    def resolve_aposticha(self, context, rubrics=None):
        if context.get("is_small_vespers"):
            return self.resolve_small_vespers_aposticha(context)

        p_off = context.get("pascha_offset")
        if p_off is not None and 1 <= int(p_off) <= 6:
            return {
                "total_count": 4,
                "components": [
                    {"source": "pentecostarion", "id": "paschal_sticheron_1", "count": 1},
                    {"source": "pentecostarion", "id": "paschal_stichera_verses", "count": 3},
                    {"source": "pentecostarion", "id": "pascha_doxastikon", "type": "glory_both_now"},
                ],
                "distribution_summary": "Paschal Stichera with verses (Let God arise...); Glory, Both now: Pascha",
            }
        
        # Check collision override first
        distribution_config = context.get("variables", {}).get("aposticha_distribution")
        if not distribution_config:
            variables = self.resolve_general_case(context).get("variables", {})
            distribution_config = variables.get("aposticha_distribution", {})
        
        # Fall back to base case if empty
        if not distribution_config or distribution_config.get("total_count", 0) == 0:
            base_context = context.copy()
            base_context.pop("season_id", None)
            base_context.pop("pascha_offset", None)
            base_case = self._get_base_general_case(base_context)
            if base_case:
                distribution_config = base_case.get("variables", {}).get("aposticha_distribution", {}) or {}

        # Follow "inherits" references
        visited_inherits = set()
        while distribution_config and "inherits" in distribution_config:
            target_id = distribution_config["inherits"]
            if target_id in visited_inherits:
                break
            visited_inherits.add(target_id)
            cases = self.general_cases.get("logic_definitions", {})
            target_case = None
            for c_k, c_v in cases.items():
                if isinstance(c_v, Mapping) and (c_v.get("id") == target_id or c_k == target_id):
                    target_case = c_v
                    break
            if target_case:
                distribution_config = target_case.get("variables", {}).get("aposticha_distribution", {})
            else:
                break

        total_count = distribution_config.get("total_count", 0)
        distribution = distribution_config.get("distribution", [])
        
        components = []
        for group in distribution:
            source = group.get("source")
            b_type = group.get("type", "resurrection")
            qty = group.get("qty", 1)
            
            for i in range(1, qty + 1):
                item_id = f"aposticha_{b_type}_{i}"
                components.append({"source": source, "id": item_id, "count": 1})
        
        if distribution_config:
            glory_both_now_type = distribution_config.get("glory_both_now")
            if glory_both_now_type:
                components.append({
                    "source": "menaion" if "forefeast" in glory_both_now_type or "feast" in glory_both_now_type or "afterfeast" in glory_both_now_type else "octoechos",
                    "id": glory_both_now_type,
                    "type": "glory_both_now"
                })
            else:
                glory_type = distribution_config.get("glory", "none")
                if glory_type != "none":
                    if "saint" in glory_type:
                        saints = context.get("saints", [])
                        if not (saints and self._saint_has_vespers_aposticha_doxastikon(saints[0], context)):
                            glory_type = "none"
                        elif glory_type == "saint_doxastikon_if_appointed":
                            glory_type = "saint_doxastikon"

                if glory_type != "none":
                    components.append({
                        "source": "menaion" if "saint" in glory_type or "feast" in glory_type else "octoechos",
                        "id": glory_type,
                        "type": "glory"
                    })
                    
                both_now_type = distribution_config.get("both_now", "aposticha_theotokion")
                if both_now_type != "none":
                    components.append({
                         "source": "menaion" if "forefeast" in both_now_type or "feast" in both_now_type or "afterfeast" in both_now_type else "octoechos",
                         "id": both_now_type,
                         "type": "both_now" if glory_type != "none" else "glory_both_now"
                    })
            
        if not components:
             day = context.get("day_of_week", 0)
             season = context.get("season", "ordinary")
             
             is_after_or_fore = bool(
                 context.get("is_afterfeast") or
                 context.get("is_forefeast") or
                 context.get("is_fore_or_afterfeast") or
                 context.get("period") in ("afterfeast", "forefeast")
             )
             
             if season == "lent" and day not in (0, 6):
                  components = [
                       {"source": "triodion", "id": "aposticha_idiomelon", "count": 2},
                       {"source": "octoechos", "id": "aposticha_martyricon", "count": 1},
                       {"source": "triodion", "id": "aposticha_theotokion", "type": "glory_both_now"}
                  ]
             elif is_after_or_fore and day != 0:
                  # Dolnytsky Part II, Case 9 & 14:
                  # Stichera of the Feast/Forefeast on 3; Glory: Saint (if any); Both now: Feast/Forefeast
                  p_name = "forefeast" if context.get("is_forefeast") else "feast"
                  saints = context.get("saints", [])
                  has_saint_dox = bool(saints and self._saint_has_vespers_aposticha_doxastikon(saints[0], context))
                  components = [
                       {"source": "menaion", "id": f"aposticha_{p_name}", "count": 3},
                  ]
                  if has_saint_dox:
                      components.append({"source": "menaion", "id": "doxastikon_saint", "type": "glory"})
                      components.append({"source": "menaion", "id": f"theotokion_{p_name}", "type": "both_now"})
                  else:
                      components.append({"source": "menaion", "id": f"theotokion_{p_name}", "type": "glory_both_now"})
             elif day == 0:
                  tone = context.get("tone", 1)
                  components = [
                       {"source": "octoechos", "id": f"aposticha_resurrection_tone_{tone}", "count": 4},
                       {"source": "octoechos", "id": f"aposticha_theotokion_tone_{tone}", "type": "glory_both_now"}
                  ]
             else:
                  saints = context.get("saints", [])
                  has_saint_dox = bool(saints and self._saint_has_vespers_aposticha_doxastikon(saints[0], context))
                  if has_saint_dox:
                      components = [
                           {"source": "octoechos", "id": "aposticha_daily", "count": 3},
                           {"source": "menaion", "id": "saint_doxastikon", "type": "glory"},
                           {"source": "octoechos", "id": "aposticha_theotokion", "type": "both_now"}
                      ]
                  else:
                      components = [
                           {"source": "octoechos", "id": "aposticha_daily", "count": 3},
                           {"source": "octoechos", "id": "aposticha_theotokion", "type": "glory_both_now"}
                      ]
        return {
            "type": "aposticha",
            "components": components
        }


    @liturgical_source(dolnytsky="Dolnytsky_Typikon_Master.md:4.1.1,L6961-7018")
    def resolve_passion_vespers_readings(self, context, rubrics=None):
        """
        Passion Vespers Readings (Good Friday Evening).
        Citation: Dolnytsky Part IV (Holy Week)
        
        Structure:
        - Special paremias and readings for burial service
        - Apostol from I Corinthians
        - Gospel composite from all four Evangelists (Joseph of Arimathea)
        """
        pascha_offset = context.get("pascha_offset", -100)
        title = context.get("title", "").lower()
        
        # Only applies on Good Friday evening (Pascha offset -2 at evening)
        if pascha_offset != -2 and context.get("feast_id") != "great_friday":
            return None
        
        return {
            "type": "passion_vespers_readings",
            "prokeimenon": {
                "text": "They divided my garments among them, and for my vesture they cast lots.",
                "ref_key": "triodion.prokeimenon_good_friday"
            },
            "paremia_1": {
                "book": "Exodus",
                "chapter": "33:11-23",
                "ref_key": "triodion.paremia_gf_1"
            },
            "paremia_2": {
                "book": "Job",
                "chapter": "42:12-17",
                "ref_key": "triodion.paremia_gf_2"
            },
            "paremia_3": {
                "book": "Isaiah",
                "chapter": "52:13 - 54:1",
                "ref_key": "triodion.paremia_gf_3"
            },
            "epistle": {
                "book": "I Corinthians",
                "chapter": "1:18 - 2:2",
                "ref_key": "triodion.epistle_good_friday",
                "content": "For the word of the Cross is foolishness to those who are perishing..."
            },
            "alleluia": {
                "text": "Save me, O God, for the waters are come in unto my soul.",
                "ref_key": "triodion.alleluia_good_friday"
            },
            "gospel": {
                "composite": True,
                "sources": ["Matthew 27:1-38", "Luke 23:39-43", "Matthew 27:39-54", "John 19:31-37", "Matthew 27:55-61"],
                "ref_key": "triodion.gospel_good_friday_vespers",
                "content": "The Burial of Christ (Composite Gospel)"
            }
        }


    @liturgical_source(dolnytsky="Dolnytsky_Typikon_Master.md:1.2.1,L300-339")
    def resolve_daily_kathisma(self, context, rubrics=None):
        """
        Resolves the daily kathisma for Vespers according to the 4 canonical Psalter schedules:
        - Summer Schedule (All Saints to Sep 21): Mon Eve K6, Tue Eve K9, Wed Eve K12, Thu Eve K15, Fri Eve K18, Sat Eve K1, Sun Eve None.
        - Winter Schedule (Sep 22 to Cheesefare): Weekday Eves K18, Sat Eve K1, Sun Eve None.
        - Lenten Schedule (Great Lent): Sun Eve K4, Weekday Eves K18, Sat Eve K1.
        - Paschal / Feast of the Lord: None.
        """
        day = context.get("day_of_week", 0)
        pascha_offset = context.get("pascha_offset")
        
        rank_val = context.get("rank", 5)
        if isinstance(rank_val, str):
            from engine.utils.type_utils import parse_rank_integer
            try:
                rank_val = parse_rank_integer(rank_val)
            except (ValueError, TypeError) as exc:
                logger.debug("Fallback rank_val=5 for %r in resolve_vespers_kathisma: %s", rank_val, exc)
                rank_val = 5
                
        rank_id = self._get_rank_id(context) if hasattr(self, "_get_rank_id") else context.get("rank")
        is_vigil_or_polyeleos = (
            rank_val in (1, 2) or
            rank_id in ("rank_vigil", "rank_vigil_lord", "rank_vigil_theotokos", "rank_polyeleos") or
            context.get("is_temple_feast") or
            (
                context.get("menaion_class") in ("Class I — Great Feast", "Class II — Vigil")
                and not (
                    pascha_offset == 7
                    and (not context.get("saints") or context.get("dolnytsky_title") == "Antipascha: Sunday of St. Thomas")
                )
            )
        )
        is_great_feast_day = (
            context.get("feast_level") in ("lord", "theotokos") and
            not context.get("is_afterfeast") and
            not context.get("is_forefeast") and
            rank_val <= 2
        )
        is_great_service = is_vigil_or_polyeleos or is_great_feast_day
        is_lent = (
            context.get("season") in ("great_lent", "lent") or
            context.get("season_id") in ("great_lent", "lent") or
            (pascha_offset is not None and -48 <= pascha_offset <= -8)
        )
        
        # Sunday Vespers (celebrated Saturday evening): Kathisma 1 is always sung unless Holy Saturday night
        if day == 0:
            if pascha_offset == -1: # Holy Saturday evening
                return {"type": "none", "number": 0, "ref_key": None, "rubric_note": "No Kathisma on Holy Saturday evening."}
            stasis = "all 3 stases" if (is_great_service or pascha_offset == 6) else "1st stasis"
            return {"type": "kathisma", "number": 1, "ref_key": "horologion.kathisma_1", "rubric_note": f"Kathisma 1 (Blessed is the man, {stasis})"}

        # 1. Paschal & Great Feast of Lord suppression for weekdays
        if context.get("season") in ("bright_week", "pascha") or context.get("season_id") == "pascha" or (pascha_offset is not None and 0 <= pascha_offset <= 5):
            return {"type": "none", "number": 0, "ref_key": None, "rubric_note": "No Kathisma during Bright Week."}
        
        # Weekday & Saturday Polyeleos / Vigil (Dolnytsky §1.2.1, §2.5:1180, §2.16:1618, §3.3.3:2262)
        has_poly_vesp = (
            context.get("has_polyeleos") is True
            or context.get("variables", {}).get("has_polyeleos") is True
            or "POL" in str(context.get("rank_code", ""))
            or "POL" in str(context.get("dolnytsky_rank_code", ""))
            or rank_id in ("rank_polyeleos", "rank_vigil")
            or rank_val == 2
        )
        is_apodosis_k = bool(
            context.get("is_apodosis")
            or context.get("period") == "apodosis"
            or context.get("dolnytsky_rank") == "apodosis"
        )
        if 1 <= day <= 6 and has_poly_vesp and not is_great_feast_day and not (is_apodosis_k and not (context.get("has_polyeleos") or "POL" in str(context.get("dolnytsky_rank_code", "")))):
            return {"type": "kathisma", "number": 1, "ref_key": "horologion.kathisma_1", "rubric_note": "Kathisma 1 (Blessed is the man, 1st antiphon)"}

        # Monday Vespers (celebrated Sunday evening without Polyeleos): Kathisma omitted per Dolnytsky §2.2:1005 (except Lent Sundays 2-6: Kathisma 4)
        if day == 1:
            if is_lent and pascha_offset is not None and -42 <= pascha_offset <= -7:
                return {"type": "kathisma", "number": 4, "ref_key": "horologion.kathisma_4", "rubric_note": "Kathisma 4"}
            return {"type": "none", "number": 0, "ref_key": None, "rubric_note": "No Kathisma on Sunday evening."}

        # Great Feasts and post-Vigil Synaxes (Dec 26, Jan 7 on Mon-Sat) suppress Vespers Kathisma
        # Citation: Dolnytsky §3.5.5 L1738 ("The Kathisma is not taken, in view of the All-Night Vigil that has taken place")
        if is_great_feast_day or ((context.get("month"), context.get("day")) in ((12, 26), (1, 7)) and day != 0):
            return {"type": "none", "number": 0, "ref_key": None, "rubric_note": "Kathisma omitted after All-Night Vigil / Great Feast."}

        # 2. Determine Psalter schedule
        is_lent = (
            context.get("season") in ("great_lent", "lent") or
            context.get("season_id") in ("great_lent", "lent") or
            (pascha_offset is not None and -48 <= pascha_offset <= -8)
        )
        
        schedule_key = "summer"
        if is_lent:
            schedule_key = "lent"
        else:
            # Check calendar window for winter schedule
            date_val = context.get("date")
            mmdd = ""
            if hasattr(date_val, "strftime"):
                mmdd = date_val.strftime("%m%d")
            elif isinstance(date_val, str) and len(date_val) >= 10:
                parts = date_val.split("-")
                if len(parts) == 3:
                    mmdd = f"{parts[1]}{parts[2]}"
                    
            if mmdd:
                # Window 1: Sep 22 to Dec 19
                # Window 2: Jan 15 to Cheesefare Saturday
                if "0922" <= mmdd <= "1219":
                    schedule_key = "winter"
                elif "0115" <= mmdd:
                    if pascha_offset is not None and pascha_offset <= -8:
                        schedule_key = "winter"

        # 3. Load from 02h_logic_psalter.json
        # Vespers for liturgical day `day` is served on evening `eve_day = (day - 1) % 7`
        eve_day = (day - 1) % 7
        psalter_db = getattr(self, "_psalter_db", None)
        if psalter_db is None:
            try:
                psalter_path = os.path.join(getattr(self, "base_dir", "."), "json_db", "02h_logic_psalter.json")
                if os.path.exists(psalter_path):
                    with open(psalter_path, "r", encoding="utf-8") as f:
                        psalter_db = json.load(f)
                    self._psalter_db = psalter_db
            except (OSError, json.JSONDecodeError) as exc:
                self._record_runtime_error("resolve_daily_kathisma.psalter_db", exc)

        if psalter_db and "schedules" in psalter_db and schedule_key in psalter_db["schedules"]:
            entry = psalter_db["schedules"][schedule_key].get("vespers", {}).get(str(eve_day))
            if entry:
                return entry

        # Fallback if DB missing
        if schedule_key == "summer":
            summer_map = {
                0: {"type": "none", "number": 0, "ref_key": None},
                1: {"type": "kathisma", "number": 6, "ref_key": "horologion.kathisma_6", "rubric_note": "Kathisma 6"},
                2: {"type": "kathisma", "number": 9, "ref_key": "horologion.kathisma_9", "rubric_note": "Kathisma 9"},
                3: {"type": "kathisma", "number": 12, "ref_key": "horologion.kathisma_12", "rubric_note": "Kathisma 12"},
                4: {"type": "kathisma", "number": 15, "ref_key": "horologion.kathisma_15", "rubric_note": "Kathisma 15"},
                5: {"type": "kathisma", "number": 18, "ref_key": "horologion.kathisma_18", "rubric_note": "Kathisma 18"},
                6: {"type": "kathisma", "number": 1, "ref_key": "horologion.kathisma_1", "rubric_note": "Kathisma 1"}
            }
            return summer_map.get(eve_day, {"type": "none", "number": 0, "ref_key": None})
            
        return {"type": "kathisma", "number": 18, "ref_key": "horologion.kathisma_18", "rubric_note": "Kathisma 18"}

    def resolve_vespers_kathisma(self, context, rubrics=None):
        """
        Resolves the Kathisma for Vespers (Great or Daily).
        - Sunday (day 0, Sat Eve): Kathisma 1 ("Blessed is the man").
        - Monday (day 1, Sun Eve): None (or Kathisma 4 in Great Lent).
        - Weekdays & Saturday (days 2-6): Sequential Kathisma (Kathisma 18 in winter; 18 on Saturday in summer per Dolnytsky §2.3:1076).
        """
        res = self.resolve_daily_kathisma(context, rubrics)
        if not res or res.get("type") == "none":
            return {"type": "none", "number": 0}
        num = res.get("number")
        if num == 1:
            return {"type": "blessed_is_the_man", "number": 1, "stasis": "first_stasis", "ref_key": "horologion.kathisma_1"}
        return {"type": "numbered_kathisma", "number": num, "ref_key": res.get("ref_key")}

    def check_litiya_trigger(self, context, rubrics=None):
        """
        Check if Litiya should be triggered.
        Returns:
            bool: True if rank is vigil/vigil_lord or force_litiya is True, else False.
        """
        rank = self._get_rank_id(context)
        is_vigil = rank in ("rank_vigil", "rank_vigil_lord")
        return is_vigil or bool(context.get("force_litiya"))

