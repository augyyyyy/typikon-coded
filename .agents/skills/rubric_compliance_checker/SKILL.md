---
name: Rubric Compliance Checker
description: Validates Dolnytsky path citations, cross-checks against the 20 Paradigms, and verifies hierarchical override order.
---
## Trigger Conditions
Triggers whenever modifying rubrical logic, date-matching rules, override structures, or files inside `engine/`, `digest/`, or `json_db/`.

## Progressive-Disclosure Reference
- Read [learnings.md](references/learnings.md) — Encyclopedic memory of the 20 Dolnytsky Paradigms, Matins 13 Gates, Lenten/Paschal collision laws, and historical bug post-mortems.

## Step-by-Step Procedure
1. Load [learnings.md](references/learnings.md) before editing any file in `engine/`, `digest/`, or `json_db/` (Master Rule 11 progressive-disclosure policy).
2. Verify proposed logic against the Hierarchy of Authority: Ordo Celebrationis > 2010 Lviv Typikon / Dolnytsky Parts II–V > Liturgicon > Dolnytsky Part I.
3. Verify Sunday override precedence (Resurrectional elements combined sequentially with Vigil/Polyeleos Saint readings) and floating Sunday rules (e.g., Fathers of the 7th Council Oct 8–14).
4. Ground all citations in `Data/Service Books/Typikon/Dolnytsky_Typikon_Master.md` or `Data/Service Books/Typikon/Ordo_Celebrationis_1996_CLEAN.md` with structured `provenance` (`2010_lviv_typikon`).

## Verification Checklist
- Run `.venv\Scripts\python.exe -m pytest tests/oracle/test_wave2_parts1_to_3.py tests/oracle/test_wave3_parts4_5_and_conservation.py --verbose`.
- Confirm every rule modification traces to an exact paragraph in the 2010 Lviv Typikon or Ordo Celebrationis.

## Error Handling
If a physical choreography contradiction exists between the Ordo and Dolnytsky, the Ordo always wins.
