"""
Wave 5 Deep 12-Slot Equivalence Basis & Parsed 5-Surface Digest Verification Suite.

Proves that Typikon Coded resolves EVERY reachable liturgical equivalence class
accurately across all 12 Clean-Room dimensions and all 5 output surfaces — not merely
on 2026-2027, but across all 182 Nativity-Theophany weekday/weekend permutations,
non-Triodion Menologion states, 139x5 Movable states, Fixed x Movable collisions,
3 Calendar Regimes, and 5 Temple Archetypes.
"""

from __future__ import annotations

from datetime import date
import pytest

from tests.oracle.adapter_engine import build_engine_for_profile
from tests.oracle.day_spec_builder import build_oracle_day_spec
from tests.oracle.equivalence_basis import (
    build_menologion_non_triodion_basis,
    build_movable_and_collision_basis,
    build_nativity_theophany_182_basis,
)
from tests.oracle.models import (
    CalendarRegime,
    OraclePracticeProfile,
    TempleArchetype,
)
from tests.oracle.surface_comparator import (
    compare_five_surfaces,
    verify_engine_day_12_slots,
)


def test_all_182_nativity_theophany_weekday_permutations_12_slots_and_5_surfaces():
    """
    Exhaustively test ALL 182 (Dec 20..Jan 14) x (Sun..Sat) permutations + Zacchaeus joins
    across BOTH the 12-slot Clean-Room Oracle AND the parsed 5-Surface Digest/Card/Schedule AST.
    """
    profile = OraclePracticeProfile(calendar_regime=CalendarRegime.FULL_GREGORIAN)
    engine = build_engine_for_profile(profile)
    basis_dates = build_nativity_theophany_182_basis(CalendarRegime.FULL_GREGORIAN)
    assert len(basis_dates) >= 182, f"Expected all 26x7=182 Dec-Jan permutations, got {len(basis_dates)}"

    all_violations = []
    for dt in basis_dates:
        spec = build_oracle_day_spec(dt, profile)
        viols = compare_five_surfaces(engine, dt, regime_name="full_gregorian", oracle_spec=spec)
        all_violations.extend(viols)

    assert not all_violations, (
        f"Nativity-Theophany 182-state 5-surface/12-slot violations ({len(all_violations)}):\n"
        + "\n".join(all_violations[:30])
    )


@pytest.mark.parametrize(
    "regime",
    [
        CalendarRegime.FULL_GREGORIAN,
        CalendarRegime.REVISED_JULIAN_PASCHALION,
        CalendarRegime.OLD_JULIAN,
    ],
)
def test_old_julian_and_revised_nativity_theophany_182_permutations_12_slots(regime: CalendarRegime):
    """
    Verify all 182 Nativity-Theophany permutations across ALL THREE UGCC Calendar Regimes
    (including Old Julian where Nativity is civil Jan 7 and Theophany is civil Jan 19!).
    """
    profile = OraclePracticeProfile(calendar_regime=regime)
    engine = build_engine_for_profile(profile)
    basis_dates = build_nativity_theophany_182_basis(regime)
    assert len(basis_dates) >= 182

    violations = []
    for dt in basis_dates:
        spec = build_oracle_day_spec(dt, profile)
        violations.extend(verify_engine_day_12_slots(engine, dt, spec))

    assert not violations, f"Regime {regime.value} 182-state violations ({len(violations)}):\n" + "\n".join(violations[:25])


def test_menologion_non_triodion_equivalence_basis_12_slots():
    """
    Verify all astronomically reachable {Weekday, Saturday, Sunday} states across fixed Menologion
    dates outside Triodion/Pentecostarion (-70..+68) across all 12 Oracle dimensions.
    Note: Fixed dates Feb 15..May 29 (104 days) always fall inside -70..+68 for every Pascha
    (Mar 22..Apr 25), so the mathematical maximum outside -70..+68 is (366 - 104)*3 - 2 = 784 states.
    """
    profile = OraclePracticeProfile(calendar_regime=CalendarRegime.FULL_GREGORIAN)
    engine = build_engine_for_profile(profile)
    basis_dates = build_menologion_non_triodion_basis(CalendarRegime.FULL_GREGORIAN)
    assert len(basis_dates) >= 750, f"Expected >= 750 fixed Menologion non-Triodion states, got {len(basis_dates)}"

    violations = []
    for dt in basis_dates:
        spec = build_oracle_day_spec(dt, profile)
        violations.extend(verify_engine_day_12_slots(engine, dt, spec))

    assert not violations, f"Menologion basis 12-slot violations ({len(violations)}):\n" + "\n".join(violations[:30])


