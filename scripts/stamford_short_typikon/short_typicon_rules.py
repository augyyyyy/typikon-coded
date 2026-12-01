# -*- coding: utf-8 -*-
"""
short_typicon_rules.py
======================
Deterministic state machine implementing "4. Short Typicon" (pp. 1344-1349)
and seasonal Lenten / Floral Triodion / Menaion rubrics exclusively from the
2014 Stamford Divine Office.

Zero imports from the 2010 Lviv Hub (`engine.rubrics` / `engine.resolvers`).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Optional

from scripts.stamford_short_typikon.corpus_loader import StamfordCorpusLoader
from scripts.stamford_short_typikon.paschalion_math import (
    StamfordDayMath,
    StamfordPolicyOptions,
)

SINGULAR_COMMONS: frozenset[str] = frozenset(
    {
        "prophet",
        "apostle",
        "hierarch",
        "venerable",
        "martyr",
        "hieromartyr",
        "venerable_martyr",
        "woman_martyr",
        "venerable_woman",
        "venerable_woman_martyr",
        "confessor",
    }
)


@dataclass
class ResolvedSlot:
    """A single ordered liturgical section in a compiled Stamford service."""

    slot_id: str
    title: str
    body: str
    is_proper: bool = True


@dataclass
class ResolvedService:
    """Resolved proper-only and full-service slot sequences for one Stamford service."""

    service_key: str
    display_title: str
    propers_slots: list[ResolvedSlot] = field(default_factory=list)
    full_slots: list[ResolvedSlot] = field(default_factory=list)


@dataclass
class StamfordResolvedPlan:
    """Complete resolved plan for a requested Stamford date and service(s)."""

    day_math: StamfordDayMath
    short_typicon_case: str
    case_description: str
    commemoration_title: str
    stamford_symbol: str
    symbol_glyph: str
    common_used: Optional[str]
    editorial_notes: list[str]
    services: list[ResolvedService]


def _extract_tone_num(text: str, default: int = 1) -> int:
    m = re.search(r"\bTone\s+([1-8])\b", text, flags=re.I)
    return int(m.group(1)) if m else default


def _strip_leading_glory_now(text: str) -> str:
    s = text.strip()
    s = re.sub(
        r"^(?:\*?(?:Glory be:?|Now and (?:for )?ever:?)\*?\s*)+",
        "",
        s,
        flags=re.I,
    )
    return s.strip()


def _strip_repeat_marker(sticheron: str) -> tuple[str, int]:
    s = sticheron.strip()
    m = re.search(r"\s*\*?\((twice|2x|3x|thrice)\)\*?[.\s]*$", s, flags=re.I)
    if not m:
        return s, 1
    tok = m.group(1).lower()
    mult = 3 if tok in {"3x", "thrice"} else 2
    cleaned = s[: m.start()].strip()
    return cleaned, mult


def expand_stichera_to_count(raw_items: list[str], target_count: int) -> list[str]:
    """Expand `(twice)` markers and repeat stichera in full to fill `target_count` verses."""
    if target_count <= 0 or not raw_items:
        return []
    expanded: list[str] = []
    for item in raw_items:
        if not item.strip():
            continue
        cleaned, mult = _strip_repeat_marker(item)
        for _ in range(mult):
            expanded.append(cleaned)
    if not expanded:
        return []
    out: list[str] = []
    idx = 0
    while len(out) < target_count:
        if len(expanded) >= target_count:
            out.append(expanded[len(out)])
        else:
            # Standard Stamford doubling: e.g. 3 stichera for 6 verses -> [1, 1, 2, 2, 3, 3]
            if len(expanded) * 2 == target_count:
                for st in expanded:
                    out.extend([st, st])
                break
            out.append(expanded[idx % len(expanded)])
            idx += 1
    return out[:target_count]


def interleave_countdown_stichera(
    countdown_map: dict[str, str],
    stichera: list[str],
    doxastichon: str = "",
    theotokion: str = "",
    mode_is_praises_8: bool = False,
) -> str:
    """Interleave each Psalm countdown verse directly above its assigned Sticheron."""
    n = len(stichera)
    blocks: list[str] = []

    if mode_is_praises_8 and n == 8:
        # In Stamford Sunday Matins (8 stichera), Stichera 1..6 pair with Praises countdown 6..1,
        # while Stichera 7..8 carry their own printed Psalm 9 verses from OCTOECHOS_Tone1..8.txt.
        for i in range(6):
            v_num = str(6 - i)
            verse_txt = countdown_map.get(v_num, "")
            blocks.append(f"**Verse ({v_num}):** {verse_txt}\n\n{stichera[i]}")
        blocks.append(stichera[6])
        blocks.append(stichera[7])
    else:
        for i, st in enumerate(stichera):
            v_num = str(n - i)
            verse_txt = countdown_map.get(v_num, "")
            if verse_txt:
                blocks.append(f"**Verse ({v_num}):** {verse_txt}\n\n{st}")
            else:
                blocks.append(st)

    if doxastichon.strip():
        dox_body = _strip_leading_glory_now(doxastichon)
        if not theotokion.strip():
            blocks.append(f"**Glory be: Now and for ever:** {dox_body}")
        else:
            blocks.append(f"**Glory be:** {dox_body}")
    if theotokion.strip():
        th_body = _strip_leading_glory_now(theotokion)
        blocks.append(f"**Now and for ever:** {th_body}")

    return "\n\n".join(blocks).strip()


def interleave_aposticha(
    stichera: list[str],
    default_verses: list[str],
    doxastichon: str = "",
    theotokion: str = "",
) -> str:
    """Pair Aposticha stichera linearly with their refrain verses (if not already embedded)."""
    blocks: list[str] = []
    for idx, st in enumerate(stichera):
        if idx == 0 or "verse:" in st.lower()[:30]:
            blocks.append(st)
        else:
            v_idx = idx - 1
            v_txt = default_verses[v_idx] if v_idx < len(default_verses) else ""
            if v_txt:
                blocks.append(f"**Verse:** {v_txt}\n\n{st}")
            else:
                blocks.append(st)
    if doxastichon.strip():
        dox_body = _strip_leading_glory_now(doxastichon)
        if not theotokion.strip():
            blocks.append(f"**Glory be: Now and for ever:** {dox_body}")
        else:
            blocks.append(f"**Glory be:** {dox_body}")
    if theotokion.strip():
        th_body = _strip_leading_glory_now(theotokion)
        blocks.append(f"**Now and for ever:** {th_body}")
    return "\n\n".join(blocks).strip()


class StamfordShortTypiconResolver:
    """Resolves Stamford Short Typicon cases and assembles slot sequences."""

    def __init__(self, loader: StamfordCorpusLoader) -> None:
        self.loader = loader

    def determine_case(
        self, day_math: StamfordDayMath, day_rec: dict[str, Any]
    ) -> tuple[str, str]:
        mov = day_math.movable_key
        men_mov = day_math.menaion_movable_key
        dow = day_math.day_of_week
        sym = day_rec["stamford_symbol"]
        f_class = day_rec["feast_class"]
        span_role = day_rec.get("feast_span_role")

        if mov == "pascha":
            return ("PASCHA_SUNDAY", "Pascha — The Resurrection of Our Lord Jesus Christ")
        if mov == "bright_week":
            return ("BRIGHT_WEEK", "Bright Week Paschal Office")
        if mov in {
            "lazarus_saturday",
            "palm_sunday",
            "great_monday",
            "great_tuesday",
            "great_wednesday",
            "great_thursday",
            "great_friday",
            "great_saturday",
        }:
            return (f"HOLY_WEEK_{mov.upper()}", f"Floral Triodion — {mov.replace('_', ' ').title()}")
        if mov in {
            "thomas_sunday",
            "myrrhbearing_women",
            "paralytic_sunday",
            "mid_pentecost",
            "samaritan_woman",
            "blind_man",
            "pascha_leavetaking",
            "ascension",
            "holy_fathers_sunday",
            "pentecost_sunday",
            "holy_spirit_monday",
            "all_saints_sunday",
        }:
            return (f"FLORAL_{mov.upper()}", f"Floral Triodion — {mov.replace('_', ' ').title()}")
        if mov in {
            "holy_eucharist",
            "christ_lover_of_mankind",
            "compassion_of_theotokos",
            "all_saints_rus_ukraine",
        }:
            return (f"STAMFORD_MOVABLE_{mov.upper()}", f"Stamford Movable Feast — {mov.replace('_', ' ').title()}")
        if men_mov == "christ_the_king":
            return ("STAMFORD_CHRIST_THE_KING", "Feast of Christ the King (Resurrectional service omitted per Stamford p. 1051)")

        if mov in {
            "publican_pharisee",
            "prodigal_son",
            "meatfare_saturday",
            "meatfare_sunday",
            "cheesefare_sunday",
            "lent_sunday_1",
            "lent_sunday_2",
            "lent_sunday_3",
            "lent_sunday_4",
            "lent_sunday_5",
        }:
            # Annunciation (0325) overrides Lenten Sunday only as combined Major Feast; otherwise Lenten Triodion leads
            if day_rec["mmdd"] == "0325":
                return ("CASE_05_THEOTOKOS_FEAST_SUNDAY", "Short Typicon Case 5 + Lenten Triodion — Annunciation on a Sunday")
            return (f"TRIODION_{mov.upper()}", f"Lenten Triodion — {mov.replace('_', ' ').title()}")

        if mov == "great_lent_weekday":
            if sym in {"major", "litiya", "polyeleos"}:
                return ("CASE_06_POLYELEOS_OR_LITIYA_WEEKDAY", "Short Typicon Case 6 (during the Great Fast)")
            return ("TRIODION_GREAT_LENT_WEEKDAY", "Weekday of the Great Fast (Lenten Horologion & Octoechos)")

        if men_mov in {"sunday_of_forefathers", "sunday_before_christmas"}:
            return (f"MENAION_{men_mov.upper()}", f"Stamford Menaion — {men_mov.replace('_', ' ').title()}")

        # Standard 11 Cases of Stamford "4. Short Typicon" (pp. 1344-1349)
        if dow == 0:
            if sym == "major" and f_class == "lord":
                return ("CASE_07_LORD_MAJOR_FEAST", "Great Feast of the Lord (⊕) on a Sunday")
            if sym == "major" and f_class == "theotokos":
                return ("CASE_05_THEOTOKOS_FEAST_SUNDAY", "Short Typicon Case 5 — Feast of the Mother of God (⊕) on a Sunday")
            if sym == "litiya" or (sym == "major" and f_class == "saint_major"):
                return ("CASE_04_LITIYA_SUNDAY", "Short Typicon Case 4 — Feast with Litiya (+) on a Sunday")
            if sym == "polyeleos":
                return ("CASE_03_POLYELEOS_SUNDAY", "Short Typicon Case 3 — Polyeleos Feast (✠) on a Sunday")
            if span_role == "leavetaking":
                return ("CASE_10_LEAVETAKING_SUNDAY", "Short Typicon Case 10 — Leave-taking of a Feast on a Sunday")
            if span_role == "postfeast":
                return ("CASE_08_POSTFEAST_SUNDAY", "Short Typicon Case 8 — Postfeast on a Sunday")
            return ("CASE_01_SIMPLE_SAINT_SUNDAY", "Short Typicon Case 1 — Non-polyeleos Feast of a Saint on a Sunday")

        # Weekday (Monday-Saturday)
        if sym == "major" and f_class in {"lord", "theotokos"}:
            return ("CASE_07_LORD_OR_THEOTOKOS_WEEKDAY", "Short Typicon Case 7 — Feast of the Lord or of the Theotokos (⊕) on a Weekday")
        if sym in {"litiya", "polyeleos"} or (sym == "major" and f_class == "saint_major"):
            if span_role == "postfeast":
                return ("CASE_09_POSTFEAST_POLYELEOS_WEEKDAY", "Short Typicon Case 9 — Postfeast with Litiya or Polyeleos on a Weekday")
            return ("CASE_06_POLYELEOS_OR_LITIYA_WEEKDAY", "Short Typicon Case 6 — Feast with Litiya (+) or Polyeleos (✠) on a Weekday")
        if span_role == "leavetaking":
            return ("CASE_11_LEAVETAKING_WEEKDAY", "Short Typicon Case 11 — Leave-taking of a Feast on a Weekday")
        if span_role == "postfeast":
            return ("CASE_09_POSTFEAST_WEEKDAY", "Short Typicon Case 9 — Postfeast on a Weekday")
        return ("CASE_02_SIMPLE_SAINT_WEEKDAY", "Short Typicon Case 2 — Non-polyeleos Feast of a Saint on a Weekday")

    def _resolve_saint_slots(self, day_rec: dict[str, Any]) -> tuple[dict[str, Any], str]:
        """Return merged saint/feast slots (Menaion proper -> Common fallback) and Common key."""
        common_key = day_rec["common_category"]
        common = (
            {}
            if day_rec.get("feast_class") == "lord"
            else self.loader.get_common(common_key)
        )
        jslots = day_rec.get("json_slots", {})
        printed = day_rec.get("menaion_printed_sections", {})
        m_slots = day_rec.get("menaion_matins_slots", {})

        def split_pars(txt: str) -> list[str]:
            if not txt:
                return []
            out: list[str] = []
            for p in txt.split("\n\n"):
                sp = p.strip()
                if not sp:
                    continue
                low = sp.lower()
                if low.startswith(("katabasia", "prokimenon:", "if anyone says,")):
                    continue
                out.append(sp)
            return out

        lic_proper = split_pars(jslots.get("vespers.stichera_lord_i_call", ""))
        praises_proper = split_pars(jslots.get("matins.stichera_praises", ""))
        apost_proper = split_pars(
            jslots.get("vespers.stichera_aposticha") or jslots.get("vespers.aposticha", "")
        )

        trop = day_rec.get("troparion") or common.get("troparion", "")
        kont = day_rec.get("kontakion") or common.get("kontakion", "")

        merged = {
            "troparion": trop,
            "kontakion": kont,
            "stichera_lord_i_call": lic_proper or common.get("stichera_lord_i_call", []),
            "doxastichon_lord_i_call": jslots.get("vespers.doxastichon_lord_i_call")
            or common.get("doxastichon_lord_i_call", ""),
            "theotokion_lord_i_call": jslots.get("vespers.theotokion_lord_i_call")
            or common.get("theotokion_lord_i_call", ""),
            "staurotheotokion_lord_i_call": jslots.get("vespers.staurotheotokion_lord_i_call")
            or common.get("staurotheotokion_lord_i_call", ""),
            "litiya": jslots.get("vespers.litiya", ""),
            "doxastichon_litiya": jslots.get("vespers.doxastichon_litiya", ""),
            "readings": jslots.get("vespers.readings")
            or day_rec.get("readings_note")
            or common.get("readings", ""),
            "stichera_aposticha": apost_proper
            or common.get("stichera_aposticha")
            or ([common["aposticha"]] if common.get("aposticha") else []),
            "doxastichon_aposticha": jslots.get("vespers.doxastichon_aposticha")
            or common.get("doxastichon_aposticha", ""),
            "theotokion_aposticha": jslots.get("vespers.theotokion_aposticha")
            or common.get("theotokion_aposticha", ""),
            "exaltation": m_slots.get("exaltation")
            or jslots.get("matins.magnification")
            or jslots.get("matins.megalynarion")
            or jslots.get("matins.exaltation")
            or common.get("exaltation", ""),
            "sessional": m_slots.get("post_polyeleos_sessional")
            or jslots.get("matins.sessional_polyeleos")
            or m_slots.get("sessional")
            or jslots.get("matins.sessional_1")
            or jslots.get("matins.sessional")
            or common.get("sessional", ""),
            "prokimenon": m_slots.get("prokimenon")
            or jslots.get("matins.prokeimenon")
            or common.get("prokimenon", ""),
            "gospel": m_slots.get("gospel")
            or jslots.get("matins.gospel")
            or common.get("gospel", ""),
            "canon": m_slots.get("canon")
            or jslots.get("matins.canon")
            or common.get("canon", ""),
            "exapostilarion": m_slots.get("exapostilarion")
            or jslots.get("matins.exapostilarion")
            or common.get("exapostilarion", ""),
            "exapostilarion_theotokion": m_slots.get("exapostilarion_theotokion")
            or jslots.get("matins.exapostilarion_glory", ""),
            "stichera_praises": m_slots.get("stichera_praises")
            or praises_proper
            or common.get("stichera_praises", []),
            "doxastichon_praises": m_slots.get("doxastichon_praises")
            or jslots.get("matins.doxastichon_praises")
            or common.get("doxastichon_praises", ""),
            "theotokion_praises": m_slots.get("theotokion_praises")
            or jslots.get("matins.theotokion_praises", ""),
            "printed_vespers": printed.get("vespers", ""),
            "printed_matins": printed.get("matins", ""),
            "printed_compline": printed.get("great_compline", ""),
            "dismissal": day_rec.get("dismissal", ""),
        }
        return merged, common_key

    def _get_weekday_theotokion(self, tone: int, dow: int, is_vespers: bool) -> str:
        """Select exact Stamford Daily Theotokion by Tone (1..8) and liturgical day_of_week (0..6)."""
        th_map = self.loader.get_tone(tone)["theotokia"]
        if dow == 0:
            return th_map.get("resurrectional", "")
        if dow == 1:
            return (
                th_map.get("sun_eve_mon_morn")
                or th_map.get("sun_vespers_mon_matins")
                or th_map.get("resurrectional", "")
            )
        if dow == 2:
            return th_map.get("mon_eve_tue_morn") or th_map.get("resurrectional", "")
        if dow in {3, 5}:
            return th_map.get("tue_thu_eve_wed_fri_morn") or th_map.get("resurrectional", "")
        if dow == 4:
            return th_map.get("wed_eve_thu_morn") or th_map.get("resurrectional", "")
        # Saturday (dow == 6): Friday evening Lord I have cried takes Dogmatikon; Troparia/Sat Matins takes fri_eve_sat_morn
        if is_vespers:
            return self.loader.get_tone(tone)["dogmatikon"]
        return th_map.get("fri_eve_sat_morn") or self.loader.get_tone(tone)["dogmatikon"]

    def _resolve_troparia_and_kontakia_summary(
        self,
        case_id: str,
        day_math: StamfordDayMath,
        day_rec: dict[str, Any],
        saint_slots: dict[str, Any],
    ) -> dict[str, str]:
        """Resolve Vespers/Matins Troparia, Hours Troparia/Kontakia, and Liturgy Hymn Summary."""
        tone = day_math.tone or 1
        tone_data = self.loader.get_tone(tone)
        res_trop = tone_data["resurrectional_troparion"]
        res_kont = tone_data["resurrectional_kontakion"]
        saint_trop = saint_slots["troparion"]
        saint_kont = saint_slots["kontakion"]
        saint_trop_tone = _extract_tone_num(saint_trop, default=tone)

        feast_mmdd = day_rec.get("feast_span_feast_mmdd")
        feast_rec = (
            self.loader.index["calendar_days"].get(feast_mmdd, {}) if feast_mmdd else {}
        )
        feast_trop = feast_rec.get("troparion", "")
        feast_kont = feast_rec.get("kontakion", "")

        # Movable Menaion overrides (Christ the King, Forefathers, Sunday before/after Christmas)
        men_mov = day_math.menaion_movable_key
        if men_mov:
            mov_tk = self.loader.index["movable_menaion"]["troparia_blocks"].get(men_mov, {})
            if mov_tk.get("troparion"):
                saint_trop = mov_tk["troparion"]
                saint_trop_tone = _extract_tone_num(saint_trop, default=tone)
            if mov_tk.get("kontakion"):
                saint_kont = mov_tk["kontakion"]

        # Seasonal Lenten / Floral Troparia override
        mov = day_math.movable_key
        seasonal_lenten = self.loader.index["seasonal"]["lenten"]
        seasonal_floral = self.loader.index["seasonal"]["floral"]
        if mov in seasonal_lenten and seasonal_lenten[mov].get("seasonal_troparion"):
            tb = seasonal_lenten[mov]["troparia_block"]
            return {
                "vespers_matins_troparia": tb,
                "hours_troparia": tb,
                "hours_kontakia": seasonal_lenten[mov].get("seasonal_kontakion") or saint_kont or res_kont,
                "liturgy_summary": f"**Seasonal Troparia & Kontakia ({seasonal_lenten[mov]['title']}):**\n\n{tb}",
            }
        if mov in seasonal_floral and seasonal_floral[mov].get("troparia_block"):
            tb = seasonal_floral[mov]["troparia_block"]
            return {
                "vespers_matins_troparia": tb,
                "hours_troparia": tb,
                "hours_kontakia": tb,
                "liturgy_summary": f"**Seasonal Troparia & Kontakia ({seasonal_floral[mov]['title']}):**\n\n{tb}",
            }

        if case_id in {"CASE_07_LORD_MAJOR_FEAST", "CASE_07_LORD_OR_THEOTOKOS_WEEKDAY", "STAMFORD_CHRIST_THE_KING"}:
            vm_trop = f"**Festal Troparion:**\n{saint_trop}"
            hrs_trop = vm_trop
            hrs_kont = f"**Festal Kontakion:**\n{saint_kont}"
            lit_sum = (
                "**Festal Antiphons / Entrance (if Feast of the Lord)**\n\n"
                f"**Troparion of the Feast:**\n{saint_trop}\n\n"
                f"**Glory be: Now and for ever — Kontakion of the Feast:**\n{saint_kont}\n\n"
                "**Instead of *It is truly right*: Ode 9 Irmos of the Feast.**"
            )
            return {
                "vespers_matins_troparia": vm_trop,
                "hours_troparia": hrs_trop,
                "hours_kontakia": hrs_kont,
                "liturgy_summary": lit_sum,
            }

        if day_math.day_of_week == 0:
            res_theot_matching_saint = self.loader.get_tone(saint_trop_tone)["theotokia"].get(
                "resurrectional", ""
            )
            lenten_kont = (
                seasonal_lenten[mov].get("seasonal_kontakion", "")
                if mov in seasonal_lenten
                else ""
            )

            if case_id == "MENAION_SUNDAY_OF_FOREFATHERS":
                ff_tk = self.loader.index["movable_menaion"]["troparia_blocks"]["sunday_of_forefathers"]
                ic_rec = self.loader.index["calendar_days"]["1209"]
                if day_rec["mmdd"] in {"1213", "1217"}:
                    vm_trop = (
                        f"**Resurrectional Troparion (Tone {tone}):**\n{res_trop}\n\n"
                        f"**Glory be — Troparion of the Saints:**\n{day_rec['troparion']}\n\n"
                        f"**Now and for ever — Troparion of the Holy Forefathers:**\n{ff_tk['troparion']}"
                    )
                else:
                    vm_trop = (
                        f"**Resurrectional Troparion (Tone {tone}):**\n{res_trop}\n\n"
                        f"**Glory be — Troparion of the Holy Forefathers:**\n{ff_tk['troparion']}\n\n"
                        f"**Now and for ever — Troparion of the Immaculate Conception:**\n{ic_rec['troparion']}"
                    )
                hrs_trop = vm_trop
                hrs_kont = (
                    f"**1st & 6th Hours — Kontakion of the Holy Fathers:**\n{ff_tk['kontakion']}\n\n"
                    f"**3rd & 9th Hours — Resurrectional Kontakion (Tone {tone}):**\n{res_kont}"
                )
                lit_sum = (
                    f"**Resurrectional Troparion (Tone {tone}):**\n{res_trop}\n\n"
                    f"**Troparion of the Holy Forefathers:**\n{ff_tk['troparion']}\n\n"
                    f"**Resurrectional Kontakion (Tone {tone}):**\n{res_kont}\n\n"
                    f"**Glory be: Now and for ever — Kontakion of the Holy Fathers:**\n{ff_tk['kontakion']}"
                )
                return {
                    "vespers_matins_troparia": vm_trop,
                    "hours_troparia": hrs_trop,
                    "hours_kontakia": hrs_kont,
                    "liturgy_summary": lit_sum,
                }

            if case_id == "MENAION_SUNDAY_BEFORE_CHRISTMAS":
                sbc_tk = self.loader.index["movable_menaion"]["troparia_blocks"]["sunday_before_christmas"]
                if day_rec["day_num"] in {18, 19}:
                    nf_label = "Resurrectional Theotokion (Tone 2)"
                    nf_trop = self.loader.get_tone(2)["theotokia"].get("resurrectional", "")
                    pref_kont = sbc_tk["kontakion"]
                elif day_rec["day_num"] == 24:
                    nf_label = "Troparion of Christmas Eve"
                    nf_trop = sbc_tk["prefeast_troparion_24"]
                    pref_kont = sbc_tk["prefeast_kontakion_24"]
                else:
                    nf_label = "Troparion of the Prefeast"
                    nf_trop = sbc_tk["prefeast_troparion_20_23"]
                    pref_kont = sbc_tk["prefeast_kontakion_20_23"]
                vm_trop = (
                    f"**Resurrectional Troparion (Tone {tone}):**\n{res_trop}\n\n"
                    f"**Glory be — Troparion of the Holy Fathers:**\n{sbc_tk['troparion']}\n\n"
                    f"**Now and for ever — {nf_label}:**\n{nf_trop}"
                )
                hrs_trop = vm_trop
                hrs_kont = (
                    f"**1st & 6th Hours — Kontakion of the Holy Fathers:**\n{sbc_tk['kontakion']}\n\n"
                    f"**3rd & 9th Hours — Kontakion of the Prefeast:**\n{pref_kont}"
                )
                lit_sum = (
                    f"**Resurrectional Troparion (Tone {tone}):**\n{res_trop}\n\n"
                    f"**Troparion of the Holy Fathers:**\n{sbc_tk['troparion']}\n\n"
                    f"**{nf_label}:**\n{nf_trop}\n\n"
                    f"**Glory be — Kontakion of the Holy Fathers:**\n{sbc_tk['kontakion']}\n\n"
                    f"**Now and for ever — Kontakion of the Prefeast:**\n{pref_kont}"
                )
                return {
                    "vespers_matins_troparia": vm_trop,
                    "hours_troparia": hrs_trop,
                    "hours_kontakia": hrs_kont,
                    "liturgy_summary": lit_sum,
                }

            if case_id == "CASE_10_LEAVETAKING_SUNDAY" and feast_trop:
                vm_trop = (
                    f"**Resurrectional Troparion (Tone {tone}):**\n{res_trop}\n\n"
                    f"**Glory be: Now and for ever — Troparion of the Feast:**\n{feast_trop}"
                )
                hrs_trop = vm_trop
                hrs_kont = (
                    f"**1st & 6th Hours — Resurrectional Kontakion (Tone {tone}):**\n{res_kont}\n\n"
                    f"**3rd & 9th Hours — Kontakion of the Feast:**\n{feast_kont}"
                )
                lit_sum = (
                    f"**Troparion of the Resurrection (Tone {tone}):**\n{res_trop}\n\n"
                    f"**Troparion of the Feast:**\n{feast_trop}\n\n"
                    f"**Kontakion of the Resurrection (Tone {tone}):**\n{res_kont}\n\n"
                    f"**Glory be: Now and for ever — Kontakion of the Feast:**\n{feast_kont}"
                )
                return {
                    "vespers_matins_troparia": vm_trop,
                    "hours_troparia": hrs_trop,
                    "hours_kontakia": hrs_kont,
                    "liturgy_summary": lit_sum,
                }

            if case_id == "CASE_08_POSTFEAST_SUNDAY" and feast_trop:
                if men_mov == "sunday_after_christmas":
                    sac_tk = self.loader.index["movable_menaion"]["troparia_blocks"]["sunday_after_christmas"]
                    if day_rec.get("troparion"):
                        vm_trop = (
                            f"**Resurrectional Troparion (Tone {tone}):**\n{res_trop}\n\n"
                            f"**Troparion of the Saint:**\n{day_rec['troparion']}\n\n"
                            f"**Glory be — Troparion of the Holy and Just Joseph, King David, and James:**\n{sac_tk['troparion']}\n\n"
                            f"**Now and for ever — Troparion of the Feast:**\n{feast_trop}"
                        )
                    else:
                        vm_trop = (
                            f"**Resurrectional Troparion (Tone {tone}):**\n{res_trop}\n\n"
                            f"**Glory be — Troparion of the Holy and Just Joseph, King David, and James:**\n{sac_tk['troparion']}\n\n"
                            f"**Now and for ever — Troparion of the Feast:**\n{feast_trop}"
                        )
                    hrs_trop = (
                        f"**Resurrectional Troparion (Tone {tone}):**\n{res_trop}\n\n"
                        f"**Glory be — Troparion of Sts. Joseph, David, and James:**\n{sac_tk['troparion']}"
                    )
                    hrs_kont = (
                        f"**1st & 6th Hours — Kontakion of the Feast:**\n{feast_kont}\n\n"
                        f"**3rd & 9th Hours — Kontakion of Sts. Joseph, David, and James:**\n{sac_tk['kontakion']}"
                    )
                    lit_sum = (
                        f"**Troparion of the Resurrection (Tone {tone}):**\n{res_trop}\n\n"
                        f"**Troparion of Sts. Joseph, David, and James:**\n{sac_tk['troparion']}\n\n"
                        f"**Troparion of the Feast:**\n{feast_trop}\n\n"
                        f"**Kontakion of Sts. Joseph, David, and James:**\n{sac_tk['kontakion']}\n\n"
                        f"**Glory be: Now and for ever — Kontakion of the Feast:**\n{feast_kont}"
                    )
                    return {
                        "vespers_matins_troparia": vm_trop,
                        "hours_troparia": hrs_trop,
                        "hours_kontakia": hrs_kont,
                        "liturgy_summary": lit_sum,
                    }

                vm_trop = (
                    f"**Resurrectional Troparion (Tone {tone}):**\n{res_trop}\n\n"
                    f"**Glory be — Troparion of the Saint:**\n{saint_trop}\n\n"
                    f"**Now and for ever — Troparion of the Feast:**\n{feast_trop}"
                )
                hrs_trop = (
                    f"**Resurrectional Troparion (Tone {tone}):**\n{res_trop}\n\n"
                    f"**Glory be — Troparion of the Feast:**\n{feast_trop}"
                )
                hrs_kont = (
                    f"**1st & 6th Hours — Kontakion of the Feast:**\n{feast_kont}\n\n"
                    f"**3rd & 9th Hours — Resurrectional Kontakion (Tone {tone}):**\n{res_kont}"
                )
                lit_sum = (
                    f"**Troparion of the Resurrection (Tone {tone}):**\n{res_trop}\n\n"
                    f"**Troparion of the Feast:**\n{feast_trop}\n\n"
                    f"**Kontakion of the Resurrection (Tone {tone}):**\n{res_kont}\n\n"
                    f"**Glory be: Now and for ever — Kontakion of the Feast:**\n{feast_kont}"
                )
                return {
                    "vespers_matins_troparia": vm_trop,
                    "hours_troparia": hrs_trop,
                    "hours_kontakia": hrs_kont,
                    "liturgy_summary": lit_sum,
                }

            # Prefeast on a Simple Sunday (e.g. Jan 3: Resur. + Saint + Prefeast)
            if (
                case_id == "CASE_01_SIMPLE_SAINT_SUNDAY"
                and day_rec.get("feast_span_role") == "prefeast"
                and day_rec.get("prefeast_troparion")
            ):
                pref_trop = day_rec["prefeast_troparion"]
                saint_only_trop = (
                    day_rec["troparion"]
                    if (day_rec.get("troparion") and day_rec["troparion"] != pref_trop)
                    else self.loader.get_common(day_rec["common_category"]).get("troparion", "")
                )
                vm_trop = (
                    f"**Resurrectional Troparion (Tone {tone}):**\n{res_trop}\n\n"
                    f"**Glory be — Troparion of the Saint:**\n{saint_only_trop}\n\n"
                    f"**Now and for ever — Troparion of the Prefeast:**\n{pref_trop}"
                )
                hrs_trop = (
                    f"**Resurrectional Troparion (Tone {tone}):**\n{res_trop}\n\n"
                    f"**Glory be — Troparion of the Prefeast:**\n{pref_trop}"
                )
                hrs_kont = (
                    f"**1st & 6th Hours — Resurrectional Kontakion (Tone {tone}):**\n{res_kont}\n\n"
                    f"**3rd & 9th Hours — Kontakion of the Prefeast:**\n{day_rec.get('prefeast_kontakion') or saint_kont}"
                )
                lit_sum = (
                    f"**Troparion of the Resurrection (Tone {tone}):**\n{res_trop}\n\n"
                    f"**Troparion of the Saint:**\n{saint_only_trop}\n\n"
                    f"**Troparion of the Prefeast:**\n{pref_trop}\n\n"
                    f"**Glory be: Now and for ever — Kontakion of the Prefeast:**\n{day_rec.get('prefeast_kontakion') or saint_kont}"
                )
                return {
                    "vespers_matins_troparia": vm_trop,
                    "hours_troparia": hrs_trop,
                    "hours_kontakia": hrs_kont,
                    "liturgy_summary": lit_sum,
                }

            # Cases 1, 3, 4, 5 & Lenten Triodion Sundays without a seasonal Troparion
            if case_id == "CASE_05_THEOTOKOS_FEAST_SUNDAY":
                vm_trop = (
                    f"**Resurrectional Troparion (Tone {tone}):**\n{res_trop}\n\n"
                    f"**Glory be: Now and for ever — Troparion of the Feast:**\n{saint_trop}"
                )
                lit_sum = (
                    "**Beatitudes: 4 from Resurrectional Tone + 4 from Feast Canon (Odes 3 & 6)**\n\n"
                    f"**Resurrectional Troparion (Tone {tone}):**\n{res_trop}\n\n"
                    f"**Troparion of the Feast:**\n{saint_trop}\n\n"
                    f"**Resurrectional Kontakion (Tone {tone}):**\n{res_kont}\n\n"
                    f"**Glory be: Now and for ever — Kontakion of the Feast:**\n{saint_kont}\n\n"
                    "**Instead of *It is truly right*: Ode 9 Irmos of the Feast.**"
                )
            else:
                vm_trop = (
                    f"**Resurrectional Troparion (Tone {tone}):**\n{res_trop}\n\n"
                    f"**Glory be — Troparion of the Saint/Feast:**\n{saint_trop}\n\n"
                    f"**Now and for ever — Resurrectional Theotokion (Tone {saint_trop_tone}):**\n{res_theot_matching_saint}"
                )
                if case_id in {"CASE_03_POLYELEOS_SUNDAY", "CASE_04_LITIYA_SUNDAY"}:
                    lit_sum = (
                        "**Beatitudes: 4 from Resurrectional Tone + 4 from Feast Canon (Ode 6)**\n\n"
                        f"**Resurrectional Troparion (Tone {tone}):**\n{res_trop}\n\n"
                        f"**Troparion of the Saint:**\n{saint_trop}\n\n"
                        f"**Resurrectional Kontakion (Tone {tone}):**\n{res_kont}\n\n"
                        f"**Glory be — Kontakion of the Saint:**\n{saint_kont}\n\n"
                        f"**Now and for ever — Resurrectional Theotokion (Tone {saint_trop_tone}):**\n{res_theot_matching_saint}"
                    )
                else:
                    # Case 1 (Simple Saint on Sunday) & Triodion Sundays without seasonal Troparion
                    eff_kont = lenten_kont or saint_kont
                    lit_sum = (
                        "**Beatitudes: 8 from the Resurrectional Tone of the Week**\n\n"
                        f"**Resurrectional Troparion (Tone {tone}):**\n{res_trop}\n\n"
                        f"**Troparion of the Saint:**\n{saint_trop}\n\n"
                        f"**Kontakion of the Resurrection (Tone {tone}):**\n{res_kont}\n\n"
                        f"**Glory be — Kontakion:**\n{eff_kont}\n\n"
                        f"**Now and for ever — Steadfast Protectress / Resurrectional Theotokion (Tone {saint_trop_tone}):**\n{res_theot_matching_saint}"
                    )

            hrs_trop = (
                f"**Resurrectional Troparion (Tone {tone}):**\n{res_trop}\n\n"
                f"**Glory be — Troparion of the Saint/Feast:**\n{saint_trop}"
            )
            if lenten_kont:
                hrs_kont = (
                    f"**1st & 6th Hours — Resurrectional Kontakion (Tone {tone}):**\n{res_kont}\n\n"
                    f"**3rd & 9th Hours — Triodion Kontakion:**\n{lenten_kont}"
                )
            elif case_id == "CASE_01_SIMPLE_SAINT_SUNDAY":
                hrs_kont = f"**All Hours — Resurrectional Kontakion (Tone {tone}):**\n{res_kont}"
            else:
                hrs_kont = (
                    f"**1st & 6th Hours — Kontakion of the Feast/Saint:**\n{saint_kont}\n\n"
                    f"**3rd & 9th Hours — Resurrectional Kontakion (Tone {tone}):**\n{res_kont}"
                )
            return {
                "vespers_matins_troparia": vm_trop,
                "hours_troparia": hrs_trop,
                "hours_kontakia": hrs_kont,
                "liturgy_summary": lit_sum,
            }

        # Weekday Cases (2, 6, 9, 11, Lenten Weekday)
        if case_id == "TRIODION_GREAT_LENT_WEEKDAY":
            hor = self.loader.index["horologion"]
            ht = hor["hours_templates"]
            lenten_hrs_trop = (
                f"**First Hour:**\n{ht['hour_1_lenten_trop']}\n\n"
                f"**Third Hour:**\n{ht['hour_3_lenten_trop']}\n\n"
                f"**Sixth Hour:**\n{ht['hour_6_lenten_trop']}\n\n"
                f"**Ninth Hour:**\n{ht['hour_9_lenten_trop']}"
            )
            lenten_hrs_kont = (
                f"**First Hour:**\n{ht['hour_1_lenten_kont']}\n\n"
                f"**Third Hour:**\n{ht['hour_3_lenten_kont']}\n\n"
                f"**Sixth Hour:**\n{ht['hour_6_lenten_kont']}\n\n"
                f"**Ninth Hour:**\n{ht['hour_9_lenten_kont']}"
            )
            return {
                "vespers_matins_troparia": hor["vespers"]["lenten_ending"],
                "hours_troparia": lenten_hrs_trop,
                "hours_kontakia": lenten_hrs_kont,
                "liturgy_summary": "**Great Fast Weekday — Liturgy of the Presanctified Gifts (Wed/Fri) or Typica.**",
            }

        wk_theot = self._get_weekday_theotokion(saint_trop_tone, day_math.day_of_week, is_vespers=False)
        daily_tk = self.loader.index["daily_troparia"].get(str(day_math.day_of_week), {})
        daily_trop = daily_tk.get("troparion", "")
        daily_kont = daily_tk.get("kontakion", "")

        if case_id in {"CASE_09_POSTFEAST_POLYELEOS_WEEKDAY", "CASE_09_POSTFEAST_WEEKDAY"} and feast_trop:
            vm_trop = (
                f"**Troparion of the Feast:**\n{feast_trop}\n\n"
                f"**Glory be — Troparion of the Saint:**\n{saint_trop}\n\n"
                f"**Now and for ever — Troparion of the Feast (or Theotokion):**\n{feast_trop}"
            )
            hrs_trop = f"**Troparion of the Feast:**\n{feast_trop}\n\n**Glory be — Troparion of the Saint:**\n{saint_trop}"
            hrs_kont = (
                f"**1st & 6th Hours — Kontakion of the Feast:**\n{feast_kont}\n\n"
                f"**3rd & 9th Hours — Kontakion of the Saint:**\n{saint_kont}"
            )
            lit_sum = (
                f"**Troparion of the Feast:**\n{feast_trop}\n\n"
                f"**Troparion of the Saint:**\n{saint_trop}\n\n"
                f"**Kontakion of the Saint:**\n{saint_kont}\n\n"
                f"**Glory be: Now and for ever — Kontakion of the Feast:**\n{feast_kont}"
            )
        elif case_id == "CASE_11_LEAVETAKING_WEEKDAY" and feast_trop:
            vm_trop = f"**Troparion of the Feast:**\n{feast_trop}"
            hrs_trop = vm_trop
            hrs_kont = f"**Kontakion of the Feast:**\n{feast_kont}"
            lit_sum = f"**Troparion of the Feast:**\n{feast_trop}\n\n**Glory be: Now and for ever — Kontakion of the Feast:**\n{feast_kont}"
        else:
            vm_trop = (
                f"**Troparion of the Saint/Feast:**\n{saint_trop}\n\n"
                f"**Glory be: Now and for ever — Daily Theotokion (Tone {saint_trop_tone}):**\n{wk_theot}"
            )
            hrs_trop = f"**Troparion of the Saint/Feast:**\n{saint_trop}"
            hrs_kont = f"**Kontakion of the Saint/Feast:**\n{saint_kont}"
            lit_sum = (
                f"**Troparion of the Day ({daily_tk.get('label', day_math.weekday_name)}):**\n{daily_trop}\n\n"
                f"**Troparion of the Saint:**\n{saint_trop}\n\n"
                f"**Kontakion of the Day:**\n{daily_kont}\n\n"
                f"**Glory be — Kontakion of the Saint:**\n{saint_kont}\n\n"
                f"**Now and for ever — Daily Theotokion (Tone {saint_trop_tone}):**\n{wk_theot}"
            )

        return {
            "vespers_matins_troparia": vm_trop,
            "hours_troparia": hrs_trop,
            "hours_kontakia": hrs_kont,
            "liturgy_summary": lit_sum,
        }

    def resolve_vespers(
        self,
        case_id: str,
        day_math: StamfordDayMath,
        day_rec: dict[str, Any],
        saint_slots: dict[str, Any],
        tk_summary: dict[str, str],
        options: StamfordPolicyOptions,
    ) -> ResolvedService:
        hor_v = self.loader.index["horologion"]["vespers"]
        mov = day_math.movable_key
        men_mov = day_math.menaion_movable_key
        tone = day_math.tone or 1
        dow = day_math.day_of_week

        # Specialty seasonal full-printed Vespers (Holy Week, Bright Week, Lenten/Floral Sundays, Major Feasts)
        seasonal_block = self._lookup_printed_seasonal_or_major_vespers(
            case_id, mov, men_mov, day_rec, saint_slots, options
        )
        if seasonal_block:
            prop_slots = [
                ResolvedSlot("vesp_commem", "Commemoration & Rubrics", f"**{day_rec['calendar_title']}** ({case_id})", True),
                ResolvedSlot("vesp_seasonal", "Vespers Variable Propers (Stamford Printed Text)", seasonal_block, True),
                ResolvedSlot("vesp_trop", "Dismissal Troparia", tk_summary["vespers_matins_troparia"], True),
            ]
            full_slots = [
                ResolvedSlot("vesp_open", "Usual Beginning & Psalm 103", hor_v["opening_and_psalm_103"], False),
                ResolvedSlot("vesp_glit", "Litany of Peace", hor_v["great_litany"], False),
                ResolvedSlot("vesp_ps140", "Psalms 140 & 141", hor_v["psalms_140_141_intro"], False),
                ResolvedSlot("vesp_seasonal_full", "Vespers Propers & Stichera", seasonal_block, True),
                ResolvedSlot("vesp_joy", "Entrance & O Joyful Light", hor_v["entrance_rite"] + "\n\n" + hor_v["joyful_light"], False),
                ResolvedSlot("vesp_prok", "Evening Prokimenon", hor_v["daily_prokimena"][str(dow)], True),
                ResolvedSlot("vesp_litanies", "Evening Litany, Deign O Lord, & Completion Litany", hor_v["fervent_litany"] + "\n\n" + hor_v["deign_o_lord"] + "\n\n" + hor_v["completion_litany"], False),
                ResolvedSlot("vesp_sim", "Canticle of Simeon & Trisagion", hor_v["simeon_and_trisagion"], False),
                ResolvedSlot("vesp_trop_full", "Troparia", tk_summary["vespers_matins_troparia"], True),
                ResolvedSlot("vesp_dism", "Dismissal", day_rec.get("dismissal") or (hor_v["great_dismissal_sunday"] if dow == 0 else hor_v["daily_dismissal"]), False),
            ]
            return ResolvedService("vespers", "Vespers", prop_slots, full_slots)

        # Standard Short Typicon Cases 1-11 Vespers
        tone_data = self.loader.get_tone(tone)
        feast_mmdd = day_rec.get("feast_span_feast_mmdd")
        feast_rec = self.loader.index["calendar_days"].get(feast_mmdd, {}) if feast_mmdd else {}
        feast_slots, _ = self._resolve_saint_slots(feast_rec) if feast_rec else ({}, "")

        lic_stichera: list[str] = []
        lic_dox = ""
        lic_theot = ""
        apost_stichera: list[str] = []
        apost_dox = ""
        apost_theot = ""
        has_entrance = dow == 0 or case_id in {
            "CASE_03_POLYELEOS_SUNDAY",
            "CASE_04_LITIYA_SUNDAY",
            "CASE_05_THEOTOKOS_FEAST_SUNDAY",
            "CASE_06_POLYELEOS_OR_LITIYA_WEEKDAY",
        }
        has_litiya = case_id in {"CASE_04_LITIYA_SUNDAY", "CASE_05_THEOTOKOS_FEAST_SUNDAY"} or (
            case_id == "CASE_06_POLYELEOS_OR_LITIYA_WEEKDAY" and day_rec["stamford_symbol"] == "litiya"
        )

        if dow == 0:
            res_lic = tone_data["sat_vespers"]["stichera_lord_i_call"]
            res_apost = tone_data["sat_vespers"]["stichera_aposticha"]
            dogmatikon = tone_data["dogmatikon"]
            if case_id == "CASE_01_SIMPLE_SAINT_SUNDAY":
                lic_stichera = expand_stichera_to_count(res_lic, 7) + expand_stichera_to_count(
                    saint_slots["stichera_lord_i_call"], 3
                )
                lic_dox = saint_slots["doxastichon_lord_i_call"]
                lic_theot = dogmatikon
                apost_stichera = res_apost
                apost_dox = ""
                apost_theot = tone_data["sat_vespers"]["theotokion_aposticha"]
            elif case_id in {"CASE_03_POLYELEOS_SUNDAY", "CASE_04_LITIYA_SUNDAY", "CASE_10_LEAVETAKING_SUNDAY"}:
                target_pool = feast_slots if (case_id == "CASE_10_LEAVETAKING_SUNDAY" and feast_slots) else saint_slots
                lic_stichera = expand_stichera_to_count(res_lic, 4) + expand_stichera_to_count(
                    target_pool["stichera_lord_i_call"], 6
                )
                lic_dox = target_pool["doxastichon_lord_i_call"]
                lic_theot = dogmatikon
                apost_stichera = res_apost
                apost_dox = target_pool["doxastichon_aposticha"]
                dox_tone = _extract_tone_num(apost_dox, default=tone)
                apost_theot = (
                    target_pool["theotokion_aposticha"]
                    if case_id == "CASE_10_LEAVETAKING_SUNDAY"
                    else self.loader.get_tone(dox_tone)["theotokia"].get("resurrectional", dogmatikon)
                )
            elif case_id == "CASE_05_THEOTOKOS_FEAST_SUNDAY":
                lic_stichera = expand_stichera_to_count(res_lic, 4) + expand_stichera_to_count(
                    saint_slots["stichera_lord_i_call"], 6
                )
                lic_dox = saint_slots["doxastichon_lord_i_call"]
                lic_theot = saint_slots["theotokion_lord_i_call"] or lic_dox
                apost_stichera = res_apost
                apost_dox = saint_slots["doxastichon_aposticha"]
                apost_theot = ""
            elif case_id == "CASE_08_POSTFEAST_SUNDAY":
                f_lic = feast_slots.get("stichera_lord_i_call", []) if feast_slots else []
                lic_stichera = (
                    expand_stichera_to_count(res_lic, 4)
                    + expand_stichera_to_count(f_lic or saint_slots["stichera_lord_i_call"], 3)
                    + expand_stichera_to_count(saint_slots["stichera_lord_i_call"], 3)
                )
                lic_dox = (feast_slots.get("doxastichon_lord_i_call") if feast_slots else "") or saint_slots["doxastichon_lord_i_call"]
                lic_theot = dogmatikon
                apost_stichera = res_apost
                apost_dox = feast_slots.get("doxastichon_aposticha", "") if feast_slots else ""
                apost_theot = tone_data["sat_vespers"]["theotokion_aposticha"]
        else:
            # Weekday Eve Vespers: dow=1 (Sun eve) .. dow=6 (Fri eve)
            wk_vesp_keys = {
                1: "sun_vespers",
                2: "mon_vespers",
                3: "tue_vespers",
                4: "wed_vespers",
                5: "thu_vespers",
                6: "fri_vespers",
            }
            wk_oct = tone_data["weekdays"][wk_vesp_keys[dow]]
            if case_id in {"CASE_06_POLYELEOS_OR_LITIYA_WEEKDAY", "CASE_11_LEAVETAKING_WEEKDAY"}:
                target_pool = feast_slots if (case_id == "CASE_11_LEAVETAKING_WEEKDAY" and feast_slots) else saint_slots
                lic_stichera = expand_stichera_to_count(target_pool["stichera_lord_i_call"], 6)
                lic_dox = target_pool["doxastichon_lord_i_call"]
                dox_t = _extract_tone_num(lic_dox, default=tone)
                lic_theot = (
                    tone_data["dogmatikon"]
                    if dow == 6
                    else (target_pool["theotokion_lord_i_call"] or self._get_weekday_theotokion(dox_t, dow, True))
                )
                apost_stichera = expand_stichera_to_count(
                    target_pool["stichera_aposticha"] or wk_oct["stichera_aposticha"], 3
                )
                apost_dox = target_pool["doxastichon_aposticha"] or wk_oct["doxastichon_aposticha"]
                apost_theot = target_pool["theotokion_aposticha"] or self._get_weekday_theotokion(dox_t, dow, True)
            elif case_id in {"CASE_09_POSTFEAST_POLYELEOS_WEEKDAY", "CASE_09_POSTFEAST_WEEKDAY"}:
                f_lic = feast_slots.get("stichera_lord_i_call", []) if feast_slots else wk_oct["stichera_lord_i_call"]
                lic_stichera = expand_stichera_to_count(f_lic, 3) + expand_stichera_to_count(
                    saint_slots["stichera_lord_i_call"], 3
                )
                lic_dox = saint_slots["doxastichon_lord_i_call"]
                lic_theot = feast_slots.get("theotokion_lord_i_call", "") if feast_slots else self._get_weekday_theotokion(tone, dow, True)
                apost_stichera = expand_stichera_to_count(
                    (feast_slots.get("stichera_aposticha") if feast_slots else None) or wk_oct["stichera_aposticha"], 3
                )
                apost_dox = saint_slots["doxastichon_aposticha"]
                apost_theot = feast_slots.get("theotokion_aposticha", "") if feast_slots else self._get_weekday_theotokion(tone, dow, True)
            else:
                # Case 2 (Simple Saint on Weekday) & Great Lent Weekday
                if dow == 6:
                    lic_stichera = expand_stichera_to_count(saint_slots["stichera_lord_i_call"], 3) + expand_stichera_to_count(
                        wk_oct["stichera_lord_i_call"], 3
                    )
                    lic_dox = ""
                    lic_theot = tone_data["dogmatikon"]
                else:
                    lic_stichera = expand_stichera_to_count(wk_oct["stichera_lord_i_call"], 3) + expand_stichera_to_count(
                        saint_slots["stichera_lord_i_call"], 3
                    )
                    lic_dox = saint_slots["doxastichon_lord_i_call"] or wk_oct["doxastichon_lord_i_call"]
                    dox_t = _extract_tone_num(lic_dox, default=tone)
                    if dow in {3, 5}:
                        lic_theot = (
                            saint_slots.get("staurotheotokion_lord_i_call")
                            or saint_slots.get("theotokion_lord_i_call")
                            or wk_oct["theotokion_lord_i_call"]
                            or self._get_weekday_theotokion(dox_t, dow, True)
                        )
                    else:
                        lic_theot = (
                            saint_slots.get("theotokion_lord_i_call")
                            or wk_oct["theotokion_lord_i_call"]
                            or self._get_weekday_theotokion(dox_t, dow, True)
                        )
                apost_stichera = expand_stichera_to_count(wk_oct["stichera_aposticha"], 3)
                apost_dox = (
                    day_rec.get("json_slots", {}).get("vespers.doxastichon_aposticha", "")
                    or wk_oct["doxastichon_aposticha"]
                )
                apost_theot = wk_oct["theotokion_aposticha"] or self._get_weekday_theotokion(tone, dow, True)

        lic_linear = interleave_countdown_stichera(
            hor_v["countdown_verses"], lic_stichera, lic_dox, lic_theot
        )
        apost_linear = interleave_aposticha(
            apost_stichera, hor_v["daily_aposticha_verses"], apost_dox, apost_theot
        )
        prokimenon_txt = hor_v["daily_prokimena"][str(dow)]
        readings_txt = saint_slots["readings"] if case_id in {
            "CASE_03_POLYELEOS_SUNDAY",
            "CASE_04_LITIYA_SUNDAY",
            "CASE_05_THEOTOKOS_FEAST_SUNDAY",
            "CASE_06_POLYELEOS_OR_LITIYA_WEEKDAY",
        } else ""

        propers_slots: list[ResolvedSlot] = [
            ResolvedSlot("vesp_lic", f'Stichera at "O Lord, I have cried" ({len(lic_stichera)} Stichera)', lic_linear, True),
            ResolvedSlot("vesp_prok", "Evening Prokimenon", prokimenon_txt, True),
        ]
        if readings_txt:
            propers_slots.append(ResolvedSlot("vesp_read", "Old Testament Readings", readings_txt, True))
        if has_litiya and saint_slots["litiya"]:
            litiya_blk = saint_slots["litiya"]
            if saint_slots["doxastichon_litiya"]:
                litiya_blk += "\n\n**Glory be:** " + _strip_leading_glory_now(saint_slots["doxastichon_litiya"])
            propers_slots.append(ResolvedSlot("vesp_litiya_st", "Stichera at the Litiya", litiya_blk, True))
        propers_slots.append(ResolvedSlot("vesp_apost", "Aposticha", apost_linear, True))
        propers_slots.append(ResolvedSlot("vesp_trop", "Dismissal Troparia", tk_summary["vespers_matins_troparia"], True))

        opening_blk = (
            hor_v["opening_and_psalm_103"]
            if has_litiya
            else hor_v.get("opening_without_litiya_and_psalm_103", hor_v["opening_and_psalm_103"])
        )
        is_great_vespers = (dow == 0) or has_entrance or has_litiya

        full_slots: list[ResolvedSlot] = [
            ResolvedSlot("vesp_open", "Usual Beginning & Psalm 103", opening_blk, False),
            ResolvedSlot("vesp_glit", "Litany of Peace", hor_v["great_litany"], False),
            ResolvedSlot("vesp_ps140", "Psalms 140 & 141", hor_v["psalms_140_141_intro"], False),
            ResolvedSlot("vesp_lic_full", f'Stichera at "O Lord, I have cried" ({len(lic_stichera)} Stichera)', lic_linear, True),
        ]
        if has_entrance:
            full_slots.append(ResolvedSlot("vesp_ent", "The Entrance & O Joyful Light", hor_v["entrance_rite"] + "\n\n" + hor_v["joyful_light"], False))
        else:
            full_slots.append(ResolvedSlot("vesp_joy", "O Joyful Light", hor_v["joyful_light"], False))
        full_slots.append(ResolvedSlot("vesp_prok_full", "Evening Prokimenon", prokimenon_txt, True))
        if readings_txt:
            full_slots.append(ResolvedSlot("vesp_read_full", "Old Testament Readings", readings_txt, True))
        if is_great_vespers:
            full_slots.append(
                ResolvedSlot(
                    "vesp_lit_deign",
                    "Litany, Deign O Lord, & Completion Litany",
                    hor_v["fervent_litany"] + "\n\n" + hor_v["deign_o_lord"] + "\n\n" + hor_v["completion_litany"],
                    False,
                )
            )
        else:
            full_slots.append(
                ResolvedSlot(
                    "vesp_lit_deign",
                    "Deign, O Lord, & Completion Litany",
                    hor_v["deign_o_lord"] + "\n\n" + hor_v["completion_litany"],
                    False,
                )
            )
        if has_litiya:
            litiya_full = hor_v["litiya_prayers"]
            if saint_slots["litiya"]:
                litiya_full = saint_slots["litiya"] + "\n\n" + litiya_full
            full_slots.append(ResolvedSlot("vesp_litiya_full", "Litiya", litiya_full, True))
        full_slots.append(ResolvedSlot("vesp_apost_full", "Aposticha", apost_linear, True))
        full_slots.append(ResolvedSlot("vesp_sim", "Canticle of Simeon & Trisagion", hor_v["simeon_and_trisagion"], False))
        full_slots.append(ResolvedSlot("vesp_trop_full", "Troparia", tk_summary["vespers_matins_troparia"], True))
        if has_litiya:
            full_slots.append(ResolvedSlot("vesp_loaves", "Blessing of the Loaves & Psalm 33", hor_v["blessing_of_loaves_and_ps33"], False))
        if case_id != "TRIODION_GREAT_LENT_WEEKDAY":
            if not is_great_vespers and dow != 6:
                full_slots.append(
                    ResolvedSlot(
                        "vesp_post_trop_lit",
                        'Litany ("Have mercy on us, O God")',
                        hor_v["daily_post_troparia_litany"],
                        False,
                    )
                )
            if day_rec.get("dismissal"):
                dism = day_rec["dismissal"]
            elif dow == 0 or has_litiya:
                dism = hor_v["great_dismissal_sunday"]
            elif case_id == "CASE_06_POLYELEOS_OR_LITIYA_WEEKDAY":
                dism = hor_v["daily_dismissal"]
            else:
                dism = hor_v.get("daily_dismissals_by_dow", {}).get(str(dow), hor_v["daily_dismissal"])

            hymns_av = hor_v.get("hymns_after_vespers", {})
            if dow == 0:
                after_vesp_hymn = hymns_av.get("saturday_evening", "")
            elif case_id in {"CASE_06_POLYELEOS_OR_LITIYA_WEEKDAY", "CASE_07_LORD_OR_THEOTOKOS_WEEKDAY", "CASE_11_LEAVETAKING_WEEKDAY"}:
                after_vesp_hymn = (
                    feast_rec.get("kontakion", "")
                    if case_id == "CASE_11_LEAVETAKING_WEEKDAY" and feast_rec
                    else saint_slots.get("kontakion", "")
                )
            elif dow == 1:
                after_vesp_hymn = hymns_av.get("sunday_evening", "")
            else:
                after_vesp_hymn = hymns_av.get("weekday", "")

            dism_with_hymn = (
                f"{dism}\n\n**Hymn After Vespers:**\n{after_vesp_hymn}"
                if after_vesp_hymn
                else dism
            )
            full_slots.append(ResolvedSlot("vesp_dism", "Dismissal & Concluding Hymn", dism_with_hymn, False))

        return ResolvedService("vespers", "Vespers", propers_slots, full_slots)

    def resolve_matins(
        self,
        case_id: str,
        day_math: StamfordDayMath,
        day_rec: dict[str, Any],
        saint_slots: dict[str, Any],
        tk_summary: dict[str, str],
        options: StamfordPolicyOptions,
    ) -> ResolvedService:
        hor_m = self.loader.index["horologion"]["matins"]
        mov = day_math.movable_key
        men_mov = day_math.menaion_movable_key
        tone = day_math.tone or 1
        dow = day_math.day_of_week

        seasonal_matins = self._lookup_printed_seasonal_or_major_matins(
            case_id, mov, men_mov, day_rec, saint_slots, options
        )
        if seasonal_matins:
            prop_slots = [
                ResolvedSlot("mat_commem", "Commemoration & Rubrics", f"**{day_rec['calendar_title']}** ({case_id})", True),
                ResolvedSlot("mat_trop", 'Troparia at "God is the Lord"', tk_summary["vespers_matins_troparia"], True),
                ResolvedSlot("mat_seasonal", "Matins Variable Propers (Stamford Printed Text)", seasonal_matins, True),
            ]
            full_slots = [
                ResolvedSlot("mat_six", "Royal Office & The Six Psalms", hor_m["royal_office_and_six_psalms"], False),
                ResolvedSlot("mat_god", 'Litany of Peace & "God is the Lord"', hor_m["great_litany_and_god_is_lord"], False),
                ResolvedSlot("mat_trop_f", "Troparia", tk_summary["vespers_matins_troparia"], True),
                ResolvedSlot("mat_seasonal_f", "Matins Propers, Gospel, Canon, & Praises", seasonal_matins, True),
                ResolvedSlot("mat_gdox", "Great Doxology", hor_m["great_doxology"], False),
                ResolvedSlot("mat_end", "Final Litanies & Dismissal", hor_m["final_litanies_and_dismissal"], False),
            ]
            return ResolvedService("matins", "Matins", prop_slots, full_slots)

        tone_data = self.loader.get_tone(tone)
        feast_mmdd = day_rec.get("feast_span_feast_mmdd")
        feast_rec = self.loader.index["calendar_days"].get(feast_mmdd, {}) if feast_mmdd else {}
        feast_slots, _ = self._resolve_saint_slots(feast_rec) if feast_rec else ({}, "")

        if dow == 0:
            sun_oct = tone_data["sun_matins"]
            eoth_num = day_math.eothinon or 1
            eoth_data = self.loader.get_eothinon(eoth_num)
            is_festal_sun = case_id in {
                "CASE_03_POLYELEOS_SUNDAY",
                "CASE_04_LITIYA_SUNDAY",
                "CASE_05_THEOTOKOS_FEAST_SUNDAY",
            }
            use_polyeleos = (
                is_festal_sun
                or day_math.in_polyeleos_season
                or day_rec["stamford_symbol"] in {"polyeleos", "litiya"}
            )
            is_triodion_prep_sun = mov in {"publican_pharisee", "prodigal_son"}
            tri_entry = self.loader.index["seasonal"]["lenten"].get(mov, {}) if is_triodion_prep_sun else {}
            tri_slots = tri_entry.get("matins_slots", {})
            tri_kont = tri_entry.get("seasonal_kontakion", "")

            # Sessional & Hypakoe / Exaltation
            sessionals_blk = sun_oct["sessionals"]
            if is_festal_sun and saint_slots["sessional"]:
                post_poly_blk = (
                    (f"**Exaltation:**\n{saint_slots['exaltation']}\n\n" if saint_slots["exaltation"] else "")
                    + f"**Festal Sessional Hymn:**\n{saint_slots['sessional']}"
                )
            else:
                post_poly_blk = tone_data["hypakoe"]

            # Patronal override in Case 4 (p. 1345: if church patron, take Festal Prokimenon & Gospel)
            if case_id == "CASE_04_LITIYA_SUNDAY" and options.is_patron_feast and saint_slots["gospel"]:
                gradual_blk = hor_m["gradual_tone_4_festal"]
                prokim_blk = saint_slots["prokimenon"] or sun_oct["prokimenon"]
                gospel_title = "Festal Matins Gospel (Patron Saint Override)"
                gospel_blk = saint_slots["gospel"]
            else:
                gradual_blk = sun_oct["gradual"]
                prokim_blk = sun_oct["prokimenon"]
                gospel_title = f"Resurrectional Matins Gospel ({eoth_data['heading']})"
                gospel_blk = eoth_data["gospel"]

            # Canon: Irmoi 1-6 + Kontakion + Irmoi 7-8 + Ode 9
            mov_men_tblocks = self.loader.index["movable_menaion"]["troparia_blocks"]
            mov_men_printed = self.loader.index["movable_menaion"]["printed_sections"]

            if case_id == "MENAION_SUNDAY_OF_FOREFATHERS":
                after_ode_6_kont = mov_men_tblocks["sunday_of_forefathers"]["kontakion"]
            elif case_id == "MENAION_SUNDAY_BEFORE_CHRISTMAS":
                sbc_tk = mov_men_tblocks["sunday_before_christmas"]
                after_ode_6_kont = sbc_tk["kontakion"] + (
                    f"\n\n{sbc_tk['prefeast_kontakion_20_23']}"
                    if day_rec["day_num"] >= 20 and sbc_tk.get("prefeast_kontakion_20_23")
                    else ""
                )
            elif case_id == "CASE_08_POSTFEAST_SUNDAY" and men_mov == "sunday_after_christmas":
                sac_tk = mov_men_tblocks["sunday_after_christmas"]
                after_ode_6_kont = sac_tk["kontakion"] + (
                    f"\n\n{feast_rec.get('kontakion', '')}" if feast_rec.get("kontakion") else ""
                )
            elif is_triodion_prep_sun and tri_kont:
                after_ode_6_kont = tri_kont
            elif is_festal_sun and saint_slots["kontakion"]:
                after_ode_6_kont = saint_slots["kontakion"]
            else:
                after_ode_6_kont = tone_data["resurrectional_kontakion"]

            extra_canon = ""
            extra_canon_heading = "Canon of the Feast/Saint"
            if is_festal_sun and saint_slots["canon"]:
                extra_canon = saint_slots["canon"]
            elif case_id == "MENAION_SUNDAY_OF_FOREFATHERS" and day_rec["mmdd"] == "1213":
                extra_canon = self.loader.get_common("martyrs").get("canon", "")
                extra_canon_heading = "Common Canon of Two or More Martyrs (Ode 9)"
            elif is_triodion_prep_sun and tri_slots.get("canon_ode_9"):
                extra_canon = tri_slots["canon_ode_9"]
                extra_canon_heading = f"Triodion Canon ({tri_entry.get('title', 'Lenten Triodion')} — Ode 9)"

            canon_propers = (
                f"### Irmoi of Odes 1–6 (Tone {tone})\n\n{sun_oct['canon_irmoi_1_6']}\n\n"
                f"### Kontakion after Ode 6\n\n{after_ode_6_kont}\n\n"
                f"### Irmoi of Odes 7–8 (Tone {tone})\n\n{sun_oct['canon_irmoi_7_8']}\n\n"
                f"### Ode 9 (Tone {tone})\n\n{sun_oct['canon_ode_9']}"
            )
            if extra_canon:
                canon_propers += f"\n\n### {extra_canon_heading}\n\n{extra_canon}"

            # Exapostilarion resolution per Stamford Short Typicon & Movable Menaion/Triodion
            exap_blk = f"{eoth_data['exapostilarion']}\n\n{eoth_data['theotokion']}"
            if case_id == "MENAION_SUNDAY_OF_FOREFATHERS":
                ff_ms = mov_men_printed["sunday_of_forefathers"]["matins_slots"]
                exap_blk = (
                    f"{eoth_data['exapostilarion']}\n\n"
                    f"**Glory be:**\n{_strip_leading_glory_now(ff_ms['exapostilarion_glory'])}\n\n"
                    f"**Now and for ever:**\n{_strip_leading_glory_now(ff_ms['exapostilarion_theotokion'])}"
                )
            elif case_id == "MENAION_SUNDAY_BEFORE_CHRISTMAS":
                sbc_ms = mov_men_printed["sunday_before_christmas"]["matins_slots"]
                exap_blk = (
                    f"{eoth_data['exapostilarion']}\n\n"
                    f"**Glory be:**\n{_strip_leading_glory_now(sbc_ms['exapostilarion'])}\n\n"
                    f"**Now and for ever:**\n{_strip_leading_glory_now(sbc_ms['exapostilarion_theotokion'])}"
                )
            elif is_triodion_prep_sun and tri_slots.get("exapostilarion_glory"):
                exap_blk = (
                    f"{eoth_data['exapostilarion']}\n\n"
                    f"**Glory be:**\n{_strip_leading_glory_now(tri_slots['exapostilarion_glory'])}\n\n"
                    f"**Now and for ever:**\n{_strip_leading_glory_now(tri_slots['exapostilarion_theotokion'])}"
                )
            elif case_id in {"CASE_08_POSTFEAST_SUNDAY", "CASE_10_LEAVETAKING_SUNDAY"}:
                postfeast_key = f"postfeast_{feast_mmdd}" if feast_mmdd else ""
                post_exap = (
                    mov_men_printed.get(postfeast_key, {})
                    .get("matins_slots", {})
                    .get("exapostilarion", "")
                )
                feast_exap = post_exap or feast_slots.get("exapostilarion", "")
                if feast_exap:
                    exap_blk = (
                        f"{eoth_data['exapostilarion']}\n\n"
                        f"**Glory be: Now and for ever — Exapostilarion of the Feast:**\n{_strip_leading_glory_now(feast_exap)}"
                    )
            elif (
                case_id == "CASE_01_SIMPLE_SAINT_SUNDAY"
                and day_rec.get("feast_span_role") == "prefeast"
                and day_rec.get("prefeast_matins_slots", {}).get("exapostilarion")
            ):
                pref_exap = day_rec["prefeast_matins_slots"]["exapostilarion"]
                exap_blk = (
                    f"{eoth_data['exapostilarion']}\n\n"
                    f"**Glory be: Now and for ever — Exapostilarion of the Prefeast:**\n{_strip_leading_glory_now(pref_exap)}"
                )
            elif is_festal_sun and saint_slots["exapostilarion"]:
                exap_blk = (
                    f"{eoth_data['exapostilarion']}\n\n"
                    f"**Glory be — Exapostilarion of the Feast/Saint:**\n{_strip_leading_glory_now(saint_slots['exapostilarion'])}\n\n"
                    f"**Now and for ever:**\n{_strip_leading_glory_now(saint_slots.get('exapostilarion_theotokion') or eoth_data['theotokion'])}"
                )

            # Praises Stichera ratios per Stamford Short Typicon Cases 1, 3, 4, 5, 8, 10 & Movable Sundays
            if case_id == "MENAION_SUNDAY_OF_FOREFATHERS":
                ff_ms = mov_men_printed["sunday_of_forefathers"]["matins_slots"]
                ic_slots, _ = self._resolve_saint_slots(self.loader.index["calendar_days"]["1209"])
                if day_rec["mmdd"] != "1217" and ic_slots.get("stichera_praises"):
                    pr_items = expand_stichera_to_count(sun_oct["praises_stichera"][:3], 3) + expand_stichera_to_count(
                        ic_slots["stichera_praises"], 3
                    )
                else:
                    pr_items = sun_oct["praises_stichera"][:6]
                pr_linear = interleave_countdown_stichera(
                    hor_m["praises_countdown_verses"],
                    pr_items,
                    doxastichon=ff_ms["doxastichon_praises"] or eoth_data["gospel_sticheron"],
                    theotokion=hor_m["sunday_theotokion_tone2"],
                )
            elif case_id == "MENAION_SUNDAY_BEFORE_CHRISTMAS":
                sbc_ms = mov_men_printed["sunday_before_christmas"]["matins_slots"]
                pr_items = expand_stichera_to_count(sun_oct["praises_stichera"][:3], 3) + expand_stichera_to_count(
                    sbc_ms["stichera_praises"], 3
                )
                pr_linear = interleave_countdown_stichera(
                    hor_m["praises_countdown_verses"],
                    pr_items,
                    doxastichon=sbc_ms["doxastichon_praises"] or eoth_data["gospel_sticheron"],
                    theotokion=hor_m["sunday_theotokion_tone2"],
                )
            elif is_triodion_prep_sun and tri_slots.get("stichera_praises"):
                pr_items = expand_stichera_to_count(sun_oct["praises_stichera"][:3], 3) + expand_stichera_to_count(
                    tri_slots["stichera_praises"], 3
                )
                pr_linear = interleave_countdown_stichera(
                    hor_m["praises_countdown_verses"],
                    pr_items,
                    doxastichon=tri_slots["doxastichon_praises"] or eoth_data["gospel_sticheron"],
                    theotokion=hor_m["sunday_theotokion_tone2"],
                )
            elif case_id == "CASE_01_SIMPLE_SAINT_SUNDAY":
                pr_items = sun_oct["praises_stichera"]
                pr_linear = interleave_countdown_stichera(
                    hor_m["praises_countdown_verses"],
                    pr_items,
                    doxastichon=eoth_data["gospel_sticheron"],
                    theotokion=hor_m["sunday_theotokion_tone2"],
                    mode_is_praises_8=True,
                )
            elif case_id == "CASE_05_THEOTOKOS_FEAST_SUNDAY":
                pr_items = expand_stichera_to_count(sun_oct["praises_stichera"][:3], 3) + expand_stichera_to_count(
                    saint_slots["stichera_praises"], 3
                )
                pr_linear = interleave_countdown_stichera(
                    hor_m["praises_countdown_verses"],
                    pr_items,
                    doxastichon=saint_slots["doxastichon_praises"] or eoth_data["gospel_sticheron"],
                    theotokion=hor_m["sunday_theotokion_tone2"],
                )
            else:
                # Cases 3, 4, 8, 10 -> 4 Resurrectional + 2 Festal/Saint = 6 Stichera
                target_pool = feast_slots if (case_id in {"CASE_08_POSTFEAST_SUNDAY", "CASE_10_LEAVETAKING_SUNDAY"} and feast_slots) else saint_slots
                pr_items = expand_stichera_to_count(sun_oct["praises_stichera"][:4], 4) + expand_stichera_to_count(
                    target_pool["stichera_praises"] or sun_oct["praises_stichera"][4:6], 2
                )
                pr_linear = interleave_countdown_stichera(
                    hor_m["praises_countdown_verses"],
                    pr_items,
                    doxastichon=eoth_data["gospel_sticheron"],
                    theotokion=hor_m["sunday_theotokion_tone2"],
                )

            post_dox_trop = (
                hor_m["post_doxology_odd"] if (tone % 2 == 1) else hor_m["post_doxology_even"]
            )

            propers_slots = [
                ResolvedSlot("mat_trop", f'Troparia at "God is the Lord" (Tone {tone})', tk_summary["vespers_matins_troparia"], True),
                ResolvedSlot("mat_sess", f"Sessional Hymns (Tone {tone})", sessionals_blk, True),
                ResolvedSlot("mat_hyp", "Hypakoe / Festal Sessional & Exaltation", post_poly_blk, True),
                ResolvedSlot("mat_grad", f"Gradual Hymn (Tone {tone})", gradual_blk, True),
                ResolvedSlot("mat_prok", f"Matins Prokimenon (Tone {tone})", prokim_blk, True),
                ResolvedSlot("mat_gosp", gospel_title, gospel_blk, True),
            ]
            if is_triodion_prep_sun and tri_slots.get("post_psalm50"):
                propers_slots.append(
                    ResolvedSlot(
                        "mat_ps50_triodion",
                        'Post-Psalm 50 Hymns ("Open to me the doors of repentance")',
                        tri_slots["post_psalm50"],
                        True,
                    )
                )
            propers_slots.extend(
                [
                    ResolvedSlot("mat_canon", "The Canon", canon_propers, True),
                    ResolvedSlot("mat_exap", "Exapostilarion & Theotokion", exap_blk, True),
                    ResolvedSlot("mat_praises", "Stichera at the Praises", pr_linear, True),
                    ResolvedSlot("mat_postdox", "Post-Doxology Resurrectional Troparion", post_dox_trop, True),
                ]
            )

            full_slots = [
                ResolvedSlot("mat_six", "Royal Office & The Six Psalms", hor_m["royal_office_and_six_psalms"], False),
                ResolvedSlot("mat_god", 'Litany of Peace & "God is the Lord"', hor_m["great_litany_and_god_is_lord"], False),
                ResolvedSlot("mat_trop_f", "Troparia", tk_summary["vespers_matins_troparia"], True),
                ResolvedSlot("mat_sess_f", f"Sessional Hymns (Tone {tone})", sessionals_blk, True),
            ]
            if use_polyeleos:
                poly_body = hor_m["polyeleos_8_verses"]
                if is_triodion_prep_sun and tri_slots.get("psalm_136"):
                    poly_body = poly_body + "\n\n" + tri_slots["psalm_136"]
                full_slots.append(ResolvedSlot("mat_poly", "Polyeleos", poly_body, False))
            if not is_festal_sun:
                full_slots.append(ResolvedSlot("mat_evlog", "Resurrectional Troparia (Hosts of Angels)", hor_m["hosts_of_angels_evlogitaria"], False))
            ps50_body = hor_m["psalm_50_sunday"]
            ps50_title = "Psalm 50 & Post-Gospel Prayers"
            if is_triodion_prep_sun and tri_slots.get("post_psalm50"):
                ps50_body = ps50_body + "\n\n" + tri_slots["post_psalm50"]
                ps50_title = "Psalm 50 & Repentance Hymns"
            ode9_body = (
                sun_oct["canon_ode_9"]
                + (f"\n\n### {extra_canon_heading}\n\n{extra_canon}" if extra_canon else "")
                + "\n\n"
                + hor_m["holy_is_the_lord_3x"]
            )
            full_slots.extend(
                [
                    ResolvedSlot("mat_hyp_f", "Hypakoe / Exaltation & Festal Sessional", post_poly_blk, True),
                    ResolvedSlot("mat_grad_f", "Gradual Hymn", gradual_blk, True),
                    ResolvedSlot("mat_gosp_pre", "Gospel Rite & Prokimenon", hor_m["gospel_rite_pre"] + "\n\n" + prokim_blk + "\n\n" + hor_m["gospel_rite_post_prokimenon"], True),
                    ResolvedSlot("mat_gosp_f", gospel_title, gospel_blk, True),
                    ResolvedSlot("mat_hb", "Hymn of Resurrection", hor_m["having_beheld_resurrection"], False),
                    ResolvedSlot("mat_ps50", ps50_title, ps50_body, False),
                    ResolvedSlot("mat_canon_1_8", "Canon (Irmoi 1–8 & Kontakion)", f"{sun_oct['canon_irmoi_1_6']}\n\n{after_ode_6_kont}\n\n{sun_oct['canon_irmoi_7_8']}", True),
                    ResolvedSlot("mat_mag", "Canticle of the Mother of God (Magnificat) & Small Litany", hor_m["magnificat_and_small_litany"], False),
                    ResolvedSlot("mat_ode9", "Canon — Ode 9 & Holy is the Lord", ode9_body, True),
                    ResolvedSlot("mat_exap_f", "Exapostilarion & Theotokion", exap_blk, True),
                    ResolvedSlot("mat_pr_intro", "Psalms of Praise (Psalms 148–149)", hor_m["praises_psalms_intro"], False),
                    ResolvedSlot("mat_pr_f", "Stichera at the Praises", pr_linear, True),
                    ResolvedSlot("mat_gdox", "Great Doxology", hor_m["great_doxology"], False),
                    ResolvedSlot("mat_pdox_f", "Post-Doxology Resurrectional Troparion", post_dox_trop, True),
                    ResolvedSlot("mat_end", "Final Litanies & Sunday Dismissal", hor_m["final_litanies_and_dismissal"], False),
                ]
            )
            return ResolvedService("matins", "Sunday Matins", propers_slots, full_slots)

        # Weekday Matins: Case 6 (Polyeleos/Litiya) & Case 11 (Leave-taking) vs Case 2 (Simple) / Lenten Weekday
        if case_id in {"CASE_06_POLYELEOS_OR_LITIYA_WEEKDAY", "CASE_09_POSTFEAST_POLYELEOS_WEEKDAY", "CASE_11_LEAVETAKING_WEEKDAY"}:
            target_pool = feast_slots if (case_id == "CASE_11_LEAVETAKING_WEEKDAY" and feast_slots) else saint_slots
            pr_count = 4
            pr_items = expand_stichera_to_count(target_pool["stichera_praises"] or target_pool["stichera_lord_i_call"], pr_count)
            pr_linear = interleave_countdown_stichera(
                hor_m["praises_countdown_verses"],
                pr_items,
                doxastichon=target_pool["doxastichon_praises"] or target_pool["doxastichon_lord_i_call"],
                theotokion=self._get_weekday_theotokion(tone, dow, False),
            )
            propers_slots = [
                ResolvedSlot("mat_trop", 'Troparia at "God is the Lord"', tk_summary["vespers_matins_troparia"], True),
                ResolvedSlot("mat_exalt", "Exaltation & Sessional Hymn", f"{target_pool['exaltation']}\n\n{target_pool['sessional']}".strip(), True),
                ResolvedSlot("mat_prok_gosp", "Festal Prokimenon & Gospel", f"{target_pool['prokimenon']}\n\n{target_pool['gospel']}".strip() or "See Common of the Saints.", True),
                ResolvedSlot("mat_canon", "Festal Canon & Kontakion", f"{target_pool['canon']}\n\n{target_pool['kontakion']}".strip(), True),
                ResolvedSlot("mat_exap", "Exapostilarion", target_pool["exapostilarion"], True),
                ResolvedSlot("mat_praises", "Stichera at the Praises", pr_linear, True),
            ]
            full_slots = [
                ResolvedSlot("mat_six", "Royal Office & The Six Psalms", hor_m["royal_office_and_six_psalms"], False),
                ResolvedSlot("mat_god", 'Litany of Peace & "God is the Lord"', hor_m["great_litany_and_god_is_lord"], False),
                ResolvedSlot("mat_trop_f", "Troparia", tk_summary["vespers_matins_troparia"], True),
                ResolvedSlot("mat_poly", "Polyeleos & Exaltation", hor_m["polyeleos_8_verses"] + "\n\n" + target_pool["exaltation"], True),
                ResolvedSlot("mat_sess_f", "Sessional Hymn & Gradual (Tone 4)", target_pool["sessional"] + "\n\n" + hor_m["gradual_tone_4_festal"], True),
                ResolvedSlot("mat_gosp_f", "Festal Prokimenon & Gospel", f"{target_pool['prokimenon']}\n\n{target_pool['gospel']}".strip(), True),
                ResolvedSlot("mat_ps50", "Psalm 50", hor_m["psalm_50_only"], False),
                ResolvedSlot("mat_canon_f", "Festal Canon & Magnificat", target_pool["canon"] + "\n\n" + hor_m["magnificat_and_small_litany"], True),
                ResolvedSlot("mat_exap_f", "Exapostilarion", target_pool["exapostilarion"], True),
                ResolvedSlot("mat_pr_intro", "Psalms of Praise", hor_m["praises_psalms_intro"], False),
                ResolvedSlot("mat_pr_f", "Stichera at the Praises", pr_linear, True),
                ResolvedSlot("mat_gdox", "Great Doxology", hor_m["great_doxology"], False),
                ResolvedSlot("mat_pdox_trop", "Troparion of the Feast/Saint", target_pool["troparion"], True),
                ResolvedSlot("mat_end", "Final Litanies & Dismissal", hor_m["final_litanies_and_dismissal"], False),
            ]
            return ResolvedService("matins", "Festal Weekday Matins", propers_slots, full_slots)

        # Case 2 (Simple Saint on Weekday) & Great Lent Weekday (Lesser Doxology + Aposticha)
        wk_mat_keys = {
            1: "mon_matins",
            2: "tue_matins",
            3: "wed_matins",
            4: "thu_matins",
            5: "fri_matins",
            6: "sat_matins",
        }
        wk_oct = tone_data["weekdays"][wk_mat_keys[dow]]
        apost_linear = interleave_aposticha(
            expand_stichera_to_count(wk_oct["stichera_aposticha"], 3),
            hor_m["weekday_aposticha_verses"],
            doxastichon=saint_slots["doxastichon_aposticha"] or wk_oct["doxastichon_aposticha"],
            theotokion=wk_oct["theotokion_aposticha"] or self._get_weekday_theotokion(tone, dow, False),
        )
        canon_blk = (
            f"{wk_oct['canon_irmoi_1_6']}\n\n"
            f"### Kontakion after Ode 6\n\n{saint_slots['kontakion']}\n\n"
            f"{wk_oct['canon_7_9']}"
        )
        is_lent_wk = case_id == "TRIODION_GREAT_LENT_WEEKDAY"

        propers_slots = [
            ResolvedSlot(
                "mat_trop",
                "Lenten Alleluia & Triadika" if is_lent_wk else 'Troparia at "God is the Lord"',
                (hor_m["lenten_alleluia"] + "\n\n" + hor_m["lenten_triadika_block"]) if is_lent_wk else tk_summary["vespers_matins_troparia"],
                True,
            ),
            ResolvedSlot("mat_sess", f"Daily Sessional Hymns (Tone {tone})", wk_oct["sessionals"], True),
            ResolvedSlot("mat_canon", f"Daily Canon (Tone {tone}) & Kontakion", canon_blk, True),
            ResolvedSlot("mat_apost", "Aposticha", apost_linear, True),
        ]
        full_slots = [
            ResolvedSlot("mat_six", "Royal Office & The Six Psalms", hor_m["royal_office_and_six_psalms"], False),
            ResolvedSlot(
                "mat_god",
                "Litany of Peace & Alleluia" if is_lent_wk else 'Litany of Peace & "God is the Lord"',
                (hor_m["lenten_alleluia"] + "\n\n" + hor_m["lenten_triadika_block"]) if is_lent_wk else (hor_m["great_litany_and_god_is_lord"] + "\n\n" + tk_summary["vespers_matins_troparia"]),
                True,
            ),
            ResolvedSlot("mat_sess_f", f"Sessional Hymns (Tone {tone})", wk_oct["sessionals"], True),
            ResolvedSlot("mat_ps50", "Psalm 50", hor_m["psalm_50_only"], False),
            ResolvedSlot("mat_canon_f", "Canon & Magnificat", wk_oct["canon_irmoi_1_6"] + "\n\n" + saint_slots["kontakion"] + "\n\n" + hor_m["magnificat_and_small_litany"] + "\n\n" + wk_oct["canon_7_9"], True),
            ResolvedSlot("mat_ldox", "Lesser Doxology & Completion Litany", hor_m["lesser_doxology_and_litany"], False),
            ResolvedSlot("mat_apost_f", "Aposticha", apost_linear, True),
            ResolvedSlot(
                "mat_end",
                "Concluding Prayers & Dismissal",
                hor_m["lenten_matins_ending"] if is_lent_wk else (hor_m["weekday_good_to_give_thanks_and_end"] + "\n\n" + tk_summary["vespers_matins_troparia"]),
                False,
            ),
        ]
        return ResolvedService("matins", "Weekday Matins", propers_slots, full_slots)

    def resolve_single_hour(
        self, hour_num: int, tk_summary: dict[str, str], is_lenten: bool = False
    ) -> ResolvedService:
        ht = self.loader.index["horologion"]["hours_templates"]
        names = {1: "First Hour", 3: "Third Hour", 6: "Sixth Hour", 9: "Ninth Hour"}
        h_name = names[hour_num]
        if is_lenten:
            trop = ht[f"hour_{hour_num}_lenten_trop"]
            kont = ht[f"hour_{hour_num}_lenten_kont"]
            post = ht[f"hour_{hour_num}_lenten_post_kont"]
        else:
            trop = tk_summary["hours_troparia"] + "\n\n" + ht[f"hour_{hour_num}_theotokion"]
            kont = tk_summary["hours_kontakia"]
            post = ht[f"hour_{hour_num}_post_kont"]

        prop = [
            ResolvedSlot(f"h{hour_num}_trop", f"{h_name} — Troparia", trop, True),
            ResolvedSlot(f"h{hour_num}_kont", f"{h_name} — Kontakion", kont, True),
        ]
        full = [
            ResolvedSlot(f"h{hour_num}_pre", f"{h_name} — Opening & Psalms", ht[f"hour_{hour_num}_pre_trop"], False),
            ResolvedSlot(f"h{hour_num}_trop_f", f"{h_name} — Troparia & Theotokion", trop, True),
            ResolvedSlot(f"h{hour_num}_mid", f"{h_name} — Verses & Trisagion", ht[f"hour_{hour_num}_mid"], False),
            ResolvedSlot(f"h{hour_num}_kont_f", f"{h_name} — Kontakion", kont, True),
            ResolvedSlot(f"h{hour_num}_post", f"{h_name} — Concluding Prayer", post, False),
        ]
        return ResolvedService(f"hour-{hour_num}", h_name, prop, full)

    def resolve_all_hours(
        self, tk_summary: dict[str, str], is_lenten: bool = False
    ) -> ResolvedService:
        prop: list[ResolvedSlot] = [
            ResolvedSlot("hrs_trop", "Hours (1st, 3rd, 6th, 9th) — Variable Troparia", tk_summary["hours_troparia"], True),
            ResolvedSlot("hrs_kont", "Hours (1st, 3rd, 6th, 9th) — Variable Kontakia", tk_summary["hours_kontakia"], True),
        ]
        full: list[ResolvedSlot] = []
        for h_num in (1, 3, 6, 9):
            sub = self.resolve_single_hour(h_num, tk_summary, is_lenten=is_lenten)
            full.extend(sub.full_slots)
        return ResolvedService("hours", "The Four Hours (1st, 3rd, 6th, 9th)", prop, full)

    def resolve_typica(
        self, tk_summary: dict[str, str], is_lenten: bool = False
    ) -> ResolvedService:
        ht = self.loader.index["horologion"]["hours_templates"]
        kont = ht["typica_lenten_kont"] if is_lenten else tk_summary["hours_kontakia"]
        post = ht["typica_lenten_post_kont"] if is_lenten else ht["typica_post_kont"]
        prop = [
            ResolvedSlot("typ_kont", "Typica — Variable Kontakion", kont, True),
        ]
        full = [
            ResolvedSlot("typ_pre", "Typica — Psalms, Beatitudes, & Creed", ht["typica_pre_trop"], False),
            ResolvedSlot("typ_kont_f", "Typica — Kontakion", kont, True),
            ResolvedSlot("typ_post", "Typica — Concluding Prayers & Dismissal", post, False),
        ]
        return ResolvedService("typica", "The Typica", prop, full)

    def resolve_compline(
        self, great: bool, day_rec: dict[str, Any], tk_summary: dict[str, str]
    ) -> ResolvedService:
        raw_svcs = self.loader.index["horologion"]["services_full_raw"]
        printed_comp = day_rec.get("menaion_printed_sections", {}).get("great_compline", "")
        if great:
            body = printed_comp + "\n\n" + raw_svcs["great_compline"] if printed_comp else raw_svcs["great_compline"]
            prop = [
                ResolvedSlot(
                    "gcomp_prop",
                    "Great Compline — Festal Litiya / Troparia",
                    printed_comp or tk_summary["vespers_matins_troparia"],
                    True,
                )
            ]
            full = [ResolvedSlot("gcomp_full", "Great Compline", body, False)]
            return ResolvedService("great-compline", "Great Compline", prop, full)

        prop = [
            ResolvedSlot("scomp_prop", "Small Compline — Variable Troparia & Kontakion", tk_summary["vespers_matins_troparia"] + "\n\n" + tk_summary["hours_kontakia"], True)
        ]
        full = [
            ResolvedSlot("scomp_full", "Small Compline", raw_svcs["small_compline"] + "\n\n### Variable Troparia & Kontakion\n\n" + tk_summary["vespers_matins_troparia"] + "\n\n" + tk_summary["hours_kontakia"], False)
        ]
        return ResolvedService("small-compline", "Small Compline", prop, full)

    def resolve_nocturn(
        self, day_math: StamfordDayMath, tk_summary: dict[str, str]
    ) -> ResolvedService:
        raw_svcs = self.loader.index["horologion"]["services_full_raw"]
        if day_math.day_of_week == 0:
            key, title = "sunday_nocturn", "Sunday Nocturn"
        elif day_math.day_of_week == 6:
            key, title = "saturday_nocturn", "Saturday Nocturn"
        else:
            key, title = "daily_nocturn", "Daily Nocturn"
        prop = [ResolvedSlot("noct_prop", f"{title} — Variable Kontakion/Theotokion", tk_summary["hours_kontakia"], True)]
        full = [ResolvedSlot("noct_full", title, raw_svcs[key], False)]
        return ResolvedService("nocturn", title, prop, full)

    def resolve_liturgy_hymn_summary(
        self, tk_summary: dict[str, str]
    ) -> ResolvedService:
        slot = ResolvedSlot(
            "lit_hymns",
            "Divine Liturgy — Short Typicon Variable Hymn Order",
            tk_summary["liturgy_summary"],
            True,
        )
        return ResolvedService("liturgy-propers", "Divine Liturgy Hymn Summary (Short Typicon)", [slot], [slot])

    def resolve_specialty_service(
        self, service_key: str, day_math: StamfordDayMath, day_rec: dict[str, Any]
    ) -> ResolvedService:
        seas = self.loader.index["seasonal"]
        men_printed = self.loader.index["movable_menaion"]["printed_sections"]

        if service_key == "royal-hours":
            if day_rec["mmdd"] == "0105" or (day_rec["mmdd"] == "0103" and day_math.day_of_week == 5):
                rh = men_printed.get("royal_hours_0105", {})
                txt = "\n\n".join(v for k, v in rh.items())
                title = "Great (Royal) Hours of Theophany"
            elif day_rec["mmdd"] == "1224" or (day_rec["mmdd"] == "1222" and day_math.day_of_week == 5):
                rh = men_printed.get("royal_hours_1224", {})
                txt = "\n\n".join(v for k, v in rh.items())
                title = "Great (Royal) Hours of the Nativity"
            else:
                txt = seas["floral"]["great_friday"]["royal_hours"]
                title = "Great (Royal) Hours of Great and Holy Friday"
        elif service_key == "paschal-hours":
            txt = seas["floral"]["pascha"]["paschal_hours"]
            title = "Hours for Bright Week (Paschal Hours)"
        elif service_key == "passion-matins":
            txt = seas["floral"]["great_friday"]["passion_matins"]
            title = "Great Friday — Passion Matins (Twelve Passion Gospels)"
        elif service_key == "shroud-vespers":
            txt = seas["floral"]["great_friday"]["shroud_vespers"]
            title = "Great Friday — Vespers with the Placement of the Holy Shroud"
        elif service_key == "jerusalem-matins":
            txt = seas["floral"]["great_saturday"]["jerusalem_matins"]
            title = "Great Saturday — Jerusalem Matins"
        elif service_key == "paschal-matins":
            txt = seas["floral"]["pascha"]["paschal_matins"]
            title = "Paschal Resurrectional Matins"
        elif service_key == "kneeling-vespers":
            txt = seas["floral"]["pentecost_sunday"]["kneeling_vespers"]
            title = "Pentecost — Vespers with the Kneeling Prayers"
        elif service_key == "matins-with-prostrations":
            txt = seas["lenten"]["matins_with_prostrations"]["matins"]
            title = "Matins with Prostrations (Great Canon of St. Andrew of Crete)"
        elif service_key in {"te-deum", "supplication", "panakhyda"}:
            s_key = service_key.replace("-", "_")
            txt = seas["supplement"][s_key]
            titles = {
                "te_deum": "Supplement 1 — We Praise You, O God (Te Deum)",
                "supplication": "Supplement 2 — Exposition of the Blessed Sacrament & Supplication",
                "panakhyda": "Supplement 3 — Ordinary & Paschal Panakhyda",
            }
            title = titles[s_key]
        else:
            raise ValueError(f"Unknown specialty service '{service_key}'")

        slot = ResolvedSlot(service_key, title, txt, True)
        return ResolvedService(service_key, title, [slot], [slot])

    def _lookup_printed_seasonal_or_major_vespers(
        self,
        case_id: str,
        mov: Optional[str],
        men_mov: Optional[str],
        day_rec: dict[str, Any],
        saint_slots: dict[str, Any],
        options: StamfordPolicyOptions,
    ) -> str:
        seas = self.loader.index["seasonal"]
        if mov == "pascha" or mov == "bright_week":
            return seas["floral"]["pascha"]["vespers"]
        if mov == "great_friday":
            return seas["floral"]["great_friday"]["shroud_vespers"]
        if mov in seas["floral"] and seas["floral"][mov].get("vespers"):
            return seas["floral"][mov]["vespers"]
        if mov == "lent_sunday_2":
            if options.include_palamas:
                return seas["lenten"]["lent_sunday_2"]["palamas_vespers"]
            return seas["lenten"]["lent_sunday_2"]["vespers_base"]
        if mov in seas["lenten"] and seas["lenten"][mov].get("vespers"):
            return seas["lenten"][mov]["vespers"]
        if men_mov and men_mov in self.loader.index["movable_menaion"]["printed_sections"]:
            return self.loader.index["movable_menaion"]["printed_sections"][men_mov].get("vespers", "")
        if case_id in {"CASE_07_LORD_MAJOR_FEAST", "CASE_07_LORD_OR_THEOTOKOS_WEEKDAY"} and saint_slots["printed_vespers"]:
            return saint_slots["printed_vespers"]
        return ""

    def _lookup_printed_seasonal_or_major_matins(
        self,
        case_id: str,
        mov: Optional[str],
        men_mov: Optional[str],
        day_rec: dict[str, Any],
        saint_slots: dict[str, Any],
        options: StamfordPolicyOptions,
    ) -> str:
        seas = self.loader.index["seasonal"]
        if mov == "pascha":
            return seas["floral"]["pascha"]["paschal_matins"]
        if mov == "bright_week":
            return seas["floral"]["pascha"]["bright_week_matins"]
        if mov == "great_friday":
            return seas["floral"]["great_friday"]["passion_matins"]
        if mov == "great_saturday":
            return seas["floral"]["great_saturday"]["jerusalem_matins"]
        if mov in seas["floral"] and seas["floral"][mov].get("matins"):
            return seas["floral"][mov]["matins"]
        if mov == "lent_sunday_2":
            base_m = seas["lenten"]["lent_sunday_2"]["matins_base"]
            if options.include_palamas:
                return seas["lenten"]["lent_sunday_2"]["palamas_matins"] + "\n\n" + base_m
            return base_m
        if mov in {"publican_pharisee", "prodigal_son"}:
            return ""
        if mov in seas["lenten"] and seas["lenten"][mov].get("matins"):
            return seas["lenten"][mov]["matins"]
        if (
            men_mov
            and men_mov not in {"sunday_of_forefathers", "sunday_before_christmas"}
            and men_mov in self.loader.index["movable_menaion"]["printed_sections"]
        ):
            return self.loader.index["movable_menaion"]["printed_sections"][men_mov].get("matins", "")
        if case_id in {"CASE_07_LORD_MAJOR_FEAST", "CASE_07_LORD_OR_THEOTOKOS_WEEKDAY"} and saint_slots["printed_matins"]:
            return saint_slots["printed_matins"]
        return ""

    def resolve_plan(
        self,
        day_math: StamfordDayMath,
        service_request: str,
        options: StamfordPolicyOptions,
    ) -> StamfordResolvedPlan:
        d = day_math.liturgical_date
        day_rec = self.loader.get_day_record(d.month, d.day)
        case_id, case_desc = self.determine_case(day_math, day_rec)
        saint_slots, common_used = self._resolve_saint_slots(day_rec)
        tk_summary = self._resolve_troparia_and_kontakia_summary(
            case_id, day_math, day_rec, saint_slots
        )

        svc_norm = service_request.strip().lower().replace("_", "-")
        resolved_services: list[ResolvedService] = []

        if svc_norm == "daily-office":
            if day_math.movable_key == "pascha":
                resolved_services.extend(
                    [
                        self.resolve_specialty_service("paschal-matins", day_math, day_rec),
                        self.resolve_specialty_service("paschal-hours", day_math, day_rec),
                        self.resolve_vespers(case_id, day_math, day_rec, saint_slots, tk_summary, options),
                    ]
                )
            elif day_math.movable_key == "bright_week":
                resolved_services.extend(
                    [
                        self.resolve_vespers(case_id, day_math, day_rec, saint_slots, tk_summary, options),
                        self.resolve_matins(case_id, day_math, day_rec, saint_slots, tk_summary, options),
                        self.resolve_specialty_service("paschal-hours", day_math, day_rec),
                    ]
                )
            elif day_math.movable_key == "great_friday":
                resolved_services.extend(
                    [
                        self.resolve_specialty_service("passion-matins", day_math, day_rec),
                        self.resolve_specialty_service("royal-hours", day_math, day_rec),
                        self.resolve_specialty_service("shroud-vespers", day_math, day_rec),
                    ]
                )
            elif day_math.movable_key == "great_saturday":
                resolved_services.extend(
                    [
                        self.resolve_specialty_service("jerusalem-matins", day_math, day_rec),
                        self.resolve_vespers(case_id, day_math, day_rec, saint_slots, tk_summary, options),
                    ]
                )
            else:
                is_lent_wk = case_id == "TRIODION_GREAT_LENT_WEEKDAY"
                resolved_services.append(
                    self.resolve_vespers(case_id, day_math, day_rec, saint_slots, tk_summary, options)
                )
                if is_lent_wk:
                    resolved_services.append(self.resolve_compline(True, day_rec, tk_summary))
                resolved_services.append(
                    self.resolve_matins(case_id, day_math, day_rec, saint_slots, tk_summary, options)
                )
                resolved_services.append(self.resolve_all_hours(tk_summary, is_lenten=is_lent_wk))
                if is_lent_wk:
                    resolved_services.append(self.resolve_typica(tk_summary, is_lenten=True))
                else:
                    resolved_services.append(self.resolve_liturgy_hymn_summary(tk_summary))
        elif svc_norm == "vespers":
            resolved_services.append(
                self.resolve_vespers(case_id, day_math, day_rec, saint_slots, tk_summary, options)
            )
        elif svc_norm == "matins":
            resolved_services.append(
                self.resolve_matins(case_id, day_math, day_rec, saint_slots, tk_summary, options)
            )
        elif svc_norm == "hours":
            resolved_services.append(
                self.resolve_all_hours(tk_summary, is_lenten=(case_id == "TRIODION_GREAT_LENT_WEEKDAY"))
            )
        elif svc_norm in {"hour-1", "hour-3", "hour-6", "hour-9"}:
            resolved_services.append(
                self.resolve_single_hour(
                    int(svc_norm.split("-")[1]),
                    tk_summary,
                    is_lenten=(case_id == "TRIODION_GREAT_LENT_WEEKDAY"),
                )
            )
        elif svc_norm == "typica":
            resolved_services.append(
                self.resolve_typica(tk_summary, is_lenten=(case_id == "TRIODION_GREAT_LENT_WEEKDAY"))
            )
        elif svc_norm == "small-compline":
            resolved_services.append(self.resolve_compline(False, day_rec, tk_summary))
        elif svc_norm == "great-compline":
            resolved_services.append(self.resolve_compline(True, day_rec, tk_summary))
        elif svc_norm == "nocturn":
            resolved_services.append(self.resolve_nocturn(day_math, tk_summary))
        elif svc_norm in {"liturgy", "liturgy-propers"}:
            resolved_services.append(self.resolve_liturgy_hymn_summary(tk_summary))
        else:
            resolved_services.append(
                self.resolve_specialty_service(svc_norm, day_math, day_rec)
            )

        # Scan resolved text for literal (name)/(names) placeholders & singular/plural Common notes
        editorial_notes: list[str] = []
        has_name_placeholder = any(
            "(name)" in sl.body.lower() or "(names)" in sl.body.lower()
            for svc in resolved_services
            for sl in (svc.propers_slots + svc.full_slots)
        )
        if has_name_placeholder:
            editorial_notes.append(
                "Stamford's Common of the Saints prints literal `(name)` / `(names)` placeholders in this service; preserved verbatim per Stamford text fidelity."
            )
        if (
            day_rec.get("plural_saints_in_title")
            and day_rec.get("explicit_common") in SINGULAR_COMMONS
        ):
            editorial_notes.append(
                f"Stamford's Menaion rubric for {d.strftime('%B %d')} explicitly assigns the singular Common (`{day_rec['explicit_common']}`) even though multiple saints are named in the commemoration heading."
            )
        if options.civil_evening and svc_norm in {"vespers", "small-compline", "great-compline"}:
            editorial_notes.append(
                f"Resolved with `--civil-evening` on {day_math.requested_date.isoformat()}, generating the evening office for incoming liturgical day {day_math.liturgical_date.isoformat()}."
            )

        base_commem = f"{d.day}. {day_rec['calendar_title']}"
        men_mov = day_math.menaion_movable_key
        mov = day_math.movable_key
        if men_mov == "sunday_of_forefathers":
            commemoration_title = f"Sunday of the Holy Forefathers; {base_commem}"
        elif men_mov == "sunday_before_christmas":
            commemoration_title = f"Sunday before the Nativity of Our Lord (Holy Fathers); {base_commem}"
        elif men_mov == "sunday_after_christmas":
            commemoration_title = (
                f"Sunday after the Nativity of Our Lord (Sts. Joseph, David, and James); {base_commem}"
            )
        elif mov == "publican_pharisee":
            commemoration_title = f"Sunday of the Publican and Pharisee; {base_commem}"
        else:
            commemoration_title = base_commem

        return StamfordResolvedPlan(
            day_math=day_math,
            short_typicon_case=case_id,
            case_description=case_desc,
            commemoration_title=commemoration_title,
            stamford_symbol=day_rec["stamford_symbol"],
            symbol_glyph=day_rec["symbol_glyph"],
            common_used=common_used if day_rec["stamford_symbol"] == "simple" else day_rec.get("explicit_common"),
            editorial_notes=editorial_notes,
            services=resolved_services,
        )
