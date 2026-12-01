"""
Clean-Room Specification: Dolnytsky Part III Specific Menaion Rubrics (ss 3.1-3.12).

Zero imports from engine/ or digest/ (enforced by test_ast_isolation.py).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass(frozen=True)
class MenaionPeriodFlags:
    """Feast / Forefeast / Afterfeast / Apodosis classification for a fixed date."""
    is_forefeast: bool = False
    is_afterfeast: bool = False
    is_apodosis: bool = False
    feast_id: Optional[str] = None
    citation: str = ""


# Major Fixed Feasts with Forefeast / Afterfeast / Apodosis windows (Dolnytsky Part III)
FIXED_FEAST_WINDOWS: Tuple[Tuple[str, Tuple[int, int], Tuple[int, int], Tuple[int, int], Tuple[int, int], str], ...] = (
    # (feast_id, forefeast_start, feast_date, afterfeast_end, apodosis_date, citation)
    ("nativity_theotokos", (9, 7), (9, 8), (9, 11), (9, 12), "Dolnytsky s 3.1"),
    ("exaltation_cross", (9, 13), (9, 14), (9, 20), (9, 21), "Dolnytsky s 3.1"),
    ("entrance_theotokos", (11, 20), (11, 21), (11, 24), (11, 25), "Dolnytsky s 3.3"),
    ("nativity", (12, 20), (12, 25), (12, 30), (12, 31), "Dolnytsky ss 3.4.6-3.4.14"),
    ("theophany", (1, 2), (1, 6), (1, 13), (1, 14), "Dolnytsky ss 3.5.2-3.5.9"),
    ("meeting_lord", (2, 1), (2, 2), (2, 8), (2, 9), "Dolnytsky s 3.6"),
    ("annunciation", (3, 24), (3, 25), (3, 25), (3, 26), "Dolnytsky s 3.7"),
    ("transfiguration", (8, 5), (8, 6), (8, 12), (8, 13), "Dolnytsky s 3.12"),
    ("dormition", (8, 14), (8, 15), (8, 22), (8, 23), "Dolnytsky s 3.12"),
)


def compute_menaion_period_flags(menologion_date: Tuple[int, int]) -> MenaionPeriodFlags:
    """Determine Forefeast, Afterfeast, or Apodosis status for any fixed Menologion date."""
    m, d = menologion_date
    for feast_id, f_start, feast_dt, a_end, apod_dt, cit in FIXED_FEAST_WINDOWS:
        if f_start <= (m, d) < feast_dt:
            return MenaionPeriodFlags(is_forefeast=True, feast_id=feast_id, citation=cit)
        if (m, d) == apod_dt:
            return MenaionPeriodFlags(is_afterfeast=True, is_apodosis=True, feast_id=feast_id, citation=cit)
        if feast_dt < (m, d) <= a_end:
            return MenaionPeriodFlags(is_afterfeast=True, feast_id=feast_id, citation=cit)
        if (m, d) == feast_dt:
            return MenaionPeriodFlags(feast_id=feast_id, citation=cit)
    return MenaionPeriodFlags()


# UGCC Synodal Rank Overrides (versus 1899 Lviv Part V base table)
UGCC_SYNODAL_RANK_OVERRIDES: dict[Tuple[int, int], str] = {
    (5, 11): "[POL]",     # Holy Equals-to-the-Apostles Cyril & Methodius
    (7, 6): "[4 TR]",     # Sisoes (Athanasius of Athos moved in 1900; UGCC Synodal keeps Sisoes)
    (7, 11): "[POL]",     # Equal-to-the-Apostles Princess Olga
    (9, 9): "[GT DOX]",   # Righteous Ancestors Joachim & Anna
    (11, 24): "[POL]",    # Great Martyr Catherine
    (12, 4): "[POL]",     # Great Martyr Barbara
    (12, 27): "[GT DOX]", # Protomartyr Stephen
}


def effective_rank_code_for_part3(
    menologion_date: Tuple[int, int],
    part5_rank_code: str,
    use_ugcc_synodal: bool = True,
    day_of_week: Optional[int] = None,
) -> str:
    """Apply Dolnytsky Part III & UGCC Synodal rank refinements over Part V base table."""
    if menologion_date == (9, 1) and day_of_week != 0:
        return "[GT DOX]"  # Dolnytsky s 3.1.1: Indiction on weekdays has Great Doxology without Polyeleos
    if use_ugcc_synodal and menologion_date in UGCC_SYNODAL_RANK_OVERRIDES:
        return UGCC_SYNODAL_RANK_OVERRIDES[menologion_date]
    return part5_rank_code


def compute_dec_jan_special_rubric(menologion_date: Tuple[int, int], day_of_week: int) -> Optional[str]:
    """
    Specific Dec 20 - Jan 14 rules (Dolnytsky ss 3.4.6-3.4.14 & 3.5.1-3.5.9):
    - Dec 24 / Jan 5 Mon-Fri: Royal Hours + Typika + Vesperal Basil Liturgy + Vigil (Great Compline + Litiya)
    - Dec 24 / Jan 5 Sat-Sun: Royal Hours transferred to Fri (no Liturgy on Fri); Chrysostom + separate Vespers + Vigil
    - Dec 26 Synaxis of Theotokos & Jan 7 Synaxis of Forerunner: [6 SM] + Great Doxology + Vespers Entrance
    - Jan 5 & Jan 6: Great Blessing of Water on BOTH days (Lviv Synod Title IV, ch. IV, pt. 2)
    """
    m, d = menologion_date
    if (m, d) == (12, 24):
        return "eve_nativity_weekend" if day_of_week in (0, 6) else "eve_nativity_weekday"
    if (m, d) == (1, 5):
        return "eve_theophany_weekend" if day_of_week in (0, 6) else "eve_theophany_weekday"
    if day_of_week == 5 and ((m == 12 and d in (22, 23)) or (m == 1 and d in (3, 4))):
        return "transferred_royal_hours_friday_aliturigical"
    if (m, d) == (12, 25):
        return "nativity_feast"
    if (m, d) == (12, 26):
        return "synaxis_theotokos_gt_dox_entrance"
    if (m, d) == (1, 1):
        return "circumcision_and_st_basil"
    if (m, d) == (1, 6):
        return "theophany_feast_double_water_blessing"
    if (m, d) == (1, 7):
        return "synaxis_forerunner_gt_dox_entrance"
    return None
