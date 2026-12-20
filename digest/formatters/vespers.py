import re


class VespersFormatterMixin:
    def _format_paschal_vespers(self, enriched, rubrics):
        day_of_week = enriched.get("day_of_week", 0)
        pascha_off = enriched.get("pascha_offset", 0)
        
        tones = {0: "II", 1: "III", 2: "IV", 3: "V", 4: "VI", 5: "VII", 6: "VIII"}
        tone_str = tones.get(day_of_week, "II")

        prok_map = {
            0: 'Great Prokeimenon (Tone VII): *"What God is great as our God? Thou art the God Who workest wonders!"*',
            1: 'Great Prokeimenon (Tone VII): *"Our God is in heaven and on earth; all that He pleased, He hath done."*',
            2: 'Great Prokeimenon (Tone VII): *"I cried aloud to God, and He heard me."*',
            3: 'Great Prokeimenon (Tone VII): *"O God, give ear to my prayer, and despise not my supplication."*',
            4: 'Great Prokeimenon (Tone VII): *"I will love Thee, O Lord, my strength; the Lord is my support and my refuge."*',
            5: 'Great Prokeimenon (Tone VII): *"Thou hast given an inheritance to those who fear Thy Name, O Lord."*',
            6: 'Prokeimenon (Tone VI): *"The Lord is King, He is robed in majesty."*'
        }
        prok_line = prok_map.get(day_of_week, prok_map[0])

        gospel_block = ""
        if day_of_week == 0:
            gospel_block = (
                "**Holy Gospel (John 20:19–25):** The celebrant, standing before the Holy Doors, reads the Gospel account of Christ appearing to the disciples on the evening of the Resurrection (*\"On the evening of that day, the first day of the week...\"*).\n\n"
            )

        dt_str = str(enriched.get("date", ""))
        is_annunciation = dt_str.endswith("-03-25") or enriched.get("feast_id") == "annunciation" or "annunciation" in str(enriched.get("title", "")).lower()
        
        if is_annunciation and day_of_week == 0:
            lines = [
                "**KYRIOPASCHA (PASCHA WITH ANNUNCIATION) AGAPE VESPERS:**",
                "**Opening:** The celebrant vests in full bright vestments, takes the censer and the Paschal Cross, and intones: *\"Glory to the Holy, Consubstantial, Life-Creating and Undivided Trinity...\"* followed by the Paschal Troparion *\"Christ is risen from the dead...\"* (thrice by clergy, then with the Paschal Verses by the choir).",
                "**At Lord, I Call:** 3 Paschal Stichera, and 3 Stichera of the Annunciation; Glory: Doxastikon of the Annunciation; Both now: Paschal Dogmatikon in Tone II.",
                "**Entrance:** Solemn Entrance with the Holy Gospel Book, censer, and candles; *\"O Joyful Light\"* (*Phos Hilaron*).",
                f"**{prok_line}**",
                gospel_block + "**At the Aposticha:** Paschal Stichera (*\"Let God arise... Today a sacred Pascha is revealed to us...\"*); Glory: Doxastikon of the Annunciation; Both now: *\"This is the day of Resurrection! Let us be illumined by the feast...\"*",
                "**Troparia:** Troparion of Pascha (*\"Christ is risen from the dead...\"*), Troparion of the Annunciation (*\"Today is the fountainhead of our salvation...\"*).",
                "**Paschal Dismissal:** Dialogical Paschal Dismissal with the Cross (*\"Christ is risen from the dead...\"*)."
            ]
            return "\n\n".join(l for l in lines if l.strip())

        lines = [
            "**Opening:** The celebrant vests in full bright vestments, takes the censer and the Paschal Cross, and intones: *\"Glory to the Holy, Consubstantial, Life-Creating and Undivided Trinity...\"* followed by the Paschal Troparion *\"Christ is risen from the dead...\"* (thrice by clergy, then with the Paschal Verses by the choir).",
            f"**At Lord, I Call:** 6 Resurrectional Stichera in Tone {tone_str}; Glory, Both now: Dogmatikon in Tone {tone_str}.",
            "**Entrance:** Solemn Entrance with the Holy Gospel Book, censer, and candles; *\"O Joyful Light\"* (*Phos Hilaron*).",
            f"**{prok_line}**",
            gospel_block + "**At the Aposticha:** 1 Resurrectional Sticheron in Tone " + tone_str + ", followed by the **Paschal Stichera** (*\"Let God arise... Today a sacred Pascha is revealed to us...\"*); Glory, Both now: *\"This is the day of Resurrection! Let us be illumined by the feast...\"*",
            "**Paschal Dismissal:** Dialogical Paschal Dismissal with the Cross (*\"Christ is risen from the dead...\"*)."
        ]
        return "\n\n".join(l for l in lines if l.strip())

    def _format_resolve_small_vespers_prokeimenon(self, res, context):
        if not res:
            return ""
        if isinstance(res, dict):
            tone = res.get("tone")
            tone_str = f", in Tone {self._roman_tone(tone)}" if tone else ""
            text = res.get("text") or res.get("content")
            if text:
                return f"Prokeimenon{tone_str}: *\"{text}\"*"
            ref_str = self.humanize_key(res.get("ref_key", ""))
            return f"Prokeimenon{tone_str}: {ref_str}"
        return f"Prokeimenon: {res}"


    def _format_resolve_vespers_stichera(self, res, context):
        if not res:
            return ""
        if context.get("pascha_offset") == -17 and context.get("feast_level") not in ("lord", "theotokos"):
            total_st = res.get("total_count", 29) if isinstance(res, dict) else 29
            return (
                f"**At Lord, I Call:** We sing {total_st} Stichera: 24 Alphabetical Stichera of the Great Canon from the Triodion, "
                "3 Stichera of the Triodion (2 Idiomela repeated + 1 Martyricon), and 2 Prosomoia Stichera to St. Mary of Egypt "
                "(Dolnytsky §4.1.17:7902); Glory, Both now: Stavrotheotokion or Theotokion from the Triodion."
            )
        
        dist = []
        for item in res.get("distribution", []):
            c = item.get('count', item.get('qty', '?'))
            t = item.get('type', '')
            s = self.humanize_key(item.get('source', ''))
            
            # Map type to a human readable description
            if t == "saint":
                if item.get('source') == "triodion":
                    tp = context.get("triodion_period", "")
                    triodion_map = {
                        "sunday_publican_pharisee": "the Publican and the Pharisee",
                        "sunday_prodigal_son": "the Prodigal Son",
                    }
                    if context.get("monastic_triodion_saints"):
                        triodion_map["sunday_4_of_lent"] = "St. John of the Ladder"
                        triodion_map["sunday_5_of_lent"] = "St. Mary of Egypt"
                    if tp in triodion_map:
                        name = f"Stichera of {triodion_map[tp]}"
                    else:
                        name = "Stichera from the Triodion"
                else:
                    sname = self._get_saint_display_name(context, 0, form="short")
                    name = f"Stichera of {sname}"
            elif t == "saint_1":
                sname = self._get_saint_display_name(context, 0, form="short")
                name = f"Stichera of {sname}" if sname != "the Saint" else "Stichera of the First Saint"
            elif t == "saint_2":
                sname = self._get_saint_display_name(context, 1, form="short")
                name = f"Stichera of {sname}" if sname != "the Saint" else "Stichera of the Second Saint"
            elif t in ("current_day", "current_day_stichera"):
                name = "Stichera"
            elif "res" in t.lower():
                name = "Resurrectional Stichera"
            elif t in ("feast", "forefeast", "afterfeast"):
                fname = self._get_feast_display_name(context, form="short")
                name = f"Stichera of {fname}"
            else:
                name = self.humanize_key(t, context) if t else "Stichera"
                if not name.lower().endswith("stichera"):
                    name = f"{name} Stichera"
            
            dist.append(f"{c} {name} from the {s}")
        if context.get("is_small_vespers") and dist and (res.get("tone") or res.get("podoben_incipit_slavonic")):
            sv_cues = []
            if res.get("tone"):
                t_rom = self._roman_tone(res["tone"]) if hasattr(self, "_roman_tone") else res["tone"]
                sv_cues.append(f"Tone {t_rom}")
            if res.get("podoben_incipit_slavonic"):
                sv_cues.append(f"Podoben: *\"{res['podoben_incipit_slavonic']}\"*")
            if sv_cues:
                dist[-1] = f"{dist[-1]} ({', '.join(sv_cues)})"
        parts = []
        if dist:
            if len(dist) == 1:
                joined_dist = dist[0]
            elif len(dist) == 2:
                joined_dist = f"{dist[0]}, and {dist[1]}"
            else:
                joined_dist = ", ".join(dist[:-1]) + f", and {dist[-1]}"
            parts.append(f"**At Lord, I Call:** We sing {joined_dist}")
        glory_val = res.get("glory")
        both_now_val = res.get("both_now")
        glory_both_now_val = res.get("glory_both_now")
        
        glory_human = self.humanize_key(glory_val, context)
        both_now_human = self.humanize_key(both_now_val, context)
        fname_st = self._get_feast_display_name(context, form="short")
        if glory_human == "Feast": glory_human = f"Doxastikon of {fname_st}"
        if both_now_human == "Feast": both_now_human = f"Doxastikon of {fname_st}"
        
        is_weekday_stich = 0 < context.get("day_of_week", 0) <= 5
        is_fore_after_stich = bool(
            context.get("is_fore_or_afterfeast") or
            context.get("is_afterfeast") or
            context.get("is_forefeast") or
            context.get("triodion_period") in ["forefeast", "afterfeast", "apodosis"] or
            context.get("dolnytsky_rank") in ["forefeast", "afterfeast", "apodosis"]
        )
        rank_val = context.get("rank") or context.get("variables", {}).get("rank")
        is_lord_or_theotokos_feast = bool(
            context.get("feast_level") in ("lord", "theotokos")
            or context.get("dolnytsky_rank") in ("LORD", "THEOTOKOS", "MOG")
            or context.get("dolnytsky_rank_code") in ("[LORD]", "[MOG]")
            or rank_val in (1, "rank_vigil_lord", "rank_vigil_theotokos")
        )
        suppress_oct = bool(
            context.get("suppress_octoechos")
            or context.get("variables", {}).get("suppress_octoechos")
        )
        is_poly_or_vigil_saint = bool(
            not is_lord_or_theotokos_feast
            and (
                rank_val in ("rank_polyeleos", "rank_vigil", "rank_vigil_saint", 2, 3)
                or context.get("has_polyeleos")
                or context.get("variables", {}).get("has_polyeleos")
            )
        )
        has_saint_dox = bool(
            glory_val
            and str(glory_val).strip().lower() not in ("none", "", "null", "glory", "(no saint doxastikon)", "(no_saint_doxastikon)")
            and "if appointed" not in str(glory_val).lower()
            and "if_appointed" not in str(glory_val).lower()
        )
        if is_weekday_stich and not is_fore_after_stich and not is_lord_or_theotokos_feast and not is_poly_or_vigil_saint and context.get("saints") and str(both_now_val) in ("octoechos.theotokion_daily", "theotokion_daily", "stavrotheotokion", "theotokion", "menaion.theotokion"):
            if has_saint_dox:
                both_now_human = "Theotokion from the Octoechos in the tone of the Doxastikon"
            elif context.get("day_of_week") in (3, 5):
                both_now_human = "Stavrotheotokion from the Menaion"
            else:
                both_now_human = "Theotokion from the Menaion"
        elif 0 < context.get("day_of_week", 0) <= 6 and not is_fore_after_stich and not is_lord_or_theotokos_feast and context.get("is_small_vespers") and "theotokion" in both_now_human.lower():
            if res.get("both_now_incipit_slavonic"):
                both_now_human = f"Theotokion (*\"{res['both_now_incipit_slavonic']}\"*)"
            else:
                both_now_human = "Theotokion from the Octoechos in the tone of the Doxastikon"
        elif 0 < context.get("day_of_week", 0) <= 6 and not is_fore_after_stich and not is_lord_or_theotokos_feast and not suppress_oct and is_poly_or_vigil_saint and ("dogmatikon" in both_now_human.lower() or "theotokion" in both_now_human.lower()):
            is_vigil_saint = rank_val in ("rank_vigil", "rank_vigil_saint", 2) or context.get("dolnytsky_rank_code") == "[VIGIL]"
            tone_rom = self._roman_tone(context.get("tone", 1)) if hasattr(self, "_roman_tone") else context.get("tone", 1)
            if is_vigil_saint:
                if context.get("day_of_week") == 6:
                    both_now_human = f"Dogmatikon (1st Theotokion) in Tone {tone_rom} (of the departing tone)"
                else:
                    both_now_human = "Dogmatikon (1st Theotokion) in the tone of the Doxastikon"
            else:
                both_now_human = f"Dogmatikon (1st Theotokion) in Tone {tone_rom} (of the current tone)"
        elif both_now_human and ("theotokion" in both_now_human.lower() or "dogmatikon" in both_now_human.lower()) and "tone" not in both_now_human.lower():
            if is_weekday_stich and not is_fore_after_stich and context.get("day_of_week") in (3, 5) and both_now_human.startswith("Theotokion"):
                both_now_human = "Stavrotheotokion" + both_now_human[len("Theotokion"):]
            if str(glory_val) != "(No Saint Doxastikon)":
                tone = res.get("tone") or context.get("tone")
                tone_rom = self._roman_tone(tone) if (tone and hasattr(self, "_roman_tone")) else None
                if tone_rom:
                    both_now_human = f"{both_now_human} in Tone {tone_rom}"

        if glory_both_now_val:
            gbn_human = self.humanize_key(glory_both_now_val, context)
            if any(k in gbn_human.lower() for k in ["cross doxastikon", "feast doxastikon", "menaion.cross.doxastikon", "nativity theotokos doxastikon", "theotokos doxastikon"]):
                fname = self._get_feast_display_name(context, form="short")
                gbn_human = f"Feast of {fname}"
            elif "doxastikon" in gbn_human.lower() and ("feast" in gbn_human.lower() or "theotokos" in gbn_human.lower() or "cross" in gbn_human.lower() or "nativity" in gbn_human.lower()):
                fname = self._get_feast_display_name(context, form="short")
                gbn_human = f"Feast of {fname}"
            parts.append(f"Glory, Both now: {gbn_human}")
        elif glory_human and both_now_human and glory_human.strip().lower() == both_now_human.strip().lower():
            parts.append(f"Glory, Both now: {glory_human}")
        else:
            if "if appointed" in glory_human.lower() or "if_appointed" in str(glory_val).lower():
                has_glory = False
            else:
                has_glory = glory_human and glory_human.strip().lower() not in ("none", "", "null", "glory", "(no saint doxastikon)", "(no_saint_doxastikon)")
            if has_glory:
                if context.get("is_small_vespers") and (res.get("glory_tone") or res.get("glory_incipit_slavonic")):
                    g_cues = []
                    if res.get("glory_tone"):
                        gt_rom = self._roman_tone(res["glory_tone"]) if hasattr(self, "_roman_tone") else res["glory_tone"]
                        g_cues.append(f"Tone {gt_rom}")
                    if res.get("glory_incipit_slavonic"):
                        g_cues.append(f"*\"{res['glory_incipit_slavonic']}\"*")
                    parts.append(f"Glory... {glory_human} ({', '.join(g_cues)})")
                else:
                    parts.append(f"Glory... {glory_human}")
                if both_now_human and both_now_human.strip().lower() not in ("none", "", "null"):
                    parts.append(f"Both now... {both_now_human}")
            else:
                if both_now_human and both_now_human.strip().lower() not in ("none", "", "null"):
                    parts.append(f"Glory, Both now: {both_now_human}")
                    
        return "; ".join(parts) + "."
        

    def _format_resolve_vespers_prokeimenon(self, res, context):
        if not res:
            return ""
        if isinstance(res, dict):
            if hasattr(self, "_format_resolve_prokeimenon"):
                p_text = self._format_resolve_prokeimenon(res, context)
                if p_text:
                    return p_text
            tone = res.get("tone") or context.get("tone")
            tone_str = f", Tone {self._roman_tone(tone)}" if tone else ""
            if res.get("text"):
                return f"Prokeimenon{tone_str}: *\"{res['text']}\"*"
            if res.get("type") == "prokeimenon" and res.get("ref_key"):
                return f"Prokeimenon: of the {self.humanize_key(res['ref_key'])}{tone_str}."
        
        tone = context.get("tone")
        tone_str = f", Tone {self._roman_tone(tone)}" if tone else ""
        return f"Prokeimenon: of the day{tone_str}."


    def _format_resolve_vespers_entrance(self, res, context):
        if isinstance(res, dict) and res.get("type") == "component_ref":
            return "Entrance with the censer."
        return ""


    def _format_resolve_vespers_readings_logic(self, res, context):
        if not res or not isinstance(res, list):
            return ""
        
        parts = []
        
        # 1. Format the Prokeimenon if present
        for item in res:
            if isinstance(item, dict) and item.get("type") in ("prokeimenon", "sunday_prokeimenon", "daily_prokeimenon", "festal_prokeimenon"):
                p_text = self._format_resolve_prokeimenon(item, context)
                if p_text:
                    parts.append(p_text)
                break
        
        # 2. Format the Readings
        readings = []
        for r in res:
            if isinstance(r, dict) and r.get('type') in ('reading', 'ot_reading'):
                citation = r.get('citation') or r.get('title') or r.get('ref_key')
                if citation:
                    if ":" in citation:
                        readings.append(citation)
                    else:
                        scripture_formatted = self._format_scripture_key(citation) if hasattr(self, "_format_scripture_key") else None
                        if scripture_formatted and scripture_formatted != citation:
                            readings.append(scripture_formatted)
                        else:
                            readings.append(self.humanize_key(citation))
        if readings:
            if len(readings) == 3:
                parts.append(f"**Readings (Paremias):** 1) {readings[0]}; 2) {readings[1]}; 3) {readings[2]}.")
            else:
                parts.append(f"**Readings (Paremias):** {'; '.join(readings)}.")
            
        return "\n".join(parts)


    def _format_resolve_vespers_troparia_simple(self, res, context):
        if not res or not res.get("components"):
            return ""
            
        is_weekday = 0 < context.get("day_of_week", 0) <= 6
        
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

        is_simple = (context.get("rank") in ("rank_simple_6", "rank_simple_4") or context.get("variables", {}).get("rank") in ("rank_simple_6", "rank_simple_4")) and not is_fore_after
        if is_weekday and is_simple:
            saints = context.get("saints", [])
            has_saint_trop = bool(saints) or any(c.get("type") == "saint" for c in res.get("components", []))
            if not has_saint_trop:
                day = context.get("day_of_week", 1)
                if day in (3, 5):
                    wname = "the Cross"
                    wtone = "Tone I"
                elif day == 1:
                    wname = "the Archangels"
                    wtone = "Tone VIII"
                elif day == 2:
                    wname = "the Forerunner"
                    wtone = "Tone II"
                elif day == 4:
                    wname = "the Apostles and St. Nicholas"
                    wtone = "Tone III and Tone IV"
                elif day == 6:
                    wname = "All Saints"
                    wtone = "Tone II"
                else:
                    wname = "the day"
                    wtone = "the tone of the week"
                return f"**At the Dismissal Troparia:** We sing the troparion of {wname}; Glory, both now... Dismissal Theotokion in {wtone}."
            else:
                s_name = "Saint"
                if saints:
                    s_name = self._get_saint_display_name(context, 0, form="short")
                last_saint = saints[-1] if saints else {}
                tone_val = last_saint.get("troparion_tone") or last_saint.get("tone") or context.get("saint_tone") or context.get("troparion_tone") or 4
                tone_rom = self._roman_tone(tone_val) if isinstance(tone_val, int) else str(tone_val)
                if len(saints) >= 2:
                    s_name_2 = self._get_saint_display_name(context, 1, form="short")
                    return f"**At the Dismissal Troparia:** Troparion of {s_name}; Glory... Troparion of {s_name_2}; Both now: Dismissal Theotokion in Tone {tone_rom}."
                return f"**At the Dismissal Troparia:** Troparion of {s_name}; Glory, both now... Dismissal Theotokion in Tone {tone_rom}."
            
        parts = []
        for c in res.get("components", []):
            typ = c.get("type", "")
            ref_key = c.get("ref_key", "")
            ref = self.humanize_key(ref_key)
            if "resurrectional" in typ:
                parts.append("the Sunday (resurrectional) troparion in the tone of the week")
            elif typ == "glory":
                if "feast" in ref_key.lower() or "feast" in ref.lower():
                    fname = self._get_feast_display_name(context, form="short")
                    parts.append(f"Glory... Troparion of {fname}")
                elif "saint" in ref_key.lower() or "saint" in ref.lower() or ref_key == "menaion.troparion" or ref_key.startswith("menaion."):
                    s_idx = 1 if (len(context.get("saints", [])) >= 2 and len(parts) > 0) else 0
                    sname = self._get_saint_display_name(context, s_idx, form="short")
                    parts.append(f"Glory... Troparion of {sname}")
                else:
                    parts.append(f"Glory... {ref}")
            elif "both_now" in typ:
                bn_text = "Glory, Both now" if typ == "glory_both_now" else "Both now"
                fname = self._get_feast_display_name(context, form="short")
                if "feast.troparion" in ref_key or ref == "Feast Troparion" or (is_fore_after and "feast" in ref_key):
                    parts.append(f"{bn_text}: Troparion of {fname}")
                elif "theotokion_of_the_feast" in ref_key.lower() or ref == "Theotokion of the Feast":
                    parts.append(f"{bn_text}: Theotokion of {fname}")
                elif "dismissal_theotokion" in ref_key.lower() or "theotokion_dismissal" in ref_key.lower() or "theotokion" in ref.lower():
                    m_t = re.search(r"tone_(\d+)", ref_key.lower())
                    saints_list = context.get("saints", [])
                    weekday_saint_t = (
                        (saints_list[-1].get("troparion_tone") or saints_list[-1].get("tone")) if saints_list else None
                    ) or context.get("saint_tone") or context.get("troparion_tone") or context.get("variables", {}).get("saint_tone") or context.get("variables", {}).get("troparion_tone")
                    if context.get("day_of_week") != 0 and weekday_saint_t:
                        tone_val = int(weekday_saint_t)
                    else:
                        tone_val = int(m_t.group(1)) if m_t else context.get("tone")
                    tone_rom = self._roman_tone(tone_val) if isinstance(tone_val, int) else ""
                    tone_str = f" in Tone {tone_rom}" if tone_rom else ""
                    parts.append(f"{bn_text}: Dismissal Theotokion{tone_str}")
                elif "none" in ref.lower():
                    parts.append(f"{bn_text}: Dismissal Theotokion")
                else:
                    parts.append(f"{bn_text}: {ref}")
            else:
                fname = self._get_feast_display_name(context, form="short")
                saints_list = context.get("saints", [])
                saint_t = (
                    (saints_list[0].get("troparion_tone") or saints_list[0].get("tone")) if saints_list else None
                ) or context.get("saint_tone") or context.get("troparion_tone") or context.get("variables", {}).get("saint_tone") or context.get("variables", {}).get("troparion_tone")
                saint_t_rom = self._roman_tone(int(saint_t)) if saint_t and str(saint_t).isdigit() else ""
                saint_t_suffix = f" in Tone {saint_t_rom}" if (context.get("day_of_week") != 0 and saint_t_rom) else ""
                if ref_key == "feast.troparion" or ref == "Feast Troparion":
                    parts.append(f"the Troparion of {fname}")
                elif "Troparion" in ref:
                    name = ref.replace("Troparion", "").strip()
                    if name.lower().startswith("of "):
                        parts.append(f"the Troparion {name}{saint_t_suffix}" if name else "the Troparion")
                    else:
                        parts.append(f"the Troparion of the {name}{saint_t_suffix}" if name else "the Troparion")
                else:
                    if ref.lower().startswith("of "):
                        parts.append(f"the Troparion {ref}{saint_t_suffix}")
                    else:
                        parts.append(f"the Troparion of the {ref}{saint_t_suffix}")
        # Deduplicate single-feast Dismissal Troparia (e.g. "the Troparion of the Nativity; Glory, Both now: Troparion of the Nativity")
        if len(parts) == 2 and parts[1].lower().startswith("glory, both now:"):
            first_norm = re.sub(r'^the\s+', '', parts[0].strip(), flags=re.IGNORECASE).lower()
            second_norm = re.sub(r'^glory,\s*both\s*now:\s*(?:the\s+)?', '', parts[1].strip(), flags=re.IGNORECASE).lower()
            if first_norm == second_norm:
                parts = [f"{parts[0]} (thrice at All-Night Vigil, or once at Vespers)"]
        return "**At the Dismissal Troparia:** We sing " + "; ".join(parts) + "."


    def _format_resolve_passion_vespers_readings(self, res, context):
        if not res:
            return ""
        prok = res.get("prokeimenon", {}).get("text", "")
        if self._is_missing(prok):
            prok = "Prokeimenon of Passion Vespers"
            
        paremia_1 = res.get("paremia_1", {})
        if self._is_missing(paremia_1.get("book")) or self._is_missing(paremia_1.get("chapter")):
            p1 = "Reading 1 of Passion Vespers"
        else:
            p1 = f"{paremia_1.get('book')} {paremia_1.get('chapter')}"

        paremia_2 = res.get("paremia_2", {})
        if self._is_missing(paremia_2.get("book")) or self._is_missing(paremia_2.get("chapter")):
            p2 = "Reading 2 of Passion Vespers"
        else:
            p2 = f"{paremia_2.get('book')} {paremia_2.get('chapter')}"

        paremia_3 = res.get("paremia_3", {})
        if self._is_missing(paremia_3.get("book")) or self._is_missing(paremia_3.get("chapter")):
            p3 = "Reading 3 of Passion Vespers"
        else:
            p3 = f"{paremia_3.get('book')} {paremia_3.get('chapter')}"

        epistle_data = res.get("epistle", {})
        if self._is_missing(epistle_data.get("book")) or self._is_missing(epistle_data.get("chapter")):
            epistle = "Epistle of Passion Vespers"
        else:
            epistle = f"{epistle_data.get('book')} {epistle_data.get('chapter')}"

        gospel = res.get("gospel", {}).get("content", "")
        if self._is_missing(gospel):
            gospel = "Gospel reading of Passion Vespers"
            
        g_sources = res.get("gospel", {}).get("sources", [])
        sources = ", ".join(g_sources) if g_sources else "Passion Gospels"
        return (
            f"At Passion Vespers:\n"
            f"  - Prokeimenon: '{prok}'\n"
            f"  - Paremia 1: {p1}\n"
            f"  - Paremia 2: {p2}\n"
            f"  - Paremia 3: {p3}\n"
            f"  - Epistle: {epistle}\n"
            f"  - Gospel: {gospel} (from {sources})"
        )


    def _format_resolve_litya_content(self, res, context):
        if not isinstance(res, dict) or not res.get("included"):
            return ""
        fname = self._get_feast_display_name(context, form="short")
        stich_parts = []
        for s in res.get("stichera", []):
            qty = s.get("qty", "all")
            typ = str(s.get("type", ""))
            if "feast" in typ:
                stich_parts.append(f"{qty} Idiomela Stichera of {fname}")
            else:
                sname = self._get_saint_display_name(context, 0, form="short")
                stich_parts.append(f"{qty} Stichera of {sname}")
        joined = ", and ".join(stich_parts) if stich_parts else f"Idiomela Stichera of {fname}"
        return f"**At the Litiya:** Procession to the narthex; we sing {joined}; Glory, Both now: Doxastikon of {fname}."


    def _format_resolve_litiya_stichera(self, res, context):
        return self._format_resolve_litya_content(res, context)


