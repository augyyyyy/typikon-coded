# Resolution, Trace, Schedule, & Index Pipeline Playbook

This playbook documents the 11 core 2010 Lviv Typikon resolution, trace, schedule, and grounding-index workflows routed behind `scripts/run_typikon_pipeline.py` (while preserving direct module import compatibility).

## 1. Almanac & Logic Trace Workflows

1. **`annual-almanac` (`scripts/generate_annual_almanac.py`)**
   - Generates on-demand annual liturgical almanac caches from `RuthenianEngine` (note that `json_db/almanac/` operates in Zero-Cache Live-Engine mode by default for any date `1583-9998`).
   - Run: `.venv\Scripts\python.exe scripts/run_typikon_pipeline.py annual-almanac`

2. **`forensic-day` (`scripts/forensic_day_bundle.py`)**
   - Produces white-box forensic day bundles comparing `RuthenianEngine` context resolution, `TypikonDigestGenerator` formatter output, and Dolnytsky Part III/canonical format rows (`FORMAT 01`–`26` from `typikon_canonical_auditor/references/canonical_maximalist_digest_standard.md`).
   - Run: `.venv\Scripts\python.exe scripts/run_typikon_pipeline.py --dry-run forensic-day`

3. **`weekly-trace` (`scripts/generate_weekly_trace.py`)**
   - Emits step-by-step weekly resolution traces across 7-day spans, surfacing tone shifts, Sunday resurrectional overrides, and saint rank collisions.

4. **`monthly-trace` (`scripts/generate_monthly_trace.py`)**
   - Emits full-month resolution traces for Menologion and Triodion/Pentecostarion collision auditing.

5. **`range-trace` (`scripts/generate_range_trace.py`)**
   - Emits arbitrary date-range logic traces for multi-week liturgical seasons (e.g., Nativity–Theophany 26-day span, Great Fast, Holy Week).

## 2. Parish Schedule & Service Booklet Compilation

6. **`parish-schedule` (`scripts/generate_parish_schedule_md.py`)**
   - Compiles multi-day UGCC parish liturgical schedules across both Paschalions with Ordo Celebrationis and Dolnytsky citations.

7. **`service-book` (`engine/service_book_compiler.py`)**
   - Compiles worship-ready 2010 Lviv Typikon service booklets from `RuthenianEngine` + `engine/text_db.py` Primary-Backup lookup (`Royal Doors` -> `Stamford`) + Witness Coordinate Cube read-through.
   - Imported directly by `engine/` callers and `pytest`; `run_typikon_pipeline.py service-book` invokes its CLI entrypoint without modifying module exports.

## 3. Grounding Encyclopedia & Codebase Indices

8. **`encyclopedia` (`scripts/generate_encyclopedia.py`)**
   - Generates and refreshes `docs/encyclopedia/` grounding documentation from verified engine/JSON structures.

9. **`json-index` (`scripts/generate_json_index.py`)**
   - Indexes `json_db/` structures, schemas, and text assets.

10. **`python-index` (`scripts/generate_python_index.py`)**
    - Indexes `engine/` and `digest/` Python modules, `resolve_*` methods, and `_format_resolve_*` formatters.

11. **`missing-report` (`scripts/generate_missing_report.py`)**
    - Scans `json_db/` slots against `engine/` resolvers and `digest/` formatters to surface any unimplemented slots or missing text keys.
