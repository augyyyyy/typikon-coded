# -*- coding: utf-8 -*-
"""
Canonical Typed UI Intermediate Representation (ResolvedDayAST / CanonicalDayIR).

DO-07 / G1:
- Moves all liturgical combination rules (HD-04), katavasia appointment gates,
  section ordering/grouping, metadata extraction, and Markdown/HTML block parsing
  into a deterministic, JSON-serializable server-side AST.
- Allows the Cantor Dashboard frontend (`main.js`) to render 100% declaratively via
  `document.createElement` + `textContent` with zero `innerHTML` and zero client
  liturgical rule or Markdown regex scraping.
"""

from __future__ import annotations
from collections.abc import Mapping

import html as html_lib
import re
from datetime import date, datetime
from typing import Any

RESOLVED_DAY_AST_VERSION = "1.0.0"

_VESPERS_LABELS: dict[str, str] = {
    "daily_vespers": "Daily Vespers",
    "great_vespers": "Great Vespers",
    "great_vespers_simple": "Great Vespers",
    "great_vespers_vigil": "Great Vespers (Vigil)",
    "lenten_vespers": "Lenten Vespers",
    "lenten_vespers_presanctified": "Lenten Vespers (Presanctified)",
    "presanctified_vespers": "Presanctified Vespers",
    "vespers_with_vigil": "Great Vespers (Vigil)",
    "paschal_vespers": "Paschal Vespers",
    "kneeling_vespers": "Kneeling Vespers",
    "structure_suppressed": "Vespers (Merged)",
}

_MATINS_LABELS: dict[str, str] = {
    "daily_matins": "Daily Matins",
    "great_matins": "Great Matins",
    "great_matins_simple": "Great Matins",
    "great_matins_vigil": "Great Matins (Vigil)",
    "lenten_matins": "Lenten Matins",
    "lenten_matins_weekday": "Lenten Matins",
    "bridegroom_matins": "Bridegroom Matins",
    "passion_matins": "Passion Matins",
    "tomb_matins": "Tomb Matins",
    "bright_matins": "Bright Matins",
}

_LITURGY_LABELS: dict[str, str] = {
    "liturgy_chrysostom": "St. John Chrysostom",
    "liturgy_basil": "St. Basil the Great",
    "liturgy_presanctified": "Presanctified Liturgy",
    "presanctified_liturgy": "Presanctified Liturgy",
    "presanctified": "Presanctified Liturgy",
    "vesperal_merge_logic": "Vesperal Divine Liturgy",
    "structure_suppressed": "Aliturgical (No Liturgy)",
    "aliturgical": "Aliturgical (No Liturgy)",
}

_HOURS_LABELS: dict[str, str] = {
    "structure_standard": "Standard Hours",
    "structure_lenten": "Lenten Hours",
    "lenten_hours": "Lenten Hours",
    "structure_royal": "Royal Hours",
    "royal_hours": "Royal Hours",
    "structure_paschal": "Paschal Hours",
}

_SERVICE_ORDER: list[str] = [
    "General Info",
    "Vespers",
    "Vesperal Liturgy",
    "Compline",
    "Midnight Office",
    "Matins",
    "First Hour",
    "Third Hour",
    "Sixth Hour",
    "Ninth Hour",
    "Hours",
    "Divine Liturgy",
    "Synodal Footnotes",
]

_VESTMENT_LINE_RE = re.compile(r"^(?:-|\*|\*\*|\s)*Vestment colou?r:\s*(.*?)(?:\r?\n|$)", re.IGNORECASE | re.MULTILINE)
_FASTING_LINE_RE = re.compile(r"^(?:-|\*|\*\*|\s)*Fasting (?:Rule)?:\s*(.*?)(?:\r?\n|$)", re.IGNORECASE | re.MULTILINE)

_GAP_MARKER_RE = re.compile(r"\[(TYPED_CORPUS_GAP|UNRESOLVED_CANONICAL_GAP|UNRESOLVED_REF):\s*([^\]]+)\]")

_SYNODAL_CALLOUT_RE = re.compile(
    r"^>\s*💡\s*\*\*Dolnytsky Note\s*\[\^?(\d+)\]\s*\((.*?)\):\*\*\s*(.*)$",
    re.IGNORECASE,
)
_SYNODAL_FOOTNOTE_ITEM_RE = re.compile(
    r"^\*\*\[\^?(\d+)\]\s*\((.*?)\s*-\s*(.*?)\):\*\*\s*(.+)$",
    re.IGNORECASE,
)
_READINGS_GROUP_RE = re.compile(r'<div class="readings-group">(.*?)</div>', re.IGNORECASE | re.DOTALL)
_READINGS_PAIR_RE = re.compile(
    r'<span class="readings-label">(.*?)</span>\s*<span class="readings-value">(.*?)</span>',
    re.IGNORECASE | re.DOTALL,
)
_VERSE_BLOCK_RE = re.compile(r'^<blockquote class="verse">(.*?)</blockquote>$', re.IGNORECASE)

_INLINE_TOKEN_RE = re.compile(
    r'(<span class="rubric">(?:(?!</span>).)*?</span>)'
    r'|(<span class="sung-text">(?:(?!</span>).)*?</span>)'
    r'|(<span class="actor">(?:(?!</span>).)*?</span>)'
    r'|(<span class="provenance-pill">(?:(?!</span>).)*?</span>)'
    r'|(<span class="canonical-gap-badge">(?:(?!</span>).)*?</span>)'
    r'|(<sup class="citation-sup"(?:\s+title="([^"]*)")?>(?:(?!</sup>).)*?</sup>)'
    r'|(<strong>(?:(?!</strong>).)*?</strong>)'
    r'|(<em>(?:(?!</em>).)*?</em>)'
    r'|(<br\s*/?>)'
    r'|(>>>\s*RUBRIC:\s*.*?\s*<<<)'
    r'|(\[(?:TYPED_CORPUS_GAP|UNRESOLVED_CANONICAL_GAP|UNRESOLVED_REF):[^\]]+\])'
    r'|(\[[^\]]*?(?:Dolnytsky|Ordo|Typikon|Rubric|Note|Rule|§)[^\]]*?\])'
    r'|(\*\*[^*]+?\*\*)'
    r'|(\*[^*\n]+?\*)'
    r'|(✚)',
    re.IGNORECASE | re.DOTALL,
)

