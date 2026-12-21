#!/usr/bin/env python3
"""
Seam-1 (Open Gap #3) Deterministic UKR->ENG Translation Fidelity & Packaging Audit CLI.

Performs read-only structural, numerical, footnote, terminology, mirror-truncation (D8a),
and atomic-corpus Needleman-Wunsch alignment (D8b) verification of the 2010 Lviv Typikon
English files against the authoritative Ukrainian 2010 Lviv Typikon corpus.

Zero mutations to source monuments, readable_parts/, json_db/, or engine/.
"""

from __future__ import annotations

import argparse
import collections
import difflib
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROJECTS_ROOT = PROJECT_ROOT.parent

UKR_MON_DIR = PROJECTS_ROOT / "Translation" / "Liturgical Monuments" / "2010_lviv_typikon"
UKR_TXT_DIR = UKR_MON_DIR / "Ukrainian TXTs"
UKR_DOC_PATH = UKR_MON_DIR / "Ukrainian Original" / "Typyk UHKC(укр).doc"
UKR_IMG_DIR = UKR_MON_DIR / "Source Text" / "images"

ENG_MON_DIR = PROJECT_ROOT / "Data" / "Service Books" / "Typikon" / "Monuments" / "2010_Lviv_Typikon"
ENG_READ_DIR = PROJECT_ROOT / "Data" / "Service Books" / "Typikon" / "readable_parts"
FOIL_1899_DIR = PROJECT_ROOT / "Data" / "Service Books" / "Typikon" / "Monuments" / "1899_Dolnytsky_Typikon"

ATOMIC_CORPUS_PATH = ENG_MON_DIR / "2010_lviv_typikon_atomic_corpus.json"
CEREMONIAL_INDEX_PATH = PROJECT_ROOT / "json_db" / "02l_monument_ceremonial_index.json"
DEFAULT_OUTPUT_JSON = PROJECT_ROOT / "reports" / "audit_results" / "seam1_structural_candidates.json"

PART_SPECS = [
    ("intro", "Intro.txt", "Final_Dolnytsky_intro.md", "1899_dolnytsky_part0_intro_and_toc.md"),
    ("part1", "Part 1.txt", "Final_Dolnytsky_part1_structure.md", "1899_dolnytsky_part1_general_order.md"),
    ("part2", "Part 2.txt", "Final_Dolnytsky_part2_general_rubrics.md", "1899_dolnytsky_part2_general_rubrics.md"),
    ("part3", "Part 3.txt", "Final_Dolnytsky_part3_menaion.md", "1899_dolnytsky_part3_menaion.md"),
    ("part4", "Part 4.txt", "Final_Dolnytsky_part4_triodion.md", "1899_dolnytsky_part4_triodion.md"),
    ("part5", "Part 5.txt", "Final_Dolnytsky_part5_temple.md", "1899_dolnytsky_part5_temple.md"),
    ("appendix", "Appendix.txt", "Final_Dolnytsky_appendix.md", None),
    ("footnotes", "Footnotes.txt", "Final_footnotes.md", "1899_dolnytsky_footnotes.md"),
]

CYR_RE = re.compile(r"[\u0400-\u04FF]")
FN_REF_RE = re.compile(r"\[\^(\d+)\](?!:)")
FN_DEF_RE = re.compile(r"^\[\^(\d+)\]:", re.M)
ARABIC_NUM_RE = re.compile(r"\b\d+\b")

# Bilingual anchor pairs for NW alignment verification (D8b)
BILINGUAL_ANCHORS: list[tuple[str, re.Pattern[str], re.Pattern[str]]] = [
    ("vespers", re.compile(r"вечірн|вечерн", re.I), re.compile(r"\bvespers\b", re.I)),
    ("matins", re.compile(r"утрен", re.I), re.compile(r"\bmatins\b", re.I)),
    ("compline", re.compile(r"повечір", re.I), re.compile(r"\bcompline\b", re.I)),
    ("midnight", re.compile(r"північн", re.I), re.compile(r"\bmidnight\b", re.I)),
    ("liturgy", re.compile(r"літург", re.I), re.compile(r"\bliturgy\b", re.I)),
    ("presanctified", re.compile(r"напередосвяч", re.I), re.compile(r"\bpresanctified\b", re.I)),
    ("kathisma", re.compile(r"катизм", re.I), re.compile(r"\bkathism", re.I)),
    ("stichera", re.compile(r"стихир", re.I), re.compile(r"\bsticher", re.I)),
    ("aposticha", re.compile(r"стиховн", re.I), re.compile(r"\baposticha\b", re.I)),
    ("troparion", re.compile(r"тропар", re.I), re.compile(r"\btropar", re.I)),
    ("kontakion", re.compile(r"кондак", re.I), re.compile(r"\bkontak", re.I)),
    ("canon", re.compile(r"канон", re.I), re.compile(r"\bcanon\b", re.I)),
    ("ode", re.compile(r"пісн", re.I), re.compile(r"\bode\b|\bcanticle\b", re.I)),
    ("katavasia", re.compile(r"катавас", re.I), re.compile(r"\bkatavas", re.I)),
    ("theotokion", re.compile(r"богородичн", re.I), re.compile(r"\btheotok", re.I)),
    ("prokimenon", re.compile(r"прокімен", re.I), re.compile(r"\bprok[ie]men", re.I)),
    ("dismissal", re.compile(r"відпуст", re.I), re.compile(r"\bdismissal\b", re.I)),
    ("hypakoe", re.compile(r"іпако", re.I), re.compile(r"\bhypakoe\b", re.I)),
    ("polyeleos", re.compile(r"полієле|полі\s*єле", re.I), re.compile(r"\bpolyeleos\b", re.I)),
    ("vigil", re.compile(r"всенічн", re.I), re.compile(r"\bvigil\b", re.I)),
    ("fast", re.compile(r"піст|пост[уі]|загальниц|м['’]яс|набіл", re.I), re.compile(r"\bfast|\babstinen|\bmeat\b|\bdairy\b|\bcompact\b", re.I)),
    ("litiya", re.compile(r"літі[їяю]", re.I), re.compile(r"\blitiya\b|\blitia\b", re.I)),
    ("censing", re.compile(r"кади|кадін", re.I), re.compile(r"\bcens", re.I)),
    ("doors", re.compile(r"царськ\w*\s+врат|свят\w*\s+двер", re.I), re.compile(r"\bholy\s+doors\b|\broyal\s+doors\b", re.I)),
]

