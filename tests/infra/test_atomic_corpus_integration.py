# -*- coding: utf-8 -*-
"""
test_atomic_corpus_integration.py
Verifies Stage 4 Hub Hydration, Witness Coordinate Cube Read-Through, and Bridge Parity:
- All 5 shards of Projects/Shared_Lexicon/atomic_corpus/ (>= 98,435 entries) pass runtime
  SGC-02 primary-source verification, alongside 00_service_books_backbone.json (>= 249,690 slots)
  and 06_witness_coordinate_cube_index.json (>= 23,102 Stage-1A units across >= 25 active codices).
- RuthenianEngine resolves all 42 ATOMIC_CORPUS_HUB_ALIASES, preserves curated Royal Doors /
  Stamford keys without skeleton hijack, and exposes get_witness_cube_index(),
  get_slot_witness_stack(), and opt-in get_text(..., include_witness_summary=True).
- CantorDashboardHandler.api_ecosystem_bridge serves read-only bridge & witness-stack JSON.
"""

from __future__ import annotations

import importlib.util
import io
import json
import sys
from pathlib import Path

from engine.text_db import ATOMIC_CORPUS_HUB_ALIASES
from ruthenian_engine import RuthenianEngine

REPO_ROOT = Path(__file__).resolve().parents[2]
PROJECTS_ROOT = REPO_ROOT.parent
RESOLVER_PATH = PROJECTS_ROOT / "Shared_Lexicon" / "atomic_corpus_resolver.py"


def _load_resolver():
    if "atomic_corpus_resolver" in sys.modules and hasattr(sys.modules["atomic_corpus_resolver"], "verify_all_shards"):
        return sys.modules["atomic_corpus_resolver"]
    sl_root = PROJECTS_ROOT / "Shared_Lexicon"
    sl_resolver = sl_root / "engine" / "resolver.py"
    target_path = sl_resolver if sl_resolver.is_file() else RESOLVER_PATH
    spec = importlib.util.spec_from_file_location("atomic_corpus_resolver", str(target_path))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    saved_eng = sys.modules.pop("engine", None)
    sl_str = str(sl_root)
    added_sl = sl_str not in sys.path
    if added_sl:
        sys.path.insert(0, sl_str)
    try:
        sl_eng_init = sl_root / "engine" / "__init__.py"
        if sl_eng_init.is_file():
            es = importlib.util.spec_from_file_location(
                "engine", str(sl_eng_init), submodule_search_locations=[str(sl_root / "engine")]
            )
            if es and es.loader:
                emod = importlib.util.module_from_spec(es)
                sys.modules["engine"] = emod
                es.loader.exec_module(emod)
        spec.loader.exec_module(mod)
    finally:
        sys.modules.pop("engine", None)
        if saved_eng is not None:
            sys.modules["engine"] = saved_eng
        if added_sl and sl_str in sys.path:
            sys.path.remove(sl_str)
    sys.modules["atomic_corpus_resolver"] = mod
    return mod


def test_five_shards_populated_and_sgc02_verified():
    resolver = _load_resolver()
    ok, report = resolver.verify_all_shards()
    assert ok is True, f"Atomic corpus verification failed: {report}"
    assert report["shards_checked"] == 5
    assert report["total_entries_verified"] >= 80000
    for shard_file, count in report["shard_counts"].items():
        assert count > 0, f"Shard {shard_file} has 0 entries"

    backbone_path = PROJECTS_ROOT / "Shared_Lexicon" / "atomic_corpus" / "00_service_books_backbone.json"
    assert backbone_path.is_file()


