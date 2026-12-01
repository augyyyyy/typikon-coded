"""
Clean-Room Specification: Dolnytsky Part II General Rubrics — All 20 Paradigms (ss 2.1-2.20).

Zero imports from engine/ or digest/ (enforced by test_ast_isolation.py).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class ParadigmSpec:
    """Clean-room specification for one of Dolnytsky's 20 General Paradigms."""
    paradigm_id: str  # "2.1" .. "2.20"
    title: str
    is_sunday: bool
    vespers_type: str  # "great_vigil" | "great_no_vigil" | "daily"
    matins_type: str  # "great_vigil" | "great_no_vigil" | "daily"
    has_polyeleos: bool
    doxology_type: str  # "great" | "small"
    lord_i_have_cried_count: int  # 10 | 8 | 6
    canon_total_troparia: int  # 14 | 12 | 8 | 6
    hours_kontakion_pattern: str  # Dolnytsky s 1.6
    citation: str


PARADIGMS_20: Dict[str, ParadigmSpec] = {
    "2.1": ParadigmSpec(
        "2.1", "Saint without Polyeleos on a Sunday", True,
        "great_vigil", "great_vigil", False, "great", 10, 14,
        "1st=Sunday; 6th=Temple; 3rd/9th=Saint/Sunday", "Dolnytsky Part II s 2.1",
    ),
    "2.2": ParadigmSpec(
        "2.2", "Saint without Polyeleos on Weekdays", False,
        "daily", "daily", False, "small", 6, 8,
        "1st=Weekday; 3rd/9th=Saint; 6th=Temple", "Dolnytsky Part II s 2.2",
    ),
    "2.3": ParadigmSpec(
        "2.3", "Saint without Polyeleos on a Saturday", False,
        "daily", "daily", False, "small", 6, 8,
        "1st/6th=Day/Temple; 3rd/9th=Saint", "Dolnytsky Part II s 2.3",
    ),
    "2.4": ParadigmSpec(
        "2.4", "Saint with Polyeleos on a Sunday", True,
        "great_vigil", "great_vigil", True, "great", 10, 14,
        "1st/6th=Sunday; 3rd/9th=Saint", "Dolnytsky Part II s 2.4",
    ),
    "2.5": ParadigmSpec(
        "2.5", "Saint with Polyeleos on Weekdays and Saturday", False,
        "great_no_vigil", "great_no_vigil", True, "great", 8, 12,
        "all_hours=Saint", "Dolnytsky Part II s 2.5",
    ),
    "2.6": ParadigmSpec(
        "2.6", "Saint with an All-Night Vigil on a Sunday", True,
        "great_vigil", "great_vigil", True, "great", 10, 14,
        "1st/6th=Sunday; 3rd/9th=Saint", "Dolnytsky Part II s 2.6",
    ),
    "2.7": ParadigmSpec(
        "2.7", "Saint with an All-Night Vigil on Weekdays and Saturday", False,
        "great_vigil", "great_vigil", True, "great", 8, 12,
        "all_hours=Saint", "Dolnytsky Part II s 2.7",
    ),
    "2.8": ParadigmSpec(
        "2.8", "Forefeast with a Saint without Polyeleos on a Sunday", True,
        "great_vigil", "great_vigil", False, "great", 10, 14,
        "1st/6th=Sunday/Forefeast; 3rd/9th=Saint", "Dolnytsky Part II s 2.8",
    ),
    "2.9": ParadigmSpec(
        "2.9", "Forefeast with a Saint without Polyeleos on Weekdays and Saturday", False,
        "daily", "daily", False, "small", 6, 12,
        "1st/6th=Forefeast; 3rd/9th=Saint", "Dolnytsky Part II s 2.9",
    ),
    "2.10": ParadigmSpec(
        "2.10", "Feast of the Lord on a Sunday and Weekdays", False,
        "great_vigil", "great_vigil", True, "great", 8, 12,
        "all_hours=Feast_of_Lord", "Dolnytsky Part II s 2.10",
    ),
    "2.11": ParadigmSpec(
        "2.11", "Feast of the Theotokos on a Sunday", True,
        "great_vigil", "great_vigil", True, "great", 10, 14,
        "1st/6th=Feast_of_Theotokos; 3rd/9th=Sunday", "Dolnytsky Part II s 2.11",
    ),
    "2.12": ParadigmSpec(
        "2.12", "Feast of the Theotokos on Weekdays", False,
        "great_vigil", "great_vigil", True, "great", 8, 12,
        "all_hours=Feast_of_Theotokos", "Dolnytsky Part II s 2.12",
    ),
    "2.13": ParadigmSpec(
        "2.13", "Afterfeast with a Saint without Polyeleos on a Sunday", True,
        "great_vigil", "great_vigil", False, "great", 10, 14,
        "1st/6th=Feast; 3rd/9th=Saint", "Dolnytsky Part II s 2.13",
    ),
    "2.14": ParadigmSpec(
        "2.14", "Afterfeast with a Saint without Polyeleos on Weekdays and Saturday", False,
        "daily", "daily", False, "small", 6, 12,
        "1st/6th=Feast; 3rd/9th=Saint", "Dolnytsky Part II s 2.14",
    ),
    "2.15": ParadigmSpec(
        "2.15", "Afterfeast with a Saint with Polyeleos on a Sunday", True,
        "great_vigil", "great_vigil", True, "great", 10, 14,
        "1st/6th=Feast; 3rd/9th=Saint", "Dolnytsky Part II s 2.15",
    ),
    "2.16": ParadigmSpec(
        "2.16", "Afterfeast with a Saint with Polyeleos on Weekdays", False,
        "great_no_vigil", "great_no_vigil", True, "great", 8, 14,
        "1st/6th=Feast; 3rd/9th=Saint", "Dolnytsky Part II s 2.16",
    ),
    "2.17": ParadigmSpec(
        "2.17", "Afterfeast with a Saint with Vigil on a Sunday", True,
        "great_vigil", "great_vigil", True, "great", 10, 14,
        "1st/6th=Feast; 3rd/9th=Saint", "Dolnytsky Part II s 2.17",
    ),
    "2.18": ParadigmSpec(
        "2.18", "Afterfeast with a Saint with Vigil on Weekdays", False,
        "great_vigil", "great_vigil", True, "great", 8, 14,
        "1st/6th=Feast; 3rd/9th=Saint", "Dolnytsky Part II s 2.18",
    ),
    "2.19": ParadigmSpec(
        "2.19", "Apodosis of a Feast on a Sunday", True,
        "great_vigil", "great_vigil", False, "great", 10, 14,
        "all_hours=Feast_and_Sunday", "Dolnytsky Part II s 2.19",
    ),
    "2.20": ParadigmSpec(
        "2.20", "Apodosis of a Feast on Weekdays", False,
        "daily", "great_no_vigil", False, "great", 6, 12,
        "all_hours=Feast", "Dolnytsky Part II s 2.20",
    ),
}


