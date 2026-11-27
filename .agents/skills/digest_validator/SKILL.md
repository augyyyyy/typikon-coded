---
name: Digest Validator
description: Validates generated Typikon Digest output against 2010 Lviv Typikon canonical rules and structural logic.
---
## Trigger Conditions
Triggers when modifying liturgical generation logic, layout formatting, or digest generation parameters in `digest/` or `typikon_digest_generator.py`.

## Progressive-Disclosure Reference
- Read [canonical_maximalist_digest_standard.md](references/canonical_maximalist_digest_standard.md) — Mandatory 7-card maximalist audit checkpoints and 26 Canonical Liturgical Formats (`FORMAT 01`–`26`).

## Step-by-Step Procedure
1. Generate the service digest for target test dates using `RuthenianEngine` and `generate_typikon_digest()`.
2. Cross-check service outlines, ranks, suppressions, and variables against the **2010 Lviv Typikon** and [canonical_maximalist_digest_standard.md](references/canonical_maximalist_digest_standard.md).
3. Run the 365-day heuristic and multi-audit compliance checks (`pytest tests/test_all_days_compliance.py`).
4. Confirm zero leaked internal keys, raw Python dicts/lists, or `[ERROR:` strings appear in user-facing output.

## Verification Checklist
- Confirm 100% structural alignment with the 2010 Lviv Typikon.
- Verify `0` regressions across `tests/test_all_days_compliance.py`.

## Error Handling
Treat any canonical rubric contradiction or leaked machine identifier as a blocking regression and fix the underlying resolver or formatter.