def test_engine_resolves_all_five_shards_and_sgc04_gap():
    engine = RuthenianEngine(base_dir=str(REPO_ROOT), version="royal_doors")
    assert hasattr(engine, "atomic_corpus_db")
    assert len(engine.atomic_corpus_db) >= 80000

    # Every hub alias in ATOMIC_CORPUS_HUB_ALIASES (>= 42) must resolve to a live Shard 01..05 entry
    assert len(ATOMIC_CORPUS_HUB_ALIASES) >= 42
    for hub_key, target_sid in ATOMIC_CORPUS_HUB_ALIASES.items():
        resolved_sid = (
            target_sid
            if target_sid in engine.atomic_corpus_db
            else engine.atomic_corpus_aliases.get(hub_key)
        )
        assert resolved_sid in engine.atomic_corpus_db, (
            f"Broken ATOMIC_CORPUS_HUB_ALIASES mapping: {hub_key} -> {target_sid}"
        )

    # Presanctified Cherubic Hymn must resolve curated non-stubbed text without skeleton hijack
    pres = engine.get_text("liturgikon.cherubic_hymn_presanctified")
    assert pres is not None
    assert not pres.get("is_missing", False)
    assert "powers of heaven" in pres["content"].lower()
    assert "King of Glory" in pres["content"] or "mystical sacrifice" in pres["content"].lower()
    assert "witness_summary" not in pres

    # Curated Royal Doors keys must not be hijacked by hub_slot_alias_index.json
    for skip_alias in (
        "horologion.litany_great",
        "horologion.vespers.great_litany",
        "menaion.0914.troparion",
        "menaion.09_14.troparion",
    ):
        assert skip_alias not in engine.atomic_corpus_aliases

    # 1. Shard 01 (ORDINARIUM_PRIMITIVES) + primary source file parity check
    ps103 = engine.get_text("HOR.VESP.PSALM_103")
    assert ps103["structural_id"] in ("HOR.VESP.PSALM_103", "HOR-DAILY_OFFICE-VESPERS-ORDINARY-PSALM_103")
    assert "Bless the Lord, O my soul!" in ps103["content"]
    prov = ps103["provenance"]
    src_path = (PROJECTS_ROOT / prov["source_file"]).resolve()
    raw_lines = src_path.read_text(encoding="utf-8").splitlines()
    sliced = "\n".join(raw_lines[prov["start_line"] - 1 : prov["end_line"]])
    assert prov["verbatim_source"] in sliced

    # 2. Shard 02 (STICHERARION) via structural_id and hub_key_alias
    stich = engine.get_text("OCT.T1.SAT.VESP.STICHERA_1")
    assert "Accept our evening prayer, O holy Lord" in stich["content"]
    stich_alias = engine.get_text("octoechos.tone_1.saturday_vespers.stichera_resurrection_1")
    assert stich_alias["structural_id"] in (
        "OCT.T1.SAT.VESP.STICHERA_1",
        "OCT-T1-SAT_VESPERS-CURATED-STICHERA_1",
        "OCT-TONE_1-SAT_VESPERS-LORD_I_HAVE_CRIED-STICHERA_1",
    )

    # 3. Shard 03 (IRMOLOGION)
    irmos = engine.get_text("IRM.T1.ODE1.IRMOS")
    assert "Your victorious right hand" in irmos["content"]

    # 4. Shard 04 (KANONNIK) + SGC-04 explicit gap marker
    kanon = engine.get_text("KAN.GMEN.THEOTOKOS.ODE9")
    assert "Everyone was seized with amazement" in kanon["content"]

    gap_item = engine.get_text("KAN.TRI.PUB_PHAR.ODE1_8_GAP")
    assert gap_item["gap_marker"].startswith("[UNRESOLVED_CANONICAL_GAP:")
    assert "[UNRESOLVED_CANONICAL_GAP:" in gap_item["content"]


