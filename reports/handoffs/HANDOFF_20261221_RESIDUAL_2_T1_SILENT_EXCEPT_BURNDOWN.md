# Residual Handoff 2 — `T1` Legacy Silent-`except` Burn-Down (`66 / 201` Remaining)

- **Origin**: Post-Helium / post-`HD-08` reconciliation of forensic audit `85b5c04b-43b7-4566-92cc-4bcfa8d6e4b3` (codified in `Data/epistemic_ledger.jsonl` as `typikon_cantor_dashboard_forensic_audit_85b5c04b_2026_12_21`)
- **Workspace**: `Typikon Coded` (`HEAD` at handoff: `5eb2bed` on `main`)
- **Pure-Neon Routing Profile**: **`standard`** (`Plan: Gemini 4 Neon High` → `Run: Gemini 4 Neon Medium`; strong automated pytest + Helium + AST oracle)
- **Working-Tree Notice**: At handoff creation, `18` uncommitted `HD-08` (`G4`) `NORMATIVE_GOLDEN` files + `scripts/audit_inbox_handoffs.py` exist in the working tree (including edits in `engine/` and `digest/base.py`). Confirm whether `HD-08` has been committed before touching `engine/` or `digest/`.

---

## Fresh-Tab Kickoff Prompt (Copy-Paste into New Chat)

```text
Read reports/handoffs/HANDOFF_20261221_RESIDUAL_2_T1_SILENT_EXCEPT_BURNDOWN.md and orient on T1 (Residual 2 from forensic audit 85b5c04b): burning down the 66/201 legacy silent except blocks across engine/, digest/base.py, digest/formatters/, and server.py and tightening the DO-09 AST ratchet. Follow §10 Turn-1 Planning Stop & EXEC-GATE-03: run a read-only AST census of the 66 silent catches, classify them (legitimate narrow catch vs. failure-masking silent pass/return), propose a phased plan + test/golden verification, and stop for approval before any edits.
```

---

## 1. Context & Verified Baseline (`5eb2bed`)
- Wave 2 Stage 4 (`e59edf2`, `DO-09`) added a regression ratchet preventing **new** silent exception catches and replaced the dropping sanitizer with `unresolved_refs[]`.
- However, live AST scan at `5eb2bed` confirms **`66 / 201` legacy silent `except` blocks** still exist in the runtime pipeline:
  - `engine/`: **`41 / 93`** silent
  - `digest/base.py`: **`16 / 66`** silent
  - `digest/formatters/`: **`4 / 14`** silent
  - `server.py`: **`5 / 28`** silent

## 2. Scoped Deliverables & Acceptance Criteria
1. **Exact AST Inventory**: Enumerate every one of the `66` silent `except` blocks with file, line, caught exception type, and behavior (`pass`, bare `return None/{}/[]`, swallowed `Exception`).
2. **Typed Remediation**:
   - Replace broad `except Exception: pass` / silent empty fallbacks with narrow exception types + structured logging or explicit typed failure/gap surfaces (`unresolved_refs[]` / `TYPED_CORPUS_GAP`), without breaking any valid liturgical resolution path.
   - Any legitimately intentional narrow catch (e.g., optional `int()` parse or probe) must be narrowed to specific exception classes and documented explicitly so AST audit distinguishes it from blind swallowing.
3. **Ratchet Tightening**: Lower the `DO-09` AST ceiling in the test suite to match the new burned-down count (target: `0` unannotated broad silent catches across `engine/`, `digest/`, `server.py`).
4. **Verification Gate**:
   - `pytest tests/test_session_compliance.py` (`4/4` pass)
   - `pytest tests/test_hd08_12_anchor_canonical_audit.py` (golden SHA-256 lock intact)
   - `pytest --ignore=tests/test_ui_readability.py` (`0` failures)
   - `verify_ecosystem_integrity.py --spoke "Typikon Coded"` (`0` violations)
