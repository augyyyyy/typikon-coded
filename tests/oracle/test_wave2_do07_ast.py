# -*- coding: utf-8 -*-
"""
Wave 2 DO-07 Tests: Frozen ResolvedDayAST (v1.0.0), HD-04 Service Combination,
HD-05 Irmos Standardization, HD-06 Litiya MRO Unshadowing, & Ode III/VI Binding.
"""

from __future__ import annotations

import importlib.util
import json
import socketserver
import threading
import urllib.request
from datetime import date
from pathlib import Path

from ruthenian_engine import RuthenianEngine
from digest.formatters.common import CommonFormatterMixin
from digest.formatters.vespers import VespersFormatterMixin
from engine.ir_schema import RESOLVED_DAY_AST_VERSION, build_resolved_day_ast

REPO_ROOT = Path(__file__).resolve().parents[2]
SERVER_PATH = REPO_ROOT / "Data" / "prototypes" / "cantor_dashboard" / "server.py"


def _load_server_module(mod_name: str = "cantor_dashboard_do07_test"):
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


def test_do07_hd04_service_combination_and_ast_schema():
    eng = RuthenianEngine(base_dir=str(REPO_ROOT), load_atomic_corpus=False)
    # Ordinary Sunday (Oct 25, 2026) -> Great Vespers + Great Matins (Separate) + St. John Chrysostom
    ctx_sun = eng.get_liturgical_context(date(2026, 10, 25))
    rub_sun = eng.resolve_rubrics(ctx_sun)
    dig_sun = eng.generate_typikon_digest(ctx_sun, rub_sun, mode="full")
    ast_sun = build_resolved_day_ast(
        eng,
        ctx_sun,
        rub_sun,
        dig_sun,
        fasting=eng.resolve_fasting_rule(ctx_sun),
        vestment=eng.resolve_vestment_color(ctx_sun, rub_sun),
        katavasia=eng.resolve_katavasia(ctx_sun),
    )

    assert ast_sun["schema_version"] == RESOLVED_DAY_AST_VERSION == "1.0.0"
    assert ast_sun["date"] == "2026-10-25"
    assert ast_sun["calendar_regime"] == "typikon_2010"
    assert ast_sun["paschalion"] == "gregorian"
    assert ast_sun["corpus_mode"] == "STANDALONE_GIT_TRACKED"
    combo = ast_sun["service_combination"]
    assert combo["is_all_night_vigil"] is False
    assert combo["label"] == "Great Vespers + Great Matins (Separate) + St. John Chrysostom"
    assert "All-Night Vigil" not in combo["label"]
    assert ast_sun["katavasia_policy"]["appointed"] is True
    assert len(ast_sun["sections"]) >= 2
    assert isinstance(ast_sun["ode_interludes"], dict)
    assert "ode_3" in ast_sun["ode_interludes"] and "ode_6" in ast_sun["ode_interludes"]
    assert "slot_provenance_summary" in ast_sun

    # With vigil_profile=True, All-Night Vigil IS emitted
    eng_vigil = RuthenianEngine(
        base_dir=str(REPO_ROOT),
        parish_profile={"vigil_profile": True},
        load_atomic_corpus=False,
    )
    ast_vigil = build_resolved_day_ast(eng_vigil, ctx_sun, rub_sun, dig_sun)
    assert ast_vigil["service_combination"]["is_all_night_vigil"] is True
    assert ast_vigil["service_combination"]["label"].startswith("All-Night Vigil (")


def test_do07_hd05_irmos_standardization_and_hd06_litiya_mro():
    # HD-06: VespersFormatterMixin must NOT shadow CommonFormatterMixin's Litiya formatters
    assert "_format_resolve_litya_content" not in VespersFormatterMixin.__dict__
    assert "_format_resolve_litiya_stichera" not in VespersFormatterMixin.__dict__
    assert hasattr(CommonFormatterMixin, "_format_resolve_litya_content")
    assert hasattr(CommonFormatterMixin, "_format_resolve_litiya_stichera")

    eng = RuthenianEngine(base_dir=str(REPO_ROOT), load_atomic_corpus=False)
    for d in (date(2026, 1, 6), date(2026, 8, 6), date(2026, 10, 25)):
        ctx = eng.get_liturgical_context(d)
        rub = eng.resolve_rubrics(ctx)
        dig = eng.generate_typikon_digest(ctx, rub, mode="full")
        assert "Heirmos" not in dig and "heirmos" not in dig, f"Legacy 'Heirmos' leaked on {d}"
        assert "Heirmoi" not in dig and "heirmoi" not in dig, f"Legacy 'Heirmoi' leaked on {d}"
        assert "Heirmologion" not in dig and "heirmologion" not in dig
        assert "Procession to the narthex" not in dig, f"Shadow Litiya choreography leaked on {d}"
        assert ("Irmos" in dig or "irmos" in dig or "Katavasia" in dig), f"Expected Irmos/Katavasia on {d}"


def test_do07_http_api_resolve_attaches_resolved_day_ast():
    srv_mod = _load_server_module("cantor_dashboard_do07_http_test")
    httpd, port = _start_ephemeral_server(srv_mod)
    try:
        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}/api/resolve?date=2026-10-25",
            timeout=30,
        ) as resp:
            assert resp.status == 200
            payload = json.loads(resp.read().decode("utf-8"))
        ast = payload.get("resolved_day_ast")
        assert isinstance(ast, dict)
        assert ast["schema_version"] == "1.0.0"
        assert ast["service_combination"]["label"] == "Great Vespers + Great Matins (Separate) + St. John Chrysostom"
        assert ast["service_combination"]["is_all_night_vigil"] is False
        assert len(ast["sections"]) >= 2
        assert len(ast["booklet_sections"]) >= 1
    finally:
        httpd.shutdown()
        httpd.server_close()
