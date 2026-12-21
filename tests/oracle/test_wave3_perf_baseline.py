# -*- coding: utf-8 -*-
"""
Wave 3 DO-10 Part B — Performance & Memory Baseline Verification.

Measures and verifies deterministic latency and peak RSS regression bounds across:
- Clean-process cold engine init (`RuthenianEngine(load_atomic_corpus=False)`)
- Representative 12-date canonical anchor resolve + digest + AST sweep
- Full 365-day 2026 resolve + digest + AST sweep
- Persisted baseline report: reports/audit_results/wave3_perf_baseline_2026_12_21.json
"""

from __future__ import annotations

import ctypes
import json
import os
import platform
import subprocess
import sys
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from engine.ir_schema import build_resolved_day_ast
from ruthenian_engine import RuthenianEngine

REPO_ROOT = Path(__file__).resolve().parents[2]
BASELINE_REPORT_PATH = REPO_ROOT / "reports" / "audit_results" / "wave3_perf_baseline_2026_12_21.json"

ANCHOR_12_DATES: tuple[date, ...] = (
    date(2026, 1, 6),   # Theophany (Great Feast of the Lord)
    date(2026, 3, 25),  # Annunciation (Lenten weekday Great Feast of Theotokos)
    date(2026, 3, 29),  # Palm Sunday
    date(2026, 4, 3),   # Great and Holy Friday
    date(2026, 4, 5),   # Pascha
    date(2026, 5, 24),  # Pentecost
    date(2026, 8, 6),   # Transfiguration
    date(2026, 8, 15),  # Dormition
    date(2026, 9, 10),  # Simple weekday in Afterfeast of Nativity of Theotokos
    date(2026, 10, 25), # Ordinary Sunday
    date(2026, 12, 6),  # Vigil Saint on Sunday (St. Nicholas)
    date(2026, 12, 25), # Nativity of Our Lord
)

# Calibrated regression bounds (Windows Python 3.14 measurements: ~39 ms p95, ~10 s / 365d, <250 MB RSS)
MAX_P95_MS = 500.0
MAX_TOTAL_365_S = 45.0
MAX_PEAK_RSS_MB = 600.0
MAX_COLD_INIT_MS = 10000.0


def get_peak_rss_mb() -> float:
    """Return current process peak resident set size in MiB using stdlib only."""
    if os.name == "nt":
        from ctypes import wintypes

        class _ProcessMemoryCounters(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(_ProcessMemoryCounters),
            wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL

        counters = _ProcessMemoryCounters()
        counters.cb = ctypes.sizeof(counters)
        ok = psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(counters), counters.cb)
        if ok:
            return round(counters.PeakWorkingSetSize / (1024 * 1024), 2)
    else:
        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        divisor = (1024 * 1024) if sys.platform == "darwin" else 1024
        return round(usage / divisor, 2)
    return 0.0


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, int(len(sorted_vals) * pct))
    return round(sorted_vals[idx], 3)


def measure_clean_cold_init() -> dict[str, float]:
    """Measure true cold RuthenianEngine(load_atomic_corpus=False) init in a fresh subprocess."""
    probe = (
        "import ctypes, json, os, time\n"
        "from ctypes import wintypes\n"
        "from ruthenian_engine import RuthenianEngine\n"
        "t0 = time.perf_counter()\n"
        "eng = RuthenianEngine(base_dir='.', load_atomic_corpus=False)\n"
        "init_ms = (time.perf_counter() - t0) * 1000.0\n"
        "rss_mb = 0.0\n"
        "if os.name == 'nt':\n"
        "    class PMC(ctypes.Structure):\n"
        "        _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD),\n"
        "            ('PeakWorkingSetSize', ctypes.c_size_t), ('WorkingSetSize', ctypes.c_size_t),\n"
        "            ('QuotaPeakPagedPoolUsage', ctypes.c_size_t), ('QuotaPagedPoolUsage', ctypes.c_size_t),\n"
        "            ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t), ('QuotaNonPagedPoolUsage', ctypes.c_size_t),\n"
        "            ('PagefileUsage', ctypes.c_size_t), ('PeakPagefileUsage', ctypes.c_size_t)]\n"
        "    k32 = ctypes.WinDLL('kernel32', use_last_error=True)\n"
        "    k32.GetCurrentProcess.restype = wintypes.HANDLE\n"
        "    psapi = ctypes.WinDLL('psapi', use_last_error=True)\n"
        "    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]\n"
        "    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL\n"
        "    c = PMC(); c.cb = ctypes.sizeof(c)\n"
        "    if psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(c), c.cb):\n"
        "        rss_mb = round(c.PeakWorkingSetSize / (1024 * 1024), 2)\n"
        "print('__PERF_JSON__' + json.dumps({'cold_init_ms': round(init_ms, 3), 'cold_init_peak_rss_mb': rss_mb, 'corpus_mode': eng.corpus_mode}))\n"
    )
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO_ROOT)
    proc = subprocess.run(
        [sys.executable, "-c", probe],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        timeout=60,
    )
    for line in proc.stdout.splitlines():
        if line.startswith("__PERF_JSON__"):
            return json.loads(line[len("__PERF_JSON__") :])
    raise RuntimeError(f"Cold-init probe did not emit __PERF_JSON__: stdout={proc.stdout!r}")


