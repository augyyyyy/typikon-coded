"""
Wave 4 Tests: 5-Surface Equivalence (Angle 3), Server Cache-Key Isolation,
Stamford Sidecar Differential Check (Angle 6), and <10s Parish Schedule Exporter.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
import time

from Data.prototypes.cantor_dashboard.server import CantorDashboardHandler
from scripts.compile_stamford_office import main as stamford_main
from scripts.generate_parish_schedule_md import generate_schedule_markdown
from tests.oracle.adapter_engine import build_engine_for_profile
from tests.oracle.models import CalendarRegime, OraclePracticeProfile
from tests.oracle.surface_comparator import compare_five_surfaces


def test_angle3_five_surface_equivalence_on_key_dates():
    """Verify all 5 surfaces agree on key Nativity-Theophany & Paschal dates."""
    profile = OraclePracticeProfile(calendar_regime=CalendarRegime.FULL_GREGORIAN)
    engine = build_engine_for_profile(profile)

    for dt in (
        date(2026, 12, 20),
        date(2026, 12, 24),
        date(2026, 12, 25),
        date(2027, 1, 5),
        date(2027, 1, 6),
        date(2027, 1, 10),
        date(2026, 4, 5),
    ):
        violations = compare_five_surfaces(engine, dt, regime_name="full_gregorian")
        assert not violations, "\n".join(violations)


def test_parish_schedule_exporter_26_days_under_10_seconds():
    """Verify Surface #5 generates the 26-day Dec 20 - Jan 14 schedule in <10s."""
    t0 = time.perf_counter()
    md = generate_schedule_markdown(
        date(2026, 12, 20),
        date(2027, 1, 14),
        regime="full_gregorian",
        mode="full-parish",
    )
    elapsed = time.perf_counter() - t0
    assert elapsed < 10.0, f"Schedule exporter took {elapsed:.2f}s (>10s limit)"
    assert "2026-12-20" in md and "2027-01-14" in md
    assert "royal_hours" in md.lower() or "vesperal" in md.lower() or "liturgy_basil" in md.lower()


def test_server_engine_cache_key_isolates_temple_profiles():
    """
    Verify server.py _engine_cache key includes temple_feast_date and temple_patron
    so consecutive requests for different parishes never collide.
    """
    import inspect
    src = inspect.getsource(CantorDashboardHandler.api_resolve)
    assert "temple_feast_date" in src.split("engine_key = (")[1].split(")")[0]
    assert "temple_patron" in src.split("engine_key = (")[1].split(")")[0]
    assert "parish_profile" in src.split("engine_key = (")[1].split(")")[0]


def test_angle6_stamford_short_typicon_sidecar_differential(tmp_path: Path):
    """
    Angle 6: Verify Stamford 2014 Short Typicon sidecar compiler executes cleanly
    and preserves canonical Sunday/Weekday service structure.
    """
    out_dir = tmp_path / "stamford_out"
    rc = stamford_main([
        "--date", "2026-12-20",
        "--paschalion", "gregorian",
        "--mode", "propers",
        "--output-dir", str(out_dir),
    ])
    assert rc == 0
    md_files = list(out_dir.glob("*.md"))
    assert md_files, "compile_stamford_office.py produced no .md output"
    content = md_files[0].read_text(encoding="utf-8")
    assert "Tone 5" in content or "Vespers" in content or "Matins" in content
