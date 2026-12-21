# -*- coding: utf-8 -*-
"""
Post-Wave-1 Live HTTP 365+35 Characterization Sweep & 24-Date Playwright DOM Harness (HD-08 / Opus C5).

Matrix:
  1. 365 days of 2026 (2026-01-01 .. 2026-12-31)
  2. Frozen 35-Pascha-date manifest (March 22 .. April 25) x 8 movable/fixed collision anchors
  3. Boundary century-shift years (1899, 2026, 2101)
  4. 24-date live Chromium Playwright DOM check

Enforces:
  - PeakWorkingSet <= 450 MB on the live server process (GetProcessMemoryInfo)
  - p95 <= 500 ms HTTP /api/resolve latency
  - Emits CHARACTERIZATION_BASELINE + NegativeScopeReceipt (never auto-promotes to NORMATIVE_GOLDEN).
"""

from __future__ import annotations

import ctypes
import hashlib
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import date, timedelta, timezone, datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tests.oracle.surface_comparator import (
    build_negative_scope_receipt,
    compare_http_resolve_payload,
)

# Frozen 35-Pascha-Date Manifest (every possible Gregorian Pascha date Mar 22 .. Apr 25)
FROZEN_35_PASCHA_MANIFEST: List[Tuple[str, int]] = [
    ("03-22", 2285), ("03-23", 1913), ("03-24", 1940), ("03-25", 1951), ("03-26", 1967),
    ("03-27", 1910), ("03-28", 1937), ("03-29", 1959), ("03-30", 1902), ("03-31", 1907),
    ("04-01", 1923), ("04-02", 1961), ("04-03", 1904), ("04-04", 1915), ("04-05", 1931),
    ("04-06", 1947), ("04-07", 1901), ("04-08", 1917), ("04-09", 1939), ("04-10", 1955),
    ("04-11", 1909), ("04-12", 1903), ("04-13", 1941), ("04-14", 1963), ("04-15", 1900),
    ("04-16", 1911), ("04-17", 1927), ("04-18", 1954), ("04-19", 1908), ("04-20", 1919),
    ("04-21", 1935), ("04-22", 1962), ("04-23", 1905), ("04-24", 2011), ("04-25", 1943),
]

DOM_24_DATES: List[str] = [
    "2026-01-01",  # Circumcision / St. Basil
    "2026-01-05",  # Paramony of Theophany
    "2026-01-06",  # Theophany
    "2026-01-18",  # Sunday after Theophany / Zacchaeus
    "2026-02-02",  # Meeting of the Lord
    "2026-02-16",  # Clean Monday
    "2026-02-22",  # Sunday of Orthodoxy
    "2026-03-25",  # Annunciation (Lenten Wednesday)
    "2026-03-29",  # Palm Sunday
    "2026-04-03",  # Great Friday
    "2026-04-05",  # Pascha
    "2026-04-06",  # Bright Monday
    "2026-04-12",  # Thomas Sunday
    "2026-04-29",  # Mid-Pentecost
    "2026-05-14",  # Ascension
    "2026-05-24",  # Pentecost
    "2026-05-31",  # All Saints Sunday
    "2026-06-04",  # Feast of the Eucharist
    "2026-06-24",  # Nativity of St. John the Baptist
    "2026-06-29",  # Sts. Peter & Paul
    "2026-08-06",  # Transfiguration
    "2026-08-15",  # Dormition
    "2026-09-14",  # Exaltation of the Cross
    "2026-12-25",  # Nativity of the Lord
]


