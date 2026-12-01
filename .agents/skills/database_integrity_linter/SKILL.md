---
name: Database Integrity Linter
description: Validates JSON files against schemas, checks flat-key format compliance, and runs scripts/lint_liturgical_db.py.
---
## Trigger Conditions
Triggers when editing, adding, or auditing JSON database files in `json_db/`, `Data/Service Books/Recensions/`, or `schemas/`.

## Progressive-Disclosure Reference
- Read [development_rules.md](references/development_rules.md) — Schema conventions, flat-key naming, UTF-8, and testing standards.

## Step-by-Step Procedure
1. Inspect modified JSON files to confirm flat-key schema compliance (except authorized nested Triodion files covered by `triodion_nested_asset.schema.json`).
2. Confirm zero hardcoded absolute paths (`C:\` or `E:\`) appear inside JSON attributes.
3. Run schema validation:
   ```powershell
   $env:PYTHONPATH="." ; .venv\Scripts\python.exe -m pytest tests/infra/validate_schemas.py --verbose
   ```
4. Run the dual-recension database linter (`stamford`, `royal_doors`, or `both`):
   ```powershell
   $env:PYTHONPATH="." ; .venv\Scripts\python.exe scripts/lint_liturgical_db.py --recension both
   ```

## Verification Checklist
- Confirm active schema-covered database files pass `jsonschema` checks with `0` errors (`schema_valid`).
- Confirm both `reports/audit_results/stamford_lint_report.json` and `reports/audit_results/royal_doors_lint_report.json` refresh cleanly.

## Error Handling
Reject any JSON changes that break schema validation or introduce absolute paths.
