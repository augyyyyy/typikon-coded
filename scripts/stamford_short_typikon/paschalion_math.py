# -*- coding: utf-8 -*-
"""
paschalion_math.py
==================
Standalone, zero-side-effect Paschalion and Stamford liturgical calendar calculator
matching the 2014 Stamford Divine Office Supplement "7. The Paschalia" (pp. 1354-1356)
and the movable feast triggers printed in the Stamford Menaion & Triodion.

Strictly isolated from the 2010 Lviv Typikon rubric resolvers.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional

WEEKDAY_NAMES: tuple[str, ...] = (
    "Sunday",
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
)

PASCHAL_SUNDAY_EOTHINA: dict[int, Optional[int]] = {
    7: 1,    # Thomas Sunday
    14: 3,   # Myrrh-bearing Women
    21: 4,   # Paralytic
    28: 7,   # Samaritan Woman
    35: 8,   # Man Born Blind
    42: 10,  # Holy Fathers of First Nicene Council
    49: None,  # Pentecost Sunday
}

BRIGHT_WEEK_TONES: dict[int, int] = {
    0: 1,
    1: 2,
    2: 3,
    3: 4,
    4: 5,
    5: 6,
    6: 8,
}


@dataclass(frozen=True)
class StamfordPolicyOptions:
    """User/CLI configurable Stamford calendar policy flags."""

    paschalion: str = "gregorian"  # "gregorian" | "julian"
    civil_evening: bool = False
    is_patron_feast: bool = False
    include_palamas: bool = True
    eucharist_on_sunday: bool = False
    christ_the_king: str = "october"  # "october" | "fifth-before-nativity" | "off"
    western_feasts: bool = True


@dataclass(frozen=True)
class StamfordDayMath:
    """Resolved calendar & Paschalion coordinates for a single Stamford liturgical date."""

    requested_date: date
    liturgical_date: date
    paschalion: str
    pascha_date: date
    pascha_offset: int
    day_of_week: int  # 0=Sunday .. 6=Saturday
    weekday_name: str
    tone: Optional[int]
    friday_evening_dogmatikon_tone: Optional[int]
    eothinon: Optional[int]
    in_polyeleos_season: bool
    movable_key: Optional[str]
    menaion_movable_key: Optional[str]


def calculate_pascha(year: int, paschalion: str = "gregorian") -> date:
    """Calculate Easter/Pascha on the Gregorian civil calendar for the chosen Paschalion."""
    mode = paschalion.strip().lower()
    if mode not in {"gregorian", "julian"}:
        raise ValueError(f"Unsupported paschalion '{paschalion}'. Expected 'gregorian' or 'julian'.")

    if mode == "julian":
        a = year % 4
        b = year % 7
        c = year % 19
        d = (19 * c + 15) % 30
        e = (2 * a + 4 * b - d + 34) % 7
        month = (d + e + 114) // 31
        day = ((d + e + 114) % 31) + 1
        century_shift = (year // 100) - (year // 400) - 2
        return date(year, month, day) + timedelta(days=century_shift)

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
    l_val = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_val) // 451
    month = (h + l_val - 7 * m + 114) // 31
    day = ((h + l_val - 7 * m + 114) % 31) + 1
    return date(year, month, day)


def _compute_tone_for_date(target: date, pascha: date, paschalion: str) -> Optional[int]:
    delta = (target - pascha).days
    if -8 <= delta <= -1:
        return None
    if 0 <= delta <= 6:
        return BRIGHT_WEEK_TONES[delta]
    if 7 <= delta <= 56:
        return (((delta - 7) // 7) % 8) + 1
    if delta >= 57:
        return (((delta - 63) // 7) % 8) + 1

    prev_pascha = calculate_pascha(target.year - 1, paschalion)
    prev_tone_start = prev_pascha + timedelta(days=63)
    days_since_prev = (target - prev_tone_start).days
    if days_since_prev >= 0:
        return ((days_since_prev // 7) % 8) + 1
    return 1


def _compute_eothinon_for_date(
    target: date, pascha: date, day_of_week: int, paschalion: str
) -> Optional[int]:
    if day_of_week != 0:
        return None
    delta = (target - pascha).days
    if 0 <= delta <= 6 or delta == -7:
        return None
    if 7 <= delta <= 49:
        return PASCHAL_SUNDAY_EOTHINA.get(delta)
    if delta >= 56:
        return (((delta - 56) // 7) % 11) + 1

    prev_pascha = calculate_pascha(target.year - 1, paschalion)
    prev_all_saints = prev_pascha + timedelta(days=56)
    days_since_prev = (target - prev_all_saints).days
    if days_since_prev >= 0:
        return ((days_since_prev // 7) % 11) + 1
    return 1


def _is_christ_the_king_sunday(target: date, mode: str, western_feasts: bool) -> bool:
    if not western_feasts or mode == "off":
        return False
    dow = (target.weekday() + 1) % 7
    if dow != 0:
        return False
    if mode == "october":
        return target.month == 10 and target.day >= 25
    if mode == "fifth-before-nativity":
        nativity = date(target.year, 12, 25)
        nativity_dow = (nativity.weekday() + 1) % 7
        days_back_to_prev_sun = 7 if nativity_dow == 0 else nativity_dow
        sun_before_nativity = nativity - timedelta(days=days_back_to_prev_sun)
        fifth_sun_before = sun_before_nativity - timedelta(days=28)
        return target == fifth_sun_before
    raise ValueError(
        f"Invalid christ_the_king policy '{mode}'. Expected 'october', 'fifth-before-nativity', or 'off'."
    )


def _resolve_movable_keys(
    target: date, delta: int, dow: int, options: StamfordPolicyOptions
) -> tuple[Optional[str], Optional[str]]:
    movable_key: Optional[str] = None
    if delta == -70:
        movable_key = "publican_pharisee"
    elif delta == -63:
        movable_key = "prodigal_son"
    elif delta == -57:
        movable_key = "meatfare_saturday"
    elif delta == -56:
        movable_key = "meatfare_sunday"
    elif delta == -49:
        movable_key = "cheesefare_sunday"
    elif -48 <= delta <= -9:
        if delta == -42:
            movable_key = "lent_sunday_1"
        elif delta == -35:
            movable_key = "lent_sunday_2"
        elif delta == -28:
            movable_key = "lent_sunday_3"
        elif delta == -21:
            movable_key = "lent_sunday_4"
        elif delta == -14:
            movable_key = "lent_sunday_5"
        elif dow == 6:
            movable_key = "great_lent_saturday"
        else:
            movable_key = "great_lent_weekday"
    elif delta == -8:
        movable_key = "lazarus_saturday"
    elif delta == -7:
        movable_key = "palm_sunday"
    elif delta == -6:
        movable_key = "great_monday"
    elif delta == -5:
        movable_key = "great_tuesday"
    elif delta == -4:
        movable_key = "great_wednesday"
    elif delta == -3:
        movable_key = "great_thursday"
    elif delta == -2:
        movable_key = "great_friday"
    elif delta == -1:
        movable_key = "great_saturday"
    elif delta == 0:
        movable_key = "pascha"
    elif 1 <= delta <= 6:
        movable_key = "bright_week"
    elif delta == 7:
        movable_key = "thomas_sunday"
    elif delta == 14:
        movable_key = "myrrhbearing_women"
    elif delta == 21:
        movable_key = "paralytic_sunday"
    elif delta == 24:
        movable_key = "mid_pentecost"
    elif delta == 28:
        movable_key = "samaritan_woman"
    elif delta == 35:
        movable_key = "blind_man"
    elif delta == 38:
        movable_key = "pascha_leavetaking"
    elif delta == 39:
        movable_key = "ascension"
    elif 40 <= delta <= 46 and delta != 42:
        movable_key = "ascension_postfeast"
    elif delta == 42:
        movable_key = "holy_fathers_sunday"
    elif delta == 47:
        movable_key = "ascension_leavetaking"
    elif delta == 48:
        movable_key = "pentecost_saturday"
    elif delta == 49:
        movable_key = "pentecost_sunday"
    elif delta == 50:
        movable_key = "holy_spirit_monday"
    elif 51 <= delta <= 54:
        movable_key = "pentecost_postfeast"
    elif delta == 55:
        movable_key = "pentecost_leavetaking"
    elif delta == 56:
        movable_key = "all_saints_sunday"
    elif delta == 60 and options.western_feasts and not options.eucharist_on_sunday:
        movable_key = "holy_eucharist"
    elif delta == 63 and options.western_feasts and options.eucharist_on_sunday:
        movable_key = "holy_eucharist"
    elif delta == 68 and options.western_feasts:
        movable_key = "christ_lover_of_mankind"
    elif delta == 69 and options.western_feasts:
        movable_key = "compassion_of_theotokos"
    elif delta == 77:
        movable_key = "all_saints_rus_ukraine"

    menaion_movable_key: Optional[str] = None
    if _is_christ_the_king_sunday(target, options.christ_the_king, options.western_feasts):
        menaion_movable_key = "christ_the_king"
    elif dow == 0 and target.month == 12 and 11 <= target.day <= 17:
        menaion_movable_key = "sunday_of_forefathers"
    elif dow == 0 and target.month == 12 and 18 <= target.day <= 24:
        menaion_movable_key = "sunday_before_christmas"
    elif dow == 0 and target.month == 12 and 26 <= target.day <= 31:
        menaion_movable_key = "sunday_after_christmas"

    return movable_key, menaion_movable_key


def resolve_stamford_day_math(
    requested_date: date,
    options: Optional[StamfordPolicyOptions] = None,
    shift_for_vespers: bool = False,
) -> StamfordDayMath:
    """Resolve Paschalion and Stamford movable coordinates for `requested_date`."""
    opts = options or StamfordPolicyOptions()
    liturgical_date = (
        requested_date + timedelta(days=1)
        if (opts.civil_evening and shift_for_vespers)
        else requested_date
    )

    pascha = calculate_pascha(liturgical_date.year, opts.paschalion)
    delta = (liturgical_date - pascha).days
    dow = (liturgical_date.weekday() + 1) % 7
    tone = _compute_tone_for_date(liturgical_date, pascha, opts.paschalion)
    eothinon = _compute_eothinon_for_date(liturgical_date, pascha, dow, opts.paschalion)

    # On Saturday liturgical day (Eve Vespers on Friday evening), Stamford Short Typicon Case 2
    # specifies the Dogmatikon of the outgoing tone of the week.
    friday_dogmatikon_tone: Optional[int] = None
    if dow == 6:
        friday_dogmatikon_tone = tone

    m, d = liturgical_date.month, liturgical_date.day
    in_sept_dec_polyeleos = (
        (m == 9 and d >= 22)
        or m in {10, 11}
        or (m == 12 and d <= 19)
    )
    in_polyeleos_season = in_sept_dec_polyeleos or delta in {-63, -56, -49}

    movable_key, menaion_movable_key = _resolve_movable_keys(
        liturgical_date, delta, dow, opts
    )

    return StamfordDayMath(
        requested_date=requested_date,
        liturgical_date=liturgical_date,
        paschalion=opts.paschalion.strip().lower(),
        pascha_date=pascha,
        pascha_offset=delta,
        day_of_week=dow,
        weekday_name=WEEKDAY_NAMES[dow],
        tone=tone,
        friday_evening_dogmatikon_tone=friday_dogmatikon_tone,
        eothinon=eothinon,
        in_polyeleos_season=in_polyeleos_season,
        movable_key=movable_key,
        menaion_movable_key=menaion_movable_key,
    )