# Terminology / Latinization / UGCC watch patterns (D7)
D7_ENG_WATCH_PATTERNS: dict[str, re.Pattern[str]] = {
    "heirmos_vs_irmos": re.compile(r"\bheirm(?:os|oi|ologion)\b", re.I),
    "irmos_canonical": re.compile(r"\birm(?:os|oi|ologion)\b", re.I),
    "anthologion_vs_trefologion": re.compile(r"\banthologion\b", re.I),
    "trefologion_canonical": re.compile(r"\btrefologion\b|\btrephologion\b", re.I),
    "monstrance_latinism": re.compile(r"\bmonstrance\b", re.I),
    "dalmatic_latinism": re.compile(r"\bdalmatic\b", re.I),
    "host_latinism": re.compile(r"\b(?:sacred\s+)?host\b", re.I),
    "tabernacle_latinism": re.compile(r"\btabernacle\b", re.I),
    "adoration_latinism": re.compile(r"\badoration\b", re.I),
    "benediction_latinism": re.compile(r"\bbenediction\b", re.I),
    "sacristy_term": re.compile(r"\bsacristy\b", re.I),
    "sluzhebnik_preserved": re.compile(r"\bsluzhebnik\b", re.I),
    "tserkovne_oko_preserved": re.compile(r"\btserkovne\s+oko\b", re.I),
    "chasoslovets_preserved": re.compile(r"\bchasoslovets\b", re.I),
    "horologion_term": re.compile(r"\bhorologion\b", re.I),
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def file_stats(path: Path | None) -> dict[str, Any]:
    if path is None or not path.exists():
        return {"exists": False, "path": str(path) if path else None}
    raw = path.read_bytes()
    txt = raw.decode("utf-8", errors="replace")
    return {
        "exists": True,
        "path": str(path.relative_to(PROJECTS_ROOT)).replace("\\", "/"),
        "bytes": len(raw),
        "chars": len(txt),
        "lines": txt.count("\n") + (1 if txt and not txt.endswith("\n") else 0),
        "cyrillic_chars": len(CYR_RE.findall(txt)),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


def scan_ukr_print_anomalies(part_key: str, ukr_lines: list[str]) -> list[dict[str, Any]]:
    """Detect deterministic Ukrainian OCR/print anomalies (D6 candidates)."""
    anomalies: list[dict[str, Any]] = []
    for idx, line in enumerate(ukr_lines, start=1):
        # Known odd/even tone typo pattern like "1-й, 3-й, 6-й, 9-й" or tone > 8
        if re.search(r"(?:непарн|парн).{0,40}9-й", line, re.I):
            anomalies.append({
                "part": part_key,
                "ukr_line": idx,
                "type": "IMPOSSIBLE_TONE_NUMBER_GT_8",
                "snippet": line.strip()[:220],
            })
        if re.search(r"голос\w*\s+(?:9|10)\b|\b9-й\s+голос", line, re.I):
            anomalies.append({
                "part": part_key,
                "ukr_line": idx,
                "type": "TONE_GT_8",
                "snippet": line.strip()[:220],
            })
        # Stray OCR latin characters inside Cyrillic words
        for m in re.finditer(r"[\u0400-\u04FF]+[A-Za-z]+[\u0400-\u04FF]+", line):
            anomalies.append({
                "part": part_key,
                "ukr_line": idx,
                "type": "MIXED_SCRIPT_OCR_ARTIFACT",
                "snippet": m.group(0),
            })
    return anomalies


def extract_ukr_footnote_ids(fn_text: str) -> dict[str, Any]:
    """Extract footnote entries from Ukrainian TXTs/Footnotes.txt."""
    # Footnotes.txt uses bracketed [N] or leading N. lines; inspect both
    bracket_nums = [int(m.group(1)) for m in re.finditer(r"(?m)^\s*\[(\d+)\]", fn_text)]
    dot_nums = [int(m.group(1)) for m in re.finditer(r"(?m)^\s*(\d+)\.\s+", fn_text)]
    paren_nums = [int(m.group(1)) for m in re.finditer(r"(?m)^\s*(\d+)\)\s+", fn_text)]
    # Pick dominant numbering format
    candidates = [("bracket", bracket_nums), ("dot", dot_nums), ("paren", paren_nums)]
    fmt, nums = max(candidates, key=lambda x: len(x[1]))
    # Also detect inline [N] references if entries are paragraph-joined
    all_bracket = [int(m.group(1)) for m in re.finditer(r"\[(\d{1,3})\]", fn_text)]
    if len(nums) < 500 and len(all_bracket) >= 500:
        fmt = "inline_bracket"
        nums = all_bracket
    counts = collections.Counter(nums)
    return {
        "detected_format": fmt,
        "total_matches": len(nums),
        "unique_count": len(counts),
        "min_id": min(nums) if nums else None,
        "max_id": max(nums) if nums else None,
        "duplicates": sorted(k for k, v in counts.items() if v > 1)[:30],
        "ids_set": set(nums),
    }


def audit_footnotes(body_texts: dict[str, str], eng_fn_text: str, ukr_fn_text: str) -> dict[str, Any]:
    body_refs: dict[str, list[int]] = {}
    all_body_refs: list[int] = []
    for k, txt in body_texts.items():
        refs = [int(m.group(1)) for m in FN_REF_RE.finditer(txt)]
        body_refs[k] = refs
        all_body_refs.extend(refs)

    eng_defs = [int(m.group(1)) for m in FN_DEF_RE.finditer(eng_fn_text)]
    ukr_info = extract_ukr_footnote_ids(ukr_fn_text)

    body_set = set(all_body_refs)
    def_set = set(eng_defs)
    ukr_set = ukr_info.pop("ids_set")

    expected = set(range(1, max(max(def_set, default=0), max(body_set, default=0)) + 1))
    # Check out-of-order refs inside each part
    non_monotonic: dict[str, list[tuple[int, int]]] = {}
    for k, refs in body_refs.items():
        bad = []
        for a, b in zip(refs, refs[1:]):
            if b < a:
                bad.append((a, b))
        if bad:
            non_monotonic[k] = bad[:25]

    return {
        "eng_body_total_refs": len(all_body_refs),
        "eng_body_unique_refs": len(body_set),
        "eng_body_refs_per_part": {
            k: {
                "count": len(v),
                "min": min(v) if v else None,
                "max": max(v) if v else None,
            }
            for k, v in body_refs.items()
        },
        "eng_defs_total": len(eng_defs),
        "eng_defs_unique": len(def_set),
        "ukr_footnotes_parsed": ukr_info,
        "refs_without_eng_def": sorted(body_set - def_set),
        "eng_defs_without_body_ref": sorted(def_set - body_set),
        "missing_from_sequence_in_eng_defs": sorted(expected - def_set),
        "missing_from_sequence_in_ukr": sorted((expected - ukr_set))[:50] if ukr_set else [],
        "missing_from_sequence_in_ukr_count": len(expected - ukr_set) if ukr_set else None,
        "eng_body_duplicate_refs": sorted(k for k, v in collections.Counter(all_body_refs).items() if v > 1),
        "non_monotonic_refs_per_part": non_monotonic,
    }


def audit_part_metrics(part_key: str, ukr_txt: str, eng_txt: str) -> dict[str, Any]:
    ukr_lines = ukr_txt.splitlines()
    eng_lines = eng_txt.splitlines()

    # Count bilingual anchor frequencies in both texts
    anchor_parity: dict[str, dict[str, Any]] = {}
    for name, u_re, e_re in BILINGUAL_ANCHORS:
        u_cnt = len(u_re.findall(ukr_txt))
        e_cnt = len(e_re.findall(eng_txt))
        ratio = round(e_cnt / u_cnt, 3) if u_cnt else (None if e_cnt == 0 else 999.0)
        anchor_parity[name] = {"ukr": u_cnt, "eng": e_cnt, "ratio": ratio}

    # Count key rubric numbers (stichera/canon counts, tones, etc.)
    ukr_nums = collections.Counter(ARABIC_NUM_RE.findall(ukr_txt))
    # Strip footnote markers [^N] and markdown heading prefixes like 3.4.8 before counting ENG numbers
    eng_clean = FN_REF_RE.sub("", eng_txt)
    eng_clean = re.sub(r"^\s*#{1,4}\s+\d+(?:\.\d+)*\s+", "", eng_clean, flags=re.M)
    eng_nums = collections.Counter(ARABIC_NUM_RE.findall(eng_clean))

    key_numbers = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "12", "14", "17", "19", "20"]
    num_parity = {
        n: {
            "ukr": ukr_nums.get(n, 0),
            "eng": eng_nums.get(n, 0),
            "delta": eng_nums.get(n, 0) - ukr_nums.get(n, 0),
        }
        for n in key_numbers
    }

    # D7 terminology watch counts in English
    d7_counts = {k: len(rx.findall(eng_txt)) for k, rx in D7_ENG_WATCH_PATTERNS.items()}

    # Structural counts
    ukr_notes = len(re.findall(r"(?im)^\s*примітк", ukr_txt))
    eng_notes = len(re.findall(r"(?im)^\s*(?:>\s*)?\*{0,2}(?:preliminary\s+)?note\b", eng_txt))
    ukr_num_items = len(re.findall(r"(?m)^\s*\d+\.\s+", ukr_txt))
    eng_num_items = len(re.findall(r"(?m)^\s*\d+\.\s+", eng_txt))
    ukr_sub_bullets = len(re.findall(r"(?m)^\s*[-–—•]\s+", ukr_txt))
    eng_sub_bullets = len(re.findall(r"(?m)^\s*[\*\-]\s+", eng_txt))
    eng_headings = [
        {"line": i, "text": ln.strip()}
        for i, ln in enumerate(eng_lines, start=1)
        if re.match(r"^#{1,3}\s+", ln)
    ]

    return {
        "ukr_chars": len(ukr_txt),
        "eng_chars": len(eng_txt),
        "eng_to_ukr_char_ratio": round(len(eng_txt) / max(len(ukr_txt), 1), 3),
        "ukr_lines": len(ukr_lines),
        "eng_lines": len(eng_lines),
        "ukr_numbered_items": ukr_num_items,
        "eng_numbered_items": eng_num_items,
        "ukr_sub_bullets": ukr_sub_bullets,
        "eng_sub_bullets": eng_sub_bullets,
        "ukr_notes_headings": ukr_notes,
        "eng_notes_headings": eng_notes,
        "eng_headings_count": len(eng_headings),
        "eng_headings_sample": eng_headings[:25],
        "anchor_parity": anchor_parity,
        "key_number_parity": num_parity,
        "d7_terminology_counts": d7_counts,
        "d6_ukr_anomalies": scan_ukr_print_anomalies(part_key, ukr_lines),
    }


def audit_readable_parts_drift() -> dict[str, Any]:
    """D8a: Quantify truncation/drift of Data/Service Books/Typikon/readable_parts vs Monuments."""
    comparisons: list[dict[str, Any]] = []
    for part_key, _, eng_fn, _ in PART_SPECS:
        mon_p = ENG_MON_DIR / eng_fn
        read_p = ENG_READ_DIR / eng_fn
        if not mon_p.exists() or not read_p.exists():
            comparisons.append({
                "part": part_key,
                "file": eng_fn,
                "monument_exists": mon_p.exists(),
                "readable_exists": read_p.exists(),
            })
            continue
        mon_txt = mon_p.read_text(encoding="utf-8")
        read_txt = read_p.read_text(encoding="utf-8")
        mon_headings = [ln.strip() for ln in mon_txt.splitlines() if re.match(r"^#{1,3}\s+", ln)]
        read_headings = [ln.strip() for ln in read_txt.splitlines() if re.match(r"^#{1,3}\s+", ln)]
        mon_h_norm = {re.sub(r"^#+\s*", "", h).strip().lower(): h for h in mon_headings}
        read_h_norm = {re.sub(r"^#+\s*", "", h).strip().lower(): h for h in read_headings}
        missing_headings = [mon_h_norm[k] for k in mon_h_norm if k not in read_h_norm]

        mon_fns = set(FN_REF_RE.findall(mon_txt))
        read_fns = set(FN_REF_RE.findall(read_txt))
        dropped_fns = sorted((mon_fns - read_fns), key=int)

        mon_b = mon_p.stat().st_size
        read_b = read_p.stat().st_size
        delta_b = read_b - mon_b
        delta_pct = round(100.0 * delta_b / max(mon_b, 1), 2)

        # Find largest contiguous deleted blocks (Monuments -> readable_parts)
        mon_lines = mon_txt.splitlines()
        read_lines = read_txt.splitlines()
        sm = difflib.SequenceMatcher(None, mon_lines, read_lines, autojunk=False)
        dropped_blocks = []
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag in ("delete", "replace") and (i2 - i1) >= 10:
                dropped_chars = sum(len(x) for x in mon_lines[i1:i2])
                kept_chars = sum(len(x) for x in read_lines[j1:j2])
                if dropped_chars - kept_chars >= 500:
                    dropped_blocks.append({
                        "mon_lines": f"{i1 + 1}-{i2}",
                        "read_lines": f"{j1 + 1}-{j2}",
                        "mon_line_count": i2 - i1,
                        "read_line_count": j2 - j1,
                        "net_chars_lost": dropped_chars - kept_chars,
                        "first_dropped_line": mon_lines[i1][:140],
                    })

        comparisons.append({
            "part": part_key,
            "file": eng_fn,
            "monument_bytes": mon_b,
            "readable_bytes": read_b,
            "byte_delta": delta_b,
            "byte_delta_pct": delta_pct,
            "monument_lines": len(mon_lines),
            "readable_lines": len(read_lines),
            "sha256_match": sha256_file(mon_p) == sha256_file(read_p),
            "missing_headings_count": len(missing_headings),
            "missing_headings_sample": missing_headings[:20],
            "dropped_footnote_refs_count": len(dropped_fns),
            "dropped_footnote_refs_sample": dropped_fns[:20],
            "major_dropped_blocks_count": len(dropped_blocks),
            "major_dropped_blocks": dropped_blocks[:15],
        })

    # Find live codebase references to readable_parts
    code_refs: list[dict[str, Any]] = []
    for folder in ("engine", "digest", "json_db", "scripts", "tests"):
        base = PROJECT_ROOT / folder
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file() or "__pycache__" in p.parts:
                continue
            if p.suffix not in (".py", ".json", ".md"):
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore")
            if "readable_parts" in txt:
                code_refs.append({
                    "file": str(p.relative_to(PROJECT_ROOT)).replace("\\", "/"),
                    "occurrences": txt.count("readable_parts"),
                })

    return {
        "file_comparisons": comparisons,
        "live_codebase_references_to_readable_parts": code_refs,
    }


def score_unit_alignment(ukr: str, eng: str) -> dict[str, Any]:
    """Heuristic check for gross Needleman-Wunsch misalignment in atomic_corpus units."""
    u_anchors = {name for name, u_re, _ in BILINGUAL_ANCHORS if u_re.search(ukr)}
    e_anchors = {name for name, _, e_re in BILINGUAL_ANCHORS if e_re.search(eng)}
    u_nums = set(ARABIC_NUM_RE.findall(ukr))
    e_nums = set(ARABIC_NUM_RE.findall(FN_REF_RE.sub("", eng)))

    anchor_overlap = len(u_anchors & e_anchors)
    anchor_union = len(u_anchors | e_anchors)
    anchor_jaccard = (anchor_overlap / anchor_union) if anchor_union else None

    num_overlap = len(u_nums & e_nums)
    num_union = len(u_nums | e_nums)
    num_jaccard = (num_overlap / num_union) if num_union else None

    len_ratio = len(eng) / max(len(ukr), 1)
    suspicious = False
    reasons = []
    if anchor_union >= 2 and anchor_overlap == 0:
        suspicious = True
        reasons.append("ZERO_LITURGICAL_ANCHOR_OVERLAP")
    if num_union >= 2 and num_overlap == 0 and (len(u_nums) >= 1 and len(e_nums) >= 1):
        suspicious = True
        reasons.append("ZERO_NUMERAL_OVERLAP")
    if len(ukr) >= 40 and (len_ratio < 0.25 or len_ratio > 4.5):
        suspicious = True
        reasons.append(f"EXTREME_LEN_RATIO_{len_ratio:.2f}")

    return {
        "suspicious": suspicious,
        "reasons": reasons,
        "anchor_jaccard": round(anchor_jaccard, 3) if anchor_jaccard is not None else None,
        "num_jaccard": round(num_jaccard, 3) if num_jaccard is not None else None,
        "len_ratio": round(len_ratio, 3),
    }


def audit_atomic_corpus_alignment() -> dict[str, Any]:
    """D8b: Quantify 2010_lviv_typikon_atomic_corpus.json NW misalignment + 02l index impact."""
    ac = json.loads(ATOMIC_CORPUS_PATH.read_text(encoding="utf-8"))
    units = ac.get("units", [])
    by_id = {u.get("physical_unit_id"): u for u in units}

    method_counts = collections.Counter(u.get("alignment_method") for u in units)
    cohort_stats: dict[str, dict[str, int]] = collections.defaultdict(lambda: collections.Counter())

    paired_checked = 0
    paired_suspicious = 0
    suspicious_samples: list[dict[str, Any]] = []

    for u in units:
        coh = str(u.get("cohort"))
        meth = u.get("alignment_method") or "UNKNOWN"
        cohort_stats[coh]["total"] += 1
        cohort_stats[coh][meth] += 1

        ukr = (u.get("verbatim_source_text") or "").strip()
        eng = (u.get("english_text") or "").strip()
        if ukr and eng and CYR_RE.search(ukr):
            paired_checked += 1
            sc = score_unit_alignment(ukr, eng)
            if sc["suspicious"]:
                paired_suspicious += 1
                cohort_stats[coh]["suspicious_misaligned"] += 1
                if len(suspicious_samples) < 25:
                    suspicious_samples.append({
                        "unit_id": u.get("physical_unit_id"),
                        "cohort": u.get("cohort"),
                        "alignment_method": meth,
                        "reasons": sc["reasons"],
                        "ukr_snippet": ukr[:160],
                        "eng_snippet": eng[:160],
                    })

    # Audit json_db/02l_monument_ceremonial_index.json references to 2010_lviv_typikon
    ceremonial_refs: list[str] = []
    if CEREMONIAL_INDEX_PATH.exists():
        c_txt = CEREMONIAL_INDEX_PATH.read_text(encoding="utf-8")
        ceremonial_refs = sorted(set(re.findall(r"TYP\.2010_LVIV_TYPIKON\.[A-Z0-9._]+", c_txt)))

    cerem_unaligned = 0
    cerem_suspicious = 0
    cerem_missing = 0
    cerem_samples: list[dict[str, Any]] = []
    for uid in ceremonial_refs:
        u = by_id.get(uid)
        if not u:
            cerem_missing += 1
            continue
        meth = u.get("alignment_method")
        ukr = (u.get("verbatim_source_text") or "").strip()
        eng = (u.get("english_text") or "").strip()
        if meth == "UNALIGNED" or not ukr:
            cerem_unaligned += 1
        else:
            sc = score_unit_alignment(ukr, eng)
            if sc["suspicious"]:
                cerem_suspicious += 1
                if len(cerem_samples) < 15:
                    cerem_samples.append({
                        "unit_id": uid,
                        "alignment_method": meth,
                        "reasons": sc["reasons"],
                        "ukr_snippet": ukr[:140],
                        "eng_snippet": eng[:140],
                    })

    return {
        "total_units": len(units),
        "google_model_epoch": ac.get("google_model_epoch"),
        "alignment_method_counts": dict(method_counts),
        "paired_cyrillic_units_checked": paired_checked,
        "paired_suspicious_misaligned_count": paired_suspicious,
        "paired_suspicious_misaligned_pct": round(100.0 * paired_suspicious / max(paired_checked, 1), 2),
        "cohort_breakdown": {k: dict(v) for k, v in sorted(cohort_stats.items(), key=lambda x: int(x[0]) if x[0].isdigit() else 999)},
        "suspicious_samples": suspicious_samples,
        "ceremonial_index_02l_audit": {
            "unique_2010_lviv_unit_ids_referenced": len(ceremonial_refs),
            "missing_in_corpus": cerem_missing,
            "unaligned_in_corpus": cerem_unaligned,
            "suspicious_misaligned_in_corpus": cerem_suspicious,
            "suspicious_samples": cerem_samples,
        },
    }


def compute_wave2_chunk_map() -> list[dict[str, Any]]:
    """Compute exact 100%-coverage line boundaries for all 12 Wave 2A/2B/2C subagent chunks."""
    def find_line(path: Path, pattern: str) -> int | None:
        rx = re.compile(pattern, re.I)
        for i, ln in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if rx.search(ln):
                return i
        return None

    def line_count(path: Path) -> int:
        return len(path.read_text(encoding="utf-8").splitlines())

    p3_ukr = UKR_TXT_DIR / "Part 3.txt"
    p3_eng = ENG_MON_DIR / "Final_Dolnytsky_part3_menaion.md"
    p4_ukr = UKR_TXT_DIR / "Part 4.txt"
    p4_eng = ENG_MON_DIR / "Final_Dolnytsky_part4_triodion.md"
    app_ukr = UKR_TXT_DIR / "Appendix.txt"
    app_eng = ENG_MON_DIR / "Final_Dolnytsky_appendix.md"
    fn_ukr = UKR_TXT_DIR / "Footnotes.txt"
    fn_eng = ENG_MON_DIR / "Final_footnotes.md"

    # Exact split markers (verified against actual body headings, skipping TOC entries)
    def find_line_after(path: Path, pattern: str, min_line: int = 1) -> int | None:
        rx = re.compile(pattern, re.I)
        for i, ln in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if i >= min_line and rx.search(ln):
                return i
        return None

    p3_dec_u = find_line(p3_ukr, r"^\s*ГРУДЕНЬ\b")
    p3_feb_u = find_line(p3_ukr, r"^\s*ЛЮТИЙ\b")
    p3_dec_e = find_line(p3_eng, r"^##\s+3\.4\s+December")
    p3_feb_e = find_line(p3_eng, r"^##\s+3\.6\s+February")

    p4_flow_u = find_line_after(p4_ukr, r"КВІТНА\s+ТРІОДЬ|ТРІОДЬ\s+ЦВІТНА|ЦВІТНА\s+ТРІОДЬ", min_line=400)
    p4_flow_e = find_line(p4_eng, r"^##\s+4\.2\b")

    app_mid_u = find_line_after(app_ukr, r"УСТАВ\s+БОЖЕСТВЕННОЇ\s+ЛІТУРГІЇ|БОЖЕСТВЕННА\s+ЛІТУРГІЯ|ЛІТУРГІЇ\s+СВ\.\s*ІВАНА", min_line=250)
    app_mid_e = find_line_after(app_eng, r"^##\s+Rubrics?\s+of\s+the\s+Divine\s+Liturgy|^##\s+Divine\s+Liturgy", min_line=200)

    fn_400_u = find_line_after(fn_ukr, r"^\s*400\b", min_line=350) or 404
    fn_400_e = find_line(fn_eng, r"^\[\^400\]:")

    return [
        {
            "wave": "2A", "chunk_id": "W2A-1_intro_part1",
            "ukr_ranges": [
                {"file": "Intro.txt", "start": 1, "end": line_count(UKR_TXT_DIR / "Intro.txt")},
                {"file": "Part 1.txt", "start": 1, "end": line_count(UKR_TXT_DIR / "Part 1.txt")},
            ],
            "eng_ranges": [
                {"file": "Final_Dolnytsky_intro.md", "start": 1, "end": line_count(ENG_MON_DIR / "Final_Dolnytsky_intro.md")},
                {"file": "Final_Dolnytsky_part1_structure.md", "start": 1, "end": line_count(ENG_MON_DIR / "Final_Dolnytsky_part1_structure.md")},
            ],
        },
        {
            "wave": "2A", "chunk_id": "W2A-2_part2_general",
            "ukr_ranges": [{"file": "Part 2.txt", "start": 1, "end": line_count(UKR_TXT_DIR / "Part 2.txt")}],
            "eng_ranges": [{"file": "Final_Dolnytsky_part2_general_rubrics.md", "start": 1, "end": line_count(ENG_MON_DIR / "Final_Dolnytsky_part2_general_rubrics.md")}],
        },
        {
            "wave": "2A", "chunk_id": "W2A-3_part4a_lenten_triodion",
            "ukr_ranges": [{"file": "Part 4.txt", "start": 1, "end": (p4_flow_u - 1) if p4_flow_u else line_count(p4_ukr) // 2}],
            "eng_ranges": [{"file": "Final_Dolnytsky_part4_triodion.md", "start": 1, "end": (p4_flow_e - 1) if p4_flow_e else line_count(p4_eng) // 2}],
        },
        {
            "wave": "2A", "chunk_id": "W2A-4_part4b_flowery_triodion",
            "ukr_ranges": [{"file": "Part 4.txt", "start": p4_flow_u or (line_count(p4_ukr) // 2 + 1), "end": line_count(p4_ukr)}],
            "eng_ranges": [{"file": "Final_Dolnytsky_part4_triodion.md", "start": p4_flow_e or (line_count(p4_eng) // 2 + 1), "end": line_count(p4_eng)}],
        },
        {
            "wave": "2B", "chunk_id": "W2B-1_part3a_menaion_sep_nov",
            "ukr_ranges": [{"file": "Part 3.txt", "start": 1, "end": (p3_dec_u - 1) if p3_dec_u else line_count(p3_ukr) // 3}],
            "eng_ranges": [{"file": "Final_Dolnytsky_part3_menaion.md", "start": 1, "end": (p3_dec_e - 1) if p3_dec_e else line_count(p3_eng) // 3}],
        },
        {
            "wave": "2B", "chunk_id": "W2B-2_part3b_menaion_dec_jan",
            "ukr_ranges": [{"file": "Part 3.txt", "start": p3_dec_u or 1, "end": (p3_feb_u - 1) if p3_feb_u else 2 * line_count(p3_ukr) // 3}],
            "eng_ranges": [{"file": "Final_Dolnytsky_part3_menaion.md", "start": p3_dec_e or 1, "end": (p3_feb_e - 1) if p3_feb_e else 2 * line_count(p3_eng) // 3}],
        },
        {
            "wave": "2B", "chunk_id": "W2B-3_part3c_menaion_feb_aug",
            "ukr_ranges": [{"file": "Part 3.txt", "start": p3_feb_u or 1, "end": line_count(p3_ukr)}],
            "eng_ranges": [{"file": "Final_Dolnytsky_part3_menaion.md", "start": p3_feb_e or 1, "end": line_count(p3_eng)}],
        },
        {
            "wave": "2B", "chunk_id": "W2B-4_part5_temple_and_year_rule",
            "ukr_ranges": [{"file": "Part 5.txt", "start": 1, "end": line_count(UKR_TXT_DIR / "Part 5.txt")}],
            "eng_ranges": [{"file": "Final_Dolnytsky_part5_temple.md", "start": 1, "end": line_count(ENG_MON_DIR / "Final_Dolnytsky_part5_temple.md")}],
        },
        {
            "wave": "2C", "chunk_id": "W2C-1_appendix_part_a",
            "ukr_ranges": [{"file": "Appendix.txt", "start": 1, "end": (app_mid_u - 1) if app_mid_u else line_count(app_ukr) // 2}],
            "eng_ranges": [{"file": "Final_Dolnytsky_appendix.md", "start": 1, "end": (app_mid_e - 1) if app_mid_e else line_count(app_eng) // 2}],
        },
        {
            "wave": "2C", "chunk_id": "W2C-2_appendix_part_b",
            "ukr_ranges": [{"file": "Appendix.txt", "start": app_mid_u or (line_count(app_ukr) // 2 + 1), "end": line_count(app_ukr)}],
            "eng_ranges": [{"file": "Final_Dolnytsky_appendix.md", "start": app_mid_e or (line_count(app_eng) // 2 + 1), "end": line_count(app_eng)}],
        },
        {
            "wave": "2C", "chunk_id": "W2C-3_footnotes_1_to_399",
            "ukr_ranges": [{"file": "Footnotes.txt", "start": 1, "end": (fn_400_u - 1) if fn_400_u else line_count(fn_ukr) // 2}],
            "eng_ranges": [{"file": "Final_footnotes.md", "start": 1, "end": (fn_400_e - 1) if fn_400_e else line_count(fn_eng) // 2}],
        },
        {
            "wave": "2C", "chunk_id": "W2C-4_footnotes_400_to_785_and_glossary",
            "ukr_ranges": [{"file": "Footnotes.txt", "start": fn_400_u or (line_count(fn_ukr) // 2 + 1), "end": line_count(fn_ukr)}],
            "eng_ranges": [
                {"file": "Final_footnotes.md", "start": fn_400_e or (line_count(fn_eng) // 2 + 1), "end": line_count(fn_eng)},
                {"file": "Final_Dolnytsky_glossary.md", "start": 1, "end": line_count(ENG_MON_DIR / "Final_Dolnytsky_glossary.md")},
            ],
        },
    ]


def run_audit(output_json: Path) -> dict[str, Any]:
    provenance: dict[str, Any] = {
        "ukr_doc_master": file_stats(UKR_DOC_PATH),
        "ukr_page_scans_count": len(list(UKR_IMG_DIR.glob("*.jpg"))) if UKR_IMG_DIR.exists() else 0,
        "eng_complete_md": file_stats(ENG_MON_DIR / "2010_lviv_typikon_complete.md"),
        "eng_glossary_md": file_stats(ENG_MON_DIR / "Final_Dolnytsky_glossary.md"),
        "parts": {},
    }

    part_audits: dict[str, Any] = {}
    body_texts: dict[str, str] = {}
    eng_fn_text = ""
    ukr_fn_text = ""

    for part_key, ukr_fn, eng_fn, foil_fn in PART_SPECS:
        u_path = UKR_TXT_DIR / ukr_fn
        e_path = ENG_MON_DIR / eng_fn
        f_path = (FOIL_1899_DIR / foil_fn) if foil_fn else None

        provenance["parts"][part_key] = {
            "ukr": file_stats(u_path),
            "eng_monument": file_stats(e_path),
            "foil_1899": file_stats(f_path),
        }

        u_txt = u_path.read_text(encoding="utf-8")
        e_txt = e_path.read_text(encoding="utf-8")
        if part_key == "footnotes":
            eng_fn_text = e_txt
            ukr_fn_text = u_txt
        else:
            body_texts[part_key] = e_txt
        part_audits[part_key] = audit_part_metrics(part_key, u_txt, e_txt)

    footnote_audit = audit_footnotes(body_texts, eng_fn_text, ukr_fn_text)
    readable_drift = audit_readable_parts_drift()
    atomic_audit = audit_atomic_corpus_alignment()
    wave2_chunks = compute_wave2_chunk_map()

    report = {
        "schema_version": "1.0.0",
        "audit_id": "seam1_2010_lviv_typikon_deterministic_phase1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "provenance": provenance,
        "part_structural_audits": part_audits,
        "footnote_integrity": footnote_audit,
        "d8a_readable_parts_drift": readable_drift,
        "d8b_atomic_corpus_alignment": atomic_audit,
        "wave2_exhaustive_chunk_map": wave2_chunks,
    }

    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Seam-1 Deterministic 2010 Lviv Typikon UKR->ENG Audit")
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_JSON,
        help="Path to write JSON structural candidates report",
    )
    args = parser.parse_args()

    report = run_audit(args.output)
    print("=== SEAM-1 PHASE 1 DETERMINISTIC AUDIT COMPLETE ===")
    print(f"Output JSON: {args.output}")
    print("\n--- PART RATIOS & D7 WATCH ---")
    for k, v in report["part_structural_audits"].items():
        d7 = v["d7_terminology_counts"]
        d6_cnt = len(v["d6_ukr_anomalies"])
        print(
            f"  {k:10s}: UKR={v['ukr_chars']:7,d}c ({v['ukr_lines']:4d}L) | "
            f"ENG={v['eng_chars']:7,d}c ({v['eng_lines']:4d}L) | ratio={v['eng_to_ukr_char_ratio']:.3f} | "
            f"num_items={v['ukr_numbered_items']}/{v['eng_numbered_items']} | "
            f"Heirmos={d7['heirmos_vs_irmos']} Anthol={d7['anthologion_vs_trefologion']} "
            f"Monstr={d7['monstrance_latinism']} Dalm={d7['dalmatic_latinism']} | D6_flags={d6_cnt}"
        )

    fn = report["footnote_integrity"]
    print("\n--- FOOTNOTE INTEGRITY ---")
    print(
        f"  ENG body refs: {fn['eng_body_total_refs']} ({fn['eng_body_unique_refs']} unique) | "
        f"ENG defs: {fn['eng_defs_total']} ({fn['eng_defs_unique']} unique) | "
        f"UKR footnotes: {fn['ukr_footnotes_parsed']['unique_count']} ({fn['ukr_footnotes_parsed']['detected_format']})"
    )
    print(
        f"  Missing defs: {fn['refs_without_eng_def'][:15]} | "
        f"Orphan defs: {fn['eng_defs_without_body_ref'][:15]} | "
        f"Dup refs: {fn['eng_body_duplicate_refs'][:15]}"
    )

    print("\n--- D8a READABLE_PARTS DRIFT ---")
    for c in report["d8a_readable_parts_drift"]["file_comparisons"]:
        if "byte_delta" in c:
            print(
                f"  {c['file']:42s}: {c['monument_bytes']:7,d} -> {c['readable_bytes']:7,d} "
                f"({c['byte_delta_pct']:+6.2f}%) | missing_H={c['missing_headings_count']:3d} "
                f"| dropped_fn={c['dropped_footnote_refs_count']:3d} | major_blocks={c['major_dropped_blocks_count']:2d}"
            )

    ac = report["d8b_atomic_corpus_alignment"]
    c02l = ac["ceremonial_index_02l_audit"]
    print("\n--- D8b ATOMIC CORPUS NW ALIGNMENT ---")
    print(f"  Total units: {ac['total_units']} | Methods: {ac['alignment_method_counts']}")
    print(
        f"  Paired Cyrillic checked: {ac['paired_cyrillic_units_checked']} | "
        f"Suspicious misaligned: {ac['paired_suspicious_misaligned_count']} ({ac['paired_suspicious_misaligned_pct']}%)"
    )
    print(
        f"  02l ceremonial index refs: {c02l['unique_2010_lviv_unit_ids_referenced']} unique | "
        f"missing={c02l['missing_in_corpus']} | unaligned={c02l['unaligned_in_corpus']} | "
        f"suspicious_misaligned={c02l['suspicious_misaligned_in_corpus']}"
    )

    print("\n--- WAVE 2 EXHAUSTIVE 12-CHUNK MAP ---")
    for ch in report["wave2_exhaustive_chunk_map"]:
        u_str = ", ".join(f"{r['file']}:{r['start']}-{r['end']}" for r in ch["ukr_ranges"])
        e_str = ", ".join(f"{r['file']}:{r['start']}-{r['end']}" for r in ch["eng_ranges"])
        print(f"  {ch['chunk_id']:38s} | UKR[{u_str}] <-> ENG[{e_str}]")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
