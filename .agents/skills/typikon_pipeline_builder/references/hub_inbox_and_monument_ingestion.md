# Stage-4 Hub Inbox, Monument, & Shard-06 Ingestion Playbook

This playbook documents the 7 Stage-4 Hub ingestion and synchronization workflows routed behind `scripts/run_typikon_pipeline.py`, plus provenance sanitization (`scripts/sanitize_spoke_provenance.py`).

## 1. `Data/Inbox/` & Monument Ingestion Workflows

1. **`inbox-ingest` (`scripts/run_inbox_ingestion.py`)**
   - Executes `Data/Inbox/` Tracks 1–3 ingestion across `Translation`, `Chant Indexer`, and `Kyivan Musicology` handoff payloads after read-only validation via `audit_inbox_handoffs.py`.
   - Always preview with `--dry-run` before mutating promoted `Data/Service Books/` targets.

2. **`ingest-monuments` (`scripts/ingest_monument_corpora.py`)**
   - Ingests and promotes liturgical monument corpora into `Data/Service Books/Monuments/` and `Data/Service Books/Typikon/Monuments/`, updating `Data/Service Books/monument_registry.json` and `json_db/02l_monument_ceremonial_index.json`.

3. **`sweep-wave1` (`scripts/sweep_wave1_inbox_and_shard06.py`)**
   - Sweeps Wave-1 `Data/Inbox/` corpora and synchronizes Stage-1A/Stage-1C witness pointers with `Projects/Shared_Lexicon/atomic_corpus/06_witness_coordinate_cube_index.json`.

## 2. Codex Spine, Shard-06, & Master Key Synchronization

4. **`sync-codex-spine` (`scripts/sync_50_codex_spine.py`)**
   - Synchronizes the 50-codex spine across `Data/(irm|apo|lit|osm)_*_parsed.json` and `Data/Service Books/Codex_Dossiers/evidence_manifest_*.json`, enforcing `100%` SHA-256 parity with `Data/Inbox/pipeline_events/chant_*.ready.json`.

5. **`register-primitives` (`scripts/register_hub_atomic_primitives.py`)**
   - Merge-safely registers Hub atomic liturgical primitives into the Shared Atomic Corpus (`01..05_*.json`) and `00_service_books_backbone.json` without hijacking `Royal Doors` keys.

6. **`register-katavasia` (`scripts/register_seasonal_katavasia_odes.py`)**
   - Registers seasonal katavasia odes and Sunday heirmoi into Shard-06 / `json_db/` structures with canonical `2010_lviv_typikon` provenance.

7. **`sync-master-keys` (`scripts/sync_master_key_registry.py`)**
   - Synchronizes `Data/Canonical_English_Lexicon.json`, `Data/Master_Incipits.json`, and master key registries across Primary/Backup recensions.

## 3. Provenance Sanitization Utility

- **`scripts/sanitize_spoke_provenance.py`**: Standalone provenance sanitizer used to strip tainted or deprecated stage-1A shadow references from spoke handoff payloads before Hub promotion.

## 4. Post-Ingestion Verification
After any Hub ingestion run:
1. Run `.venv\Scripts\python.exe scripts/run_typikon_audit.py audit-inbox`
2. Run `.venv\Scripts\python.exe "../scripts/verify_ecosystem_integrity.py" --spoke "Typikon Coded"`
3. Run `.venv\Scripts\python.exe -m pytest tests/infra/test_atomic_corpus_integration.py tests/infra/test_monument_atomic_corpus_and_ceremonial_index.py -q --tb=short`
