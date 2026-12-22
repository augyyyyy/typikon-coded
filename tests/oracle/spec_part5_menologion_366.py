"""
Clean-Room 366-Day Fixed Menologion Specification.

Parsed directly from the canonical 2010 Lviv (Dolnytsky) Typikon Part V s 5.3:
Data/Service Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part5_temple.md

Zero imports from engine/ or digest/ (enforced by test_ast_isolation.py).
"""

from __future__ import annotations

import functools
import re
from pathlib import Path
from typing import Dict, Tuple

from tests.oracle.models import OracleMenologionEntry

REPO_ROOT = Path(__file__).resolve().parents[2]
PART5_PATH = (
    REPO_ROOT
    / "Data"
    / "Service Books"
    / "Typikon"
    / "Monuments"
    / "2010_Lviv_Typikon"
    / "Final_Dolnytsky_part5_temple.md"
)

_MONTH_HEADER_RE = re.compile(
    r"^\*\*5\.3\.(\d{1,2})\s+(September|October|November|December|January|February|March|April|May|June|July|August)\b",
    re.IGNORECASE,
)
_DAY_LINE_RE = re.compile(
    r"^\*\s+\*\*(\d{1,2})\*\*\s+\*\*(\[[^\]]+\])\*\*\s+(.+)$"
)
_FOOTNOTE_RE = re.compile(r"\[\^\d+\]")

_MONTH_NAME_TO_NUM = {
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
}

_RANK_CODE_TO_CLASS = {
    "[LORD]": "Class I — Great Feast",
    "[MOG]": "Class I — Great Feast",
    "[VIGIL]": "Class II — Vigil",
    "[POL]": "Class III — Polyeleos",
    "[GT DOX]": "Class IV — Great Doxology",
    "[6 SM]": "Class V — Six-Stichera",
    "[4 A+G]": "Class V — Simple",
    "[4 TR]": "Class V — Simple",
    "[4 NO]": "Class V — Simple",
}


@functools.lru_cache(maxsize=1)
def load_366_menologion() -> Dict[Tuple[int, int], OracleMenologionEntry]:
    """Parse all 366 fixed Menologion entries from Dolnytsky Part V s 5.3."""
    text = PART5_PATH.read_text(encoding="utf-8")
    entries: Dict[Tuple[int, int], OracleMenologionEntry] = {}
    current_month: int | None = None
    current_sec: str = ""

    for line_no, raw_line in enumerate(text.splitlines(), 1):
        line = raw_line.strip()
        mh = _MONTH_HEADER_RE.match(line)
        if mh:
            current_sec = f"5.3.{mh.group(1)}"
            current_month = _MONTH_NAME_TO_NUM[mh.group(2).lower()]
            continue

        if current_month is None:
            continue

        dm = _DAY_LINE_RE.match(line)
        if not dm:
            continue

        day = int(dm.group(1))
        rank_code = dm.group(2).strip()
        desc = _FOOTNOTE_RE.sub("", dm.group(3)).strip()
        desc_clean = desc.replace("**", "").strip()
        parts = tuple(
            p.strip().rstrip(".")
            for p in re.split(r";", desc_clean)
            if p.strip()
        )
        entries[(current_month, day)] = OracleMenologionEntry(
            month=current_month,
            day=day,
            rank_code=rank_code,
            solemnity_class=_RANK_CODE_TO_CLASS.get(rank_code, "Class V — Simple"),
            raw_description=desc_clean,
            commemorations=parts,
            citation=f"Dolnytsky Part V §{current_sec} (l.{line_no})",
        )

    # Seam-1 (W2B4-06 / D1): 1901 Metropolitan Great Doxology decrees in 2010 Lviv Typikon
    # UKR Part 5.txt L354-356 (Oct 14 Ven. Paraskeva of Serbia) & L370-372 (Oct 28 Martyr Paraskeva of Iconium).
    for (m_dec, d_dec, ukr_cite) in (
        (10, 14, "2010_Lviv_Typikon:Part5.txt:L354-356 (1901 Metropolitan Great Doxology decree)"),
        (10, 28, "2010_Lviv_Typikon:Part5.txt:L370-372 (1901 Metropolitan Great Doxology decree)"),
    ):
        if (m_dec, d_dec) in entries:
            orig = entries[(m_dec, d_dec)]
            entries[(m_dec, d_dec)] = OracleMenologionEntry(
                month=orig.month,
                day=orig.day,
                rank_code="[GT DOX]",
                solemnity_class=_RANK_CODE_TO_CLASS["[GT DOX]"],
                raw_description=orig.raw_description,
                commemorations=orig.commemorations,
                citation=f"{orig.citation}; {ukr_cite}",
            )

    return entries


def get_menologion_entry(month: int, day: int) -> OracleMenologionEntry:
    """Return the canonical Menologion entry for (month, day)."""
    table = load_366_menologion()
    return table[(month, day)]
