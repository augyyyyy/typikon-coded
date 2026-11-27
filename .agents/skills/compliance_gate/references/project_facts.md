# Project Facts & Base Metrics

> **Live Situational State**: See [`.agents/STATE.md`](file:///c:/Users/augus/Documents/Google%20Antigravity/Projects/Typikon%20Coded/.agents/STATE.md), [`CHRONICLE.md`](file:///c:/Users/augus/Documents/Google%20Antigravity/Projects/Typikon%20Coded/CHRONICLE.md), and [`reports/audits/FORENSIC_AUDIT_REPORT.md`](file:///c:/Users/augus/Documents/Google%20Antigravity/Projects/Typikon%20Coded/reports/audits/FORENSIC_AUDIT_REPORT.md) (Updated 2026-11-24 after Wave-1 40-Corpus Shard 06 Ingest, 120 Tryzub Sidecars, 40/40 Codex Promotion, & Data/Inbox/PDFs/ Sweep).

## 1. Verified Metrics (As of 2026-11-24)
* **Total Engine Modules**: 22 modules in `engine/` composition (core Stage 4 liturgical resolver & witness-cube read-through).
* **Total Digest Modules**: 13 modules in `digest/` composition.
* **Test Suite Status**: 100% pass rate across all non-UI `pytest` suites. Always invoke `.venv\Scripts\python.exe -m pytest --ignore=tests/test_ui_readability.py` (never `.venv\Scripts\pytest.exe`, whose shebang predates the `Projects\` relocation).
* **Computational Limit & Forensic Matrix Status**:
  - **2026 365-Day Consecutive Multi-Audit**: 365/365 days passing (`3,285` services, `0` errors).
  - **35-Paschal-Key Common + Leap Universe**: All 35 Common + 35 Leap Paschal keys across Gregorian and Julian Paschalions (`140` year sweeps = `51,170` days) passing with `0` violations.
  - **Temple Patronal Collision Matrix**: All 34 Dolnytsky Part V cases x 4 Patronal Archetypes (`136` scenarios) passing with `0` violations.
  - **Forensic Cohort Matrix**: All 26 Canonical Liturgical Formats (`01`-`26`) and all 18 Movable Sub-Cohorts verified (`0` remaining).
* **JSON Schema Validation**: 53 active database files passing with 0 errors against strict schemas in `schemas/` (`text_asset.schema.json`, `triodion_nested_asset.schema.json`, `service_structure.schema.json`, `seasonal_repertoire.schema.json`), enforced in `pytest` via `tests/validate_schemas.py::test_all_json_schemas_valid`.
* **Resolvers & Formatters Status**: 233 `resolve_` methods defined in `engine/`, 88 unique resolvers referenced by the 16 `01*_struct_*.json` files in `json_db/`, 155 specific `_format_resolve_` methods in `digest/` (0 `TODO`/`FIXME` markers across `engine/` and `digest/`).
* **Zero-Cache Live-Engine Mode**: `json_db/almanac/` operates in Zero-Cache Live-Engine mode (any date `1583-9998` resolved live at ~70 days/sec; on-demand cache export available via `scripts/generate_annual_almanac.py`).

## 2. Hub-and-Spoke Ecosystem & 6-Tier Layout
* **The Hub (Typikon Coded)**: Stage 4 Central Liturgical Logic Engine (Wing 1), Service Structures (Wing 2), and UI/API (Wing 5 — `Data/prototypes/cantor_dashboard/server.py`, including `/api/ecosystem_bridge`).
* **Root NTFS Junctions**: `json_db -> Data\databases\json_db`, `schemas -> Data\schemas\schemas`, `Rubrics -> Data\rubrics\Rubrics`.
* **The Spokes (Translation, Chant Indexer, Chant Laboratory, Festal Propers Comparisons, Kyivan Musicology, Shared_Lexicon, Cantor Work Orders, Parish Administration, Liturgical Aggregator)**: Deposit verified payloads into `Data/Inbox/` (gitignored staging folder) and stack verified witnesses into `Projects/Shared_Lexicon/atomic_corpus/`.

## 3. Primary-Backup Recension, Monument & Witness-Cube Architecture
The engine operates on a strict **Primary-Backup** lookup model (`engine/text_db.py`):
* **Primary Recension (Royal Doors)**: Standard UGCC English propers and terminology. Loaded from `Data/Service Books/Recensions/Royal Doors/JSON/assets/` (**14 hydrated JSON files, 2,848 populated content keys / 2,854 entries**, standardized to UGCC Royal Doors vocabulary and hieratic capitalization with 228 fixed-date Royal Doors variant blocks linked).
* **Backup/Fallback Recension (Stamford)**: Used to resolve any missing keys in the primary database and for side-by-side comparison in the Cantor Dashboard. Loaded from `Data/Service Books/Recensions/Stamford Divine Office/JSON/assets/` (14 files, **2,848 populated content keys / 2,854 entries**).
* **Ingested Translation Monuments**: **41 Promoted Liturgical Monuments** (`184,023` `v4.5` atomic units; **40 active `v5.0.0` `Data/Inbox/` monuments** totaling `230,030` units staged for Prong-2), indexed across `Data/Service Books/monument_registry.json` and `json_db/02l_monument_ceremonial_index.json`, `33` `*_propers_corpus.json`, and `31` `*_podoben_grid.json`.
* **5-Shard Shared Atomic Corpus & Witness Coordinate Cube**: `Projects/Shared_Lexicon/atomic_corpus/` hydrates **`107,703` runtime-verified entries** across Shards `01..05` (`00_core_primitives_index.json`), **`276,942` canonical backbone slots** (`00_service_books_backbone.json`), and **`06_witness_coordinate_cube_index.json`** (**`35,760` Stage-1A notated chant units** across `40` active / `41` registered Irmologia & Apostolos codices, `40` Tryzub paratext descriptors / `35,760` unit facets, `188` Stage-1C symbolic runs, and `23` Score Fact KB records), exposed via `get_witness_cube_index()` and `get_slot_witness_stack()`.
* **Custom Overlays & Scholarly Apparatus**: `json_db/st_sergius/octoechos_tone_1_refined.json` (**187 keys**), `json_db/synodal_footnotes.json` (**786 keys**), `Data/Canonical_English_Lexicon.json` (**2,529 entries**), `Data/Master_Incipits.json` (**1,363 homoglyph-normalized entries**), `Data/databases/pan_catalogue_fortified_corpus.json` (**616 monuments**), `Data/databases/yasinovsky_catalogue_fortified_corpus.json` (**572 codices**), `Data/databases/repertoires/WO_01..WO_05_*.json` (**140 seasonal chants across 5 cycles and 30 phases**), **17 `Data/yas_no_*_parsed.json` files**, **40 `Data/(irm|apo)_*_parsed.json` files**, and **`Data/Service Books/Codex_Dossiers/`** (including `40` `evidence_manifest_(irm|apo)_*.json` dossiers).

Agents must NEVER fabricate missing liturgical text; they must let the engine resolve missing keys through fallback to Stamford, General Menaion, or return an explicit `SGC-04` `[UNRESOLVED_CANONICAL_GAP: ...]` placeholder stub.

## 4. Codebase Anomalies Registry (Do Not Alter Prematurely)
* **Historical Scratch Scripts (`scratch/legacy_root/`)**: `scratch_append_matins.py` and `scratch_insert_phase2.py` are historical injection scripts relocated during the 6-Tier Spoke reorganization. Do not delete them as they serve as migration references.
* **Empty Folder**: `assets/menaion/` is intentionally empty; Menaion data lives in `Data/Service Books/Recensions/Stamford Divine Office/JSON/assets/text_menaion.json`.
* **Pytest Launcher Shebang**: `.venv\Scripts\pytest.exe` fails with exit code `1` due to a stale path prior to the `Projects\` parent relocation; always invoke `.venv\Scripts\python.exe -m pytest`.

## 5. In-Place References Catalog
* **Session State, Chronicle & Forensic Audit**: [`.agents/STATE.md`](file:///c:/Users/augus/Documents/Google%20Antigravity/Projects/Typikon%20Coded/.agents/STATE.md), [`CHRONICLE.md`](file:///c:/Users/augus/Documents/Google%20Antigravity/Projects/Typikon%20Coded/CHRONICLE.md), and [`reports/audits/FORENSIC_AUDIT_REPORT.md`](file:///c:/Users/augus/Documents/Google%20Antigravity/Projects/Typikon%20Coded/reports/audits/FORENSIC_AUDIT_REPORT.md).
* **Brain Harvest Registry**: [`reports/ARTIFACT_REGISTRY.md`](file:///c:/Users/augus/Documents/Google%20Antigravity/Projects/Typikon%20Coded/reports/ARTIFACT_REGISTRY.md) — Index of harvested artifacts from historical conversations (`docs/historical_artifacts/`, `docs/user_evidence/`, `scripts/archived_pipelines/`).
* **Canonical Maximalist Standard**: [`canonical_maximalist_digest_standard.md`](file:///c:/Users/augus/Documents/Google%20Antigravity/Projects/Typikon%20Coded/.agents/skills/digest_validator/references/canonical_maximalist_digest_standard.md) — Mandatory 7-card maximalist audit checkpoints.
* **Grounding Encyclopedia**: [`docs/encyclopedia/`](file:///c:/Users/augus/Documents/Google%20Antigravity/Projects/Typikon%20Coded/docs/encyclopedia) — 36 files including [`master_citation_matrix.md`](file:///c:/Users/augus/Documents/Google%20Antigravity/Projects/Typikon%20Coded/docs/encyclopedia/master_citation_matrix.md).
