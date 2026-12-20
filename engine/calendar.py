"""
Ruthenian Engine - CalendarMixin
Extracted from ruthenian_engine.py during Phase 1 modularization.
"""

import json
import os
import re
from datetime import date, timedelta
import copy

def get_liturgical_category(name: str) -> str:
    if not name:
        return "Saint"
    n = name.lower()
    
    # 0. Check for Non-Saint Commemorations (Feasts, Forefeasts, Afterfeasts)
    if "forefeast" in n:
        return "Forefeast"
    if "afterfeast" in n:
        return "Afterfeast"
    if "apodosis" in n or "leave-taking" in n or "leave taking" in n:
        return "Apodosis"
    if any(p in n for p in ["nativity of st. john", "beheading of st. john", "protection of the"]):
        return "Feast"
    if any(w in n for w in ["feast", "nativity", "theophany", "circumcision", "presentation", "meeting", "annunciation", "transfiguration", "dormition", "elevation", "entry"]):
        # Verify it's not a saint name containing these words (use word boundaries to prevent matching "most")
        saint_patterns = [
            r'\bsaint\b',
            r'\bst\b',
            r'\bst\.',
            r'\bven\b',
            r'\bvenerable\b',
            r'\bmartyr\b',
            r'\bapostle\b',
            r'\bprophet\b'
        ]
        if not any(re.search(pat, n) for pat in saint_patterns):
            return "Feast"
    
    # Strip out "equal-to-the-apostles" or "equal to the apostles" for plural/category checks
    n_for_plural = re.sub(r'equal[- ]to[- ]the[- ]apostles?', '', n)
    
    is_plural = False
    
    plural_keywords = [
        r'\bmartyrs\b', r'\bapostles\b', r'\bprophets\b', r'\bvenerables\b', 
        r'\bsaints\b', r'\bfathers\b', r'\bhierarchs\b', r'\bunmercenaries\b',
        r'\bcompanions\b', r'\bothers\b', r'\bfellows\b', r'\bwomen\b', r'\bmonastics\b'
    ]
    if any(re.search(pattern, n_for_plural) for pattern in plural_keywords):
        is_plural = True
    elif re.search(r'\bsts\b', n_for_plural):
        is_plural = True
    elif 'and' in n_for_plural or '&' in n_for_plural:
        is_plural = True
    elif 'those with' in n_for_plural or 'companion' in n_for_plural:
        is_plural = True
    elif ',' in n_for_plural:
        parts = n_for_plural.split(',')
        if len(parts) > 1:
            after_comma = parts[1].strip()
            # It is plural if the text after the comma starts with a saint prefix (indicating a second saint)
            if re.match(r'^(st\.|sts\.|ven\.|st\b|sts\b|ven\b|venerable\b|saint\b|saints\b)', after_comma):
                is_plural = True


    # Check categories by priority
    if "equal-to-the-apostle" in n or "equal to the apostle" in n or "equal to apostle" in n:
        return 'Equal-to-the-Apostles' if is_plural or 'apostles' in n else 'Equal-to-the-Apostle'
    if re.search(r'\bforerunner\b', n) or re.search(r'\bjohn the baptist\b', n):
        return 'Prophet'
    if re.search(r'\bcross\b', n):
        return 'Cross'
    if re.search(r'\bangels?\b|\barchangels?\b', n):
        return 'Angels'
    if re.search(r'\bfools?\b', n):
        return 'Fools for Christ' if is_plural else 'Fool for Christ'
    if re.search(r'\bhieromartyrs?\b', n):
        return 'Hieromartyrs' if is_plural else 'Hieromartyr'
    if (re.search(r'\bvenerable[- ]martyrs?\b', n) or 
        re.search(r'\bmonk[- ]martyrs?\b', n) or 
        re.search(r'\bnun[- ]martyrs?\b', n) or 
        (re.search(r'\bven\b\.?', n) and (re.search(r'\bmart\b\.?', n) or 'martyr' in n))):
        return 'Venerable Martyrs' if is_plural else 'Venerable Martyr'
    if re.search(r'\bvenerable[- ]women\b|\bnuns\b', n):
        return 'Venerable Women'
    if re.search(r'\bvenerable[- ]woman\b|\bnun\b', n):
        return 'Venerable Woman'
    if (re.search(r'\bven\b\.?', n) or re.search(r'\bvenerables?\b', n) or 
        re.search(r'\babbots?\b|\bmonastics?\b|\bmonks?\b', n)):
        return 'Venerables' if is_plural else 'Venerable'
    if (re.search(r'\bbp\b\.?|\bbishops?\b|\bhierarchs?\b', n) or 
        re.search(r'\barchbishops?\b|\bmetropolitans?\b|\bpatriarchs?\b|\bpopes?\b', n)):
        return 'Hierarchs' if is_plural else 'Hierarch'
    if re.search(r'\bmartyresses\b|\bwomen[- ]martyrs\b', n):
        return 'Women Martyrs'
    if re.search(r'\bmartyress\b|\bwoman[- ]martyr\b', n):
        return 'Woman Martyr'
    if (re.search(r'\bmart\b\.?', n) or re.search(r'\bmartyrs?\b', n) or 
        re.search(r'\bgreat[- ]martyrs?\b|\bgreatmartyrs?\b|\bprotomartyrs?\b', n)):
        return 'Martyrs' if is_plural else 'Martyr'
    if re.search(r'\bap\b\.?|\bapostles?\b|\bevangelists?\b', n):
        return 'Apostles' if is_plural else 'Apostle'
    if re.search(r'\bprophets?\b|\bprophetesses?\b|\bprop\b\.?', n):
        return 'Prophets' if is_plural else 'Prophet'
    if 'unmercenar' in n:
        return 'Unmercenaries' if is_plural else 'Unmercenary'
    if re.search(r'\bfathers\b', n):
        return 'Holy Fathers'
        
    return 'Saints' if is_plural else 'Saint'


