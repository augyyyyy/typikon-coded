---
name: Typikon Canonical Auditor
description: Audits 2010 Lviv Typikon rubrics, engine resolvers, digest formatting, JSON DB schemas, UGCC terminology, and canonical oracle invariants via scripts/run_typikon_audit.py.
---
## Trigger Conditions
Triggers when modifying or auditing `engine/`, `digest/`, `json_db/`, `Data/Service Books/Recensions/`, `schemas/`, UI labels, or running liturgical/database/citation/oracle audits.

## Progressive-Disclosure References
- [learnings.md](references/learnings.md) — 20 Dolnytsky Paradigms, Matins 13 Gates, Lenten/Paschal collision laws, and bug post-mortems.
- [canonical_maximalist_digest_standard.md](references/canonical_maximalist_digest_standard.md) — 7-card maximalist audit checkpoints and 26 Canonical Liturgical Formats (`FORMAT 01`–`26`).
- [service_resolver_matrix.md](references/service_resolver_matrix.md) — Slot-to-resolver mapping across Daily Cycle structures (`01a`–`01k`).
- [liturgical_authority.md](references/liturgical_authority.md) — Canonical Triad, Primary-Backup lookup chain, Royal Doors terminology map, and General Menaion badges.
- [authoritative_sourcing_assessment.md](references/authoritative_sourcing_assessment.md) — Stylistic Red/Black rules, UGCC vocabulary matrix, and sanctuary-vs-cantor pruning standards.
- [development_rules.md](references/development_rules.md) — Schema conventions, flat-key naming, UTF-8, and testing standards.

## Unified Audit CLI (`scripts/run_typikon_audit.py`)
All 15 audit, linter, citation, anti-placeholder, and oracle-fuzz scripts are routed behind `scripts/run_typikon_audit.py` (with `--dry-run` preflight and `<= 2,000 B` JSON stdout receipts):

| Subcommand | Underlying Script | Domain |
| :--- | :--- | :--- |
| `lint-db` | `lint_liturgical_db.py` | Dual-recension terminology & DB semantic lint |
| `validate-db` | `validate_db.py` | JSON asset structural & schema validation |
| `audit-inbox` | `audit_inbox_handoffs.py` | Read-only `Data/Inbox/` spoke handoff audit |
| `audit-citations` | `audit_citations.py` | Dolnytsky/Ordo citation grounding audit |
| `citation-matrix` | `generate_citation_matrix.py` | Master citation matrix generation |
| `audit-day-cards` | `audit_day_cards.py` | 7-card maximalist day-card audit |
| `audit-context` | `audit_liturgical_context.py` | Liturgical context & collision audit |
| `audit-booklet` | `audit_service_booklet.py` | Service booklet output audit |
| `audit-docs` | `audit_documentation_integrity.py` | Markdown link, method, & terminology audit |
| `anti-pattern-search` | `anti_pattern_searcher.py` | Engine/digest anti-pattern scanner |
| `lint-anti-placeholder` | `lint_anti_placeholder.py` | Placeholder & stub detector |
| `verify-coverage` | `verify_function_coverage.py` | Resolver & formatter coverage check |
| `fuzz-pentecostarion` | `pentecostarion_fuzzer.py` | Pentecostarion movable-cycle fuzzer |
| `stress-dolnytsky` | `stress_test_dolnytsky.py` | Multi-year Dolnytsky stress test |
| `canonical-oracle` | `run_canonical_oracle.py` | 76,721-day Layer-1 + Layer-2 canonical oracle |

```powershell
$env:PYTHONPATH="." ; .venv\Scripts\python.exe scripts/run_typikon_audit.py --dry-run lint-db
$env:PYTHONPATH="." ; .venv\Scripts\python.exe scripts/run_typikon_audit.py canonical-oracle -- --universe
```

## Verification Checklist
- Authority hierarchy: Ordo Celebrationis > 2010 Lviv Typikon / Dolnytsky Parts II–V > Liturgicon > Dolnytsky Part I.
- Confirm `0` leaked internal keys (`Tone_1`, `saint_1`), `0` raw Python dicts, and `0` `GATE6-UNGROUNDED-CITATION` violations.
- Run `tests/oracle/` and `tests/infra/validate_schemas.py` after any engine, digest, or JSON schema edit.
