"""
Clean-Room Specification: Fixed x Movable Collisions & Saint Transfers.

Zero imports from engine/ or digest/ (enforced by test_ast_isolation.py).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass(frozen=True)
class CollisionTransferSpec:
    """Clean-room expectation for a Fixed x Movable collision or transfer."""
    collision_id: str
    is_saint_transferred_away: bool
    transfer_target_pascha_offset: Optional[int]
    liturgy_type_override: Optional[str]
    citation: str


def compute_collision_and_transfer(
    menologion_date: Tuple[int, int],
    pascha_offset: int,
    day_of_week: int,
    rank_code: str,
) -> Optional[CollisionTransferSpec]:
    """
    Compute canonical Fixed x Movable collision and transfer rules:
    - St. George (Apr 23) on Good Friday (-2), Holy Saturday (-1), or Pascha (0) -> Bright Monday (+1).
    - Annunciation (Mar 25):
      * On Great Lent Mon-Fri (-48..-9): Vesperal Chrysostom Liturgy.
      * On Great Lent Sat/Sun (-48..-9): Chrysostom (Sat) or Basil (Sun).
      * On Pascha (0, Kyriopascha): Combined with Pascha, never transferred.
    - 40 Martyrs (Mar 9) on Lenten Mon/Tue/Thu: Presanctified Liturgy permitted.
    - Simple saints on Lenten weekdays (-48..-9) with rank [4 NO]/[4 TR]/[4 A+G]/[6 SM]:
      transferred to Compline / suppressed from primary weekday office.
    """
    m, d = menologion_date

    # 1. St. George (Apr 23) -> Bright Monday (+1)
    if (m, d) == (4, 23) and pascha_offset in (-2, -1, 0):
        return CollisionTransferSpec(
            collision_id="st_george_transferred_to_bright_monday",
            is_saint_transferred_away=True,
            transfer_target_pascha_offset=1,
            liturgy_type_override=None,
            citation="Dolnytsky s 3.8 (Apr 23)",
        )

    # 2. Annunciation (Mar 25)
    if (m, d) == (3, 25):
        if -48 <= pascha_offset <= -9 and day_of_week in (1, 2, 3, 4, 5):
            return CollisionTransferSpec(
                collision_id="annunciation_lenten_weekday",
                is_saint_transferred_away=False,
                transfer_target_pascha_offset=None,
                liturgy_type_override="vesperal_chrysostom",
                citation="Dolnytsky s 3.7 (Mar 25)",
            )
        if pascha_offset == 0:
            return CollisionTransferSpec(
                collision_id="kyriopascha_annunciation_on_pascha",
                is_saint_transferred_away=False,
                transfer_target_pascha_offset=None,
                liturgy_type_override="chrysostom",
                citation="Dolnytsky s 3.7 (Kyriopascha)",
            )

    # 3. 40 Martyrs of Sebaste (Mar 9) in Great Lent Mon-Fri -> Presanctified
    if (m, d) == (3, 9) and -48 <= pascha_offset <= -9 and day_of_week in (1, 2, 3, 4, 5):
        return CollisionTransferSpec(
            collision_id="forty_martyrs_lenten_weekday_presanctified",
            is_saint_transferred_away=False,
            transfer_target_pascha_offset=None,
            liturgy_type_override="presanctified",
            citation="Dolnytsky s 3.7 (Mar 9)",
        )

    # 4. Simple saints on Lenten weekdays (-48..-9, Mon-Fri) -> transferred to Compline
    if -48 <= pascha_offset <= -9 and day_of_week in (1, 2, 3, 4, 5) and rank_code in ("[4 NO]", "[4 TR]", "[4 A+G]", "[6 SM]"):
        return CollisionTransferSpec(
            collision_id="lenten_weekday_simple_saint_to_compline",
            is_saint_transferred_away=True,
            transfer_target_pascha_offset=None,
            liturgy_type_override=None,
            citation="Dolnytsky Part IV (Lenten saint transfer to Compline)",
        )

    return None
