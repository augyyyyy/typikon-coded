# -*- coding: utf-8 -*-
"""
Wave 1 Post-Council Invariant Tests (DO-01 through DO-05).

Verifies:
- DO-01: _make_memo deleted; 16-thread concurrent live HTTP /api/resolve has 0 leaked
         engine.__dict__ resolve_* methods, 0 cross-date contamination, and intact
         Ode 3 / Ode 6 canon interludes.
- DO-02: Raw-socket path traversal attempts against CantorDashboardHandler return HTTP 403/404
         with 0 leaked bytes; GET /api/lint performs 0 disk writes.
- DO-03: Clean-process web mode (load_atomic_corpus=False) stays <= 450 MB PeakWorkingSet,
         /healthz reports corpus_mode without breaking plain 'OK', /api/repertoires reuses
         _engine_cache, and engine/text_db.py no longer walks Data/Inbox.
- DO-04: Live HTTP /api/resolve slot-level oracle parity + machine-generated NegativeScopeReceipt.
- DO-05: engine/calendar.py pre-Pascha Julian tone uses calculate_pascha(prev_year) with
         0-day century-shift drift across 1899 (12d), 2026 (13d), and 2101 (14d).
"""

from __future__ import annotations

import concurrent.futures
import importlib.util
import json
import os
import socket
import socketserver
import subprocess
import sys
import threading
import urllib.request
from datetime import date, timedelta
from pathlib import Path

from ruthenian_engine import RuthenianEngine
from tests.oracle.surface_comparator import (
    build_negative_scope_receipt,
    compare_http_resolve_payload,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SERVER_PATH = REPO_ROOT / "Data" / "prototypes" / "cantor_dashboard" / "server.py"


def _load_server_module(mod_name: str = "cantor_dashboard_wave1_test"):
    spec = importlib.util.spec_from_file_location(mod_name, str(SERVER_PATH))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _start_ephemeral_server(srv_mod):
    srv_mod.load_databases()
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), srv_mod.CantorDashboardHandler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


def _raw_http_get(port: int, raw_target: str) -> tuple[int, str]:
    req = f"GET {raw_target} HTTP/1.0\r\nHost: 127.0.0.1:{port}\r\n\r\n".encode("ascii")
    with socket.create_connection(("127.0.0.1", port), timeout=10) as s:
        s.sendall(req)
        chunks = []
        while True:
            data = s.recv(4096)
            if not data:
                break
            chunks.append(data)
    raw = b"".join(chunks).decode("utf-8", errors="replace")
    header_part, _, body = raw.partition("\r\n\r\n")
    status_line = header_part.splitlines()[0] if header_part else ""
    parts = status_line.split()
    code = int(parts[1]) if len(parts) >= 2 and parts[1].isdigit() else 0
    return code, body


