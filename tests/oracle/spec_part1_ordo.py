"""
Clean-Room Specification: 1996 Ordo Celebrationis & Dolnytsky Part I (ss 1.1-1.7).

Zero imports from engine/ or digest/ (enforced by test_ast_isolation.py).
"""

from __future__ import annotations

from typing import Dict, Optional, Tuple

from tests.oracle.models import (
    ComplineMode,
    OraclePracticeProfile,
    OracleServiceSpec,
    OracleSlotSpec,
    PastoralTier,
    VigilMode,
)


# Dolnytsky Part V / CL-POL-PAS-PARISH-ADMIN-SYNC immovable Katavasia boundaries
IMMOVABLE_KATAVASIA_RANGES: Tuple[Tuple[Tuple[int, int], Tuple[int, int], str, str], ...] = (
    ((9, 1), (9, 21), "katavasia_exaltation", "Dolnytsky Part V; Lviv 2010 Exaltation"),
    ((9, 22), (11, 20), "i_will_open_my_mouth", "Dolnytsky Part V; General Theotokos"),
    ((11, 21), (12, 31), "christ_is_born", "Dolnytsky Part V; Nativity Katavasia"),
    ((1, 1), (1, 14), "the_deep_uncovered", "Dolnytsky Part V; Theophany Katavasia"),
    ((1, 15), (2, 2), "i_will_open_my_mouth", "Dolnytsky Part V; General Theotokos"),
    ((2, 3), (7, 31), "i_will_open_my_mouth", "Dolnytsky Part V; General Theotokos"),
    ((8, 1), (8, 6), "katavasia_exaltation", "Dolnytsky Part V; Procession/Transfiguration"),
    ((8, 7), (8, 14), "i_will_open_my_mouth", "Dolnytsky Part V; General Theotokos"),
    ((8, 15), (8, 23), "adorned_with_divine_glory", "Dolnytsky Part V; Dormition"),
    ((8, 24), (8, 31), "i_will_open_my_mouth", "Dolnytsky Part V; General Theotokos"),
)


def compute_immovable_katavasia(
    menologion_date: Tuple[int, int],
    pastoral_tier: PastoralTier = PastoralTier.STAGE_III_FULL_CANON,
) -> str:
    """
    Compute canonical immovable Katavasia ID from Dolnytsky Part V.
    For non-Triodion dates, all 4 major seasonal boundaries (Sep 1-21, Sep 22-Nov 20,
    Nov 21-Dec 31, Jan 1-14) apply across all PastoralTiers.
    """
    m, d = menologion_date
    for (sm, sd), (em, ed), kat_id, _ in IMMOVABLE_KATAVASIA_RANGES:
        if (sm, sd) <= (m, d) <= (em, ed):
            return kat_id
    return "i_will_open_my_mouth"


def is_compline_octoechos_canon_suppressed(
    menologion_date: Tuple[int, int],
    day_of_week: int,
    rank_code: str,
    is_forefeast: bool,
    is_afterfeast: bool,
) -> bool:
    """
    Dolnytsky s 1.3.1 & s 3.4.6 (line 992):
    - From Dec 20 to Jan 14 (inclusive), Octoechos Canon to the Theotokos is NOT taken.
    - On Forefeasts, Feasts, Afterfeasts, Polyeleos/Vigil Saints, and Sundays (Sat eve),
      Small Compline omits the Octoechos canon to the Theotokos.
    """
    m, d = menologion_date
    if (m == 12 and d >= 20) or (m == 1 and d <= 14):
        return True
    if is_forefeast or is_afterfeast:
        return True
    if rank_code in ("[LORD]", "[MOG]", "[VIGIL]", "[POL]"):
        return True
    if day_of_week == 0:
        return True
    return False


