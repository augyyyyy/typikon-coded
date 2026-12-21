"""
Clean-Room Computus, Calendar Regime, Tone, Eothinon, and Floating Sunday Spec.

Authorities:
- Meeus/Jones/Butcher Gregorian & Julian Paschal Computus
- 2010 Lviv (Dolnytsky) Typikon Part III, IV, V (2nd Sun after Pentecost Tone 1, Bright Week Tones)
- Ordo Celebrationis (1996)

Zero imports from engine/ or digest/ (enforced by test_ast_isolation.py).
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import List, Optional, Tuple

from tests.oracle.models import CalendarRegime


def compute_gregorian_pascha(year: int) -> date:
    """Anonymous Gregorian Pascha algorithm (valid 1583-9999)."""
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return date(year, month, day)


def _julian_to_gregorian_offset(year: int) -> int:
    """Century-accurate Julian->Gregorian delta (13 days for 1900..2099)."""
    return (year // 100) - (year // 400) - 2


def compute_julian_pascha_in_gregorian(year: int) -> date:
    """Julian Pascha converted to proleptic Gregorian civil date."""
    a = year % 4
    b = year % 7
    c = year % 19
    d = (19 * c + 15) % 30
    e = (2 * a + 4 * b - d + 34) % 7
    month = (d + e + 114) // 31
    day = ((d + e + 114) % 31) + 1
    julian_pascha = date(year, month, day)
    return julian_pascha + timedelta(days=_julian_to_gregorian_offset(year))


def compute_pascha_for_regime(year: int, regime: CalendarRegime) -> date:
    """Return civil (Gregorian) date of Pascha for the given calendar regime."""
    if regime == CalendarRegime.FULL_GREGORIAN:
        return compute_gregorian_pascha(year)
    return compute_julian_pascha_in_gregorian(year)


def civil_to_menologion_date(civil_date: date, regime: CalendarRegime) -> Tuple[int, int]:
    """
    Map a civil Gregorian date to the fixed Menologion (month, day).

    - FULL_GREGORIAN & REVISED_JULIAN_PASCHALION: fixed feasts follow Gregorian civil date.
    - OLD_JULIAN: fixed feasts follow Julian calendar (-13 days in 1900-2099;
      e.g. civil Jan 7 -> Menologion Dec 25).
    """
    if regime != CalendarRegime.OLD_JULIAN:
        return (civil_date.month, civil_date.day)

    offset_days = _julian_to_gregorian_offset(civil_date.year)
    # Approximate Julian date in proleptic Gregorian frame, handling leap-year boundary
    j_date = civil_date - timedelta(days=offset_days)
    # In Julian calendar, every year % 4 == 0 is leap (including 1900, 2100);
    # for 1901-2099, Gregorian and Julian leap years match identically.
    return (j_date.month, j_date.day)


def compute_tone(civil_date: date, regime: CalendarRegime) -> Optional[int]:
    """
    Compute Octoechos Tone (1..8) or None (Lazarus Sat through Holy Saturday).

    Authority: Dolnytsky Part V ("2nd Sunday after Pentecost: With this Sunday
    begins the cycle of tones") & Bright Week daily rotation {1,2,3,4,5,6,8}.
    """
    pascha = compute_pascha_for_regime(civil_date.year, regime)
    delta = (civil_date - pascha).days

    if -8 <= delta <= -1 or delta == 49:
        return None
    if 0 <= delta <= 6:
        return {0: 1, 1: 2, 2: 3, 3: 4, 4: 5, 5: 6, 6: 8}[delta]
    if 7 <= delta <= 56:
        return ((delta - 7) // 7) % 8 + 1
    if delta >= 57:
        return ((delta - 63) // 7) % 8 + 1

    # delta < -8: continue from previous year's Pascha + 63
    prev_pascha = compute_pascha_for_regime(civil_date.year - 1, regime)
    prev_tone_start = prev_pascha + timedelta(days=63)
    return ((civil_date - prev_tone_start).days // 7) % 8 + 1


def compute_eothinon(civil_date: date, regime: CalendarRegime) -> Optional[int]:
    """
    Compute Resurrection Matins Gospel (Eothinon 1..11) on Sundays; None on weekdays,
    Palm Sunday, Pascha, Bright Week, and Pentecost.
    """
    dow = (civil_date.weekday() + 1) % 7
    if dow != 0:
        return None

    pascha = compute_pascha_for_regime(civil_date.year, regime)
    delta = (civil_date - pascha).days

    if delta in (-7, 0, 49) or (0 <= delta <= 6):
        return None
    if 7 <= delta <= 42:
        return {7: 1, 14: 3, 21: 4, 28: 7, 35: 8, 42: 10}.get(delta)
    if delta >= 56:
        return ((delta - 56) // 7) % 11 + 1

    # delta < -7: continue from previous year's All Saints (prev_pascha + 56)
    prev_pascha = compute_pascha_for_regime(civil_date.year - 1, regime)
    prev_all_saints = prev_pascha + timedelta(days=56)
    return ((civil_date - prev_all_saints).days // 7) % 11 + 1


def compute_triodion_period(delta: int) -> str:
    """Return canonical Triodion / Pentecostarion / Octoechos period identifier."""
    if delta == -70:
        return "sunday_publican_pharisee"
    if -69 <= delta <= -64:
        return "publican_pharisee_week"
    if delta == -63:
        return "sunday_prodigal_son"
    if -62 <= delta <= -58:
        return "prodigal_son_week"
    if delta == -57:
        return "saturday_meatfare"
    if delta == -56:
        return "sunday_meatfare"
    if -55 <= delta <= -51:
        return "cheesefare_week"
    if delta == -50:
        return "saturday_cheesefare"
    if delta == -49:
        return "sunday_cheesefare"
    if delta == -48:
        return "clean_monday"
    if -47 <= delta <= -44:
        return "great_lent_clean_week"
    if -43 <= delta <= -9:
        return "great_lent"
    if delta == -8:
        return "lazarus_saturday"
    if delta == -7:
        return "palm_sunday"
    if -6 <= delta <= -4:
        return "holy_mon_tue_wed"
    if delta == -3:
        return "holy_thursday"
    if delta == -2:
        return "holy_friday"
    if delta == -1:
        return "holy_saturday"
    if delta == 0:
        return "pascha"
    if 1 <= delta <= 6:
        return "bright_week"
    if delta == 7:
        return "thomas_sunday"
    if 8 <= delta <= 38:
        return "paschaltide"
    if 39 <= delta <= 47:
        return "ascension_period"
    if delta == 48:
        return "saturday_pentecost_souls"
    if delta == 49:
        return "pentecost_sunday"
    if 50 <= delta <= 55:
        return "pentecost_week"
    if delta == 56:
        return "all_saints_sunday"
    return "ordinary_octoechos"


def compute_floating_menaion_commemorations(
    menologion_date: Tuple[int, int],
    day_of_week: int,
    pascha_offset: int,
) -> Tuple[str, ...]:
    """
    Compute Floating Menaion Saturdays and Sundays (Dolnytsky Part III & Part V):
    - Sat/Sun before Exaltation (Sep 7-13)
    - Sat/Sun after Exaltation (Sep 15-21)
    - Sat before Oct 26 (Demetrius Soul Saturday, Oct 19-25)
    - Sun of Fathers of 7th Ecumenical Council (Oct 11-17)
    - Sun of Fathers of 1st-6th Ecumenical Councils (Jul 13-19)
    - Sun of Holy Forefathers (Dec 11-17)
    - Sat & Sun before Nativity (Dec 18-24)
    - Sat & Sun after Nativity (Dec 26-31)
    - Sat & Sun before Theophany (Jan 1-5; note Jan 1 when Sat/Sun)
    - Sat & Sun after Theophany (Jan 7-13)
    - Zacchaeus Sunday: first Sunday after Jan 13 (or joined on Sun after Theophany
      if Triodion begins early; Dolnytsky s 3.4 Intro & fn. 290).
    """
    m, d = menologion_date
    comms: List[str] = []

    if m == 9 and 7 <= d <= 13:
        if day_of_week == 6:
            comms.append("saturday_before_exaltation")
        elif day_of_week == 0:
            comms.append("sunday_before_exaltation")
    elif m == 9 and 15 <= d <= 21:
        if day_of_week == 6:
            comms.append("saturday_after_exaltation")
        elif day_of_week == 0:
            comms.append("sunday_after_exaltation")
    elif m == 10 and 11 <= d <= 17 and day_of_week == 0:
        comms.append("sunday_fathers_7th_council")
    elif m == 10 and 19 <= d <= 25 and day_of_week == 6:
        comms.append("saturday_demetrius_souls")
    elif m == 7 and 13 <= d <= 19 and day_of_week == 0:
        comms.append("sunday_fathers_6_councils")
    elif m == 12 and 11 <= d <= 17 and day_of_week == 0:
        comms.append("sunday_forefathers")
    elif m == 12 and 18 <= d <= 24:
        if day_of_week == 6:
            comms.append("saturday_before_nativity")
        elif day_of_week == 0:
            comms.append("sunday_before_nativity")
    elif m == 12 and 26 <= d <= 31:
        if day_of_week == 6:
            comms.append("saturday_after_nativity")
        elif day_of_week == 0:
            comms.append("sunday_after_nativity")
    elif m == 1 and 1 <= d <= 5:
        if day_of_week == 6:
            comms.append("saturday_before_theophany")
        elif day_of_week == 0:
            comms.append("sunday_before_theophany")
    elif m == 1 and 7 <= d <= 13:
        if day_of_week == 6:
            comms.append("saturday_after_theophany")
        elif day_of_week == 0:
            comms.append("sunday_after_theophany")
            # Dolnytsky Part III s 3.4 fn. 290: when Pascha is early and Publican & Pharisee
            # falls on Jan 17/18, Sunday after Theophany (Jan 10/11) joins Zacchaeus.
            if pascha_offset == -77:
                comms.append("sunday_zacchaeus")
    elif m == 1 and 14 <= d <= 20 and day_of_week == 0 and pascha_offset == -77:
        comms.append("sunday_zacchaeus")

    return tuple(comms)
