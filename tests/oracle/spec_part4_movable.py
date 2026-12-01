"""
Clean-Room Specification: Dolnytsky Part IV Movable Cycle (pascha_offset -70..+68).

Zero imports from engine/ or digest/ (enforced by test_ast_isolation.py).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class MovableDaySpec:
    """Clean-room specification for a movable day (pascha_offset -70..+68)."""
    pascha_offset: int
    liturgy_type: str       # "chrysostom" | "basil" | "vesperal_basil" | "presanctified" | "suppressed"
    vespers_type: str       # "great_vigil" | "great_simple" | "lenten" | "lenten_presanctified" | "vesperal_suppressed" | "paschal" | "burial" | "kneeling"
    matins_type: str        # "great" | "lenten_weekday" | "holy_week" | "passion" | "tomb" | "bright"
    doxology_type: str      # "great" | "small" | "paschal"
    has_polyeleos: bool
    katavasia_id: Optional[str]
    citation: str


def compute_movable_day_spec(pascha_offset: int, day_of_week: int) -> Optional[MovableDaySpec]:
    """
    Return clean-room MovableDaySpec for pascha_offset in -70..+68, or None outside.
    day_of_week: 0=Sun, 1=Mon, ..., 6=Sat.
    """
    if pascha_offset < -70 or pascha_offset > 68:
        return None

    # 1. Pre-Lent (-70..-49)
    if -70 <= pascha_offset <= -49:
        if pascha_offset == -70:  # Publican & Pharisee
            return MovableDaySpec(pascha_offset, "chrysostom", "great_simple", "great", "great", False, None, "Dolnytsky s 4.1.1")
        if pascha_offset == -63:  # Prodigal Son (Polyeleos + Psalm 136 'By the waters of Babylon', Dolnytsky §4.1.2)
            return MovableDaySpec(pascha_offset, "chrysostom", "great_simple", "great", "great", True, None, "Dolnytsky s 4.1.2")
        if pascha_offset == -57:  # Meatfare Soul Saturday
            return MovableDaySpec(pascha_offset, "chrysostom", "daily", "daily_alleluia", "small", False, None, "Dolnytsky s 4.1.3")
        if pascha_offset == -56:  # Meatfare Sunday
            return MovableDaySpec(pascha_offset, "chrysostom", "great_simple", "great", "great", True, "katavasia_meatfare", "Dolnytsky s 4.1.4")
        if pascha_offset == -49:  # Cheesefare Sunday
            return MovableDaySpec(pascha_offset, "chrysostom", "great_simple", "great", "great", True, "katavasia_cheesefare", "Dolnytsky s 4.1.6")
        if pascha_offset == -50:  # Cheesefare Saturday (Holy Ascetics, [GT DOX])
            return MovableDaySpec(-50, "chrysostom", "daily", "great", "great", False, None, "Dolnytsky s 4.1.5 & Part V [GT DOX]")
        if pascha_offset in (-53, -51):  # Cheesefare Wed & Fri: aliturgical!
            return MovableDaySpec(pascha_offset, "suppressed", "lenten", "lenten_weekday", "small", False, None, "Dolnytsky s 4.1.5")
        return MovableDaySpec(pascha_offset, "chrysostom", "daily", "daily", "small", False, None, "Dolnytsky s 4.1.5")

    # 2. Great Lent (-48..-9)
    if -48 <= pascha_offset <= -9:
        if day_of_week == 0:  # Lenten Sundays: St. Basil (Kathisma 17, no Polyeleos unless [POL]/[VIGIL] saint)
            return MovableDaySpec(pascha_offset, "basil", "great_simple", "great", "great", False, None, "Dolnytsky ss 4.1.10-4.1.18")
        if day_of_week == 6:  # Lenten Saturdays: St. John Chrysostom
            dox = "great" if pascha_offset in (-43, -15) else "small"  # St. Theodore (-43) & Akathist (-15)
            return MovableDaySpec(pascha_offset, "chrysostom", "daily", "great" if pascha_offset in (-43, -15) else "daily", dox, False, None, "Dolnytsky ss 4.1.9, 4.1.12, 4.1.15")
        if day_of_week in (3, 5) or pascha_offset == -17:  # Lenten Wed & Fri + Thu of Great Canon (-17)
            return MovableDaySpec(pascha_offset, "presanctified", "lenten_presanctified", "lenten_weekday", "small", False, None, "Dolnytsky ss 4.1.7-4.1.8, 4.1.17")
        # Mon, Tue, Thu of Great Lent: Aliturgical
        return MovableDaySpec(pascha_offset, "suppressed", "lenten", "lenten_weekday", "small", False, None, "Dolnytsky ss 4.1.7, 4.1.11, 4.1.14, 4.1.17, 4.1.19")

    # 3. Lazarus Saturday (-8) & Palm Sunday (-7)
    if pascha_offset == -8:
        return MovableDaySpec(-8, "chrysostom", "great_simple", "great", "great", False, "katavasia_lazarus", "Dolnytsky s 4.2.1")
    if pascha_offset == -7:
        return MovableDaySpec(-7, "chrysostom", "great_simple", "great", "great", True, "katavasia_palm_sunday", "Dolnytsky s 4.2.2")

    # 4. Holy Week (-6..-1)
    if -6 <= pascha_offset <= -4:  # Great Mon, Tue, Wed
        return MovableDaySpec(pascha_offset, "presanctified", "lenten_presanctified", "holy_week", "small", False, "katavasia_passion_week", "Dolnytsky s 4.2.3")
    if pascha_offset == -3:  # Great Thursday
        return MovableDaySpec(-3, "vesperal_basil", "vesperal_suppressed", "holy_thursday_matins", "small", False, "katavasia_passion_week", "Dolnytsky s 4.2.4")
    if pascha_offset == -2:  # Great Friday
        return MovableDaySpec(-2, "suppressed", "burial", "passion", "small", False, "katavasia_passion_week", "Dolnytsky s 4.2.5")
    if pascha_offset == -1:  # Great Saturday
        return MovableDaySpec(-1, "vesperal_basil", "vesperal_suppressed", "tomb", "great", False, "katavasia_passion_week", "Dolnytsky s 4.2.6")

    # 5. Pascha & Bright Week (0..6)
    if 0 <= pascha_offset <= 6:
        return MovableDaySpec(pascha_offset, "chrysostom", "paschal", "bright", "paschal", False, "katavasia_pascha", "Dolnytsky ss 4.2.7-4.2.10")

    # 6. Pentecostarion (7..56)
    if 7 <= pascha_offset <= 56:
        if pascha_offset == 7:
            return MovableDaySpec(7, "chrysostom", "great_vigil", "great", "great", True, "katavasia_pascha", "Dolnytsky s 4.2.11")
        if pascha_offset == 24:
            return MovableDaySpec(24, "chrysostom", "great_simple", "great", "great", False, "katavasia_mid_pentecost", "Dolnytsky s 4.2.14")
        if pascha_offset == 31:
            return MovableDaySpec(31, "chrysostom", "daily", "great", "great", False, "katavasia_mid_pentecost", "Dolnytsky s 4.2.14 Apodosis")
        if pascha_offset == 38:
            return MovableDaySpec(38, "chrysostom", "daily", "bright", "great", False, "katavasia_pascha", "Dolnytsky Part IV Apodosis of Pascha")
        if pascha_offset == 39:
            return MovableDaySpec(39, "chrysostom", "great_vigil", "great", "great", True, "katavasia_pentecost", "Dolnytsky s 4.2.17")
        if pascha_offset == 47:
            return MovableDaySpec(47, "chrysostom", "daily", "great", "great", False, "katavasia_pentecost", "Dolnytsky s 4.2.17 Apodosis of Ascension")
        if pascha_offset == 48:
            return MovableDaySpec(48, "chrysostom", "daily", "daily_alleluia", "small", False, "katavasia_pentecost", "Dolnytsky Part IV Sat before Pentecost")
        if pascha_offset == 49:
            return MovableDaySpec(49, "chrysostom", "kneeling", "great", "great", True, "katavasia_pentecost", "Dolnytsky s 4.2.19")
        if pascha_offset == 50:
            return MovableDaySpec(50, "chrysostom", "great_vigil", "great", "great", False, "katavasia_pentecost", "Dolnytsky s 4.2.20")
        if pascha_offset == 55:
            return MovableDaySpec(55, "chrysostom", "daily", "great", "great", False, "katavasia_pentecost", "Dolnytsky s 4.2.19 Apodosis of Pentecost")
        if pascha_offset == 56:
            return MovableDaySpec(56, "chrysostom", "great_simple", "great", "great", False, "i_will_open_my_mouth", "Dolnytsky s 4.2.21")
        if day_of_week == 0:
            return MovableDaySpec(pascha_offset, "chrysostom", "great_simple", "great", "great", False, "katavasia_pascha", "Dolnytsky ss 4.2.12-4.2.18")
        return MovableDaySpec(pascha_offset, "chrysostom", "daily", "daily", "small", False, "katavasia_pascha", "Dolnytsky Part IV Pentecostarion weekday")

    # 7. Post-Pentecost UGCC Movable Feasts (+57..+68)
    if pascha_offset == 60:
        return MovableDaySpec(60, "chrysostom", "great_vigil", "great", "great", True, "katavasia_eucharist", "Dolnytsky s 4.2.23")
    if pascha_offset == 67:
        return MovableDaySpec(67, "chrysostom", "daily", "great", "great", False, "katavasia_eucharist", "Dolnytsky s 4.2.23 Apodosis")
    if pascha_offset == 68:
        return MovableDaySpec(68, "chrysostom", "great_simple", "great", "great", True, "i_will_open_my_mouth", "Dolnytsky s 4.2.24")

    return MovableDaySpec(pascha_offset, "chrysostom", "great_simple" if day_of_week == 0 else "daily", "great" if day_of_week == 0 else "daily", "great" if day_of_week == 0 else "small", False, "i_will_open_my_mouth", "Dolnytsky Part IV Post-Pentecost")