def compute_part1_service_roster(
    menologion_date: Tuple[int, int],
    day_of_week: int,
    rank_code: str,
    is_forefeast: bool = False,
    is_afterfeast: bool = False,
    is_apodosis: bool = False,
    pascha_offset: int = 100,
    profile: Optional[OraclePracticeProfile] = None,
) -> Dict[str, OracleServiceSpec]:
    """
    Compute expected service forms (Vespers, Compline, Midnight, Matins, Hours, Liturgy)
    per Dolnytsky Part I ss 1.1-1.7 and Part III Eve rules.
    """
    prof = profile or OraclePracticeProfile()
    m, d = menologion_date
    is_great_feast = rank_code in ("[LORD]", "[MOG]")
    is_nativity_or_theophany_day = (m, d) in ((12, 25), (1, 6))
    is_nativity_or_theophany_eve = (m, d) in ((12, 24), (1, 5))

    # 1. Eve of Nativity (Dec 24) & Eve of Theophany (Jan 5) - Dolnytsky ss 3.4.6-3.4.8, 3.5.3-3.5.4
    if is_nativity_or_theophany_eve:
        eve_on_weekend = day_of_week in (0, 6)
        if eve_on_weekend:
            vespers_spec = OracleServiceSpec(
                service_id="vespers",
                is_present=True,
                service_variant="separate_great_vespers_of_feast",
                citation="Dolnytsky s 3.4.7 & s 3.4.8.3",
                slots={
                    "readings_count": OracleSlotSpec("readings_count", 8 if m == 12 else 11, "Dolnytsky s 3.4.8"),
                    "great_water_blessing_after_vespers": OracleSlotSpec(
                        "great_water_blessing_after_vespers", m == 1, "Dolnytsky s 3.5.4"
                    ),
                },
            )
            liturgy_spec = OracleServiceSpec(
                service_id="liturgy",
                is_present=True,
                service_variant="chrysostom_no_vespers",
                citation="Dolnytsky s 3.4.6-3.4.7",
            )
            hours_spec = OracleServiceSpec(
                service_id="hours",
                is_present=True,
                service_variant="usual_hours",
                citation="Dolnytsky s 3.4.7 (Royal Hours transferred to Friday)",
            )
        else:
            vespers_spec = OracleServiceSpec(
                service_id="vespers",
                is_present=True,
                service_variant="vesperal_liturgy_basil",
                citation="Dolnytsky s 3.4.7 & s 3.4.8.3",
                slots={
                    "readings_count": OracleSlotSpec("readings_count", 8 if m == 12 else 11, "Dolnytsky s 3.4.8"),
                    "great_water_blessing_after_vespers": OracleSlotSpec(
                        "great_water_blessing_after_vespers", m == 1, "Dolnytsky s 3.5.4"
                    ),
                },
            )
            liturgy_spec = OracleServiceSpec(
                service_id="liturgy",
                is_present=True,
                service_variant="basil_with_vespers",
                citation="Dolnytsky s 3.4.6-3.4.7",
            )
            hours_spec = OracleServiceSpec(
                service_id="hours",
                is_present=True,
                service_variant="royal_hours_with_typika",
                citation="Dolnytsky s 3.4.7",
            )

        compline_spec = OracleServiceSpec(
            service_id="compline",
            is_present=True,
            service_variant="great_compline_with_vigil_litiya",
            citation="Dolnytsky s 1.3.3 & s 3.4.8",
            slots={
                "octoechos_canon_suppressed": OracleSlotSpec("octoechos_canon_suppressed", True, "Dolnytsky s 3.4.6"),
            },
        )
        return {
            "vespers": vespers_spec,
            "compline": compline_spec,
            "midnight": OracleServiceSpec("midnight", False, "omitted_for_vigil", "Dolnytsky s 1.4"),
            "matins": OracleServiceSpec("matins", True, "great_matins_with_vigil", "Dolnytsky s 1.5.1"),
            "hours": hours_spec,
            "liturgy": liturgy_spec,
        }

    # 2. Transferred Royal Hours Friday (Dec 22/23 or Jan 3/4 when Eve is Sat/Sun)
    is_transferred_royal_hours_friday = (
        day_of_week == 5 and ((m == 12 and d in (22, 23)) or (m == 1 and d in (3, 4)))
    )
    if is_transferred_royal_hours_friday:
        return {
            "vespers": OracleServiceSpec("vespers", True, "daily_vespers", "Dolnytsky s 3.4.6"),
            "compline": OracleServiceSpec(
                "compline",
                True,
                "small_compline",
                "Dolnytsky s 1.3.1 & s 3.4.6",
                slots={"octoechos_canon_suppressed": OracleSlotSpec("octoechos_canon_suppressed", True, "Dolnytsky s 3.4.6")},
            ),
            "midnight": OracleServiceSpec("midnight", True, "daily_midnight", "Dolnytsky s 1.4"),
            "matins": OracleServiceSpec("matins", True, "daily_matins", "Dolnytsky s 3.4.6"),
            "hours": OracleServiceSpec(
                "hours", True, "royal_hours_with_typika", "Dolnytsky s 3.4.6-3.4.7 (transferred from weekend Eve)"
            ),
            "liturgy": OracleServiceSpec(
                "liturgy", False, "aliturigical_transferred_royal_hours", "Dolnytsky s 3.4.6; Lviv Synod"
            ),
        }

    # 3. Nativity (Dec 25) & Theophany (Jan 6) Feast Days
    if is_nativity_or_theophany_day:
        return {
            "vespers": OracleServiceSpec("vespers", True, "great_vespers", "Dolnytsky s 3.4.8 & s 3.5.4"),
            "compline": OracleServiceSpec(
                "compline",
                True,
                "small_compline",
                "Dolnytsky s 1.3.1 & s 3.4.6",
                slots={"octoechos_canon_suppressed": OracleSlotSpec("octoechos_canon_suppressed", True, "Dolnytsky s 3.4.6")},
            ),
            "midnight": OracleServiceSpec("midnight", False, "omitted_for_vigil", "Dolnytsky s 1.4"),
            "matins": OracleServiceSpec("matins", True, "great_matins_with_vigil", "Dolnytsky s 1.5.1"),
            "hours": OracleServiceSpec("hours", True, "festal_hours", "Dolnytsky s 1.6.2"),
            "liturgy": OracleServiceSpec(
                "liturgy",
                True,
                "basil_no_vespers" if day_of_week in (0, 1) else "chrysostom",
                "Dolnytsky s 3.4.6 & s 3.5.4 (Basil on Feast when Eve was Sat/Sun -> Feast is Sun/Mon)",
                slots={
                    "great_water_blessing_after_ambo": OracleSlotSpec(
                        "great_water_blessing_after_ambo", m == 1 and d == 6, "Dolnytsky s 3.5.4 Lviv Synod"
                    ),
                },
            ),
        }

    # 4. General Services (Sunday / Great Feast / Vigil / Polyeleos / Weekday)
    has_vigil = (
        is_great_feast
        or rank_code == "[VIGIL]"
        or (day_of_week == 0 and prof.vigil_mode == VigilMode.CANONICAL_ALL_NIGHT_VIGIL)
    )
    if is_great_feast or rank_code == "[VIGIL]" or day_of_week == 0:
        vespers_var = "great_vespers_with_vigil" if has_vigil else "great_vespers_no_vigil"
        matins_var = "great_matins_with_vigil" if has_vigil else "great_matins_no_vigil"
    elif rank_code in ("[POL]", "[GT DOX]") or is_apodosis:
        vespers_var = "great_vespers_no_vigil"
        matins_var = "great_matins_no_vigil"
    else:
        vespers_var = "daily_vespers"
        matins_var = "daily_matins"

    # Compline: Great Compline on Lenten Mon-Thu (and Fri per Slavic Triodia) or Cheesefare Tue/Thu
    if -48 <= pascha_offset <= -9 and day_of_week in (1, 2, 3, 4, 5):
        compline_var = "great_compline"
    elif pascha_offset in (-54, -52):  # Cheesefare Tue / Thu
        compline_var = "great_compline"
    else:
        compline_var = "small_compline" if prof.compline_mode == ComplineMode.DOLNYTSKY_FULL else "small_compline_abbreviated"

    oct_suppressed = is_compline_octoechos_canon_suppressed(
        menologion_date, day_of_week, rank_code, is_forefeast, is_afterfeast
    )

    return {
        "vespers": OracleServiceSpec("vespers", True, vespers_var, "Dolnytsky Part I s 1.2 & Part II"),
        "compline": OracleServiceSpec(
            "compline",
            True,
            compline_var,
            "Dolnytsky Part I s 1.3",
            slots={"octoechos_canon_suppressed": OracleSlotSpec("octoechos_canon_suppressed", oct_suppressed, "Dolnytsky s 1.3.1")},
        ),
        "midnight": OracleServiceSpec(
            "midnight",
            not has_vigil,
            "sunday_midnight" if day_of_week == 0 else ("saturday_midnight" if day_of_week == 6 else "daily_midnight"),
            "Dolnytsky Part I s 1.4",
        ),
        "matins": OracleServiceSpec("matins", True, matins_var, "Dolnytsky Part I s 1.5"),
        "hours": OracleServiceSpec(
            "hours",
            True,
            "festal_hours" if (is_great_feast or rank_code in ("[VIGIL]", "[POL]")) else ("sunday_hours" if day_of_week == 0 else "usual_hours"),
            "Dolnytsky Part I s 1.6",
        ),
        "liturgy": OracleServiceSpec("liturgy", True, "chrysostom", "Dolnytsky Part I s 1.1 & s 1.7"),
    }