class CalendarMixin:

    """Mixin providing calendar methods for RuthenianEngine."""


    def resolve_forefeast_period(self, context):
        """
        Gap 1.4 Helper: Tags the current day with forefeast/afterfeast/apodosis period.
        This data is already detected in resolve_general_case from dolnytsky_title text,
        but this resolver provides explicit tagging for external consumers.
        
        Returns:
            dict with period info or None if normal period.
        """
        d_title = context.get("dolnytsky_title", "")
        d_commem = context.get("dolnytsky_commemoration", "")
        full_text = f"{d_title} {d_commem}".lower()
        
        if "forefeast" in full_text:
            return {"period": "forefeast", "source": "dolnytsky_calendar"}
        elif "afterfeast" in full_text:
            return {"period": "afterfeast", "source": "dolnytsky_calendar"}
        elif "apodosis" in full_text:
            return {"period": "apodosis", "source": "dolnytsky_calendar"}
        
        return {"period": "normal"}

    # =========================================================================
    # END SPRINT 1
    # =========================================================================

    # =========================================================================
    # SPRINT 2: SMALL VESPERS + ANNOTATIONS + DATA ENRICHMENT
    # =========================================================================


    def calculate_pascha(self, year: int) -> date:
        """Calculates Pascha date for given year based on self.paschalion (julian or gregorian)."""
        if getattr(self, "paschalion", "gregorian") == "julian":
            # Orthodox/Julian Pascha Calculation (Julian Algorithm)
            # Based on Meeus/Jones/Butcher
            a = year % 4
            b = year % 7
            c = year % 19
            d = (19 * c + 15) % 30
            e = (2 * a + 4 * b - d + 34) % 7
            month = (d + e + 114) // 31
            day = ((d + e + 114) % 31) + 1
            
            # Result is Julian Date. Convert to Gregorian via dynamic century delta
            # (e.g., +10 for 1583..1699, +11 for 1700..1799, +12 for 1800..1899,
            #  +13 for 1900..2099, +14 for 2100..2199, +15 for 2200).
            pascha_julian = date(year, month, day)
            century_shift = (year // 100) - (year // 400) - 2
            pascha_gregorian = pascha_julian + timedelta(days=century_shift)
            return pascha_gregorian
        else:
            # Gregorian Pascha Calculation (Meeus/Jones/Butcher Algorithm)
            a = year % 19
            b = year // 100
            c = year % 100
            d = b // 4
            e = b % 4
            f = (b + 8) // 25
            g = (b - f + 1) // 3
            h = (19 * a + b - d - g + 15) % 30
            i = c // 4
            k = c % 100 % 4
            l = (32 + 2 * e + 2 * i - h - k) % 7
            m = (a + 11 * h + 22 * l) // 451
            month = (h + l - 7 * m + 114) // 31
            day = ((h + l - 7 * m + 114) % 31) + 1
            return date(year, month, day)

    def _get_menologion_date(self, target_date):
        """Convert civil Gregorian date to Menologion (month, day) date for Old Julian."""
        if getattr(self, "calendar_source", "ugcc_official") == "julian":
            y = target_date.year
            julian_offset = (y // 100) - (y // 400) - 2
            return target_date - timedelta(days=julian_offset)
        return target_date

    def get_liturgical_context(self, target_date):
        year = target_date.year
        menologion_date = self._get_menologion_date(target_date)
        
        # Almanac fast-path check
        almanac = self._get_almanac(year)
        if almanac:
            date_str = target_date.isoformat()
            if date_str in almanac.get("days", {}):
                day_context = copy.deepcopy(almanac["days"][date_str])
                day_context["_almanac_used"] = True
                if self.temple_feast_date and self.temple_feast_date == (menologion_date.month, menologion_date.day):
                    day_context["is_temple_feast"] = True
                    day_context["temple_type"] = getattr(self, "temple_type", "saint")
                    if getattr(self, "temple_patron", None):
                        day_context["temple_patron"] = self.temple_patron
                self._enrich_classification_fields(day_context)
                self._attach_parish_customizer(day_context)
                day_context["recension"] = self.version_id
                day_context["specific_menaion_sunday"] = self.get_specific_menaion_sunday(
                    menologion_date, day_context.get("pascha_offset")
                )
                return day_context

        pascha = self.calculate_pascha(year)
        
        delta = (target_date - pascha).days;
        weekday = (target_date.weekday() + 1) % 7;
        season_id = "octoechos"
        if -70 <= delta < 0:
            season_id = "triodion"
        elif 0 <= delta <= 56:
            season_id = "pentecostarion"
        is_temple_feast = bool(
            self.temple_feast_date and self.temple_feast_date == (menologion_date.month, menologion_date.day))
        
        # Menaion Key Synthesis
        menaion_key = f"menaion.{menologion_date.month:02d}{menologion_date.day:02d}"
            
        # [NEW] Dolnytsky Calendar API Logic
        dolnytsky_data = self._lookup_dolnytsky_calendar(menologion_date, delta)
        
        # Derived Season (Legacy/Compat)
        season = "ordinary"
        triodion_period = self._get_triodion_period_name(delta)
        
        if season_id == "triodion":
            if triodion_period in ["great_lent", "clean_monday"] or triodion_period.startswith("sunday_") and -48 <= delta <= -8:
                 season = "lent"
            elif triodion_period == "palm_sunday":
                 season = "lent"
            elif triodion_period.startswith("holy_"):
                 season = "holy_week"
            elif triodion_period in ["pre_lent", "cheesefare"] or triodion_period.startswith("sunday_publican") or triodion_period.startswith("sunday_prodigal") or triodion_period.startswith("sunday_meatfare") or triodion_period.startswith("sunday_cheesefare"):
                 season = "pre_lent"
        elif season_id == "pentecostarion":
             if 39 <= delta <= 47:
                 season = "Ascension"
             elif 49 <= delta <= 55:
                 season = "Pentecost"
             elif 60 <= delta <= 67:
                 season = "Eucharist"
             else:
                 season = "pascha" if delta < 39 else "ordinary"
        elif season_id == "octoechos":
             # Check for Christmas / Theophany seasons (uses Menologion date)
             m, d = menologion_date.month, menologion_date.day
             if (m == 11 and d >= 15) or (m == 12 and d <= 24):
                 season = "Nativity_Fast"
             elif (m == 12 and d >= 25) or (m == 1 and d <= 4):
                 season = "Christmas"
             elif (m == 1 and d >= 5 and d <= 14):
                 season = "Theophany"
            
        # --- TONE CALCULATION (Octoechos 1-8) ---
        # Citation: Dolnytsky Part V, "Second Sunday after the Descent of the Holy Spirit":
        #   "With this Sunday begins the cycle of tones."
        # The 2nd Sunday after Pentecost (= Pascha + 63) is when Tone 1 begins.
        # All Saints (Pascha + 56) is the last Sunday of the Pentecostarion.
        # During the Pentecostarion, tones align numerically from Thomas Sunday.
        # Before the current year's Pascha, tones continue from the previous year.
        tone_cycle_start_offset = 63  # 2nd Sunday after Pentecost = Pascha + 63
        thomas_sunday_offset = 7  # Thomas Sunday = Pascha + 7
        
        if 0 <= delta <= 6:
            # Bright Week daily rotation (skipping Tone 7 on Bright Saturday)
            bright_week_tones = {0: 1, 1: 2, 2: 3, 3: 4, 4: 5, 5: 6, 6: 8}
            tone = bright_week_tones[delta]
        elif 7 <= delta <= 56:
            # Pentecostarion (Thomas Sunday through All Saints):
            # Tones align 1-8 numerically from Thomas Sunday
            weeks_since_thomas = (delta - thomas_sunday_offset) // 7
            tone = (weeks_since_thomas % 8) + 1
        elif delta >= 57:
            # After All Saints: formal Octoechos cycle
            # Tone 1 = 2nd Sunday after Pentecost (offset 63)
            weeks_since_start = (delta - tone_cycle_start_offset) // 7
            tone = (weeks_since_start % 8) + 1
        else:
            # Before current year's Pascha (delta < 0):
            # Calculate from PREVIOUS year's Pascha + 63 (2nd Sun after Pentecost)
            prev_year = year - 1
            if self.paschalion == "julian":
                a2 = prev_year % 4; b2 = prev_year % 7; c2 = prev_year % 19
                d2 = (19 * c2 + 15) % 30; e2 = (2 * a2 + 4 * b2 - d2 + 34) % 7
                m2 = (d2 + e2 + 114) // 31; dy2 = ((d2 + e2 + 114) % 31) + 1
                prev_pascha = date(prev_year, m2, dy2) + timedelta(days=13)
            else:
                a2 = prev_year % 19; b2 = prev_year // 100; c2 = prev_year % 100
                d2 = b2 // 4; e2 = b2 % 4; f2 = (b2 + 8) // 25; g2 = (b2 - f2 + 1) // 3
                h2 = (19 * a2 + b2 - d2 - g2 + 15) % 30; i2 = c2 // 4; k2 = c2 % 4
                l2 = (32 + 2 * e2 + 2 * i2 - h2 - k2) % 7
                m2 = (a2 + 11 * h2 + 22 * l2) // 451
                mo2 = (h2 + l2 - 7 * m2 + 114) // 31
                dy2 = ((h2 + l2 - 7 * m2 + 114) % 31) + 1
                prev_pascha = date(prev_year, mo2, dy2)
            
            prev_thomas = prev_pascha + timedelta(days=7)
            prev_tone_start = prev_pascha + timedelta(days=63)  # 2nd Sun after Pentecost
            days_since_prev_start = (target_date - prev_tone_start).days
            if days_since_prev_start >= 0:
                weeks_since_start = days_since_prev_start // 7
                tone = (weeks_since_start % 8) + 1
            else:
                tone = 1  # Fallback (should not happen in practice)
                
        # Lazarus Saturday, Palm Sunday, and Holy Week: weekly Octoechos tone is completely suspended
        if delta is not None and -8 <= delta <= -1:
            tone = None

        # --- EOTHINON GOSPEL CYCLE (1-11, Sundays only) ---
        # Citation: The 11 Resurrection Gospels rotate weekly starting from Thomas Sunday.
        # Only meaningful on Sundays. On non-Sundays, eothinon is None.
        eothinon = None
        if weekday == 0:  # Sunday
            if delta >= 56:
                weeks_since_all_saints = (delta - 56) // 7
                eothinon = (weeks_since_all_saints % 11) + 1
            elif 7 <= delta <= 49:
                paschal_eothina = {
                    7: 1, 14: 3, 21: 4, 28: 7, 35: 8, 42: 10, 49: None
                }
                eothinon = paschal_eothina.get(delta)
            elif delta < 0:
                # Palm Sunday (offset -7) is a Class 1 Great Feast of the Lord: Eothinon suppressed
                if delta == -7:
                    eothinon = None
                else:
                    # Before current year's Pascha — use previous year's All Saints
                    prev_all_saints = prev_pascha + timedelta(days=56)
                    days_since_prev_all_saints = (target_date - prev_all_saints).days
                    if days_since_prev_all_saints >= 0:
                        weeks = days_since_prev_all_saints // 7
                        eothinon = (weeks % 11) + 1
                    if eothinon is None:
                        eothinon = 1  # fallback
            # Bright Week / Pascha Sunday: no standard Eothinon
            if 0 <= delta <= 6:
                eothinon = None

        # --- DEFAULT RANK ---
        # Will be overridden by resolve_rubrics if Menaion data specifies a higher rank.
        rank = 5  # Simple (default)
        if weekday == 0:
            rank = 4  # Sunday with no special saint = Rank 4

        floating_comms = self.get_floating_menaion_commemorations(menologion_date, weekday, delta)
        specific_sun = self.get_specific_menaion_sunday(menologion_date, delta)

        context = {
            "date": target_date.isoformat(), 
            "civil_date": target_date.isoformat(),
            "menologion_date": menologion_date.isoformat(),
            "year": year, 
            "month": menologion_date.month, 
            "day": menologion_date.day,
            "civil_month": target_date.month,
            "civil_day": target_date.day,
            "day_of_week": weekday, 
            "pascha_offset": delta,
            "triodion_period": triodion_period, 
            "season_id": season_id, 
            "season": season,
            "tone": tone,
            "tone_of_week": tone,       # Alias: resolvers use this name
            "eothinon": eothinon,
            "eothinon_number": eothinon, # Alias: resolve_matins_gospel & exapostilarion use this
            "rank": rank,
            "is_temple_feast": is_temple_feast,
            "temple_type": getattr(self, "temple_type", "saint"),
            "temple_patron": getattr(self, "temple_patron", None),
            "is_after_lucan_jump": self.is_after_lucan_jump(menologion_date),
            "specific_menaion_sunday": specific_sun,
            "floating_commemorations": floating_comms,
            "menaion_key": menaion_key,
            "triodion_week": (delta + 48) // 7 + 1 if -70 <= delta <= -1 else 1,
            "weeks_after_pentecost": (delta - 49) // 7 + 1 if delta >= 49 else None,
            "octoechos_theme": {
                0: "resurrection",
                1: "repentance_angels",
                2: "repentance_forerunner",
                3: "cross_theotokos",
                4: "apostles_nicholas",
                5: "cross_theotokos",
                6: "saints_dead"
            }.get(weekday, "general"),
            "deacon_count": 1,
            "concelebrating": False
        }
        
        # Merge Dolnytsky Data
        context.update(dolnytsky_data)
        if floating_comms:
            labels = {
                "saturday_before_exaltation": "Saturday before Exaltation",
                "sunday_before_exaltation": "Sunday before Exaltation",
                "saturday_after_exaltation": "Saturday after Exaltation",
                "sunday_after_exaltation": "Sunday after Exaltation",
                "saturday_demetrius_souls": "Demetrius Soul Saturday",
                "saturday_before_nativity": "Saturday before Nativity",
                "sunday_before_nativity": "Sunday before Nativity",
                "saturday_after_nativity": "Saturday after Nativity",
                "sunday_after_nativity": "Sunday after Nativity",
                "saturday_before_theophany": "Saturday before Theophany",
                "sunday_before_theophany": "Sunday before Theophany",
                "saturday_after_theophany": "Saturday after Theophany",
                "sunday_after_theophany": "Sunday after Theophany",
                "sunday_zacchaeus": "Sunday of Zacchaeus",
            }
            existing_comm = context.get("dolnytsky_commemoration") or ""
            extra_labels = [labels[c] for c in floating_comms if c in labels and labels[c].lower() not in existing_comm.lower()]
            if extra_labels:
                context["dolnytsky_commemoration"] = (
                    f"{existing_comm}; {'; '.join(extra_labels)}" if existing_comm else "; ".join(extra_labels)
                )
        
        # [NEW] Phase 13: Late Service Logic (Civil Day Overlap)
        # Determine if there is an evening service *on this civil day* (e.g. Presanctified on Friday evening)
        late_service = None
        if season == "lent":
            # Note: day_of_week is 0-6 (Sun-Sat). User said "wednesday... presanctified".
            # Wednesday = 3. Friday = 5.
            if weekday in [3, 5]: # Wed & Fri
                 late_service = "presanctified_vespers"
            elif weekday in [1, 2, 4]: # Mon, Tue, Thu
                 late_service = "aliturgical"
        
        context["late_service_type"] = late_service
        context["recension"] = self.version_id

        self._enrich_classification_fields(context)
        self._attach_parish_customizer(context)
        return context

    def _attach_parish_customizer(self, context):
        """Attaches parish profile, temple patron, and hierarchical metadata to context."""
        parish_profile = getattr(self, "parish_profile", {}) or {}
        temple_info = parish_profile.get("temple", {})
        hierarchy_info = getattr(self, "hierarchy", {}) or parish_profile.get("hierarchy", {})

        context["temple_patron"] = getattr(self, "temple_patron", None) or temple_info.get("name", "St. Nicholas")
        context["temple_type"] = getattr(self, "temple_type", None) or temple_info.get("type", "saint")
        context["temple_patron_title"] = temple_info.get("dismissal_title", None)
        context["hierarchy"] = hierarchy_info
        context["parish_profile"] = parish_profile

        # Flatten hierarchy keys for litany lookups if present
        if hierarchy_info:
            if "pope_name" in hierarchy_info:
                context["pope_name"] = hierarchy_info["pope_name"]
            if "pope_sede_vacante" in hierarchy_info:
                context["sede_vacante_pope"] = hierarchy_info["pope_sede_vacante"]
            if "patriarch_name" in hierarchy_info:
                context["patriarch_name"] = hierarchy_info["patriarch_name"]
            if "patriarch_sede_vacante" in hierarchy_info:
                context["sede_vacante_patriarch"] = hierarchy_info["patriarch_sede_vacante"]
            if "metropolitan_name" in hierarchy_info:
                context["metropolitan_name"] = hierarchy_info["metropolitan_name"]
            if "metropolitan_sede_vacante" in hierarchy_info:
                context["sede_vacante_metropolitan"] = hierarchy_info["metropolitan_sede_vacante"]
            if "bishop_name" in hierarchy_info:
                context["bishop_name"] = hierarchy_info["bishop_name"]
            if "bishop_sede_vacante" in hierarchy_info:
                context["sede_vacante_bishop"] = hierarchy_info["bishop_sede_vacante"]

    def _enrich_classification_fields(self, context):
        # 1. Determine Triodion Book
        triodion_book = "N/A"
        season_id = context.get("season_id", "")
        season = context.get("season", "")
        pascha_offset = context.get("pascha_offset")
        if season_id == "triodion" or season in ["lent", "pre_lent"]:
            triodion_book = "Lenten"
        elif (season_id == "pentecostarion" or season in ["pascha", "pentecostarion"]) or (pascha_offset is not None and 0 <= pascha_offset <= 68):
            triodion_book = "Floral"
            
        # 2. Determine Menaion Book and Class
        # Compare rank priority to determine rank_code (smaller priority number is higher rank)
        rank_priority = {
            "[LORD]": 1, "LORD": 1, "[MOG]": 1, "THEOTOKOS": 1,
            "[VIGIL]": 2, "VIGIL": 2, "[POL]": 3, "POLYELEOS": 3,
            "[GT DOX]": 4, "GT_DOX": 4, "[6 SM]": 5, "SIX": 5,
            "[ALLELUIA]": 6, "ALLELUIA": 6,
            "[4 A+G]": 6, "[4 TR]": 7, "[4 NO]": 8, "SIMPLE": 6, "NO": 8
        }
        code_1 = context.get("dolnytsky_rank_code") or ""
        code_2 = context.get("fixed_rank_code") or ""
        p1 = rank_priority.get(code_1, 8)
        p2 = rank_priority.get(code_2, 8)
        rank_code = code_1 if p1 <= p2 else code_2
        if not rank_code:
            rank_code = code_1 or code_2
        context["rank_code"] = rank_code
            
        rank_val = self.calculate_rank(context)
        if context.get("day_of_week") == 0 and rank_val > 4:
            rank_val = 4
        context["rank"] = rank_val
        
        # Check if Festal vs General
        is_festal = rank_code in ["[LORD]", "LORD", "[MOG]", "THEOTOKOS", "[VIGIL]", "VIGIL", "[POL]", "POLYELEOS"] or rank_val <= 2
        
        class_num = "V"
        class_label = "Simple"
        
        # 1. High solemnity rank_val == 1 overrides any simple rank codes (handles movable Great Feasts)
        if rank_val == 1:
            class_num = "I"
            class_label = "Great Feast"
        # 2. Prioritize rank_code mapping if not a Great Feast of the Lord/Theotokos
        elif rank_code in ["[LORD]", "LORD", "[MOG]", "THEOTOKOS"]:
            class_num = "I"
            class_label = "Great Feast"
        elif rank_code in ["[VIGIL]", "VIGIL"]:
            class_num = "II"
            class_label = "Vigil"
        elif rank_code in ["[POL]", "POLYELEOS"]:
            class_num = "III"
            class_label = "Polyeleos"
        elif rank_code in ["[GT DOX]", "GT_DOX"]:
            class_num = "IV"
            class_label = "Great Doxology"
        elif rank_code in ["[6 SM]", "SIX"]:
            class_num = "V"
            class_label = "Six-Stichera"
        elif rank_code in ["[4 A+G]", "[4 NO]", "[4 TR]", "[ALLELUIA]", "ALLELUIA", "SIMPLE", "NO"]:
            class_num = "V"
            class_label = "Simple"
        # 3. If no match in rank_code, check other rank_val cases
        else:
            if rank_val == 2:
                class_num = "II"
                class_label = "Vigil"
            elif rank_val == 3:
                class_num = "IV"
                class_label = "Great Doxology"
            elif rank_val == 4:
                if context.get("day_of_week") == 0:
                    class_num = "V"
                    class_label = "Simple"
                else:
                    class_num = "V"
                    class_label = "Six-Stichera"
            else:
                class_num = "V"
                class_label = "Simple"
            
        context["triodion_book"] = triodion_book
        context["menaion_book"] = "Festal" if is_festal else "General"
        context["menaion_class"] = f"Class {class_num} — {class_label}"
        context["solemnity_class"] = "Simple" if class_label == "Simple" else f"Class {class_num} — {class_label}"
        if rank_code in ["[LORD]", "LORD"] or (rank_val == 1 and context.get("feast_level") == "lord"):
            context["ssjc_festal_class"] = "major_lord"
        elif rank_code in ["[MOG]", "THEOTOKOS"] or (rank_val == 1 and context.get("feast_level") == "theotokos"):
            context["ssjc_festal_class"] = "major_theotokos"
        elif rank_code in ["[VIGIL]", "VIGIL"]:
            context["ssjc_festal_class"] = "major_saint"
        elif rank_code in ["[POL]", "POLYELEOS"]:
            context["ssjc_festal_class"] = "minor_V"
        elif rank_code in ["[GT DOX]", "GT_DOX"] or rank_val == 3:
            context["ssjc_festal_class"] = "minor_VI"
        else:
            context["ssjc_festal_class"] = "simple"
        
        # 3. Determine Commemoration and Categories
        comm_val = context.get("dolnytsky_commemoration", "None") or "None"
        parts = []
        if comm_val != "None":
            cleaned_comm = comm_val.rstrip(".")
            parts = [p.strip() for p in re.split(
                r';|(?<!\bSt)(?<!\bSts)(?<!\bVen)(?<!\bBp)(?<!\bAp)(?<!\bAps)(?<!\bMetr)(?<!\bArchbp)(?<!\bPatr)(?<!\bMart)(?<!\bProp)\.\s+', 
                cleaned_comm, 
                flags=re.IGNORECASE
            ) if p.strip()]
            
        context["commemoration_parts"] = parts
        context["saint_categories"] = [get_liturgical_category(p) for p in parts]

        # 4. Canonical Status Flags (Enriched to prevent title substring matching downstream)
        m, d = context.get("month"), context.get("day")
        if not m or not d:
            dt = context.get("date")
            if isinstance(dt, str) and len(dt) >= 10:
                try:
                    m, d = int(dt[5:7]), int(dt[8:10])
                except (ValueError, IndexError):
                    pass

        # Paramony detection
        if (m == 12 and d == 24) or (m == 1 and d == 5) or context.get("feast_id") in ("paramony_nativity", "paramony_theophany"):
            context["is_paramony"] = True

        # Primary feast ID resolution
        if not context.get("primary_feast_id"):
            f_id = context.get("feast_id")
            if f_id:
                context["primary_feast_id"] = f_id
            elif m == 12 and d == 25:
                context["primary_feast_id"] = "nativity"
            elif m == 1 and d == 6:
                context["primary_feast_id"] = "theophany"
            elif m == 9 and d == 14:
                context["primary_feast_id"] = "exaltation_cross"
            elif m == 3 and d == 25:
                context["primary_feast_id"] = "annunciation"

        # Afterfeast / Forefeast / Apodosis canonical flags
        period = context.get("period", "")
        if period == "afterfeast" or context.get("is_afterfeast"):
            context["is_afterfeast"] = True
        if period == "forefeast" or context.get("is_forefeast"):
            context["is_forefeast"] = True
        if period == "apodosis" or context.get("is_apodosis"):
            context["is_apodosis"] = True

        # 5. Dolnytsky Part III §3.6.3 (ll. 2426-2448) Meeting Afterfeast/Apodosis Window (Feb 3-9)
        is_meeting_afterfeast = False
        if m == 2 and d is not None and 3 <= d <= 9 and pascha_offset is not None:
            apod_off = self._get_meeting_apodosis_offset(pascha_offset, m, d) if hasattr(self, "_get_meeting_apodosis_offset") else None
            if apod_off is not None:
                if pascha_offset < apod_off:
                    is_meeting_afterfeast = True
                elif pascha_offset == apod_off and d < 9:
                    context["is_apodosis"] = True
                    context["period"] = "apodosis"
                elif pascha_offset > apod_off:
                    context["is_apodosis"] = False
                    context["is_afterfeast"] = False
                    context["is_fore_or_afterfeast"] = False
                    context["period"] = ""
                    context.pop("feast_level", None)
                    context.pop("linked_feast", None)
                    for title_k in ("dolnytsky_title", "dolnytsky_commemoration", "title"):
                        t_val = context.get(title_k)
                        if isinstance(t_val, str) and "apodosis" in t_val.lower():
                            cleaned_t = re.sub(
                                r"\s*;?\s*Apodosis\s+of\s+the\s+Meeting(?:\s+of\s+the\s+Lord)?",
                                "",
                                t_val,
                                flags=re.IGNORECASE,
                            ).strip(" ;.")
                            context[title_k] = cleaned_t
                    if isinstance(context.get("saints"), list):
                        context["saints"] = [
                            s for s in context["saints"]
                            if "apodosis" not in str(s.get("name", "")).lower()
                            and "apodosis" not in str(s.get("id", "")).lower()
                        ]
                    if context.get("dolnytsky_rank") == "GT_DOX":
                        context["dolnytsky_rank"] = "SIMPLE"
                        context["dolnytsky_rank_code"] = "[4 TR]"
                        context["rank"] = 5
                    if -48 <= pascha_offset <= -1:
                        context["season"] = "lent"
                    elif -70 <= pascha_offset <= -49:
                        context["season"] = "pre_lent"
        context["is_meeting_afterfeast"] = is_meeting_afterfeast

        # 6. POL-PAS-04 4-Season Congregational Ordinary Rotation
        # Season IV (Nov 15 - Feb 2 inclusive) holds through Candlemas even if Triodion starts in Jan.
        if m is not None and d is not None and (
            (m == 11 and d >= 15) or m == 12 or m == 1 or (m == 2 and d <= 2)
        ):
            ord_idx = 4
            ord_id = "season_4_winter_nativity_theophany"
            ord_label = "Winter Ordinary (Nativity Fast to Candlemas, Nov 15 – Feb 2)"
        elif pascha_offset is not None and -70 <= pascha_offset <= -1:
            ord_idx = 1
            ord_id = "season_1_triodion_lent"
            ord_label = "Triodion & Great Lent Penitential Plainchant"
        elif pascha_offset is not None and 0 <= pascha_offset <= 56:
            ord_idx = 2
            ord_id = "season_2_pentecostarion_paschaltide"
            ord_label = "Pentecostarion / Paschaltide (Pascha to All Saints)"
        else:
            ord_idx = 3
            ord_id = "season_3_post_pentecost_octoechos"
            ord_label = "Standard Ordinary (1905 Lviv / Obikhod)"
        context["ordinary_season_index"] = ord_idx
        context["ordinary_season_id"] = ord_id
        context["ordinary_season_label"] = ord_label


    def _lookup_dolnytsky_calendar(self, target_date, delta):
        """
        Looks up the Dolnytsky Part 5 liturgical calendar for a given date.
        Returns a dict with dolnytsky_rank, dolnytsky_commemoration, dolnytsky_title.
        
        Priority: Movable overrides (Pascha offset) > Fixed calendar (Menaion date).
        
        Rank Code Mapping (from Dolnytsky Part 5):
          [LORD]     → Great Feast of the Lord (Rank 1)
          [MOG]      → Great Feast of the Theotokos (Rank 1)
          [VIGIL]    → Vigil-rank saint (Rank 2)
          [POL]      → Polyeleos-rank saint (Rank 2)
          [GT DOX]   → Great Doxology (Rank 3)
          [6 SM]     → Six stichera, small (Rank 4)
          [4 A+G]    → Saint on 4, Apostle & Gospel (Rank 4)
          [4 NO]     → Saint on 4, no special features (Rank 5)
          [4 TR]     → Saint on 4, Troparion (Rank 5)
        """
        result = {"saints": [], "calendar_saints": []}
        
        # ── 1. MOVABLE CYCLE OVERRIDES (Dolnytsky Part V) ──────────────────
        movable_overrides = {
            # Lenten Triodion
            -50: ("Cheesefare Saturday — Holy Ascetics", "GT_DOX"),
            -43: ("Saturday of St. Theodore", "GT_DOX"),
            -36: ("Second Saturday of Lent", "ALLELUIA"),
            -29: ("Third Saturday of Lent", "ALLELUIA"),
            -22: ("Fourth Saturday of Lent", "ALLELUIA"),
            -15: ("Saturday of the Akathist", "GT_DOX"),
            -8: ("Lazarus Saturday", "LORD"),
            -7: ("Palm Sunday: Entrance of Our Lord into Jerusalem", "LORD"),
            -6: ("Great and Holy Monday", "LORD"),
            -5: ("Great and Holy Tuesday", "LORD"),
            -4: ("Great and Holy Wednesday", "LORD"),
            -3: ("Great and Holy Thursday", "LORD"),
            -2: ("Great and Holy Friday", "LORD"),
            -1: ("Great and Holy Saturday", "LORD"),
             # Paschal Cycle
              0: ("Pascha: RESURRECTION OF CHRIST", "LORD"),
              1: ("Bright Monday", "LORD"),
              2: ("Bright Tuesday", "LORD"),
              3: ("Bright Wednesday", "LORD"),
              4: ("Bright Thursday", "LORD"),
              5: ("Bright Friday", "LORD"),
              6: ("Bright Saturday", "LORD"),
             39: ("Ascension of Our Lord", "LORD"),
             49: ("Pentecost: Sunday of the Holy Trinity", "LORD"),
             50: ("Monday of the Holy Spirit", "LORD"),
             60: ("Solemnity of the Holy Eucharist", "LORD"),
            # Apodoses
             31: ("Apodosis of Mid-Pentecost", "GT_DOX"),
             47: ("Apodosis of Ascension", "GT_DOX"),
             55: ("Apodosis of Pentecost", "GT_DOX"),
             67: ("Apodosis of the Eucharist", "GT_DOX"),
            # Theotokos
             68: ("Co-Suffering of the Most Holy Theotokos", "POLYELEOS"),
        }
        
        if delta in movable_overrides:
            title, rank = movable_overrides[delta]
            result["dolnytsky_title"] = title
            result["dolnytsky_rank"] = rank
            result["dolnytsky_source"] = "movable_cycle_override"
            # Map movable rank string back to code
            rank_code_map = {
                "LORD": "[LORD]",
                "THEOTOKOS": "[MOG]",
                "VIGIL": "[VIGIL]",
                "POLYELEOS": "[POL]",
                "GT_DOX": "[GT DOX]",
                "ALLELUIA": "[ALLELUIA]"
            }
            result["dolnytsky_rank_code"] = rank_code_map.get(rank, "")

        # Wire json_db/calendar_movable.json (Dolnytsky Part V §5.4 Movable Calendar)
        if not getattr(self, "dolnytsky_movable", None) and hasattr(self, "_load_json"):
            self.dolnytsky_movable = self._load_json("json_db/calendar_movable.json")
        if getattr(self, "dolnytsky_movable", None) and delta is not None:
            movable_section_map = {
                -70: "Sunday of the Publican and the Pharisee",
                -63: "Sunday of the Prodigal Son",
                -56: "Meatfare Sunday",
                -49: "Cheesefare Sunday",
                -42: "First Sunday of Lent",
                -35: "Second Sunday of Lent",
                -28: "Third Sunday of Lent",
                -21: "Fourth Sunday of Lent",
                -14: "Fifth Sunday of Lent",
                -8: "Sixth Saturday of Lent – of Lazarus",
                -7: "Sixth Sunday of Lent – Flower [Palm]",
                0: "= PASCHA: RESURRECTION OF CHRIST",
                7: "= SECOND SUNDAY AFTER PASCHA –",
                14: "Third Sunday after Pascha – of the Myrrh-bearers",
                21: "Fourth Sunday after Pascha – of the Paralytic",
                28: "Fifth Sunday after Pascha – of the Samaritan Woman",
                35: "Sixth Sunday after Pascha – of the Blind Man",
                42: "Seventh Sunday after Pascha – of the Holy Fathers",
                49: "SUNDAY OF PENTECOST.",
                56: "First Sunday after the Descent of the Holy Spirit – of All Saints",
                63: "Second Sunday after the Descent of the Holy Spirit.",
            }
            sec_key = movable_section_map.get(delta)
            if sec_key and sec_key in self.dolnytsky_movable:
                result["dolnytsky_movable_section"] = sec_key
                result["dolnytsky_movable_note"] = self.dolnytsky_movable[sec_key].get("text_block", "")
            
        # Inject moveable feast metadata directly into result
        if delta is not None:
            # Lazarus Saturday, Palm Sunday, and Holy Week (offsets -8 to -1)
            if -8 <= delta <= -1:
                result["feast_level"] = "lord"
                if delta == -8:
                    result["feast_id"] = "lazarus_saturday"
                    result["is_feast"] = True
                    result["rank"] = 1
                elif delta == -7:
                    result["feast_id"] = "palm_sunday"
                    result["is_feast"] = True
                    result["rank"] = 1
                else:
                    result["feast_id"] = "holy_week"
                    result["is_feast"] = True
                    result["rank"] = 1
            # Pascha & Bright Week (offsets 0 to 6)
            elif 0 <= delta <= 6:
                result["feast_id"] = "pascha"
                result["feast_level"] = "lord"
                if delta == 0:
                    result["is_feast"] = True
                    result["rank"] = 1
                else:
                    result["is_afterfeast"] = True
                    result["rank"] = 1
            # Mid-Pentecost (offsets 24 to 31)
            elif 24 <= delta <= 31:
                result["feast_id"] = "mid_pentecost"
                if delta == 24:
                    result["is_feast"] = True
                else:
                    result["is_afterfeast"] = True
            # Ascension and afterfeasts (offsets 39 to 47)
            elif 39 <= delta <= 47:
                result["feast_id"] = "ascension"
                result["feast_level"] = "lord"
                if delta == 39:
                    result["is_feast"] = True
                    result["rank"] = 1
                else:
                    result["is_afterfeast"] = True
            # Pentecost and afterfeasts (offsets 49 to 55)
            elif 49 <= delta <= 55:
                result["feast_id"] = "pentecost"
                result["feast_level"] = "lord"
                if delta == 49:
                    result["is_feast"] = True
                    result["rank"] = 1
                elif delta == 50:
                    result["is_feast"] = True
                    result["rank"] = 1
                else:
                    result["is_afterfeast"] = True
            # Eucharist and afterfeasts (offsets 60 to 67)
            elif 60 <= delta <= 67:
                result["feast_id"] = "eucharist"
                result["feast_level"] = "lord"
                if delta == 60:
                    result["is_feast"] = True
                    result["rank"] = 1
                else:
                    result["is_afterfeast"] = True
            # Co-suffering of the Most Holy Theotokos (offset 68)
            elif delta == 68:
                result["feast_id"] = "co_suffering_theotokos"
                result["is_feast"] = True
                result["feast_level"] = "theotokos"
                
            if result.get("feast_id") and (result.get("is_afterfeast") or result.get("is_forefeast") or result.get("is_feast")):
                result["linked_feast"] = result["feast_id"]
        
        # ── 2. FIXED CALENDAR LOOKUP ──────────────────────────────────────
        if delta is not None and (-8 <= delta <= 6 or (delta == 7 and (target_date.month, target_date.day) not in ((3, 25), (4, 23), (4, 25)))):
            if delta == 7:
                result["dolnytsky_title"] = "Antipascha: Sunday of St. Thomas"
                result["dolnytsky_rank_code"] = "[VIGIL]"
            return result

        key = f"{target_date.month}-{target_date.day}"
        if self.dolnytsky_fixed and key in self.dolnytsky_fixed:
            entry = self.dolnytsky_fixed[key]
            entries = entry.get("entries", [])
            use_ugcc_synodal = getattr(self, "calendar_source", "ugcc_official") != "typikon"
            if use_ugcc_synodal and "ugcc_synodal_override" in entry:
                syn_ov = entry["ugcc_synodal_override"]
                if "entries" in syn_ov:
                    entries = syn_ov["entries"]
                if "transfer_to_sunday" in syn_ov:
                    result["transfer_to_sunday"] = syn_ov["transfer_to_sunday"]
            elif "lviv_1899_transfer_to_sunday" in entry:
                result["transfer_to_sunday"] = entry["lviv_1899_transfer_to_sunday"]

            if entries:
                rank_priority = {
                    "[LORD]": 1, "[MOG]": 1,
                    "[VIGIL]": 2, "[POL]": 3,
                    "[GT DOX]": 4, "[6 SM]": 5,
                    "[4 A+G]": 6, "[4 TR]": 7, "[4 NO]": 8,
                }
                best_entry = min(entries, key=lambda e: rank_priority.get(e.get("rank_code", ""), 99))
                rank_code = best_entry.get("rank_code", "")
                
                # Concatenate all entry descriptions for commemorations
                descriptions_cleaned = []
                for entry_item in entries:
                    desc_item = entry_item.get("description", "")
                    desc_item = desc_item.replace("**", "").strip()
                    if desc_item.endswith("."):
                        desc_item = desc_item[:-1].strip()
                    if desc_item:
                        descriptions_cleaned.append(desc_item)
                description = "; ".join(descriptions_cleaned)
                
                # Map rank code to normalized rank
                rank_map = {
                    "[LORD]": "LORD",
                    "[MOG]": "THEOTOKOS",
                    "[VIGIL]": "VIGIL",
                    "[POL]": "POLYELEOS",
                    "[GT DOX]": "GT_DOX",
                    "[6 SM]": "SIX",
                    "[4 A+G]": "SIMPLE",
                    "[4 NO]": "NO",
                    "[4 TR]": "SIMPLE",
                }
                
                normalized_rank = rank_map.get(rank_code, "")
                
                # Only set rank from fixed cycle if movable didn't already set it
                if "dolnytsky_rank" not in result and normalized_rank:
                    result["dolnytsky_rank"] = normalized_rank
                elif "dolnytsky_rank" in result and normalized_rank:
                    result["fixed_rank_code"] = rank_code
                
                result["dolnytsky_commemoration"] = description
                if "dolnytsky_rank_code" not in result:
                    result["dolnytsky_rank_code"] = rank_code
                if "feast_level" not in result:
                    if rank_code == "[LORD]":
                        result["feast_level"] = "lord"
                    elif rank_code == "[MOG]":
                        result["feast_level"] = "theotokos"
                
                if "dolnytsky_title" not in result:
                    result["dolnytsky_title"] = description
                else:
                    result["dolnytsky_subtitle"] = description
                    result["dolnytsky_status"] = "collision"
                
                # Build saints list from entries for all days (1 entry = 1 distinct Menaion service)
                if len(entries) >= 1:
                    rank_numeric = {
                        "[LORD]": 1, "[MOG]": 1, "[VIGIL]": 2, "[POL]": 3,
                        "[GT DOX]": 4, "[6 SM]": 5, "[4 A+G]": 5, "[4 NO]": 5, "[4 TR]": 5,
                    }
                    saints = []
                    for entry_idx, e in enumerate(entries):
                        desc_raw = e.get("description", "").replace("**", "").strip()
                        parsed = e.get("parsed_saints", [])
                        # When multiple entries exist, skip pure Feast / Period-marker entries (Forefeast / Apodosis / Indiction / Circumcision / Procession of Cross)
                        if len(entries) > 1 and re.match(
                            r"^(?:Forefeast|Apodosis|Beginning of the New Year|Circumcision of the Lord|Procession of the Precious Cross|Dedication of the Temple\s*\[of the Resurrection\])\b",
                            desc_raw,
                            flags=re.IGNORECASE,
                        ):
                            if not any(ps.get("is_saint", True) for ps in parsed):
                                continue

                        trop_tone = e.get("default_troparion_tone", 4)
                        has_transfer_note = bool(
                            e.get("transfer_to_sunday_note")
                            or (entry_idx == 0 and (entry.get("transfer_to_sunday_note") or entry.get("lviv_1899_transfer_to_sunday")))
                        )

                        if parsed:
                            # Filter out non-saints first if saints are present
                            parsed_saints_only = [ps for ps in parsed if ps.get("is_saint", True)]
                            if not parsed_saints_only:
                                parsed_saints_only = parsed

                            ps = parsed_saints_only[0]
                            primary_name = ps.get("name", "").replace("**", "").strip()
                            if primary_name.endswith("."):
                                primary_name = primary_name[:-1].strip()

                            if len(parsed_saints_only) == 2:
                                n1 = parsed_saints_only[0].get("name", "").strip().rstrip(".")
                                n2 = parsed_saints_only[1].get("name", "").strip().rstrip(".")
                                display_name = f"{n1} and {n2}" if (n1 and n2) else primary_name
                            elif len(parsed_saints_only) > 2:
                                n_list = [p.get("name", "").strip().rstrip(".") for p in parsed_saints_only if p.get("name", "").strip()]
                                display_name = ", ".join(n_list[:-1]) + f" and {n_list[-1]}" if len(n_list) > 2 else primary_name
                            else:
                                display_name = primary_name

                            # Generate ID from primary saint name
                            cleaned = re.sub(r'[^a-z0-9\s]', '', primary_name.lower())
                            words = cleaned.split()
                            filtered_words = [w for w in words if w not in ["apostles", "apostle", "holy", "saint", "saints", "venerable", "venerables", "hieromartyr", "martyr", "martyrs", "prophet", "and", "of", "the"]]
                            if not filtered_words:
                                filtered_words = words
                            saint_id_suffix = "_".join(filtered_words)
                            month_str = {
                                1: "jan", 2: "feb", 3: "mar", 4: "apr", 5: "may", 6: "jun",
                                7: "jul", 8: "aug", 9: "sep", 10: "oct", 11: "nov", 12: "dec"
                            }.get(target_date.month, "unknown")
                            saint_id = f"{month_str}_{target_date.day:02d}.{saint_id_suffix}"

                            saint_obj = {
                                "id": saint_id,
                                "name": display_name,
                                "title": ps.get("title", ""),
                                "gender": "group" if len(parsed_saints_only) > 1 else ps.get("gender", "unknown"),
                                "monastic": ps.get("monastic", False),
                                "is_saint": ps.get("is_saint", True),
                                "rank": rank_numeric.get(e.get("rank_code", ""), 5),
                                "rank_code": e.get("rank_code", ""),
                                "category": e.get("category", get_liturgical_category(desc_raw)),
                                "troparion_tone": trop_tone,
                                "tone": trop_tone,
                                "transfer_to_sunday_note": has_transfer_note,
                                "entry_index": len(saints),
                                "all_parsed_saints": parsed_saints_only,
                            }
                            if e.get("has_praises_stichera_small_doxology"):
                                saint_obj["has_praises_stichera_small_doxology"] = True
                            if e.get("has_matins_aposticha_doxastikon"):
                                saint_obj["has_matins_aposticha_doxastikon"] = True
                            if "has_vespers_aposticha_doxastikon" in e:
                                saint_obj["has_vespers_aposticha_doxastikon"] = e["has_vespers_aposticha_doxastikon"]
                            if "optional_elevations" in e:
                                saint_obj["optional_elevations"] = e["optional_elevations"]
                            saints.append(saint_obj)
                        else:
                            name_clean = desc_raw
                            if name_clean.endswith("."):
                                name_clean = name_clean[:-1].strip()
                            
                            cleaned = re.sub(r'[^a-z0-9\s]', '', name_clean.lower())
                            words = cleaned.split()
                            filtered_words = [w for w in words if w not in ["apostles", "apostle", "holy", "saint", "saints", "venerable", "venerables", "hieromartyr", "martyr", "martyrs", "prophet", "and", "of", "the"]]
                            if not filtered_words:
                                filtered_words = words
                            saint_id_suffix = "_".join(filtered_words)
                            month_str = {
                                1: "jan", 2: "feb", 3: "mar", 4: "apr", 5: "may", 6: "jun",
                                7: "jul", 8: "aug", 9: "sep", 10: "oct", 11: "nov", 12: "dec"
                            }.get(target_date.month, "unknown")
                            saint_id = f"{month_str}_{target_date.day:02d}.{saint_id_suffix}"
                            
                            saints.append({
                                "id": saint_id,
                                "name": name_clean,
                                "title": "",
                                "gender": "unknown",
                                "monastic": False,
                                "rank": rank_numeric.get(e.get("rank_code", ""), 5),
                                "rank_code": e.get("rank_code", ""),
                                "category": e.get("category", get_liturgical_category(desc_raw)),
                                "troparion_tone": trop_tone,
                                "tone": trop_tone,
                                "transfer_to_sunday_note": has_transfer_note,
                                "entry_index": len(saints),
                                "all_parsed_saints": [{"name": name_clean, "title": "", "gender": "unknown", "monastic": False, "is_saint": True}]
                            })
                    result["saints"] = saints
                    result["calendar_saints"] = copy.deepcopy(saints)
                    result["transfer_to_sunday_note"] = any(s.get("transfer_to_sunday_note") for s in saints) or bool(
                        entry.get("transfer_to_sunday_note") or entry.get("lviv_1899_transfer_to_sunday")
                    )
                    if saints:
                        result["saint_tone"] = saints[0]["troparion_tone"]

        # Check title/subtitle or explicit date ranges for forefeast, afterfeast, apodosis
        m, d = target_date.month, target_date.day
        
        is_fixed_forefeast = False
        is_fixed_afterfeast = False
        is_fixed_apodosis = False
        is_fixed_feast_day = False
        linked_feast = None
        
        # Nativity season: Dec 20-24 forefeast, Dec 25 feast, Dec 26-30 afterfeast, Dec 31 apodosis
        if m == 12 and 20 <= d <= 24:
            is_fixed_forefeast = True
            linked_feast = "nativity"
        elif m == 12 and d == 25:
            is_fixed_feast_day = True
            linked_feast = "nativity"
        elif m == 12 and 26 <= d <= 30:
            is_fixed_afterfeast = True
            linked_feast = "nativity"
        elif m == 12 and d == 31:
            is_fixed_apodosis = True
            linked_feast = "nativity"
            
        # Theophany season: Jan 2-5 forefeast, Jan 6 feast, Jan 7-13 afterfeast, Jan 14 apodosis
        elif m == 1 and 2 <= d <= 5:
            is_fixed_forefeast = True
            linked_feast = "theophany"
        elif m == 1 and d == 6:
            is_fixed_feast_day = True
            linked_feast = "theophany"
        elif m == 1 and 7 <= d <= 13:
            is_fixed_afterfeast = True
            linked_feast = "theophany"
        elif m == 1 and d == 14:
            is_fixed_apodosis = True
            linked_feast = "theophany"
            
        # Meeting of the Lord: Feb 1 forefeast, Feb 2 feast, Feb 3-8 afterfeast, Feb 9 apodosis
        elif m == 2 and d == 1:
            is_fixed_forefeast = True
            linked_feast = "meeting"
        elif m == 2 and d == 2:
            is_fixed_feast_day = True
            linked_feast = "meeting"
        elif m == 2 and 3 <= d <= 8:
            is_fixed_afterfeast = True
            linked_feast = "meeting"
        elif m == 2 and d == 9:
            is_fixed_apodosis = True
            linked_feast = "meeting"
            
        # Transfiguration: Aug 6 feast, Aug 5 forefeast, Aug 7-12 afterfeast, Aug 13 apodosis
        elif m == 8 and d == 5:
            is_fixed_forefeast = True
            linked_feast = "transfiguration"
        elif m == 8 and d == 6:
            is_fixed_feast_day = True
            linked_feast = "transfiguration"
        elif m == 8 and 7 <= d <= 12:
            is_fixed_afterfeast = True
            linked_feast = "transfiguration"
        elif m == 8 and d == 13:
            is_fixed_apodosis = True
            linked_feast = "transfiguration"
            
        # Dormition: Aug 15 feast, Aug 14 forefeast, Aug 16-22 afterfeast, Aug 23 apodosis
        elif m == 8 and d == 14:
            is_fixed_forefeast = True
            linked_feast = "dormition"
        elif m == 8 and d == 15:
            is_fixed_feast_day = True
            linked_feast = "dormition"
        elif m == 8 and 16 <= d <= 22:
            is_fixed_afterfeast = True
            linked_feast = "dormition"
        elif m == 8 and d == 23:
            is_fixed_apodosis = True
            linked_feast = "dormition"
            
        # Nativity of Theotokos: Sep 8 feast, Sep 9-11 afterfeast, Sep 12 apodosis
        # Note: Forefeast is Sep 7
        elif m == 9 and d == 7:
            is_fixed_forefeast = True
            linked_feast = "nativity_theotokos"
        elif m == 9 and d == 8:
            is_fixed_feast_day = True
            linked_feast = "nativity_theotokos"
        elif m == 9 and 9 <= d <= 11:
            is_fixed_afterfeast = True
            linked_feast = "nativity_theotokos"
        elif m == 9 and d == 12:
            is_fixed_apodosis = True
            linked_feast = "nativity_theotokos"
            
        # Exaltation of the Cross: Sep 14 feast, Sep 15-20 afterfeast, Sep 21 apodosis
        # Note: Forefeast is Sep 13
        elif m == 9 and d == 13:
            is_fixed_forefeast = True
            linked_feast = "exaltation_cross"
        elif m == 9 and d == 14:
            is_fixed_feast_day = True
            linked_feast = "exaltation_cross"
        elif m == 9 and 15 <= d <= 20:
            is_fixed_afterfeast = True
            linked_feast = "exaltation_cross"
        elif m == 9 and d == 21:
            is_fixed_apodosis = True
            linked_feast = "exaltation_cross"
            
        # Presentation: Nov 21 feast, Nov 22-24 afterfeast, Nov 25 apodosis
        # Note: Forefeast is Nov 20
        elif m == 11 and d == 20:
            is_fixed_forefeast = True
            linked_feast = "presentation"
        elif m == 11 and d == 21:
            is_fixed_feast_day = True
            linked_feast = "presentation"
        elif m == 11 and 22 <= d <= 24:
            is_fixed_afterfeast = True
            linked_feast = "presentation"
        elif m == 11 and d == 25:
            is_fixed_apodosis = True
            linked_feast = "presentation"

        title_lower = (result.get("dolnytsky_title") or "").lower()
        subtitle_lower = (result.get("dolnytsky_subtitle") or "").lower()
        full_title_lower = f"{title_lower} {subtitle_lower}"
        
        if is_fixed_forefeast or is_fixed_afterfeast or is_fixed_apodosis or "forefeast" in full_title_lower or "afterfeast" in full_title_lower or "apodosis" in full_title_lower:
            result["is_fore_or_afterfeast"] = True
            if is_fixed_forefeast or "forefeast" in full_title_lower:
                result["is_forefeast"] = True
                result["period"] = "forefeast"
            if is_fixed_afterfeast or is_fixed_apodosis or "afterfeast" in full_title_lower or "apodosis" in full_title_lower:
                result["is_afterfeast"] = True
                result["period"] = "afterfeast"
            if is_fixed_apodosis or "apodosis" in full_title_lower:
                result["is_apodosis"] = True
                result["period"] = "apodosis"
                
        if linked_feast:
            result["linked_feast"] = linked_feast
            if is_fixed_feast_day:
                result["feast_id"] = linked_feast

        if is_fixed_feast_day or result.get("is_fore_or_afterfeast"):
            if linked_feast in ["nativity", "theophany", "transfiguration", "exaltation_cross", "dormition", "nativity_theotokos", "presentation", "meeting"]:
                result["season"] = linked_feast.title()
                if linked_feast in ["nativity", "theophany", "transfiguration", "exaltation_cross"]:
                    result["feast_level"] = "lord"
                elif linked_feast in ["dormition", "nativity_theotokos", "meeting", "presentation"]:
                    result["feast_level"] = "theotokos"
                
        return result


    def _get_triodion_period_name(self, delta):
        # === PASCHA & BRIGHT WEEK ===
        if delta == 0: return "pascha"
        if 1 <= delta <= 6: return "bright_week"
        
        # === PENTECOSTARION SUNDAYS & POST-PENTECOST MOVABLE FEASTS ===
        if delta == 7: return "sunday_thomas"
        if delta == 14: return "sunday_myrrh_bearers"
        if delta == 21: return "sunday_paralytic"
        if delta == 24: return "mid_pentecost"  # Wednesday of 4th week
        if delta == 28: return "sunday_samaritan"
        if delta == 35: return "sunday_blind_man"
        if delta == 39: return "ascension"
        if delta == 42: return "sunday_fathers_nicaea"  # Sun after Ascension
        if delta == 49: return "pentecost"
        if delta == 50: return "monday_holy_spirit"
        if delta == 56: return "sunday_all_saints"
        if delta == 60: return "feast_eucharist"
        if delta == 68: return "compassion_theotokos"
        
        # === PENTECOSTARION WEEKDAYS (non-Sunday) ===
        if 8 <= delta <= 68:
            if delta != 63:
                return "pentecostarion_period"
        
        # === HOLY WEEK (Palm Sunday through Holy Saturday) ===
        if delta == -7: return "palm_sunday"
        if delta == -6: return "holy_monday"
        if delta == -5: return "holy_tuesday"
        if delta == -4: return "holy_wednesday"
        if delta == -3: return "holy_thursday"
        if delta == -2: return "holy_friday"
        if delta == -1: return "holy_saturday"
        
        # === LENTEN SUNDAYS (Dolnytsky Part V §5.4) ===
        # Clean Monday = -48, so 1st Sunday = -42
        if delta == -48: return "clean_monday"
        lenten_sundays = {
            -42: "sunday_orthodoxy",        # 1st Sunday of Lent
            -35: "sunday_2_of_lent",        # 2nd Sunday of Lent (Without name. Penitential)
            -28: "sunday_veneration_cross", # 3rd Sunday (Veneration of the Cross)
            -21: "sunday_4_of_lent",        # 4th Sunday of Lent (Without name. Penitential)
            -14: "sunday_5_of_lent",        # 5th Sunday of Lent (Without name. Penitential)
        }
        if delta in lenten_sundays: return lenten_sundays[delta]
        
        # === GREAT LENT WEEKDAYS ===
        if -48 <= delta <= -8: return "great_lent"
        
        # === PRE-LENTEN SUNDAYS ===
        pre_lenten_sundays = {
            -70: "sunday_publican_pharisee",
            -63: "sunday_prodigal_son",
            -56: "sunday_meatfare",      # Last Judgment
            -49: "sunday_cheesefare",    # Forgiveness Sunday
        }
        if delta in pre_lenten_sundays: return pre_lenten_sundays[delta]
        
        # === PRE-LENTEN PERIODS ===
        if -70 <= delta <= -57: return "pre_lent"
        if -56 <= delta <= -49: return "cheesefare"
        
        return "normal"


    def resolve_full_cycle_order(self, context):
        """
        Orchestrates the Full Daily Cycle:
        Vespers (Eve) -> Compline -> Nocturns -> Matins -> Hours -> Liturgy
        """
        rubrics = self.resolve_rubrics(context)
        booklet = []
        
        # 1. Vespers (The start of the liturgical day)
        # We need to distinguish between "Vespers for This Day" (Eve) vs "Vespers on This Day".
        # Current engine generates "Service for [Date]". 
        # By default, we generate the Vespers that *begins* the liturgical day.
        booklet.append(self.generate_full_booklet(context, rubrics))
        
        # 2. Compline
        # Logic: If Vigil, Small Compline is read silently or suppressed? 
        # Dolnytsky: Great Compline is used in Lent. Small otherwise.
        # For now, placeholder.
        
        # 3. Matins
        # Requires its own generation logic with Lookahead if needed.
        # We need to load '01i_struct_matins.json' and resolve it.
        # This will be handled by expanding generate_full_booklet to accept a target service list
        # OR by calling it multiple times.
        
        return "\n".join(booklet)


    def _apply_lookahead(self, context, rubrics):
        # 1. Vespers LOOKAHEAD (Saturday Evening -> Sunday)
        # Citation: Dolnytsky_Typikon_Master.md:2.1.3.4
        if context["day_of_week"] == 6 and context.get("is_sunday_vigil"): # Saturday Vigil
            current_date = date(context["year"], context["month"], context["day"])
            next_date = current_date + timedelta(days=1)
            next_ctx = self.get_liturgical_context(next_date)
            
            # Check if next day is Pascha Sunday
            if next_ctx.get("pascha_offset") != 0:
                # Set is_sunday_vigil in BOTH rubrics and context for resolver access
                rubrics["is_sunday_vigil"] = True
                context["is_sunday_vigil"] = True  # FIX: Also set in context for resolver functions
                rubrics["next_day_tone"] = self._calculate_tone(next_ctx)
                
                # FIX: Override service types for Sunday Vigil (Part II §1)
                # "AT GREAT VESPERS" (Line 34), "AT GREAT MATINS" (Line 52)
                # NOTE: Must use "overrides" not "variables" - see line 2070 for lookup
                rubrics.setdefault("overrides", {})
                rubrics.setdefault("variables", {})
                rubrics.setdefault("_trace", [])
                rubrics["overrides"]["vespers_type"] = "great_vespers_vigil"
                rubrics["overrides"]["matins_type"] = "great_matins"
                rubrics["variables"]["has_polyeleos"] = True  # Line 55: Kathisma 17/19 (Polyeleos)
                rubrics["variables"]["doxology_type"] = "great_doxology"  # Line 65: "After the Great Doxology"
                rubrics["variables"]["aposticha_type"] = "sunday_aposticha"  # Line 40: "stichera of the resurrection"
                rubrics["_trace"].append("Lookahead: Saturday → Sunday. Services upgraded to Great Vespers/Matins with Vigil structure.")
        
        elif context["day_of_week"] == 0: # Sunday - direct check
            # When generating Sunday's service directly (not via Saturday lookahead)
            # Citation: Dolnytsky_Typikon_Master.md:2.1.3.4
            if context.get("pascha_offset") != 0:
                rubrics["is_sunday"] = True
                rubrics.setdefault("overrides", {})
                rubrics.setdefault("variables", {})
                rubrics.setdefault("_trace", [])
                if "vespers_type" not in rubrics["overrides"]:
                    rubrics["overrides"]["vespers_type"] = "great_vespers_vigil"
                if "matins_type" not in rubrics["overrides"]:
                    rubrics["overrides"]["matins_type"] = "great_matins"
                if "has_polyeleos" not in rubrics["variables"]:
                    rubrics["variables"]["has_polyeleos"] = True
                if "doxology_type" not in rubrics["variables"]:
                    rubrics["variables"]["doxology_type"] = "great_doxology"
                if "aposticha_type" not in rubrics["variables"]:
                    rubrics["variables"]["aposticha_type"] = "sunday_aposticha"
                rubrics["_trace"].append("Sunday: Services set to Great Vespers/Matins with Vigil structure.")

        # 3. Great Feast LOOKAHEAD (Menaion Rank-Based Vigil)
        # Citation: Dolnytsky_Typikon_Master.md:1.2.1.1
        # Great Feasts (rank_vigil_lord, rank_vigil_theotokos, rank_vigil_saint) use Vigil structure
        menaion_rank = rubrics.get("variables", {}).get("menaion_rank", "")
        # Bypass for Pascha Sunday and Bright Week (offsets 0-6)
        is_paschal_week = context.get("pascha_offset") is not None and 0 <= context.get("pascha_offset") <= 6
        if isinstance(menaion_rank, str) and menaion_rank.startswith("rank_vigil") and not is_paschal_week:
            rubrics["is_great_feast_vigil"] = True
            rubrics["overrides"]["vespers_type"] = "great_vespers_vigil"
            rubrics["overrides"]["matins_type"] = "great_matins"
            rubrics["variables"]["has_polyeleos"] = True
            rubrics["variables"]["doxology_type"] = "great_doxology"
            rubrics["_trace"].append(f"Great Feast ({menaion_rank}): Services set to Vigil structure.")


        # 2. Matins LOOKAHEAD (Saturday Morning -> Sunday Theotokion)
        # Check rules from 02e_logic_matins.json
        lookahead_rules = self.matins_logic.get("sat_matins_lookahead", {}).get("rules", [])
        rank = self.calculate_rank(context)
        
        for rule in lookahead_rules:
            cond = rule.get("condition", "")
            match = True
            
            # Simple Parser
            if "day_of_week == 6" in cond and context["day_of_week"] != 6: match = False
            if "rank >= 3" in cond and rank > 3: match = False # Rank 1-3 is High
            
            if match:
                target = rule.get("target_slot")
                action = rule.get("action")
                if target and action:
                   if "next_tone" in action:
                       # Resolve Next Tone
                       current_tone = self._calculate_tone(context)
                       next_tone_num = (current_tone % 8) + 1
                       action = action.replace("next_tone", f"tone_{next_tone_num}")
                       
                   rubrics["variables"][target] = action


    def _calculate_tone(self, context):
        # Support for testing injection
        if "fake_tone" in context:
            return context["fake_tone"]
            
        # Octoechos Tone Calculation
        # Citation: Dolnytsky Part V, "Second Sunday after the Descent of the Holy Spirit":
        #   "With this Sunday begins the cycle of tones."
        # Tone 1 starts on the 2nd Sunday after Pentecost (Pascha + 63).
        
        offset = context.get("pascha_offset", 0)
        
        if 0 <= offset <= 6:
            bright_week_tones = {0: 1, 1: 2, 2: 3, 3: 4, 4: 5, 5: 6, 6: 8}
            return bright_week_tones[offset]
        elif 7 <= offset <= 56:
            # Pentecostarion: tones align from Thomas Sunday
            return ((offset - 7) // 7 % 8) + 1
        elif offset >= 57:
            # Formal Octoechos: Tone 1 = Pascha + 63 (2nd Sun after Pentecost)
            return ((offset - 63) // 7 % 8) + 1
        else:
            # Pre-Pascha: use context['tone'] which should be set by get_liturgical_context
            t = context.get("tone")
            return t if t is not None else 1


    def calculate_eothinon_gospel(self, context):
        """
        Calculates the Eothinon cycle (1-11) (M-CL1).
        Citation: Dolnytsky Typikon Part V lines 1085-1121 & Part III lines 460-506.
        """
        day_of_week = context.get("day_of_week", 0)
        if day_of_week != 0:
            return None  # Sundays only

        offset = context.get("pascha_offset")
        if offset is None:
            return 1

        # Bright Week / Pascha Sunday: no standard Eothinon
        if 0 <= offset <= 6:
            return None

        # Palm Sunday (offset -7) & Pentecost Sunday (offset 49): Lord's Feast, festal gospel replaces Eothinon
        if offset in (-7, 49):
            return None

        # Post-Pentecost: Eothinon sequence starts at All Saints (offset 56) with Eothinon 1.
        if offset >= 56:
            weeks_after_all_saints = (offset - 56) // 7
            return (weeks_after_all_saints % 11) + 1

        # Pentecostarion: Fixed historical assignments
        if 7 <= offset <= 48:
            paschal_eothina = {
                7: 1, 14: 3, 21: 4, 28: 7, 35: 8, 42: 10
            }
            return paschal_eothina.get(offset)

        # Pre-Pascha (offset < 0)
        date_val = context.get("date")
        if date_val:
            try:
                if isinstance(date_val, str):
                    target_date = date.fromisoformat(date_val)
                else:
                    target_date = date_val
                year = context.get("year", target_date.year)
                prev_pascha = self.calculate_pascha(year - 1)
                prev_all_saints = prev_pascha + timedelta(days=56)
                days_since_prev = (target_date - prev_all_saints).days
                if days_since_prev >= 0:
                    weeks = days_since_prev // 7
                    return (weeks % 11) + 1
            except Exception:
                pass

        return 1  # fallback

    def get_floating_menaion_commemorations(self, menologion_date, day_of_week, pascha_offset=None):
        """Return canonical floating Saturday/Sunday commemoration IDs."""
        if isinstance(menologion_date, str):
            menologion_date = date.fromisoformat(menologion_date)
        m, d = menologion_date.month, menologion_date.day
        comms = []
        if m == 9 and 7 <= d <= 13:
            if day_of_week == 6:
                comms.append("saturday_before_exaltation")
            elif day_of_week == 0:
                comms.append("sunday_before_exaltation")
        elif m == 9 and 15 <= d <= 21:
            if day_of_week == 6:
                comms.append("saturday_after_exaltation")
            elif day_of_week == 0:
                comms.append("sunday_after_exaltation")
        elif m == 10 and 11 <= d <= 17 and day_of_week == 0:
            comms.append("sunday_fathers_seventh_council")
        elif m == 10 and 19 <= d <= 25 and day_of_week == 6:
            comms.append("saturday_demetrius_souls")
        elif m == 7 and 13 <= d <= 19 and day_of_week == 0:
            comms.append("sunday_fathers_six_councils")
        elif m == 12 and 11 <= d <= 17 and day_of_week == 0:
            comms.append("sunday_forefathers")
        elif m == 12 and 18 <= d <= 24:
            if day_of_week == 6:
                comms.append("saturday_before_nativity")
            elif day_of_week == 0:
                comms.append("sunday_before_nativity")
        elif m == 12 and 26 <= d <= 31:
            if day_of_week == 6:
                comms.append("saturday_after_nativity")
            elif day_of_week == 0:
                comms.append("sunday_after_nativity")
        elif m == 1 and 1 <= d <= 5:
            if day_of_week == 6:
                comms.append("saturday_before_theophany")
            elif day_of_week == 0:
                comms.append("sunday_before_theophany")
        elif m == 1 and 7 <= d <= 13:
            if day_of_week == 6:
                comms.append("saturday_after_theophany")
            elif day_of_week == 0:
                comms.append("sunday_after_theophany")
        if day_of_week == 0 and pascha_offset == -77:
            comms.append("sunday_zacchaeus")
        return comms

    def get_specific_menaion_sunday(self, target_date, pascha_offset=None):
        """
        Identifies if target_date is one of the 10 Specific Menaion Sundays (a through I)
        per Dolnytsky Typikon Part V lines 1098–1109:
        a) Sunday of the Holy Fathers of the first six councils, July 16 (July 13–19)
        b) Sunday before the Exaltation (September 7–13)
        c) Sunday after the Exaltation (September 15–21)
        d) Sunday of the Holy Fathers of the Council of Nicaea II, October 11 (October 11–17)
        e) Ordinary Sunday, which coincides with the Sunday of the Forefathers (December 11–17)
        f) Sunday of the Holy Forefathers (December 11–17)
        g) Sunday of the Holy Fathers (before Nativity, December 18–24)
        h) Sunday after the Nativity (December 26–31)
        i) Sunday before Theophany (January 1–5)
        I) Sunday after Theophany (January 7–13)
        """
        if isinstance(target_date, str):
            target_date = date.fromisoformat(target_date)
        if target_date.weekday() != 6:  # Python Sunday is 6
            return None

        m = target_date.month
        d = target_date.day

        # a) Sunday of the Holy Fathers of the first six councils (July 13–19)
        if m == 7 and 13 <= d <= 19:
            return {
                "letter": "a",
                "code": "a",
                "id": "sunday_fathers_six_councils",
                "name": "Sunday of the Holy Fathers of the First Six Councils",
                "citation": "Dolnytsky Typikon Part V line 1100"
            }
        # b) Sunday before the Exaltation (September 7–13)
        if m == 9 and 7 <= d <= 13:
            return {
                "letter": "b",
                "code": "b",
                "id": "sunday_before_exaltation",
                "name": "Sunday before the Exaltation",
                "citation": "Dolnytsky Typikon Part V line 1101"
            }
        # c) Sunday after the Exaltation (September 15–21)
        if m == 9 and 15 <= d <= 21:
            return {
                "letter": "c",
                "code": "c",
                "id": "sunday_after_exaltation",
                "name": "Sunday after the Exaltation",
                "citation": "Dolnytsky Typikon Part V line 1102"
            }
        # d) Sunday of the Holy Fathers of the Council of Nicaea II (October 11–17)
        if m == 10 and 11 <= d <= 17:
            return {
                "letter": "d",
                "code": "d",
                "id": "sunday_fathers_seventh_council",
                "name": "Sunday of the Holy Fathers of the Seventh Ecumenical Council (Nicaea II)",
                "citation": "Dolnytsky Typikon Part V line 1103"
            }
        # e & f) Sunday of the Holy Forefathers (December 11–17)
        if m == 12 and 11 <= d <= 17:
            return {
                "letter": "f",
                "code": "f",
                "letter_ordinary_coinciding": "e",
                "code_ordinary_coinciding": "e",
                "id": "sunday_forefathers",
                "name": "Sunday of the Holy Forefathers",
                "citation": "Dolnytsky Typikon Part V lines 1104-1105"
            }
        # g) Sunday of the Holy Fathers (before Nativity, December 18–24)
        if m == 12 and 18 <= d <= 24:
            return {
                "letter": "g",
                "code": "g",
                "id": "sunday_before_nativity",
                "name": "Sunday of the Holy Fathers before the Nativity",
                "citation": "Dolnytsky Typikon Part V line 1106"
            }
        # h) Sunday after the Nativity (December 26–31)
        if m == 12 and 26 <= d <= 31:
            return {
                "letter": "h",
                "code": "h",
                "id": "sunday_after_nativity",
                "name": "Sunday after the Nativity",
                "citation": "Dolnytsky Typikon Part V line 1107"
            }
        # i) Sunday before Theophany (January 1–5)
        if m == 1 and 1 <= d <= 5:
            return {
                "letter": "i",
                "code": "i",
                "id": "sunday_before_theophany",
                "name": "Sunday before Theophany",
                "citation": "Dolnytsky Typikon Part V line 1108"
            }
        # I) Sunday after Theophany (January 7–13)
        if m == 1 and 7 <= d <= 13:
            res = {
                "letter": "I",
                "code": "I",
                "id": "sunday_after_theophany",
                "name": "Sunday after Theophany",
                "citation": "Dolnytsky Typikon Part V line 1109"
            }
            if pascha_offset == -77:
                res["joined_triodion_id"] = "sunday_zacchaeus"
                res["joined_triodion_name"] = "Sunday of Zacchaeus"
            return res

        if pascha_offset == -77:
            return {
                "letter": "Z",
                "code": "Z",
                "id": "sunday_zacchaeus",
                "name": "Sunday of Zacchaeus",
                "citation": "Dolnytsky Typikon Part III §3.4 Intro & fn. 290"
            }

        return None


    def resolve_fixed_feast(self, context):
        """
        Resolves the fixed feast logic for the current date.
        Uses context['menaion_key'] (e.g., 'menaion.0101') to find logic.
        """
        month = context['month']
        day = context['day']
        day_str = f"{day:02d}"
        
        if month not in self.menaion_logic:
            return None
            
        month_logic = self.menaion_logic[month]
        return month_logic.get('days', {}).get(day_str)

    def calculate_lucan_jump_date(self, year):
        """Calculates the start date of the Lucan Jump for the given year (the Monday after the Sunday after Sept 14)."""
        elev = date(year, 9, 14)
        if elev.weekday() == 6: # Sunday
            sun_after = elev
        else:
            sun_after = elev + timedelta(days=(6 - elev.weekday()))
        return sun_after + timedelta(days=1)

    def is_after_lucan_jump(self, target_date):
        """Returns True if target_date is on or after the Lucan Jump date for its liturgical cycle."""
        if target_date.month >= 9:
            jump_date = self.calculate_lucan_jump_date(target_date.year)
            return target_date >= jump_date
        else:
            # For Jan-Aug, it falls after the previous year's jump
            return True
