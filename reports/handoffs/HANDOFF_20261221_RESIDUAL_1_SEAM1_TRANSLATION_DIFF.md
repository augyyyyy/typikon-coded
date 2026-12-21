# Residual Handoff 1 — Seam-1 Upstream UKR→ENG Translation Fidelity Audit (`Open Gap #3`)

- **Origin**: Post-Helium / post-`HD-08` reconciliation of forensic audit `85b5c04b-43b7-4566-92cc-4bcfa8d6e4b3` (codified in `Data/epistemic_ledger.jsonl` as `typikon_cantor_dashboard_forensic_audit_85b5c04b_2026_12_21`)
- **Workspace**: `Typikon Coded` (`HEAD` at handoff: `5eb2bed` on `main`)
- **Pure-Neon Routing Profile**: **`deep`** (`Plan: Gemini 4 Neon High/xHigh` → `Run: Gemini 4 Neon High`; scholarly/philological text alignment with weak automated oracle)
- **Working-Tree Notice**: At handoff creation, `18` uncommitted `HD-08` (`G4`) `NORMATIVE_GOLDEN` files + `scripts/audit_inbox_handoffs.py` exist in the working tree. Do **not** revert or commingle them; confirm git state on Turn 1.

---

## Fresh-Tab Kickoff Prompt (Copy-Paste into New Chat)

```text
Read reports/handoffs/HANDOFF_20261221_RESIDUAL_1_SEAM1_TRANSLATION_DIFF.md and orient on Seam-1 (Open Gap #3 from forensic audit 85b5c04b): designing and executing a structured Ukrainian->English fidelity diff of the 2010 Lviv Typikon English rubric files (Final_Dolnytsky_part1..5*.md) against the authoritative Ukrainian 2010 Lviv Typikon corpus (2010_lviv_typikon_complete.md / 2010_lviv_typikon_atomic_corpus.json). Follow §10 Turn-1 Planning Stop & EXEC-GATE-03: inspect current files read-only, produce an implementation plan with concrete defect taxonomy and verification protocol, and stop for approval before any edits.
```

---

## 1. Context & Why This Residual Remains Open
- `HD-08` (`G4`) completed a 12-anchor canonical audit against `Rubrics/*.md` and promoted `reports/audit_results/helium_365_35_normative_golden.json` (`651/651` dates, `A1–A3 = 0/651`, `6` P0 + `11` P1 rubric fixes).
- However, **Seam 1 (`Open Gap #3` in `85b5c04b`)**—auditing whether the early AI Studio English translations in `Final_Dolnytsky_part1..5*.md` introduced omissions, recension conflations, or mistranslations relative to the Ukrainian 2010 Lviv Typikon—has **never been executed**.

## 2. Verified On-Disk Sources (`5eb2bed`)
- **Authoritative Ukrainian 2010 Lviv Typikon (`SME-03` promoted corpus)**:
  - `Data/Service Books/Typikon/Monuments/2010_Lviv_Typikon/2010_lviv_typikon_complete.md` (`1,280,693` bytes)
  - `Data/Service Books/Typikon/Monuments/2010_Lviv_Typikon/2010_lviv_typikon_atomic_corpus.json` (`36,853,632` bytes)
  - `Data/Inbox/pipeline_events/translation_2010_lviv_typikon.ready.json` (`2,263` bytes)
- **English Target Files to Audit (Parts 1–5 + Intro/Appendix/Glossary)**:
  - `Data/Service Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_intro.md` (`25,302` B)
  - `Data/Service Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part1_structure.md` (`63,150` B)
  - `Data/Service Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part2_general_rubrics.md` (`128,863` B)
  - `Data/Service Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md` (`407,614` B)
  - `Data/Service Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part4_triodion.md` (`276,024` B)
  - `Data/Service Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part5_temple.md` (`118,574` B)
  - `Data/Service Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_appendix.md` (`181,512` B)
  - `Data/Service Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_glossary.md` (`69,819` B)
- **1899 Dolnytsky Witness (for spotting 1899 vs. 2010 recension drift)**:
  - `Data/Service Books/Typikon/Monuments/1899_Dolnytsky_Typikon/1899_dolnytsky_typikon_complete.md` (`1,188,412` B)

## 3. Scoped Deliverables & Acceptance Criteria
1. **Deterministic Structural Alignment Report** (`reports/audit_results/seam1_2010_lviv_translation_audit.md` + JSON manifest): map section/chapter/paragraph parity across `Final_Dolnytsky_intro` + `part1..5` vs. `2010_lviv_typikon_complete.md`, flagging missing paragraphs, truncated rubrics, numerical/stichera-count drift, fasting-norm drift, and 1899-vs-2010 recension substitutions.
2. **Engine Impact Triage**: Cross-reference every confirmed Seam-1 translation defect against `json_db/` logic tables and `engine/` resolvers to separate doc-only errata from live engine rubric impacts.
3. **Rule 12 Verification**: `0` violations across `verify_ecosystem_integrity.py --spoke "Typikon Coded"` and `pytest tests/test_session_compliance.py`.
