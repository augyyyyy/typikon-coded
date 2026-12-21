# -*- coding: utf-8 -*-
"""
Regression tests for post-Wave-3 Data/Inbox/ copy-promotion parity and drift gates:
1. scripts/sync_50_codex_spine.py idempotence across codices, manifests, WO repertoires, and bilingual dossiers.
2. scripts/run_inbox_ingestion.py Track 3 non-destructive copy-promotion (never deletes Data/Inbox/ mirrors).
3. scripts/audit_inbox_handoffs.py hard drift violations on stale/missing WO, parsed codex, bilingual dossier, or spoke_status metrics.
"""

from __future__ import annotations

import json
from pathlib import Path

from scripts import audit_inbox_handoffs as audit_mod
from scripts import run_inbox_ingestion as ingest_mod
from scripts import sync_50_codex_spine as sync_mod


def test_sync_50_codex_spine_idempotence(tmp_path: Path, monkeypatch) -> None:
    data_dir = tmp_path / "Data"
    inbox_dir = data_dir / "Inbox"
    repertoires_dir = data_dir / "databases" / "repertoires"
    dossiers_dir = data_dir / "Service Books" / "Codex_Dossiers"
    reorg_path = tmp_path / "_dedup_meta" / "reorg_manifest.json"

    inbox_dir.mkdir(parents=True)
    reorg_path.parent.mkdir(parents=True)
    reorg_path.write_text("[]\n", encoding="utf-8")

    # Seed sample Inbox payloads
    parsed_src = inbox_dir / "irm_1590s_lviv_mv50_parsed.json"
    parsed_src.write_text(
        json.dumps([{"id": "u1", "title": "Sample Irmos"}], indent=2) + "\n",
        encoding="utf-8",
    )
    ev_src = inbox_dir / "evidence_manifest_irm_1590s_lviv_mv50.json"
    ev_src.write_text(json.dumps({"codex": "irm_1590s_lviv_mv50"}, indent=2) + "\n", encoding="utf-8")
    wo_src = inbox_dir / "WO_01_Pascha_Deduplicated_Repertoire.json"
    wo_src.write_text(json.dumps({"cycle": "Pascha", "chants": []}, indent=2) + "\n", encoding="utf-8")
    eng_src = inbox_dir / "irm_1590s_lviv_mv50_Scholarly_Study_and_Dossier_ENG.md"
    eng_src.write_text("# English Dossier\n", encoding="utf-8")
    ukr_src = inbox_dir / "irm_1590s_lviv_mv50_Scholarly_Study_and_Dossier_UKR.md"
    ukr_src.write_text("# Ukrainian Dossier\n", encoding="utf-8")

    monkeypatch.setattr(sync_mod, "DATA_DIR", data_dir)
    monkeypatch.setattr(sync_mod, "INBOX_DIR", inbox_dir)
    monkeypatch.setattr(sync_mod, "REPERTOIRES_DIR", repertoires_dir)
    monkeypatch.setattr(sync_mod, "CODEX_DOSSIERS_DIR", dossiers_dir)
    monkeypatch.setattr(sync_mod, "REORG_MANIFEST_PATH", reorg_path)

    # First run: promotes everything and logs reorg entries while keeping Inbox files intact
    p1 = sync_mod.promote_codices_and_manifests()
    r1 = sync_mod.promote_seasonal_repertoires()
    d1 = sync_mod.promote_bilingual_codex_dossiers()

    assert p1 == {"parsed_promoted": 1, "manifests_promoted": 1, "reorg_entries_added": 2}
    assert r1 == {"repertoires_promoted": 1, "repertoires_total": 1, "reorg_entries_added": 1}
    assert d1 == {"bilingual_dossiers_promoted": 2, "bilingual_dossiers_total": 2, "reorg_entries_added": 2}

    for src in (parsed_src, ev_src, wo_src, eng_src, ukr_src):
        assert src.is_file()
    assert (data_dir / parsed_src.name).is_file()
    assert (dossiers_dir / ev_src.name).is_file()
    assert (repertoires_dir / wo_src.name).read_bytes() == wo_src.read_bytes()
    assert (dossiers_dir / eng_src.name).read_bytes() == eng_src.read_bytes()
    assert (dossiers_dir / ukr_src.name).read_bytes() == ukr_src.read_bytes()

    # Second run: strictly idempotent (0 promoted, 0 reorg entries added)
    p2 = sync_mod.promote_codices_and_manifests()
    r2 = sync_mod.promote_seasonal_repertoires()
    d2 = sync_mod.promote_bilingual_codex_dossiers()

    assert p2 == {"parsed_promoted": 0, "manifests_promoted": 0, "reorg_entries_added": 0}
    assert r2 == {"repertoires_promoted": 0, "repertoires_total": 1, "reorg_entries_added": 0}
    assert d2 == {"bilingual_dossiers_promoted": 0, "bilingual_dossiers_total": 2, "reorg_entries_added": 0}