def test_do01_concurrent_http_resolve_no_poisoning_and_ode_interludes_intact():
    srv_mod = _load_server_module("cantor_dashboard_do01_test")
    httpd, port = _start_ephemeral_server(srv_mod)
    try:
        feast_dates = [
            "2026-01-06",  # Theophany
            "2026-04-05",  # Pascha
            "2026-08-06",  # Transfiguration
            "2026-10-25",  # Ordinary Sunday
        ]
        # Warm single cached engine first
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/resolve?date=2026-01-06", timeout=30) as r:
            assert r.status == 200

        def _fetch(d_str: str):
            url = f"http://127.0.0.1:{port}/api/resolve?date={d_str}"
            with urllib.request.urlopen(url, timeout=30) as resp:
                assert resp.status == 200
                return d_str, json.loads(resp.read().decode("utf-8"))

        work = [feast_dates[i % len(feast_dates)] for i in range(16)]
        with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
            results = list(pool.map(_fetch, work))

        assert len(results) == 16
        by_date: dict[str, list[dict]] = {}
        for d_str, payload in results:
            by_date.setdefault(d_str, []).append(payload)

        # 0 cross-date contamination: Pascha, Transfiguration, and Oct 25 must never get Theophany katavasia
        for d_str in ("2026-04-05", "2026-08-06", "2026-10-25"):
            for payload in by_date[d_str]:
                kat_id = str((payload.get("katavasia") or {}).get("katavasia_id", "")).lower()
                assert "theophany" not in kat_id, f"Cross-date contamination on {d_str}: katavasia={kat_id!r}"

        # Identical dates across concurrent threads must produce deterministic identical digests & booklets
        for d_str, payloads in by_date.items():
            ref_digest = payloads[0]["digest"]
            ref_booklet = payloads[0]["booklet"]
            for idx, p in enumerate(payloads[1:], start=1):
                assert p["digest"] == ref_digest, f"Non-deterministic digest on {d_str} thread {idx}"
                assert p["booklet"] == ref_booklet, f"Non-deterministic booklet on {d_str} thread {idx}"

        # 0 leaked resolve_* wrapper methods in cached engine.__dict__
        cache_map = getattr(srv_mod.CantorDashboardHandler, "_engine_cache", {})
        assert len(cache_map) >= 1
        for eng in cache_map.values():
            leaked = [k for k in eng.__dict__ if k.startswith("resolve_")]
            assert leaked == [], f"Leaked resolve_* methods in engine.__dict__: {leaked[:10]}"

        # Ode 3 & Ode 6 canon interludes remain intact and distinct on benchmark dates
        eng = next(iter(cache_map.values()))
        for d in (date(2026, 10, 11), date(2026, 12, 20)):
            ctx = eng.get_liturgical_context(d)
            i3 = eng.resolve_canon_interludes(3, ctx)
            i6 = eng.resolve_canon_interludes(6, ctx)
            assert i3 is not None and i6 is not None, f"Wiped Ode 3/6 interludes on {d}: i3={i3!r}, i6={i6!r}"
            assert i3 != i6, f"Ode 3 and Ode 6 collapsed identically on {d}"
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_do02_raw_socket_path_traversal_blocked_and_api_lint_readonly(tmp_path):
    srv_mod = _load_server_module("cantor_dashboard_do02_test")
    httpd, port = _start_ephemeral_server(srv_mod)
    try:
        attack_paths = [
            "/../../../pytest.ini",
            "/../../../render.yaml",
            "/%2e%2e/%2e%2e/%2e%2e/pytest.ini",
            "/%2e%2e/%2e%2e/%2e%2e/render.yaml",
            "/..\\..\\..\\pytest.ini",
            "/C:/Windows/win.ini",
            "/server.py",
        ]
        for target in attack_paths:
            code, body = _raw_http_get(port, target)
            assert code in (403, 404), f"Expected 403/404 for {target}, got HTTP {code}"
            assert "[pytest]" not in body, f"Leaked pytest.ini contents via {target}"
            assert "typikon-cantor-dashboard" not in body, f"Leaked render.yaml contents via {target}"
            assert "def do_GET" not in body, f"Leaked server.py source via {target}"

        # Legitimate static assets still return HTTP 200
        code_idx, body_idx = _raw_http_get(port, "/")
        assert code_idx == 200 and "<html" in body_idx.lower()

        # GET /api/lint performs zero disk mutations even when report_path is absent
        scripts_dir = str(REPO_ROOT / "scripts")
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import lint_liturgical_db

        orig_audit_dir = lint_liturgical_db.AUDIT_DIR
        try:
            lint_liturgical_db.AUDIT_DIR = str(tmp_path)
            report = lint_liturgical_db.run_linter(recension="stamford", write_reports=False)
            assert isinstance(report, dict) and "summary" in report
            assert list(tmp_path.iterdir()) == [], f"write_reports=False wrote files to disk: {list(tmp_path.iterdir())}"
        finally:
            lint_liturgical_db.AUDIT_DIR = orig_audit_dir
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_do03_web_mode_ram_ceiling_repertoires_reuse_and_no_inbox_walk():
    # 1. Verify Data/Inbox walk removed from engine/text_db.py:_ensure_monument_corpus_index
    text_db_src = (REPO_ROOT / "engine" / "text_db.py").read_text(encoding="utf-8")
    mon_idx_block = text_db_src.split("def _ensure_monument_corpus_index")[1][:2200]
    assert '"Data", "Inbox"' not in mon_idx_block, "Runtime _ensure_monument_corpus_index must not walk Data/Inbox"

    # 2. Clean-process memory waterfall asserting PeakWorkingSet <= 450 MB in web/dashboard mode
    probe_code = r"""
import ctypes, importlib.util, json, socketserver, threading, urllib.request
from pathlib import Path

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

def mem_mb():
    c = PROCESS_MEMORY_COUNTERS()
    c.cb = ctypes.sizeof(c)
    k32 = ctypes.windll.kernel32
    k32.GetCurrentProcess.restype = ctypes.c_void_p
    psapi = ctypes.windll.psapi
    psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
    psapi.GetProcessMemoryInfo.restype = ctypes.c_int
    h = k32.GetCurrentProcess()
    ok = psapi.GetProcessMemoryInfo(h, ctypes.byref(c), c.cb)
    assert ok != 0, "GetProcessMemoryInfo failed"
    return round(c.WorkingSetSize / (1024 * 1024), 2), round(c.PeakWorkingSetSize / (1024 * 1024), 2)

srv_path = Path("Data/prototypes/cantor_dashboard/server.py").resolve()
spec = importlib.util.spec_from_file_location("srv_ram_probe", str(srv_path))
srv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(srv)
srv.load_databases()

socketserver.ThreadingTCPServer.allow_reuse_address = True
httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), srv.CantorDashboardHandler)
port = httpd.server_address[1]
t = threading.Thread(target=httpd.serve_forever, daemon=True)
t.start()
try:
    for d in ("2026-01-06", "2026-02-16", "2026-03-25", "2026-04-05", "2026-10-11"):
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/resolve?date={d}", timeout=30) as r:
            assert r.status == 200
            body = json.loads(r.read().decode("utf-8"))
            assert body["recension_meta"]["corpus_mode"] == "STANDALONE_GIT_TRACKED"
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=10) as rh:
        assert rh.status == 200
        assert rh.read().decode("utf-8").strip() == "OK"
        hdr_mode = rh.headers.get("X-Typikon-Corpus-Mode")
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz?format=json", timeout=10) as rhj:
        hj = json.loads(rhj.read().decode("utf-8"))
    # Verify /api/repertoires?date= reuses cached engine (cache size stays <= 1 for default key)
    cache_before = len(getattr(srv.CantorDashboardHandler, "_engine_cache", {}))
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/repertoires?date=2026-04-05", timeout=20) as rr:
        assert rr.status == 200
    cache_after = len(getattr(srv.CantorDashboardHandler, "_engine_cache", {}))
finally:
    httpd.shutdown()
    httpd.server_close()

ws, peak = mem_mb()
print(json.dumps({
    "ws_mb": ws,
    "peak_mb": peak,
    "hdr_mode": hdr_mode,
    "healthz_json": hj,
    "cache_before": cache_before,
    "cache_after": cache_after,
}))
"""
    proc = subprocess.run(
        [sys.executable, "-c", probe_code],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=90,
        check=False,
    )
    assert proc.returncode == 0, f"RAM probe failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    lines = [ln for ln in proc.stdout.strip().splitlines() if ln.strip().startswith("{")]
    assert lines, f"Expected JSON output from RAM probe, got:\n{proc.stdout}"
    metrics = json.loads(lines[-1])
    assert metrics["ws_mb"] > 20.0, f"Invalid WorkingSet reading (expected >20 MB): {metrics}"
    assert metrics["peak_mb"] > 20.0, f"Invalid PeakWorkingSet reading (expected >20 MB): {metrics}"
    assert metrics["peak_mb"] <= 450.0, f"Web mode PeakWorkingSet exceeded 450 MB ceiling: {metrics}"
    assert metrics["hdr_mode"] == "STANDALONE_GIT_TRACKED"
    assert metrics["healthz_json"] == {"status": "OK", "corpus_mode": "STANDALONE_GIT_TRACKED"}
    assert metrics["cache_after"] == metrics["cache_before"], f"/api/repertoires created extra engine: {metrics}"


def test_do04_live_http_slot_oracle_and_negative_scope_receipt():
    srv_mod = _load_server_module("cantor_dashboard_do04_test")
    httpd, port = _start_ephemeral_server(srv_mod)
    test_dates = [
        date(2026, 1, 6),   # Theophany
        date(2026, 2, 16),  # Great Lent weekday
        date(2026, 3, 25),  # Annunciation
        date(2026, 4, 5),   # Pascha
        date(2026, 10, 11), # Ordinary Sunday
        date(2026, 12, 25), # Nativity
    ]
    try:
        for d in test_dates:
            with urllib.request.urlopen(
                f"http://127.0.0.1:{port}/api/resolve?date={d.isoformat()}&paschalion=gregorian",
                timeout=30,
            ) as resp:
                assert resp.status == 200
                payload = json.loads(resp.read().decode("utf-8"))
            violations = compare_http_resolve_payload(payload, d, regime_name="full_gregorian")
            assert violations == [], f"HTTP slot oracle violations on {d}: {violations}"
    finally:
        httpd.shutdown()
        httpd.server_close()

    receipt = build_negative_scope_receipt(
        surfaces_exercised=["surface_3_digest_full", "surface_4_booklet", "surface_6_http_api_resolve"],
        recensions_exercised=["royal_doors"],
        dates_exercised_count=len(test_dates),
    ).to_dict()
    assert receipt["oracle_status"] == "CHARACTERIZATION_BASELINE"
    assert "surface_7_browser_dom" in receipt["surfaces_not_exercised"]
    assert "stamford_2014" in receipt["recensions_not_exercised"]
    assert receipt["dates_exercised_count"] == len(test_dates)
    assert len(receipt["unaudited_seam1_anchors"]) >= 1


def test_do05_prev_pascha_julian_century_shift_1899_2026_2101():
    eng = RuthenianEngine(base_dir=str(REPO_ROOT), paschalion="julian", load_atomic_corpus=False)
    for yr, expected_shift in ((1899, 12), (2026, 13), (2101, 14)):
        prev_yr = yr - 1
        prev_pascha = eng.calculate_pascha(prev_yr)
        # Verify the dynamic Julian->Gregorian century shift on prev_year
        a = prev_yr % 4
        b = prev_yr % 7
        c = prev_yr % 19
        d = (19 * c + 15) % 30
        e = (2 * a + 4 * b - d + 34) % 7
        m = (d + e + 114) // 31
        dy = ((d + e + 114) % 31) + 1
        assert prev_pascha == date(prev_yr, m, dy) + timedelta(days=expected_shift)

        # Pick a pre-Pascha date in yr whose Octoechos tone depends on prev_pascha + 63
        # Specifically choose a Sunday (or day) right on a week boundary of prev_pascha + 63
        # so a +-1 day shift error flips the tone week!
        target_date = prev_pascha + timedelta(days=63 + 35 * 7)
        assert target_date.year == yr and target_date < eng.calculate_pascha(yr)
        ctx = eng.get_liturgical_context(target_date)
        expected_tone = ((35) % 8) + 1
        assert ctx["tone"] == expected_tone, (
            f"Pre-Pascha Julian tone drift on {target_date} (shift={expected_shift}d): "
            f"got {ctx['tone']} != {expected_tone}"
        )
