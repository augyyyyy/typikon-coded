#!/usr/bin/env python3
"""
Cross-Monument Bilingual Translation, Structural Alignment, Truncation, & 3-Spoke Blast-Radius Audit CLI.

Audits all 41 non-2010_lviv_typikon liturgical monuments (plus 2010_lviv_typikon as Seam-1
calibration benchmark) across Translation, Typikon Coded, and Shared_Lexicon in strict
100% read-only mode (0 mutations to Data/Service Books/, ../Translation/, ../Shared_Lexicon/,
json_db/, engine/, or NORMATIVE_GOLDEN).

Layers:
  1. Monument Census, Epoch Check, SHA-256 Mirror Parity, monument_registry.json Delta,
     & Final MD vs. Source Text Completeness/Truncation Screen.
  2. 5-Language Normalized Bilingual Drift Detector (cu/uk/ru/grc/la) with S1..S4
     (including S4_ADJACENT_SHIFT_PROOF contiguous shifted runs >= 3) + UGCC Terminology Census.
  3. Source Scan Inventory & SME-02 Native Gemini Vision Arbitration Ledger Integration.
  4. 3-Spoke Read-Only Downstream Blast Radius (02l_monument_ceremonial_index.json,
     monument_registry.json, Shared_Lexicon ingested_upstream_ledger.json & SQLite).
  5. universal_corpus_extractor.py Root-Cause Forensics & v5.1.0 Section-Anchored Aligner Spec.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import re
import sqlite3
import statistics
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROJECTS_ROOT = PROJECT_ROOT.parent

TRANSLATION_ROOT = PROJECTS_ROOT / "Translation"
TRANSLATION_MONUMENTS_DIR = TRANSLATION_ROOT / "Liturgical Monuments"
TRANSLATION_EXTRACTOR_PATH = TRANSLATION_ROOT / "scripts" / "universal_corpus_extractor.py"
TRANSLATION_LEDGER_PATH = TRANSLATION_ROOT / "reports" / "ATOMIC_CORPUS_LEDGER.json"

TC_SERVICE_BOOKS_DIR = PROJECT_ROOT / "Data" / "Service Books"
TC_MONUMENT_REGISTRY_PATH = TC_SERVICE_BOOKS_DIR / "monument_registry.json"
TC_CEREMONIAL_INDEX_PATH = PROJECT_ROOT / "json_db" / "02l_monument_ceremonial_index.json"

SHARED_LEXICON_DIR = PROJECTS_ROOT / "Shared_Lexicon" / "atomic_corpus"
SL_UPSTREAM_LEDGER_PATH = SHARED_LEXICON_DIR / "ingested_upstream_ledger.json"
SL_SQLITE_PATH = SHARED_LEXICON_DIR / "witness_coordinate_cube.sqlite"

DEFAULT_OUTPUT_JSON = PROJECT_ROOT / "reports" / "audit_results" / "cross_monument_translation_audit.json"
DEFAULT_OUTPUT_MD = PROJECT_ROOT / "reports" / "audit_results" / "cross_monument_translation_audit.md"
DEFAULT_HANDOFF_MD = PROJECT_ROOT / "reports" / "handoffs" / "HANDOFF_20261221_UNIVERSAL_EXTRACTOR_V51_ALIGNER_FIX.md"

BENCHMARK_MONUMENT_ID = "2010_lviv_typikon"

# Superscript Cyrillic combining letters (U+2DE0..U+2DFF) -> base letters
SUPERSCRIPT_CYRILLIC_MAP: dict[str, str] = {
    "\u2de0": "б", "\u2de1": "в", "\u2de2": "г", "\u2de3": "д",
    "\u2de4": "ж", "\u2de5": "з", "\u2de6": "к", "\u2de7": "л",
    "\u2de8": "м", "\u2de9": "н", "\u2dea": "о", "\u2deb": "п",
    "\u2dec": "р", "\u2ded": "с", "\u2dee": "т", "\u2def": "х",
    "\u2df0": "ц", "\u2df1": "ч", "\u2df2": "ш", "\u2df3": "щ",
    "\u2df4": "ѳ", "\u2df5": "ст", "\u2df6": "а", "\u2df7": "е",
    "\u2df8": "ꙋ", "\u2df9": "у", "\u2dfa": "ѣ", "\u2dfb": "ю",
    "\u2dfc": "я", "\u2dfd": "ѧ", "\u2dfe": "ѫ", "\u2dff": "ѭ",
}

OLD_CYRILLIC_FOLD: dict[str, str] = {
    "і": "и", "ї": "и", "ѵ": "и", "ѷ": "и",
    "ѣ": "е", "є": "е", "ѥ": "е",
    "ω": "о", "ѡ": "о", "ѻ": "о", "ѽ": "о", "ѿ": "от",
    "ѕ": "з", "ѯ": "кс", "ѱ": "пс", "ѳ": "ф",
    "ѧ": "я", "ѩ": "я", "ꙗ": "я",
    "ѫ": "у", "ѭ": "у", "ꙋ": "у", "ѹ": "у",
    "ґ": "г", "ё": "е",
}

TITLO_EXPANSIONS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bбг([аеиоуыюя])?"), r"бог\1"),
    (re.compile(r"\bгс?д([аеиоуыюя])?"), r"господ\1"),
    (re.compile(r"\bбц([аеиоуыюя])?"), r"богородиц\1"),
    (re.compile(r"\bхр?с([аеиоуыюя])?"), r"христ\1"),
    (re.compile(r"\bст([аеиоуыюя])"), r"свят\1"),
    (re.compile(r"\bцр([аеиоуыюя])?"), r"цар\1"),
    (re.compile(r"\bапсл"), "апостол"),
    (re.compile(r"\bпррк"), "пророк"),
    (re.compile(r"\bмт([аеиоуыюя])"), r"матер\1"),
    (re.compile(r"\bдх([аеиоуыюя])?"), r"дух\1"),
    (re.compile(r"\bсн([аеиоуыюя])"), r"сын\1"),
    (re.compile(r"\bоц([аеиоуыюя])?"), r"отец\1"),
]

# 5-Language normalized bilingual anchor lexicons: (anchor_name, src_regex, eng_regex)
SLAVIC_ANCHORS: list[tuple[str, re.Pattern[str], re.Pattern[str]]] = [
    ("vespers", re.compile(r"вечерн|вечирн"), re.compile(r"\bvespers\b")),
    ("matins", re.compile(r"утрен|утрн"), re.compile(r"\bmatins\b")),
    ("compline", re.compile(r"повечер|повечир"), re.compile(r"\bcompline\b")),
    ("midnight", re.compile(r"полунощ|пивничн"), re.compile(r"\bmidnight\b")),
    ("liturgy", re.compile(r"литург"), re.compile(r"\bliturgy\b")),
    ("presanctified", re.compile(r"преждеосвящ|напередосвяч"), re.compile(r"\bpresanctified\b")),
    ("kathisma", re.compile(r"кафизм|катизм|кафисм"), re.compile(r"\bkathism")),
    ("stichera", re.compile(r"стихир"), re.compile(r"\bsticher")),
    ("aposticha", re.compile(r"стиховн"), re.compile(r"\baposticha\b")),
    ("troparion", re.compile(r"тропар"), re.compile(r"\btropar")),
    ("kontakion", re.compile(r"кондак"), re.compile(r"\bkontak")),
    ("ikos", re.compile(r"\bикос"), re.compile(r"\bikos\b")),
    ("canon", re.compile(r"канон"), re.compile(r"\bcanon\b")),
    ("ode", re.compile(r"песн|писн"), re.compile(r"\bode\b|\bcanticle\b")),
    ("irmos", re.compile(r"ирмос"), re.compile(r"\bh?e?irm(?:os|oi)\b")),
    ("katavasia", re.compile(r"катавас"), re.compile(r"\bkatavas")),
    ("theotokion", re.compile(r"богородич|богородиц"), re.compile(r"\btheotok|\bmother of god\b")),
    ("prokimenon", re.compile(r"прокимен"), re.compile(r"\bprok[ie]men")),
    ("dismissal", re.compile(r"отпуст|видпуст"), re.compile(r"\bdismissal\b")),
    ("polyeleos", re.compile(r"полиеле"), re.compile(r"\bpolyeleos\b")),
    ("vigil", re.compile(r"всенощ|всеничн"), re.compile(r"\bvigil\b")),
    ("fast", re.compile(r"пост[аеиу]?|пист|загальниц"), re.compile(r"\bfast|\babstinen|\bcompact\b")),
    ("litiya", re.compile(r"лити[ияю]"), re.compile(r"\blitiya\b|\blitia\b")),
    ("censing", re.compile(r"кади|кадил"), re.compile(r"\bcens")),
    ("sessional", re.compile(r"седал|сидал"), re.compile(r"\bsessional\b|\bkathisma hymn\b")),
    ("exapostilarion", re.compile(r"светилн|ексапостилар|екзапостилар"), re.compile(r"\bexapost|\bphotagog|\bhymn of light\b")),
    ("tone", re.compile(r"\bглас"), re.compile(r"\btone\b")),
    ("psalm", re.compile(r"псал[мо]"), re.compile(r"\bpsalm\b")),
    ("gospel", re.compile(r"евангел|євангел"), re.compile(r"\bgospel\b")),
    ("epistle", re.compile(r"апостол"), re.compile(r"\bepistle\b|\bapostle\b")),
    ("glory", re.compile(r"слава"), re.compile(r"\bglory\b")),
    ("lord", re.compile(r"господ"), re.compile(r"\blord\b")),
    ("christ", re.compile(r"христ"), re.compile(r"\bchrist\b")),
    ("spirit", re.compile(r"дух[аеиоу]?"), re.compile(r"\bspirit\b")),
    ("priest", re.compile(r"иере|священник|пресвитер"), re.compile(r"\bpriest\b|\bpresbyter\b")),
    ("deacon", re.compile(r"диакон|диякон"), re.compile(r"\bdeacon\b")),
    ("alleluia", re.compile(r"аллилу|алилу"), re.compile(r"\balleluia\b|\bhallelujah\b")),
]

GREEK_ANCHORS: list[tuple[str, re.Pattern[str], re.Pattern[str]]] = [
    ("vespers", re.compile(r"εσπεριν"), re.compile(r"\bvespers\b")),
    ("matins", re.compile(r"ορθρ"), re.compile(r"\bmatins\b")),
    ("liturgy", re.compile(r"λειτουργ"), re.compile(r"\bliturgy\b")),
    ("troparion", re.compile(r"τροπαρ"), re.compile(r"\btropar")),
    ("kontakion", re.compile(r"κοντακ"), re.compile(r"\bkontak")),
    ("stichera", re.compile(r"στιχηρ"), re.compile(r"\bsticher")),
    ("aposticha", re.compile(r"αποστιχ"), re.compile(r"\baposticha\b")),
    ("canon", re.compile(r"κανον"), re.compile(r"\bcanon\b")),
    ("ode", re.compile(r"ωδη|ωδ[αεη]"), re.compile(r"\bode\b|\bcanticle\b")),
    ("irmos", re.compile(r"ειρμ"), re.compile(r"\bh?e?irm(?:os|oi)\b")),
    ("katavasia", re.compile(r"καταβασ"), re.compile(r"\bkatavas")),
    ("theotokion", re.compile(r"θεοτοκ"), re.compile(r"\btheotok|\bmother of god\b")),
    ("prokimenon", re.compile(r"προκειμ"), re.compile(r"\bprok[ie]men")),
    ("dismissal", re.compile(r"απολυ"), re.compile(r"\bdismissal\b|\bapolytik")),
    ("polyeleos", re.compile(r"πολυελε"), re.compile(r"\bpolyeleos\b")),
    ("fast", re.compile(r"νηστ"), re.compile(r"\bfast")),
    ("tone", re.compile(r"ηχ[οω]"), re.compile(r"\btone\b")),
    ("psalm", re.compile(r"ψαλμ"), re.compile(r"\bpsalm\b")),
    ("reading", re.compile(r"αναγνωσ"), re.compile(r"\breading\b|\blection\b")),
    ("gospel", re.compile(r"ευαγγελ"), re.compile(r"\bgospel\b")),
    ("epistle", re.compile(r"αποστολ"), re.compile(r"\bepistle\b|\bapostle\b")),
    ("glory", re.compile(r"δοξα"), re.compile(r"\bglory\b")),
    ("christ", re.compile(r"χριστ"), re.compile(r"\bchrist\b")),
    ("lord", re.compile(r"κυρι"), re.compile(r"\blord\b")),
]

LATIN_ANCHORS: list[tuple[str, re.Pattern[str], re.Pattern[str]]] = [
    ("bishop", re.compile(r"episcop"), re.compile(r"\bbishop\b|\bepiscop")),
    ("synod", re.compile(r"synod"), re.compile(r"\bsynod")),
    ("church", re.compile(r"ecclesi"), re.compile(r"\bchurch\b|\becclesi")),
    ("parish", re.compile(r"paroch"), re.compile(r"\bparish\b|\bpastor\b")),
    ("liturgy", re.compile(r"liturg|missa"), re.compile(r"\bliturg|\bmass\b")),
    ("sacrament", re.compile(r"sacrament"), re.compile(r"\bsacrament")),
    ("marriage", re.compile(r"matrimon"), re.compile(r"\bmarriag|\bmatrimon")),
    ("fast", re.compile(r"jejun|ieiun"), re.compile(r"\bfast")),
    ("feast", re.compile(r"fest"), re.compile(r"\bfeast\b|\bfestiv")),
    ("canon", re.compile(r"canon"), re.compile(r"\bcanon")),
    ("decree", re.compile(r"decret"), re.compile(r"\bdecree")),
    ("priest", re.compile(r"presbyter|sacerdot"), re.compile(r"\bpriest\b|\bpresbyter\b")),
    ("deacon", re.compile(r"diacon"), re.compile(r"\bdeacon\b")),
    ("monastery", re.compile(r"monast"), re.compile(r"\bmonast")),
    ("baptism", re.compile(r"baptism"), re.compile(r"\bbaptis")),
    ("eucharist", re.compile(r"eucharist"), re.compile(r"\beucharist")),
    ("confession", re.compile(r"confess|poenitent"), re.compile(r"\bconfess|\bpenance\b")),
    ("altar", re.compile(r"altar"), re.compile(r"\baltar\b")),
    ("chant", re.compile(r"cant"), re.compile(r"\bchant|\bsing")),
    ("rite", re.compile(r"\brit[eu]"), re.compile(r"\brite\b|\britual\b")),
    ("vespers", re.compile(r"vesper"), re.compile(r"\bvespers\b")),
    ("matins", re.compile(r"matutin"), re.compile(r"\bmatins\b")),
    ("title", re.compile(r"titul"), re.compile(r"\btitle\b")),
    ("chapter", re.compile(r"caput|capit"), re.compile(r"\bchapter\b")),
]

UGCC_TERMINOLOGY_PATTERNS: dict[str, re.Pattern[str]] = {
    "heirmos_non_ugcc": re.compile(r"\bheirm(?:os|oi|ologion)\b", re.I),
    "irmos_ugcc_canonical": re.compile(r"\birm(?:os|oi|ologion)\b", re.I),
    "tropar_slang": re.compile(r"\btropar\b", re.I),
    "kondak_slang": re.compile(r"\bkondak\b", re.I),
    "monstrance_latinism": re.compile(r"\bmonstrance\b", re.I),
    "dalmatic_latinism": re.compile(r"\bdalmatic\b", re.I),
    "host_latinism": re.compile(r"\b(?:sacred\s+)?host\b", re.I),
    "tabernacle_latinism": re.compile(r"\btabernacle\b", re.I),
    "adoration_latinism": re.compile(r"\badoration\b", re.I),
    "benediction_latinism": re.compile(r"\bbenediction\b", re.I),
}

TRUNCATION_ELLIPSIS_RE = re.compile(r"(?:\[\.\.\.\]|\.\.\.(?:\s|$))")
AI_CONDENSATION_RE = re.compile(
    r"\b(?:omitted\s+for\s+brevity|similarly\s+for\s+the\s+rest|and\s+so\s+forth|etc\.\s*\[|truncated|condensed)\b",
    re.I,
)
ARABIC_NUM_RE = re.compile(r"\b(\d{1,3})\b")
ROMAN_NUM_MAP: dict[str, int] = {
    "i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7, "viii": 8,
    "ix": 9, "x": 10, "xi": 11, "xii": 12, "xiii": 13, "xiv": 14, "xv": 15,
    "xvi": 16, "xvii": 17, "xviii": 18, "xix": 19, "xx": 20,
}
ROMAN_NUM_RE = re.compile(r"\b(x{0,2}(?:ix|iv|v?i{1,3}|v|x))\b", re.I)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


_CU_TRANS_TABLE = str.maketrans({**SUPERSCRIPT_CYRILLIC_MAP, **OLD_CYRILLIC_FOLD})
_COMBINING_RE = re.compile(r"[\u0300-\u036f\u0483-\u0489]+")
_TRAILING_YER_RE = re.compile(r"ъ\b")
_LATIN_TRANS_TABLE = str.maketrans({"æ": "ae", "œ": "oe", "j": "i"})


def normalize_source_text(text: str, lang: str) -> str:
    """5-language deterministic normalization (cu, uk, ru, grc/el, la)."""
    if not text:
        return ""
    lang_l = (lang or "cu").lower()
    if lang_l in ("el", "grc", "greek"):
        decomposed = unicodedata.normalize("NFD", text.lower())
        return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    if lang_l in ("la", "lat", "latin"):
        s = unicodedata.normalize("NFKD", text.lower())
        return _COMBINING_RE.sub("", s).translate(_LATIN_TRANS_TABLE)

    # Cyrillic family (cu, uk, ru) — fast C-level translate + single regex strip
    s = unicodedata.normalize("NFD", text.lower())
    s = _COMBINING_RE.sub("", s)
    if lang_l == "cu":
        s = s.translate(_CU_TRANS_TABLE).replace("оу", "у")
        s = _TRAILING_YER_RE.sub("", s)
        for pat, repl in TITLO_EXPANSIONS:
            s = pat.sub(repl, s)
    return s


def normalize_english_text(text: str) -> str:
    if not text:
        return ""
    return _COMBINING_RE.sub("", text.lower())


def get_anchor_lexicon(lang: str) -> list[tuple[str, re.Pattern[str], re.Pattern[str]]]:
    lang_l = (lang or "cu").lower()
    if lang_l in ("el", "grc", "greek"):
        return GREEK_ANCHORS
    if lang_l in ("la", "lat", "latin"):
        return LATIN_ANCHORS
    return SLAVIC_ANCHORS


def _compile_combined(pairs: list[tuple[str, re.Pattern[str], re.Pattern[str]]]) -> tuple[re.Pattern[str], re.Pattern[str]]:
    src_pat = re.compile("|".join(f"(?P<{name}>{sp.pattern})" for name, sp, _ in pairs))
    eng_pat = re.compile("|".join(f"(?P<{name}>{ep.pattern})" for name, _, ep in pairs))
    return src_pat, eng_pat


_COMBINED_LEXICONS: dict[str, tuple[re.Pattern[str], re.Pattern[str]]] = {
    "slavic": _compile_combined(SLAVIC_ANCHORS),
    "greek": _compile_combined(GREEK_ANCHORS),
    "latin": _compile_combined(LATIN_ANCHORS),
}

_UGCC_COMBINED_RE = re.compile(
    "|".join(f"(?P<{k}>{v.pattern})" for k, v in UGCC_TERMINOLOGY_PATTERNS.items()),
    re.I,
)


def extract_anchors(norm_src: str, norm_eng: str, lang: str) -> tuple[set[str], set[str]]:
    lang_l = (lang or "cu").lower()
    key = "greek" if lang_l in ("el", "grc", "greek") else ("latin" if lang_l in ("la", "lat", "latin") else "slavic")
    s_pat, e_pat = _COMBINED_LEXICONS[key]
    s_set = {m.lastgroup for m in s_pat.finditer(norm_src) if m.lastgroup}
    e_set = {m.lastgroup for m in e_pat.finditer(norm_eng) if m.lastgroup}
    return s_set, e_set


def extract_numerals(text: str) -> set[int]:
    nums: set[int] = set()
    for m in ARABIC_NUM_RE.finditer(text):
        v = int(m.group(1))
        if 1 <= v <= 150:
            nums.add(v)
    for m in ROMAN_NUM_RE.finditer(text):
        tok = m.group(1).lower()
        if tok in ROMAN_NUM_MAP and len(tok) >= 2:
            nums.add(ROMAN_NUM_MAP[tok])
    return nums


def pair_overlap_score(s_anchors: set[str], e_anchors: set[str], s_nums: set[int], e_nums: set[int]) -> float:
    a_union = s_anchors | e_anchors
    n_union = s_nums | e_nums
    a_jac = (len(s_anchors & e_anchors) / len(a_union)) if a_union else 0.0
    n_jac = (len(s_nums & e_nums) / len(n_union)) if n_union else 0.0
    return a_jac + 0.5 * n_jac


def score_bilingual_pair(src_text: str, eng_text: str, lang: str) -> dict[str, Any]:
    """Compute S1_ANCHOR_MISMATCH, S2_NUMERAL_MISMATCH, and S3_LENGTH_OUTLIER for a paired unit."""
    norm_s = normalize_source_text(src_text, lang)
    norm_e = normalize_english_text(eng_text)
    s_anc, e_anc = extract_anchors(norm_s, norm_e, lang)
    s_num = extract_numerals(norm_s)
    e_num = extract_numerals(norm_e)

    a_union = s_anc | e_anc
    a_inter = s_anc & e_anc
    a_jac = (len(a_inter) / len(a_union)) if a_union else 1.0

    s1 = (len(a_union) >= 2 and len(a_inter) == 0) or (len(a_union) >= 4 and a_jac < 0.15)
    n_union = s_num | e_num
    n_inter = s_num & e_num
    s2 = bool(s_num and e_num and len(n_union) >= 2 and len(n_inter) == 0)

    s_len = len(src_text.strip())
    e_len = len(eng_text.strip())
    ratio = (e_len / s_len) if s_len > 0 else 0.0
    s3 = s_len >= 40 and (ratio < 0.25 or ratio > 4.5)

    return {
        "s_anchors": s_anc,
        "e_anchors": e_anc,
        "s_nums": s_num,
        "e_nums": e_num,
        "s1_anchor_mismatch": s1,
        "s2_numeral_mismatch": s2,
        "s3_length_outlier": s3,
        "self_score": pair_overlap_score(s_anc, e_anc, s_num, e_num),
        "ratio": round(ratio, 3),
    }


def detect_adjacent_shifts(
    units: list[dict[str, Any]],
    lang: str,
    window: int = 3,
) -> dict[str, Any]:
    """
    Runs S1..S4 over a monument's paired units.
    S4_ADJACENT_SHIFT_PROOF checks src[i] vs eng[i+k] for k in {-3..-1,+1..+3}
    and detects contiguous shifted runs (>= 3 consecutive units sharing non-zero best_shift_k).
    """
    paired_records: list[dict[str, Any]] = []
    unaligned_count = 0
    method_counts: collections.Counter[str] = collections.Counter()
    term_counts: collections.Counter[str] = collections.Counter()

    for u in units:
        am = str(u.get("alignment_method") or "UNKNOWN")
        method_counts[am] += 1
        src = str(u.get("source_text") or u.get("slavonic_text") or "").strip()
        eng = str(u.get("english_text") or u.get("text") or "").strip()
        if eng:
            for m in _UGCC_COMBINED_RE.finditer(eng):
                if m.lastgroup:
                    term_counts[m.lastgroup] += 1
        if am.upper() == "UNALIGNED" or not src or not eng:
            if am.upper() == "UNALIGNED":
                unaligned_count += 1
            continue
        sc = score_bilingual_pair(src, eng, lang)
        sc["uid"] = str(u.get("physical_unit_id") or u.get("unit_id") or "")
        paired_records.append(sc)

    n = len(paired_records)
    s1_cnt = sum(1 for r in paired_records if r["s1_anchor_mismatch"])
    s2_cnt = sum(1 for r in paired_records if r["s2_numeral_mismatch"])
    s3_cnt = sum(1 for r in paired_records if r["s3_length_outlier"])
    any_s123_cnt = sum(
        1 for r in paired_records
        if r["s1_anchor_mismatch"] or r["s2_numeral_mismatch"] or r["s3_length_outlier"]
    )

    best_shifts: list[int] = [0] * n
    s4_unit_count = 0
    for i in range(n):
        cur = paired_records[i]
        base = cur["self_score"]
        best_k = 0
        best_gain = 0.0
        for k in range(-window, window + 1):
            if k == 0:
                continue
            j = i + k
            if 0 <= j < n:
                other = paired_records[j]
                cand = pair_overlap_score(
                    cur["s_anchors"], other["e_anchors"],
                    cur["s_nums"], other["e_nums"],
                )
                gain = cand - base
                if gain > best_gain and cand >= 0.35 and gain >= 0.25:
                    best_gain = gain
                    best_k = k
        if best_k != 0:
            best_shifts[i] = best_k
            s4_unit_count += 1

    # Detect contiguous shifted runs >= 3 with identical non-zero shift k
    contiguous_runs: list[dict[str, Any]] = []
    idx = 0
    while idx < n:
        k = best_shifts[idx]
        if k == 0:
            idx += 1
            continue
        end = idx + 1
        while end < n and best_shifts[end] == k:
            end += 1
        run_len = end - idx
        if run_len >= 3:
            contiguous_runs.append({
                "shift_k": k,
                "length": run_len,
                "start_uid": paired_records[idx]["uid"],
                "end_uid": paired_records[end - 1]["uid"],
            })
        idx = end

    return {
        "total_units": len(units),
        "unaligned_units": unaligned_count,
        "unaligned_pct": round((unaligned_count / len(units) * 100.0), 2) if units else 0.0,
        "paired_units": n,
        "alignment_methods": dict(method_counts),
        "s1_anchor_mismatch_count": s1_cnt,
        "s2_numeral_mismatch_count": s2_cnt,
        "s3_length_outlier_count": s3_cnt,
        "any_s123_drift_count": any_s123_cnt,
        "any_s123_drift_pct": round((any_s123_cnt / n * 100.0), 2) if n else 0.0,
        "s4_adjacent_shift_units": s4_unit_count,
        "s4_adjacent_shift_pct": round((s4_unit_count / n * 100.0), 2) if n else 0.0,
        "s4_contiguous_runs_ge3": len(contiguous_runs),
        "s4_sample_runs": contiguous_runs[:5],
        "ugcc_terminology_counts": dict(term_counts),
    }


def screen_final_md_vs_source(mon_dir: Path) -> dict[str, Any]:
    """
    Deterministic Final MD vs. Source Text completeness & truncation screen.
    """
    source_dir = mon_dir / "Source Text"
    final_md_dir = mon_dir / "Final MD"
    cohorts_dir = mon_dir / "Cohorts"

    src_txts: list[Path] = []
    if source_dir.exists():
        for ext in ("*.txt", "*.md"):
            src_txts.extend(sorted(source_dir.glob(ext)))
    # Also check Ukrainian TXTs for 2010_lviv_typikon
    ukr_txts = mon_dir / "Ukrainian TXTs"
    if ukr_txts.exists():
        src_txts.extend(sorted(ukr_txts.glob("*.txt")))

    final_mds: list[Path] = []
    if final_md_dir.exists():
        final_mds = sorted(p for p in final_md_dir.glob("*.md") if not p.name.startswith("_"))

    src_chars = 0
    for p in src_txts:
        src_chars += len(p.read_text(encoding="utf-8", errors="replace"))

    eng_chars = 0
    empty_eng_files = 0
    ellipsis_hits = 0
    ai_condensation_hits = 0
    for p in final_mds:
        txt = p.read_text(encoding="utf-8", errors="replace")
        eng_chars += len(txt)
        if len(txt.strip()) < 100:
            empty_eng_files += 1
        ellipsis_hits += len(TRUNCATION_ELLIPSIS_RE.findall(txt))
        ai_condensation_hits += len(AI_CONDENSATION_RE.findall(txt))

    # Count image scans available for SME-02 Native Gemini Vision arbitration
    img_dir = source_dir / "images"
    scan_files: list[Path] = []
    if img_dir.exists():
        for ext in ("*.jpg", "*.jpeg", "*.png"):
            scan_files.extend(sorted(img_dir.glob(ext)))

    cohort_files = sorted(cohorts_dir.glob("*.md")) if cohorts_dir.exists() else []
    eng_to_src_ratio = round((eng_chars / src_chars), 3) if src_chars > 0 else None

    return {
        "source_text_files": len(src_txts),
        "source_chars": src_chars,
        "final_md_files": len(final_mds),
        "final_md_chars": eng_chars,
        "empty_final_md_files": empty_eng_files,
        "cohort_md_files": len(cohort_files),
        "scan_image_count": len(scan_files),
        "sample_scan_path": str(scan_files[0].relative_to(TRANSLATION_MONUMENTS_DIR)) if scan_files else None,
        "eng_to_src_char_ratio": eng_to_src_ratio,
        "ellipsis_marker_hits": ellipsis_hits,
        "ai_condensation_hits": ai_condensation_hits,
    }


def classify_monument_root_cause(
    has_corpus: bool,
    completeness: dict[str, Any],
    drift: dict[str, Any] | None,
    lang_median_ratio: float | None,
) -> str:
    """Classify monument into UNEXTRACTED, NEEDS_UPSTREAM_RETRANSLATION, ALIGNER_ONLY_FIX, or CLEAN_OR_LOW."""
    if not has_corpus or drift is None:
        return "UNEXTRACTED"

    ratio = completeness.get("eng_to_src_char_ratio")
    condensation_severe = False
    if ratio is not None and lang_median_ratio and lang_median_ratio > 0:
        if ratio < 0.55 * lang_median_ratio:
            condensation_severe = True
    if completeness.get("empty_final_md_files", 0) > 0:
        condensation_severe = True
    if completeness.get("ai_condensation_hits", 0) >= 15:
        condensation_severe = True

    high_aligner_drift = (
        drift["unaligned_pct"] >= 10.0
        or drift["s4_adjacent_shift_pct"] >= 5.0
        or drift["s4_contiguous_runs_ge3"] >= 3
        or drift["any_s123_drift_pct"] >= 20.0
    )

    if condensation_severe:
        return "NEEDS_UPSTREAM_RETRANSLATION"
    if high_aligner_drift:
        return "ALIGNER_ONLY_FIX"
    return "CLEAN_OR_LOW"


def find_tc_mirror_corpora() -> dict[str, Path]:
    """Map monument_id -> Typikon Coded/Data/Service Books/**/_atomic_corpus.json."""
    mapping: dict[str, Path] = {}
    for sub in ("Monuments", "Typikon/Monuments"):
        base = TC_SERVICE_BOOKS_DIR / sub
        if not base.exists():
            continue
        for p in sorted(base.rglob("*_atomic_corpus.json")):
            mid = p.name.replace("_atomic_corpus.json", "")
            mapping[mid] = p
    return mapping


def audit_02l_blast_radius(
    tc_ids: set[str],
    tr_ids: set[str],
) -> dict[str, Any]:
    """Audit 100% of referenced IDs in json_db/02l_monument_ceremonial_index.json."""
    if not TC_CEREMONIAL_INDEX_PATH.exists():
        return {"error": "02l_monument_ceremonial_index.json not found"}

    data = json.loads(TC_CEREMONIAL_INDEX_PATH.read_text(encoding="utf-8"))
    id_re = re.compile(r"\b(?:TYP|HOR|LIT|OCT|TRI|PEN|MEN|SYN|EUC|TRE|ANT|POD)\.[A-Z0-9_]+\.[A-Z0-9_.]+\b")
    raw_text = json.dumps(data, ensure_ascii=False)
    all_refs = id_re.findall(raw_text)
    unique_refs = sorted(set(all_refs))

    by_prefix: dict[str, dict[str, int]] = collections.defaultdict(
        lambda: {"total": 0, "found_in_tc_mirror": 0, "found_in_tr_v5": 0, "missing_in_tr_v5": 0}
    )
    non_pod_total = 0
    non_pod_found_tc = 0
    non_pod_found_tr = 0
    for ref in unique_refs:
        parts = ref.split(".")
        pref = f"{parts[0]}.{parts[1]}" if len(parts) >= 2 else parts[0]
        by_prefix[pref]["total"] += 1
        in_tc = ref in tc_ids
        in_tr = ref in tr_ids
        if in_tc:
            by_prefix[pref]["found_in_tc_mirror"] += 1
        if in_tr:
            by_prefix[pref]["found_in_tr_v5"] += 1
        else:
            by_prefix[pref]["missing_in_tr_v5"] += 1
        if not ref.startswith("POD."):
            non_pod_total += 1
            if in_tc:
                non_pod_found_tc += 1
            if in_tr:
                non_pod_found_tr += 1

    return {
        "total_id_occurrences": len(all_refs),
        "unique_ids": len(unique_refs),
        "non_pod_unique_ids": non_pod_total,
        "non_pod_found_in_tc_mirror": non_pod_found_tc,
        "non_pod_found_in_tr_v5": non_pod_found_tr,
        "non_pod_missing_in_tr_v5": non_pod_total - non_pod_found_tr,
        "non_pod_missing_in_tr_v5_pct": round(((non_pod_total - non_pod_found_tr) / non_pod_total * 100.0), 2) if non_pod_total else 0.0,
        "by_prefix": dict(sorted(by_prefix.items())),
    }


def audit_shared_lexicon_blast_radius(tr_sha_by_name: dict[str, str]) -> dict[str, Any]:
    """Read-only inspection of Shared_Lexicon upstream ledger & witness_coordinate_cube.sqlite."""
    result: dict[str, Any] = {
        "upstream_ledger_exists": SL_UPSTREAM_LEDGER_PATH.exists(),
        "sqlite_exists": SL_SQLITE_PATH.exists(),
    }
    if SL_UPSTREAM_LEDGER_PATH.exists():
        ld = json.loads(SL_UPSTREAM_LEDGER_PATH.read_text(encoding="utf-8"))
        hashes = ld.get("upstream_artifact_hashes", {})
        matched_v5 = 0
        mismatched_v5 = 0
        monument_artifacts = 0
        for rel_key, rec_sha in hashes.items():
            fname = Path(rel_key).name
            if fname.endswith("_atomic_corpus.json"):
                monument_artifacts += 1
                cur_sha = tr_sha_by_name.get(fname)
                if cur_sha and cur_sha == rec_sha:
                    matched_v5 += 1
                elif cur_sha:
                    mismatched_v5 += 1
        result["ingested_at_utc"] = ld.get("ingested_at_utc")
        result["total_upstream_artifacts"] = len(hashes)
        result["atomic_corpus_artifacts_tracked"] = monument_artifacts
        result["atomic_corpus_sha_matches_tr_v5"] = matched_v5
        result["atomic_corpus_sha_mismatches_tr_v5"] = mismatched_v5

    if SL_SQLITE_PATH.exists():
        con = sqlite3.connect(f"file:{SL_SQLITE_PATH}?mode=ro", uri=True)
        try:
            cur = con.cursor()
            counts: dict[str, int] = {}
            for tbl in ("stage1a_units", "by_coordinate", "hub_slot_aliases", "modern_extension_units"):
                cur.execute(f'SELECT COUNT(*) FROM "{tbl}"')
                counts[tbl] = int(cur.fetchone()[0])
            result["sqlite_table_counts"] = counts
        finally:
            con.close()
    return result


def inspect_extractor_root_causes() -> dict[str, Any]:
    """Verify exact root-cause line citations in Translation/scripts/universal_corpus_extractor.py."""
    if not TRANSLATION_EXTRACTOR_PATH.exists():
        return {"exists": False}
    lines = TRANSLATION_EXTRACTOR_PATH.read_text(encoding="utf-8").splitlines()
    anchors: dict[str, int | None] = {
        "collect_cohort_blocks": None,
        "classify_alignment_anchor": None,
        "align_bilingual_leaf_blocks": None,
        "pair_score": None,
        "extract_monument_atomic_corpus": None,
        "heirmos_only_role_tag": None,
        "windowed_proportional_slice": None,
        "v51_barrier_aligner": None,
    }
    for idx, ln in enumerate(lines, 1):
        if ln.lstrip().startswith("def collect_cohort_blocks("):
            anchors["collect_cohort_blocks"] = idx
        elif ln.lstrip().startswith("def classify_alignment_anchor("):
            anchors["classify_alignment_anchor"] = idx
        elif ln.lstrip().startswith("def align_bilingual_leaf_blocks("):
            anchors["align_bilingual_leaf_blocks"] = idx
        elif ln.lstrip().startswith("def pair_score("):
            anchors["pair_score"] = idx
        elif ln.lstrip().startswith("def extract_monument_atomic_corpus("):
            anchors["extract_monument_atomic_corpus"] = idx
        elif 'if "heirmos" in plain' in ln and anchors["heirmos_only_role_tag"] is None:
            anchors["heirmos_only_role_tag"] = idx
        elif "win_e = 28" in ln and anchors["windowed_proportional_slice"] is None:
            anchors["windowed_proportional_slice"] = idx
        elif "v5.1.0 section-anchored barrier" in ln and anchors["v51_barrier_aligner"] is None:
            anchors["v51_barrier_aligner"] = idx
    return {
        "exists": True,
        "path": str(TRANSLATION_EXTRACTOR_PATH),
        "total_lines": len(lines),
        "verified_line_anchors": anchors,
    }


def run_audit(
    monument_filter: set[str] | None = None,
    vision_verdicts: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Execute full read-only cross-monument audit across all 42 directories + TC-only legacy corpora."""
    tc_mirrors = find_tc_mirror_corpora()
    reg_data = json.loads(TC_MONUMENT_REGISTRY_PATH.read_text(encoding="utf-8")) if TC_MONUMENT_REGISTRY_PATH.exists() else {}
    reg_monuments = reg_data.get("monument_registry", {})

    tr_dirs = sorted(d for d in TRANSLATION_MONUMENTS_DIR.iterdir() if d.is_dir()) if TRANSLATION_MONUMENTS_DIR.exists() else []
    tr_corpora: dict[str, Path] = {}
    tr_sha_by_name: dict[str, str] = {}

    monument_ids: list[str] = [d.name for d in tr_dirs]
    for tc_mid in sorted(tc_mirrors):
        if tc_mid not in monument_ids:
            monument_ids.append(tc_mid)

    if monument_filter:
        monument_ids = [m for m in monument_ids if m in monument_filter]

    raw_rows: list[dict[str, Any]] = []
    ratios_by_lang: dict[str, list[float]] = collections.defaultdict(list)
    tc_all_ids: set[str] = set()
    tr_all_ids: set[str] = set()

    for mid in monument_ids:
        tr_dir = TRANSLATION_MONUMENTS_DIR / mid
        tr_exists = tr_dir.is_dir()
        tr_corpus_path: Path | None = None
        if tr_exists:
            final_md = tr_dir / "Final MD"
            if final_md.exists():
                cands = sorted(final_md.glob("*_atomic_corpus.json"))
                if cands:
                    tr_corpus_path = cands[0]
                    tr_corpora[mid] = tr_corpus_path

        tc_mirror_path = tc_mirrors.get(mid)
        active_corpus_path = tr_corpus_path or tc_mirror_path

        completeness = screen_final_md_vs_source(tr_dir) if tr_exists else {
            "source_text_files": 0, "source_chars": 0, "final_md_files": 0, "final_md_chars": 0,
            "empty_final_md_files": 0, "cohort_md_files": 0, "scan_image_count": 0,
            "sample_scan_path": None, "eng_to_src_char_ratio": None,
            "ellipsis_marker_hits": 0, "ai_condensation_hits": 0,
        }

        meta: dict[str, Any] = {}
        drift: dict[str, Any] | None = None
        lang = "cu"
        tr_sha = sha256_file(tr_corpus_path) if tr_corpus_path else None
        if tr_corpus_path and tr_sha:
            tr_sha_by_name[tr_corpus_path.name] = tr_sha
        tc_sha = sha256_file(tc_mirror_path) if tc_mirror_path else None

        if active_corpus_path and active_corpus_path.exists():
            obj = json.loads(active_corpus_path.read_text(encoding="utf-8"))
            units = obj.get("units", [])
            if tr_corpus_path:
                for u in units:
                    uid = u.get("physical_unit_id")
                    if uid:
                        tr_all_ids.add(str(uid))
            if tc_mirror_path and tc_mirror_path == active_corpus_path:
                for u in units:
                    uid = u.get("physical_unit_id")
                    if uid:
                        tc_all_ids.add(str(uid))
            elif tc_mirror_path and tc_mirror_path.exists() and not monument_filter:
                tc_obj = json.loads(tc_mirror_path.read_text(encoding="utf-8"))
                for u in tc_obj.get("units", []):
                    uid = u.get("physical_unit_id")
                    if uid:
                        tc_all_ids.add(str(uid))
            lang = str(obj.get("source_language") or "cu")
            if "violakis" in mid:
                lang = "grc"
            elif "lviv_synod" in mid:
                lang = "la"
            elif mid == "2010_lviv_typikon":
                lang = "uk"
            elif "skaballanovich" in mid or "dmitrievsky" in mid:
                lang = "ru"

            drift = detect_adjacent_shifts(units, lang)
            meta = {
                "schema_version": obj.get("schema_version"),
                "google_model_epoch": obj.get("google_model_epoch") or (obj.get("provenance") or {}).get("google_model_epoch"),
                "source_language": lang,
                "monument_type": obj.get("monument_type"),
                "corpus_source": "translation_v5" if tr_corpus_path else "tc_mirror_only",
            }
            if completeness["eng_to_src_char_ratio"] is not None:
                ratios_by_lang[lang].append(completeness["eng_to_src_char_ratio"])
        else:
            meta = {
                "schema_version": None,
                "google_model_epoch": None,
                "source_language": "cu",
                "monument_type": "unextracted",
                "corpus_source": "none",
            }

        reg_entry = reg_monuments.get(mid, {})
        reg_units = int(reg_entry.get("total_atomic_units", 0)) if reg_entry else 0
        tr_units = drift["total_units"] if drift else 0

        raw_rows.append({
            "monument_id": mid,
            "is_benchmark_2010_lviv": mid == BENCHMARK_MONUMENT_ID,
            "has_translation_dir": tr_exists,
            "has_translation_corpus": tr_corpus_path is not None,
            "has_tc_mirror": tc_mirror_path is not None,
            "tr_tc_sha256_match": (tr_sha == tc_sha) if (tr_sha and tc_sha) else False,
            "registry_v45_units": reg_units,
            "active_corpus_units": tr_units,
            "registry_unit_delta": tr_units - reg_units,
            "metadata": meta,
            "completeness": completeness,
            "drift": drift,
        })

    lang_medians: dict[str, float] = {
        lg: round(statistics.median(vals), 3) for lg, vals in ratios_by_lang.items() if vals
    }

    class_counts_non_bench: collections.Counter[str] = collections.Counter()
    non_bench_totals = {
        "monuments_total": 0,
        "with_corpus": 0,
        "with_scans": 0,
        "total_units": 0,
        "unaligned_units": 0,
        "paired_units": 0,
        "s1_anchor_mismatch": 0,
        "s2_numeral_mismatch": 0,
        "s3_length_outlier": 0,
        "any_s123_drift": 0,
        "s4_adjacent_shift_units": 0,
        "s4_contiguous_runs_ge3": 0,
        "heirmos_non_ugcc_hits": 0,
        "registry_v45_units_sum": 0,
    }

    for row in raw_rows:
        lg = row["metadata"]["source_language"]
        cls = classify_monument_root_cause(
            has_corpus=row["drift"] is not None,
            completeness=row["completeness"],
            drift=row["drift"],
            lang_median_ratio=lang_medians.get(lg),
        )
        row["classification"] = cls
        if not row["is_benchmark_2010_lviv"]:
            non_bench_totals["monuments_total"] += 1
            class_counts_non_bench[cls] += 1
            if row["completeness"]["scan_image_count"] > 0:
                non_bench_totals["with_scans"] += 1
            non_bench_totals["registry_v45_units_sum"] += row["registry_v45_units"]
            if row["drift"]:
                non_bench_totals["with_corpus"] += 1
                d = row["drift"]
                non_bench_totals["total_units"] += d["total_units"]
                non_bench_totals["unaligned_units"] += d["unaligned_units"]
                non_bench_totals["paired_units"] += d["paired_units"]
                non_bench_totals["s1_anchor_mismatch"] += d["s1_anchor_mismatch_count"]
                non_bench_totals["s2_numeral_mismatch"] += d["s2_numeral_mismatch_count"]
                non_bench_totals["s3_length_outlier"] += d["s3_length_outlier_count"]
                non_bench_totals["any_s123_drift"] += d["any_s123_drift_count"]
                non_bench_totals["s4_adjacent_shift_units"] += d["s4_adjacent_shift_units"]
                non_bench_totals["s4_contiguous_runs_ge3"] += d["s4_contiguous_runs_ge3"]
                non_bench_totals["heirmos_non_ugcc_hits"] += d["ugcc_terminology_counts"].get("heirmos_non_ugcc", 0)

    blast_02l = audit_02l_blast_radius(tc_all_ids, tr_all_ids) if not monument_filter else {"skipped_in_subset_mode": True}
    blast_sl = audit_shared_lexicon_blast_radius(tr_sha_by_name) if not monument_filter else {"skipped_in_subset_mode": True}
    extractor_forensics = inspect_extractor_root_causes()

    return {
        "schema_version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "audit_mode": "STRICT_READ_ONLY_ZERO_MUTATION",
        "scope": {
            "total_audited_monuments": len(raw_rows),
            "non_2010_lviv_monuments": non_bench_totals["monuments_total"],
            "benchmark_monument_included": any(r["is_benchmark_2010_lviv"] for r in raw_rows),
            "language_char_ratio_medians": lang_medians,
        },
        "non_2010_lviv_summary": {
            **non_bench_totals,
            "unaligned_pct": round(non_bench_totals["unaligned_units"] / non_bench_totals["total_units"] * 100.0, 2) if non_bench_totals["total_units"] else 0.0,
            "any_s123_drift_pct": round(non_bench_totals["any_s123_drift"] / non_bench_totals["paired_units"] * 100.0, 2) if non_bench_totals["paired_units"] else 0.0,
            "s4_adjacent_shift_pct": round(non_bench_totals["s4_adjacent_shift_units"] / non_bench_totals["paired_units"] * 100.0, 2) if non_bench_totals["paired_units"] else 0.0,
            "classification_counts": dict(class_counts_non_bench),
        },
        "sme02_vision_arbitrations": vision_verdicts or [],
        "blast_radius_02l": blast_02l,
        "blast_radius_shared_lexicon": blast_sl,
        "extractor_forensics": extractor_forensics,
        "monuments": raw_rows,
    }