_RANK_DESCRIPTIONS: dict[str, str] = {
    "[LORD]": "Class I — Great Feast of the Lord",
    "[MOG]": "Class I — Great Feast of the Theotokos",
    "[VIGIL]": "Class II — Vigil",
    "[POL]": "Class III — Polyeleos",
    "[GT DOX]": "Class IV — Great Doxology",
    "[6 SM]": "Class V — Six-Stichera",
    "[ALLELUIA]": "All-Souls / Lenten Saturday (Alleluia)",
    "[4 A+G]": "Simple (Apostle & Gospel)",
    "[4 TR]": "Simple (with Troparion)",
    "[4 NO]": "Simple (Without Sign — General Menaion Troparion)",
}

_MAJOR_RANK_CODES = frozenset({"[LORD]", "[MOG]", "[VIGIL]", "[POL]", "[GT DOX]"})

_PARADIGM_LABELS: dict[str, str] = {
    "CASE_01": "Case 1 — Sunday with Simple Saint",
    "CASE_02": "Case 2 — Weekday with Simple Saint",
    "CASE_03": "Case 3 — Saturday with Simple Saint",
    "CASE_04": "Case 4 — Sunday with Polyeleos Saint",
    "CASE_05": "Case 5 — Weekday with Polyeleos Saint",
    "CASE_06": "Case 6 — Sunday with Vigil Saint",
    "CASE_07": "Case 7 — Weekday with Vigil Saint",
    "CASE_08": "Case 8 — Sunday in Forefeast/Afterfeast",
    "CASE_09": "Case 9 — Weekday in Forefeast/Afterfeast",
    "CASE_10": "Case 10 — Great Feast of the Lord",
    "CASE_11": "Case 11 — Great Feast of the Theotokos on Sunday",
    "CASE_12": "Case 12 — Great Feast of the Theotokos on Weekday",
    "CASE_13": "Case 13 — Sunday after Feast with Simple Saint",
    "CASE_14": "Case 14 — Weekday after Feast with Simple Saint",
    "CASE_15": "Case 15 — Sunday after Feast with Polyeleos Saint",
    "CASE_16": "Case 16 — Weekday after Feast with Polyeleos Saint",
    "CASE_17": "Case 17 — Sunday after Feast with Vigil Saint",
    "CASE_18": "Case 18 — Weekday after Feast with Vigil Saint",
    "CASE_19": "Case 19 — Sunday of Apodosis",
    "CASE_20": "Case 20 — Weekday of Apodosis",
    "CASE_21": "Case 21 — Sunday of Forefathers/Ancestors",
    "CASE_22": "Case 22 — Saturday of Forefathers/Ancestors",
    "SPECIAL_VIGIL_OVERRIDE": "Case 7 — Special Vigil Override (Dolnytsky §3.10.2)",
    "sunday_publican_pharisee": "Format 23 — Sunday of the Publican and the Pharisee",
    "sunday_prodigal_son": "Format 23 — Sunday of the Prodigal Son",
    "saturday_meatfare": "Format 22 — Saturday of Souls (Meatfare)",
    "sunday_meatfare": "Format 23 — Sunday of Meatfare (Last Judgment)",
    "cheesefare_week_general": "Format 2 — Cheesefare Week",
    "sunday_cheesefare": "Format 23 — Sunday of Cheesefare (Forgiveness)",
    "great_lent_clean_week": "Format 21 — Clean Week",
    "lent_general_weekday": "Format 21 — Lenten Weekday",
    "lent_wednesday_friday_presanctified": "Format 21 — Lenten Presanctified Day",
    "saturday_lent_1": "Format 22 — Saturday of St. Theodore the Recruit",
    "sunday_lent_1": "Format 23 — Sunday of Orthodoxy",
    "saturday_lent_2_3_4": "Format 22 — Saturday of the Great Fast",
    "sunday_lent_2": "Format 23 — 2nd Sunday of the Great Fast",
    "sunday_2_of_lent": "Format 23 — 2nd Sunday of the Great Fast",
    "sunday_lent_3": "Format 23 — Sunday of the Veneration of the Cross",
    "sunday_lent_4": "Format 23 — 4th Sunday of the Great Fast",
    "sunday_4_of_lent": "Format 23 — 4th Sunday of the Great Fast",
    "thursday_great_canon": "Format 21 — Thursday of the Great Canon",
    "saturday_akathist": "Format 22 — Saturday of the Akathist",
    "sunday_lent_5": "Format 23 — 5th Sunday of the Great Fast",
    "sunday_5_of_lent": "Format 23 — 5th Sunday of the Great Fast",
    "saturday_lazarus": "Format 22 — Saturday of Lazarus",
    "sunday_palm": "Format 11 — Palm Sunday",
    "holy_monday_tuesday_wednesday": "Format 21 — Holy Monday, Tuesday, Wednesday",
    "holy_thursday": "Format 12 — Great and Holy Thursday",
    "holy_friday": "Format 21 — Great and Holy Friday",
    "holy_saturday": "Format 22 — Great and Holy Saturday",
    "pascha": "Format 25 — The Resurrection of Our Lord (Pascha)",
    "bright_week": "Format 24 — Bright Week",
    "sunday_thomas": "Format 25 — Sunday of St. Thomas",
    "sunday_myrrhbearers": "Format 25 — Sunday of the Myrrh-bearing Women",
    "sunday_paralytic": "Format 25 — Sunday of the Paralytic",
    "sunday_samaritan": "Format 25 — Sunday of the Samaritan Woman",
    "sunday_blind_man": "Format 25 — Sunday of the Blind Man",
    "pentecostarion_general_weekday": "Format 24 — Pentecostarion Weekday",
    "pentecostarion_polyeleos_weekday": "Format 26 — Pentecostarion Polyeleos Weekday",
    "pentecostarion_vigil_weekday": "Format 26 — Pentecostarion Vigil Weekday",
    "mid_pentecost": "Format 12 — Mid-Pentecost",
    "apodosis_pascha": "Format 24 — Apodosis of Pascha (Resurrection)",
    "ascension": "Format 12 — Ascension of Our Lord",
    "sunday_fathers_1st_council": "Format 25 — Sunday of the Holy Fathers of the 1st Council",
    "saturday_soul_pentecost": "Format 17 — Saturday of Souls (Pentecost)",
    "pentecost": "Format 11 — Pentecost (Sunday of the Holy Trinity)",
    "monday_holy_spirit": "Format 12 — Monday of the Holy Spirit",
    "sunday_all_saints": "Format 1 — Sunday of All Saints",
    "feast_of_eucharist": "Format 12 — Feast of the Most Holy Eucharist (Corpus Christi)",
    "sunday_octave_eucharist": "Format 25 — Sunday in the Octave of the Most Holy Eucharist",
    "co_suffering_theotokos": "Format 14 — Friday of the Co-suffering of the Most Holy Theotokos",
}


