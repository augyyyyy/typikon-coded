---
name: Liturgical Resolver Auditor
description: Validates resolver output against expected structure, checks text DB keys, and prevents hardcoded strings.
---
## Trigger Conditions
Triggers when creating, modifying, or auditing `resolve_*` methods in `engine/` or `_format_resolve_*` methods in `digest/`.

## Progressive-Disclosure Reference
- Read [service_resolver_matrix.md](references/service_resolver_matrix.md) — Complete slot-to-resolver mapping across Daily Cycle structures (`01a`–`01k`).

## Step-by-Step Procedure
1. Scan `engine/` modules (especially `engine/resolvers/`) to identify defined `resolve_` methods and verify `@liturgical_source` or structured `provenance` grounding (`D5` / `SGC-02`).
2. Cross-reference resolvers against `json_db/01*_struct_*.json` and [service_resolver_matrix.md](references/service_resolver_matrix.md).
3. Ensure every resolver returns structured references resolved dynamically via `engine/text_db.py` rather than hardcoded prose (`SGC-01`).
4. Confirm `digest/` provides a matching `_format_resolve_<name>` formatter so zero active resolvers fall back to raw dict serialization.

## Verification Checklist
- Run `.venv\Scripts\python.exe -m pytest tests/oracle/ tests/infra/test_atomic_corpus_integration.py --verbose`.
- Confirm `0` `GATE6-UNGROUNDED-CITATION` violations in `verify_ecosystem_integrity.py --spoke "Typikon Coded"`.

## Error Handling
If a formatter is missing, emit an explicit `[NOT IMPLEMENTED: formatter_name]` diagnostic rather than silently swallowing output.
