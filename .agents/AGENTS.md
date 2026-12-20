# Typikon Coded Master Rules & Operational Standards

## Preamble & Global Rules Inheritance
This workspace (`44e7dbeb`, Stage 4 Central Liturgical Logic Hub) inherits all rules in `../GLOBAL_SYSTEM_RULES.md` and `../ECOSYSTEM_ARCHITECTURAL_STANDARD.md`:
- Honesty Protocol, Evidence Gate, Banned Phrases, UTF-8 Enforcement, Dynamic Path Resolution.
- Native Gemini Vision Mandate & Google-Only Stack (`SME-01`..`SME-05`; zero third-party APIs).
- Exclusive Write-Ownership Matrix (§7), Universal Ground-Truth, Anti-Potemkin, Epistemic-Discontinuity & Verified-Absence Law (`SGC-01`..`SGC-09`, §8), Turn-1 Planning Stop & Read-Only Diagnostic Law (§10).
- Runtime lifecycle hooks (`SessionStart`, `PreInvocation`, `PreToolUse`, `Stop`) mounted via `.agents/hooks.json`.

---

## The 12 Master Rules

### 1. Zero Hallucination Tolerance
Never fabricate liturgical texts, resolver outputs, DB keys, citation paths, or test results. If unknown, say "I do not know" and consult references.

### 2. Liturgical Source-Grounded Claims
Every liturgical assertion, rubric, or text mapping must cite a canonical path. Authority hierarchy: Ordo Celebrationis > 2010 Lviv Typikon / Dolnytsky Parts II-V > Liturgicon > Dolnytsky Part I.

### 3. Reject Reference PDFs
Never compare outputs against external human-authored digest PDFs. The sole rubric authority is the **2010 Lviv Typikon**.

### 4. Zero-Tolerance Anti-Patterns
The 14 blacklisted anti-patterns in `.agents/skills/compliance_gate/references/anti_patterns.md` are zero-tolerance violations causing immediate reversion.

### 5. Deterministic Execution
Simulate `temperature=0.0` reasoning. Avoid speculative language ("probably", "presumably", "looks correct"). Rely on deterministic verification.

### 6. Evidence Gate Enforcement
Every claim of completion, fixing, or testing MUST include actual terminal output showing test counts, git diffs, or diff matches.

### 7. Hub-Spoke Model Integrity, Shared Atomic Corpus Resolution, & Step-1 Discovery (`SGC-09`)
`Typikon Coded` is the Stage 4 Central Liturgical Logic Hub & Cross-Spoke Event Bus:
1. **Dynamic Multi-Witness Resolution**: Never hardcode translation strings or raw text in the engine. Resolve dynamically via `engine/text_db.py`, the 5-Shard Shared Atomic Corpus (`01..05_*.json`), Two-Tier Backbone (`00_service_books_backbone.json`), and Witness Coordinate Cube (`../Shared_Lexicon/atomic_corpus/06_witness_coordinate_cube_index.json`), verified via `atomic_corpus_resolver.py`.
2. **Step-1 Verified-Absence Law (`SGC-09`)**: Before asserting any liturgical text, chant, *podoben* model, codicological section, recording, or `.mscz` transcription is absent or unindexed, you MUST in the current session: (a) run `py "../Shared_Lexicon/query_witness_cube.py"`, (b) read `100%` of inspected catalog `.md` sidecars through `EOF` including JSON footers, and (c) inspect `../reports/musescore_master_inventory.json` (read-only `.mscz` masters per §4) and `../reports/ecosystem_step1_radar.json`.
3. **Collision-Free Spoke Status & Per-Spoke Dispatch (§7)**: Spoke handoffs enter via `Data/Inbox/` and are validated read-only by `scripts/audit_inbox_handoffs.py`. Publish Hub status exclusively to `Data/Inbox/spoke_status/typikon_coded.json` and dispatches to `Data/Inbox/cross_spoke_dispatch/<spoke_slug>_queue.json` (preserving foreign-spoke items). Never write directly to write-locked `../GLOBAL_ECOSYSTEM_STATE.md`.

### 8. UGCC Terminology Compliance
Use standardized UGCC terminology mapped to Royal Doors standards in `.agents/skills/typikon_canonical_auditor/references/liturgical_authority.md`.

### 9. Context Dilution Defense & Epistemic Continuity (`SGC-08a`)
Every 10 turns, stop and re-read this file to realign context. After any compaction, server restart, or model switch, inspect `transcript_full.jsonl` before claiming missing context.

### 10. Code Safety & UTF-8 Enforcement
Always specify `encoding='utf-8'` in all file operations. Never hardcode absolute paths in source code; resolve dynamically relative to project root.

### 11. Progressive-Disclosure Pre-Flight Checklist (Before ANY Code Change)
0. **Zero Auto-Execution, Pure `Gemini 4 Neon` Model/Cache Gate (`EXEC-GATE-01..03`), & CAPC `90K/15m` Guard**: Never auto-execute after `/grill-me`, `ask_question`, `/plan`, or diagnostic Q&A without explicit approval; present a concise **Model & Cache Gate** using **Pure `Gemini 4 Neon`** routing (`Plan: High/xHigh` -> `Run: Low` [`deterministic`] / `Medium` [`standard`] / `High` [`deep`]; `Carbon`/`Hydrogen` retired; `_brain/EPOCH_PIN.json`: `coordinator_model_id="gemini-4-neon-high"`, `pinned_model_id="gemini-4-neon-medium"`, `zero_ui_dropdown_switching=true`, `subagent_dispatch_model="inherit"`), enforce the **CAPC `90K/15m` KV-cache guard** (warm `/compact` only at `>= 140K` tokens & `< 10m` idle; ban cold `/compact` at `>= 90K` tokens & `>= 15m` idle — rotate via `compact_handoff.md`), keep root `.antigravityignore` active for IDE indexing hygiene, and **STOP** (see `compliance_gate/references/agent_compliance.md`).
Once approved, before editing/creating workspace files:
1. Read `.agents/AGENTS.md`, `.agents/STATE.md`, `.agents/skills/compliance_gate/references/project_facts.md`, and `.agents/skills/compliance_gate/references/anti_patterns.md`.
2. When modifying `engine/`, `digest/`, or `json_db/`, load `.agents/skills/typikon_canonical_auditor/references/learnings.md`.
3. Cite at least ONE relevant rule and run `$env:PYTHONPATH="." ; $env:PAGER="cat" ; .venv\Scripts\python.exe -m pytest tests/test_session_compliance.py --verbose`.

### 12. Post-Flight Checklist & Handoff (After ANY Code Change)
Before concluding:
1. Run `$env:PAGER="cat"; git --no-pager diff --stat HEAD` and paste output.
2. Run compliance, ecosystem integrity, and full tests, pasting counts:
   `$env:PYTHONPATH="." ; $env:PAGER="cat" ; .venv\Scripts\python.exe -m pytest tests/test_session_compliance.py --verbose`
   `$env:PAGER="cat" ; .venv\Scripts\python.exe "../scripts/verify_ecosystem_integrity.py" --spoke "Typikon Coded"`
   `$env:PYTHONPATH="." ; $env:PAGER="cat" ; .venv\Scripts\python.exe -m pytest --ignore=tests/test_ui_readability.py --verbose`
3. If digest generator changed, generate the digest and paste output.
4. Copy session planning files (`implementation_plan.md`, `task.md`, `walkthrough.md`) to `docs/historical_artifacts/session_history/<date>/` (keeping core `.agents/` + `_brain/` `<= 250 KB`).
5. State: "X tests pass, Y tests fail, Z files changed."
