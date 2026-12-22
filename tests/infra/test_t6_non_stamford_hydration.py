# -*- coding: utf-8 -*-
"""
Stage 4 (Plan P6 / T6) — Non-Stamford Corpus Hydration & Explicit Recension Provenance Tests.

Verifies:
1. Zero silent fallbacks across `lviv`, `royal_doors`, and `sheptytsky_2021` in non-strict mode.
2. Zero disguised Stamford hits inside `_resolve_from_atomic_corpus()` for `royal_doors`, `lviv`,
   and `sheptytsky_2021`.
3. Strict quarantine parity (`strict_corpus_mode=True` emits `TYPED_CORPUS_GAP` with zero bleed).
4. Lean-mode O(1) SQLite + byte-offset witness read-through (`load_atomic_corpus=False`),
   `lviv_2010_uk_db` Ukrainian resolution, and Sheptytsky 2021 verified shard hydration.
5. Cantor Dashboard `/api/resolve` `recension_meta.provenance_summary` and `/api/recensions`
   status endpoint, plus `NORMATIVE_GOLDEN` v1 SHA-256 immutability.
"""

from __future__ import annotations

from datetime import date
import hashlib
import importlib.util
import json
from pathlib import Path
import socketserver
import threading
import urllib.request

from ruthenian_engine import RuthenianEngine

REPO_ROOT = Path(__file__).resolve().parents[2]
SERVER_PATH = REPO_ROOT / "Data" / "prototypes" / "cantor_dashboard" / "server.py"
GOLDEN_PATH = REPO_ROOT / "reports" / "audit_results" / "helium_365_35_normative_golden.json"
RD_MANIFEST_PATH = REPO_ROOT / "Data" / "Service Books" / "Recensions" / "Royal Doors" / "JSON" / "_asset_coverage_manifest.json"
SL_DIR = REPO_ROOT.parent / "Shared_Lexicon" / "atomic_corpus"


def _load_server_module(mod_name: str = "cantor_dashboard_t6_test"):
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


def test_t6_zero_silent_fallbacks_non_strict():
    """lviv, royal_doors, and sheptytsky_2021 MUST never silently substitute another recension."""
    sample_dates = [
        date(2026, 1, 14),  # Ordinary weekday
        date(2026, 3, 25),  # Annunciation (Great Feast)
        date(2026, 4, 5),   # Pascha
        date(2026, 2, 23),  # Clean Monday (Great Lent)
    ]
    for rec in ("lviv", "royal_doors", "sheptytsky_2021"):
        eng = RuthenianEngine(
            base_dir=str(REPO_ROOT),
            version=rec,
            strict_corpus_mode=False,
            load_atomic_corpus=False,
        )
        orig_get_text = eng.get_text
        silent_violations = []
        explicit_fallbacks = 0

        def checked_get_text(text_id, *args, **kwargs):
            nonlocal explicit_fallbacks
            res = orig_get_text(text_id, *args, **kwargs)
            if isinstance(res, dict) and not (
                res.get("is_missing") or res.get("is_canonical_gap") or res.get("slot_provenance") == "TYPED_CORPUS_GAP"
            ):
                rr = str(res.get("recension_resolved") or rec).lower()
                if res.get("is_fallback"):
                    if not res.get("provenance_pill"):
                        silent_violations.append((rec, text_id, rr, "missing provenance_pill"))
                    else:
                        explicit_fallbacks += 1
                elif rr not in (rec.lower(), "system", "directive", ""):
                    silent_violations.append((rec, text_id, rr, "cross-recension without is_fallback=True"))
            return res

        eng.get_text = checked_get_text
        for d in sample_dates:
            ctx = eng.get_liturgical_context(d)
            rub = eng.resolve_rubrics(ctx)
            eng.generate_full_booklet(ctx, rub)

        assert not silent_violations, f"Silent fallback violations for {rec}: {silent_violations[:5]}"
        assert explicit_fallbacks > 0, f"Expected explicit fallback pills for source-absent {rec} ordinaries"


def test_t6_no_disguised_stamford_in_atomic_corpus():
    """_resolve_from_atomic_corpus must NEVER return Stamford canonical text stamped as royal_doors or lviv."""
    stamford_only_keys = (
        "horologion.vespers.psalm_103",
        "horologion.vespers.phos_hilaron_read",
        "octoechos.tone_1.saturday_vespers.stichera_resurrection_1",
    )
    eng = RuthenianEngine(base_dir=str(REPO_ROOT), version="royal_doors", load_atomic_corpus=False)
    for target_rec in ("royal_doors", "lviv", "sheptytsky_2021"):
        for key in stamford_only_keys:
            res = eng._resolve_from_atomic_corpus(key, target_rec, strict_mode=True)
            assert res is None, f"Disguised Stamford leak: {key} returned under {target_rec}: {res}"


