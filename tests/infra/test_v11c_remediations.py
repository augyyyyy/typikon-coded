# -*- coding: utf-8 -*-
"""Campaign v11C Regression Suite for Typikon Coded Hub Remediations."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from engine.genome_bridge import (
    ALL_VALID_DOT_BOOKS,
    is_process_epoch_tainted,
    normalize_slavonic_stem,
    verify_packet_untainted,
)
from ruthenian_engine import RuthenianEngine
from scripts.run_inbox_ingestion import normalize_ugcc_terms

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_v11c_governance_and_genome_adoption():
    ep = json.loads((REPO_ROOT / "_brain" / "EPOCH_PIN.json").read_text(encoding="utf-8"))
    assert ep.get("subagent_dispatch_model") == "inherit"

    hooks = json.loads((REPO_ROOT / ".agents" / "hooks.json").read_text(encoding="utf-8"))["typikon-coded-governance"]
    for ev in ("SessionStart", "PreInvocation", "PreToolUse", "Stop"):
        assert len(hooks[ev]) == 1

    oversized = [p.name for p in (REPO_ROOT / ".agents" / "skills").glob("*/SKILL.md") if p.stat().st_size > 4000]
    assert not oversized

    assert normalize_ugcc_terms("Heirmos of Ode 1") == "Irmos of Ode 1"
    assert normalize_ugcc_terms("Irmos of Ode 1") == "Irmos of Ode 1"
    assert len(ALL_VALID_DOT_BOOKS) == 16
    assert is_process_epoch_tainted("pre-sme03-rr-3epoch-flash-carbon-high") is True
    assert bool(normalize_slavonic_stem("Твоѧ побѣдительнаѧ десница"))
    assert callable(verify_packet_untainted)
    assert not list((REPO_ROOT / "Data").rglob("*.pdf"))


def test_v11c_engine_recension_dot_roundtrip_and_collisions():
    eng = RuthenianEngine(base_dir=str(REPO_ROOT))
    assert eng.version_id == "royal_doors"

    # 5-segment dot round-trip & humanization & composite scripture formatting
    bi = eng.resolve_slot_alias_bidirectional("men.0101.matins.sessional.1")
    assert bi["resolved"] is True
    assert eng._classify_key_domain("hor.daily_office.matins.morning_prayer.01") == "ordinaries"
    human = eng.canonical_humanize_key("hor.daily_office.matins.morning_prayer.01")
    assert human != "01" and "Horologion" in human
    lec = eng._resolve_cantorial_directive("proverbs_10_7_3_13_16")
    assert "(10:7; 3:13–16)" in lec["title"]

    # Afterfeast + POL Sunday 2026-01-11 preserves Resurrection + Feast + Saint
    ctx_jan11 = eng.get_liturgical_context(date(2026, 1, 11))
    rub_jan11 = eng.resolve_rubrics(ctx_jan11)
    dist_jan11 = rub_jan11["variables"]["vespers_stichera_distribution"]["distribution"]
    assert any(d.get("type") == "feast" for d in dist_jan11)
    assert any(d.get("source") == "octoechos" for d in dist_jan11)

    # Post-Early-Apodosis 2026-02-09 suppresses phantom second Apodosis
    ctx_feb09 = eng.get_liturgical_context(date(2026, 2, 9))
    assert not ctx_feb09.get("is_apodosis")
    assert "apodosis" not in (ctx_feb09.get("dolnytsky_title") or "").lower()

    # Clean Monday 2031-02-24 suppresses Presanctified & Polyeleos
    ctx_feb24 = eng.get_liturgical_context(date(2031, 2, 24))
    rub_feb24 = eng.resolve_rubrics(ctx_feb24)
    assert rub_feb24["overrides"].get("liturgy_type") != "liturgy_presanctified"
    assert rub_feb24["overrides"].get("has_polyeleos") is False

    # Bright Monday 2038-04-26 hydrates St. George & preserves Paschal Aposticha
    ctx_apr26 = eng.get_liturgical_context(date(2038, 4, 26))
    rub_apr26 = eng.resolve_rubrics(ctx_apr26)
    assert any("George" in s.get("name", "") for s in ctx_apr26.get("saints", []))
    ap_apr26 = eng.resolve_aposticha(ctx_apr26, rub_apr26)
    assert any(c.get("source") == "pentecostarion" for c in ap_apr26.get("components", []))