def render_markdown_report(report: dict[str, Any]) -> str:
    s = report["non_2010_lviv_summary"]
    b02 = report["blast_radius_02l"]
    bsl = report["blast_radius_shared_lexicon"]
    ef = report["extractor_forensics"]
    anc = ef.get("verified_line_anchors", {})

    lines = [
        "# Cross-Monument Bilingual Translation, Structural Alignment, & 3-Spoke Blast-Radius Audit",
        "",
        f"- **Generated (UTC)**: `{report['generated_at_utc']}`",
        f"- **Mode**: `{report['audit_mode']}` (`0` mutations to `Data/Service Books/`, `../Translation/`, `../Shared_Lexicon/`, `json_db/`, `engine/`, or `NORMATIVE_GOLDEN`)",
        f"- **Population Audited**: **`{report['scope']['non_2010_lviv_monuments']}`** non-`2010_lviv_typikon` monuments (+ `2010_lviv_typikon` Seam-1 calibration benchmark = **`{report['scope']['total_audited_monuments']}`** total)",
        "",
        "## 1. Executive Summary (41+ Non-`2010_lviv_typikon` Monuments)",
        "",
        f"- **Corpora Audited**: `{s['with_corpus']} / {s['monuments_total']}` (`{s['total_units']:,}` atomic units; `{s['with_scans']}` monuments carry source page scans)",
        f"- **Unaligned Units**: `{s['unaligned_units']:,} / {s['total_units']:,}` (`{s['unaligned_pct']}%`)",
        f"- **Paired Units with Structural Drift (`S1|S2|S3`)**: `{s['any_s123_drift']:,} / {s['paired_units']:,}` (`{s['any_s123_drift_pct']}%`)",
        f"- **Adjacent-Shift Proof (`S4_ADJACENT_SHIFT_PROOF`)**: `{s['s4_adjacent_shift_units']:,} / {s['paired_units']:,}` (`{s['s4_adjacent_shift_pct']}%`), forming **`{s['s4_contiguous_runs_ge3']}`** contiguous shifted runs (`>= 3` consecutive units)",
        f"- **Non-UGCC `Heirmos`/`Heirmoi` Hits**: `{s['heirmos_non_ugcc_hits']:,}`",
        f"- **Root-Cause Classification (`non-2010_lviv`)**: `{json.dumps(s['classification_counts'], sort_keys=True)}`",
        "",
        "## 2. 3-Spoke Downstream Blast Radius",
        "",
        f"- **`02l_monument_ceremonial_index.json`**: `{b02.get('unique_ids', 'N/A')}` unique IDs (`{b02.get('total_id_occurrences', 'N/A')}` occurrences); non-`POD.*` IDs missing in `Translation v5.0.0`: **`{b02.get('non_pod_missing_in_tr_v5', 'N/A')} / {b02.get('non_pod_unique_ids', 'N/A')}`** (`{b02.get('non_pod_missing_in_tr_v5_pct', 'N/A')}%`), whereas `{b02.get('non_pod_found_in_tc_mirror', 'N/A')}` resolve in `Typikon Coded` `v4.5` mirrors.",
        f"- **`Shared_Lexicon` Lineage**: `{bsl.get('total_upstream_artifacts', 'N/A')}` tracked upstream files (`ingested_at_utc={bsl.get('ingested_at_utc', 'N/A')}`); atomic corpus SHA-256 matches vs `Translation v5.0.0`: `{bsl.get('atomic_corpus_sha_matches_tr_v5', 'N/A')}` matched, `{bsl.get('atomic_corpus_sha_mismatches_tr_v5', 'N/A')}` mismatched; SQLite `stage1a_units={bsl.get('sqlite_table_counts', {}).get('stage1a_units', 'N/A')}`, `hub_slot_aliases={bsl.get('sqlite_table_counts', {}).get('hub_slot_aliases', 'N/A')}`.",
        "",
        "## 3. `universal_corpus_extractor.py` Root-Cause Forensics",
        "",
        f"- **Binary Language Assumption (`L{anc.get('classify_alignment_anchor')}`)**: `classify_alignment_anchor(txt, is_slavonic: bool)` lacks Ukrainian (`uk`), Russian (`ru`), Polytonic Greek (`grc`), and Latin (`la`) anchor matchers.",
        f"- **Non-UGCC Role Tag Blindspot (`L{anc.get('heirmos_only_role_tag')}`)**: English matcher checks `\"heirmos\" in plain` only, leaving canonical UGCC `\"Irmos\"` untagged.",
        f"- **Permissive NW Pairing (`L{anc.get('pair_score')}`)**: Flat `BODY+BODY = +28` (+10 length bonus) overwhelms `gap = -12`, forcing silent wrong-pair `NW_DIRECT` emissions whenever paragraph counts diverge by `>= 1`.",
        f"- **Proportional Window Slip (`L{anc.get('windowed_proportional_slice')}`)**: `win_e = 28` proportional slicing on large synthetic leaves propagates any early offset shift across the entire remainder of the part.",
        "",
        "## 4. SME-02 Native Gemini Vision Scan Arbitrations",
        "",
    ]

    verdicts = report.get("sme02_vision_arbitrations") or []
    if verdicts:
        lines.append("| Monument | Scan Image | Visual Finding | Arbitration Verdict |")
        lines.append("| :--- | :--- | :--- | :--- |")
        for v in verdicts:
            lines.append(f"| `{v['monument_id']}` | `{v['scan_path']}` | {v['finding']} | **{v['verdict']}** |")
    else:
        lines.append("_No SME-02 scan arbitrations recorded in this CLI pass._")

    lines.extend([
        "",
        "## 5. Complete Monument Classification Matrix",
        "",
        "| Monument ID | Lang | Units | Unaligned % | S1–S3 Drift % | S4 Shift % | S4 Runs >=3 | Eng/Src Ratio | Heirmos Hits | Scans | Classification |",
        "| :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |",
    ])

    for m in sorted(report["monuments"], key=lambda x: (x["is_benchmark_2010_lviv"], -(x["drift"]["unaligned_pct"] if x["drift"] else -1.0), x["monument_id"])):
        d = m["drift"]
        c = m["completeness"]
        mid_lbl = f"`{m['monument_id']}`" + (" *(Benchmark)*" if m["is_benchmark_2010_lviv"] else "")
        units = f"{d['total_units']:,}" if d else "0"
        unal = f"{d['unaligned_pct']:.2f}%" if d else "N/A"
        s123 = f"{d['any_s123_drift_pct']:.2f}%" if d else "N/A"
        s4p = f"{d['s4_adjacent_shift_pct']:.2f}%" if d else "N/A"
        s4r = str(d["s4_contiguous_runs_ge3"]) if d else "0"
        rat = f"{c['eng_to_src_char_ratio']:.3f}" if c["eng_to_src_char_ratio"] is not None else "N/A"
        heir = str(d["ugcc_terminology_counts"].get("heirmos_non_ugcc", 0)) if d else "0"
        scans = str(c["scan_image_count"])
        lines.append(
            f"| {mid_lbl} | `{m['metadata']['source_language']}` | {units} | {unal} | {s123} | {s4p} | {s4r} | {rat} | {heir} | {scans} | **{m['classification']}** |"
        )

    lines.append("")
    return "\n".join(lines)


