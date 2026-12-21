# -*- coding: utf-8 -*-
"""
lint_liturgical_db.py
Dual-Recension Liturgical Database & Terminology Linter (`stamford`, `royal_doors`, `both`).

Implements:
- `--recension {stamford,royal_doors,both}` (defaults to `both` on CLI; zero-arg `run_linter()`
  remains Stamford-compatible for `server.py:1036` `/api/lint`).
- Unsplit-paragraph breath-marker spacing check (masking balanced `**bold**` / `*italic*`
  and Markdown bullets before sentence splitting, eliminating `. * ` split false positives).
- Abbreviation-safe sentence splitter (`St.`, `Sts.`, `Bl.`, `Ps.`, `vv.`, `pp.`, `Fr.`, `Ch.`,
  `cf.`, `No.`, `Spec.`, `Mel.`, and biblical book abbreviations).
- Relative `who`/`whom` excluded from `PRONOUNS`; canonical `Irmos` excluded from `DRIFT_PATTERNS`.
- `Holy Doors -> Royal Doors` enforced on primary `Royal Doors` recension (excluding explicit
  *Ordo Celebrationis* / *Sanctae Ianuae* citations) while exempting verbatim `Stamford`
  diplomatic text.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from typing import Any

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAMFORD_DB_DIR = os.path.join(
    REPO_DIR, "Data", "Service Books", "Recensions", "Stamford Divine Office", "JSON", "assets"
)
ROYAL_DOORS_DB_DIR = os.path.join(
    REPO_DIR, "Data", "Service Books", "Recensions", "Royal Doors", "JSON", "assets"
)
DB_DIR = STAMFORD_DB_DIR
AUDIT_DIR = os.path.join(REPO_DIR, "reports", "audit_results")

os.makedirs(AUDIT_DIR, exist_ok=True)

# Base Monitored Terminology Drift Patterns (shared across recensions; Irmos is canonical per GLOBAL_SYSTEM_RULES.md §5)
BASE_DRIFT_PATTERNS: dict[str, str] = {
    r"\bsamohlasen\b": "Idiomelon/Idiomela",
    r"\bpodiben\b": "Prosomoion/Prosomoia",
    r"\bleave-taking\b": "Apodosis",
    r"\bleavetaking\b": "Apodosis",
    r"\bviddannia\b": "Apodosis",
    r"\blytia\b": "Litiya",
    r"\blitia\b": "Litiya",
    r"\blity\b": "Litiya",
    r"\bprokimenon\b": "Prokeimenon",
    r"\bprokimena\b": "Prokeimena",
    r"\bexaposteilarion\b": "Exapostilarion",
    r"\bexapostolarion\b": "Exapostilarion",
    r"\bvelychannye\b": "Magnification",
    r"\bvelychannia\b": "Magnification",
    r"\bstepenna\b": "Gradual",
    r"\bplaschanitsa\b": "Shroud",
    r"\bplashchanitsa\b": "Shroud",
    r"\bvsenichne\b": "All-Night Vigil",
    r"\bpovechiria\b": "Compline",
    r"\bpivnichna\b": "Midnight Office",
    r"\bobidnytsia\b": "Typika",
    r"\bperedsviattia\b": "Forefeast",
    r"\bposviattia\b": "Afterfeast",
    r"\beye of the church\b": "Tserkovne Oko",
    r"\bchurch eye\b": "Tserkovne Oko",
    r"\boko tserkovne\b": "Tserkovne Oko",
    r"\btrephologion\b": "Anthologion",
    r"\btrefoloy\b": "Anthologion",
    r"\bantolohion\b": "Anthologion",
    r"\bpochayiv\b": "Pochaiv",
    r"\bpochaev\b": "Pochaiv",
    r"\bpolyeleios\b": "Polyeleos",
    r"\bpolieleos\b": "Polyeleos",
    r"\bpolyeley\b": "Polyeleos",
    r"\bkafisma\b": "Kathisma",
    r"\bkafizma\b": "Kathisma",
    r"\bkatisma\b": "Kathisma",
    r"\bkrylos\b": "Kliros",
    r"\bkryloi\b": "Kliros",
}

ROYAL_DOORS_ONLY_DRIFT_PATTERNS: dict[str, str] = {
    r"\bholy\s+doors\b": "Royal Doors",
}

DRIFT_PATTERNS: dict[str, str] = dict(BASE_DRIFT_PATTERNS)

# Personal/possessive Deity pronouns (relative 'who'/'whom' excluded to prevent 2,039 relative-clause false positives)
PRONOUNS = [r"\byou\b", r"\byour\b", r"\byours\b", r"\bhim\b", r"\bhis\b", r"\bhe\b"]
DEITY_CUES = [
    r"\bLord\b", r"\bGod\b", r"\bFather\b", r"\bSon\b", r"\bSpirit\b", r"\bChrist\b",
    r"\bYou\b", r"\bYour\b", r"\bHim\b", r"\bHis\b", r"\bSaviour\b", r"\bSavior\b",
    r"\bCreator\b", r"\bMaster\b", r"\bKing\b", r"\bTrinity\b", r"\bWord\b",
]
NON_DEITY_CUES = [
    r"\bVirgin\b", r"\bMother\b", r"\bTheotokos\b", r"\bMary\b", r"\bapostle\b", r"\bmartyr\b",
    r"\bprophet\b", r"\bvenerable\b", r"\bsaint\b", r"\bpriest\b", r"\bdeacon\b", r"\bchoir\b",
    r"\breader\b", r"\bsinger\b", r"\bcantor\b", r"\bpeople\b", r"\bfaithful\b", r"\brighteous\b",
    r"\bhierarch\b", r"\bbishop\b", r"\bpope\b", r"\bpontiff\b", r"\bpatriarch\b", r"\bmetropolitan\b",
    r"\bgovernment\b", r"\bmilitary\b", r"\bnation\b",
]

HIERATIC_OBJECTS: dict[str, str] = {
    r"\baltar\b": "Altar",
    r"\bholy table\b": "Holy Table",
    r"\bsanctuary\b": "Sanctuary",
    r"\bgospel book\b": "Gospel Book",
    r"\bchalice\b": "Chalice",
    r"\bholy gifts\b": "Holy Gifts",
    r"\btheotokos\b": "Theotokos",
}

ABBREV_SET = frozenset({
    "st", "sts", "ss", "bl", "ven", "rev", "fr", "abp", "bp", "msgr",
    "ps", "pss", "vv", "v", "pp", "p", "ch", "cf", "no", "nos", "vol", "vols", "sec", "fig",
    "spec", "mel", "etc", "ie", "eg", "viz",
    "gen", "ex", "exod", "lev", "num", "deut", "josh", "judg", "sam", "kgs", "chr", "neh", "esth",
    "prov", "eccl", "isa", "jer", "lam", "ezek", "dan", "hos", "obad", "mic", "nah", "hab", "zeph",
    "hag", "zech", "mal", "wis", "sir", "bar", "macc",
    "mt", "matt", "mk", "lk", "jn", "rom", "cor", "gal", "eph", "phil", "col", "thess", "tim",
    "tit", "phlm", "heb", "jas", "pet", "rev",
})

ORDO_CITATION_EXEMPT_RE = re.compile(r"ordo\s+celebrationis|sanctae\s+ianuae", re.IGNORECASE)


def extract_strings(val: Any) -> list[str]:
    if isinstance(val, str):
        return [val]
    if isinstance(val, list):
        res: list[str] = []
        for x in val:
            res.extend(extract_strings(x))
        return res
    if isinstance(val, dict):
        res = []
        for k, v in val.items():
            if k == "file_metadata":
                continue
            res.extend(extract_strings(v))
        return res
    return []


def split_sentences_abbrev_safe(paragraph: str) -> list[str]:
    """
    Splits a paragraph into sentences on `.`, `!`, `?`, or `\n` while preserving
    liturgical/biblical abbreviations (`St.`, `Sts.`, `Bl.`, `Ps.`, `vv.`, `pp.`, `Fr.`, `Ch.`, `cf.`, `No.`, etc.).
    """
    if not paragraph:
        return []
    sentences: list[str] = []
    for raw_line in paragraph.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        start_idx = 0
        for m in re.finditer(r"[.!?](?=\s|$)", line):
            punct_idx = m.start()
            punct_ch = line[punct_idx]
            if punct_ch == ".":
                prev_slice = line[start_idx:punct_idx]
                m_word = re.search(r"([A-Za-z\.]+)$", prev_slice)
                if m_word:
                    tok = m_word.group(1).replace(".", "").lower()
                    if tok in ABBREV_SET or (len(tok) == 1 and tok.isalpha()):
                        continue
            seg = line[start_idx : punct_idx + 1].strip()
            if seg:
                sentences.append(seg)
            start_idx = punct_idx + 1
        tail = line[start_idx:].strip()
        if tail:
            sentences.append(tail)
    return sentences


def find_unsplit_breath_marker_violation(paragraph: str) -> tuple[int, str] | None:
    """
    Checks chanting breath-marker spacing (` * `) on the unsplit paragraph before sentence
    splitting so `. * ` is never split into a false leading `*`.
    Masks balanced `**bold**` delimiters (preserving inner single `*` breath markers),
    balanced `*italic*`, and Markdown list bullets first, and restricts violations to
    single `*` breath markers (`(?<!\\*)\\*(?!\\*)`).
    """
    if "*" not in paragraph:
        return None
    masked = re.sub(
        r"\*\*((?:(?!\*\*)[^\n])+)\*\*",
        lambda m: f"  {m.group(1)}  ",
        paragraph,
    )
    masked = re.sub(
        r"(?<!\*)\*[^*\s][^*\n]*[^*\s]\*(?!\*)",
        lambda m: " " * len(m.group(0)),
        masked,
    )
    masked = re.sub(
        r"(?<!\*)\*[A-Za-z0-9][^*\s]*\*(?!\*)",
        lambda m: " " * len(m.group(0)),
        masked,
    )
    masked = re.sub(r"^(\s*)\*(\s+)", lambda m: f"{m.group(1)} {m.group(2)}", masked, flags=re.MULTILINE)
    if "*" not in masked:
        return None

    m_bad = re.search(
        r"(?<!\*)(?:(?<!^)(?<!\s)\*|\*(?!\s)(?!$))(?!\*)",
        masked,
        flags=re.MULTILINE,
    )
    if not m_bad:
        return None
    pos = m_bad.start()
    s_idx = max(0, pos - 18)
    e_idx = min(len(paragraph), pos + 19)
    return pos, paragraph[s_idx:e_idx].replace("\n", " ")


def _lint_single_recension(profile: str, write_reports: bool = True) -> dict[str, Any]:
    is_royal_doors = profile == "royal_doors"
    target_db_dir = ROYAL_DOORS_DB_DIR if is_royal_doors else STAMFORD_DB_DIR
    active_drift_patterns = dict(BASE_DRIFT_PATTERNS)
    if is_royal_doors:
        active_drift_patterns.update(ROYAL_DOORS_ONLY_DRIFT_PATTERNS)

    files = (
        sorted(f for f in os.listdir(target_db_dir) if f.endswith(".json") and not f.endswith(".bak"))
        if os.path.isdir(target_db_dir)
        else []
    )
    report: dict[str, Any] = {
        "recension_profile": profile,
        "db_dir": os.path.relpath(target_db_dir, REPO_DIR).replace("\\", "/"),
        "summary": {
            "total_files_checked": len(files),
            "total_terminology_issues": 0,
            "total_pronoun_issues": 0,
            "total_hieratic_issues": 0,
            "total_typography_issues": 0,
            "total_issues": 0,
        },
        "files": {},
    }

    for filename in files:
        filepath = os.path.join(target_db_dir, filename)
        with open(filepath, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
            except Exception as e:
                print(f"Linter Error: Failed to parse {filename}: {e}")
                continue

        if not isinstance(data, dict):
            continue

        file_report: dict[str, list[dict[str, Any]]] = {
            "terminology": [],
            "pronoun": [],
            "hieratic": [],
            "typography": [],
        }

        for key, entry in data.items():
            if key == "file_metadata":
                continue

            # 1. Check Key Names for Terminology Drift
            for pattern, canonical in active_drift_patterns.items():
                m_key = re.search(pattern, key, re.IGNORECASE)
                if m_key:
                    file_report["terminology"].append({
                        "key": key,
                        "type": "key_drift",
                        "match": m_key.group(0),
                        "message": f"Key name contains deprecated term. Suggest replacing key or alias with '{canonical}'.",
                    })
                    report["summary"]["total_terminology_issues"] += 1

            texts = extract_strings(entry)
            for paragraph in texts:
                # 2a. Check chanting breath-marker spacing on the unsplit paragraph first
                bm_hit = find_unsplit_breath_marker_violation(paragraph)
                if bm_hit is not None:
                    _, bm_snippet = bm_hit
                    file_report["typography"].append({
                        "key": key,
                        "type": "breath_marker_spacing",
                        "match": "*",
                        "snippet": f"...{bm_snippet}...",
                        "message": "Chanting breath marker '*' should have spaces before and after (' * ').",
                    })
                    report["summary"]["total_typography_issues"] += 1

                # 2b. Abbreviation-safe sentence analysis
                sentences = split_sentences_abbrev_safe(paragraph)
                for sent in sentences:
                    if not sent:
                        continue

                    # Terminology inside Content
                    for pattern, canonical in active_drift_patterns.items():
                        match = re.search(pattern, sent, re.IGNORECASE)
                        if match:
                            if pattern == r"\bholy\s+doors\b" and ORDO_CITATION_EXEMPT_RE.search(sent):
                                continue
                            s_pos = max(0, match.start() - 30)
                            e_pos = min(len(sent), match.end() + 30)
                            file_report["terminology"].append({
                                "key": key,
                                "type": "content_drift",
                                "match": match.group(0),
                                "snippet": f"...{sent[s_pos:e_pos]}...",
                                "message": f"Found deprecated term '{match.group(0)}'. Replace with '{canonical}'.",
                            })
                            report["summary"]["total_terminology_issues"] += 1

                    # Deity Pronouns Heuristics
                    if any(x in sent.lower() for x in ("priest:", "deacon:", "choir:", "rubric", "bow", "censing", "kneel")):
                        continue

                    has_deity_cue = any(re.search(cue, sent) for cue in DEITY_CUES)
                    has_non_deity_cue = any(re.search(cue, sent, re.IGNORECASE) for cue in NON_DEITY_CUES)

                    if has_deity_cue:
                        for pron in PRONOUNS:
                            for m in re.finditer(pron, sent):
                                word = m.group(0)
                                s_pos = max(0, m.start() - 30)
                                e_pos = min(len(sent), m.end() + 30)
                                snippet = sent[s_pos:e_pos]
                                confidence = (
                                    "Medium (Check context: may refer to Saint or Theotokos)"
                                    if has_non_deity_cue
                                    else "High"
                                )
                                file_report["pronoun"].append({
                                    "key": key,
                                    "pronoun": word,
                                    "confidence": confidence,
                                    "snippet": f"...{snippet}...",
                                    "message": f"Potential lowercase Deity pronoun '{word}' found in Deity context.",
                                })
                                report["summary"]["total_pronoun_issues"] += 1

                    # Hieratic Capitalization
                    for pattern, canonical in HIERATIC_OBJECTS.items():
                        match = re.search(pattern, sent)
                        if match:
                            s_pos = max(0, match.start() - 30)
                            e_pos = min(len(sent), match.end() + 30)
                            file_report["hieratic"].append({
                                "key": key,
                                "match": match.group(0),
                                "snippet": f"...{sent[s_pos:e_pos]}...",
                                "message": f"Liturgical object/space '{match.group(0)}' should be capitalized as '{canonical}'.",
                            })
                            report["summary"]["total_hieratic_issues"] += 1

                    # Legacy blessing cross '+' instead of '✚'
                    if "+" in sent:
                        if re.search(r"\s\+\s", sent) or sent.startswith("+") or re.search(r"\bSign\s+\+", sent, re.IGNORECASE):
                            file_report["typography"].append({
                                "key": key,
                                "type": "legacy_cross",
                                "match": "+",
                                "snippet": sent,
                                "message": "Legacy '+' blessing sign detected. Replace with Unicode symbol '✚'.",
                            })
                            report["summary"]["total_typography_issues"] += 1

        total_file_issues = sum(len(x) for x in file_report.values())
        if total_file_issues > 0:
            report["files"][filename] = file_report

    # Pass 2: Audit frontend UI files for "robot speak" and banned developer terms
    frontend_dir = os.path.join(REPO_DIR, "Data", "prototypes", "cantor_dashboard")
    for fname in ("main.js", "index.html"):
        fpath = os.path.join(frontend_dir, fname)
        if not os.path.exists(fpath):
            continue
        report["summary"]["total_files_checked"] += 1
        ui_report: dict[str, list[dict[str, Any]]] = {
            "terminology": [],
            "pronoun": [],
            "hieratic": [],
            "typography": [],
        }
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                lines = f.read().splitlines()
            for idx, line in enumerate(lines):
                if "Active" in line and not any(
                    x in line for x in ("class", "activeClass", "activeCount", "active_saints", "ActiveCount", "Active (Dolnytsky")
                ):
                    if any(k in line for k in ("badge", "context-val", "context-row", "commemText", "textContent")):
                        ui_report["terminology"].append({
                            "key": f"Line {idx + 1}",
                            "type": "ui_robot_speak",
                            "snippet": line.strip(),
                            "message": "Raw developer jargon 'Active' detected in user-facing UI line.",
                        })
                        report["summary"]["total_terminology_issues"] += 1

                if "Max:" in line and "Dolnytsky Limit" not in line and "MaxMs" not in line:
                    ui_report["terminology"].append({
                        "key": f"Line {idx + 1}",
                        "type": "ui_robot_speak",
                        "snippet": line.strip(),
                        "message": "Raw developer shorthand 'Max:' detected in UI line.",
                    })
                    report["summary"]["total_terminology_issues"] += 1

                if "9 Services Max" in line:
                    ui_report["terminology"].append({
                        "key": f"Line {idx + 1}",
                        "type": "ui_robot_speak",
                        "snippet": line.strip(),
                        "message": "Useless static services cycle limit '9 Services Max' detected in UI line.",
                    })
                    report["summary"]["total_terminology_issues"] += 1
        except Exception as e:
            print(f"Failed to lint UI file {fname}: {e}")

        if sum(len(x) for x in ui_report.values()) > 0:
            report["files"][f"cantor_dashboard/{fname}"] = ui_report

    # Pass 3: Monument 0 Authority, Inbox Isolation, and Synodal Footnote Anchor Governance
    json_db_dir = os.path.join(REPO_DIR, "json_db")
    banned_authorities = [
        r"Mother\s+Maria",
        r"Kallistos\s+Ware",
        r"Anthology\s+for\s+Worship",
        r"Muscovite\s+Typicon",
    ]
    part3_sec_dates = {
        "3.1.1": {"09-01"},
        "3.1.2": {"09-07", "09-08", "09-09", "09-10", "09-11", "09-12", "09-13"},
        "3.1.3": {"09-13"},
        "3.1.4": {"09-14"},
        "3.1.5": {"09-15", "09-16", "09-17", "09-18", "09-19", "09-20", "09-21"},
        "3.1.6": {"09-15", "09-16", "09-17", "09-18", "09-19", "09-20", "09-21"},
        "3.1.7": {"09-21"},
        "3.1.8": {"09-23"},
        "3.1.9": {"09-26"},
        "3.2.1": {"10-01"},
        "3.2.2": {"10-11", "10-12", "10-13", "10-14", "10-15", "10-16", "10-17"},
        "3.2.3": {"10-26"},
        "3.2.4": {"11-12"},
        "3.3.1": {"11-08"},
        "3.3.2": {"11-15"},
        "3.3.3": {"11-24", "11-25"},
        "3.3.4": {"11-25"},
        "3.4.1": {"12-09"},
        "3.4.2": {"12-11", "12-12", "12-13", "12-14", "12-15", "12-16", "12-17"},
        "3.4.3": {"12-13"},
        "3.4.4": {"12-17"},
        "3.4.5": {"12-18", "12-19", "12-20", "12-21", "12-22", "12-23", "12-24"},
        "3.4.6": {"12-20", "12-21", "12-22", "12-23", "12-24"},
        "3.4.7": {"12-24"},
        "3.4.8": {"12-25"},
        "3.4.9": {"12-26"},
        "3.4.10": {"12-26", "12-27", "12-28", "12-29", "12-30", "12-31"},
        "3.4.11": {"12-26", "12-27", "12-28", "12-29", "12-30", "12-31"},
        "3.4.12": {"12-26", "12-27", "12-28", "12-29", "12-30", "12-31", "01-01", "01-02", "01-03", "01-04", "01-05"},
        "3.4.13": {"12-27"},
        "3.4.14": {"12-31"},
        "3.5.1": {"01-01"},
        "3.5.2": {"01-02", "01-03", "01-04", "01-05"},
        "3.5.3": {"01-05"},
        "3.5.4": {"01-06"},
        "3.5.5": {"01-07"},
        "3.5.6": {"01-07", "01-08", "01-09", "01-10", "01-11", "01-12", "01-13", "01-14"},
        "3.5.7": {"01-07", "01-08", "01-09", "01-10", "01-11", "01-12", "01-13", "01-14"},
        "3.5.8": {"01-11"},
        "3.5.9": {"01-14"},
        "3.5.17": {"01-17"},
        "3.5.20": {"01-20"},
        "3.5.25": {"01-25"},
        "3.5.27": {"01-27"},
        "3.5.10": {"01-30"},
        "3.6.1": {"02-01"},
        "3.6.2": {"02-02"},
        "3.6.3": {"02-03", "02-04", "02-05", "02-06", "02-07", "02-08", "02-09"},
        "3.6.4": {"02-24"},
        "3.7.1": {"03-09"},
        "3.7.2": {"03-24"},
        "3.7.3": {"03-25"},
        "3.7.4": {"03-26"},
        "3.8.1": {"04-23"},
        "3.8.2": {"04-25"},
        "3.8.3": {"04-30"},
        "3.9.1": {"05-03"},
        "3.9.2": {"05-07"},
        "3.9.3": {"05-08"},
        "3.9.4": {"05-09"},
        "3.9.5": {"05-10"},
        "3.9.6": {"05-21"},
        "3.9.25": {"05-25"},
        "3.10.1": {"06-11"},
        "3.10.2": {"06-24"},
        "3.10.3": {"06-29"},
        "3.11.1": {"07-02"},
        "3.11.2": {"07-13", "07-14", "07-15", "07-16", "07-17", "07-18", "07-19"},
        "3.11.3": {"07-20"},
        "3.11.4": {"07-25"},
        "3.11.5": {"07-31"},
        "3.12.1": {"08-01"},
        "3.12.2": {"08-06"},
        "3.12.3": {"08-15"},
        "3.12.4": {"08-16"},
        "3.12.5": {"08-29", "09-26"},
        "3.12.6": {"08-31"},
    }
    if os.path.exists(json_db_dir):
        for jname in sorted(os.listdir(json_db_dir)):
            if not jname.endswith(".json"):
                continue
            jpath = os.path.join(json_db_dir, jname)
            if not os.path.isfile(jpath):
                continue
            report["summary"]["total_files_checked"] += 1
            j_report: dict[str, list[dict[str, Any]]] = {
                "terminology": [],
                "pronoun": [],
                "hieratic": [],
                "typography": [],
            }
            with open(jpath, "r", encoding="utf-8") as f:
                raw_text = f.read()
            for auth_pat in banned_authorities:
                m_auth = re.search(auth_pat, raw_text, re.IGNORECASE)
                if m_auth:
                    j_report["terminology"].append({
                        "key": jname,
                        "type": "non_dolnytsky_authority",
                        "match": m_auth.group(0),
                        "message": f"Non-Dolnytsky authority '{m_auth.group(0)}' detected in json_db/{jname}.",
                    })
                    report["summary"]["total_terminology_issues"] += 1
            if jname == "synodal_footnotes.json":
                try:
                    fn_data = json.loads(raw_text)
                    for fn_id, fn_entry in fn_data.items():
                        if fn_entry.get("typikon_part") == "part_3_menaion":
                            anchors = fn_entry.get("anchors", [])
                            sec_str = anchors[0].get("section", "") if anchors else fn_entry.get("section", "")
                            m_code = re.match(r"(3\.\d+\.\d+)", sec_str)
                            if m_code:
                                allowed_dates = part3_sec_dates.get(m_code.group(1), set())
                                td = set(fn_entry.get("target_dates", []))
                                if allowed_dates and (not td or not td.issubset(allowed_dates)):
                                    j_report["terminology"].append({
                                        "key": f"FN_{fn_id}",
                                        "type": "footnote_anchor_contradiction",
                                        "match": str(sorted(td)),
                                        "message": (
                                            f"Part III FN {fn_id} section {m_code.group(1)} contradicts "
                                            f"target_dates {sorted(td)} (expected subset of {sorted(allowed_dates)})."
                                        ),
                                    })
                                    report["summary"]["total_terminology_issues"] += 1
                except Exception as e:
                    print(f"Failed to validate synodal_footnotes.json: {e}")
            if sum(len(x) for x in j_report.values()) > 0:
                report["files"][f"json_db/{jname}"] = j_report

    # Check runtime dirs (engine/, digest/) for references to Data/Inbox/1899_Dolnytsky_Typikon
    for runtime_dir_name in ("engine", "digest"):
        rdir = os.path.join(REPO_DIR, runtime_dir_name)
        if not os.path.exists(rdir):
            continue
        for root, _, rfiles in os.walk(rdir):
            for rfile in rfiles:
                if not rfile.endswith(".py"):
                    continue
                rpath = os.path.join(root, rfile)
                with open(rpath, "r", encoding="utf-8") as f:
                    rc = f.read()
                if "1899_Dolnytsky_Typikon" in rc:
                    rel_rpath = os.path.relpath(rpath, REPO_DIR).replace("\\", "/")
                    report["files"].setdefault(
                        rel_rpath,
                        {"terminology": [], "pronoun": [], "hieratic": [], "typography": []},
                    )["terminology"].append({
                        "key": rel_rpath,
                        "type": "inbox_monument_leak",
                        "match": "1899_Dolnytsky_Typikon",
                        "message": "Runtime reference to Data/Inbox/1899_Dolnytsky_Typikon detected.",
                    })
                    report["summary"]["total_terminology_issues"] += 1

    report["summary"]["total_issues"] = (
        report["summary"]["total_terminology_issues"]
        + report["summary"]["total_pronoun_issues"]
        + report["summary"]["total_hieratic_issues"]
        + report["summary"]["total_typography_issues"]
    )

    if write_reports:
        os.makedirs(AUDIT_DIR, exist_ok=True)
        stem = "royal_doors_lint_report" if is_royal_doors else "stamford_lint_report"
        json_path = os.path.join(AUDIT_DIR, f"{stem}.json")
        with open(json_path, "w", encoding="utf-8") as out_j:
            json.dump(report, out_j, indent=2, ensure_ascii=False)

        md_path = os.path.join(AUDIT_DIR, f"{stem}.md")
        title_label = "Royal Doors (Primary)" if is_royal_doors else "Stamford Divine Office (Diplomatic Backup)"
        with open(md_path, "w", encoding="utf-8") as out_m:
            out_m.write(f"# Liturgical Database Lint Report — {title_label}\n\n")
            out_m.write("## Summary Statistics\n\n")
            out_m.write(f"- **Recension Profile**: `{profile}`\n")
            out_m.write(f"- **Total Files Checked**: {report['summary']['total_files_checked']}\n")
            out_m.write(f"- **Total Issues Found**: {report['summary']['total_issues']}\n")
            out_m.write(f"  - Terminology Drift Issues: {report['summary']['total_terminology_issues']}\n")
            out_m.write(f"  - Potential Lowercase Deity Pronouns: {report['summary']['total_pronoun_issues']}\n")
            out_m.write(f"  - Missing Hieratic Capitalizations: {report['summary']['total_hieratic_issues']}\n")
            out_m.write(f"  - Typographical Standards Issues: {report['summary']['total_typography_issues']}\n\n")

            out_m.write("## File Breakdown\n\n")
            for fname, issues in sorted(report["files"].items()):
                file_total = sum(len(x) for x in issues.values())
                out_m.write(f"### `{fname}` ({file_total} issues)\n\n")

                if issues["terminology"]:
                    out_m.write("#### Terminology Drift\n")
                    for item in issues["terminology"][:15]:
                        out_m.write(f"- **Key**: `{item['key']}`\n")
                        if "snippet" in item:
                            out_m.write(f"  - *Snippet*: {item['snippet']}\n")
                        out_m.write(f"  - *Message*: {item['message']}\n")
                    if len(issues["terminology"]) > 15:
                        out_m.write(f"- *... and {len(issues['terminology']) - 15} more terminology issues.*\n")
                    out_m.write("\n")

                if issues["pronoun"]:
                    out_m.write("#### Lowercase Deity Pronouns\n")
                    for item in issues["pronoun"][:15]:
                        out_m.write(f"- **Key**: `{item['key']}` (Confidence: {item['confidence']})\n")
                        out_m.write(f"  - *Snippet*: {item['snippet']}\n")
                        out_m.write(f"  - *Message*: {item['message']}\n")
                    if len(issues["pronoun"]) > 15:
                        out_m.write(f"- *... and {len(issues['pronoun']) - 15} more pronoun issues.*\n")
                    out_m.write("\n")

                if issues["hieratic"]:
                    out_m.write("#### Hieratic Capitalization\n")
                    for item in issues["hieratic"][:15]:
                        out_m.write(f"- **Key**: `{item['key']}`\n")
                        out_m.write(f"  - *Snippet*: {item['snippet']}\n")
                        out_m.write(f"  - *Message*: {item['message']}\n")
                    if len(issues["hieratic"]) > 15:
                        out_m.write(f"- *... and {len(issues['hieratic']) - 15} more hieratic issues.*\n")
                    out_m.write("\n")

                if issues["typography"]:
                    out_m.write("#### Typographical & Symbol Normalization\n")
                    for item in issues["typography"][:15]:
                        out_m.write(f"- **Key**: `{item['key']}`\n")
                        out_m.write(f"  - *Snippet*: `{item['snippet']}`\n")
                        out_m.write(f"  - *Message*: {item['message']}\n")
                    if len(issues["typography"]) > 15:
                        out_m.write(f"- *... and {len(issues['typography']) - 15} more typography issues.*\n")
                    out_m.write("\n")

        print(f"[{profile}] Linter complete. Found {report['summary']['total_issues']} issues across {len(report['files'])} files.")
        print(f"[{profile}] JSON report saved to: {json_path}")
        print(f"[{profile}] Markdown report saved to: {md_path}")
    return report


def run_linter(recension: str = "stamford", write_reports: bool = True) -> dict[str, Any]:
    """
    Runs the liturgical database linter for `stamford`, `royal_doors`, or `both`.
    Zero-arg default (`stamford`) preserves backward compatibility with `server.py` `/api/lint`.
    Pass `write_reports=False` for strictly read-only in-memory execution (e.g., GET /api/lint).
    """
    mode = (recension or "stamford").strip().lower()
    if mode == "both":
        stam_rep = _lint_single_recension("stamford", write_reports=write_reports)
        rd_rep = _lint_single_recension("royal_doors", write_reports=write_reports)
        return {"stamford": stam_rep, "royal_doors": rd_rep}
    if mode in ("royal_doors", "royal-doors"):
        return _lint_single_recension("royal_doors", write_reports=write_reports)
    return _lint_single_recension("stamford", write_reports=write_reports)


def main() -> int:
    parser = argparse.ArgumentParser(description="Dual-Recension Liturgical Database Linter")
    parser.add_argument(
        "--recension",
        choices=("stamford", "royal_doors", "both"),
        default="both",
        help="Recension profile to lint (default: both).",
    )
    args = parser.parse_args()
    run_linter(recension=args.recension)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
