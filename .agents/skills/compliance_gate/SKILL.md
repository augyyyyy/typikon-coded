---
name: Compliance Gate
description: Enforces session-level compliance, pre-flight checklist verification, and recovery from compliance test failures.
---
## Trigger Conditions
Activated at the beginning of all turns before workspace edits and during the post-flight handoff phase.

## Progressive-Disclosure References
- [project_facts.md](references/project_facts.md) — Verified codebase, recension, monument, and 5-shard corpus metrics.
- [agent_compliance.md](references/agent_compliance.md) — Honesty Protocol, Evidence Gate, and historical failure post-mortems.
- [agent_startup_context.md](references/agent_startup_context.md) — Architecture and canonical Hierarchy of Authority briefing.

## Step-by-Step Procedure

### 1. Gate 1: Progressive-Disclosure Pre-Flight
1. Before modifying any workspace file, read lean core governance (`~22 KB`): `.agents/AGENTS.md`, `.agents/STATE.md`, [project_facts.md](references/project_facts.md), and `../anti_hallucination_gate/references/anti_patterns.md`.
2. When editing `engine/`, `digest/`, or `json_db/` logic, also load `../rubric_compliance_checker/references/learnings.md`.
3. State in the active conversation which rules apply to the current task.
4. Execute the session compliance check:
   ```powershell
   $env:PYTHONPATH="." ; $env:PAGER="cat" ; .venv\Scripts\python.exe -m pytest tests/test_session_compliance.py --verbose
   ```

### 2. Gate 2: In-Task Safety
1. Always bypass terminal pagers via `$env:PAGER="cat"` and `git --no-pager`.
2. Never emit banned phrases without accompanying command/test evidence.

### 3. Gate 3: Post-Flight Handoff
1. Print diff statistics: `$env:PAGER="cat"; git --no-pager diff --stat HEAD`.
2. Run compliance, spoke Gate 1–6 integrity, and full regression suites:
   ```powershell
   $env:PYTHONPATH="." ; $env:PAGER="cat" ; .venv\Scripts\python.exe -m pytest tests/test_session_compliance.py --verbose
   $env:PAGER="cat" ; .venv\Scripts\python.exe "../scripts/verify_ecosystem_integrity.py" --spoke "Typikon Coded"
   $env:PYTHONPATH="." ; $env:PAGER="cat" ; .venv\Scripts\python.exe -m pytest --ignore=tests/test_ui_readability.py --verbose
   ```
3. Archive session planning artifacts to `docs/historical_artifacts/session_history/<date>/` (keeping core `.agents/ + _brain/ <= 250 KB`).
4. State: "X tests pass, Y tests fail, Z files changed."

## Recovery Protocol
If `tests/test_session_compliance.py` fails, inspect the reported line in `transcript_full.jsonl` / `transcript.jsonl`, remediate the missing checklist, verification command, or pager flag, and re-run `pytest`.