def render_v51_handoff_markdown(report: dict[str, Any]) -> str:
    s = report["non_2010_lviv_summary"]
    b02 = report["blast_radius_02l"]
    ef = report["extractor_forensics"]
    anc = ef.get("verified_line_anchors", {})

    aligner_only = [m["monument_id"] for m in report["monuments"] if not m["is_benchmark_2010_lviv"] and m["classification"] == "ALIGNER_ONLY_FIX"]
    needs_retrans = [m["monument_id"] for m in report["monuments"] if not m["is_benchmark_2010_lviv"] and m["classification"] == "NEEDS_UPSTREAM_RETRANSLATION"]
    unextracted = [m["monument_id"] for m in report["monuments"] if not m["is_benchmark_2010_lviv"] and m["classification"] == "UNEXTRACTED"]

    return "\n".join([
        "# Stage-1 -> Stage-6 Handoff: `universal_corpus_extractor.py` `v5.1.0` Section-Anchored Aligner & ID-Stability Spec",
        "",
        f"- **Generated (UTC)**: `{report['generated_at_utc']}`",
        "- **Originating Spoke**: `Typikon Coded` (Stage 1 / Plan P1)",
        "- **Consuming Stage**: `Translation` Stage 6 (Plan P2 Track A — `2010_lviv_typikon` `v5.1.0` + Monument-0-scoped extractor upgrade) & Future Legacy-Monument Remediation Epoch",
        "- **Audit Evidence**: `reports/audit_results/cross_monument_translation_audit.json` & `reports/audit_results/cross_monument_translation_audit.md`",
        "",
        "## 1. Verified Root-Cause Forensics (`Translation/scripts/universal_corpus_extractor.py`)",
        "",
        f"1. **Single-Language Anchor Classifier (`L{anc.get('classify_alignment_anchor')}`)**: `classify_alignment_anchor(txt, is_slavonic: bool)` treats all source languages as Church Slavonic (`пѣснь`, `гласъ`), failing on Ukrainian (`uk`), Russian (`ru`), Polytonic Greek (`grc`), and Latin (`la`).",
        f"2. **UGCC Terminology Blindspot (`L{anc.get('heirmos_only_role_tag')}`)**: English `role_tag` matches `\"heirmos\"` only, ignoring canonical UGCC `\"irmos\"`.",
        f"3. **Unbounded Permissive Needleman-Wunsch (`L{anc.get('align_bilingual_leaf_blocks')}`, `L{anc.get('pair_score')}`)**: `BODY+BODY` scores `+28` (+10 length bonus) vs. gap penalty `-12`, causing silent wrong-pair `NW_DIRECT` emissions whenever source/English block counts differ by `>= 1`.",
        f"4. **Proportional Window Drift (`L{anc.get('windowed_proportional_slice')}`)**: Large synthetic part-leaves (`len(e) > 60 and len(s) > 30`) slice proportional `win_e = 28` windows (`int((start_e / n_e) * n_s) - 6`), locking early paragraph-count drift into permanent cascading misalignment.",
        f"5. **Cross-Spoke `02l` ID Breakage**: `{b02.get('non_pod_missing_in_tr_v5', 'N/A')} / {b02.get('non_pod_unique_ids', 'N/A')}` (`{b02.get('non_pod_missing_in_tr_v5_pct', 'N/A')}%`) non-`POD.*` IDs in `02l_monument_ceremonial_index.json` fail to resolve against `v5.0.0` corpora because `v5.0.0` regenerated `physical_unit_id` suffixes without a migration map.",
        "",
        "## 2. Concrete `v5.1.0` Section-Anchored Aligner & ID-Stability Contract (For Stage 6 Track A)",
        "",
        "1. **Hard Structural Synchronization Barriers**: Partition each leaf/part on Markdown headings (`#`/`##`/`###`), numbered rubric/section markers (`§`, `1.2.3`, `Глава`, `Частина`, `Caput`, `Ode 1..9`), and physical folio/page tags BEFORE running local NW DP so a paragraph delta in Section A can never slip into Section B.",
        "2. **5-Language Anchor Classifier (`source_language: str`)**: Replace `is_slavonic: bool` with language-aware normalization (`cu`, `uk`, `ru`, `grc`, `la`) and accept both UGCC `irmos/irmoi` and legacy `heirmos/heirmoi` during role-tag matching.",
        "3. **Mismatch Rejection & Bounded `1:K` / `K:1` Merge-Split**: Require positive bilingual anchor/numeral or structural-barrier support when lengths diverge; never emit `NW_DIRECT` when `S1_ANCHOR_MISMATCH` + `S4_ADJACENT_SHIFT_PROOF` indicate a `±1..3` neighbor is a strictly better match.",
        "4. **Deterministic `physical_unit_id` Stability & Migration Map**: Emit `physical_unit_id_migration_map.json` alongside every `v5.1.0` corpus whenever unit numbering changes, and preserve stable section-keyed prefixes so `Typikon Coded` `02l_monument_ceremonial_index.json` and `Shared_Lexicon` shards stay `100%` referentially intact (`0` dangling IDs).",
        "5. **Mandatory Post-Extraction CI Gate (Gate 9 in `verify_publication_edition.py`)**:",
        "   - `UNALIGNED <= 5.0%` on Monument 0 (`2010_lviv_typikon`).",
        "   - `S4_ADJACENT_SHIFT_PROOF` contiguous shifted runs (`>= 3` consecutive units) == `0`.",
        "   - `0` dangling `02l_monument_ceremonial_index.json` references after `Stage 7b` sync.",
        "   - `0` non-UGCC `\"Heirmos\"`/`\"Tropar\"`/`\"Kondak\"` terms in newly translated `2010_lviv_typikon` English files.",
        "",
        "## 3. Non-`2010_lviv_typikon` Remediation Queue Breakdown (Staged Advisories Only — Out of Scope for Stage 6)",
        "",
        f"- **`ALIGNER_ONLY_FIX` (`{len(aligner_only)}` monuments — `$0` re-translation, fixable by `v5.1.0` aligner rerun)**:",
        "  " + (", ".join(f"`{m}`" for m in aligner_only) if aligner_only else "_None_"),
        f"- **`NEEDS_UPSTREAM_RETRANSLATION` (`{len(needs_retrans)}` monuments — requires English completeness repair before `v5.1.0`)**:",
        "  " + (", ".join(f"`{m}`" for m in needs_retrans) if needs_retrans else "_None_"),
        f"- **`UNEXTRACTED` (`{len(unextracted)}` monuments)**:",
        "  " + (", ".join(f"`{m}`" for m in unextracted) if unextracted else "_None_"),
        f"- **Aggregate Non-`2010_lviv` Drift Baseline**: `{s['unaligned_units']:,} / {s['total_units']:,}` (`{s['unaligned_pct']}%`) `UNALIGNED`, `{s['s4_adjacent_shift_units']:,} / {s['paired_units']:,}` (`{s['s4_adjacent_shift_pct']}%`) `S4_ADJACENT_SHIFT_PROOF`, `{s['s4_contiguous_runs_ge3']}` contiguous shifted runs `>= 3`.",
        "",
    ])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cross-Monument Translation & Structural Alignment Audit CLI (Read-Only).")
    parser.add_argument("--monuments", nargs="*", default=None, help="Optional subset of monument IDs to audit.")
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--handoff-md", type=Path, default=DEFAULT_HANDOFF_MD)
    parser.add_argument("--vision-verdicts-json", type=Path, default=None, help="Optional JSON file of SME-02 vision arbitrations.")
    parser.add_argument("--dry-run", action="store_true", help="Run audit and print summary without writing report files.")
    args = parser.parse_args(argv)

    vision_verdicts: list[dict[str, Any]] = []
    if args.vision_verdicts_json and args.vision_verdicts_json.exists():
        vision_verdicts = json.loads(args.vision_verdicts_json.read_text(encoding="utf-8"))

    m_filter = set(args.monuments) if args.monuments else None
    report = run_audit(monument_filter=m_filter, vision_verdicts=vision_verdicts)

    if not args.dry_run:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_md.parent.mkdir(parents=True, exist_ok=True)
        args.handoff_md.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        args.output_md.write_text(render_markdown_report(report), encoding="utf-8")
        args.handoff_md.write_text(render_v51_handoff_markdown(report), encoding="utf-8")

    s = report["non_2010_lviv_summary"]
    print(
        f"Audited {report['scope']['total_audited_monuments']} monuments "
        f"({s['monuments_total']} non-2010_lviv): "
        f"{s['total_units']} units, {s['unaligned_units']} UNALIGNED ({s['unaligned_pct']}%), "
        f"{s['s4_adjacent_shift_units']} S4-shifted ({s['s4_adjacent_shift_pct']}%), "
        f"{s['s4_contiguous_runs_ge3']} contiguous runs>=3, "
        f"classes={s['classification_counts']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
