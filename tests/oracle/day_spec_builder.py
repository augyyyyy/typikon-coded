"""
Clean-Room 12-Dimension Canonical Day Spec Composer.

Composes Dolnytsky Parts I-V & 1996 Ordo Celebrationis specifications into a single
authoritative FullOracleDaySpec for any (civil_date, OraclePracticeProfile) tuple.

Zero imports from engine/ or digest/ (enforced by test_ast_isolation.py).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional, Tuple

from tests.oracle.models import (
    CalendarRegime,
    OraclePracticeProfile,
    PastoralTier,
    TempleArchetype,
)
from tests.oracle.spec_collisions_and_transfers import compute_collision_and_transfer
from tests.oracle.spec_computus_calendar import (
    civil_to_menologion_date,
    compute_eothinon,
    compute_floating_menaion_commemorations,
    compute_pascha_for_regime,
    compute_tone,
    compute_triodion_period,
)
from tests.oracle.spec_part1_ordo import (
    compute_immovable_katavasia,
    is_compline_octoechos_canon_suppressed,
)
from tests.oracle.spec_part2_paradigms import (
    compute_rank_doxology_and_polyeleos,
    select_paradigm,
)
from tests.oracle.spec_part3_menaion import (
    compute_menaion_period_flags,
    effective_rank_code_for_part3,
)
from tests.oracle.spec_part4_movable import compute_movable_day_spec
from tests.oracle.spec_part5_menologion_366 import get_menologion_entry
from tests.oracle.spec_part5_temple import compute_temple_feast_spec


@dataclass(frozen=True)
class FullOracleDaySpec:
    """Complete 12-dimension clean-room canonical expectation for one liturgical day."""

    # 1. Computus & Calendar Identity
    civil_date: date
    regime: CalendarRegime
    menologion_date: Tuple[int, int]
    pascha_date: date
    pascha_offset: int
    day_of_week: int  # 0=Sun .. 6=Sat
    tone: Optional[int]
    eothinon: Optional[int]
    triodion_period: str

    # 2. Rank & Paradigm
    effective_rank_code: str
    paradigm_id: str
    is_temple_feast_active: bool

    # 3. Vespers
    vespers_type: str
    # "served_on_eve" | "vesperal_basil" | "vesperal_chrysostom" | "separate_great_vespers_feast"
    # | "lenten_presanctified" | "lenten" | "burial" | "paschal" | "kneeling"
    # | "great_vigil" | "great_simple" | "daily"

    # 4. Compline & Octoechos Canon Suppression
    compline_type: str
    # "great_vigil_litiya" | "great_lenten" | "paschal_hours" | "suppressed_by_vigil" | "small"
    compline_octoechos_canon_suppressed: bool

    # 5. Hours
    hours_type: str  # "royal_hours" | "paschal_hours" | "lenten_hours" | "standard_hours"

    # 6. Matins, Polyeleos, & Doxology
    matins_type: str
    # "bright" | "passion" | "tomb" | "holy_thursday" | "bridegroom" | "lenten_weekday" | "great" | "daily"
    has_polyeleos: bool
    doxology_type: str  # "paschal" | "great" | "small"

    # 7. Divine Liturgy
    liturgy_type: str  # "chrysostom" | "basil" | "vesperal_basil" | "vesperal_chrysostom" | "presanctified" | "suppressed"

    # 8. Post-Liturgy / Vespers Extensions
    water_blessing: Optional[str]  # "great_sanctification_jordan" on Jan 5 & Jan 6, else None

    # 9. Katavasia Family
    katavasia_family: str
    # "nativity" | "theophany" | "exaltation" | "dormition" | "pascha" | "mid_pentecost"
    # | "pentecost" | "eucharist" | "triodion_special" | "theotokos_or_last_canon"

    # 10. Octoechos Dogmatikon Suppression at Lord I Call Both Now
    forbid_octoechos_dogmatikon_both_now: bool

    # 11. Floating Commemorations & Transfers
    floating_commemorations: Tuple[str, ...]
    is_saint_transferred_away: bool

    # 12. Fasting & Vestments
    fasting_category: str
    # "fast_free" | "nativity_forefeast_no_fish" | "paramony_strict" | "paramony_weekend_oil"
    # | "great_lent" | "holy_week" | "cheesefare_dairy" | "strict_feast_fast" | "ordinary_or_fast"
    vestment_category: str
    # "paramony_violet" | "transferred_theophany_bright" | "lenten_dark" | "passion_black_red" | "bright_or_festal"


def _map_katavasia_family(men_dt: Tuple[int, int], pascha_offset: int) -> str:
    """Map seasonal Katavasia family per Dolnytsky Part V Katavasia Table (lines 255-275)."""
    m, d = men_dt
    is_meeting_window = (m == 1 and d >= 15) or (m == 2 and d <= 9)

    if 0 <= pascha_offset <= 23 or pascha_offset == 28 or 32 <= pascha_offset <= 34 or pascha_offset in (36, 37):
        return "pascha"
    if 24 <= pascha_offset <= 27 or 29 <= pascha_offset <= 31:
        return "mid_pentecost"
    if pascha_offset in (35, 38, 40, 41) or 43 <= pascha_offset <= 47:
        return "ascension"
    if pascha_offset in (39, 42) or 49 <= pascha_offset <= 55:
        return "pentecost"
    if pascha_offset == 48:
        return "triodion_special"
    if 56 <= pascha_offset <= 59:
        return "theotokos_or_last_canon"
    if 60 <= pascha_offset <= 67:
        return "eucharist"

    # Meeting overlap window (Jan 15 - Feb 9): Katavasia of Meeting except Meatfare Sunday (-56, unless Feb 2)
    if is_meeting_window:
        if pascha_offset == -56 and men_dt != (2, 2):
            return "triodion_special"
        return "meeting"

    if men_dt == (3, 25):
        return "theotokos_or_last_canon"
    if pascha_offset in (-63, -56, -49, -42, -28, -8, -7) or (-6 <= pascha_offset <= -1):
        return "triodion_special"
    if -70 <= pascha_offset < 0:
        return "theotokos_or_last_canon"

    imm = compute_immovable_katavasia(men_dt, PastoralTier.STAGE_III_FULL_CANON)
    if imm == "christ_is_born":
        return "nativity"
    if imm == "the_deep_uncovered":
        return "theophany"
    if imm == "the_dry_land":
        return "meeting"
    if imm == "katavasia_exaltation":
        return "exaltation"
    if imm == "adorned_with_divine_glory":
        return "dormition"
    return "theotokos_or_last_canon"


def build_oracle_day_spec(
    civil_date: date,
    profile: Optional[OraclePracticeProfile] = None,
) -> FullOracleDaySpec:
    """ Deterministically compute all 12 liturgical dimensions from primary Dolnytsky/Ordo rules."""
    prof = profile or OraclePracticeProfile()
    regime = prof.calendar_regime
    dow = (civil_date.weekday() + 1) % 7
    pascha = compute_pascha_for_regime(civil_date.year, regime)
    offset = (civil_date - pascha).days
    men_dt = civil_to_menologion_date(civil_date, regime)
    m, d = men_dt

    tone = compute_tone(civil_date, regime)
    eothinon = compute_eothinon(civil_date, regime)
    t_period = compute_triodion_period(offset)
    floating_comms = compute_floating_menaion_commemorations(men_dt, dow, offset)

    entry = get_menologion_entry(m, d)
    eff_rank = effective_rank_code_for_part3(men_dt, entry.rank_code, use_ugcc_synodal=True, day_of_week=dow)
    flags = compute_menaion_period_flags(men_dt)
    paradigm = select_paradigm(
        dow,
        eff_rank,
        is_forefeast=flags.is_forefeast,
        is_afterfeast=flags.is_afterfeast,
        is_apodosis=flags.is_apodosis,
    )

    temple_spec = compute_temple_feast_spec(
        men_dt,
        offset,
        prof.temple_archetype,
        prof.temple_feast_date,
    )
    is_temple = temple_spec.is_temple_feast_active

    col_spec = compute_collision_and_transfer(men_dt, offset, dow, eff_rank)
    is_transferred = bool(col_spec and col_spec.is_saint_transferred_away and not is_temple)

    mov = compute_movable_day_spec(offset, dow)

    # --- Polyeleos & Doxology ---
    has_pol, dox_type = compute_rank_doxology_and_polyeleos(eff_rank, dow)
    # Dolnytsky Part III §3.6.3 (ll. 2426-2448): early Apodosis of the Meeting in Pre-Lent/Cheesefare
    is_effective_apodosis = flags.is_apodosis
    if m == 2 and 2 <= d <= 9:
        feb2_off = offset - (d - 2)
        if feb2_off in (-63, -62, -61):
            m_apod = -58
        elif feb2_off in (-60, -59, -58, -57):
            m_apod = -54
        elif feb2_off in (-56, -55):
            m_apod = -52
        elif feb2_off in (-54, -53):
            m_apod = -50
        elif feb2_off in (-52, -51, -50):
            m_apod = -49
        elif feb2_off in (-49, -48):
            m_apod = feb2_off
        else:
            m_apod = feb2_off + 7
        is_effective_apodosis = (offset == m_apod)
    if men_dt in ((12, 26), (1, 7)) or is_effective_apodosis:
        dox_type = "great"
    # Floating Sundays before/after Nativity & Forefathers & 6 Councils have NO Polyeleos unless fixed saint is [POL]/[VIGIL]
    if dow == 0 and any(
        fc in floating_comms
        for fc in ("sunday_forefathers", "sunday_before_nativity", "sunday_after_nativity", "sunday_fathers_6_councils")
    ) and eff_rank not in ("[LORD]", "[MOG]", "[VIGIL]", "[POL]"):
        has_pol = False

    if mov is not None:
        if 0 <= offset <= 6:
            has_pol = False
            dox_type = "paschal"
        elif -8 <= offset <= -1:
            if men_dt == (3, 25):
                if offset == 0:
                    has_pol = False
                    dox_type = "paschal"
                elif offset == -7:
                    has_pol = True
                    dox_type = "great"
                else:
                    has_pol = mov.has_polyeleos
                    dox_type = mov.doxology_type
            else:
                has_pol = mov.has_polyeleos
                dox_type = mov.doxology_type
        elif -48 <= offset <= -9 and dow in (1, 2, 3, 4, 5):
            if men_dt == (3, 25):
                has_pol = True
                dox_type = "great"
            elif eff_rank in ("[POL]", "[VIGIL]") and not (-48 <= offset <= -44) and offset != -17:
                has_pol = eff_rank in ("[POL]", "[VIGIL]")
                dox_type = "great"
            elif men_dt == (3, 26) and not (-48 <= offset <= -44) and offset != -17:
                has_pol = False
                dox_type = "great"
            else:
                has_pol = False
                dox_type = "small"
        else:
            has_pol = has_pol or mov.has_polyeleos
            if mov.doxology_type == "paschal":
                dox_type = "paschal"
            elif mov.doxology_type == "great" or dox_type == "great":
                dox_type = "great"
            if men_dt == (2, 6) and offset == -58:
                dox_type = "great"

    if is_temple and not (-8 <= offset <= 6):
        has_pol = True
        dox_type = "great"

    # --- Hours, Liturgy, Vespers, Compline, Matins ---
    is_transferred_rh_friday = (dow == 5 and ((m == 12 and d in (22, 23)) or (m == 1 and d in (3, 4))))
    water_blessing = "great_sanctification_jordan" if men_dt in ((1, 5), (1, 6)) else None

    if is_transferred_rh_friday:
        hours_type = "royal_hours"
        liturgy_type = "suppressed"
        vespers_type = "daily"
        compline_type = "small"
        matins_type = "daily"
    elif men_dt in ((12, 24), (1, 5)):
        if dow in (0, 6):
            hours_type = "standard_hours"
            liturgy_type = "chrysostom"
            vespers_type = "separate_great_vespers_feast"
        else:
            hours_type = "royal_hours"
            liturgy_type = "vesperal_basil"
            vespers_type = "vesperal_basil"
        compline_type = "small"
        matins_type = "great" if dow == 0 else "daily"
    elif men_dt in ((12, 25), (1, 6)):
        hours_type = "standard_hours"
        liturgy_type = "basil" if dow in (0, 1) else "chrysostom"
        vespers_type = "served_on_eve"
        compline_type = "great_vigil_litiya"
        matins_type = "great"
    elif 0 <= offset <= 6:
        hours_type = "paschal_hours"
        liturgy_type = "chrysostom"
        vespers_type = "paschal"
        compline_type = "paschal_hours"
        matins_type = "bright"
    elif offset == -2:
        hours_type = "royal_hours"
        if men_dt == (3, 25):
            liturgy_type = "vesperal_chrysostom"
            vespers_type = "vesperal_chrysostom"
        else:
            liturgy_type = "suppressed"
            vespers_type = "burial"
        compline_type = "small"
        matins_type = "passion"
    elif offset == -1:
        hours_type = "standard_hours"
        liturgy_type = "vesperal_basil"
        vespers_type = "vesperal_basil"
        compline_type = "small"
        matins_type = "tomb"
    elif offset == -3:
        hours_type = "standard_hours"
        liturgy_type = "vesperal_basil"
        vespers_type = "vesperal_basil"
        compline_type = "small"
        matins_type = "holy_thursday"
    elif -6 <= offset <= -4:
        hours_type = "lenten_hours"
        liturgy_type = "vesperal_chrysostom" if men_dt == (3, 25) else "presanctified"
        vespers_type = "vesperal_chrysostom" if men_dt == (3, 25) else "lenten_presanctified"
        compline_type = "great_lenten" if offset in (-6, -5) else "small"
        matins_type = "bridegroom"
    elif -48 <= offset <= -9 and dow in (1, 2, 3, 4, 5):
        if men_dt == (3, 25):
            hours_type = "standard_hours"
            liturgy_type = "vesperal_chrysostom"
            vespers_type = "vesperal_chrysostom"
            compline_type = "suppressed_by_vigil"
            matins_type = "great"
        elif is_temple:
            hours_type = "standard_hours"
            liturgy_type = "chrysostom"
            vespers_type = "great_vigil"
            compline_type = "suppressed_by_vigil"
            matins_type = "great"
        else:
            hours_type = "lenten_hours"
            is_pres = (
                dow in (3, 5)
                or offset == -17
                or (eff_rank in ("[POL]", "[VIGIL]") and not (-48 <= offset <= -44))
                or (men_dt == (3, 9) and not (-48 <= offset <= -44))
                or men_dt == (3, 26)
            )
            liturgy_type = "presanctified" if is_pres else "suppressed"
            vespers_type = "lenten_presanctified" if is_pres else "lenten"
            compline_type = "great_lenten"
            matins_type = "great" if dox_type == "great" else "lenten_weekday"
    elif offset in (-53, -51) and not is_temple and eff_rank not in ("[LORD]", "[MOG]", "[VIGIL]", "[POL]"):
        hours_type = "lenten_hours"
        liturgy_type = "suppressed"
        vespers_type = "lenten"
        compline_type = "small"
        matins_type = "great" if dox_type == "great" else "lenten_weekday"
    else:
        hours_type = "standard_hours"
        # Liturgy type
        if men_dt == (1, 1) or (-42 <= offset <= -14 and dow == 0):
            liturgy_type = "basil"
        else:
            liturgy_type = "chrysostom"

        # Vespers type
        if offset == 49:
            vespers_type = "kneeling"
        elif is_temple or eff_rank in ("[LORD]", "[MOG]", "[VIGIL]") or offset in (7, 39, 50, 60):
            vespers_type = "great_vigil"
        elif dow == 0:
            vespers_type = "great_simple" if (-70 <= offset <= -7 or 14 <= offset <= 56) else "great_vigil"
        elif has_pol or offset in (-8, 24, 68):
            vespers_type = "great_simple"
        else:
            vespers_type = "daily"

        # Compline type
        if offset in (-54, -52):
            compline_type = "great_lenten"
        elif dow != 0 and vespers_type == "great_vigil":
            compline_type = "suppressed_by_vigil"
        else:
            compline_type = "small"

        # Matins type
        if offset == 38:
            matins_type = "bright"
        elif dow == 0 or dox_type == "great" or has_pol:
            matins_type = "great"
        else:
            matins_type = "daily"

    compline_oct_suppressed = is_compline_octoechos_canon_suppressed(
        men_dt, dow, eff_rank, flags.is_forefeast, flags.is_afterfeast
    )

    kat_family = _map_katavasia_family(men_dt, offset)

    # Dogmatikon (1st Theotokion of Octoechos) is strictly forbidden at Both now on non-Sunday
    # Feasts of the Lord / Theotokos and non-Sunday Forefeasts / Afterfeasts / Apodoses.
    forbid_dogmatikon = bool(
        dow != 0
        and (
            eff_rank in ("[LORD]", "[MOG]")
            or flags.is_forefeast
            or flags.is_afterfeast
            or flags.is_apodosis
            or (0 <= offset <= 6)
            or offset in (39, 60)
        )
    )

    # Fasting & Vestments
    if -8 <= offset <= -1:
        fasting_cat = "holy_week"
    elif 0 <= offset <= 6 or -69 <= offset <= -63 or 49 <= offset <= 55 or (m == 12 and d >= 25) or (m == 1 and d <= 4):
        fasting_cat = "fast_free"
    elif men_dt in ((12, 24), (1, 5)):
        fasting_cat = "paramony_weekend_oil" if dow in (0, 6) else "paramony_strict"
    elif m == 12 and 20 <= d <= 23:
        fasting_cat = "nativity_forefeast_no_fish"
    elif men_dt in ((8, 29), (9, 14)):
        fasting_cat = "strict_feast_fast"
    elif -48 <= offset <= -9:
        fasting_cat = "great_lent"
    elif -55 <= offset <= -49:
        fasting_cat = "cheesefare_dairy"
    else:
        fasting_cat = "ordinary_or_fast"

    if (men_dt in ((12, 24), (1, 5)) and dow in (1, 2, 3, 4, 5)) or (dow == 5 and m == 12 and d in (22, 23)):
        vestment_cat = "paramony_violet"
    elif dow == 5 and m == 1 and d in (3, 4):
        vestment_cat = "transferred_theophany_bright"
    elif -6 <= offset <= -2:
        vestment_cat = "passion_black_red"
    elif -48 <= offset <= -9 and dow in (1, 2, 3, 4, 5) and eff_rank not in ("[LORD]", "[MOG]"):
        vestment_cat = "lenten_dark"
    else:
        vestment_cat = "bright_or_festal"

    return FullOracleDaySpec(
        civil_date=civil_date,
        regime=regime,
        menologion_date=men_dt,
        pascha_date=pascha,
        pascha_offset=offset,
        day_of_week=dow,
        tone=tone,
        eothinon=eothinon,
        triodion_period=t_period,
        effective_rank_code=eff_rank,
        paradigm_id=paradigm.paradigm_id,
        is_temple_feast_active=is_temple,
        vespers_type=vespers_type,
        compline_type=compline_type,
        compline_octoechos_canon_suppressed=compline_oct_suppressed,
        hours_type=hours_type,
        matins_type=matins_type,
        has_polyeleos=has_pol,
        doxology_type=dox_type,
        liturgy_type=liturgy_type,
        water_blessing=water_blessing,
        katavasia_family=kat_family,
        forbid_octoechos_dogmatikon_both_now=forbid_dogmatikon,
        floating_commemorations=floating_comms,
        is_saint_transferred_away=is_transferred,
        fasting_category=fasting_cat,
        vestment_category=vestment_cat,
    )