def _format_service_key(key: str) -> str:
    if not key:
        return "Standard"
    cleaned = re.sub(r"^(structure_|liturgy_|vespers_|matins_)", "", str(key))
    cleaned = cleaned.replace("_", " ").strip()
    return " ".join(w[:1].upper() + w[1:] for w in cleaned.split()) if cleaned else "Standard"


def _generic_service_name(title: str) -> str:
    t = str(title or "").upper()
    if "FOOTNOTE" in t or "SYNODAL" in t or "NOTES" in t:
        return "Synodal Footnotes"
    if "VESPERAL LITURGY" in t:
        return "Vesperal Liturgy"
    if "VESPERS" in t or "VESPERAL" in t:
        return "Vespers"
    if "COMPLINE" in t:
        return "Compline"
    if "MIDNIGHT" in t:
        return "Midnight Office"
    if "MATINS" in t:
        return "Matins"
    if "FIRST HOUR" in t:
        return "First Hour"
    if "THIRD HOUR" in t:
        return "Third Hour"
    if "SIXTH HOUR" in t:
        return "Sixth Hour"
    if "NINTH HOUR" in t:
        return "Ninth Hour"
    if "HOURS" in t:
        return "Hours"
    if "LITURGY" in t:
        return "Divine Liturgy"
    return str(title or "General Info")


def _service_order_weight(title: str) -> int:
    generic = _generic_service_name(title)
    try:
        return _SERVICE_ORDER.index(generic)
    except ValueError:
        return 99


def _slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", str(title or "section").lower()).strip("_")
    return slug or "section"


def _strip_tags(text: str) -> str:
    return html_lib.unescape(re.sub(r"<[^>]+>", "", str(text or ""))).strip()


def _booklet_card_key(title: str) -> str:
    upper = str(title or "").upper()
    if upper.startswith("LITURGY") or "DIVINE LITURGY" in upper:
        return "Divine Liturgy"
    if "VESPERS" in upper or "VESPERAL" in upper:
        return "Vespers"
    if "COMPLINE" in upper:
        return "Compline"
    if "MIDNIGHT" in upper:
        return "Midnight Office"
    if "MATINS" in upper:
        return "Matins"
    if "HOUR" in upper:
        return "Hours"
    if "LITURGY" in upper:
        return "Divine Liturgy"
    return "General Info"


def parse_inline_spans(text: str) -> list[dict[str, Any]]:
    """Convert inline Markdown / liturgical span tags into typed AST span runs."""
    if not text:
        return []
    spans: list[dict[str, Any]] = []
    pos = 0
    for m in _INLINE_TOKEN_RE.finditer(text):
        if m.start() > pos:
            plain = html_lib.unescape(text[pos : m.start()])
            if plain:
                spans.append({"type": "text", "text": plain})
        (
            g_rubric,
            g_sung,
            g_actor,
            g_prov,
            g_gap_span,
            g_sup_full,
            g_sup_title,
            g_html_strong,
            g_html_em,
            g_br,
            g_inline_rubric,
            g_gap,
            g_cit,
            g_bold,
            g_italic,
            g_cross,
        ) = m.groups()
        if g_rubric is not None:
            inner = re.sub(r'^<span class="rubric">|</span>$', "", g_rubric, flags=re.IGNORECASE)
            spans.append({"type": "rubric", "text": _strip_tags(inner), "spans": parse_inline_spans(inner)})
        elif g_sung is not None:
            inner = re.sub(r'^<span class="sung-text">|</span>$', "", g_sung, flags=re.IGNORECASE)
            spans.append({"type": "sung_text", "text": _strip_tags(inner)})
        elif g_actor is not None:
            inner = re.sub(r'^<span class="actor">|</span>$', "", g_actor, flags=re.IGNORECASE)
            spans.append({"type": "actor", "text": _strip_tags(inner)})
        elif g_prov is not None:
            inner = re.sub(r'^<span class="provenance-pill">|</span>$', "", g_prov, flags=re.IGNORECASE)
            spans.append({"type": "provenance_pill", "text": _strip_tags(inner)})
        elif g_gap_span is not None:
            inner = _strip_tags(re.sub(r'^<span class="canonical-gap-badge">|</span>$', "", g_gap_span, flags=re.IGNORECASE))
            gm = _GAP_MARKER_RE.search(inner)
            kind = gm.group(1) if gm else "TYPED_CORPUS_GAP"
            key = gm.group(2).strip() if gm else inner
            spans.append({"type": "corpus_gap", "kind": kind, "key": key, "text": inner})
        elif g_sup_full is not None:
            sup_inner = re.sub(r'^<sup\b[^>]*>|</sup>$', "", g_sup_full, flags=re.IGNORECASE)
            spans.append({
                "type": "citation",
                "text": _strip_tags(sup_inner),
                "title": html_lib.unescape(g_sup_title) if g_sup_title else f"Source Authority: {_strip_tags(sup_inner)}",
            })
        elif g_html_strong is not None:
            inner = re.sub(r"^<strong>|</strong>$", "", g_html_strong, flags=re.IGNORECASE)
            spans.append({"type": "strong", "text": _strip_tags(inner)})
        elif g_html_em is not None:
            inner = re.sub(r"^<em>|</em>$", "", g_html_em, flags=re.IGNORECASE)
            spans.append({"type": "em", "text": _strip_tags(inner)})
        elif g_br is not None:
            spans.append({"type": "br"})
        elif g_inline_rubric is not None:
            inner = re.sub(r"^>>>\s*RUBRIC:\s*|\s*<<<$", "", g_inline_rubric, flags=re.IGNORECASE)
            spans.append({"type": "rubric", "text": inner.strip()})
        elif g_gap is not None:
            gm = _GAP_MARKER_RE.match(g_gap)
            kind = gm.group(1) if gm else "TYPED_CORPUS_GAP"
            key = gm.group(2).strip() if gm else g_gap
            spans.append({"type": "corpus_gap", "kind": kind, "key": key, "text": g_gap})
        elif g_cit is not None:
            spans.append({"type": "citation", "text": g_cit[1:-1]})
        elif g_bold is not None:
            spans.append({"type": "strong", "text": html_lib.unescape(g_bold[2:-2])})
        elif g_italic is not None:
            spans.append({"type": "em", "text": html_lib.unescape(g_italic[1:-1])})
        elif g_cross is not None:
            spans.append({"type": "cross_icon", "text": "✚"})
        pos = m.end()
    if pos < len(text):
        tail = html_lib.unescape(text[pos:])
        if tail:
            spans.append({"type": "text", "text": tail})
    return spans