def test_t6_strict_quarantine_parity_across_non_stamford():
    """strict_corpus_mode=True must emit TYPED_CORPUS_GAP for source-absent Horologion ordinaries."""
    for rec in ("royal_doors", "lviv", "sheptytsky_2021"):
        eng = RuthenianEngine(
            base_dir=str(REPO_ROOT),
            version=rec,
            strict_corpus_mode=True,
            load_atomic_corpus=False,
        )
        res = eng.get_text("horologion.vespers.psalm_103")
        assert isinstance(res, dict)
        assert res.get("slot_provenance") == "TYPED_CORPUS_GAP", f"Expected TYPED_CORPUS_GAP for {rec}, got {res}"
        assert res.get("is_canonical_gap") is True or res.get("is_missing") is True


def test_t6_lean_mode_witness_readthrough_and_hydrated_shards():
    """Verify lean-mode O(1) SQLite read-through (when Shared_Lexicon mounted), Lviv uk DB, and Sheptytsky shards."""
    eng_lviv = RuthenianEngine(base_dir=str(REPO_ROOT), version="lviv", load_atomic_corpus=False)
    assert len(eng_lviv.lviv_2010_uk_db) >= 290
    uk_res = eng_lviv.get_text("menaion.01_01.liturgy.troparion", context={"language": "uk"})
    assert isinstance(uk_res, dict) and not uk_res.get("is_missing")
    assert uk_res.get("is_fallback") is False
    assert uk_res.get("recension_resolved") == "lviv"

    eng_sh = RuthenianEngine(base_dir=str(REPO_ROOT), version="sheptytsky_2021", strict_corpus_mode=True, load_atomic_corpus=False)
    assert len(eng_sh.sheptytsky_2021_db) >= 291
    sh_res = eng_sh.get_text("menaion.03_25.liturgy.troparion")
    assert isinstance(sh_res, dict) and not sh_res.get("is_missing")
    assert sh_res.get("is_fallback") is False

    # Lean-mode O(1) read-through against Shared_Lexicon (if mounted)
    if (SL_DIR / "witness_coordinate_cube.sqlite").is_file() and (SL_DIR / "master_dot_byte_index.json").is_file():
        rd_atom = eng_lviv._resolve_from_atomic_corpus("menaion.03_25.vespers.stichera_lord_i_call_1", "royal_doors", strict_mode=True)
        assert rd_atom is not None and rd_atom.get("recension_resolved") == "royal_doors"
        assert rd_atom.get("slot_provenance") == "NATIVE_RECENSION"
        lv_atom = eng_lviv._resolve_from_atomic_corpus("menaion.03_25.vespers.stichera_lord_i_call_1", "lviv", strict_mode=True)
        assert lv_atom is not None and lv_atom.get("recension_resolved") == "lviv"
        assert lv_atom.get("slot_provenance") == "NATIVE_RECENSION"


def test_t6_server_provenance_summary_and_recensions_endpoint():
    """Verify /api/resolve provenance_summary (full & booklet_only) and /api/recensions endpoint."""
    srv_mod = _load_server_module("cantor_dashboard_t6_http_test")
    httpd, port = _start_ephemeral_server(srv_mod)
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/recensions", timeout=30) as resp:
            assert resp.status == 200
            rec_payload = json.loads(resp.read().decode("utf-8"))
        assert rec_payload.get("zero_silent_fallback_enforced") is True
        assert "royal_doors" in rec_payload.get("recensions", {})
        assert "lviv" in rec_payload.get("recensions", {})
        assert "sheptytsky_2021" in rec_payload.get("recensions", {})
        assert rec_payload["recensions"]["royal_doors"]["documented_absent_count"] == 6

        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}/api/resolve?date=2026-01-14&version=lviv&booklet_only=true",
            timeout=30,
        ) as resp:
            assert resp.status == 200
            lv_payload = json.loads(resp.read().decode("utf-8"))
        ps = lv_payload["recension_meta"].get("provenance_summary")
        assert isinstance(ps, dict)
        assert ps["fallback_slots"] > 0, f"Expected explicit fallback pills for lviv non-strict booklet, got {ps}"
        assert any("Stamford" in k or "Royal Doors" in k for k in ps["fallback_sources"]), ps
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_t6_golden_v1_immutable_and_royal_doors_absent_manifest_intact():
    """Confirm NORMATIVE_GOLDEN v3 SHA-256 (Praises Quarantine Remediation) is pinned and Royal Doors 6 absent shards remain {}."""
    assert GOLDEN_PATH.is_file()
    digest = hashlib.sha256(GOLDEN_PATH.read_bytes()).hexdigest()
    assert digest.startswith("cea71245e0e4") and digest.endswith("fd4f2ff"), (
        f"NORMATIVE_GOLDEN v3 hash mismatch! sha256={digest}"
    )
    manifest = json.loads(RD_MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["documented_absent_count"] == 6
    assert "text_horologion.json" in manifest["documented_absent_assets"]
