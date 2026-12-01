"""
Ruthenian Engine - ComplineMixin
Extracted from ruthenian_engine.py during Phase 1 modularization.
"""

from engine.core import liturgical_source

import json
import os
import re
from datetime import date, timedelta
import copy


class ComplineMixin:

    """Mixin providing compline methods for RuthenianEngine."""


    def resolve_great_compline(self, context, rubrics=None):
        """
        Gap 2.5: Great Compline.
        Citation: Dolnytsky Part IV Lines 186-234.
        
        Great Compline (Великоповечір'я) is served on Lenten weekday evenings.
        It has a three-part structure:
          Part 1: Psalms 4, 6, 12, 24, 30, 90 + Great Doxology prayer
          Part 2: Psalm 50, 101 + Prayer of Manasseh
          Part 3: Psalm 69, 142 + Small Doxology + Creed + Canon
        
        During Clean Week, quarters of the Great Canon of St. Andrew are read.
        On Thursday of 5th Week, the entire Great Canon is read.
        
        Returns:
            dict with Great Compline configuration.
        """
        offset = context.get("pascha_offset", None)
        day_of_week = context.get("day_of_week", 0)
        m_val = context.get("month", 0)
        d_val = context.get("day", 0)
        c_type = (
            (rubrics and (rubrics.get("overrides", {}).get("compline_type") or rubrics.get("variables", {}).get("compline_type")))
            or context.get("compline_type")
            or ""
        )

        # Case 1: All-Night Vigil with Great Compline & Litiya (Dolnytsky §1.3.3 & §3.4.8 L1170-1182)
        if c_type == "great_compline_vigil" or (m_val, d_val) in ((12, 25), (1, 6)):
            return {
                "is_great_compline": True,
                "variant": "vigil_with_litiya",
                "has_litiya": True,
                "structure": {
                    "part_1": {
                        "psalms": [4, 6, 12, 24, 30, 90],
                        "god_is_with_us": "solemn_festal_melody",
                        "troparion": "festal_troparion",
                        "note": "Part 1: Psalms + 'God is with us' + Troparion of the Feast",
                    },
                    "part_2": {
                        "psalms": [50, 101],
                        "prayer_of_manasseh": "horologion.prayer_of_manasseh",
                        "kontakion": "festal_kontakion",
                        "note": "Part 2: Psalms 50 & 101 + Prayer of Manasseh + Kontakion of the Feast",
                    },
                    "part_3": {
                        "psalms": [69, 142],
                        "doxology": {"type": "great_sung", "note": "Great Doxology (sung), followed immediately by Litiya and Blessing of Loaves"},
                        "canon": None,
                        "litiya_follows": True,
                        "note": "Part 3: Psalms 69 & 142 + Great Doxology + Litiya + Aposticha + Blessing of Loaves",
                    },
                },
                "prayer_st_ephrem": {"included": False},
                "citation": "Dolnytsky §1.3.3 & §3.4.8 L1170-1182 — All-Night Vigil with Great Compline and Litiya",
            }

        is_cheesefare_gc = offset in (-54, -52)  # Cheesefare Tue/Thu (for Wed/Fri)
        is_holy_week_gc = offset in (-6, -5)     # Great Mon/Tue
        is_lenten = (offset is not None and -48 <= offset <= -9 and day_of_week in (1, 2, 3, 4, 5))

        if not (is_lenten or is_cheesefare_gc or is_holy_week_gc or c_type in ("great_compline", "great_compline_lenten")):
            return {"is_great_compline": False}

        lent_week = (((offset + 48) // 7) + 1) if (offset is not None and -48 <= offset <= -9) else None
        
        # Determine canon for Great Compline
        canon_config = None
        
        # Clean Week (Week 1): Great Canon quarters
        if lent_week == 1 and day_of_week in (1, 2, 3, 4):
            quarter_map = {1: "quarter_1", 2: "quarter_2", 3: "quarter_3", 4: "quarter_4"}
            canon_config = {
                "type": "great_canon_quarter",
                "section": quarter_map.get(day_of_week),
                "key": f"triodion.great_canon.{quarter_map.get(day_of_week)}",
                "note": f"Great Canon of St. Andrew, {quarter_map.get(day_of_week).replace('_', ' ')}",
                "citation": "Dolnytsky IV:190 — Great Canon quarters in Clean Week"
            }
        
        # Thursday of 5th Week: entire Great Canon
        elif lent_week == 5 and day_of_week == 4:
            canon_config = {
                "type": "great_canon_full",
                "key": "triodion.great_canon.full",
                "note": "Entire Great Canon of St. Andrew of Crete with Life of St. Mary of Egypt",
                "citation": "Dolnytsky IV:210 — Full Great Canon on Thursday of 5th Week"
            }
        
        # Regular Lenten Compline: Triodion canon
        else:
            canon_config = {
                "type": "triodion_compline_canon",
                "key": f"triodion.compline_canon.week_{lent_week}.day_{day_of_week}",
                "note": "Triodion Canon of Compline"
            }
        
        return {
            "is_great_compline": True,
            "structure": {
                "part_1": {
                    "psalms": [4, 6, 12, 24, 30, 90],
                    "conclusion": "horologion.great_compline_part1_prayers",
                    "note": "Part 1: Six Psalms + 'With us is God' + Troparia"
                },
                "part_2": {
                    "psalms": [50, 101],
                    "prayer_of_manasseh": "horologion.prayer_of_manasseh",
                    "trisagion": True,
                    "note": "Part 2: Penitential psalms + Prayer of Manasseh"
                },
                "part_3": {
                    "psalms": [69, 142],
                    "doxology": {"type": "read", "note": "Small Doxology"},
                    "canon": canon_config,
                    "creed": True,
                    "note": "Part 3: Psalms + Canon + Creed"
                }
            },
            "prayer_st_ephrem": {
                "included": True,
                "type": "full",
                "note": "Prayer of St. Ephrem with prostrations at conclusion"
            },
            "lent_week": lent_week,
            "citation": "Dolnytsky IV:186-234 — Great Compline"
        }


    def resolve_compline_troparia(self, context, rubrics):
        """
        Determines troparia for Compline.
        Logic:
           - First week of Lent: Specific flow (Great Compline)
           - Lenten Weekdays: Generally Great Compline logic (not typically Small)
           - Standard Weekday: Day Troparion + Temple + God of Fathers
           - Standard Friday: Standard logic (no "God of Fathers" special handling needed usually, but check rubrics)
        """
        c_type = (
            (rubrics and (rubrics.get("overrides", {}).get("compline_type") or rubrics.get("variables", {}).get("compline_type")))
            or context.get("compline_type")
            or ""
        )
        if c_type == "great_compline_vigil":
            return {
                "type": "troparia_stack",
                "components": [
                    {"type": "festal_troparion", "ref_key": "trop_feast"},
                    {"type": "festal_kontakion", "ref_key": "kont_feast"},
                ],
                "citation": "Dolnytsky §3.4.8 L1178 — Troparion and Kontakion of the Feast at Great Compline Vigil",
            }
        v_type = (rubrics and rubrics.get("variables", {}).get("vespers_type")) or context.get("vespers_type")
        if context.get("is_vigil") or v_type == "great_vespers_vigil":
            return {"type": "suppressed", "reason": "Compline omitted due to All-Night Vigil", "components": []}

        # Determine Lenten status
        is_lent = context.get("period") == "triodion" and context.get("is_lenten_day")
        day = context.get("day_of_week")

        is_afterfeast = (
            context.get("is_afterfeast") or
            context.get("is_fore_or_afterfeast") or
            context.get("is_apodosis") or
            context.get("period") in ("afterfeast", "apodosis")
        )
        rank = context.get("rank", 5)
        if isinstance(rank, str):
            from engine.utils.type_utils import parse_rank_integer
            rank = parse_rank_integer(rank)

        # Suppress Octoechos, Temple, and general troparia when negative flag set, during Holy Week, or on Great Feasts of the Lord
        suppress_temple = context.get("suppress_temple_troparia") or (rubrics and rubrics.get("variables", {}).get("suppress_temple_troparia"))
        season = context.get("season_id", "") or context.get("season", "")
        pascha_off = context.get("pascha_offset")
        
        if pascha_off == -7 or context.get("feast_id") == "palm_sunday":
            return {
                "type": "troparia_stack",
                "components": [
                    {"type": "festal_kontakion", "ref_key": "Kontakion of Palm Sunday"}
                ]
            }

        if season == "holy_week" or (pascha_off is not None and -6 <= pascha_off <= -1):
            if pascha_off == -3:
                k_title = "Kontakion of Great Thursday"
            elif pascha_off == -2:
                k_title = "Kontakion of Great Friday"
            elif pascha_off == -1:
                k_title = "Kontakion of Great Saturday"
            else:
                k_title = "Kontakion of the Day (Triodion)"
            return {
                "type": "troparia_stack",
                "components": [
                    {"type": "triodion_kontakion", "ref_key": k_title}
                ]
            }

        if suppress_temple:
            return {
                "type": "troparia_stack",
                "components": [
                    {"type": "festal_kontakion", "ref_key": "Kontakion of the Day"}
                ]
            }

        # Weekday Apodosis (Dolnytsky §2.20:1753): after "It is truly meet", Kontakion of the Feast alone
        if not day == 0 and (context.get("is_apodosis") or context.get("period") == "apodosis"):
            return {
                "type": "troparia_stack",
                "components": [
                    {"type": "festal_kontakion", "ref_key": "kont_feast"}
                ]
            }

        # Polyeleos is rank <= 3
        if not day == 0 and is_afterfeast and rank <= 3:
            return {
                "type": "troparia_stack",
                "components": [
                    {"type": "saint_kontakion", "ref_key": "kont_saint"},
                    {"type": "glory_both_now_feast_kontakion", "ref_key": "kont_feast_glory_both_now"}
                ]
            }
        if day != 0 and (is_afterfeast or context.get("is_forefeast") or context.get("period") in ("forefeast", "afterfeast")) and context.get("date"):
            return {
                "type": "troparia_stack",
                "components": [
                    {"type": "festal_kontakion", "ref_key": "kont_feast"}
                ]
            }
        if False:
            return {
                "type": "troparia_stack",
                "components": [
                    {"type": "saint_kontakion", "ref_key": "kont_saint"},
                    {"type": "glory_both_now_feast_kontakion", "ref_key": "kont_feast_glory_both_now"}
                ]
            }

        if day != 0 and not is_afterfeast and (rank <= 3 or context.get("has_polyeleos")):
            return {
                "type": "troparia_stack",
                "components": [
                    {"type": "saint_kontakion", "ref_key": "kont_saint"}
                ]
            }

        if day == 0:
            tone = context.get("octoechos_tone") or context.get("tone") or 1
            if context.get("is_apodosis") or context.get("period") == "apodosis":
                return {
                    "type": "troparia_stack",
                    "components": [
                        {"type": "festal_kontakion", "ref_key": "Kontakion of the Feast"}
                    ]
                }
            if is_afterfeast and rank <= 3:
                return {
                    "type": "troparia_stack",
                    "components": [
                        {"type": "saint_kontakion", "ref_key": "kont_saint"},
                        {"type": "glory_both_now_feast_kontakion", "ref_key": "kont_feast_glory_both_now"}
                    ]
                }
            if is_afterfeast:
                return {
                    "type": "troparia_stack",
                    "components": [
                        {"type": "sunday_hypakoe", "ref_key": f"octoechos.hypakoe.tone_{tone}", "tone": tone},
                        {"type": "glory_both_now_feast_kontakion", "ref_key": "kont_feast_glory_both_now"}
                    ]
                }
            if context.get("is_forefeast") or context.get("period") == "forefeast":
                return {
                    "type": "troparia_stack",
                    "components": [
                        {"type": "festal_kontakion", "ref_key": "Kontakion of the Forefeast"}
                    ]
                }
            if rank <= 3 or context.get("has_polyeleos"):
                return {
                    "type": "troparia_stack",
                    "components": [
                        {"type": "saint_kontakion", "ref_key": "kont_saint"}
                    ]
                }
            return {
                "type": "troparia_stack",
                "components": [
                    {"type": "sunday_hypakoe", "ref_key": f"octoechos.hypakoe.tone_{tone}", "tone": tone}
                ]
            }

        sequence = []

        # 1. Day Troparion
        # Need to fetch the troparion of the day (e.g. Angels on Monday)
        # Using fixed keys from Octoechos
        day_map = {
             0: "sunday", # Should not be called for Sunday usually?
             1: "monday", 2: "tuesday", 3: "wednesday", 4: "thursday", 5: "friday", 6: "saturday"
        }
        day_key = day_map.get(day, "monday")
        
        # In Lent (Clean Week), we might have different rules, but Typikon Dolnytsky_Typikon_Master.md:4.1.8.5 suggests Great Compline structure.
        # If Small Compline is used in Lent (Friday), logic might differ.
        
        # Standard Weekday Logic (Cheesefare, etc.)
        # Typikon Dolnytsky_Typikon_Master.md:1.4.1: "of the weekday, of the Temple, and 'O God of our fathers'"
        
        # A. Day Troparion
        sequence.append({
            "type": "fixed_ref",
            "ref_key": f"octoechos.troparion.weekday.day_{day}"
        })
        
        # B. Temple Troparion (if not Christ/Theotokos - logic simplified here)
        sequence.append({
             "type": "context_lookup", # Or fixed ref if we knew the temple
             "ref_key": "temple.troparion"
        })
        
        # C. O God of Our Fathers
        sequence.append({
             "type": "fixed_ref",
             "ref_key": "horologion.troparion.god_of_our_fathers_block" # Contains God of Fathers + others
        })

        return {"type": "troparia_stack", "components": sequence}


    def resolve_god_is_with_us(self, context, rubrics):
        # Part I: God is With Us
        if context.get("is_lent"):
            return {"type": "hymn", "mode": "tone_6_lenten", "ref_key": "god_is_with_us"}
        return {"type": "hymn", "mode": "solemn_festal_melody", "ref_key": "god_is_with_us"}


    def resolve_compline_lord_of_hosts(self, context, rubrics=None):
        # Praises Selector at Great Compline
        pascha_off = context.get("pascha_offset")
        season = str(context.get("season", "")).lower()
        season_id = str(context.get("season_id", "")).lower()
        is_lent = (
            bool(context.get("is_lent")) or
            season in ("lent", "great_lent") or
            season_id in ("lent", "great_lent") or
            (pascha_off is not None and -48 <= pascha_off <= -1)
        )
        if is_lent:
            return {
                "type": "praises",
                "ref_key": "lord_of_hosts_tone_6",
                "title": "Lord of Hosts",
                "text": "Lord of hosts, be with us, for in times of distress we have no other helper but You; Lord of hosts, have mercy on us."
            }
        kontakion_key = context.get("variables", {}).get("liturgy_kontakion") or f"{context.get('menaion_key', '')}.kontakion"
        return {
            "type": "kontakion",
            "ref_key": kontakion_key,
            "title": "Kontakion of the Day"
        }


    def resolve_compline_canon(self, context):
        """
        Implements Logic Gate A4: Compline Canon Selector.
        Determines which canon is read at Small Compline.
        """
        day = context.get("day_of_week", 0)
        pascha_off = context.get("pascha_offset")
        season = context.get("season_id", "") or context.get("season", "")

        # 0. Holy Week Small Compline Triodes / Canons
        if season == "holy_week" or (pascha_off is not None and -6 <= pascha_off <= -1):
            if pascha_off == -3:
                return {
                    "type": "triodion_compline_triode",
                    "subject": "great_thursday_triode",
                    "book": "triodion",
                    "note": "Triode of St. Andrew of Crete ('O thou who from the virgin earth...')"
                }
            elif pascha_off == -2:
                return {
                    "type": "triodion_compline_canon",
                    "subject": "great_friday_lamentation",
                    "book": "triodion",
                    "note": "Canon on the Crucifixion of the Lord and the Lamentation of the Theotokos by Symeon the Logothete"
                }

        # 1. Dec 20 – Jan 14 Window (Dolnytsky §3.4.6 L992 & §3.5.5 L1750):
        # From Dec 20 to Jan 14 inclusive, the Octoechos Canon to the Theotokos is NEVER taken.
        m_val = context.get("month", 0)
        d_val = context.get("day", 0)
        in_dec20_jan14 = (m_val == 12 and d_val >= 20) or (m_val == 1 and 1 <= d_val <= 14)
        is_nativity_theophany_forefeast = (
            (m_val == 12 and 20 <= d_val <= 24)
            or (m_val == 1 and 2 <= d_val <= 5)
            or (
                context.get("is_forefeast") and (
                    context.get("feast_id") in ("nativity", "theophany") or
                    context.get("primary_feast_id") in ("nativity", "theophany")
                )
            )
        )
        if is_nativity_theophany_forefeast:
            return {
                "type": "canon",
                "subject": "canon_forefeast",
                "book": "menaion",
                "source": "canon_forefeast",
                "octoechos_theotokos_suppressed": True,
                "note": "Canon of the Forefeast from the Menaion (Octoechos Theotokos Canon omitted, Dolnytsky §3.4.6 L992)",
            }
        if in_dec20_jan14:
            return {
                "type": "suppressed",
                "subject": "none",
                "book": "none",
                "source": "none",
                "octoechos_theotokos_suppressed": True,
                "note": "Octoechos Canon to the Theotokos is omitted from Dec 20 to Jan 14 (Dolnytsky §3.4.6 L992 & §3.5.5 L1750)",
            }

        # 2. General Forefeasts and Afterfeasts (Dolnytsky Part II, Case 9 line 279, Case 14 line 410)
        # During Forefeasts and Afterfeasts, Compline takes the Octoechos Theotokos canon
        if context.get("is_afterfeast") or context.get("is_forefeast") or context.get("period") in ("afterfeast", "forefeast"):
            return {
                "type": "canon",
                "subject": "theotokos",
                "book": "octoechos",
                "source": "canon_theotokos",
                "note": "Canon of the Most Holy Theotokos from the Octoechos in the tone of the week"
            }
        elif context.get("is_feast"):
            feast_id = context.get("feast_id")
            if feast_id in ("eucharist", "ascension", "pentecost") or (pascha_off is not None and 60 <= pascha_off <= 67):
                return {"type": "canon", "subject": "theotokos", "book": "octoechos", "source": "canon_theotokos"}
            is_movable = season in ("triodion", "pentecostarion", "great_lent", "holy_week") or (pascha_off is not None and -70 <= pascha_off <= 67)
            book = "triodion" if is_movable else "menaion"
            return {"type": "canon", "subject": "feast", "book": book, "source": "canon_feast"}
             
        # 2. Friday Night (Saturday Small Compline): Canon to the Departed (Preceded by the Theotokos Canon)
        # Dolnytsky §2.5:1189 & [^696]: Omitted when a feast of the Lord, Theotokos, or Saint with Polyeleos/Vigil falls on Saturday.
        is_polyeleos_or_higher = (
            context.get("rank") in (1, 2, "rank_feast_lord", "rank_feast_theotokos", "rank_vigil", "rank_polyeleos")
            or context.get("has_polyeleos") is True
            or context.get("dolnytsky_rank_code") in ("[POL]", "[VIGIL]", "[LORD]", "[MOG]")
        )
        is_departed_compline = ((day == 6) if "saints" in context else (day == 5)) and not is_polyeleos_or_higher
        if is_departed_compline:
             return {
                 "type": "canon", 
                 "subject": "departed", 
                 "book": "octoechos",
                 "note": "We sing the Theotokion Canon of the Octoechos, and then the Canon to the Departed",
                 "include_theotokos": True
             }
             
        # 3. Lenten Mode weekdays
        offset = context.get("pascha_offset")
        is_lent = (
            context.get("season") == "lent" or 
            context.get("is_lent") or 
            (offset is not None and -48 <= offset <= -8)
        )
        if is_lent and day in [1, 2, 3, 4]:
             # Calculate Lenten Week
             offset_val = offset if offset is not None else -48
             lent_week = ((offset_val + 48) // 7) + 1
             if lent_week == 1:
                  quarter_map = {1: "quarter_1", 2: "quarter_2", 3: "quarter_3", 4: "quarter_4"}
                  q = quarter_map.get(day, "quarter_1")
                  return {
                      "type": "great_canon_quarter",
                      "subject": f"great_canon_{q}",
                      "book": "triodion",
                      "note": f"Great Canon of St. Andrew, {q.replace('_', ' ')}"
                  }
             elif lent_week == 5 and day == 4:
                  return {
                      "type": "great_canon_full",
                      "subject": "great_canon_full",
                      "book": "triodion",
                      "note": "Entire Great Canon of St. Andrew of Crete with Life of St. Mary of Egypt"
                  }
             else:
                  return {
                      "type": "triodion_compline_canon",
                      "subject": "triodion_compline_canon",
                      "book": "triodion",
                      "note": f"Triodion Compline Canon for Week {lent_week}, Day {day}"
                  }
             
        # Default (Mon-Thu, Sat, Sun nights) -> Canon to the Theotokos
        return {"type": "canon", "subject": "theotokos", "book": "octoechos"}

    # MODULE A5: MIDNIGHT OFFICE LOGIC (NOCTURNS)
    # ref: Dolnytsky_Typikon_Master.md:1.5.1.3


    def resolve_compline_type(self, context):
        """
        Determines Compline Type.
        Standard: Small Compline.
        Lent: Great Compline.
        Bright Week: Paschal Hours.
        """
        # Bright Week -> Paschal Hours
        # Check title or triodion_period
        t_period = context.get("triodion_period", "")
        title = context.get("title", "").upper()
        
        if t_period in ["pascha", "bright_week"] or "PASCHA" in title or "BRIGHT" in title:
             return "paschal_hours"
             
        # Lent (Mon-Thu) -> Great Compline
        season = context.get("season", "normal")
        day = context.get("day_of_week")
        if season == "lent" and day in [1,2,3,4]:
             return "great_compline"
             
        # Default
        return "small_compline"

    @liturgical_source(dolnytsky="Dolnytsky_Typikon_Master.md:4.1.7,L7354-7539")
    def check_day_range(self, context, week=None, days=None):
        """
        Checks if the current day falls within the specified Lenten week and days.
        """
        if context.get("season") != "lent":
            return False
            
        offset = context.get("pascha_offset", None)
        if offset is None:
            return False
            
        # Lent starts on Clean Monday, which is offset -48
        # Clean Week is Week 1
        lent_week = ((offset + 48) // 7) + 1
        
        if week is not None and lent_week != week:
            return False
            
        if days is not None:
            day_map = {1: "Mon", 2: "Tue", 3: "Wed", 4: "Thu", 5: "Fri", 6: "Sat", 0: "Sun"}
            current_day_str = day_map.get(context.get("day_of_week"))
            if current_day_str not in days:
                return False
                
        return True