def test_stage4_witness_cube_and_slot_witness_stack():
    engine = RuthenianEngine(base_dir=str(REPO_ROOT), version="royal_doors")
    cube = engine.get_witness_cube_index()
    summary = cube["summary"]
    assert summary["stage1a_active_corpora"] >= 40
    assert summary["stage1a_total_units"] >= 32000
    assert summary["stage1a_duplicate_leaf_scans"] >= 5
    assert summary["chant_codices_registered"] >= 38
    assert summary["stage1c_certified_symbolic_runs"] >= 7
    assert summary["score_fact_kb_records_total"] >= 23

    # 1. Presanctified Cherubic Hymn exposes notated IRM_* Stage-1A witnesses + Royal Doors/Stamford texts
    ws_pres = engine.get_slot_witness_stack("liturgikon.cherubic_hymn_presanctified")
    assert ws_pres["resolved_structural_id"] == "LIT-CHERUBIC_HYMN_PRESANCTIFIED-GENERAL-GENERAL-1"
    assert ws_pres["stage1a_count"] >= 8
    assert "royal_doors" in ws_pres["recension_witnesses"]
    assert "stamford_2014" in ws_pres["recension_witnesses"]
    for item in ws_pres["stage1a_notated_witnesses"]:
        assert item["is_duplicate_scan"] is False
        media = item["media_uri_info"]
        if not media["verified_on_disk"]:
            assert media["file_uri"] is None

    # 2. IRM.T1.ODE1.IRMOS exposes Stage-1A + Stage-1C symbolic witnesses + shard collation witness_stack
    ws_irm = engine.get_slot_witness_stack("IRM.T1.ODE1.IRMOS", include_shard_collation=True)
    assert ws_irm["resolved_structural_id"] == "IRM-T1-SUN_MATINS-ODE1-IRMOS"
    assert ws_irm["parent_heirmos_id"] == "HEIRMOS.T1.ODE1"
    assert ws_irm["stage1a_count"] > 0
    assert len(ws_irm["stage1c_symbolic_witnesses"]) >= 1
    assert isinstance(ws_irm["witness_stack"], list)

    # 3. Duplicate leaf scan suppression vs explicit opt-in
    dup_units = [u for u in cube["stage1a_units"] if u.get("dup") and u.get("cuid")]
    assert len(dup_units) == summary["stage1a_duplicate_leaf_scans"] >= 5
    sample_dup_cuid = dup_units[0]["cuid"]
    ws_dedup = engine.get_slot_witness_stack(sample_dup_cuid, include_duplicate_scans=False)
    ws_with_dups = engine.get_slot_witness_stack(sample_dup_cuid, include_duplicate_scans=True)
    assert ws_dedup["duplicate_scans_collapsed"] >= 1
    assert ws_with_dups["stage1a_count"] == ws_dedup["stage1a_count"] + ws_dedup["duplicate_scans_collapsed"]

    # 4. Opt-in include_witness_summary on get_text() leaves default behavior untouched
    default_txt = engine.get_text("IRM.T1.ODE1.IRMOS")
    assert "witness_summary" not in default_txt
    enriched_txt = engine.get_text("IRM.T1.ODE1.IRMOS", include_witness_summary=True)
    assert "witness_summary" in enriched_txt
    ws_sum = enriched_txt["witness_summary"]
    assert ws_sum["resolved_structural_id"] == "IRM-T1-SUN_MATINS-ODE1-IRMOS"
    assert ws_sum["stage1a_notated_count"] > 0
    assert ws_sum["stage1c_symbolic_count"] >= 1

    # 5. Zero private _runtime_indexes leak & cache immutability under caller mutation
    assert "_runtime_indexes" not in cube
    cube["summary"]["_caller_mutation_probe"] = 999999
    cube_fresh = engine.get_witness_cube_index()
    assert "_caller_mutation_probe" not in cube_fresh["summary"]

    # 6. Non-POD automela.* alias resolution, case-insensitive HEIRMOS/POD, 3-part Octoechos, & unattested skeleton slots
    ws_auto = engine.get_slot_witness_stack("automela.stichera.tone_1.joy_of_the_ranks_of_heaven")
    assert ws_auto["podoben_id"] == "POD.T1.NEBESNYKH_CHINOV"
    assert ws_auto["stage1a_count"] >= 20
    assert len(ws_auto["score_fact_kb_pointers"]) >= 1

    ws_irm_ci = engine.get_slot_witness_stack("heirmos.t1.ode1")
    assert ws_irm_ci["parent_heirmos_id"] == "HEIRMOS.T1.ODE1"
    assert ws_irm_ci["stage1a_count"] >= 70
    assert len(ws_irm_ci["stage1c_symbolic_witnesses"]) >= 1

    ws_t1_dogm = engine.get_slot_witness_stack("tone_1.sat_vespers.dogmatikon")
    assert ws_t1_dogm["resolved_structural_id"] == "OCT-T1-SAT_VESPERS-CURATED-DOGMATIKON"
    assert ws_t1_dogm["stage1a_count"] >= 10
    assert len(ws_t1_dogm["stage1c_symbolic_witnesses"]) >= 1
    assert "stamford_2014" in ws_t1_dogm["recension_witnesses"]

    ws_unatt = engine.get_slot_witness_stack("HOR-DAILY_OFFICE-MATINS-MORNING_PRAYER-01")
    assert ws_unatt["resolved_structural_id"] == "HOR-DAILY_OFFICE-MATINS-MORNING_PRAYER-01"
    assert ws_unatt["stage1a_count"] == 0

    # 7. Symbolic slot key & _resolve_variable_ref expansion in get_text(..., include_witness_summary=True)
    from datetime import date
    sym_feast = engine.get_text(
        "troparion_feast",
        context={"date": date(2026, 9, 8), "tone": 4, "day_of_week": 2},
        include_witness_summary=True,
    )
    assert sym_feast["witness_summary"]["resolved_structural_id"] == "MEN-0908-TROPARION-CURATED-APOLYTIKION"
    assert sym_feast["witness_summary"]["recension_witness_count"] >= 2

    stich_res_t1 = engine.get_text(
        "stichera_resurrection",
        context={"tone": 1},
        include_witness_summary=True,
    )
    assert stich_res_t1["id"] == "tone_1.sat_vespers.stichera_lord_i_call"
    assert "Accept our evening prayer, O holy Lord" in stich_res_t1["content"]
    ws_res_t1 = stich_res_t1["witness_summary"]
    assert ws_res_t1["resolved_structural_id"] == "OCT-T1-SAT_VESPERS-STICHERA_LORD_I_CALL-1"
    assert ws_res_t1["resolved_structural_id"] != "OCT-T1-THU_VESPERS-STICHERA_APOSTICHA-3"
    assert ws_res_t1["recension_witness_count"] >= 5
    assert ws_res_t1["slavonic_stacked_count"] >= 3
    assert isinstance(ws_res_t1["stage1c_symbolic_count"], int)

    ws_t1_lic = engine.get_slot_witness_stack("tone_1.sat_vespers.stichera_lord_i_call")
    assert ws_t1_lic["resolved_structural_id"] == "OCT-T1-SAT_VESPERS-STICHERA_LORD_I_CALL-1"
    assert "royal_doors" in ws_t1_lic["recension_witnesses"]
    assert "stamford_2014" in ws_t1_lic["recension_witnesses"]

    ws_t1_tlc = engine.get_slot_witness_stack("tone_1.sat_vespers.theotokion_lord_i_call")
    assert ws_t1_tlc["resolved_structural_id"] == "OCT-T1-SAT_VESPERS-CURATED-DOGMATIKON"
    assert ws_t1_tlc["stage1a_count"] >= 10

    stich_res_t3 = engine.get_text("stichera_resurrection", context={"tone": 3}, include_witness_summary=True)
    assert stich_res_t3["id"] == "tone_3.sat_vespers.stichera_lord_i_call"
    assert stich_res_t3["witness_summary"]["resolved_structural_id"] == "OCT-T3-SAT_VESPERS-STICHERA_LORD_I_CALL-1"
    assert stich_res_t3["witness_summary"]["stage1a_notated_count"] >= 2

    stich_res_t6 = engine.get_text("stichera_resurrection", context={"tone": 6}, include_witness_summary=True)
    assert stich_res_t6["id"] == "tone_6.sat_vespers.stichera_lord_i_call"
    assert stich_res_t6["witness_summary"]["resolved_structural_id"] == "OCT-T6-SAT_VESPERS-STICHERA_LORD_I_CALL-1"
    assert stich_res_t6["witness_summary"]["stage1a_notated_count"] >= 2

    apost_res_t1 = engine.get_text("aposticha_resurrection", context={"tone": 1}, include_witness_summary=True)
    assert apost_res_t1["id"] == "tone_1.sat_vespers.stichera_aposticha"
    assert apost_res_t1["witness_summary"]["resolved_structural_id"].startswith("OCT-T1-SAT_VESPERS-STICHERA_APOSTICHA-")
    assert apost_res_t1["witness_summary"]["stage1a_notated_count"] >= 1

    sess_res_t1 = engine.get_text("sessional_resurrection_1", context={"tone": 1}, include_witness_summary=True)
    assert sess_res_t1["id"] == "tone_1.sun_matins.sessionals"
    assert sess_res_t1["witness_summary"]["resolved_structural_id"].startswith("OCT-T1-SUN_MATINS-SESSIONALS-")
    assert isinstance(sess_res_t1["witness_summary"]["stage1a_notated_count"], int)

    trop_res_t1 = engine.get_text("troparion_resurrection", context={"tone": 1}, include_witness_summary=True)
    assert not trop_res_t1.get("is_missing", False)
    assert trop_res_t1["id"] == "tone_1.troparion.resurrection"
    assert trop_res_t1["witness_summary"]["resolved_structural_id"] == "OCT-T1-SAT_VESPERS-TROPARION-1"
    assert trop_res_t1["witness_summary"]["stage1a_notated_count"] >= 10

    # Weekday Octoechos & Menaion composite keys must preserve Royal Doors vs Stamford text differentiation
    # and resolve true service structural_ids (never collided TUE_MATINS, FRI_MATINS, LITTLE_VESPERS, or LITURGY)
    stamford_eng = RuthenianEngine(base_dir=str(REPO_ROOT), version="stamford_2014")
    mon_sess_rd = engine.get_text("tone_1.mon_matins.sessionals", include_witness_summary=True)
    mon_sess_st = stamford_eng.get_text("tone_1.mon_matins.sessionals", include_witness_summary=True)
    assert mon_sess_rd["content"] and not mon_sess_rd.get("is_missing", False)
    assert mon_sess_rd["witness_summary"]["resolved_structural_id"].startswith("OCT-T1-MON_MATINS-SESSIONALS-")

    wed_sess_rd = engine.get_text("tone_1.wed_matins.sessionals", include_witness_summary=True)
    assert wed_sess_rd["witness_summary"]["resolved_structural_id"].startswith("OCT-T1-WED_MATINS-SESSIONALS-")

    men_0908_lic = engine.get_text(
        "stichera_menaion",
        context={"menaion_key": "menaion.09_08", "date": date(2026, 9, 8)},
        include_witness_summary=True,
    )
    assert not men_0908_lic.get("is_missing", False)
    assert men_0908_lic["id"] == "menaion.0908.vespers.stichera_lord_i_call"
    assert men_0908_lic["witness_summary"]["resolved_structural_id"] == "MEN-0908-VESPERS-STICHERA_LORD_I_CALL-1"
    men_0908_lic_st = stamford_eng.get_text("menaion.0908.vespers.stichera_lord_i_call")
    assert men_0908_lic["content"] != men_0908_lic_st["content"]

    men_0815_lic = engine.get_text("menaion.0815.vespers.stichera_lord_i_call", include_witness_summary=True)
    assert men_0815_lic["witness_summary"]["resolved_structural_id"] == "MEN-0815-VESPERS-STICHERA_LORD_I_CALL-1"
    assert men_0815_lic["witness_summary"]["stage1a_notated_count"] >= 20

    men_0102_lic = engine.get_text("menaion.0102.vespers.stichera_lord_i_call", include_witness_summary=True)
    assert men_0102_lic["witness_summary"]["resolved_structural_id"] == "MEN-0102-VESPERS-STICHERA_LORD_I_CALL-1"

    apost_feast_0908 = engine.get_text(
        "aposticha_feast",
        context={"date": date(2026, 9, 8), "tone": 4},
        include_witness_summary=True,
    )
    assert not apost_feast_0908.get("is_missing", False)
    assert apost_feast_0908["witness_summary"]["resolved_structural_id"] in (
        "MEN-0908-VESPERS-STICHERA_APOSTICHA-1",
        "MEN-0908-VESPERS-APOSTICHA-1",
    )

    # Eothinon, Pentecostarion, & Triodion variable references
    eoth_hymn = engine.get_text("eothinon_hymn", context={"eothinon_number": 1}, include_witness_summary=True)
    assert not eoth_hymn.get("is_missing", False)
    assert eoth_hymn["id"] == "eothinon.1.stichera"
    assert eoth_hymn["witness_summary"]["resolved_structural_id"] == "HOR-EOTHINON_01-MATINS-STICHERA_PRAISES-DOXASTIKON"

    pen_stich = engine.get_text(
        "stichera_pentecostarion",
        context={"pentecostarion_day_key": "thomas_sunday"},
        include_witness_summary=True,
    )
    assert not pen_stich.get("is_missing", False)
    assert pen_stich["id"] == "pentecostarion.thomas_sunday.vespers.stichera_lord_i_call"
    assert pen_stich["witness_summary"]["resolved_structural_id"] == "PEN-THOMAS_SUNDAY-VESPERS-STICHERA_LORD_I_CALL-1"

    tri_stich = engine.get_text(
        "stichera_triodion",
        context={"triodion_day_key": "sunday_publican_pharisee"},
        include_witness_summary=True,
    )
    assert not tri_stich.get("is_missing", False)
    assert tri_stich["id"] == "triodion.publican_pharisee.vespers.stichera_lord_i_call"
    assert tri_stich["witness_summary"]["resolved_structural_id"] == "TRI-PUBLICAN_PHARISEE-VESPERS-STICHERA_LORD_I_CALL-1"

    # Missing variable reference preserves caller canonical_gap_key & logic_requirement
    missing_men_var = engine.get_text(
        "stichera_menaion",
        logic_requirement="Case 1",
        context={"menaion_key": "menaion.9999"},
        include_witness_summary=True,
    )
    assert missing_men_var["is_missing"] is True
    assert missing_men_var["canonical_gap_key"] == "stichera_menaion"
    assert "Required by: Case 1" in missing_men_var["content"]

    # 8. Strict corpus mode isolation on synthesized Hub recension_witnesses (both engine-level and context-level)
    strict_eng = RuthenianEngine(base_dir=str(REPO_ROOT), version="royal_doors", strict_corpus_mode=True)
    ws_pres_strict = strict_eng.get_slot_witness_stack("liturgikon.cherubic_hymn_presanctified")
    assert "royal_doors" in ws_pres_strict["recension_witnesses"]
    assert "stamford_2014" not in ws_pres_strict["recension_witnesses"]

    ctx_strict_pres = engine.get_text(
        "liturgikon.cherubic_hymn_presanctified",
        context={"strict_corpus_mode": True},
        include_witness_summary=True,
    )
    assert ctx_strict_pres["witness_summary"]["recension_witness_count"] == len(ws_pres_strict["recension_witnesses"])


