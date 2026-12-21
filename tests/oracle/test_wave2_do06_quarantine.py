# -*- coding: utf-8 -*-
"""
Wave 2 DO-06 Quarantine & Calendar Regime Tests (HD-01, HD-02, HD-09).

Verifies:
- HD-01: strict_corpus_mode=True on royal_doors disables backup_db ({}) and returns
         slot_provenance == "TYPED_CORPUS_GAP", is_canonical_gap is True, and
         a [TYPED_CORPUS_GAP: ...] badge for unresolved/missing keys.
- HD-09: engine.lviv_2010_uk_db holds the Ukrainian (_uk) Lviv 2010 propers and
         engine.stamford_printed_db == {} (no cross-wiring of Ukrainian propers).
- HD-02: calendar_regime="ugcc_official" loads json_db/calendar_ugcc_official.json
         while default calendar_regime="typikon_2010" loads json_db/calendar_typikon.json
         (preserving 13 day-level ugcc_synodal_override and 5 lviv_1899_transfer_to_sunday
         entries), including live HTTP /api/resolve?calendar_regime=ugcc_official.
"""

from __future__ import annotations

from collections.abc import Mapping
import importlib.util
import json
import socketserver
import threading
import urllib.request
from pathlib import Path

from ruthenian_engine import RuthenianEngine

REPO_ROOT = Path(__file__).resolve().parents[2]
SERVER_PATH = REPO_ROOT / "Data" / "prototypes" / "cantor_dashboard" / "server.py"


def _load_server_module(mod_name: str = "cantor_dashboard_do06_test"):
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


def test_do06_strict_corpus_mode_typed_gap_and_no_backup_bleed():
    eng = RuthenianEngine(
        base_dir=str(REPO_ROOT),
        version="royal_doors",
        strict_corpus_mode=True,
        load_atomic_corpus=False,
    )
    assert eng.strict_corpus_mode is True
    assert eng.backup_db == {}, "strict_corpus_mode=True must isolate backup_db to {}"

    missing_key = "menaion.strict_quarantine.nonexistent_test_troparion"
    res = eng.get_text(missing_key)
    assert isinstance(res, dict)
    assert res.get("slot_provenance") == "TYPED_CORPUS_GAP"
    assert res.get("is_canonical_gap") is True
    assert res.get("strict_corpus_mode") is True
    badge = str(res.get("canonical_gap_badge", ""))
    assert badge.startswith("[TYPED_CORPUS_GAP:")
    assert missing_key in badge


def test_do06_lviv_2010_uk_isolation_from_stamford_printed():
    eng = RuthenianEngine(
        base_dir=str(REPO_ROOT),
        version="royal_doors",
        load_atomic_corpus=False,
    )
    assert eng.stamford_printed_db == {}, "stamford_printed_db must not be cross-wired with Lviv _uk propers"
    uk_raw_count = sum(1 for k in eng.pure_typikon_db if k.endswith("_uk"))
    assert len(eng.lviv_2010_uk_db) == uk_raw_count
    assert len(eng.lviv_2010_uk_db) > 0, "Expected Ukrainian (_uk) Lviv 2010 propers in lviv_2010_uk_db"
    assert all(not k.endswith("_uk") for k in eng.lviv_2010_uk_db)


def test_do06_calendar_regime_selection_and_http_resolve():
    eng_typikon = RuthenianEngine(
        base_dir=str(REPO_ROOT),
        calendar_regime="typikon_2010",
        load_atomic_corpus=False,
    )
    eng_ugcc = RuthenianEngine(
        base_dir=str(REPO_ROOT),
        calendar_regime="ugcc_official",
        load_atomic_corpus=False,
    )

    assert eng_typikon.calendar_regime == "typikon_2010"
    assert eng_ugcc.calendar_regime == "ugcc_official"

    # Verify typikon_2010 preserves 13 synodal overrides & 5 lviv_1899_transfer_to_sunday rules
    synodal_count = sum(
        1 for v in eng_typikon.dolnytsky_fixed.values()
        if isinstance(v, Mapping) and "ugcc_synodal_override" in v
    )
    transfer_count = sum(
        1 for v in eng_typikon.dolnytsky_fixed.values()
        if isinstance(v, Mapping) and "lviv_1899_transfer_to_sunday" in v
    )
    assert synodal_count == 13, f"Expected 13 synodal overrides in typikon_2010, got {synodal_count}"
    assert transfer_count == 5, f"Expected 5 lviv_1899_transfer_to_sunday rules, got {transfer_count}"

    # Verify ugcc_official actually loaded calendar_ugcc_official.json (distinct from calendar_typikon.json)
    expected_ugcc = json.loads((REPO_ROOT / "json_db" / "calendar_ugcc_official.json").read_text(encoding="utf-8"))
    assert len(eng_ugcc.dolnytsky_fixed) == len(expected_ugcc)
    from engine.immutable_store import thaw_to_plain
    assert thaw_to_plain(eng_ugcc.dolnytsky_fixed["1-4"]["entries"]) == expected_ugcc["1-4"]["entries"]
    assert eng_ugcc.dolnytsky_fixed["1-4"]["entries"] != eng_typikon.dolnytsky_fixed["1-4"]["entries"]

    # Live HTTP /api/resolve verification for both full and booklet_only modes
    srv_mod = _load_server_module("cantor_dashboard_do06_http_test")
    httpd, port = _start_ephemeral_server(srv_mod)
    try:
        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}/api/resolve?date=2026-01-06&calendar_regime=ugcc_official",
            timeout=30,
        ) as resp:
            assert resp.status == 200
            payload_ugcc = json.loads(resp.read().decode("utf-8"))
        assert payload_ugcc["recension_meta"]["calendar_regime"] == "ugcc_official"

        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}/api/resolve?date=2026-01-06&calendar_regime=typikon_2010",
            timeout=30,
        ) as resp:
            assert resp.status == 200
            payload_typikon = json.loads(resp.read().decode("utf-8"))
        assert payload_typikon["recension_meta"]["calendar_regime"] == "typikon_2010"

        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}/api/resolve?date=2026-01-06&calendar_regime=ugcc_official&booklet_only=true",
            timeout=30,
        ) as resp:
            assert resp.status == 200
            payload_booklet = json.loads(resp.read().decode("utf-8"))
        assert payload_booklet["recension_meta"]["calendar_regime"] == "ugcc_official"

        # Ensure separate cached engines exist for the two regimes
        cache_keys = list(getattr(srv_mod.CantorDashboardHandler, "_engine_cache", {}).keys())
        regimes_cached = {k[6] for k in cache_keys if len(k) > 6}
        assert "ugcc_official" in regimes_cached
        assert "typikon_2010" in regimes_cached
    finally:
        httpd.shutdown()
        httpd.server_close()
