"""
Typed Canonical Oracle Data Models.

Zero imports from engine/ or digest/ (enforced by test_ast_isolation.py).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import Dict, List, Optional, Tuple


class CalendarRegime(str, Enum):
    """All three canonical UGCC Calendar x Paschalion regimes."""
    FULL_GREGORIAN = "full_gregorian"
    REVISED_JULIAN_PASCHALION = "revised_julian_paschalion"
    OLD_JULIAN = "old_julian"


class TempleArchetype(str, Enum):
    """Dolnytsky Part V ss 5.1-5.2 Temple Patronal archetypes."""
    NONE = "none"
    LORD = "lord"
    THEOTOKOS = "theotokos"
    VIGIL_OR_POLYELEOS_SAINT = "vigil_or_polyeleos_saint"
    SIMPLE_SAINT = "simple_saint"


class VigilMode(str, Enum):
    """Canonical vs. parish-adapted Vigil assembly modes."""
    CANONICAL_ALL_NIGHT_VIGIL = "canonical_all_night_vigil"
    PARISH_EVENING_VESPERS_MORNING_MATINS = "parish_evening_vespers_morning_matins"


class ComplineMode(str, Enum):
    """Strict Dolnytsky vs. Stamford-abbreviated Compline."""
    DOLNYTSKY_FULL = "dolnytsky_full"
    STAMFORD_ABBREVIATED = "stamford_abbreviated"


class PastoralTier(str, Enum):
    """POL-PAS-03 3-stage anti-burnout Matins compilation tiers."""
    STAGE_I_IRMOI_ONLY = "stage_1_irmoi_only"
    STAGE_II_REDUCED_TROPARIA = "stage_2_reduced_troparia"
    STAGE_III_FULL_CANON = "stage_3_full_canon"


@dataclass(frozen=True)
class OraclePracticeProfile:
    """Explicit intra-canonical / pastoral configuration profile."""
    calendar_regime: CalendarRegime = CalendarRegime.FULL_GREGORIAN
    temple_archetype: TempleArchetype = TempleArchetype.SIMPLE_SAINT
    temple_feast_date: Optional[Tuple[int, int]] = None
    temple_patron: str = "St. Nicholas"
    vigil_mode: VigilMode = VigilMode.CANONICAL_ALL_NIGHT_VIGIL
    compline_mode: ComplineMode = ComplineMode.DOLNYTSKY_FULL
    pastoral_tier: PastoralTier = PastoralTier.STAGE_III_FULL_CANON


@dataclass(frozen=True)
class OracleVariant:
    """Typed intra-canonical alternative permitted by Dolnytsky / Ordo."""
    variant_id: str
    default_choice: str
    permitted_alternatives: Tuple[str, ...]
    citation: str


@dataclass(frozen=True)
class OracleSlotSpec:
    """Expected value and canonical citation for a single liturgical slot."""
    slot_id: str
    expected_value: object
    citation: str
    variant: Optional[OracleVariant] = None


@dataclass(frozen=True)
class OracleServiceSpec:
    """Expected service presence, type, and internal slots."""
    service_id: str
    is_present: bool
    service_variant: str
    citation: str
    slots: Dict[str, OracleSlotSpec] = field(default_factory=dict)


@dataclass(frozen=True)
class OracleMenologionEntry:
    """Canonical fixed Menologion entry parsed from Dolnytsky Part V s 5.3."""
    month: int
    day: int
    rank_code: str
    solemnity_class: str
    raw_description: str
    commemorations: Tuple[str, ...]
    citation: str


@dataclass(frozen=True)
class OracleDaySpec:
    """Complete clean-room expectation for one civil date under a given profile."""
    civil_date: date
    menologion_date: Tuple[int, int]
    regime: CalendarRegime
    pascha_date: date
    pascha_offset: int
    day_of_week: int  # 0=Sun .. 6=Sat (Typikon convention)
    tone: Optional[int]  # 1..8 or None (Holy Week)
    eothinon: Optional[int]  # 1..11 or None
    triodion_period: str
    floating_commemorations: Tuple[str, ...]
    menologion_entry: OracleMenologionEntry
    services: Dict[str, OracleServiceSpec] = field(default_factory=dict)
    citations: Tuple[str, ...] = ()