class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("cb", ctypes.c_ulong),
        ("PageFaultCount", ctypes.c_ulong),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def get_pid_memory_mb(pid: int) -> Tuple[float, float]:
    """Return (WorkingSetMB, PeakWorkingSetMB) for a running Windows PID."""
    PROCESS_QUERY_INFORMATION = 0x0400
    PROCESS_VM_READ = 0x0010
    k32 = ctypes.windll.kernel32
    k32.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
    k32.OpenProcess.restype = ctypes.c_void_p
    k32.CloseHandle.argtypes = [ctypes.c_void_p]
    k32.CloseHandle.restype = ctypes.c_int
    psapi = ctypes.windll.psapi
    psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
    psapi.GetProcessMemoryInfo.restype = ctypes.c_int

    h = k32.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, pid)
    if not h:
        raise OSError(f"OpenProcess failed for PID {pid}")
    try:
        c = PROCESS_MEMORY_COUNTERS()
        c.cb = ctypes.sizeof(c)
        ok = psapi.GetProcessMemoryInfo(h, ctypes.byref(c), c.cb)
        if not ok:
            raise OSError(f"GetProcessMemoryInfo failed for PID {pid}")
        return (
            round(c.WorkingSetSize / (1024 * 1024), 2),
            round(c.PeakWorkingSetSize / (1024 * 1024), 2),
        )
    finally:
        k32.CloseHandle(h)


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def wait_for_healthz(port: int, timeout_s: float = 30.0) -> Dict[str, Any]:
    deadline = time.monotonic() + timeout_s
    url = f"http://127.0.0.1:{port}/healthz?format=json"
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=3) as resp:
                if resp.status == 200:
                    return json.loads(resp.read().decode("utf-8"))
        except Exception:
            time.sleep(0.25)
    raise RuntimeError(f"Server on port {port} did not become healthy within {timeout_s}s")


def build_sweep_dates() -> Tuple[List[Tuple[date, str]], Dict[str, int]]:
    items: List[Tuple[date, str]] = []
    seen = set()

    def _add(d: date, bucket: str) -> None:
        key = (d, bucket)
        if d not in seen:
            seen.add(d)
            items.append(key)

    # 1. All 365 days of 2026
    d0 = date(2026, 1, 1)
    for offset in range(365):
        _add(d0 + timedelta(days=offset), "year_2026")

    # 2. 35 Pascha dates x 8 movable/fixed collision anchors
    c35_count = 0
    for mm_dd, yr in FROZEN_35_PASCHA_MANIFEST:
        pm, pd = (int(x) for x in mm_dd.split("-"))
        pascha = date(yr, pm, pd)
        anchors = [
            date(yr, 2, 2),              # Meeting of the Lord
            date(yr, 3, 25),             # Annunciation (Kyriopascha / Lent / Bright Week collision)
            date(yr, 4, 23),             # St. George (Pascha / Holy Week / Bright Week collision)
            pascha - timedelta(days=48), # Clean Monday
            pascha - timedelta(days=7),  # Palm Sunday
            pascha,                      # Pascha
            pascha + timedelta(days=39), # Ascension
            pascha + timedelta(days=49), # Pentecost
        ]
        for a in anchors:
            c35_count += 1
            _add(a, f"pascha_{mm_dd}_{yr}")

    # 3. Boundary century-shift years (1899=12d, 2026=13d, 2101=14d)
    boundary_dates = [
        date(1899, 1, 6), date(1899, 1, 19), date(1899, 3, 25), date(1899, 4, 2), date(1899, 12, 25),
        date(2101, 1, 6), date(2101, 1, 19), date(2101, 3, 25), date(2101, 4, 24), date(2101, 12, 25),
    ]
    for bd in boundary_dates:
        _add(bd, f"boundary_{bd.year}")

    counts = {
        "year_2026_days": 365,
        "pascha_35_x_8_slots": c35_count,
        "boundary_extra_slots": len(boundary_dates),
        "unique_dates_total": len(items),
    }
    return items, counts