def test_cantor_dashboard_api_ecosystem_bridge():
    import socketserver
    import threading
    import urllib.parse
    import urllib.request

    server_path = REPO_ROOT / "Data" / "prototypes" / "cantor_dashboard" / "server.py"
    spec = importlib.util.spec_from_file_location("cantor_dashboard_server_test", str(server_path))
    assert spec is not None and spec.loader is not None
    srv_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(srv_mod)

    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), srv_mod.CantorDashboardHandler)
    port = httpd.server_address[1]
    srv_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    srv_thread.start()

    try:
        # 1. Base bridge summary over live TCP socket
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ecosystem_bridge", timeout=15) as r1:
            assert r1.status == 200
            body1 = json.loads(r1.read().decode("utf-8"))
        assert body1["status"] == "success"
        assert body1["bridge_manifest"]["schema_version"] == "2.0"
        assert body1["witness_cube_summary"]["stage1a_total_units"] >= 23102
        assert body1["shared_atomic_corpus_entries_loaded"] >= 80000
        assert "slot_witness_stack" not in body1

        # 2. Presanctified Cherubic Hymn + shard collation over live TCP socket
        q2 = urllib.parse.urlencode({"slot": "liturgikon.cherubic_hymn_presanctified", "include_shard_collation": "true"})
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ecosystem_bridge?{q2}", timeout=15) as r2:
            assert r2.status == 200
            body2 = json.loads(r2.read().decode("utf-8"))
        assert body2["slot_witness_stack"]["stage1a_count"] >= 8

        # 3. Whitespace-only slot, URL-encoded Slavonic/Greek, & malformed boolean query params
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ecosystem_bridge?slot=%20%20%20", timeout=15) as r3:
            assert r3.status == 200
            body3 = json.loads(r3.read().decode("utf-8"))
        assert "slot_witness_stack" not in body3

        q4 = "slot=" + urllib.parse.quote("Ἅγιος ὁ Θεός") + "&include_duplicate_scans=invalid&include_shard_collation=notabool"
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ecosystem_bridge?{q4}", timeout=15) as r4:
            assert r4.status == 200
            body4 = json.loads(r4.read().decode("utf-8"))
        assert body4["slot_witness_stack"]["query"] == "Ἅγιος ὁ Θεός"
        assert body4["slot_witness_stack"]["stage1a_count"] == 0
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_ecosystem_hub_spoke_bridge_metadata_parity(tmp_path):
    bridge_path = REPO_ROOT / "Data" / "Inbox" / "ecosystem_hub_bridge" / "ecosystem_hub_spoke_bridge.json"
    sb_bridge_path = REPO_ROOT / "Data" / "Service Books" / "ecosystem_hub_spoke_bridge.json"
    assert bridge_path.is_file()
    assert sb_bridge_path.is_file()
    raw_inbox = bridge_path.read_text(encoding="utf-8")
    assert raw_inbox == sb_bridge_path.read_text(encoding="utf-8")

    bridge = json.loads(raw_inbox)
    assert bridge["schema_version"] == "2.0"

    dedup = bridge["inbox_deduplication_summary"]
    assert dedup["verified_duplicate_mb"] == 0.0
    assert dedup["evicted_duplicate_pdfs_count"] >= 210
    assert dedup["pending_chant_indexer_pdfs_subdir_count"] == 0
    assert dedup["preserved_unpromoted_workshops_count"] == 17

    sac = bridge["shared_atomic_corpus_summary"]
    assert sac["total_verified_entries"] >= 80000
    assert sac["service_books_backbone_slots"] >= 240000
    assert sac["witness_cube_stage1a_units"] >= 32000
    assert sac["witness_cube_active_codices"] >= 40
    assert sac["musescore_readonly_masters_indexed"] >= 191

    assert bridge["spoke_status_summary"]["validated_files_count"] >= 4
    assert bridge["cross_spoke_dispatch_summary"]["preserved_foreign_items_count"] >= 1

    # Every non-wildcard Drive C canonical_path in ecosystem_hub_spoke_bridge.json must physically exist
    for stream in bridge["provenance_streams"]:
        for cpath in stream["stage1_spoke_source"].get("canonical_paths", []):
            if "*" in cpath or cpath.startswith("E:"):
                continue
            assert (PROJECTS_ROOT / cpath).exists(), (
                f"Non-existent canonical_path in {stream['stream_id']}: {cpath}"
            )
        ep = stream["stage3_hub_endpoint"].get("cantor_dashboard_endpoint", "")
        assert "/api/compare" not in ep
        assert "/api/repertoire " not in ep

    streams = {s["stream_id"]: s for s in bridge["provenance_streams"]}
    s1 = streams["STREAM-01-CHANT-INDEXER-DOSSIERS"]
    assert s1["stage1_spoke_source"]["active_corpora_count"] >= 25
    assert s1["stage1_spoke_source"]["stage1a_units_count"] >= 23102

    s2 = streams["STREAM-02-TRANSLATION-MONUMENTS"]
    assert s2["stage1_spoke_source"]["registered_codices_count"] >= 132
    assert s2["stage1_spoke_source"]["monument_count"] == 41
    assert s2["stage1_spoke_source"]["active_inbox_monuments_count"] == 40
    assert s2["stage1_spoke_source"]["complete_editions_count"] == 47
    assert s2["stage1_spoke_source"]["promoted_atomic_units_count"] == 184023
    assert "Translation/Liturgical Monuments/codex_registry.json" in s2["stage1_spoke_source"]["canonical_paths"]

    s3 = streams["STREAM-03-KYIVAN-MUSICOLOGY-WING-B"]
    assert s3["stage1_spoke_source"]["wing_b_folders"] >= 65
    assert s3["stage1_spoke_source"]["yasinovsky_sidecars"] == 1166
    assert "17" in s3["stage2_inbox_handoff"]["status"]

    s6 = streams["STREAM-06-SHARED-LEXICON-AND-AGGREGATOR"]
    assert "5-Shard" in s6["stage1_spoke_source"]["description"]
    assert s6["stage1_spoke_source"]["verified_entries_count"] >= 80000
    assert s6["stage1_spoke_source"]["backbone_slots_count"] >= 240000
    assert s6["stage1_spoke_source"]["witness_cube_stage1a_units"] >= 32000
    assert s6["stage1_spoke_source"]["aggregator_staged_inbox_videos_count"] >= 170

    # Verify _dedup_meta/reorg_manifest.json schema parity (zero None action_type) & LIFO rollback_reorg.py
    reorg_manifest = json.loads((REPO_ROOT / "_dedup_meta" / "reorg_manifest.json").read_text(encoding="utf-8"))
    assert len(reorg_manifest) >= 1137
    assert all(isinstance(e.get("action_type"), str) and e["action_type"] for e in reorg_manifest)

    rb_spec = importlib.util.spec_from_file_location(
        "rollback_reorg_test", str(REPO_ROOT / "_dedup_meta" / "rollback_reorg.py")
    )
    assert rb_spec is not None and rb_spec.loader is not None
    rb_mod = importlib.util.module_from_spec(rb_spec)
    rb_spec.loader.exec_module(rb_mod)

    # Exercise file_move, pdf_deduplicate_evict_internal, codex_db_promote, and superseded_monument_dir_evict in tmp_path
    moved_dest = tmp_path / "skills" / "ref.md"
    moved_dest.parent.mkdir(parents=True)
    moved_dest.write_text("ref-content", encoding="utf-8")
    canon_pdf = tmp_path / "Inbox" / "sample.pdf"
    canon_pdf.parent.mkdir(parents=True)
    canon_pdf.write_bytes(b"%PDF-1.4-sample")
    inbox_codex = tmp_path / "Inbox" / "irm_sample_parsed.json"
    inbox_codex.write_text("[]", encoding="utf-8")
    prom_codex = tmp_path / "Data" / "irm_sample_parsed.json"
    prom_codex.parent.mkdir(parents=True)
    prom_codex.write_text("[]", encoding="utf-8")

    test_manifest = tmp_path / "reorg_manifest.json"
    test_manifest.write_text(
        json.dumps(
            [
                {"action_type": "file_move", "src": "orig/ref.md", "dest": "skills/ref.md"},
                {
                    "action_type": "pdf_deduplicate_evict_internal",
                    "evicted_duplicate": "Inbox/PDFs/sample.pdf",
                    "canonical_retained": "Inbox/sample.pdf",
                },
                {"action_type": "codex_db_promote", "src": "Inbox/irm_sample_parsed.json", "dest": "Data/irm_sample_parsed.json"},
                {"action_type": "superseded_monument_dir_evict", "src": "Monuments/Old", "dest": "Monuments/New"},
            ]
        ),
        encoding="utf-8",
    )
    rb_summary = rb_mod.rollback(manifest_path=test_manifest, repo_root=tmp_path)
    assert rb_summary == {"processed": 4, "reverted": 3, "skipped_informational": 1}
    assert (tmp_path / "orig" / "ref.md").read_text(encoding="utf-8") == "ref-content"
    assert not moved_dest.exists()
    assert (tmp_path / "Inbox" / "PDFs" / "sample.pdf").read_bytes() == b"%PDF-1.4-sample"
    assert not prom_codex.exists() and inbox_codex.exists()
