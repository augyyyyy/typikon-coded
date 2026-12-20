# -*- coding: utf-8 -*-
"""
corpus_loader.py
================
Hybrid corpus loader, 366-day calendar parser, and internal cross-reference inliner
for the 2014 Stamford Divine Office (`TXT/Cleaned_TXT/` + `JSON/assets/`).

All paths are resolved dynamically relative to the project root with `encoding='utf-8'`.
Writes its SHA-256-validated index cache exclusively to the gitignored path:
`Data/Service Books/Recensions/Stamford Divine Office/short_typikon/stamford_short_typikon_index.json`
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Optional

MONTH_NAMES: tuple[str, ...] = (
    "JANUARY",
    "FEBRUARY",
    "MARCH",
    "APRIL",
    "MAY",
    "JUNE",
    "JULY",
    "AUGUST",
    "SEPTEMBER",
    "OCTOBER",
    "NOVEMBER",
    "DECEMBER",
)

LORD_MAJOR_DATES: frozenset[str] = frozenset(
    {"0101", "0106", "0202", "0806", "0914", "1225"}
)
THEOTOKOS_MAJOR_DATES: frozenset[str] = frozenset(
    {"0325", "0815", "0908", "1001", "1121"}
)
SAINT_MAJOR_DATES: frozenset[str] = frozenset({"0624", "0629", "0829"})

# Exact Stamford Prefeast / Postfeast / Leave-taking spans from 8. Church Calendar & MENAION.txt
FEAST_SEASON_SPANS: tuple[dict[str, Any], ...] = (
    {
        "feast_mmdd": "0106",
        "feast_name": "Theophany of Our Lord",
        "feast_class": "lord",
        "prefeast": ("0102", "0103", "0104", "0105"),
        "postfeast": ("0107", "0108", "0109", "0110", "0111", "0112", "0113"),
        "leavetaking": "0114",
        "menaion_postfeast_key": "postfeast_0106",
        "menaion_prefeast_key": "prefeast_0106",
    },
    {
        "feast_mmdd": "0202",
        "feast_name": "Presentation of Our Lord",
        "feast_class": "lord",
        "prefeast": ("0201",),
        "postfeast": ("0203", "0204", "0205", "0206", "0207", "0208"),
        "leavetaking": "0209",
        "menaion_postfeast_key": "postfeast_0202",
        "menaion_prefeast_key": None,
    },
    {
        "feast_mmdd": "0325",
        "feast_name": "Annunciation of the Mother of God",
        "feast_class": "theotokos",
        "prefeast": ("0324",),
        "postfeast": (),
        "leavetaking": "0326",
        "menaion_postfeast_key": "postfeast_0325",
        "menaion_prefeast_key": None,
    },
    {
        "feast_mmdd": "0806",
        "feast_name": "Transfiguration of Our Lord",
        "feast_class": "lord",
        "prefeast": ("0805",),
        "postfeast": ("0807", "0808", "0809", "0810", "0811", "0812"),
        "leavetaking": "0813",
        "menaion_postfeast_key": "postfeast_0806",
        "menaion_prefeast_key": None,
    },
    {
        "feast_mmdd": "0815",
        "feast_name": "Dormition of the Mother of God",
        "feast_class": "theotokos",
        "prefeast": ("0814",),
        "postfeast": ("0816", "0817", "0818", "0819", "0820", "0821", "0822"),
        "leavetaking": "0823",
        "menaion_postfeast_key": "postfeast_0815",
        "menaion_prefeast_key": None,
    },
    {
        "feast_mmdd": "0908",
        "feast_name": "Nativity of the Mother of God",
        "feast_class": "theotokos",
        "prefeast": ("0907",),
        "postfeast": ("0909", "0910", "0911"),
        "leavetaking": "0912",
        "menaion_postfeast_key": None,
        "menaion_prefeast_key": None,
    },
    {
        "feast_mmdd": "0914",
        "feast_name": "Exaltation of the Holy Cross",
        "feast_class": "lord",
        "prefeast": ("0913",),
        "postfeast": ("0915", "0916", "0917", "0918", "0919", "0920"),
        "leavetaking": "0921",
        "menaion_postfeast_key": "postfeast_0914",
        "menaion_prefeast_key": None,
    },
    {
        "feast_mmdd": "1121",
        "feast_name": "Entrance of the Theotokos into the Temple",
        "feast_class": "theotokos",
        "prefeast": ("1120",),
        "postfeast": ("1122", "1123", "1124"),
        "leavetaking": "1125",
        "menaion_postfeast_key": None,
        "menaion_prefeast_key": None,
    },
    {
        "feast_mmdd": "1209",
        "feast_name": "Immaculate Conception of the Mother of God",
        "feast_class": "theotokos",
        "prefeast": ("1208",),
        "postfeast": ("1210", "1211", "1212", "1213", "1214", "1215"),
        "leavetaking": "1216",
        "menaion_postfeast_key": None,
        "menaion_prefeast_key": None,
    },
    {
        "feast_mmdd": "1225",
        "feast_name": "Nativity of Our Lord Jesus Christ",
        "feast_class": "lord",
        "prefeast": ("1220", "1221", "1222", "1223", "1224"),
        "postfeast": ("1226", "1227", "1228", "1229", "1230"),
        "leavetaking": "1231",
        "menaion_postfeast_key": None,
        "menaion_prefeast_key": "prefeast_1225",
    },
)

COMMON_HEADER_TO_KEY: tuple[tuple[str, str], ...] = (
    ("FEASTS OF THE MOTHER OF GOD", "theotokos"),
    ("COMMON OF A PROPHET", "prophet"),
    ("COMMON OF AN APOSTLE", "apostle"),
    ("COMMON OF APOSTLES", "apostles"),
    ("COMMON FOR A HIERARCH", "hierarch"),
    ("COMMON OF HIERARCHS", "hierarchs"),
    ("COMMON OF A VENERABLE MARTYR", "venerable_martyr"),
    ("COMMON OF VENERABLE MARTYRS", "venerable_martyrs"),
    ("COMMON OF A VENERABLE WOMAN MARTYR", "venerable_woman_martyr"),
    ("COMMON OF VENERABLE WOMEN", "venerable_women"),
    ("COMMON OF A VENERABLE WOMAN", "venerable_woman"),
    ("COMMON OF VENERABLES", "venerables"),
    ("COMMON OF A VENERABLE", "venerable"),
    ("COMMON OF WOMEN MARTYRS", "women_martyrs"),
    ("COMMON OF A WOMAN MARTYR", "woman_martyr"),
    ("COMMON OF HIEROMARTYRS", "hieromartyrs"),
    ("COMMON OF A HIEROMARTYR", "hieromartyr"),
    ("COMMON OF MARTYRS", "martyrs"),
    ("COMMON OF A MARTYR", "martyr"),
    ("COMMON OF A CONFESSOR", "confessor"),
    ("COMMON OF SELFLESS PHYSICIANS AND WONDERWORKERS", "unmercenaries"),
)

COMMON_TROPARIA_HEADER_TO_KEY: dict[str, str] = {
    "To the Most Holy Mother of God": "theotokos",
    "To the Holy Angels": "angels",
    "To a Prophet": "prophet",
    "To the Forerunner": "forerunner",
    "To an Apostle": "apostle",
    "To Apostles": "apostles",
    "To a Hierarch": "hierarch",
    "To Hierarchs": "hierarchs",
    "To a Venerable Father": "venerable",
    "To Venerable Fathers": "venerables",
    "To a Martyr": "martyr",
    "To Martyrs": "martyrs",
    "To a Hieromartyr": "hieromartyr",
    "To Hieromartyrs": "hieromartyrs",
    "To a Venerable Martyr": "venerable_martyr",
    "To Venerable Martyrs": "venerable_martyrs",
    "To a Woman Martyr": "woman_martyr",
    "To Women Martyrs": "women_martyrs",
    "To a Venerable Woman": "venerable_woman",
    "To Venerable Women": "venerable_women",
    "To a Venerable Woman Martyr": "venerable_woman_martyr",
    "To a Confessor": "confessor",
    "To Holy Selfless Physicians": "unmercenaries",
}


class StamfordCorpusMissingError(FileNotFoundError):
    """Raised when the local gitignored Stamford Divine Office directory is not present."""


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def get_stamford_root(project_root: Optional[Path] = None) -> Path:
    root = project_root or get_project_root()
    return root / "Data" / "Service Books" / "Recensions" / "Stamford Divine Office"


def _read_lines(path: Path) -> list[str]:
    with open(path, "r", encoding="utf-8") as fh:
        return [line.rstrip("\r\n") for line in fh]


def _slice_1based(lines: list[str], start: int, end: int) -> str:
    return "\n".join(lines[start - 1 : end]).strip()


def _norm_words(text: str, count: int = 5) -> str:
    cleaned = re.sub(
        r"^\s*(?:Glory be:?|Now and (?:for )?ever:?|Katabasia:?|Hirmos|Irmos|\*?[A-Za-z ]+:\*?|\(Tone \d[^)]*\):?)\s*",
        "",
        text,
        flags=re.I,
    )
    cleaned = re.sub(
        r"^\s*(?:Glory be:?|Now and (?:for )?ever:?|Katabasia:?|\(Tone \d[^)]*\):?)\s*",
        "",
        cleaned,
        flags=re.I,
    )
    words = re.findall(r"[a-z']+", cleaned.lower())
    return " ".join(words[:count])


def _infer_common_from_text(text: str, explicit_only: bool = False) -> Optional[str]:
    low = text.lower()
    m = re.search(r"common(?:\s+service)?\s+(?:of|for)\s+([^);\.\n]+)", low)
    target = m.group(1).strip() if m else ("" if explicit_only else low)
    if not target:
        return None

    checks: tuple[tuple[str, str], ...] = (
        ("venerable woman martyr", "venerable_woman_martyr"),
        ("venerable women martyr", "venerable_woman_martyr"),
        ("venerable martyrs", "venerable_martyrs"),
        ("venerable-martyrs", "venerable_martyrs"),
        ("venerable martyr", "venerable_martyr"),
        ("venerable-martyr", "venerable_martyr"),
        ("women martyrs", "women_martyrs"),
        ("woman martyr", "woman_martyr"),
        ("virgin-martyr", "woman_martyr"),
        ("venerable women", "venerable_women"),
        ("venerable woman", "venerable_woman"),
        ("venerable mother", "venerable_woman"),
        ("hieromartyrs", "hieromartyrs"),
        ("hieromartyr", "hieromartyr"),
        ("selfless physician", "unmercenaries"),
        ("unmercenar", "unmercenaries"),
        ("wonderworker", "unmercenaries"),
        ("confessor", "confessor"),
        ("apostles", "apostles"),
        ("equal to the apostles", "apostle"),
        ("apostle", "apostle"),
        ("hierarchs", "hierarchs"),
        ("bishops", "hierarchs"),
        ("archbishop", "hierarch"),
        ("bishop", "hierarch"),
        ("pope", "hierarch"),
        ("patriarch", "hierarch"),
        ("hierarch", "hierarch"),
        ("prophet", "prophet"),
        ("martyrs", "martyrs"),
        ("martyr", "martyr"),
        ("venerables", "venerables"),
        ("venerable fathers", "venerables"),
        ("venerable", "venerable"),
        ("mother of god", "theotokos"),
        ("theotokos", "theotokos"),
        ("archangel", "angels"),
    )
    for needle, cat in checks:
        if needle in target:
            return cat
    return None


def _detect_plural_saints_in_title(title: str) -> bool:
    low = title.lower()
    if any(
        w in low
        for w in (
            "martyrs",
            "apostles",
            "hierarchs",
            "venerables",
            "fathers",
            "companions",
            "youths",
            "innocents",
            "sts.",
            "saints",
        )
    ):
        return True
    if " and " in low and not any(
        w in low for w in ("leave-taking", "postfeast", "prefeast", "circumcision")
    ):
        return True
    return False


class StamfordCorpusLoader:
    """Loads, cross-references, and caches the 2014 Stamford Divine Office corpus."""

    CACHE_VERSION = "1.0.6"

    def __init__(self, project_root: Optional[Path] = None, use_cache: bool = True) -> None:
        self.project_root = project_root or get_project_root()
        self.stamford_root = get_stamford_root(self.project_root)
        self.txt_dir = self.stamford_root / "TXT" / "Cleaned_TXT"
        self.json_dir = self.stamford_root / "JSON" / "assets"
        self.cache_path = (
            self.stamford_root / "short_typikon" / "stamford_short_typikon_index.json"
        )

        if not self.txt_dir.is_dir() or not self.json_dir.is_dir():
            raise StamfordCorpusMissingError(
                f"Stamford Divine Office corpus not found at: {self.stamford_root}"
            )

        self.corpus_sha256 = self._compute_corpus_fingerprint()
        self.index: dict[str, Any] = self._load_or_build_index(use_cache=use_cache)

    def _compute_corpus_fingerprint(self) -> str:
        hasher = hashlib.sha256()
        hasher.update(self.CACHE_VERSION.encode("utf-8"))
        for folder, pattern in ((self.txt_dir, "*.txt"), (self.json_dir, "text_*.json")):
            for path in sorted(folder.glob(pattern)):
                st = path.stat()
                hasher.update(f"{path.name}:{st.st_size}:{int(st.st_mtime)}".encode("utf-8"))
        return hasher.hexdigest()

    def _load_or_build_index(self, use_cache: bool) -> dict[str, Any]:
        if use_cache and self.cache_path.is_file():
            try:
                with open(self.cache_path, "r", encoding="utf-8") as fh:
                    cached = json.load(fh)
                if cached.get("corpus_sha256") == self.corpus_sha256:
                    return cached
            except (OSError, json.JSONDecodeError):
                pass

        built = self._build_index()
        if use_cache:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.cache_path, "w", encoding="utf-8") as fh:
                json.dump(built, fh, ensure_ascii=False, indent=2)
        return built

    def _load_json_asset(self, filename: str) -> dict[str, Any]:
        path = self.json_dir / filename
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}

    @staticmethod
    def _extract_json_text(entry: Any) -> str:
        if isinstance(entry, str):
            return entry.strip()
        if isinstance(entry, dict):
            content = entry.get("content")
            if isinstance(content, str):
                return content.strip()
            if isinstance(content, dict) and isinstance(content.get("en"), str):
                return content["en"].strip()
        return ""

    def _build_paragraph_pool(self, raw_txt_map: dict[str, list[str]]) -> dict[str, str]:
        pool: dict[str, str] = {}
        priority_files = (
            "APPENDIX.txt",
            "HOROLOGION.txt",
            "TROPARIA CALENDAR THEOTOKIA.txt",
            "RESURRECTION GOSPELS, EXAPOSTILARIA AND GOSPEL STICHERA.txt",
            "COMMON OF THE SAINTS.txt",
            "TROPARIA MENAION.txt",
            "MENAION.txt",
            "FLORAL_TRIODION.txt",
            "LENTEN_TRIODION.txt",
        )
        for fname in priority_files:
            for line in raw_txt_map.get(fname, []):
                s = line.strip()
                if len(s) < 45 or "..." in s or "\u2026" in s or "(see " in s.lower():
                    continue
                for w_count in (6, 5, 4, 3):
                    key = _norm_words(s, w_count)
                    if len(key.split()) >= 3 and key not in pool:
                        pool[key] = s
        return pool

    def _expand_incipits_and_clean_ellipses(
        self,
        text: str,
        global_pool: dict[str, str],
        local_pool: Optional[dict[str, str]] = None,
        canonical_blocks: Optional[dict[str, str]] = None,
    ) -> str:
        if not text:
            return ""
        text = text.replace("{{name}}", "(name)").replace("{{names}}", "(names)")

        # Normalize standard Stamford rubric-heading ellipses (not prayer truncations)
        rubric_replacements: tuple[tuple[str, str], ...] = (
            ("“O Lord, I have cried...”", "“O Lord, I have cried”"),
            ('"O Lord, I have cried..."', '"O Lord, I have cried"'),
            ("O Lord, I have cried...", "O Lord, I have cried"),
            ("After God the Lord...:", "After God is the Lord:"),
            ("After God the Lord...", "After God is the Lord"),
            ("God the Lord...", "God is the Lord"),
            ("Blessed is the man....", "Blessed is the man."),
            ("Blessed is the man...", "Blessed is the man"),
            ("But You, O Lord ... how long?", "But You, O Lord — how long?"),
            ("At the Glory be...,", "At Glory be,"),
        )
        for src, dst in rubric_replacements:
            text = text.replace(src, dst)

        blocks = canonical_blocks or {}
        out_lines: list[str] = []
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line:
                out_lines.append("")
                continue

            low_full = line.lower()
            if "usual beginning" in low_full and ("p. 10" in low_full or "pp. 10" in low_full) and "usual_beginning_until_adore" in blocks:
                line = "Choir: Amen.\n\n" + blocks["usual_beginning_until_adore"]
                out_lines.append(line)
                continue

            has_ellipsis = "..." in line or "\u2026" in line
            has_see_above = "(see above)" in low_full
            if has_ellipsis or has_see_above:
                # 1. Check whole-line abbreviated prayer references: e.g.
                # "Now and for ever: (Tone 2): You are truly most blessed..., (p. 140)."
                # or "Katabasia: Let no unclean hand, (see above)."
                prefix_match = re.match(
                    r"^((?:\*?(?:Glory be:?|Now and (?:for )?ever:?|Katabasia:?)\*?\s*)+(?:\([^)]*\):?\s*)?)?"
                    r"([^.\u2026(]+?)(?:(?:\.\.\.+|\u2026)\s*,?\s*(?:\((?:see [^)]+|p\.?\s*[\d\-]+[^)]*)\)\.?)?|,?\s*\(see above\)\.?)$",
                    line,
                    flags=re.I,
                )
                replaced = False
                if prefix_match:
                    lead_prefix = (prefix_match.group(1) or "").strip()
                    incipit_part = (prefix_match.group(2) or "").strip()
                    for w_count in (6, 5, 4, 3):
                        k = _norm_words(incipit_part, w_count)
                        if not k:
                            continue
                        candidate = (local_pool or {}).get(k) or global_pool.get(k)
                        if candidate:
                            cand_body = re.sub(
                                r"^(?:\*?(?:Glory be:?|Now and (?:for )?ever:?|Katabasia:?)\*?\s*)+",
                                "",
                                candidate,
                                flags=re.I,
                            ).strip()
                            line = f"{lead_prefix} {cand_body}".strip() if lead_prefix else candidate
                            replaced = True
                            break

                # 2. Expand well-known Horologion shorthand formulas inline
                if not replaced:
                    low_line = line.lower()
                    if "you are truly most blessed" in low_line and "sunday_theotokion_tone2" in blocks:
                        body_t2 = re.sub(
                            r"^(?:\*?(?:Now and (?:for )?ever:?)\*?\s*)+",
                            "",
                            blocks["sunday_theotokion_tone2"],
                            flags=re.I,
                        ).strip()
                        line = "*Now and for ever (Tone 2):* " + body_t2
                        replaced = True
                    elif "you came forth from death" in low_line and "post_doxology_even" in blocks:
                        line = blocks["post_doxology_even"]
                        replaced = True
                    elif "today salvation has come" in low_line and "post_doxology_odd" in blocks:
                        line = blocks["post_doxology_odd"]
                        replaced = True
                    elif re.match(r"^come,?\s+let us adore\.\.\.", low_line) and "invitatory_3x" in blocks:
                        line = blocks["invitatory_3x"]
                        replaced = True
                    elif re.match(r"^i believe in one god\.\.\.", low_line) and "creed" in blocks:
                        line = blocks["creed"]
                        replaced = True
                    elif "christ our true god" in low_line and ("p. 37" in low_line or "p. 48" in low_line or line.endswith("...") or line.endswith("....")):
                        if "daily_dismissal_formula" in blocks:
                            line = "Priest: " + blocks["daily_dismissal_formula"]
                            replaced = True

                # 3. Clean remaining inline rubric ellipses (e.g. `from Come, let us adore... to`)
                if "..." in line or "\u2026" in line:
                    line = re.sub(r"\.\.\.+|\u2026", "", line)
                    line = re.sub(r"\s+,", ",", line)
                    line = re.sub(r"\s{2,}", " ", line).strip()

            out_lines.append(line)

        return "\n".join(out_lines).strip()

    def _parse_horologion(
        self,
        hor_lines: list[str],
        appendix_lines: list[str],
        global_pool: dict[str, str],
    ) -> tuple[dict[str, Any], dict[str, str]]:
        sunday_theotokion_t2 = appendix_lines[90].strip() if len(appendix_lines) >= 91 else ""
        post_dox_odd = _slice_1based(hor_lines, 2179, 2179)
        post_dox_even = _slice_1based(hor_lines, 2182, 2182)
        usual_beginning_until_adore = _slice_1based(hor_lines, 19, 37)
        invitatory_3x = _slice_1based(hor_lines, 37, 41)
        creed = _slice_1based(hor_lines, 710, 722)
        daily_dismissal_formula = _slice_1based(hor_lines, 509, 509)

        canonical_blocks = {
            "sunday_theotokion_tone2": sunday_theotokion_t2,
            "post_doxology_odd": post_dox_odd,
            "post_doxology_even": post_dox_even,
            "usual_beginning_until_adore": usual_beginning_until_adore,
            "invitatory_3x": invitatory_3x,
            "creed": creed,
            "daily_dismissal_formula": daily_dismissal_formula,
        }

        def clean(s: str) -> str:
            return self._expand_incipits_and_clean_ellipses(
                s, global_pool, canonical_blocks=canonical_blocks
            )

        def strip_count_tag(verse_line: str) -> str:
            v = re.sub(
                r"^\((?:If|For)\s+\d+\s+stichera(?:\s+are\s+taken)?\)\s*",
                "",
                verse_line.strip(),
                flags=re.I,
            )
            return clean(v)

        vespers_countdown = {
            "10": strip_count_tag(hor_lines[195]),
            "9": strip_count_tag(hor_lines[196]),
            "8": strip_count_tag(hor_lines[200]),
            "7": strip_count_tag(hor_lines[201]),
            "6": strip_count_tag(hor_lines[202]),
            "5": strip_count_tag(hor_lines[203]),
            "4": strip_count_tag(hor_lines[204]),
            "3": strip_count_tag(hor_lines[205]),
            "2": strip_count_tag(hor_lines[209]),
            "1": strip_count_tag(hor_lines[210]),
        }

        praises_countdown = {
            "8": strip_count_tag(hor_lines[2144]),
            "7": strip_count_tag(hor_lines[2145]),
            "6": strip_count_tag(hor_lines[2146]),
            "5": strip_count_tag(hor_lines[2150]),
            "4": strip_count_tag(hor_lines[2151]),
            "3": strip_count_tag(hor_lines[2152]),
            "2": strip_count_tag(hor_lines[2153]),
            "1": strip_count_tag(hor_lines[2154]) + "\n" + strip_count_tag(hor_lines[2155]),
        }

        # Evening Prokimena indexed by liturgical day_of_week (0=Sun [Sat eve] .. 6=Sat [Fri eve])
        daily_prokimena = {
            "0": clean(_slice_1based(hor_lines, 243, 247)),  # Sat eve -> Sunday
            "1": clean(_slice_1based(hor_lines, 249, 251)),  # Sun eve -> Monday
            "2": clean(_slice_1based(hor_lines, 253, 255)),  # Mon eve -> Tuesday
            "3": clean(_slice_1based(hor_lines, 257, 259)),  # Tue eve -> Wednesday
            "4": clean(_slice_1based(hor_lines, 261, 263)),  # Wed eve -> Thursday
            "5": clean(_slice_1based(hor_lines, 265, 267)),  # Thu eve -> Friday
            "6": clean(_slice_1based(hor_lines, 269, 271)),  # Fri eve -> Saturday
        }

        # Shared Hour concluding prayers (expanded inline so Hours 3, 6, 9, & Typica never point to p. 155/156)
        hour_common_christ_our_god = clean(_slice_1based(hor_lines, 2425, 2438))
        hour_lenten_st_ephrem = clean(_slice_1based(hor_lines, 2442, 2449))
        h1_prayer_and_dism = clean(_slice_1based(hor_lines, 2451, 2460))
        h3_prayer_and_dism = clean(_slice_1based(hor_lines, 2573, 2582))
        h6_prayer_and_dism = clean(_slice_1based(hor_lines, 2686, 2695))
        h9_prayer_and_dism = clean(_slice_1based(hor_lines, 2792, 2800))
        more_honorable_and_blessing = clean(_slice_1based(hor_lines, 2429, 2438))

        dism_hdr_idx = next(
            (i for i, ln in enumerate(hor_lines, 1) if "Daily Dismissal" in ln), 483
        )
        dism_deacon = next((ln for ln in hor_lines[dism_hdr_idx:] if ln.startswith("Deacon:")), _slice_1based(hor_lines, 488, 488))
        dism_more_hon_ln = next((ln for ln in hor_lines[:dism_hdr_idx] if "More honorable than the cherubim" in ln), _slice_1based(hor_lines, 477, 477))
        dism_more_hon = "Choir: " + dism_more_hon_ln.split("Choir:", 1)[-1].strip()
        glory_idx = next((i for i, ln in enumerate(hor_lines[dism_hdr_idx:], dism_hdr_idx + 1) if ln.startswith("Priest: Glory be to You")), 490)
        dism_glory_dialog = _slice_1based(hor_lines, glory_idx, glory_idx + 1)
        dism_hdr = clean("\n".join([dism_deacon, dism_more_hon, dism_glory_dialog]))
        sun_idx = next((i for i, ln in enumerate(hor_lines, 1) if ln.startswith("On Sunday evening and Monday morning:")), 496)
        line_496 = _slice_1based(hor_lines, sun_idx, sun_idx)
        std_saint_tail = (
            "of Saint, N. (whose church it is)"
            + line_496.split("of Saint, N. (whose church it is)", 1)[1]
        )

        def build_dow_formula(raw_ln: str) -> str:
            body = "Christ our true God" + raw_ln.split(": Christ our true God", 1)[1].strip()
            if body.endswith(("...", "…")):
                body = re.sub(r"(?:;\s*and the Saint\s*)?(?:\.\.\.|…)+\s*$", "", body).rstrip("; ")
                body = f"{body}; {std_saint_tail}"
            return clean(f"Priest: {body}")

        daily_dismissals_by_dow = {
            "1": dism_hdr + "\n" + build_dow_formula(_slice_1based(hor_lines, sun_idx, sun_idx)),
            "2": dism_hdr + "\n" + build_dow_formula(_slice_1based(hor_lines, sun_idx + 2, sun_idx + 2)),
            "3": dism_hdr + "\n" + build_dow_formula(_slice_1based(hor_lines, sun_idx + 4, sun_idx + 4)),
            "4": dism_hdr + "\n" + build_dow_formula(_slice_1based(hor_lines, sun_idx + 6, sun_idx + 6)),
            "5": dism_hdr + "\n" + build_dow_formula(_slice_1based(hor_lines, sun_idx + 4, sun_idx + 4)),
            "6": clean(_slice_1based(hor_lines, sun_idx - 24, sun_idx - 16))
            + "\nPriest: "
            + build_dow_formula(_slice_1based(hor_lines, sun_idx + 8, sun_idx + 8)).removeprefix("Priest: "),
        }
        wk_idx = next((i for i, ln in enumerate(hor_lines, 1) if ln.startswith("On Weekdays:")), 592)
        hymns_after_vespers = {
            "weekday": clean(_slice_1based(hor_lines, wk_idx, wk_idx).split(":", 1)[-1].strip()),
            "saturday_evening": clean(_slice_1based(hor_lines, wk_idx + 2, wk_idx + 2).split(":", 1)[-1].strip()),
            "sunday_evening": clean(_slice_1based(hor_lines, wk_idx + 4, wk_idx + 4).split(":", 1)[-1].strip()),
        }

        horologion_data = {
            "services_full_raw": {
                "vespers": clean(_slice_1based(hor_lines, 3, 599)),
                "small_compline": clean(_slice_1based(hor_lines, 600, 945)),
                "great_compline": clean(_slice_1based(hor_lines, 946, 1251)),
                "daily_nocturn": clean(_slice_1based(hor_lines, 1252, 1511)),
                "saturday_nocturn": clean(_slice_1based(hor_lines, 1512, 1567)),
                "sunday_nocturn": clean(_slice_1based(hor_lines, 1568, 1623)),
                "matins": clean(_slice_1based(hor_lines, 1624, 2324)),
                "hour_1": clean(_slice_1based(hor_lines, 2325, 2461)),
                "hour_3": clean(_slice_1based(hor_lines, 2462, 2583)),
                "hour_6": clean(_slice_1based(hor_lines, 2584, 2696)),
                "hour_9": clean(_slice_1based(hor_lines, 2697, 2801)),
                "typica": clean(_slice_1based(hor_lines, 2802, len(hor_lines))),
            },
            "vespers": {
                "opening_and_psalm_103": clean(_slice_1based(hor_lines, 4, 107)),
                "opening_without_litiya_and_psalm_103": clean(_slice_1based(hor_lines, 14, 107)),
                "great_litany": clean(_slice_1based(hor_lines, 108, 165)),
                "psalms_140_141_intro": clean(_slice_1based(hor_lines, 167, 194)),
                "countdown_verses": vespers_countdown,
                "entrance_rite": clean(_slice_1based(hor_lines, 213, 224)),
                "joyful_light": clean(_slice_1based(hor_lines, 225, 229)),
                "daily_prokimena": daily_prokimena,
                "lenten_prokimena": clean(_slice_1based(hor_lines, 273, 286)),
                "great_prokimena_ps76_t7": clean(_slice_1based(hor_lines, 289, 294)),
                "great_prokimena_ps68_t8": clean(_slice_1based(hor_lines, 325, 330)),
                "great_prokimena_ps60_t8": clean(_slice_1based(hor_lines, 319, 324)),
                "fervent_litany": clean(_slice_1based(hor_lines, 336, 357)),
                "daily_post_troparia_litany": clean(_slice_1based(hor_lines, 342, 357)),
                "deign_o_lord": clean(_slice_1based(hor_lines, 358, 370)),
                "completion_litany": clean(_slice_1based(hor_lines, 371, 400)),
                "litiya_prayers": clean(_slice_1based(hor_lines, 401, 420)),
                "daily_aposticha_verses": [
                    clean(_slice_1based(hor_lines, 427, 427)),
                    clean(_slice_1based(hor_lines, 429, 429)),
                ],
                "simeon_and_trisagion": clean(_slice_1based(hor_lines, 431, 443)),
                "blessing_of_loaves_and_ps33": clean(_slice_1based(hor_lines, 446, 465)),
                "great_dismissal_sunday": clean(_slice_1based(hor_lines, 472, 483)),
                "daily_dismissal": clean(_slice_1based(hor_lines, 488, 510)),
                "daily_dismissals_by_dow": daily_dismissals_by_dow,
                "hymns_after_vespers": hymns_after_vespers,
                "lenten_ending": clean(_slice_1based(hor_lines, 515, 589)),
            },
            "matins": {
                "royal_office_and_six_psalms": clean(_slice_1based(hor_lines, 1625, 1784)),
                "great_litany_and_god_is_lord": clean(_slice_1based(hor_lines, 1785, 1827)),
                "lenten_alleluia": clean(_slice_1based(hor_lines, 1832, 1837)),
                "lenten_triadika_block": clean(_slice_1based(hor_lines, 1840, 1901)),
                "polyeleos_8_verses": clean(_slice_1based(hor_lines, 1904, 1914)),
                "hosts_of_angels_evlogitaria": clean(_slice_1based(hor_lines, 1917, 1935)),
                "gradual_tone_4_festal": clean(_slice_1based(hor_lines, 1938, 1943)),
                "gospel_rite_pre": clean(_slice_1based(hor_lines, 1944, 1949)),
                "gospel_rite_post_prokimenon": clean(_slice_1based(hor_lines, 1952, 1965)),
                "having_beheld_resurrection": clean(_slice_1based(hor_lines, 1968, 1971)),
                "psalm_50_sunday": clean(_slice_1based(hor_lines, 1972, 2006)),
                "psalm_50_only": clean(_slice_1based(hor_lines, 1972, 1994)),
                "magnificat_and_small_litany": clean(_slice_1based(hor_lines, 2012, 2113)),
                "holy_is_the_lord_3x": "Holy is the Lord our God. *(3x)*",
                "praises_psalms_intro": clean(_slice_1based(hor_lines, 2114, 2144)),
                "praises_countdown_verses": praises_countdown,
                "sunday_theotokion_tone2": sunday_theotokion_t2,
                "great_doxology": clean(_slice_1based(hor_lines, 2163, 2176)),
                "post_doxology_odd": post_dox_odd,
                "post_doxology_even": post_dox_even,
                "final_litanies_and_dismissal": clean(_slice_1based(hor_lines, 2186, 2227)),
                "lesser_doxology_and_litany": clean(_slice_1based(hor_lines, 2233, 2259)),
                "weekday_aposticha_verses": [
                    clean(_slice_1based(hor_lines, 2260, 2260)),
                    clean(_slice_1based(hor_lines, 2262, 2262)),
                ],
                "weekday_good_to_give_thanks_and_end": clean(_slice_1based(hor_lines, 2265, 2274)),
                "lenten_matins_ending": clean(_slice_1based(hor_lines, 2277, 2303)),
            },
            "hours_templates": {
                "hour_1_pre_trop": clean(_slice_1based(hor_lines, 2325, 2397)),
                "hour_1_theotokion": clean(_slice_1based(hor_lines, 2400, 2400)),
                "hour_1_lenten_trop": clean(_slice_1based(hor_lines, 2404, 2408)),
                "hour_1_mid": clean(_slice_1based(hor_lines, 2410, 2415)),
                "hour_1_lenten_kont": clean(_slice_1based(hor_lines, 2419, 2423)),
                "hour_1_post_kont": hour_common_christ_our_god + "\n\n" + h1_prayer_and_dism,
                "hour_1_lenten_post_kont": hour_common_christ_our_god + "\n\n" + hour_lenten_st_ephrem + "\n\n" + h1_prayer_and_dism,
                "hour_3_pre_trop": clean(_slice_1based(hor_lines, 2462, 2542)),
                "hour_3_theotokion": clean(_slice_1based(hor_lines, 2545, 2545)),
                "hour_3_lenten_trop": clean(_slice_1based(hor_lines, 2549, 2553)),
                "hour_3_mid": clean(_slice_1based(hor_lines, 2555, 2557)),
                "hour_3_lenten_kont": clean(_slice_1based(hor_lines, 2561, 2565)),
                "hour_3_post_kont": hour_common_christ_our_god + "\n\n" + h3_prayer_and_dism,
                "hour_3_lenten_post_kont": hour_common_christ_our_god + "\n\n" + hour_lenten_st_ephrem + "\n\n" + h3_prayer_and_dism,
                "hour_6_pre_trop": clean(_slice_1based(hor_lines, 2584, 2653)),
                "hour_6_theotokion": clean(_slice_1based(hor_lines, 2656, 2656)),
                "hour_6_lenten_trop": clean(_slice_1based(hor_lines, 2660, 2666)),
                "hour_6_mid": clean(_slice_1based(hor_lines, 2668, 2670)),
                "hour_6_lenten_kont": clean(_slice_1based(hor_lines, 2674, 2682)),
                "hour_6_post_kont": hour_common_christ_our_god + "\n\n" + h6_prayer_and_dism,
                "hour_6_lenten_post_kont": hour_common_christ_our_god + "\n\n" + hour_lenten_st_ephrem + "\n\n" + h6_prayer_and_dism,
                "hour_9_pre_trop": clean(_slice_1based(hor_lines, 2697, 2765)),
                "hour_9_theotokion": clean(_slice_1based(hor_lines, 2768, 2768)),
                "hour_9_lenten_trop": clean(_slice_1based(hor_lines, 2772, 2776)),
                "hour_9_mid": clean(_slice_1based(hor_lines, 2778, 2780)),
                "hour_9_lenten_kont": clean(_slice_1based(hor_lines, 2784, 2788)),
                "hour_9_post_kont": hour_common_christ_our_god + "\n\n" + h9_prayer_and_dism,
                "hour_9_lenten_post_kont": hour_common_christ_our_god + "\n\n" + hour_lenten_st_ephrem + "\n\n" + h9_prayer_and_dism,
                "typica_pre_trop": clean(_slice_1based(hor_lines, 2802, 2866)),
                "typica_lenten_kont": clean(_slice_1based(hor_lines, 2869, 2871)),
                "typica_post_kont": clean(_slice_1based(hor_lines, 2873, 2873)) + "\n\n" + more_honorable_and_blessing + "\n\n" + h9_prayer_and_dism[h9_prayer_and_dism.find("Priest:"):],
                "typica_lenten_post_kont": clean(_slice_1based(hor_lines, 2873, 2873)) + "\n\n" + hour_lenten_st_ephrem + "\n\n" + more_honorable_and_blessing + "\n\n" + h9_prayer_and_dism[h9_prayer_and_dism.find("Priest:"):],
            },
        }
        return horologion_data, canonical_blocks

    def _parse_eothina(
        self, eoth_lines: list[str], eoth_json: dict[str, Any]
    ) -> dict[str, dict[str, str]]:
        eothina: dict[str, dict[str, str]] = {}
        for idx in range(1, 12):
            base_line = 3 + (idx - 1) * 11
            heading = eoth_lines[base_line - 1].strip() if base_line <= len(eoth_lines) else f"Gospel {idx}"
            gospel = (
                self._extract_json_text(eoth_json.get(f"eothinon.{idx}.gospel"))
                or _slice_1based(eoth_lines, base_line + 2, base_line + 2)
            )
            exap = (
                self._extract_json_text(eoth_json.get(f"eothinon.{idx}.exapostilarion"))
                or _slice_1based(eoth_lines, base_line + 5, base_line + 5)
            )
            theot = (
                self._extract_json_text(eoth_json.get(f"eothinon.{idx}.theotokion"))
                or _slice_1based(eoth_lines, base_line + 7, base_line + 7)
            )
            stich = (
                self._extract_json_text(eoth_json.get(f"eothinon.{idx}.sticheron"))
                or _slice_1based(eoth_lines, base_line + 9, base_line + 9)
            )
            eothina[str(idx)] = {
                "heading": heading,
                "gospel": gospel,
                "exapostilarion": exap,
                "theotokion": theot,
                "gospel_sticheron": stich,
            }
        return eothina

    def _parse_troparia_calendar_theotokia(
        self,
        tcal_lines: list[str],
        global_pool: dict[str, str],
        canonical_blocks: dict[str, str],
    ) -> dict[str, Any]:
        # 1. Resurrectional Troparia, Kontakia, Hypakoai (lines 4..67)
        tone_starts = [4, 12, 20, 28, 36, 44, 52, 60, 68]
        res_troparia: dict[str, dict[str, str]] = {}
        for t_idx in range(8):
            chunk = [
                l.strip()
                for l in tcal_lines[tone_starts[t_idx] : tone_starts[t_idx + 1] - 1]
                if l.strip()
            ]
            trop = next((l for l in chunk if l.lower().startswith("troparion")), "")
            kont = next((l for l in chunk if l.lower().startswith("kontakion")), "")
            hyp = next((l for l in chunk if l.lower().startswith("hypakoe")), "")
            res_troparia[str(t_idx + 1)] = {
                "troparion": trop,
                "kontakion": kont,
                "hypakoe": hyp,
            }

        # 2. Daily Troparia & Kontakia (lines 70..107)
        daily_bounds = [
            ("1", "Monday", 70, 75),
            ("2", "Tuesday", 76, 81),
            ("3", "Wednesday", 82, 87),
            ("4", "Thursday", 88, 97),
            ("5", "Friday", 98, 101),
            ("6", "Saturday", 102, 107),
        ]
        daily_troparia: dict[str, dict[str, str]] = {}
        for dow_key, label, s_ln, e_ln in daily_bounds:
            block = [l.strip() for l in tcal_lines[s_ln : e_ln] if l.strip()]
            trops = [l for l in block if "troparion" in l.lower()]
            konts = [l for l in block if "kontakion" in l.lower() or l.lower().startswith("martyrion")]
            daily_troparia[dow_key] = {
                "label": label,
                "troparion": "\n\n".join(trops),
                "kontakion": "\n\n".join(konts),
            }

        # 3. Common Troparia & Kontakia (lines 109..249)
        common_trops: dict[str, dict[str, str]] = {}
        cur_cat: Optional[str] = None
        cur_lines: list[str] = []
        for l in tcal_lines[109:249]:
            s = l.strip()
            if not s:
                continue
            if s in COMMON_TROPARIA_HEADER_TO_KEY:
                if cur_cat and cur_lines:
                    common_trops[cur_cat] = self._split_troparia_kontakia_lines(
                        cur_lines, global_pool, canonical_blocks
                    )
                cur_cat = COMMON_TROPARIA_HEADER_TO_KEY[s]
                cur_lines = []
            elif cur_cat:
                cur_lines.append(s)
        if cur_cat and cur_lines:
            common_trops[cur_cat] = self._split_troparia_kontakia_lines(
                cur_lines, global_pool, canonical_blocks
            )

        # 4. Eight-Tone Theotokia with intra-Tone `(see above)` expansion (lines 500..end)
        theot_tone_headers = {
            "Tone One": "1",
            "Tone Two": "2",
            "Tone Three": "3",
            "Tone Four": "4",
            "Tone Five": "5",
            "Tone Six": "6",
            "Tone Seven": "7",
            "Tone Eight": "8",
        }
        theotokia: dict[str, dict[str, str]] = {str(t): {} for t in range(1, 9)}
        active_tone: Optional[str] = None
        local_tone_pool: dict[str, str] = {}
        active_slot = "resurrectional"

        for l in tcal_lines[500:]:
            s = l.strip()
            if not s:
                continue
            if s in theot_tone_headers:
                active_tone = theot_tone_headers[s]
                local_tone_pool = {}
                active_slot = "resurrectional"
                continue
            if not active_tone:
                continue

            low = s.lower()
            if "sunday evening and monday morning" in low or "sunday vespers and monday matins" in low:
                active_slot = "sun_eve_mon_morn"
                continue
            if "monday and wednesday vespers" in low or "monday and wednesday evening" in low:
                active_slot = "mon_wed_eve_tue_thu_morn"
                continue
            if "monday evening and tuesday morning" in low or "monday vespers and tuesday matins" in low:
                active_slot = "mon_eve_tue_morn"
                continue
            if "monday at the end of matins" in low:
                active_slot = "mon_matins_end"
                continue
            if (
                "tuesday and thursday evening" in low
                or "tuesday and thursday vespers" in low
                or "wednesday and friday morning" in low
            ):
                active_slot = "tue_thu_eve_wed_fri_morn"
                continue
            if "wednesday and friday at the end of matins" in low:
                active_slot = "wed_fri_matins_end"
                continue
            if "wednesday evening and thursday morning" in low or "wednesday vespers and thursday matins" in low:
                active_slot = "wed_eve_thu_morn"
                continue
            if "tuesday and thursday at the end of matins" in low:
                active_slot = "tue_thu_matins_end"
                continue
            if ("friday evening" in low and "saturday morning" in low) or ("friday vespers" in low and "saturday matins" in low):
                active_slot = "fri_eve_sat_morn"
                continue
            if "saturday at the end of matins" in low:
                active_slot = "sat_matins_end"
                continue
            if "tuesday at the end of matins" in low:
                active_slot = "tue_matins_end"
                continue
            if "thursday at the end of matins" in low:
                active_slot = "thu_matins_end"
                continue
            if s.endswith(":") and len(s) < 70:
                continue

            expanded = self._expand_incipits_and_clean_ellipses(
                s, global_pool, local_pool=local_tone_pool, canonical_blocks=canonical_blocks
            )
            for w_count in (6, 5, 4, 3):
                k = _norm_words(expanded, w_count)
                if len(k.split()) >= 3 and k not in local_tone_pool:
                    local_tone_pool[k] = expanded

            prev = theotokia[active_tone].get(active_slot, "")
            theotokia[active_tone][active_slot] = (
                f"{prev}\n\n{expanded}".strip() if prev else expanded
            )

        for th_dict in theotokia.values():
            combined_mw = th_dict.get("mon_wed_eve_tue_thu_morn", "")
            if combined_mw:
                th_dict.setdefault("mon_eve_tue_morn", combined_mw)
                th_dict.setdefault("wed_eve_thu_morn", combined_mw)

        return {
            "resurrectional": res_troparia,
            "daily": daily_troparia,
            "common": common_trops,
            "theotokia": theotokia,
        }

    def _split_troparia_kontakia_lines(
        self,
        lines: list[str],
        global_pool: dict[str, str],
        canonical_blocks: dict[str, str],
    ) -> dict[str, str]:
        trops: list[str] = []
        konts: list[str] = []
        dismissal = ""
        readings = ""
        target = "trop"
        for raw in lines:
            expanded = self._expand_incipits_and_clean_ellipses(
                raw, global_pool, canonical_blocks=canonical_blocks
            )
            low = expanded.lower()
            if low.startswith(("dismissal:", "dismissal ")):
                dismissal = expanded
                continue
            if low.startswith(("readings", "the readings", "for readings", "for the readings", "for reading")):
                readings = expanded
                continue
            if low.startswith(("kontakion", "kontakia", "another kontakion")):
                target = "kont"
                konts.append(expanded)
            elif low.startswith(("troparion", "troparia", "another troparion")):
                target = "trop"
                trops.append(expanded)
            else:
                if target == "kont":
                    konts.append(expanded)
                else:
                    trops.append(expanded)
        return {
            "troparion": "\n\n".join(trops).strip(),
            "kontakion": "\n\n".join(konts).strip(),
            "dismissal": dismissal,
            "readings": readings,
        }

    def _parse_octoechos_tones(
        self,
        raw_txt_map: dict[str, list[str]],
        octo_json: dict[str, Any],
        tcal_parsed: dict[str, Any],
        global_pool: dict[str, str],
        canonical_blocks: dict[str, str],
    ) -> dict[str, Any]:
        tones_out: dict[str, Any] = {}
        for t in range(1, 9):
            t_key = str(t)
            lines = raw_txt_map[f"OCTOECHOS_Tone{t}.txt"]
            sections = self._split_markdown_h2_sections(lines)

            sun_mat_lines = sections.get("SUNDAY MATINS", [])
            sun_mat_parsed = self._parse_sunday_matins_tone_section(
                sun_mat_lines, global_pool, canonical_blocks
            )
            sat_vesp_lines = sections.get("SATURDAY VESPERS", [])
            sat_vesp_parsed = self._parse_vespers_stichera_and_aposticha(
                sat_vesp_lines, global_pool, canonical_blocks
            )

            weekday_map: dict[str, dict[str, Any]] = {}
            weekday_sections = (
                ("sun_vespers", "SUNDAY VESPERS"),
                ("mon_matins", "MONDAY MATINS"),
                ("mon_vespers", "MONDAY VESPERS"),
                ("tue_matins", "TUESDAY MATINS"),
                ("tue_vespers", "TUESDAY VESPERS"),
                ("wed_matins", "WEDNESDAY MATINS"),
                ("wed_vespers", "WEDNESDAY VESPERS"),
                ("thu_matins", "THURSDAY MATINS"),
                ("thu_vespers", "THURSDAY VESPERS"),
                ("fri_matins", "FRIDAY MATINS"),
                ("fri_vespers", "FRIDAY VESPERS"),
                ("sat_matins", "SATURDAY MATINS"),
            )
            for slot_id, sec_title in weekday_sections:
                sec_lines = sections.get(sec_title, [])
                if slot_id.endswith("_vespers"):
                    weekday_map[slot_id] = self._parse_vespers_stichera_and_aposticha(
                        sec_lines, global_pool, canonical_blocks
                    )
                else:
                    weekday_map[slot_id] = self._parse_weekday_matins_tone_section(
                        sec_lines, global_pool, canonical_blocks
                    )

            dogmatikon_raw = self._extract_json_text(
                octo_json.get(f"octoechos.dogmatikon.tone_{t}")
                or octo_json.get(f"octoechos.dogmatikon_tone_{t}")
            )
            dogmatikon = (
                self._expand_incipits_and_clean_ellipses(
                    dogmatikon_raw, global_pool, canonical_blocks=canonical_blocks
                )
                if dogmatikon_raw
                else sat_vesp_parsed.get("theotokion_lord_i_call", "")
            )

            tones_out[t_key] = {
                "resurrectional_troparion": tcal_parsed["resurrectional"][t_key]["troparion"],
                "resurrectional_kontakion": tcal_parsed["resurrectional"][t_key]["kontakion"],
                "hypakoe": tcal_parsed["resurrectional"][t_key]["hypakoe"],
                "dogmatikon": dogmatikon,
                "theotokia": tcal_parsed["theotokia"][t_key],
                "sat_vespers": sat_vesp_parsed,
                "sun_matins": sun_mat_parsed,
                "weekdays": weekday_map,
            }
        return tones_out

    @staticmethod
    def _split_markdown_h2_sections(lines: list[str]) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        cur: Optional[str] = None
        h2_re = re.compile(
            r"^(?:SATURDAY|SUNDAY|MONDAY|TUESDAY|WEDNESDAY|THURSDAY|FRIDAY)\s+(?:VESPERS|MATINS)$"
        )
        for l in lines:
            s = l.strip()
            if s.startswith("## "):
                cur = s[3:].strip().upper()
                out[cur] = []
            elif h2_re.match(s):
                cur = s.upper()
                out[cur] = []
            elif cur is not None:
                out[cur].append(l)
        return out

    def _parse_vespers_stichera_and_aposticha(
        self,
        sec_lines: list[str],
        global_pool: dict[str, str],
        canonical_blocks: dict[str, str],
    ) -> dict[str, Any]:
        mode = "lic"
        lic_items: list[str] = []
        lic_dox = ""
        lic_theot = ""
        apost_items: list[str] = []
        apost_dox = ""
        apost_theot = ""

        for raw in sec_lines:
            s = raw.strip()
            if not s:
                continue
            low = s.lower().strip("*# ")
            if low.startswith("stichera at"):
                mode = "lic"
                continue
            if low.startswith("aposticha"):
                mode = "apost"
                continue
            if low.startswith("troparion") or low.startswith("after "):
                continue

            cleaned = self._expand_incipits_and_clean_ellipses(
                s, global_pool, canonical_blocks=canonical_blocks
            )
            clow = re.sub(r"^\*+", "", cleaned).lower()
            if clow.startswith("three stichera") or "stichera of the menaion" in clow:
                continue
            if clow.startswith("glory be") and "now and" in clow[:45]:
                if mode == "lic":
                    lic_theot = cleaned
                else:
                    apost_theot = cleaned
            elif clow.startswith("glory be"):
                if mode == "lic":
                    lic_dox = cleaned
                else:
                    apost_dox = cleaned
            elif clow.startswith("now and"):
                if mode == "lic":
                    lic_theot = cleaned
                else:
                    apost_theot = cleaned
            elif clow.startswith("verse:"):
                # Attach printed Aposticha verses directly to the next sticheron or skip Horologion p.34 pointer
                if "(p. 34)" in cleaned.lower():
                    continue
                if mode == "apost":
                    apost_items.append(cleaned)
                else:
                    lic_items.append(cleaned)
            else:
                if mode == "lic":
                    lic_items.append(cleaned)
                else:
                    apost_items.append(cleaned)

        return {
            "stichera_lord_i_call": self._merge_verse_prefixed_items(lic_items),
            "doxastichon_lord_i_call": lic_dox,
            "theotokion_lord_i_call": lic_theot,
            "stichera_aposticha": self._merge_verse_prefixed_items(apost_items),
            "doxastichon_aposticha": apost_dox,
            "theotokion_aposticha": apost_theot,
        }

    @staticmethod
    def _merge_verse_prefixed_items(items: list[str]) -> list[str]:
        merged: list[str] = []
        pending_verse = ""
        for item in items:
            low = item.lstrip("*").lower()
            if low.startswith("verse:"):
                pending_verse = f"{pending_verse}\n{item}".strip() if pending_verse else item
            else:
                if pending_verse:
                    merged.append(f"{pending_verse}\n\n{item}")
                    pending_verse = ""
                else:
                    merged.append(item)
        if pending_verse and merged:
            merged[-1] = f"{merged[-1]}\n\n{pending_verse}"
        return merged

    def _parse_sunday_matins_tone_section(
        self,
        sec_lines: list[str],
        global_pool: dict[str, str],
        canonical_blocks: dict[str, str],
    ) -> dict[str, Any]:
        bucket = "sessionals"
        buckets: dict[str, list[str]] = {
            "sessionals": [],
            "gradual": [],
            "prokimenon": [],
            "irmoi_1_6": [],
            "irmoi_7_8": [],
            "ode_9": [],
            "praises": [],
        }
        for raw in sec_lines:
            s = raw.strip()
            if not s:
                continue
            plain = s.strip("*# ")
            low = plain.lower()
            if low.startswith("sessional"):
                bucket = "sessionals"
                continue
            if low.startswith("gradual"):
                bucket = "gradual"
                continue
            if low.startswith("prokimenon"):
                bucket = "prokimenon"
                buckets["prokimenon"].append(s)
                continue
            if low == "canon":
                bucket = "irmoi_1_6"
                continue
            if low.startswith(("hirmos 7", "irmos 7")):
                bucket = "irmoi_7_8"
            elif low.startswith("ode 9"):
                bucket = "ode_9"
            elif low.startswith("sunday exapostilarion") or low.startswith("holy is the lord"):
                continue
            elif low.startswith("stichera at the praises"):
                bucket = "praises"
                continue

            cleaned = self._expand_incipits_and_clean_ellipses(
                s, global_pool, canonical_blocks=canonical_blocks
            )
            buckets[bucket].append(cleaned)

        # Separate the 8 Resurrectional Praises stichera (dropping trailing Glory/Now rubric pointers)
        praises_raw: list[str] = []
        for item in buckets["praises"]:
            clow = re.sub(r"^\*+", "", item).lower()
            if clow.startswith(("glory be", "now and for ever", "now and ever")):
                continue
            praises_raw.append(item)
        praises_stichera = self._merge_verse_prefixed_items(praises_raw)

        return {
            "sessionals": "\n\n".join(buckets["sessionals"]).strip(),
            "gradual": "\n\n".join(buckets["gradual"]).strip(),
            "prokimenon": "\n".join(buckets["prokimenon"]).strip(),
            "canon_irmoi_1_6": "\n\n".join(buckets["irmoi_1_6"]).strip(),
            "canon_irmoi_7_8": "\n\n".join(buckets["irmoi_7_8"]).strip(),
            "canon_ode_9": "\n\n".join(buckets["ode_9"]).strip(),
            "praises_stichera": praises_stichera,
        }

    def _parse_weekday_matins_tone_section(
        self,
        sec_lines: list[str],
        global_pool: dict[str, str],
        canonical_blocks: dict[str, str],
    ) -> dict[str, Any]:
        bucket = "sessionals"
        sessionals: list[str] = []
        canon_1_6: list[str] = []
        canon_7_9: list[str] = []
        apost_items: list[str] = []
        apost_dox = ""
        apost_theot = ""

        for raw in sec_lines:
            s = raw.strip()
            if not s:
                continue
            plain = s.strip("*# ")
            low = plain.lower()
            if low.startswith("sessional"):
                bucket = "sessionals"
                continue
            if low == "canon":
                bucket = "canon_1_6"
                continue
            if low.startswith(("hirmos 7", "irmos 7", "ode 9")):
                bucket = "canon_7_9"
            if low.startswith("aposticha") or low.startswith("stichera at the aposticha"):
                bucket = "apost"
                continue

            cleaned = self._expand_incipits_and_clean_ellipses(
                s, global_pool, canonical_blocks=canonical_blocks
            )
            if "(p. 146)" in cleaned.lower():
                continue

            if bucket == "sessionals":
                sessionals.append(cleaned)
            elif bucket == "canon_1_6":
                canon_1_6.append(cleaned)
            elif bucket == "canon_7_9":
                canon_7_9.append(cleaned)
            else:
                clow = cleaned.lstrip("*").lower()
                if clow.startswith("glory be") and "now and" in clow[:45]:
                    apost_theot = cleaned
                elif clow.startswith("glory be"):
                    apost_dox = cleaned
                elif clow.startswith("now and"):
                    apost_theot = cleaned
                else:
                    apost_items.append(cleaned)

        return {
            "sessionals": "\n\n".join(sessionals).strip(),
            "canon_irmoi_1_6": "\n\n".join(canon_1_6).strip(),
            "canon_7_9": "\n\n".join(canon_7_9).strip(),
            "stichera_aposticha": self._merge_verse_prefixed_items(apost_items),
            "doxastichon_aposticha": apost_dox,
            "theotokion_aposticha": apost_theot,
        }

    def _parse_commons(
        self,
        com_lines: list[str],
        gen_json: dict[str, Any],
        tcal_common: dict[str, dict[str, str]],
        global_pool: dict[str, str],
        canonical_blocks: dict[str, str],
    ) -> dict[str, Any]:
        # Split COMMON OF THE SAINTS.txt into its 21 category blocks
        cat_blocks: dict[str, list[str]] = {}
        cur_cat: Optional[str] = None
        for l in com_lines:
            s = l.strip()
            matched_cat = next(
                (ck for hdr, ck in COMMON_HEADER_TO_KEY if s.upper() == hdr), None
            )
            if matched_cat:
                cur_cat = matched_cat
                cat_blocks[cur_cat] = []
            elif cur_cat is not None:
                cat_blocks[cur_cat].append(l)

        all_cats = set(COMMON_TROPARIA_HEADER_TO_KEY.values()) | {
            ck for _, ck in COMMON_HEADER_TO_KEY
        }
        commons_out: dict[str, Any] = {}
        for cat in sorted(all_cats):
            tcal_entry = tcal_common.get(cat, {})
            trop = tcal_entry.get("troparion") or self._expand_incipits_and_clean_ellipses(
                self._extract_json_text(gen_json.get(f"general.{cat}.troparion")),
                global_pool,
                canonical_blocks=canonical_blocks,
            )
            kont = tcal_entry.get("kontakion") or self._expand_incipits_and_clean_ellipses(
                self._extract_json_text(gen_json.get(f"general.{cat}.kontakion")),
                global_pool,
                canonical_blocks=canonical_blocks,
            )

            raw_block = "\n".join(cat_blocks.get(cat, []))
            vesp_txt, mat_txt = self._split_vespers_matins_text(raw_block)
            vesp_clean = self._expand_incipits_and_clean_ellipses(
                vesp_txt, global_pool, canonical_blocks=canonical_blocks
            )
            mat_clean = self._expand_incipits_and_clean_ellipses(
                mat_txt, global_pool, canonical_blocks=canonical_blocks
            )

            def g_slot(slot_name: str) -> str:
                raw_val = self._extract_json_text(gen_json.get(f"general.{cat}.{slot_name}"))
                return self._expand_incipits_and_clean_ellipses(
                    raw_val, global_pool, canonical_blocks=canonical_blocks
                )

            vesp_parsed = self._parse_common_vespers_txt(vesp_clean)
            mat_parsed = self._parse_common_matins_txt(mat_clean)

            lic_list = vesp_parsed["stichera_lord_i_call"]
            if not lic_list:
                lic_raw = g_slot("stichera_lord_i_call")
                lic_list = [
                    p.strip()
                    for p in lic_raw.split("\n\n")
                    if p.strip()
                    and not p.strip().lower().startswith(("if it is", "prokimenon", "the following"))
                ]

            praises_list = mat_parsed["stichera_praises"]
            if not praises_list:
                praises_raw = g_slot("stichera_praises")
                praises_list = [
                    p.strip()
                    for p in praises_raw.split("\n\n")
                    if p.strip() and not p.strip().lower().startswith(("katabasia", "prokimenon"))
                ]

            commons_out[cat] = {
                "troparion": trop,
                "kontakion": kont,
                "stichera_lord_i_call": lic_list,
                "doxastichon_lord_i_call": vesp_parsed["doxastichon_lord_i_call"] or g_slot("glory"),
                "theotokion_lord_i_call": vesp_parsed["theotokion_lord_i_call"] or g_slot("theotokion_lord_i_call"),
                "staurotheotokion_lord_i_call": vesp_parsed["staurotheotokion_lord_i_call"] or g_slot("staurotheotokion_lord_i_call"),
                "readings": vesp_parsed["readings"],
                "aposticha": "\n\n".join(vesp_parsed["stichera_aposticha"]) or g_slot("aposticha"),
                "stichera_aposticha": vesp_parsed["stichera_aposticha"],
                "doxastichon_aposticha": vesp_parsed["doxastichon_aposticha"] or g_slot("doxastichon_aposticha"),
                "theotokion_aposticha": vesp_parsed["theotokion_aposticha"] or g_slot("theotokion_aposticha"),
                "exaltation": mat_parsed["exaltation"] or g_slot("exaltation"),
                "sessional": mat_parsed["sessional"] or g_slot("sessional"),
                "prokimenon": mat_parsed["prokimenon"],
                "gospel": mat_parsed["gospel"],
                "canon": mat_parsed["canon"] or g_slot("canon"),
                "exapostilarion": mat_parsed["exapostilarion"] or g_slot("exapostilarion"),
                "stichera_praises": praises_list,
                "doxastichon_praises": mat_parsed["doxastichon_praises"] or g_slot("doxastichon_praises"),
                "theotokion_praises": mat_parsed["theotokion_praises"] or g_slot("theotokion_praises"),
                "vespers_full_section": vesp_clean,
                "matins_full_section": mat_clean,
            }
        return commons_out

    def _parse_common_vespers_txt(self, vesp_clean: str) -> dict[str, Any]:
        mode = "lic"
        lic_items: list[str] = []
        lic_dox = ""
        lic_theot = ""
        lic_stauro = ""
        readings_lines: list[str] = []
        apost_items: list[str] = []
        apost_dox = ""
        apost_theot = ""

        for raw in vesp_clean.splitlines():
            s = raw.strip()
            if not s:
                continue
            low = s.lower().strip("*# ")
            if low.startswith("stichera at"):
                mode = "lic"
                continue
            if low.startswith("aposticha"):
                mode = "apost"
                continue
            if low.startswith(("prokimenon", "readings", "- ")) and mode == "lic":
                readings_lines.append(s)
                continue
            if low.startswith(("if it is a polyeleos", "if it is polyeleos", "the following three stichera", "this theotokion is taken")):
                continue

            if mode == "lic":
                if "staurotheotokion" in low[:65]:
                    lic_stauro = s
                elif low.startswith("glory be") and "now and" in low[:40]:
                    if not lic_theot:
                        lic_theot = s
                elif low.startswith("glory be"):
                    lic_dox = s
                elif low.startswith("now and"):
                    if not lic_theot:
                        lic_theot = s
                else:
                    lic_items.append(s)
            else:
                if low.startswith("glory be") and "now and" in low[:40]:
                    apost_theot = s
                elif low.startswith("glory be"):
                    apost_dox = s
                elif low.startswith("now and"):
                    apost_theot = s
                else:
                    apost_items.append(s)

        return {
            "stichera_lord_i_call": lic_items,
            "doxastichon_lord_i_call": lic_dox,
            "theotokion_lord_i_call": lic_theot,
            "staurotheotokion_lord_i_call": lic_stauro,
            "readings": "\n\n".join(readings_lines).strip(),
            "stichera_aposticha": self._merge_verse_prefixed_items(apost_items),
            "doxastichon_aposticha": apost_dox,
            "theotokion_aposticha": apost_theot,
        }

    def _parse_common_matins_txt(self, mat_clean: str) -> dict[str, Any]:
        bucket = "sessionals"
        sess_lines: list[str] = []
        exalt_lines: list[str] = []
        poly_sess = ""
        prok_lines: list[str] = []
        gosp_lines: list[str] = []
        canon_lines: list[str] = []
        exap = ""
        praises_items: list[str] = []
        praises_dox = ""
        praises_theot = ""

        for raw in mat_clean.splitlines():
            s = raw.strip()
            if not s:
                continue
            low = s.lower().strip("*# ")
            if low.startswith("sessional hymns"):
                bucket = "sessionals"
                continue
            if low.startswith("after the polyeleos") or low.startswith("exaltation"):
                bucket = "exaltation"
                continue
            if low.startswith("sessional hymn"):
                poly_sess = s
                bucket = "post_poly_sess"
                continue
            if low.startswith("gradual hymn"):
                continue
            if low.startswith("prokimenon"):
                bucket = "prokimenon"
                prok_lines.append(s)
                continue
            if low.startswith("gospel"):
                bucket = "gospel"
                gosp_lines.append(s)
                continue
            if low.startswith("canon"):
                bucket = "canon"
                continue
            if low.startswith("katabasia"):
                continue
            if low.startswith("exapostilarion"):
                exap = s
                bucket = "exap"
                continue
            if low.startswith("stichera at the praises") or low.startswith("praises"):
                bucket = "praises"
                continue

            if bucket == "sessionals":
                sess_lines.append(s)
            elif bucket == "exaltation":
                exalt_lines.append(s)
            elif bucket == "post_poly_sess":
                poly_sess = (poly_sess + "\n\n" + s).strip()
            elif bucket == "prokimenon":
                prok_lines.append(s)
            elif bucket == "gospel":
                gosp_lines.append(s)
            elif bucket == "canon":
                canon_lines.append(s)
            elif bucket == "exap":
                exap = (exap + "\n\n" + s).strip()
            elif bucket == "praises":
                if low.startswith("glory be") and "now and" in low[:40]:
                    praises_theot = s
                elif low.startswith("glory be"):
                    praises_dox = s
                elif low.startswith("now and"):
                    praises_theot = s
                else:
                    praises_items.append(s)

        return {
            "sessional": poly_sess or "\n\n".join(sess_lines).strip(),
            "exaltation": "\n\n".join(exalt_lines).strip(),
            "prokimenon": "\n".join(prok_lines).strip(),
            "gospel": "\n\n".join(gosp_lines).strip(),
            "canon": "\n\n".join(canon_lines).strip(),
            "exapostilarion": exap,
            "stichera_praises": praises_items,
            "doxastichon_praises": praises_dox,
            "theotokion_praises": praises_theot,
        }

    def _parse_menaion_matins_slots(self, mat_clean: str) -> dict[str, Any]:
        """Parse a printed MENAION.txt MATINS section into structured liturgical slots."""
        bucket = "preamble"
        sess_lines: list[str] = []
        exalt_lines: list[str] = []
        poly_sess_lines: list[str] = []
        prok_lines: list[str] = []
        gosp_lines: list[str] = []
        post_ps50_lines: list[str] = []
        canon_lines: list[str] = []
        exap_main = ""
        exap_glory = ""
        exap_theot = ""
        praises_items: list[str] = []
        praises_dox = ""
        praises_theot = ""

        for raw in mat_clean.splitlines():
            s = raw.strip()
            if not s:
                continue
            low = s.lower().strip("*# ")
            if low.startswith("after the great doxology"):
                bucket = "done"
                break
            if low.startswith(("after god the lord", "after god is the lord")):
                if "exapostilarion" in low:
                    bucket = "exap"
                continue
            if low.startswith("sessional hymns"):
                bucket = "sessionals"
                continue
            if low.startswith(("after the polyeleos", "exaltation")):
                bucket = "exaltation"
                continue
            if low.startswith("sessional hymn"):
                poly_sess_lines.append(s)
                bucket = "post_poly_sess"
                continue
            if low.startswith("gradual hymn"):
                continue
            if low.startswith("prokimenon"):
                bucket = "prokimenon"
                prok_lines.append(s)
                continue
            if low.startswith("gospel:"):
                if "after psalm 50" in low:
                    idx_ap = low.index("after psalm 50")
                    gosp_part = s[:idx_ap].strip()
                    post_part = s[idx_ap:].strip()
                    if gosp_part:
                        gosp_lines.append(gosp_part)
                    if post_part:
                        post_ps50_lines.append(post_part)
                    bucket = "post_psalm50"
                else:
                    gosp_lines.append(s)
                    bucket = "gospel"
                continue
            if low.startswith("psalm 50"):
                continue
            if low.startswith("after psalm 50"):
                bucket = "post_psalm50"
                post_ps50_lines.append(s)
                continue
            if low.startswith("canon"):
                bucket = "canon"
                continue
            if low.startswith("ode 9"):
                bucket = "canon"
                canon_lines.append(s)
                continue
            if low.startswith(("exapostilarion", "exapostilaria")):
                exap_main = s
                bucket = "exap"
                continue
            if low.startswith(("stichera at the praises", "praises")):
                bucket = "praises"
                continue
            if low.startswith(("stichera of the aposticha", "aposticha")):
                bucket = "aposticha"
                continue

            if bucket == "sessionals":
                sess_lines.append(s)
            elif bucket == "exaltation":
                exalt_lines.append(s)
            elif bucket == "post_poly_sess":
                poly_sess_lines.append(s)
            elif bucket == "prokimenon":
                prok_lines.append(s)
            elif bucket == "gospel":
                gosp_lines.append(s)
            elif bucket == "post_psalm50":
                post_ps50_lines.append(s)
            elif bucket == "canon":
                canon_lines.append(s)
            elif bucket == "exap":
                if low.startswith("glory be") and "now and" in low[:40]:
                    exap_theot = (exap_theot + "\n\n" + s).strip()
                elif low.startswith("glory be"):
                    exap_glory = (exap_glory + "\n\n" + s).strip()
                elif low.startswith("now and"):
                    exap_theot = (exap_theot + "\n\n" + s).strip()
                elif not exap_main:
                    exap_main = s
                else:
                    exap_main = (exap_main + "\n\n" + s).strip()
            elif bucket == "praises":
                if low.startswith(
                    (
                        "stichera from the resurrectional",
                        "take the stichera from",
                        "on sunday",
                    )
                ):
                    continue
                if low.startswith("glory be") and "now and" in low[:40]:
                    praises_theot = s
                elif low.startswith("glory be"):
                    praises_dox = s
                elif low.startswith("now and"):
                    praises_theot = s
                else:
                    praises_items.append(s)

        sess_str = "\n\n".join(sess_lines).strip()
        poly_sess_str = "\n\n".join(poly_sess_lines).strip()
        return {
            "sessionals": sess_str,
            "post_polyeleos_sessional": poly_sess_str,
            "sessional": poly_sess_str or sess_str,
            "exaltation": "\n\n".join(exalt_lines).strip(),
            "prokimenon": "\n".join(prok_lines).strip(),
            "gospel": "\n\n".join(gosp_lines).strip(),
            "post_psalm50": "\n\n".join(post_ps50_lines).strip(),
            "canon": "\n\n".join(canon_lines).strip(),
            "exapostilarion": exap_main,
            "exapostilarion_glory": exap_glory,
            "exapostilarion_theotokion": exap_theot,
            "stichera_praises": praises_items,
            "doxastichon_praises": praises_dox,
            "theotokion_praises": praises_theot,
        }

    def _parse_triodion_sunday_matins_slots(self, mat_clean: str) -> dict[str, Any]:
        """Parse Triodion Sunday Matins overlay sections (Publican & Pharisee, Prodigal Son)."""
        bucket = "preamble"
        ps136_lines: list[str] = []
        post_ps50_lines: list[str] = []
        canon_lines: list[str] = []
        exap_glory = ""
        exap_theot = ""
        praises_items: list[str] = []
        praises_dox = ""
        praises_theot = ""

        for raw in mat_clean.splitlines():
            s = raw.strip()
            if not s:
                continue
            low = s.lower().strip("*# ")
            if low.startswith("sunday matins"):
                continue
            if low.startswith("everything resurrectional until the polyeley"):
                bucket = "psalm_136"
                continue
            if low.startswith("hosts of angels"):
                bucket = "post_psalm50"
                continue
            if low.startswith("everything resurrectional to psalm 50"):
                bucket = "post_psalm50"
                continue
            if low.startswith("canon"):
                bucket = "canon"
                continue
            if low.startswith("holy is the lord"):
                continue
            if low.startswith("exapostilarion"):
                bucket = "exap"
                continue
            if low.startswith("stichera at the praises"):
                bucket = "praises"
                continue

            if bucket == "psalm_136":
                ps136_lines.append(s)
            elif bucket == "post_psalm50":
                post_ps50_lines.append(s)
            elif bucket == "canon":
                canon_lines.append(s)
            elif bucket == "exap":
                if low.startswith("glory be"):
                    exap_glory = (exap_glory + "\n\n" + s).strip()
                elif low.startswith("now and"):
                    exap_theot = (exap_theot + "\n\n" + s).strip()
            elif bucket == "praises":
                if low.startswith(
                    ("from the resurrectional tone", "stichera from the resurrectional")
                ):
                    continue
                if low.startswith("glory be"):
                    praises_dox = s
                elif low.startswith("now and"):
                    praises_theot = s
                else:
                    praises_items.append(s)

        return {
            "psalm_136": "\n\n".join(ps136_lines).strip(),
            "post_psalm50": "\n\n".join(post_ps50_lines).strip(),
            "canon_ode_9": "\n\n".join(canon_lines).strip(),
            "exapostilarion_glory": exap_glory,
            "exapostilarion_theotokion": exap_theot,
            "stichera_praises": praises_items,
            "doxastichon_praises": praises_dox,
            "theotokion_praises": praises_theot,
        }

    @staticmethod
    def _split_vespers_matins_text(raw_block: str) -> tuple[str, str]:
        lines = raw_block.splitlines()
        vesp_lines: list[str] = []
        mat_lines: list[str] = []
        mode = "vesp"
        for l in lines:
            s = l.strip()
            if s.upper().startswith("VESPERS"):
                mode = "vesp"
                continue
            if s.upper().startswith("MATINS"):
                mode = "mat"
                continue
            if mode == "vesp":
                vesp_lines.append(l)
            else:
                mat_lines.append(l)
        return "\n".join(vesp_lines).strip(), "\n".join(mat_lines).strip()

    def _parse_calendar_and_menaion(
        self,
        supp_lines: list[str],
        tmen_lines: list[str],
        men_lines: list[str],
        men_json: dict[str, Any],
        global_pool: dict[str, str],
        canonical_blocks: dict[str, str],
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        # 1. Parse all 366 days from 8. Church Calendar (JERUSALEM MATINS SUPPLEMENTAL.txt L461+)
        cal_by_month: dict[int, list[tuple[int, str, str]]] = {m: [] for m in range(1, 13)}
        cur_m: Optional[int] = None
        cal_start_idx = next(
            (i for i, ln in enumerate(supp_lines) if "8. Church Calendar" in ln),
            458,
        )
        for l in supp_lines[cal_start_idx:]:
            s = l.strip()
            if not s:
                continue
            if s in MONTH_NAMES:
                cur_m = MONTH_NAMES.index(s) + 1
                continue
            m = re.match(r"^(\d{1,2})\s*(⊕|\+|✠)?\s*(.+)$", s)
            if m and cur_m:
                cal_by_month[cur_m].append(
                    (int(m.group(1)), m.group(2) or "", m.group(3).strip())
                )

        # 2. Parse TROPARIA MENAION.txt into 366 daily entries + movable Menaion blocks
        body_prefixes = (
            "Troparion",
            "Troparia",
            "Another Troparion",
            "Kontakion",
            "Kontakia",
            "Another Kontakion",
            "Glory",
            "Now and",
            "Dismissal",
            "Readings",
            "The readings",
            "For ",
            "Prokimenon",
            "Prokimena",
            "Alleluia",
            "Communion",
            "Magnification",
            "Exaltation",
            "Instead of",
            "Irmos",
            "Hirmos",
            "Song",
            "Verse",
            "At the Liturgy",
            "At Vespers",
            "At Matins",
            "If ",
            "On ",
            "Note",
            "When ",
            "From ",
            "Until ",
            "During ",
        )
        movable_prefixes = (
            "Sunday of Christ the King",
            "Sunday of the Holy Forefathers",
            "Sunday of the Forefathers",
            "Sunday before Christmas",
            "Sunday before the Nativity",
            "Sunday following Dec. 18",
            "Sunday after Christmas",
            "Sunday after the Nativity",
            "Saturday before",
            "Saturday after",
        )

        tmen_months_raw: dict[int, list[str]] = {m: [] for m in range(1, 13)}
        cur_m = None
        for l in tmen_lines:
            s = l.strip()
            if not s:
                continue
            hdr_m = next(
                (idx + 1 for idx, mn in enumerate(MONTH_NAMES) if s.startswith(mn) and len(s) < 25),
                None,
            )
            if hdr_m:
                cur_m = hdr_m
                continue
            if cur_m:
                tmen_months_raw[cur_m].append(s)

        movable_tmen: dict[str, dict[str, str]] = {}
        day_entries_by_mmdd: dict[str, dict[str, Any]] = {}

        for m_idx in range(1, 13):
            day_groups: list[tuple[str, list[str]]] = []
            cur_mov_key: Optional[str] = None
            cur_mov_lines: list[str] = []

            for s in tmen_months_raw[m_idx]:
                if s.startswith(movable_prefixes):
                    if cur_mov_key and cur_mov_lines:
                        movable_tmen[cur_mov_key] = self._split_troparia_kontakia_lines(
                            cur_mov_lines, global_pool, canonical_blocks
                        )
                        movable_tmen[cur_mov_key]["heading"] = cur_mov_lines[0]
                    low_s = s.lower()
                    if "christ the king" in low_s:
                        cur_mov_key = "christ_the_king"
                    elif "forefathers" in low_s:
                        cur_mov_key = "sunday_of_forefathers"
                    elif "before" in low_s and ("nativity" in low_s or "christmas" in low_s):
                        cur_mov_key = "sunday_before_christmas"
                    elif "after" in low_s and ("nativity" in low_s or "christmas" in low_s):
                        cur_mov_key = "sunday_after_christmas"
                    else:
                        cur_mov_key = f"movable_{m_idx}_{len(movable_tmen)}"
                    cur_mov_lines = [s]
                    continue

                is_body = s.startswith(body_prefixes)
                if not is_body:
                    if cur_mov_key and cur_mov_lines:
                        movable_tmen[cur_mov_key] = self._split_troparia_kontakia_lines(
                            cur_mov_lines[1:], global_pool, canonical_blocks
                        )
                        movable_tmen[cur_mov_key]["heading"] = cur_mov_lines[0]
                        cur_mov_key = None
                        cur_mov_lines = []
                    day_groups.append((s, []))
                else:
                    if cur_mov_key is not None:
                        cur_mov_lines.append(s)
                    elif day_groups:
                        day_groups[-1][1].append(s)

            if cur_mov_key and cur_mov_lines:
                movable_tmen[cur_mov_key] = self._split_troparia_kontakia_lines(
                    cur_mov_lines[1:], global_pool, canonical_blocks
                )
                movable_tmen[cur_mov_key]["heading"] = cur_mov_lines[0]

            cal_days = cal_by_month[m_idx]
            for idx_in_m, (day_num, cal_sym, cal_title) in enumerate(cal_days):
                mmdd = f"{m_idx:02d}{day_num:02d}"
                tmen_hdr, tmen_body = (
                    day_groups[idx_in_m]
                    if idx_in_m < len(day_groups)
                    else (cal_title, [])
                )
                tmen_sym_match = re.match(r"^(⊕|\+|✠)\s*", tmen_hdr)
                eff_sym_char = cal_sym or (tmen_sym_match.group(1) if tmen_sym_match else "")
                sym_map = {"⊕": "major", "+": "litiya", "✠": "polyeleos", "": "simple"}
                stamford_symbol = sym_map.get(eff_sym_char, "simple")

                if mmdd in LORD_MAJOR_DATES:
                    feast_class = "lord"
                elif mmdd in THEOTOKOS_MAJOR_DATES or mmdd == "1209":
                    feast_class = "theotokos"
                elif mmdd in SAINT_MAJOR_DATES:
                    feast_class = "saint_major"
                else:
                    feast_class = "saint"

                explicit_common = _infer_common_from_text(tmen_hdr, explicit_only=True)
                if feast_class == "theotokos":
                    inferred_common = "theotokos"
                elif feast_class == "lord":
                    inferred_common = "lord"
                else:
                    inferred_common = (
                        explicit_common
                        or _infer_common_from_text(cal_title, explicit_only=False)
                        or _infer_common_from_text(tmen_hdr, explicit_only=False)
                        or "martyr"
                    )

                split_tk = self._split_troparia_kontakia_lines(
                    tmen_body, global_pool, canonical_blocks
                )

                # Attach JSON Menaion proper slots if present
                json_prefix = f"menaion.{mmdd}."
                json_slots: dict[str, str] = {}
                for jk, jv in men_json.items():
                    if jk.startswith(json_prefix):
                        short_slot = jk[len(json_prefix) :]
                        json_slots[short_slot] = self._expand_incipits_and_clean_ellipses(
                            self._extract_json_text(jv),
                            global_pool,
                            canonical_blocks=canonical_blocks,
                        )

                # Span lookup (Prefeast / Postfeast / Leave-taking)
                feast_span_role: Optional[str] = None
                feast_span_ref: Optional[dict[str, Any]] = None
                for sp in FEAST_SEASON_SPANS:
                    if mmdd in sp["prefeast"]:
                        feast_span_role = "prefeast"
                        feast_span_ref = sp
                        break
                    if mmdd in sp["postfeast"]:
                        feast_span_role = "postfeast"
                        feast_span_ref = sp
                        break
                    if mmdd == sp["leavetaking"]:
                        feast_span_role = "leavetaking"
                        feast_span_ref = sp
                        break

                day_entries_by_mmdd[mmdd] = {
                    "mmdd": mmdd,
                    "day_num": day_num,
                    "calendar_title": cal_title,
                    "menaion_heading": tmen_hdr,
                    "stamford_symbol": stamford_symbol,
                    "symbol_glyph": eff_sym_char,
                    "feast_class": feast_class,
                    "explicit_common": explicit_common,
                    "common_category": inferred_common,
                    "plural_saints_in_title": _detect_plural_saints_in_title(cal_title),
                    "troparion": split_tk["troparion"],
                    "kontakion": split_tk["kontakion"],
                    "dismissal": split_tk["dismissal"],
                    "readings_note": split_tk["readings"],
                    "feast_span_role": feast_span_role,
                    "feast_span_feast_mmdd": feast_span_ref["feast_mmdd"] if feast_span_ref else None,
                    "feast_span_name": feast_span_ref["feast_name"] if feast_span_ref else None,
                    "feast_span_class": feast_span_ref["feast_class"] if feast_span_ref else None,
                    "json_slots": json_slots,
                }

        # 3. Parse full printed services in MENAION.txt by date / special header
        menaion_full_sections = self._parse_menaion_txt_sections(
            men_lines, global_pool, canonical_blocks
        )
        for mmdd, day_rec in day_entries_by_mmdd.items():
            if mmdd in menaion_full_sections:
                day_rec["menaion_printed_sections"] = menaion_full_sections[mmdd]
                if "matins" in menaion_full_sections[mmdd]:
                    day_rec["menaion_matins_slots"] = self._parse_menaion_matins_slots(
                        menaion_full_sections[mmdd]["matins"]
                    )

        # Resolve cross-date Troparia/Kontakia pointers ONLY for non-span days (avoid Feast/Prefeast JSON hijacking)
        for mmdd, day_rec in day_entries_by_mmdd.items():
            if day_rec["feast_span_role"] is None and mmdd not in {"1218", "1219"}:
                if not day_rec["troparion"] and "json_slots" in day_rec:
                    jt = day_rec["json_slots"].get("troparion", "")
                    if jt:
                        day_rec["troparion"] = jt
                if not day_rec["kontakion"] and "json_slots" in day_rec:
                    jk = day_rec["json_slots"].get("kontakion", "")
                    if jk:
                        day_rec["kontakion"] = jk

        # Attach Prefeast Troparia/Kontakia/Matins pointers across every Prefeast span
        for sp in FEAST_SEASON_SPANS:
            pref_key = sp.get("menaion_prefeast_key")
            pref_mat_slots = (
                self._parse_menaion_matins_slots(menaion_full_sections[pref_key]["matins"])
                if pref_key
                and pref_key in menaion_full_sections
                and "matins" in menaion_full_sections[pref_key]
                else {}
            )
            for p_mmdd in sp["prefeast"]:
                anchor_mmdd = sp["prefeast"][0]
                if sp["feast_mmdd"] == "0106" and p_mmdd == "0105":
                    anchor_mmdd = "0105"
                elif sp["feast_mmdd"] == "1225":
                    anchor_mmdd = "1224" if p_mmdd == "1224" else "1220"
                anchor_rec = day_entries_by_mmdd.get(anchor_mmdd, {})
                p_rec = day_entries_by_mmdd.get(p_mmdd)
                if p_rec is None:
                    continue
                p_rec["prefeast_troparion"] = anchor_rec.get("troparion", "")
                p_rec["prefeast_kontakion"] = anchor_rec.get("kontakion", "")
                if pref_mat_slots:
                    p_rec["prefeast_matins_slots"] = pref_mat_slots

        # Resolve Movable Menaion Troparia/Kontakia pointer lines (Forefathers & Sunday before Christmas)
        if "sunday_of_forefathers" in movable_tmen:
            ff_blk = movable_tmen["sunday_of_forefathers"]
            ff_trop_lines = [
                ln
                for ln in ff_blk.get("troparion", "").splitlines()
                if "for the kontakion" not in ln.lower()
            ]
            ff_blk["troparion"] = "\n".join(ff_trop_lines).strip()
            ff_blk["kontakion"] = day_entries_by_mmdd["1217"]["kontakion"]

        if "sunday_before_christmas" in movable_tmen:
            sbc_blk = movable_tmen["sunday_before_christmas"]
            sbc_blk["troparion"] = day_entries_by_mmdd["1217"]["troparion"]
            sbc_blk["kontakion"] = day_entries_by_mmdd["1217"]["kontakion"]
            sbc_blk["prefeast_troparion_20_23"] = day_entries_by_mmdd["1220"]["troparion"]
            sbc_blk["prefeast_kontakion_20_23"] = day_entries_by_mmdd["1220"]["kontakion"]
            sbc_blk["prefeast_troparion_24"] = day_entries_by_mmdd["1224"]["troparion"]
            sbc_blk["prefeast_kontakion_24"] = (
                day_entries_by_mmdd["1224"]["kontakion"]
                or day_entries_by_mmdd["1220"]["kontakion"]
            )

        printed_movable_sections: dict[str, dict[str, Any]] = {}
        for k, v in menaion_full_sections.items():
            if not re.fullmatch(r"\d{4}", k):
                sec_copy: dict[str, Any] = dict(v)
                if "matins" in sec_copy:
                    sec_copy["matins_slots"] = self._parse_menaion_matins_slots(
                        sec_copy["matins"]
                    )
                printed_movable_sections[k] = sec_copy

        movable_menaion_out = {
            "troparia_blocks": movable_tmen,
            "printed_sections": printed_movable_sections,
        }
        return day_entries_by_mmdd, movable_menaion_out

    def _parse_menaion_txt_sections(
        self,
        men_lines: list[str],
        global_pool: dict[str, str],
        canonical_blocks: dict[str, str],
    ) -> dict[str, dict[str, str]]:
        # Exact section map from MENAION.txt verified line anchors
        anchors: tuple[tuple[str, int, int], ...] = (
            ("0101", 2, 130),
            ("prefeast_0106", 131, 210),
            ("royal_hours_0105", 211, 488),
            ("0106", 489, 873),
            ("postfeast_0106", 874, 955),
            ("0130", 956, 1078),
            ("0202", 1079, 1245),
            ("postfeast_0202", 1246, 1331),
            ("0325", 1332, 1457),
            ("postfeast_0325", 1458, 1480),
            ("0423", 1481, 1511),
            ("0503", 1512, 1599),
            ("0814", 1512, 1599),
            ("0506", 1600, 1613),
            ("0508", 1614, 1703),
            ("0509", 1704, 1731),
            ("0511", 1732, 1829),
            ("0521", 1830, 1922),
            ("0624", 1923, 2069),
            ("0629", 2070, 2210),
            ("0710", 2211, 2304),
            ("0711", 2305, 2320),
            ("0715", 2321, 2420),
            ("0719", 2421, 2436),
            ("0720", 2437, 2547),
            ("0722", 2548, 2563),
            ("0724", 2564, 2660),
            ("0725", 2661, 2695),
            ("0801", 2696, 2718),
            ("0806", 2719, 2880),
            ("postfeast_0806", 2881, 2956),
            ("0815", 2957, 3112),
            ("postfeast_0815", 3113, 3198),
            ("0829", 3199, 3316),
            ("0901", 3317, 3345),
            ("0908", 3346, 3470),
            ("0909", 3471, 3502),
            ("0914", 3503, 3685),
            ("postfeast_0914", 3686, 3759),
            ("0923", 3760, 3797),
            ("1001", 3798, 3935),
            ("1026", 3936, 3967),
            ("christ_the_king", 3968, 4100),
            ("1108", 4101, 4219),
            ("1112", 4220, 4342),
            ("1121", 4343, 4380),
            ("1206", 4381, 4500),
            ("1209", 4501, 4643),
            ("sunday_of_forefathers", 4644, 4691),
            ("1217", 4692, 4718),
            ("sunday_before_christmas", 4719, 4784),
            ("prefeast_1225", 4785, 4852),
            ("royal_hours_1224", 4853, 5122),
            ("1225", 5123, 5363),
            ("1226", 5364, 5485),
            ("1227", 5486, len(men_lines)),
        )
        parsed: dict[str, dict[str, str]] = {}
        for key, start_ln, end_ln in anchors:
            chunk_lines = men_lines[start_ln - 1 : end_ln]
            sub_map: dict[str, list[str]] = {"header": []}
            cur_sub = "header"
            for l in chunk_lines:
                u = l.strip().upper()
                if u == "VESPERS":
                    cur_sub = "vespers"
                    sub_map.setdefault(cur_sub, [])
                    continue
                if u == "GREAT COMPLINE WITH LITIYA":
                    cur_sub = "great_compline"
                    sub_map.setdefault(cur_sub, [])
                    continue
                if u == "MATINS":
                    cur_sub = "matins"
                    sub_map.setdefault(cur_sub, [])
                    continue
                if u == "THE GREAT BLESSING OF WATER":
                    cur_sub = "blessing_of_water"
                    sub_map.setdefault(cur_sub, [])
                    continue
                if u in {"FIRST HOUR", "THIRD HOUR", "SIXTH HOUR", "NINTH HOUR"}:
                    cur_sub = u.lower().replace(" ", "_")
                    sub_map.setdefault(cur_sub, [])
                    continue
                sub_map.setdefault(cur_sub, []).append(l)

            parsed[key] = {
                sk: self._expand_incipits_and_clean_ellipses(
                    "\n".join(sv).strip(), global_pool, canonical_blocks=canonical_blocks
                )
                for sk, sv in sub_map.items()
                if "\n".join(sv).strip()
            }
        return parsed

    def _parse_triodion_and_supplement(
        self,
        lenten_lines: list[str],
        floral_lines: list[str],
        supp_lines: list[str],
        appendix_lines: list[str],
        tcal_lines: list[str],
        global_pool: dict[str, str],
        canonical_blocks: dict[str, str],
    ) -> dict[str, Any]:
        def sl(lines: list[str], a: int, b: int) -> str:
            return self._expand_incipits_and_clean_ellipses(
                _slice_1based(lines, a, b), global_pool, canonical_blocks=canonical_blocks
            )

        lenten_map = {
            "publican_pharisee": {
                "title": "Sunday of the Publican and Pharisee",
                "vespers": sl(lenten_lines, 3, 28),
                "matins": sl(lenten_lines, 29, 78),
                "troparia_block": sl(tcal_lines, 252, 255),
            },
            "prodigal_son": {
                "title": "Sunday of the Prodigal Son",
                "vespers": sl(lenten_lines, 80, 105),
                "matins": sl(lenten_lines, 106, 162),
                "troparia_block": sl(tcal_lines, 256, 259),
            },
            "meatfare_saturday": {
                "title": "Saturday of the Departed (Meatfare Saturday)",
                "vespers": sl(lenten_lines, 164, 250),
                "matins": sl(lenten_lines, 251, 330),
                "troparia_block": sl(tcal_lines, 260, 267),
            },
            "meatfare_sunday": {
                "title": "Meatfare Sunday",
                "vespers": sl(lenten_lines, 332, 357),
                "matins": sl(lenten_lines, 358, 399),
                "troparia_block": sl(tcal_lines, 268, 271),
            },
            "cheesefare_sunday": {
                "title": "Cheesefare Sunday",
                "vespers": sl(lenten_lines, 401, 426),
                "matins": sl(lenten_lines, 427, 474),
                "sunday_evening_vespers": sl(lenten_lines, 475, 514),
                "troparia_block": sl(tcal_lines, 278, 281),
            },
            "lent_sunday_1": {
                "title": "First Sunday of the Great Fast",
                "vespers": sl(lenten_lines, 516, 541),
                "matins": sl(lenten_lines, 542, 581),
                "sunday_evening_vespers": sl(lenten_lines, 582, 622),
                "troparia_block": sl(tcal_lines, 288, 293),
            },
            "lent_sunday_2": {
                "title": "Second Sunday of the Great Fast",
                "vespers_base": sl(lenten_lines, 624, 627),
                "matins_base": sl(lenten_lines, 628, 659),
                "sunday_evening_vespers": sl(lenten_lines, 660, 693),
                "palamas_vespers": sl(appendix_lines, 3, 28),
                "palamas_matins": sl(appendix_lines, 29, 90),
                "troparia_block": sl(tcal_lines, 294, 297),
            },
            "lent_sunday_3": {
                "title": "Third Sunday of the Great Fast (Veneration of the Cross)",
                "vespers": sl(lenten_lines, 698, 725),
                "matins": sl(lenten_lines, 726, 775),
                "sunday_evening_vespers": sl(lenten_lines, 776, 809),
                "troparia_block": sl(tcal_lines, 298, 305),
            },
            "lent_sunday_4": {
                "title": "Fourth Sunday of the Great Fast (St. John Climacus)",
                "vespers": "",
                "matins": sl(lenten_lines, 814, 845),
                "sunday_evening_vespers": sl(lenten_lines, 846, 877),
                "troparia_block": sl(tcal_lines, 306, 309),
            },
            "matins_with_prostrations": {
                "title": "Matins with Prostrations (Great Canon of St. Andrew of Crete)",
                "matins": sl(lenten_lines, 878, 1245),
            },
            "lent_sunday_5": {
                "title": "Fifth Sunday of the Great Fast (St. Mary of Egypt)",
                "vespers": "",
                "matins": sl(lenten_lines, 1250, 1283),
                "sunday_evening_vespers": sl(lenten_lines, 1284, len(lenten_lines)),
                "troparia_block": sl(tcal_lines, 316, 319),
            },
        }

        lenten_tcal_ranges: dict[str, tuple[int, int]] = {
            "publican_pharisee": (252, 255),
            "prodigal_son": (256, 259),
            "meatfare_saturday": (260, 267),
            "meatfare_sunday": (268, 271),
            "cheesefare_sunday": (278, 281),
            "lent_sunday_1": (288, 293),
            "lent_sunday_2": (294, 297),
            "lent_sunday_3": (298, 305),
            "lent_sunday_4": (306, 309),
            "lent_sunday_5": (316, 319),
        }
        for l_key, (ta, tb) in lenten_tcal_ranges.items():
            raw_tcal = [l.strip() for l in tcal_lines[ta - 1 : tb] if l.strip()]
            while raw_tcal and not raw_tcal[0].lower().startswith(
                ("troparion", "troparia", "kontakion", "kontakia", "glory", "now and")
            ):
                raw_tcal.pop(0)
            split_l = self._split_troparia_kontakia_lines(
                raw_tcal, global_pool, canonical_blocks
            )
            lenten_map[l_key]["seasonal_troparion"] = split_l["troparion"]
            lenten_map[l_key]["seasonal_kontakion"] = split_l["kontakion"]

        for sun_key in ("publican_pharisee", "prodigal_son"):
            ms = self._parse_triodion_sunday_matins_slots(lenten_map[sun_key]["matins"])
            if not ms["post_psalm50"] and sun_key == "prodigal_son":
                ms["post_psalm50"] = lenten_map["publican_pharisee"]["matins_slots"][
                    "post_psalm50"
                ]
            lenten_map[sun_key]["matins_slots"] = ms

        floral_map = {
            "lazarus_saturday": {
                "title": "Saturday of Lazarus",
                "vespers": sl(floral_lines, 4, 53),
                "matins": sl(floral_lines, 54, 101),
                "troparia_block": sl(tcal_lines, 320, 327),
            },
            "palm_sunday": {
                "title": "Palm Sunday (Entrance of Our Lord into Jerusalem)",
                "vespers": sl(floral_lines, 106, 158),
                "matins": sl(floral_lines, 159, 267),
                "sunday_evening_vespers": sl(floral_lines, 268, 297),
                "troparia_block": sl(tcal_lines, 328, 340),
            },
            "great_monday": {
                "title": "Great and Holy Monday",
                "matins": sl(floral_lines, 299, 349),
                "vespers": sl(floral_lines, 350, 375),
                "troparia_block": sl(tcal_lines, 341, 348),
            },
            "great_tuesday": {
                "title": "Great and Holy Tuesday",
                "matins": sl(floral_lines, 376, 421),
                "vespers": sl(floral_lines, 422, 447),
                "troparia_block": sl(tcal_lines, 349, 356),
            },
            "great_wednesday": {
                "title": "Great and Holy Wednesday",
                "matins": sl(floral_lines, 448, 498),
                "vespers": sl(floral_lines, 499, 534),
                "troparia_block": sl(tcal_lines, 357, 364),
            },
            "great_thursday": {
                "title": "Great and Holy Thursday",
                "matins": sl(floral_lines, 535, 580),
                "vespers": sl(floral_lines, 581, 657),
                "troparia_block": sl(tcal_lines, 365, 381),
            },
            "great_friday": {
                "title": "Great and Holy Friday",
                "passion_matins": sl(floral_lines, 659, 874),
                "royal_hours": sl(floral_lines, 875, 1236),
                "shroud_vespers": sl(floral_lines, 1237, 1327),
                "troparia_block": sl(tcal_lines, 371, 381),
            },
            "great_saturday": {
                "title": "Great and Holy Saturday",
                "jerusalem_matins": sl(floral_lines, 1329, 1588)
                + "\n\n### Text of the Three Stations (Supplement pp. 1338–1340)\n\n"
                + sl(supp_lines, 1, 91),
                "vespers": sl(floral_lines, 1589, 1693),
                "troparia_block": sl(tcal_lines, 382, 385),
            },
            "pascha": {
                "title": "The Resurrection of Our Lord Jesus Christ (Pascha)",
                "paschal_matins": sl(floral_lines, 1695, 1938),
                "artos_and_food_blessings": sl(floral_lines, 1939, 1984),
                "paschal_hours": sl(floral_lines, 1985, 2017),
                "vespers": sl(floral_lines, 2018, 2053),
                "bright_week_matins": sl(floral_lines, 2054, 2064),
            },
            "thomas_sunday": {
                "title": "Sunday of St. Thomas",
                "vespers": sl(floral_lines, 2069, 2116),
                "matins": sl(floral_lines, 2117, 2192),
                "troparia_block": sl(tcal_lines, 386, 393),
            },
            "myrrhbearing_women": {
                "title": "Sunday of the Myrrh-bearing Women",
                "vespers": sl(floral_lines, 2194, 2229),
                "matins": sl(floral_lines, 2230, 2271),
                "sunday_evening_vespers": sl(floral_lines, 2272, 2301),
                "troparia_block": sl(tcal_lines, 394, 403),
            },
            "paralytic_sunday": {
                "title": "Sunday of the Paralytic",
                "vespers": sl(floral_lines, 2303, 2330),
                "matins": sl(floral_lines, 2331, 2370),
                "sunday_evening_vespers": sl(floral_lines, 2371, 2400),
                "troparia_block": sl(tcal_lines, 404, 409),
            },
            "mid_pentecost": {
                "title": "Mid-Pentecost",
                "vespers": sl(floral_lines, 2401, 2436),
                "matins": sl(floral_lines, 2437, 2484),
                "troparia_block": sl(tcal_lines, 410, 415),
            },
            "samaritan_woman": {
                "title": "Sunday of the Samaritan Woman",
                "vespers": sl(floral_lines, 2486, 2515),
                "matins": sl(floral_lines, 2516, 2567),
                "sunday_evening_vespers": sl(floral_lines, 2568, 2596),
                "troparia_block": sl(tcal_lines, 416, 423),
            },
            "blind_man": {
                "title": "Sunday of the Man Born Blind",
                "vespers": sl(floral_lines, 2598, 2627),
                "matins": sl(floral_lines, 2628, 2679),
                "sunday_evening_vespers": sl(floral_lines, 2680, 2709),
                "troparia_block": sl(tcal_lines, 424, 429),
            },
            "pascha_leavetaking": {
                "title": "Leave-taking of Pascha",
                "rubrics_and_propers": sl(floral_lines, 2710, 2717),
                "troparia_block": sl(tcal_lines, 424, 429),
            },
            "ascension": {
                "title": "Ascension of Our Lord Jesus Christ",
                "vespers": sl(floral_lines, 2719, 2771),
                "matins": sl(floral_lines, 2772, 2855),
                "thursday_evening_vespers": sl(floral_lines, 2856, 2875),
                "troparia_block": sl(tcal_lines, 430, 437),
            },
            "holy_fathers_sunday": {
                "title": "Sunday of the Holy Fathers of the First Nicene Council",
                "vespers": sl(floral_lines, 2877, 2912),
                "matins": sl(floral_lines, 2913, 2966),
                "sunday_evening_vespers": sl(floral_lines, 2967, 2986),
                "troparia_block": sl(tcal_lines, 438, 447),
            },
            "pentecost_sunday": {
                "title": "Pentecost Sunday (Descent of the Holy Spirit)",
                "vespers": sl(floral_lines, 2988, 3040),
                "matins": sl(floral_lines, 3041, 3112),
                "kneeling_vespers": sl(floral_lines, 3113, 3194),
                "troparia_block": sl(tcal_lines, 448, 455),
            },
            "holy_spirit_monday": {
                "title": "Monday of the Holy Spirit",
                "rubrics_and_propers": sl(floral_lines, 3195, 3203),
                "troparia_block": sl(tcal_lines, 448, 455),
            },
            "all_saints_sunday": {
                "title": "Sunday of All Saints",
                "vespers": sl(floral_lines, 3205, 3243),
                "matins": sl(floral_lines, 3244, 3297),
                "troparia_block": sl(tcal_lines, 456, 463),
            },
            "holy_eucharist": {
                "title": "Feast of the Most Holy Eucharist",
                "vespers": sl(floral_lines, 3300, 3348),
                "matins": sl(floral_lines, 3349, 3437),
                "evening_vespers": sl(floral_lines, 3438, 3474),
                "troparia_block": sl(tcal_lines, 464, 473),
            },
            "christ_lover_of_mankind": {
                "title": "Feast of Christ the Lover of Mankind",
                "vespers": sl(floral_lines, 3476, 3523),
                "matins": sl(floral_lines, 3524, 3598),
                "evening_vespers": sl(floral_lines, 3599, 3615),
                "troparia_block": sl(tcal_lines, 474, 484),
            },
            "compassion_of_theotokos": {
                "title": "The Compassion of the Most Holy Theotokos",
                "vespers": sl(floral_lines, 3617, 3651),
                "matins": sl(floral_lines, 3652, 3710),
                "troparia_block": sl(tcal_lines, 485, 490),
            },
            "all_saints_rus_ukraine": {
                "title": "Feast of All the Saints of Rus’-Ukraine",
                "vespers": sl(floral_lines, 3715, 3752),
                "matins": sl(floral_lines, 3753, len(floral_lines)),
                "troparia_block": sl(tcal_lines, 491, 497),
            },
        }

        supplement_rites = {
            "te_deum": sl(supp_lines, 98, 115),
            "supplication": sl(supp_lines, 116, 143),
            "panakhyda": sl(supp_lines, 144, 171),
            "short_typicon_reference": sl(supp_lines, 172, 246),
        }

        return {
            "lenten": lenten_map,
            "floral": floral_map,
            "supplement": supplement_rites,
        }

    def _build_index(self) -> dict[str, Any]:
        txt_files = (
            "HOROLOGION.txt",
            "OCTOECHOS_Tone1.txt",
            "OCTOECHOS_Tone2.txt",
            "OCTOECHOS_Tone3.txt",
            "OCTOECHOS_Tone4.txt",
            "OCTOECHOS_Tone5.txt",
            "OCTOECHOS_Tone6.txt",
            "OCTOECHOS_Tone7.txt",
            "OCTOECHOS_Tone8.txt",
            "RESURRECTION GOSPELS, EXAPOSTILARIA AND GOSPEL STICHERA.txt",
            "LENTEN_TRIODION.txt",
            "FLORAL_TRIODION.txt",
            "MENAION.txt",
            "COMMON OF THE SAINTS.txt",
            "TROPARIA CALENDAR THEOTOKIA.txt",
            "TROPARIA MENAION.txt",
            "JERUSALEM MATINS SUPPLEMENTAL.txt",
            "APPENDIX.txt",
        )
        raw_txt_map = {fn: _read_lines(self.txt_dir / fn) for fn in txt_files}
        global_pool = self._build_paragraph_pool(raw_txt_map)

        horologion, canonical_blocks = self._parse_horologion(
            raw_txt_map["HOROLOGION.txt"],
            raw_txt_map["APPENDIX.txt"],
            global_pool,
        )

        eoth_json = self._load_json_asset("text_eothinon.json")
        octo_json = self._load_json_asset("text_octoechos.json")
        gen_json = self._load_json_asset("text_general_menaion.json")
        men_json = self._load_json_asset("text_menaion.json")

        eothina = self._parse_eothina(
            raw_txt_map["RESURRECTION GOSPELS, EXAPOSTILARIA AND GOSPEL STICHERA.txt"],
            eoth_json,
        )
        tcal_parsed = self._parse_troparia_calendar_theotokia(
            raw_txt_map["TROPARIA CALENDAR THEOTOKIA.txt"],
            global_pool,
            canonical_blocks,
        )
        octoechos = self._parse_octoechos_tones(
            raw_txt_map, octo_json, tcal_parsed, global_pool, canonical_blocks
        )
        commons = self._parse_commons(
            raw_txt_map["COMMON OF THE SAINTS.txt"],
            gen_json,
            tcal_parsed["common"],
            global_pool,
            canonical_blocks,
        )
        calendar_days, movable_menaion = self._parse_calendar_and_menaion(
            raw_txt_map["JERUSALEM MATINS SUPPLEMENTAL.txt"],
            raw_txt_map["TROPARIA MENAION.txt"],
            raw_txt_map["MENAION.txt"],
            men_json,
            global_pool,
            canonical_blocks,
        )
        # Jan 7 (Synaxis of St. John the Baptist) takes Tuesday Troparion & Kontakion per TROPARIA MENAION.txt
        if "0107" in calendar_days and "2" in tcal_parsed["daily"]:
            tue_tk = tcal_parsed["daily"]["2"]
            if not calendar_days["0107"]["troparion"] and tue_tk.get("troparion"):
                calendar_days["0107"]["troparion"] = tue_tk["troparion"]
            if not calendar_days["0107"]["kontakion"] and tue_tk.get("kontakion"):
                calendar_days["0107"]["kontakion"] = tue_tk["kontakion"]
        seasonal = self._parse_triodion_and_supplement(
            raw_txt_map["LENTEN_TRIODION.txt"],
            raw_txt_map["FLORAL_TRIODION.txt"],
            raw_txt_map["JERUSALEM MATINS SUPPLEMENTAL.txt"],
            raw_txt_map["APPENDIX.txt"],
            raw_txt_map["TROPARIA CALENDAR THEOTOKIA.txt"],
            global_pool,
            canonical_blocks,
        )

        return {
            "cache_version": self.CACHE_VERSION,
            "corpus_sha256": self.corpus_sha256,
            "horologion": horologion,
            "eothina": eothina,
            "daily_troparia": tcal_parsed["daily"],
            "octoechos": octoechos,
            "commons": commons,
            "calendar_days": calendar_days,
            "movable_menaion": movable_menaion,
            "seasonal": seasonal,
        }

    def get_day_record(self, month: int, day: int) -> dict[str, Any]:
        mmdd = f"{month:02d}{day:02d}"
        rec = self.index["calendar_days"].get(mmdd)
        if not rec:
            raise KeyError(f"Missing Stamford calendar entry for {mmdd}")
        return rec

    def get_tone(self, tone: int) -> dict[str, Any]:
        return self.index["octoechos"][str(tone)]

    def get_eothinon(self, eothinon: int) -> dict[str, str]:
        return self.index["eothina"][str(eothinon)]

    def get_common(self, category: str) -> dict[str, Any]:
        commons = self.index["commons"]
        if category in commons:
            return commons[category]
        return commons["martyr"]