def _run_date_sweep(engine: RuthenianEngine, dates: list[date]) -> dict[str, Any]:
    latencies_ms: list[float] = []
    t_all = time.perf_counter()
    for day in dates:
        t0 = time.perf_counter()
        ctx = engine.get_liturgical_context(day)
        rub = engine.resolve_rubrics(ctx)
        digest = engine.generate_typikon_digest(ctx, rub, mode="full")
        ast = build_resolved_day_ast(
            engine,
            ctx,
            rub,
            digest,
            fasting=engine.resolve_fasting_rule(ctx),
            vestment=engine.resolve_vestment_color(ctx, rub),
            katavasia=engine.resolve_katavasia(ctx),
        )
        assert ast["schema_version"] == "1.0.0"
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
    total_s = round(time.perf_counter() - t_all, 3)
    sorted_ms = sorted(latencies_ms)
    return {
        "count": len(dates),
        "p50_ms": _percentile(sorted_ms, 0.50),
        "p95_ms": _percentile(sorted_ms, 0.95),
        "max_ms": round(sorted_ms[-1], 3) if sorted_ms else 0.0,
        "mean_ms": round(sum(sorted_ms) / len(sorted_ms), 3) if sorted_ms else 0.0,
        "total_s": total_s,
    }


def _collect_perf_baseline_in_process() -> dict[str, Any]:
    """Run cold init, 12-anchor sweep, and 365-day sweep in the current process."""
    t0 = time.perf_counter()
    eng = RuthenianEngine(base_dir=str(REPO_ROOT), load_atomic_corpus=False)
    cold_init_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    cold_init_peak_rss_mb = get_peak_rss_mb()

    anchor_metrics = _run_date_sweep(eng, list(ANCHOR_12_DATES))
    days_2026 = [date(2026, 1, 1) + timedelta(days=i) for i in range(365)]
    sweep_365 = _run_date_sweep(eng, days_2026)
    peak_rss_mb = get_peak_rss_mb()

    return {
        "schema_version": "1.0.0",
        "baseline_date": "2026-12-21",
        "corpus_mode": eng.corpus_mode,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "cold_init_ms": cold_init_ms,
        "cold_init_peak_rss_mb": cold_init_peak_rss_mb,
        "p50_ms": sweep_365["p50_ms"],
        "p95_ms": sweep_365["p95_ms"],
        "max_ms": sweep_365["max_ms"],
        "mean_ms": sweep_365["mean_ms"],
        "total_365_s": sweep_365["total_s"],
        "peak_rss_mb": peak_rss_mb,
        "anchor_12_dates": {
            "dates": [d.isoformat() for d in ANCHOR_12_DATES],
            **anchor_metrics,
        },
        "sweep_365": sweep_365,
        "regression_bounds": {
            "max_cold_init_ms": MAX_COLD_INIT_MS,
            "max_p95_ms": MAX_P95_MS,
            "max_total_365_s": MAX_TOTAL_365_S,
            "max_peak_rss_mb": MAX_PEAK_RSS_MB,
        },
    }


def collect_perf_baseline() -> dict[str, Any]:
    """Measure cold init, 12-anchor, and 365-day sweep in a clean subprocess so PeakWorkingSetSize is uncontaminated by earlier pytest tests."""
    probe = (
        "import json\n"
        "from tests.oracle.test_wave3_perf_baseline import _collect_perf_baseline_in_process\n"
        "print('__PERF_BASELINE_JSON__' + json.dumps(_collect_perf_baseline_in_process()))\n"
    )
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO_ROOT)
    proc = subprocess.run(
        [sys.executable, "-c", probe],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        timeout=120,
    )
    for line in proc.stdout.splitlines():
        if line.startswith("__PERF_BASELINE_JSON__"):
            return json.loads(line[len("__PERF_BASELINE_JSON__") :])
    raise RuntimeError(f"Perf baseline subprocess did not emit __PERF_BASELINE_JSON__: stdout={proc.stdout!r}")


def test_wave3_perf_baseline_report_artifact_schema_and_bounds():
    assert BASELINE_REPORT_PATH.exists(), f"Missing perf baseline artifact: {BASELINE_REPORT_PATH}"
    data = json.loads(BASELINE_REPORT_PATH.read_text(encoding="utf-8"))

    for key in ("p50_ms", "p95_ms", "max_ms", "mean_ms", "total_365_s", "peak_rss_mb", "cold_init_ms"):
        assert key in data, f"Missing required metric {key!r} in perf baseline report"
        assert isinstance(data[key], (int, float)) and data[key] > 0, f"Invalid value for {key}: {data[key]!r}"

    assert data["corpus_mode"] == "STANDALONE_GIT_TRACKED"
    assert data["anchor_12_dates"]["count"] == 12
    assert data["sweep_365"]["count"] == 365
    assert data["cold_init_ms"] < MAX_COLD_INIT_MS
    assert data["p95_ms"] < MAX_P95_MS
    assert data["total_365_s"] < MAX_TOTAL_365_S
    assert data["peak_rss_mb"] < MAX_PEAK_RSS_MB


def test_wave3_live_perf_and_memory_regression_bounds():
    live = collect_perf_baseline()
    assert live["cold_init_ms"] < MAX_COLD_INIT_MS, f"Cold init regression: {live['cold_init_ms']} ms"
    assert live["anchor_12_dates"]["p95_ms"] < MAX_P95_MS, f"12-anchor p95 regression: {live['anchor_12_dates']['p95_ms']} ms"
    assert live["p95_ms"] < MAX_P95_MS, f"365-day p95 regression: {live['p95_ms']} ms"
    assert live["total_365_s"] < MAX_TOTAL_365_S, f"365-day total time regression: {live['total_365_s']} s"
    assert live["peak_rss_mb"] < MAX_PEAK_RSS_MB, f"Peak RSS regression: {live['peak_rss_mb']} MiB"
