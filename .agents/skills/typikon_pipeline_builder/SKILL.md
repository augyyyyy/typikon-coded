---
name: Typikon Pipeline Builder
description: Orchestrates 2010 Lviv Typikon compilation, forensic day-bundle traces, parish schedules, and Stage-4 Hub inbox/monument ingestion via scripts/run_typikon_pipeline.py.
---
## Trigger Conditions
Triggers when generating 2010 Lviv Typikon almanacs, weekly/monthly/range logic traces, forensic day bundles, parish schedules, grounding indices, or executing Stage-4 Hub `Data/Inbox/` and Monument/Shard-06 ingestion pipelines.
- **Strict Authority Separation**: The 2014 Stamford Divine Office ("4. Short Typicon") quick-print utility has been ejected into the walled-off standalone workspace `../Short Typikon/` (zero Hub coupling).

## Progressive-Disclosure References
- [resolution_and_trace_pipeline.md](references/resolution_and_trace_pipeline.md) — Almanac, forensic day-bundle, trace, parish schedule, service-book, and index/encyclopedia workflows.
- [hub_inbox_and_monument_ingestion.md](references/hub_inbox_and_monument_ingestion.md) — Stage-4 Hub `Data/Inbox/` Tracks 1–3, 41-monument ingestion, 50-codex spine sync, and Shard-06 registration.

## Unified Builder & Ingestion CLI (`scripts/run_typikon_pipeline.py`)
All 18 compilation, trace, index, and Hub ingestion workflows are routed behind `scripts/run_typikon_pipeline.py` (with `--dry-run` preflight and `<= 2,000 B` JSON stdout receipts) while preserving 100% module import compatibility:

| Wing | Subcommands | Covered Modules |
| :--- | :--- | :--- |
| **Resolution & Traces** | `annual-almanac`, `forensic-day`, `monthly-trace`, `weekly-trace`, `range-trace`, `parish-schedule`, `service-book` | `generate_annual_almanac.py`, `forensic_day_bundle.py`, `generate_monthly_trace.py`, `generate_weekly_trace.py`, `generate_range_trace.py`, `generate_parish_schedule_md.py`, `service_book_compiler.py` |
| **Docs & Indices** | `encyclopedia`, `json-index`, `python-index`, `missing-report` | `generate_encyclopedia.py`, `generate_json_index.py`, `generate_python_index.py`, `generate_missing_report.py` |
| **Hub Ingestion** | `inbox-ingest`, `ingest-monuments`, `sweep-wave1`, `sync-codex-spine`, `register-primitives`, `register-katavasia`, `sync-master-keys` | `run_inbox_ingestion.py`, `ingest_monument_corpora.py`, `sweep_wave1_inbox_and_shard06.py`, `sync_50_codex_spine.py`, `register_hub_atomic_primitives.py`, `register_seasonal_katavasia_odes.py`, `sync_master_key_registry.py` |

```powershell
$env:PYTHONPATH="." ; .venv\Scripts\python.exe scripts/run_typikon_pipeline.py --dry-run forensic-day
$env:PYTHONPATH="." ; .venv\Scripts\python.exe scripts/run_typikon_pipeline.py inbox-ingest -- --dry-run
```

## Verification Checklist
- Always run `--dry-run` first to verify target script resolution before mutating generated reports or registries.
- After Hub ingestion or Shard-06 updates, run `scripts/run_typikon_audit.py audit-inbox` and `verify_ecosystem_integrity.py --spoke "Typikon Coded"`.