def test_movable_and_collision_equivalence_basis_12_slots_and_digest_samples():
    """
    Verify ~800+ Movable (-70..+68 across 5 anchor Paschas) + Fixed x Movable collision states
    (Feb 2, Mar 9, Mar 25 16-case matrix, Apr 23, May 8, Jun 24, Jun 29) across all 12 slots,
    plus full 5-surface parsed Digest checks on critical movable & collision landmarks.
    """
    profile = OraclePracticeProfile(calendar_regime=CalendarRegime.FULL_GREGORIAN)
    engine = build_engine_for_profile(profile)
    basis_dates = build_movable_and_collision_basis(CalendarRegime.FULL_GREGORIAN)
    assert len(basis_dates) >= 750, f"Expected >= 750 movable/collision states, got {len(basis_dates)}"

    violations = []
    for dt in basis_dates:
        spec = build_oracle_day_spec(dt, profile)
        violations.extend(verify_engine_day_12_slots(engine, dt, spec))

    # Deep 5-surface parsed Digest checks on high-risk movable & collision landmarks
    landmark_dates = [
        date(2026, 2, 18),  # Cheesefare Wednesday (-53, aliturgical)
        date(2026, 2, 25),  # Clean Wednesday (-46, Presanctified)
        date(2026, 3, 9),   # 40 Martyrs on Lenten Monday (Presanctified)
        date(2026, 3, 25),  # Annunciation on Lenten Wednesday (Vesperal Chrysostom)
        date(2026, 3, 26),  # Apodosis of Annunciation on Lenten Thursday (Presanctified)
        date(2026, 4, 2),   # Great Thursday (-3, Vesperal Basil)
        date(2026, 4, 3),   # Great Friday (-2, Royal Hours + Shroud, aliturgical)
        date(2026, 4, 4),   # Great Saturday (-1, Vesperal Basil)
        date(2026, 4, 5),   # Pascha (0)
        date(2026, 5, 14),  # Ascension (+39)
        date(2026, 5, 24),  # Pentecost (+49)
        date(2026, 6, 4),   # Most Holy Eucharist (+60)
        date(2016, 3, 25),  # Annunciation on Good Friday (-2, Vesperal Chrysostom!)
        date(2091, 4, 8),   # Kyriopascha proximity / late Pascha check
    ]
    for ldt in landmark_dates:
        spec = build_oracle_day_spec(ldt, profile)
        violations.extend(compare_five_surfaces(engine, ldt, regime_name="full_gregorian", oracle_spec=spec))

    assert not violations, f"Movable/Collision 12-slot & Digest violations ({len(violations)}):\n" + "\n".join(violations[:30])


@pytest.mark.parametrize(
    "archetype,feast_date,patron,check_date",
    [
        (TempleArchetype.LORD, (8, 6), "Transfiguration", date(2026, 8, 6)),
        (TempleArchetype.THEOTOKOS, (8, 15), "Dormition", date(2026, 8, 15)),
        (TempleArchetype.VIGIL_OR_POLYELEOS_SAINT, (12, 6), "St. Nicholas", date(2026, 12, 6)),
        (TempleArchetype.SIMPLE_SAINT, (10, 13), "Sts. Carpus & Papylus", date(2026, 10, 13)),
        (TempleArchetype.SIMPLE_SAINT, (4, 3), "St. Nikita", date(2026, 4, 3)),  # Suppressed on Good Friday!
    ],
)
def test_temple_archetypes_12_slot_parity(archetype, feast_date, patron, check_date):
    """Verify 12-slot parity for Patronal Temple Archetypes including Holy Week suppression."""
    profile = OraclePracticeProfile(
        calendar_regime=CalendarRegime.FULL_GREGORIAN,
        temple_archetype=archetype,
        temple_feast_date=feast_date,
        temple_patron=patron,
    )
    engine = build_engine_for_profile(profile)
    spec = build_oracle_day_spec(check_date, profile)
    viols = verify_engine_day_12_slots(engine, check_date, spec)
    assert not viols, "\n".join(viols)
