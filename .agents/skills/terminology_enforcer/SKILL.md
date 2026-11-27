---
name: Terminology Enforcer
description: Enforces the UGCC terminology map, prevents key leaks in output, and checks General Menaion category badges.
---
## Trigger Conditions
Triggers when editing user-facing UI labels, Cantor Dashboard templates, database linters, or digest/booklet text normalization.

## Progressive-Disclosure References
- [liturgical_authority.md](references/liturgical_authority.md) — Canonical Triad, Primary-Backup lookup chain, Royal Doors terminology map, and General Menaion category badges.
- [authoritative_sourcing_assessment.md](references/authoritative_sourcing_assessment.md) — Stylistic Red/Black rules, UGCC vocabulary matrix, and sanctuary-vs-cantor pruning standards.

## Step-by-Step Procedure
1. Cross-reference user-facing terms against [liturgical_authority.md](references/liturgical_authority.md) (`Royal Doors` on primary UGCC English, `Prokeimenon`, `Exapostilarion`, `Irmos`, `Gradual`, `Litiya`, `Apodosis`).
2. Preserve verbatim diplomatic text inside `Stamford Divine Office` source JSONs while normalizing at the `Royal Doors` / engine output boundary.
3. Scan outputs and UI templates for leaked machine identifiers (`Tone_1`, `saint_1`) or developer jargon (`Active`, `Max:`).

## Verification Checklist
- Run `.venv\Scripts\python.exe scripts/lint_liturgical_db.py --recension both`.
- Confirm zero machine identifiers or deprecated spellings leak into generated booklets or digests.

## Error Handling
Flag any non-compliant terminology before writing changes to primary `Royal Doors` or UI assets.
