"""
Clean-Room Specification: Dolnytsky Part V ss 5.1-5.2 Temple Archetypes.

Zero imports from engine/ or digest/ (enforced by test_ast_isolation.py).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

from tests.oracle.models import TempleArchetype


@dataclass(frozen=True)
class TempleDaySpec:
    """Expected patronal elevation on the Temple's feast day."""
    is_temple_feast_active: bool
    has_polyeleos: bool
    doxology_type: str
    vespers_type: str
    matins_type: str
    citation: str


def compute_temple_feast_spec(
    menologion_date: Tuple[int, int],
    pascha_offset: int,
    archetype: TempleArchetype,
    temple_feast_date: Optional[Tuple[int, int]],
) -> TempleDaySpec:
    """
    Dolnytsky Part V ss 5.1-5.2:
    When civil/Menologion date matches temple_feast_date (and archetype != NONE),
    the parish celebrates its Patronal Feast with Vigil, Polyeleos, and Great Doxology,
    unless superseded by Holy Week (-7..-1) or Pascha (0).
    """
    if archetype == TempleArchetype.NONE or not temple_feast_date:
        return TempleDaySpec(False, False, "small", "daily", "daily", "Dolnytsky Part V (no temple feast)")

    if menologion_date != temple_feast_date:
        return TempleDaySpec(False, False, "small", "daily", "daily", "Dolnytsky Part V (non-patronal day)")

    # Holy Week & Pascha supersede local patronal Vigil
    if -7 <= pascha_offset <= 0:
        return TempleDaySpec(True, False, "great" if pascha_offset == -1 else "small", "suppressed_by_holy_week", "suppressed_by_holy_week", "Dolnytsky Part V s 5.2")

    return TempleDaySpec(
        is_temple_feast_active=True,
        has_polyeleos=True,
        doxology_type="great",
        vespers_type="great_vigil",
        matins_type="great",
        citation="Dolnytsky Part V ss 5.1-5.2",
    )
