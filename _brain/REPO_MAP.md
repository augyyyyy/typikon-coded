# Typikon Coded — Repository Map (`44e7dbeb`)

**Role**: Stage 4 Central Liturgical Logic Hub & Cross-Spoke Event Bus (2010 Lviv Typikon / Dolnytsky Recension).

## 6-Tier Layout
1. **Tier 1 (`.agents/`, `_brain/`, `CHRONICLE.md`)**: Lean governance (`<= 250 KB` budget): `.agents/AGENTS.md` (`<= 7,000 B`), `.agents/STATE.md`, `.agents/hooks.json`, 4 `SKILL.md` routers (`<= 4,000 B` each: `compliance_gate`, `typikon_canonical_auditor`, `typikon_pipeline_builder`, `stamford_short_typikon`), `_brain/EPOCH_PIN.json`, `_brain/deliverables_manifest.json` (`10` deliverables + `8` reports), `_brain/REPO_MAP.md`, root `CHRONICLE.md`.
2. **Tier 2 (`_dedup_meta/`)**: `reorg_manifest.json` & atomic LIFO `rollback_reorg.py`.
3. **Tier 3 (`Data/`)**:
   - `Data/databases/json_db/` (junction `json_db/`): Dolnytsky Parts I–V & `02l_monument_ceremonial_index.json`
   - `Data/schemas/schemas/` (`schemas/`) & `Data/rubrics/Rubrics/` (`Rubrics/`)
   - `Data/Service Books/`: 41 promoted monuments (`184,023` units), 30 Kyivan Chant monuments, `Codex_Dossiers/` (`50` `evidence_manifest_*.json`)
   - `Data/prototypes/cantor_dashboard/`: Cantor Dashboard & HTTP server
   - `Data/Inbox/`: Read-only spoke intake staging & event bus
4. **Tier 4 (`reports/`)**: Active manifest-pinned reports, `reports/CHRONICLE_INDEX.md`, `reports/audits/`, `reports/handoffs/`, and cold-split `reports/archive_cold/` + `reports/_archive/`.
5. **Tier 5 (`engine/`, `digest/`, `scripts/`, `tests/`)**: Liturgical resolution engine, digest formatters, CLI utilities, and `pytest` suite.
6. **Tier 6 (`scratch/`)**: Gitignored ephemeral probes and logs.

## Key Entrypoints
- `ruthenian_engine.py`: Deterministic 2010 Lviv Typikon CLI/API entrypoint.
- `engine/` (22 modules, 233 `resolve_` methods): Core liturgical calendar, rubrics, `engine/text_db.py` (Shard 01–05 + Backbone + Witness Coordinate Cube read-through).
- `digest/` (13 modules, 155 `_format_resolve_` methods): Human-readable Typikon digest formatters.
- `scripts/run_typikon_audit.py` & `scripts/run_typikon_pipeline.py`: Unified `--dry-run` CLIs routing 15 audit/oracle and 18 builder/ingestion scripts (`<= 2,000 B` JSON receipts).
- `Data/prototypes/cantor_dashboard/server.py`: Interactive Cantor Dashboard HTTP server (`/api/resolve`, `/api/books`, `/api/text`, `/api/repertoires`, `/api/musicology_catalogs`, `/api/lint`, `/api/ecosystem_bridge`).

## `Data/Inbox/` Hub Contract
- **Intake**: Spoke payloads arrive in `Data/Inbox/` (`chant_paratext/`, `pipeline_events/*.ready*.json`, `byzantinoslavica_wing_b_handoff/`, etc.) and are validated read-only via `scripts/audit_inbox_handoffs.py`.
- **Status & Dispatch (§7 Exclusive Write-Ownership)**: Publish Hub status exclusively to `Data/Inbox/spoke_status/typikon_coded.json` (never write `../GLOBAL_ECOSYSTEM_STATE.md`). Cross-spoke dispatches use per-spoke `Data/Inbox/cross_spoke_dispatch/<spoke_slug>_queue.json` while preserving foreign-spoke items.
