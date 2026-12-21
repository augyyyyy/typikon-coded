# Residual Handoff 4 — `T6` Non-Stamford Corpus Hydration (`Royal Doors`, `lviv`, `sheptytsky_2021`)

- **Origin**: Post-Helium / post-`HD-08` reconciliation of forensic audit `85b5c04b-43b7-4566-92cc-4bcfa8d6e4b3` (codified in `Data/epistemic_ledger.jsonl` as `typikon_cantor_dashboard_forensic_audit_85b5c04b_2026_12_21`)
- **Workspace**: `Typikon Coded` (`HEAD` at handoff: `5eb2bed` on `main`)
- **Pure-Neon Routing Profile**: **`standard`** (`Plan: Gemini 4 Neon High` → `Run: Gemini 4 Neon Medium`; or **`deep`** if curating new textual/recension witnesses)
- **Working-Tree Notice**: At handoff creation, `18` uncommitted `HD-08` (`G4`) `NORMATIVE_GOLDEN` files exist in the working tree. Confirm git state on Turn 1 and keep this epic isolated.

---

## Fresh-Tab Kickoff Prompt (Copy-Paste into New Chat)

```text
Read reports/handoffs/HANDOFF_20261221_RESIDUAL_4_T6_NON_STAMFORD_CORPUS_HYDRATION.md and orient on T6 (Residual 4 from forensic audit 85b5c04b): auditing and hydrating non-Stamford corpus shards (4-byte Royal Doors text_horologion*.json stubs, sparse json_db/lviv/, and sheptytsky_2021 coverage) so default parish mode does not silently fall back to stamford_db for missing recension texts. Follow §10 Turn-1 Planning Stop & EXEC-GATE-03: run a read-only corpus coverage census (including Shared_Lexicon/query_witness_cube.py per SGC-09), map what already exists in Shared Atomic Corpus vs. genuine gaps, present a hydration plan, and stop for approval before any edits.
```

---

## 1. Context & Verified Baseline (`5eb2bed`)
- `DO-06` (`e9ab23b`) wired `strict_corpus_mode=True` and `TYPED_CORPUS_GAP` so strict audits no longer silently blend recensions.
- However, in **default parish mode**, non-Stamford recensions still fall back to `stamford_db` because key local recension shards are empty stubs or sparse:
  - **Empty `4`-byte stubs on disk (`{}\r\n`)**:
    - `Data/Service Books/Recensions/Royal Doors/JSON/assets/text_horologion.json` (`4` bytes vs. Stamford `166,329` bytes)
    - `Data/Service Books/Recensions/Royal Doors/JSON/assets/text_horologion_praises.json` (`4` bytes vs. Stamford `1,429` bytes)
    - `Data/Service Books/Recensions/Royal Doors/JSON/assets/text_horologion_supplement.json` (`4` bytes vs. Stamford `136,048` bytes)
  - **Sparse `json_db/lviv/`** (`2` files total):
    - `json_db/lviv/02b_09_may.json` (`224` bytes)
    - `json_db/lviv/02b_11_july.json` (`1,593` bytes)
  - **Existing Rich Local Witnesses (Check First per `SGC-09` before claiming absence!)**:
    - `../Shared_Lexicon/query_witness_cube.py` (5-Shard Shared Atomic Corpus + Witness Coordinate Cube)
    - `Data/Service Books/Monuments/1491_Krakow_Horologion_of_Schweipolt_Fiol/` (`1491_krakow_fiol_horologion_atomic_corpus.json`, `21.1 MB`)
    - `Data/Service Books/Monuments/1616–1617_Kyiv-Pechersk_Lavra_Horologion_of_Zacharias_Kopystensky/` (`1617_kyiv_kopystensky_horologion_atomic_corpus.json`, `14.1 MB`)
    - `json_db/propers_comparisons/royaldoors_daily_drift_mapping.json` (`1.03 MB`)
    - `engine/text_db.py` + `engine/atomic_corpus_resolver.py`

## 2. Scoped Deliverables & Acceptance Criteria
1. **Recension Coverage Matrix (`strict_corpus_mode=True` sweep)**: Measure exact `TYPED_CORPUS_GAP` counts across the 365+35 calendar for `royal_doors`, `lviv`, and `sheptytsky_2021` (reporting exact `N / Total` denominators per `ZERO-GEN-04`).
2. **SGC-09 Witness Cube & Upstream Check**: Query `../Shared_Lexicon/query_witness_cube.py` and `Data/Inbox/` promoted corpora to identify which missing slots can be hydrated dynamically via `engine/atomic_corpus_resolver.py` (never hardcoding raw strings in `engine/` per Rule 7!) vs. which genuinely require upstream translation/ingestion from `Translation`.
3. **Targeted Hydration + Explicit Provenance**: Hydrate verified dynamic resolvers/shards and ensure any remaining unhydrated recension slots emit explicit recension provenance rather than silent Stamford substitution.
4. **Verification Gate**: `pytest tests/test_session_compliance.py`, `pytest tests/test_hd08_12_anchor_canonical_audit.py`, full `pytest --ignore=tests/test_ui_readability.py`, and `verify_ecosystem_integrity.py --spoke "Typikon Coded"` (`0` violations).