def parse_markdown_to_blocks(md_text: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Parse liturgical Markdown + approved semantic tags into typed block AST nodes.
    Returns (blocks, synodal_footnotes_extracted).
    """
    if not md_text:
        return [], []

    blocks: list[dict[str, Any]] = []
    footnotes: list[dict[str, Any]] = []
    lines = str(md_text).replace("\r\n", "\n").split("\n")
    i = 0
    n = len(lines)

    while i < n:
        raw_line = lines[i]
        stripped = raw_line.strip()

        if not stripped:
            i += 1
            continue

        # Horizontal rule
        if stripped in ("---", "***", "___"):
            blocks.append({"type": "hr"})
            i += 1
            continue

        # Readings group block (possibly multi-line)
        if '<div class="readings-group">' in stripped.lower():
            chunk_lines = [stripped]
            while "</div>" not in chunk_lines[-1].lower() and i + 1 < n:
                i += 1
                chunk_lines.append(lines[i].strip())
            joined = " ".join(chunk_lines)
            rg_m = _READINGS_GROUP_RE.search(joined)
            inner_html = rg_m.group(1) if rg_m else joined
            items = [
                {"label": _strip_tags(lbl), "value": _strip_tags(val)}
                for lbl, val in _READINGS_PAIR_RE.findall(inner_html)
            ]
            if items:
                blocks.append({"type": "readings_group", "items": items})
            else:
                blocks.append({"type": "paragraph", "spans": parse_inline_spans(_strip_tags(inner_html))})
            i += 1
            continue

        # Verse blockquote
        vm = _VERSE_BLOCK_RE.match(stripped)
        if vm:
            blocks.append({"type": "verse", "spans": parse_inline_spans(vm.group(1).strip())})
            i += 1
            continue

        # GitHub-style [!NOTE] alert
        if re.match(r"^>\s*\[!NOTE\]\s*$", stripped, re.IGNORECASE):
            body_lines: list[str] = []
            i += 1
            while i < n and lines[i].strip().startswith(">"):
                body_lines.append(re.sub(r"^>\s*", "", lines[i].strip()))
                i += 1
            body_text = " ".join(body_lines).strip()
            body_text = re.sub(r"^\*\*Rubric\*\*:\s*", "", body_text, flags=re.IGNORECASE)
            blocks.append({
                "type": "alert",
                "title": "Note",
                "label": "Rubric",
                "spans": parse_inline_spans(body_text),
            })
            continue

        # Dolnytsky Synodal Callout
        scm = _SYNODAL_CALLOUT_RE.match(stripped)
        if scm:
            num, cat, first_body = scm.group(1), scm.group(2).strip(), scm.group(3).strip()
            body_parts = [first_body] if first_body else []
            i += 1
            while i < n and lines[i].strip().startswith(">"):
                next_ln = lines[i].strip()
                if _SYNODAL_CALLOUT_RE.match(next_ln):
                    break
                body_parts.append(re.sub(r"^>\s*", "", next_ln))
                i += 1
            badge_class = "badge-parish-custom" if "parish" in cat.lower() else "badge-synodal-alt"
            body_full = " ".join(body_parts).strip()
            blocks.append({
                "type": "synodal_callout",
                "number": num,
                "category": cat,
                "badge_class": badge_class,
                "spans": parse_inline_spans(body_full),
                "text": body_full,
            })
            continue

        # End-of-Digest Synodal Footnote list item
        sfm = _SYNODAL_FOOTNOTE_ITEM_RE.match(stripped)
        if sfm:
            num, cat, part, text_val = (
                sfm.group(1),
                sfm.group(2).strip(),
                sfm.group(3).strip(),
                sfm.group(4).strip(),
            )
            badge_class = "badge-parish-custom" if "parish" in cat.lower() else "badge-synodal-alt"
            item = {
                "type": "synodal_footnote_item",
                "number": num,
                "category": cat,
                "badge_class": badge_class,
                "part": part,
                "spans": parse_inline_spans(text_val),
                "text": text_val,
            }
            blocks.append(item)
            footnotes.append({
                "number": num,
                "category": cat,
                "badge_class": badge_class,
                "part": part,
                "text": text_val,
            })
            i += 1
            continue

        # Headings (#, ##, ###)
        hm = re.match(r"^(#{1,3})\s+(.*)$", stripped)
        if hm:
            blocks.append({
                "type": "heading",
                "level": len(hm.group(1)),
                "text": hm.group(2).strip(),
                "spans": parse_inline_spans(hm.group(2).strip()),
            })
            i += 1
            continue

        # Markdown Table
        if stripped.startswith("|") and stripped.endswith("|"):
            headers: list[list[dict[str, Any]]] = []
            rows: list[list[list[dict[str, Any]]]] = []
            while i < n and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                tline = lines[i].strip()
                if re.match(r"^\|[\s\-:|]+\|$", tline):
                    i += 1
                    continue
                cells = [c.strip() for c in tline.split("|")[1:-1]]
                parsed_cells = [parse_inline_spans(c) for c in cells]
                if not headers:
                    headers = parsed_cells
                else:
                    rows.append(parsed_cells)
                i += 1
            blocks.append({"type": "table", "headers": headers, "rows": rows})
            continue

        # Unordered List
        if stripped.startswith("- ") or stripped.startswith("* "):
            list_items: list[list[dict[str, Any]]] = []
            while i < n and (lines[i].strip().startswith("- ") or lines[i].strip().startswith("* ")):
                item_txt = lines[i].strip()[2:].strip()
                list_items.append(parse_inline_spans(item_txt))
                i += 1
            blocks.append({"type": "list", "items": list_items})
            continue

        # Plain blockquote
        if stripped.startswith("> "):
            bq_lines: list[str] = []
            while i < n and lines[i].strip().startswith("> "):
                if _SYNODAL_CALLOUT_RE.match(lines[i].strip()):
                    break
                bq_lines.append(lines[i].strip()[2:].strip())
                i += 1
            blocks.append({"type": "blockquote", "spans": parse_inline_spans(" ".join(bq_lines))})
            continue

        # Pure standalone corpus gap marker
        gm_full = _GAP_MARKER_RE.fullmatch(stripped)
        if gm_full:
            blocks.append({
                "type": "corpus_gap",
                "kind": gm_full.group(1),
                "key": gm_full.group(2).strip(),
                "badge": stripped,
                "text": stripped,
            })
            i += 1
            continue

        # Pure standalone rubric line (must be a single span, not multiple spans on one line)
        if re.fullmatch(r'<span class="rubric">(?:(?!</span>).)*</span>', stripped, re.IGNORECASE):
            inner = re.sub(r'^<span class="rubric">|</span>$', "", stripped, flags=re.IGNORECASE)
            blocks.append({"type": "rubric", "text": _strip_tags(inner), "spans": parse_inline_spans(inner)})
            i += 1
            continue

        # Pure standalone sung-text line
        if re.fullmatch(r'<span class="sung-text">(?:(?!</span>).)*</span>', stripped, re.IGNORECASE):
            inner = re.sub(r'^<span class="sung-text">|</span>$', "", stripped, flags=re.IGNORECASE)
            blocks.append({"type": "sung_text", "text": _strip_tags(inner)})
            i += 1
            continue

        # Booklet semantic HTML titles (<div class="title-large"> / <div class="title-medium">)
        tl_m = re.fullmatch(r'<div class="title-large">(.*?)</div>', stripped, re.IGNORECASE)
        if tl_m:
            inner = tl_m.group(1).strip()
            blocks.append({"type": "title_large", "text": _strip_tags(inner), "spans": parse_inline_spans(inner)})
            i += 1
            continue

        tm_m = re.fullmatch(r'<div class="title-medium">(.*?)</div>', stripped, re.IGNORECASE)
        if tm_m:
            inner = tm_m.group(1).strip()
            blocks.append({"type": "title_medium", "text": _strip_tags(inner), "spans": parse_inline_spans(inner)})
            i += 1
            continue

        if stripped.startswith("==") and stripped.endswith("==") and len(stripped) > 4:
            inner = stripped[2:-2].strip()
            blocks.append({"type": "title_medium", "text": inner, "spans": parse_inline_spans(inner)})
            i += 1
            continue

        if stripped.startswith(">>>") and stripped.endswith("<<<"):
            inner = re.sub(r"^>>>\s*RUBRIC:\s*|\s*<<<$", "", stripped, flags=re.IGNORECASE).strip()
            blocks.append({"type": "rubric", "text": inner, "spans": parse_inline_spans(inner)})
            i += 1
            continue

        # Booklet <p ...>...</p> blocks (single or multi-line)
        p_open_m = re.match(r'^<p(?:\s+class="([^"]*)")?\s*>(.*)$', stripped, re.IGNORECASE)
        if p_open_m:
            p_class = (p_open_m.group(1) or "").strip()
            p_chunks = [p_open_m.group(2)]
            while "</p>" not in p_chunks[-1].lower() and i + 1 < n:
                i += 1
                p_chunks.append(lines[i].strip())
            joined_p = "\n".join(p_chunks)
            inner_p = re.sub(r"</p>\s*$", "", joined_p, flags=re.IGNORECASE).strip()
            if "rubric" in p_class.lower():
                blk: dict[str, Any] = {
                    "type": "rubric",
                    "text": _strip_tags(inner_p),
                    "spans": parse_inline_spans(inner_p),
                }
                if "cantorial-directive" in p_class.lower():
                    blk["variant"] = "cantorial-directive"
                blocks.append(blk)
            else:
                blocks.append({"type": "paragraph", "spans": parse_inline_spans(inner_p)})
            i += 1
            continue

        # Plain-text actor prefix line (e.g., [PRIEST]: ...)
        actor_m = re.match(r"^\[([A-Z0-9_ -]+)\]:\s*(.*)$", stripped, re.IGNORECASE)
        if actor_m:
            actor_name = actor_m.group(1).strip()
            rest_txt = actor_m.group(2).strip()
            p_spans: list[dict[str, Any]] = [{"type": "actor", "text": actor_name}]
            if rest_txt:
                p_spans.append({"type": "text", "text": " "})
                p_spans.extend(parse_inline_spans(rest_txt))
            blocks.append({"type": "paragraph", "spans": p_spans})
            i += 1
            continue

        # Standard paragraph
        blocks.append({"type": "paragraph", "spans": parse_inline_spans(stripped)})
        i += 1

    return blocks, footnotes


def _resolve_service_combination(engine: Any, context: dict[str, Any], rubrics: dict[str, Any]) -> dict[str, Any]:
    """
    HD-04: Server-side service combination label.
    Ordinary Sundays & Polyeleos weekdays emit 'Great Vespers + Great Matins (Separate) + <Liturgy>'.
    'All-Night Vigil (<Liturgy>)' is emitted strictly when vigil_profile=True or rubrics appoint an All-Night Vigil.
    """
    variables = (rubrics or {}).get("variables") or {}
    overrides = (rubrics or {}).get("overrides") or {}

    v_type = str(overrides.get("vespers_type") or variables.get("vespers_type") or "daily_vespers")
    m_type = str(overrides.get("matins_type") or variables.get("matins_type") or "daily_matins")
    l_type = str(overrides.get("liturgy_type") or variables.get("liturgy_type") or "liturgy_chrysostom")
    h_type = str(overrides.get("hours_type") or variables.get("hours_type") or "structure_standard")

    v_label = _VESPERS_LABELS.get(v_type, _format_service_key(v_type))
    m_label = _MATINS_LABELS.get(m_type, _format_service_key(m_type))
    l_label = _LITURGY_LABELS.get(l_type, _format_service_key(l_type))
    h_label = _HOURS_LABELS.get(h_type, _format_service_key(h_type))

    parish_profile = getattr(engine, "parish_profile", None) or {}
    vigil_profile = bool(
        (isinstance(parish_profile, Mapping) and (parish_profile.get("vigil_profile") or parish_profile.get("all_night_vigil")))
        or context.get("vigil_profile")
        or variables.get("vigil_profile")
        or overrides.get("vigil_profile")
    )
    rank_code = str(
        context.get("rank_code")
        or context.get("dolnytsky_rank_code")
        or context.get("fixed_rank_code")
        or ""
    )
    dolnytsky_rank = str(context.get("dolnytsky_rank") or "").upper()
    feast_level = str(context.get("feast_level") or "").lower()
    period = str(context.get("period") or "").lower()
    is_non_feast_period = (
        bool(context.get("is_afterfeast") or context.get("is_forefeast"))
        or period in ("forefeast", "afterfeast", "apodosis")
    )
    is_vigil_rank_feast = (
        rank_code in ("[LORD]", "[MOG]", "[VIGIL]")
        or dolnytsky_rank in ("LORD", "THEOTOKOS", "VIGIL")
        or (feast_level in ("lord", "theotokos") and not is_non_feast_period)
    )
    p_off = context.get("pascha_offset")
    month = int(context.get("month") or 0)
    day_num = int(context.get("day") or 0)
    day_of_week = context.get("day_of_week")
    c_type = str(overrides.get("compline_type") or variables.get("compline_type") or "")

    # Anchor 03 (Palm Sunday, Part4 L1104-1108) & Anchor 04 (Pentecost, Part2 L502 / Part4 L2066):
    # Both are Great Feasts of the Lord with All-Night Vigil.
    is_palm_or_pentecost = p_off in (-7, 49)
    # Anchor 07 (Annunciation on Lenten Tue-Fri, Part3 §3.7.3 L3286-3346):
    # All-Night Vigil begins with Great Compline (not Small+Great Vespers).
    is_lenten_tue_fri_annunciation = (
        (month, day_num) == (3, 25)
        and p_off is not None
        and -48 <= int(p_off) <= -7
        and day_of_week in (2, 3, 4, 5)
    )

    if is_lenten_tue_fri_annunciation:
        c_type = "great_compline_vigil"
        v_type = "great_compline_vigil"
        v_label = "Great Compline (All-Night Vigil)"
    elif c_type == "great_compline_vigil":
        v_label = "Great Compline (All-Night Vigil)"
    elif p_off == 0:
        v_label = "Paschal Vespers (Sun Eve / Bright Mon)"
    elif p_off == 49:
        v_type = "great_vespers_vigil"
        v_label = "All-Night Vigil (Sat Eve) + Kneeling Vespers (Sun Eve)"

    has_vigil_template = (
        v_type in ("great_vespers_vigil", "vespers_with_vigil", "great_compline_vigil")
        or m_type == "great_matins_vigil"
        or c_type == "great_compline_vigil"
    )
    rubric_appoints_vigil = (
        bool(variables.get("is_all_night_vigil") or overrides.get("is_all_night_vigil"))
        or is_palm_or_pentecost
        or is_lenten_tue_fri_annunciation
        or (has_vigil_template and is_vigil_rank_feast)
    )
    is_all_night_vigil = bool(vigil_profile or rubric_appoints_vigil)

    if is_all_night_vigil:
        if c_type == "great_compline_vigil":
            label = f"All-Night Vigil with Great Compline ({l_label})"
        elif p_off == 49:
            label = f"All-Night Vigil ({l_label}) + Kneeling Vespers (Sun Eve)"
        elif p_off == -7:
            label = f"All-Night Vigil without Litiya ({l_label})"
        else:
            label = f"All-Night Vigil ({l_label})"
    elif (
        v_type in ("great_vespers", "great_vespers_simple", "great_vespers_vigil", "vespers_with_vigil")
        and m_type in ("great_matins", "great_matins_simple", "great_matins_vigil")
    ):
        label = f"Great Vespers + Great Matins (Separate) + {l_label}"
    else:
        label = f"{v_label} + {m_label} + {l_label}"

    return {
        "label": label,
        "is_all_night_vigil": is_all_night_vigil,
        "vespers_type": v_type,
        "matins_type": m_type,
        "liturgy_type": l_type,
        "hours_type": h_type,
        "vespers_label": v_label,
        "matins_label": m_label,
        "liturgy_label": l_label,
        "hours_label": h_label,
    }


def _resolve_katavasia_policy(context: dict[str, Any], katavasia: Any) -> dict[str, Any]:
    """Server-side Seasonal Katavasia policy & display badge metadata."""
    is_sunday = context.get("day_of_week") == 0
    rank_code = str(
        context.get("rank_code")
        or context.get("dolnytsky_rank_code")
        or context.get("fixed_rank_code")
        or ""
    )
    is_major_rank = rank_code in ("[LORD]", "[MOG]", "[VIGIL]", "[POL]")
    is_afterfeast_or_feast = bool(
        context.get("is_afterfeast")
        or context.get("is_fore_or_afterfeast")
        or context.get("period") in ("afterfeast", "feast")
    )
    appointed = bool((is_sunday or is_major_rank or is_afterfeast_or_feast) and katavasia)

    incipit = ""
    kat_id = ""
    tone = None
    season_label = "Appointed Seasonal Katavasia"
    citation = "Dolnytsky Typikon Part I §11 & Parts IV–V"

    if isinstance(katavasia, str):
        incipit = katavasia
        kat_id = katavasia.lower()
    elif isinstance(katavasia, Mapping):
        kat_id = str(katavasia.get("id") or katavasia.get("katavasia_id") or "").lower()
        if kat_id == "irmos_last_canon":
            # Dolnytsky Part II §2.14 (L681-682) & Rubrics/daily_matins.md (L69-70):
            # Do NOT conflate seasonal feast katavasia incipit with the saint's last-canon irmos.
            incipit = str(katavasia.get("text") or "Irmos of the last canon (Saint's canon)")
            raw_tone = None
        else:
            incipit = str(katavasia.get("seasonal_text") or katavasia.get("text") or katavasia.get("content") or "")
            raw_tone = katavasia.get("seasonal_tone")
            if raw_tone is None:
                raw_tone = katavasia.get("tone")
        if raw_tone not in (None, 0, ""):
            tone = raw_tone
        if katavasia.get("season_label"):
            season_label = str(katavasia["season_label"])
        if katavasia.get("citation"):
            citation = str(katavasia["citation"])

    is_afterfeast_last_canon = kat_id == "irmos_last_canon"
    tone_str = f" (Tone {tone})" if tone not in (None, 0, "") else ""
    display_label = f'"{incipit}"{tone_str}' if incipit else ("Seasonal Katavasia" if appointed else "None")
    afterfeast_note = (
        "\nNote: Simple weekday in Afterfeast — Irmos of the last canon sung after Odes 3, 6, 8, and 9."
        if is_afterfeast_last_canon
        else ""
    )
    tooltip = f"{citation}:\nSeason: {season_label}\nIncipit: {display_label}{afterfeast_note}"

    return {
        "appointed": appointed,
        "katavasia_id": kat_id,
        "incipit": incipit,
        "tone": tone,
        "season_label": season_label,
        "citation": citation,
        "is_afterfeast_last_canon": is_afterfeast_last_canon,
        "display_label": display_label,
        "tooltip": tooltip,
    }


def _extract_section_metadata(section_text: str) -> tuple[str, str | None, str | None]:
    clean = section_text or ""
    vestment = None
    fasting = None

    vm = _VESTMENT_LINE_RE.search(clean)
    if vm:
        vestment = vm.group(1).strip()
        clean = _VESTMENT_LINE_RE.sub("", clean, count=1).strip()

    fm = _FASTING_LINE_RE.search(clean)
    if fm:
        fasting = fm.group(1).strip()
        clean = _FASTING_LINE_RE.sub("", clean, count=1).strip()

    return clean, vestment, fasting


def _parse_digest_sections(digest_text: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str | None, str | None]:
    """Split digest Markdown into ordered typed sections with extracted metadata."""
    if not digest_text:
        return [], [], None, None

    raw_sections: list[tuple[str, list[str]]] = []
    current_title = "General Info"
    current_lines: list[str] = []

    for line in str(digest_text).replace("\r\n", "\n").split("\n"):
        m = re.match(r"^##\s*(.*?)$", line)
        if m:
            if any(ln.strip() for ln in current_lines):
                raw_sections.append((current_title, current_lines))
            current_title = m.group(1).strip()
            current_lines = []
        else:
            current_lines.append(line)

    if any(ln.strip() for ln in current_lines):
        raw_sections.append((current_title, current_lines))

    sections: list[dict[str, Any]] = []
    all_footnotes: list[dict[str, Any]] = []
    first_vestment: str | None = None
    first_fasting: str | None = None

    for title, lines in raw_sections:
        while lines and not lines[0].strip():
            lines.pop(0)
        while lines and not lines[-1].strip():
            lines.pop()
        if not lines:
            continue

        body = "\n".join(lines)
        clean_body, vest_line, fast_line = _extract_section_metadata(body)
        if vest_line and first_vestment is None:
            first_vestment = vest_line
        if fast_line and first_fasting is None:
            first_fasting = fast_line

        blocks, fn_items = parse_markdown_to_blocks(clean_body)
        all_footnotes.extend(fn_items)

        generic_name = _generic_service_name(title)
        sections.append({
            "id": _slugify(title),
            "generic_name": generic_name,
            "order_weight": _service_order_weight(title),
            "title": title,
            "vestment": vest_line,
            "fasting": fast_line,
            "raw_text": clean_body,
            "blocks": blocks,
        })

    sections.sort(key=lambda s: s["order_weight"])
    return sections, all_footnotes, first_vestment, first_fasting


def _humanize_interlude_component(comp: Mapping[str, Any]) -> str:
    note = str(comp.get("note") or "").strip()
    if note:
        return note
    raw_id = str(comp.get("id") or "").strip()
    if not raw_id:
        return ""
    return " ".join(w.capitalize() for w in raw_id.replace("_", " ").split())


def _extract_ode_interludes(engine: Any, context: dict[str, Any], digest_text: str) -> dict[str, str]:
    # Great Friday (pascha_offset == -2): 3-ode canon (Odes 5, 8, 9 only) — Dolnytsky Part IV §4.2.5 (L1320)
    if context.get("pascha_offset") == -2:
        return {
            "ode_3": "Not applicable — Great Friday 3-ode canon (Odes 5, 8, 9 only)",
            "ode_5": "Kontakion and Ikos of Great and Holy Friday (after Ode V)",
            "ode_6": "Not applicable — Great Friday 3-ode canon (Odes 5, 8, 9 only)",
        }

    ode_3_line = ""
    ode_6_line = ""
    for line in str(digest_text or "").splitlines():
        s = line.strip()
        if not ode_3_line and "**After Ode III:**" in s:
            ode_3_line = s.replace("**After Ode III:**", "").strip()
        elif not ode_6_line and "**After Ode VI:**" in s:
            ode_6_line = s.replace("**After Ode VI:**", "").strip()

    if not ode_3_line and hasattr(engine, "resolve_canon_interludes"):
        r3 = engine.resolve_canon_interludes(3, context)
        if isinstance(r3, Mapping) and r3.get("components"):
            ode_3_line = "; ".join(
                _humanize_interlude_component(c) for c in r3["components"] if c
            )
    if not ode_6_line and hasattr(engine, "resolve_canon_interludes"):
        r6 = engine.resolve_canon_interludes(6, context)
        if isinstance(r6, Mapping) and r6.get("components"):
            ode_6_line = "; ".join(
                _humanize_interlude_component(c) for c in r6["components"] if c
            )

    return {"ode_3": ode_3_line, "ode_6": ode_6_line}


def _collect_slot_provenance_summary(digest_text: str, booklet_text: str | None) -> dict[str, Any]:
    keys: list[str] = []
    seen: set[str] = set()
    for blob in (digest_text or "", booklet_text or ""):
        for m in _GAP_MARKER_RE.finditer(blob):
            marker = m.group(0)
            if marker not in seen:
                seen.add(marker)
                keys.append(marker)
    return {
        "typed_corpus_gap_count": len(keys),
        "typed_corpus_gap_keys": keys,
    }


def _parse_booklet_sections(booklet_text: str | None) -> list[dict[str, Any]]:
    """Parse booklet text into structured service sections of typed blocks."""
    if not booklet_text:
        return []
    raw_sections: list[tuple[str, list[str]]] = []
    current_title = "Booklet Header"
    current_lines: list[str] = []
    for line in str(booklet_text).replace("\r\n", "\n").split("\n"):
        m = re.match(r"^---\s*(.+?)\s*---$", line.strip())
        if m:
            if any(ln.strip() for ln in current_lines):
                raw_sections.append((current_title, current_lines))
            current_title = m.group(1).strip()
            current_lines = []
        else:
            current_lines.append(line)
    if any(ln.strip() for ln in current_lines):
        raw_sections.append((current_title, current_lines))

    parsed: list[dict[str, Any]] = []
    for title, lines in raw_sections:
        raw_body = "\n".join(lines).strip()
        blocks, _ = parse_markdown_to_blocks(raw_body)
        parsed.append({
            "id": _slugify(title),
            "title": title,
            "service_card_key": _booklet_card_key(title),
            "raw_text": raw_body,
            "blocks": blocks,
        })
    return parsed


def _resolve_rank_badge(context: dict[str, Any]) -> dict[str, Any]:
    raw_code = str(
        context.get("rank_code")
        or context.get("dolnytsky_rank_code")
        or context.get("fixed_rank_code")
        or ""
    ).strip()
    if not raw_code:
        return {
            "code": "N/A",
            "description": "",
            "is_major": False,
            "css_class": "rank-minor",
            "tooltip": "",
        }
    desc = _RANK_DESCRIPTIONS.get(raw_code, "")
    is_major = raw_code in _MAJOR_RANK_CODES
    return {
        "code": raw_code,
        "description": desc,
        "is_major": is_major,
        "css_class": "rank-major" if is_major else "rank-minor",
        "tooltip": f"Dolnytsky Typik Part III: {desc}" if desc else "",
    }


def _resolve_paradigm_label(context: dict[str, Any]) -> str:
    if context.get("paradigm_title"):
        return str(context["paradigm_title"])
    pid = context.get("paradigm_id")
    if not pid:
        return "Unknown Case"
    pid_str = str(pid)
    if pid_str in _PARADIGM_LABELS:
        return _PARADIGM_LABELS[pid_str]
    return " ".join(w[:1].upper() + w[1:] for w in pid_str.replace("_", " ").split())


def build_resolved_day_ast(
    engine: Any,
    context: dict[str, Any],
    rubrics: dict[str, Any],
    digest: str,
    booklet: str | None = None,
    fasting: dict[str, Any] | None = None,
    vestment: dict[str, Any] | None = None,
    katavasia: Any = None,
) -> dict[str, Any]:
    """Build the frozen v1.0.0 ResolvedDayAST payload for UI & API consumers."""
    raw_date = context.get("date")
    if isinstance(raw_date, (date, datetime)):
        date_str = raw_date.isoformat()[:10]
    else:
        date_str = str(raw_date or "")

    sections, synodal_footnotes, digest_vestment, digest_fasting = _parse_digest_sections(digest)

    vestment_line = digest_vestment or ""
    if not vestment_line and isinstance(vestment, Mapping):
        v_color = vestment.get("color") or vestment.get("name") or ""
        v_reason = vestment.get("reason") or vestment.get("note") or ""
        vestment_line = f"{v_color} ({v_reason})" if v_color and v_reason else str(v_color)

    fasting_summary = digest_fasting or ""
    if not fasting_summary and isinstance(fasting, Mapping):
        f_title = fasting.get("title") or fasting.get("level") or ""
        f_desc = fasting.get("note") or fasting.get("description") or fasting.get("rule") or ""
        fasting_summary = f"{f_title}: {f_desc}" if f_title and f_desc else str(f_title or f_desc)

    unresolved_refs = (
        list(getattr(engine, "_last_unresolved_refs", []) or [])
        + list(getattr(engine, "_last_runtime_errors", []) or [])
    )

    return {
        "schema_version": RESOLVED_DAY_AST_VERSION,
        "date": date_str,
        "calendar_regime": getattr(engine, "calendar_regime", "typikon_2010"),
        "paschalion": getattr(engine, "paschalion", "gregorian"),
        "corpus_mode": getattr(engine, "corpus_mode", "STANDALONE_GIT_TRACKED"),
        "service_combination": _resolve_service_combination(engine, context, rubrics),
        "katavasia_policy": _resolve_katavasia_policy(context, katavasia),
        "rank_badge": _resolve_rank_badge(context),
        "paradigm_label": _resolve_paradigm_label(context),
        "vestment_line": vestment_line,
        "fasting_summary": fasting_summary,
        "ode_interludes": _extract_ode_interludes(engine, context, digest),
        "sections": sections,
        "booklet_sections": _parse_booklet_sections(booklet),
        "synodal_footnotes": synodal_footnotes,
        "slot_provenance_summary": _collect_slot_provenance_summary(digest, booklet),
        "unresolved_refs": unresolved_refs,
    }
