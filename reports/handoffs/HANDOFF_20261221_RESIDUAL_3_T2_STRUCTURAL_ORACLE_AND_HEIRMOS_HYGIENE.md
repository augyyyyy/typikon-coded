# Residual Handoff 3 — `T2` Structural Oracle Depth & Source Hygiene (`surface_comparator.py` + `digest/base.py`)

- **Origin**: Post-Helium / post-`HD-08` reconciliation of forensic audit `85b5c04b-43b7-4566-92cc-4bcfa8d6e4b3` (codified in `Data/epistemic_ledger.jsonl` as `typikon_cantor_dashboard_forensic_audit_85b5c04b_2026_12_21`)
- **Workspace**: `Typikon Coded` (`HEAD` at handoff: `5eb2bed` on `main`)
- **Pure-Neon Routing Profile**: **`standard`** (`Plan: Gemini 4 Neon High` → `Run: Gemini 4 Neon Medium`; deterministic oracle & test-backed refactor)
- **Working-Tree Notice**: At handoff creation, `18` uncommitted `HD-08` (`G4`) `NORMATIVE_GOLDEN` files exist in the working tree—including edits in `digest/base.py` and `tests/oracle/surface_comparator.py`. Confirm whether `HD-08` has been committed before modifying either file.

---

## Fresh-Tab Kickoff Prompt (Copy-Paste into New Chat)

```text
Read reports/handoffs/HANDOFF_20261221_RESIDUAL_3_T2_STRUCTURAL_ORACLE_AND_HEIRMOS_HYGIENE.md and orient on T2 (Residual 3 from forensic audit 85b5c04b): (1) adding structural liturgical invariants (stichera counts 10/8/6/4 and Ode/interlude structure checks) to tests/oracle/surface_comparator.py, and (2) eliminating the 18 raw "Heirmos" source literals in digest/base.py currently masked only by the L1018 regex. Follow §10 Turn-1 Planning Stop & EXEC-GATE-03: inspect both files read-only, check whether HD-08 is committed, present a scoped plan, and stop for approval before any edits.
```

---

## 1. Context & Verified Baseline (`5eb2bed`)
1. **Structural Oracle Depth (`tests/oracle/surface_comparator.py`)**:
   - Currently (`620` lines) validates vestments and HTTP surface parity across dates, but contains **`0` structural stichera-count (`10/8/6/4`) assertions** and **`0` Ode / Ode III & VI interlude structural invariants**.
   - Adding deterministic structural invariants prevents regressions where a day renders cleanly in HTML/Markdown yet silently drops stichera slots or misplaces Canon Odes/interludes.
2. **Source-Level Terminology Hygiene (`digest/base.py`)**:
   - `HD-05` (`ea64c31`) flipped output normalization at `digest/base.py:1018–1023` (`Heirmos -> Irmos`, achieving `A2 = 0/651` rendered hits).
   - However, `digest/base.py` still contains **`18` raw `"Heirmos"`/`"Heirmoi"` source literals** (`20` total hits minus the `2` normalizer lines `L1018, L1020`):
     - Lines: `2415, 2448, 2450, 2452, 2475, 2477, 2479, 2496, 2498, 3540, 3573, 3575, 3577, 3600, 3602, 3604, 3650, 4170`.
   - Relying solely on a downstream regex masks non-UGCC source literals instead of fixing them at the emitter.

## 2. Scoped Deliverables & Acceptance Criteria
1. **Structural Oracle Upgrades (`tests/oracle/surface_comparator.py` + unit tests)**:
   - Add structural assertions validating Vespers/Matins stichera distribution (`10/8/6/4` totals per rank/day class) and Canon Ode presence + dynamic Ode III/VI interlude placement against `ResolvedDayAST` / rendered surfaces.
   - Verify `0` false positives across the `651`-date Helium window (or document any genuine rubric defects surfaced by the deeper oracle).
2. **`digest/base.py` Emitter Cleanup**:
   - Replace the `18` raw `"Heirmos"`/`"Heirmoi"` emitter literals with canonical UGCC `"Irmos"`/`"Irmoi"` (retaining the `L1018–1023` sanitizer as a defensive belt-and-suspenders guard + adding an AST/source lint test so raw `"Heirmos"` literals cannot re-enter `digest/`).
   - Confirm zero diff against `reports/audit_results/helium_365_35_normative_golden.json` (since output already renders `"Irmos"`).
3. **Verification Gate**: `pytest tests/test_session_compliance.py`, `pytest tests/test_hd08_12_anchor_canonical_audit.py`, full `pytest --ignore=tests/test_ui_readability.py`, and `verify_ecosystem_integrity.py --spoke "Typikon Coded"` (`0` violations).