def compute_fasting_and_vestments(
    menologion_date: Tuple[int, int],
    day_of_week: int,
    pascha_offset: int,
    rank_code: str,
) -> Dict[str, str]:
    """
    Canonical fasting and vestment color rules (Ordo Celebrationis & Dolnytsky Appendix).
    """
    m, d = menologion_date
    # Bright Week (Pascha 0..6) & Christmas-Theophany Svjatky (Dec 25 - Jan 4): fast-free
    if 0 <= pascha_offset <= 6 or (m == 12 and d >= 25) or (m == 1 and d <= 4):
        fast = "fast_free"
    elif (m, d) in ((12, 24), (1, 5), (8, 29), (9, 14)):
        fast = "strict_fast"
    elif -48 <= pascha_offset <= -1:
        fast = "great_lent_fast"
    elif day_of_week in (3, 5) and rank_code not in ("[LORD]", "[MOG]"):
        fast = "wed_fri_fast"
    else:
        fast = "no_fast"

    # Vestment color (Ordo / Lviv Synod)
    if (m, d) in ((9, 14), (8, 29)) or pascha_offset in (-28, -2, -3):
        vestment = "red_or_dark_red"
    elif -48 <= pascha_offset <= -1 and day_of_week not in (0, 6):
        vestment = "violet_or_dark"
    elif (m, d) == (12, 24) and day_of_week in (1, 2, 3, 4, 5):
        vestment = "violet_for_royal_hours_bright_for_feast"  # Dolnytsky s 3.4.7 line 1022
    elif rank_code == "[MOG]":
        vestment = "blue_or_white"
    else:
        vestment = "bright_gold_or_white"

    return {"fasting": fast, "vestment": vestment}
