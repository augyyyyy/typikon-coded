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
    r'(<span class="rubric">.*?</span>)'
    r'|(<span class="sung-text">.*?</span>)'
    r'|(\[(?:TYPED_CORPUS_GAP|UNRESOLVED_CANONICAL_GAP|UNRESOLVED_REF):[^\]]+\])'
    r'|(\[[^\]]*?(?:Dolnytsky|Ordo|Typikon|Rubric|Note|Rule|§)[^\]]*?\])'
    r'|(\*\*[^*]+?\*\*)'
    r'|(\*[^*\n]+?\*)',
    re.IGNORECASE | re.DOTALL,
)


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
    return re.sub(r"<[^>]+>", "", str(text or "")).strip()


def parse_inline_spans(text: str) -> list[dict[str, Any]]:
    """Convert inline Markdown / liturgical span tags into typed AST span runs."""
    if not text:
        return []
    spans: list[dict[str, Any]] = []
    pos = 0
    for m in _INLINE_TOKEN_RE.finditer(text):
        if m.start() > pos:
            plain = text[pos : m.start()]
            if plain:
                spans.append({"type": "text", "text": plain})
        g_rubric, g_sung, g_gap, g_cit, g_bold, g_italic = m.groups()
        if g_rubric is not None:
            inner = re.sub(r'^<span class="rubric">|</span>$', "", g_rubric, flags=re.IGNORECASE)
            spans.append({"type": "rubric", "text": _strip_tags(inner)})
        elif g_sung is not None:
            inner = re.sub(r'^<span class="sung-text">|</span>$', "", g_sung, flags=re.IGNORECASE)
            spans.append({"type": "sung_text", "text": _strip_tags(inner)})
        elif g_gap is not None:
            gm = _GAP_MARKER_RE.match(g_gap)
            kind = gm.group(1) if gm else "TYPED_CORPUS_GAP"
            key = gm.group(2).strip() if gm else g_gap
            spans.append({"type": "corpus_gap", "kind": kind, "key": key, "text": g_gap})
        elif g_cit is not None:
            spans.append({"type": "citation", "text": g_cit[1:-1]})
        elif g_bold is not None:
            spans.append({"type": "strong", "text": g_bold[2:-2]})
        elif g_italic is not None:
            spans.append({"type": "em", "text": g_italic[1:-1]})
        pos = m.end()
    if pos < len(text):
        tail = text[pos:]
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

        # Pure standalone rubric line
        if re.fullmatch(r'<span class="rubric">.*?</span>', stripped, re.IGNORECASE):
            inner = re.sub(r'^<span class="rubric">|</span>$', "", stripped, flags=re.IGNORECASE)
            blocks.append({"type": "rubric", "text": _strip_tags(inner)})
            i += 1
            continue

        # Pure standalone sung-text line
        if re.fullmatch(r'<span class="sung-text">.*?</span>', stripped, re.IGNORECASE):
            inner = re.sub(r'^<span class="sung-text">|</span>$', "", stripped, flags=re.IGNORECASE)
            blocks.append({"type": "sung_text", "text": _strip_tags(inner)})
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
        (isinstance(parish_profile, dict) and (parish_profile.get("vigil_profile") or parish_profile.get("all_night_vigil")))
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
    is_vigil_rank_feast = (
        rank_code in ("[LORD]", "[MOG]", "[VIGIL]")
        or dolnytsky_rank in ("LORD", "THEOTOKOS", "VIGIL")
        or feast_level in ("lord", "theotokos")
    )
    has_vigil_template = (
        v_type in ("great_vespers_vigil", "vespers_with_vigil")
        or m_type == "great_matins_vigil"
    )
    rubric_appoints_vigil = (
        bool(variables.get("is_all_night_vigil") or overrides.get("is_all_night_vigil"))
        or (has_vigil_template and is_vigil_rank_feast)
    )
    is_all_night_vigil = bool(vigil_profile or rubric_appoints_vigil)

    if is_all_night_vigil:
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
    elif isinstance(katavasia, dict):
        incipit = str(katavasia.get("seasonal_text") or katavasia.get("text") or katavasia.get("content") or "")
        kat_id = str(katavasia.get("id") or katavasia.get("katavasia_id") or "").lower()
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
            "blocks": blocks,
        })

    sections.sort(key=lambda s: s["order_weight"])
    return sections, all_footnotes, first_vestment, first_fasting


def _extract_ode_interludes(engine: Any, context: dict[str, Any], digest_text: str) -> dict[str, str]:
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
        if isinstance(r3, dict) and r3.get("components"):
            ode_3_line = "; ".join(
                str(c.get("note") or c.get("id") or "") for c in r3["components"] if c
            )
    if not ode_6_line and hasattr(engine, "resolve_canon_interludes"):
        r6 = engine.resolve_canon_interludes(6, context)
        if isinstance(r6, dict) and r6.get("components"):
            ode_6_line = "; ".join(
                str(c.get("note") or c.get("id") or "") for c in r6["components"] if c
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
        blocks, _ = parse_markdown_to_blocks("\n".join(lines))
        parsed.append({
            "id": _slugify(title),
            "title": title,
            "blocks": blocks,
        })
    return parsed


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
    if not vestment_line and isinstance(vestment, dict):
        v_color = vestment.get("color") or vestment.get("name") or ""
        v_reason = vestment.get("reason") or vestment.get("note") or ""
        vestment_line = f"{v_color} ({v_reason})" if v_color and v_reason else str(v_color)

    fasting_summary = digest_fasting or ""
    if not fasting_summary and isinstance(fasting, dict):
        f_title = fasting.get("title") or fasting.get("level") or ""
        f_desc = fasting.get("description") or fasting.get("rule") or ""
        fasting_summary = f"{f_title}: {f_desc}" if f_title and f_desc else str(f_title or f_desc)

    unresolved_refs = list(getattr(engine, "_last_unresolved_refs", []) or [])

    return {
        "schema_version": RESOLVED_DAY_AST_VERSION,
        "date": date_str,
        "calendar_regime": getattr(engine, "calendar_regime", "typikon_2010"),
        "paschalion": getattr(engine, "paschalion", "gregorian"),
        "corpus_mode": getattr(engine, "corpus_mode", "STANDALONE_GIT_TRACKED"),
        "service_combination": _resolve_service_combination(engine, context, rubrics),
        "katavasia_policy": _resolve_katavasia_policy(context, katavasia),
        "vestment_line": vestment_line,
        "fasting_summary": fasting_summary,
        "ode_interludes": _extract_ode_interludes(engine, context, digest),
        "sections": sections,
        "booklet_sections": _parse_booklet_sections(booklet),
        "synodal_footnotes": synodal_footnotes,
        "slot_provenance_summary": _collect_slot_provenance_summary(digest, booklet),
        "unresolved_refs": unresolved_refs,
    }