def run_playwright_dom_check(port: int, dates: List[str]) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    base_url = f"http://127.0.0.1:{port}"
    page_errors: List[str] = []
    console_errors: List[str] = []
    date_failures: List[Dict[str, Any]] = []
    checked = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.on(
                "console",
                lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
            )
            page.goto(base_url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_selector("#liturgical-date-input", timeout=15000)
            page.wait_for_selector("#resolve-date-btn", timeout=15000)
            try:
                page.wait_for_selector("#context-spinner", state="hidden", timeout=15000)
            except Exception:
                pass

            for d_str in dates:
                page.fill("#liturgical-date-input", d_str)
                page.click("#resolve-date-btn")
                page.wait_for_selector("#context-spinner", state="hidden", timeout=15000)
                page.wait_for_selector(".context-row", timeout=15000)
                ctx_text = page.locator("#context-content").inner_text()
                checked += 1
                issues = []
                if "Unknown Case" in ctx_text:
                    issues.append("Unknown Case rendered in #context-content")
                if "[RESOLVE ERROR" in ctx_text or "[CANONICAL DEFECT" in ctx_text:
                    issues.append("Error marker rendered in #context-content")
                if len(ctx_text.strip()) < 20:
                    issues.append("Empty #context-content")
                if issues:
                    date_failures.append({"date": d_str, "issues": issues})
        finally:
            browser.close()

    return {
        "dates_checked": checked,
        "dates_target": len(dates),
        "page_errors": page_errors,
        "console_errors": console_errors,
        "date_failures": date_failures,
        "pass": (checked == len(dates) and not page_errors and not date_failures),
    }


def main() -> int:
    t_start = time.monotonic()
    port = find_free_port()
    server_script = REPO_ROOT / "Data" / "prototypes" / "cantor_dashboard" / "server.py"
    log_path = REPO_ROOT / "scratch" / "helium_sweep_server.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env["PORT"] = str(port)
    env["PYTHONUTF8"] = "1"

    with open(log_path, "w", encoding="utf-8") as log_f:
        proc = subprocess.Popen(
            [sys.executable, str(server_script)],
            cwd=str(REPO_ROOT),
            env=env,
            stdout=log_f,
            stderr=log_f,
        )
        try:
            healthz = wait_for_healthz(port, timeout_s=30.0)
            ws_boot, peak_boot = get_pid_memory_mb(proc.pid)

            sweep_items, matrix_counts = build_sweep_dates()
            latencies_ms: List[float] = []
            violations_by_date: Dict[str, List[str]] = {}
            http_errors: List[Dict[str, Any]] = []
            fingerprints: Dict[str, Dict[str, Any]] = {}
            typed_gap_keys: List[str] = []

            # Warm 1 request before latency distribution
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/resolve?date=2026-01-06", timeout=30) as r0:
                _ = r0.read()

            for civil_date, bucket in sweep_items:
                d_iso = civil_date.isoformat()
                url = f"http://127.0.0.1:{port}/api/resolve?date={d_iso}"
                t0 = time.perf_counter()
                try:
                    with urllib.request.urlopen(url, timeout=30) as resp:
                        raw = resp.read().decode("utf-8")
                        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                        latencies_ms.append(dt_ms)
                        if resp.status != 200:
                            http_errors.append({"date": d_iso, "status": resp.status})
                            continue
                        payload = json.loads(raw)
                except Exception as exc:
                    http_errors.append({"date": d_iso, "error": str(exc)})
                    continue

                vios = compare_http_resolve_payload(payload, civil_date, regime_name="full_gregorian")
                if vios:
                    violations_by_date[d_iso] = vios

                ctx = payload.get("context") or {}
                digest_str = str(payload.get("digest") or "")
                booklet_str = str(payload.get("booklet") or "")
                fingerprints[d_iso] = {
                    "bucket": bucket,
                    "tone": ctx.get("tone"),
                    "pascha_offset": ctx.get("pascha_offset"),
                    "rank": ctx.get("rank"),
                    "katavasia_id": (payload.get("katavasia") or {}).get("katavasia_id"),
                    "digest_sha256_16": hashlib.sha256(digest_str.encode("utf-8")).hexdigest()[:16],
                    "booklet_sha256_16": hashlib.sha256(booklet_str.encode("utf-8")).hexdigest()[:16],
                }

            ws_after_http, peak_after_http = get_pid_memory_mb(proc.pid)

            # 24-date Playwright DOM check
            dom_result = run_playwright_dom_check(port, DOM_24_DATES)
            ws_final, peak_final = get_pid_memory_mb(proc.pid)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()

    wall_s = round(time.monotonic() - t_start, 2)
    sorted_lat = sorted(latencies_ms)
    n_lat = len(sorted_lat)
    p50 = sorted_lat[int(n_lat * 0.50)] if n_lat else 0.0
    p95 = sorted_lat[min(n_lat - 1, int(n_lat * 0.95))] if n_lat else 0.0
    p99 = sorted_lat[min(n_lat - 1, int(n_lat * 0.99))] if n_lat else 0.0
    lat_max = sorted_lat[-1] if n_lat else 0.0

    receipt = build_negative_scope_receipt(
        surfaces_exercised=[
            "surface_1_resolvers",
            "surface_3_digest_full",
            "surface_4_booklet",
            "surface_6_http_api_resolve",
            "surface_7_browser_dom",
        ],
        recensions_exercised=["royal_doors"],
        dates_exercised_count=len(fingerprints),
        typed_corpus_gap_keys=typed_gap_keys,
        oracle_status="CHARACTERIZATION_BASELINE",
    )

    out_path = REPO_ROOT / "reports" / "audit_results" / "helium_365_35_characterization_baseline.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    report = {
        "schema_version": "1.0",
        "oracle_status": "CHARACTERIZATION_BASELINE",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "promotion_gate": "DO NOT PROMOTE TO NORMATIVE_GOLDEN until ~12-anchor human spot-check against 2010 Lviv Typikon Rubrics/*.md (HD-08 / Opus C5)",
        "healthz": healthz,
        "matrix_counts": matrix_counts,
        "frozen_35_pascha_manifest": FROZEN_35_PASCHA_MANIFEST,
        "performance": {
            "wall_clock_sec": wall_s,
            "http_requests": n_lat,
            "http_errors_count": len(http_errors),
            "latency_ms": {"p50": p50, "p95": p95, "p99": p99, "max": lat_max},
            "p95_gate_pass": p95 <= 500.0,
            "memory_mb": {
                "boot_ws": ws_boot,
                "boot_peak": peak_boot,
                "post_http_ws": ws_after_http,
                "post_http_peak": peak_after_http,
                "final_ws": ws_final,
                "final_peak": peak_final,
            },
            "ram_gate_450mb_pass": peak_final <= 450.0,
        },
        "oracle_parity": {
            "dates_violating": len(violations_by_date),
            "total_violations": sum(len(v) for v in violations_by_date.values()),
            "violations_by_date": violations_by_date,
            "http_errors": http_errors,
        },
        "playwright_dom_24": dom_result,
        "negative_scope_receipt": receipt.to_dict(),
        "fingerprints": fingerprints,
    }
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    summary = {
        "output_path": str(out_path),
        "oracle_status": report["oracle_status"],
        "wall_clock_sec": wall_s,
        "unique_dates": len(fingerprints),
        "http_errors": len(http_errors),
        "dates_violating": len(violations_by_date),
        "total_violations": report["oracle_parity"]["total_violations"],
        "p50_ms": p50,
        "p95_ms": p95,
        "p99_ms": p99,
        "max_ms": lat_max,
        "final_ws_mb": ws_final,
        "final_peak_mb": peak_final,
        "ram_gate_450mb_pass": peak_final <= 450.0,
        "p95_gate_500ms_pass": p95 <= 500.0,
        "dom_24_pass": dom_result["pass"],
        "dom_24_checked": dom_result["dates_checked"],
        "dom_page_errors": len(dom_result["page_errors"]),
        "dom_console_errors": len(dom_result["console_errors"]),
        "sample_violations": dict(list(violations_by_date.items())[:10]),
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