def test_run_inbox_ingestion_track3_non_destructive(tmp_path: Path, monkeypatch) -> None:
    data_dir = tmp_path / "Data"
    inbox_dir = data_dir / "Inbox"
    databases_dir = data_dir / "databases"
    repertoires_dir = databases_dir / "repertoires"
    dossiers_dir = data_dir / "Service Books" / "Codex_Dossiers"
    inbox_dir.mkdir(parents=True)

    wo_src = inbox_dir / "WO_01_Pascha_Deduplicated_Repertoire.json"
    wo_bytes = (json.dumps({"cycle": "Pascha"}, indent=2) + "\n").encode("utf-8")
    wo_src.write_bytes(wo_bytes)

    parsed_src = inbox_dir / "irm_1598_suprasl_parsed.json"
    parsed_bytes = (json.dumps([{"liturgical_title": "Sample"}], indent=2) + "\n").encode("utf-8")
    parsed_src.write_bytes(parsed_bytes)

    eng_src = inbox_dir / "irm_1598_suprasl_Scholarly_Study_and_Dossier_ENG.md"
    eng_bytes = b"# Suprasl ENG\n"
    eng_src.write_bytes(eng_bytes)

    ukr_src = inbox_dir / "irm_1598_suprasl_Scholarly_Study_and_Dossier_UKR.md"
    ukr_bytes = b"# Suprasl UKR\n"
    ukr_src.write_bytes(ukr_bytes)

    monkeypatch.setattr(ingest_mod, "DATA_DIR", data_dir)
    monkeypatch.setattr(ingest_mod, "INBOX_DIR", inbox_dir)
    monkeypatch.setattr(ingest_mod, "DATABASES_DIR", databases_dir)
    monkeypatch.setattr(ingest_mod, "REPERTOIRES_DIR", repertoires_dir)
    monkeypatch.setattr(ingest_mod, "CODEX_DOSSIERS_DIR", dossiers_dir)
    monkeypatch.setattr(ingest_mod, "HUB_SLOT_ALIAS_INDEX_PATH", tmp_path / "nonexistent_alias.json")

    ledger: list[dict] = []
    stats = ingest_mod.run_track3_musicology_and_dossiers(ledger)

    assert stats["repertoires"] == 1
    assert stats["parsed_codices"] == 1
    assert stats["codex_dossiers"] == 2

    # Inbox mirrors remain byte-identically intact
    assert wo_src.is_file() and wo_src.read_bytes() == wo_bytes
    assert parsed_src.is_file() and parsed_src.read_bytes() == parsed_bytes
    assert eng_src.is_file() and eng_src.read_bytes() == eng_bytes
    assert ukr_src.is_file() and ukr_src.read_bytes() == ukr_bytes

    # Destinations created and non-dossier JSONs were NOT dumped into Codex_Dossiers/
    assert (repertoires_dir / wo_src.name).read_bytes() == wo_bytes
    assert (data_dir / parsed_src.name).is_file()
    assert (dossiers_dir / eng_src.name).read_bytes() == eng_bytes
    assert (dossiers_dir / ukr_src.name).read_bytes() == ukr_bytes
    assert not (dossiers_dir / wo_src.name).exists()
    assert not (dossiers_dir / parsed_src.name).exists()