def select_paradigm(
    day_of_week: int,
    rank_code: str,
    is_forefeast: bool = False,
    is_afterfeast: bool = False,
    is_apodosis: bool = False,
) -> ParadigmSpec:
    """
    Deterministically map (day_of_week, rank_code, feast_period) to one of the 20
    Dolnytsky Part II General Paradigms.
    """
    is_sunday = day_of_week == 0
    is_saturday = day_of_week == 6

    if rank_code == "[LORD]":
        return PARADIGMS_20["2.10"]
    if rank_code == "[MOG]":
        return PARADIGMS_20["2.11"] if is_sunday else PARADIGMS_20["2.12"]

    if is_apodosis:
        return PARADIGMS_20["2.19"] if is_sunday else PARADIGMS_20["2.20"]

    if is_afterfeast:
        if rank_code == "[VIGIL]":
            return PARADIGMS_20["2.17"] if is_sunday else PARADIGMS_20["2.18"]
        if rank_code == "[POL]":
            return PARADIGMS_20["2.15"] if is_sunday else PARADIGMS_20["2.16"]
        return PARADIGMS_20["2.13"] if is_sunday else PARADIGMS_20["2.14"]

    if is_forefeast:
        return PARADIGMS_20["2.8"] if is_sunday else PARADIGMS_20["2.9"]

    if rank_code == "[VIGIL]":
        return PARADIGMS_20["2.6"] if is_sunday else PARADIGMS_20["2.7"]
    if rank_code == "[POL]":
        return PARADIGMS_20["2.4"] if is_sunday else PARADIGMS_20["2.5"]

    # Simple saint / Great Doxology without Polyeleos
    if is_sunday:
        return PARADIGMS_20["2.1"]
    if is_saturday:
        return PARADIGMS_20["2.3"]
    return PARADIGMS_20["2.2"]


def compute_rank_doxology_and_polyeleos(rank_code: str, day_of_week: int) -> Tuple[bool, str]:
    """
    Return (has_polyeleos, doxology_type) from rank_code and day_of_week.
    Note: [GT DOX] has Great Doxology without Polyeleos!
    """
    if rank_code in ("[LORD]", "[MOG]", "[VIGIL]", "[POL]"):
        return True, "great"
    if rank_code == "[GT DOX]" or day_of_week == 0:
        return False, "great"
    return False, "small"