def test_audit_inbox_handoffs_fails_on_promotion_and_metric_drift(tmp_path: Path, monkeypatch) -> None:
    data_dir = tmp_path / "Data"
    inbox_dir = data_dir / "Inbox"
    repertoires_dir = data_dir / "databases" / "repertoires"
    dossiers_dir = data_dir / "Service Books" / "Codex_Dossiers"
    spoke_status_dir = inbox_dir / "spoke_status"
    paratext_dir = inbox_dir / "chant_paratext"

    for d in (inbox_dir, repertoires_dir, dossiers_dir, spoke_status_dir, paratext_dir):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Seed synced fixture
    wo_src = inbox_dir / "WO_01_Pascha_Deduplicated_Repertoire.json"
    wo_src.write_text('{"cycle": "Pascha"}\n', encoding="utf-8")
    (repertoires_dir / wo_src.name).write_bytes(wo_src.read_bytes())

    parsed_src = inbox_dir / "irm_1598_suprasl_parsed.json"
    raw_parsed = [{"id": "u1", "title": "Irmos"}]
    parsed_src.write_text(json.dumps(raw_parsed, indent=2) + "\n", encoding="utf-8")
    sanitized = sync_mod._sanitize_parsed_payload(json.loads(parsed_src.read_text(encoding="utf-8")), parsed_src.name)
    (data_dir / parsed_src.name).write_bytes((json.dumps(sanitized, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))

    eng_src = inbox_dir / "irm_1598_suprasl_Scholarly_Study_and_Dossier_ENG.md"
    eng_src.write_text("# ENG\n", encoding="utf-8")
    (dossiers_dir / eng_src.name).write_bytes(eng_src.read_bytes())

    (inbox_dir / "irm_1598_suprasl_atomic_chant_corpus.json").write_text("{}\n", encoding="utf-8")
    (paratext_dir / "irm_1598_suprasl_epigraphic.json").write_text("{}\n", encoding="utf-8")

    st_path = spoke_status_dir / "typikon_coded.json"
    st_payload = {
        "metrics": {
            "promoted_irm_parsed_codices": 1,
            "inbox_stage1a_corpora_verified": 1,
            "tryzub_paratext_sidecars_verified": 1,
            "promoted_repertoires_count": 1,
            "promoted_bilingual_dossiers_count": 1,
        }
    }
    st_path.write_text(json.dumps(st_payload, indent=2) + "\n", encoding="utf-8")

    monkeypatch.setattr(audit_mod, "INBOX_DIR", inbox_dir)
    monkeypatch.setattr(audit_mod, "DATA_DIR", data_dir)
    monkeypatch.setattr(audit_mod, "REPERTOIRES_DIR", repertoires_dir)
    monkeypatch.setattr(audit_mod, "CODEX_DOSSIERS_DIR", dossiers_dir)

    root_jsons = sorted(inbox_dir.glob("*.json"))
    assert audit_mod._audit_canonical_promotion_parity(inbox_dir, root_jsons, [], {}) == {}

    # 2. Inject WO repertoire drift
    (repertoires_dir / wo_src.name).write_text('{"cycle": "STALE"}\n', encoding="utf-8")
    v_wo = audit_mod._audit_canonical_promotion_parity(inbox_dir, root_jsons, [], {})
    assert "repertoire_promotion_parity" in v_wo
    (repertoires_dir / wo_src.name).write_bytes(wo_src.read_bytes())

    # 3. Inject parsed codex drift
    (data_dir / parsed_src.name).write_text('[{"id": "STALE"}]\n', encoding="utf-8")
    v_parsed = audit_mod._audit_canonical_promotion_parity(inbox_dir, root_jsons, [], {})
    assert "chant_parsed_promotion_parity" in v_parsed
    (data_dir / parsed_src.name).write_bytes((json.dumps(sanitized, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))

    # 4. Inject bilingual dossier drift
    (dossiers_dir / eng_src.name).write_text("# STALE\n", encoding="utf-8")
    v_dos = audit_mod._audit_canonical_promotion_parity(inbox_dir, root_jsons, [], {})
    assert "bilingual_dossier_promotion_parity" in v_dos
    (dossiers_dir / eng_src.name).write_bytes(eng_src.read_bytes())

    # 5. Inject spoke_status metric drift
    st_payload["metrics"]["promoted_repertoires_count"] = 999
    st_path.write_text(json.dumps(st_payload, indent=2) + "\n", encoding="utf-8")
    v_met = audit_mod._audit_canonical_promotion_parity(inbox_dir, root_jsons, [], {})
    assert "typikon_spoke_status_metric_parity" in v_met
