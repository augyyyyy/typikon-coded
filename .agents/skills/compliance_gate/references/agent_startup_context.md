# Agent Startup Context

Welcome. You are working on the **Typikon Coded** project. This file is your hot-load briefing document, designed to give you instant context on startup without needing to parse the full documentation suite.

## ⛔ MANDATORY: Read Compliance Protocol FIRST

> [!CAUTION]
> Before reading anything else, open and read **`AGENT_COMPLIANCE.md`** in this directory. It contains mandatory behavioral rules that govern how you communicate, report progress, and handle uncertainty. Multiple AI agents have destroyed work on this project by violating these rules. The file includes a Hall of Shame with exact quotes from past failures — study them.

**Also read** (in this order):
1. `.agents/AGENTS.md` & `.agents/STATE.md` — Agent operational rules + live 6-Tier state
2. `.agents/skills/anti_hallucination_gate/references/anti_patterns.md` & `.agents/skills/compliance_gate/references/project_facts.md` — 14 anti-patterns + authoritative codebase baseline
3. `.agents/skills/rubric_compliance_checker/references/learnings.md` — Progressive-disclosure deep encyclopedic memory (loaded when editing `engine/`, `digest/`, or `json_db/`)

## Project Architecture
This is a purely headless Python logic engine that models the **Ruthenian Recension** of the Byzantine Typikon (using the **2010 Lviv Typikon** and **1899 Dolnytsky Typikon** for variable content and the **Ordo Celebrationis 1944/1996** for service choreography).

There are 3 layers to the engine:
1. `01*_struct_*.json`: The Skeletons (defining slots for a service).
2. `02*_logic_*.json`: The Logic Trees (defining how to populate those slots).
3. `03_assets_map.json`: The Map (pointing logical keys to literal text assets).

## Hierarchy of Authority (NON-NEGOTIABLE)

When resolving any rubrical question, follow this strict precedence:

| Rank | Source | Scope | Location |
|------|--------|-------|----------|
| **1** | **Ordo Celebrationis (1944/1996)** | Physical choreography of all services (Vespers, Matins, Liturgy, Presanctified): door/curtain states, censing paths, vestment sequences, clergy positions, bow types, hand positions | `Data/Service Books/Typikon/Ordo/Ordo_Celebrationis_1996_CLEAN.md` |
| **2** | **2010 Lviv Typikon & Dolnytsky Typikon Parts II–V** | Variable textual content: which troparia, kontakia, readings, tones to select for a given day | `Data/Service Books/Typikon/` |
| **3** | **Ruthenian Liturgicon (1942/1989/2006)** | Exact prayer texts, English terminology standards | `Data/Service Books/Liturgicon/` |
| **4** | **Dolnytsky Part I** | Historical supplement ONLY — valid *only insofar as it agrees with or supplements the Ordo*. It is **superseded** by the Ordo for all choreographic matters. | `Data/Service Books/Typikon/dolnytsky_appendix.txt` |

**Rule**: If the Ordo and Dolnytsky disagree on a physical rubric (e.g., when to open/close doors, how to cense, clergy movement), the **Ordo always wins**. Dolnytsky Part 1 is a historical document; the Ordo is the codified canonical standard promulgated by the Sacred Congregation.

## Your Immediate Context
- **Active State Ledger**: Review `.agents/STATE.md` to see the current project state and recent spoke ingestions.
- **Current Project State**: The Hub (`Typikon Coded`) is conceptually **100% complete** regarding core logic, service structures (including Small Vespers and Great Compline), digest formatting, and 41-monument corpus indexing.
- **The Hub and Spoke Ecosystem**: `Typikon Coded` operates as the central "Hub". External "Spokes" (`Translation`, `Kyivan Musicology`, `Liturgical Aggregator`, `Academics`) drop formatted JSON deliverables into `Data/Inbox/`.
- **Baseline Reference Metrics (Subject to Dynamic Verification)**:
  > [!WARNING]
  > The metrics below are historical baselines. Never cite these numbers in progress reports or plans without running verification commands (e.g., `pytest` or `grep`) to check the active codebase state, as hardcoded metrics naturally drift.
  - **233** `resolve_` methods defined in the engine (Verify: count methods in `engine/`).
  - **83** unique resolvers referenced by JSON struct files.
  - **1,480+ tests** passing cleanly in the pytest suite (Verify: run `.venv\Scripts\python.exe -m pytest --ignore=tests/test_ui_readability.py`).
  - **100% Part III Completeness**: Configured all 26 Menaion calendar and override dates from Part III of the master Dolnytsky Typikon across the monthly JSON logic files.
  - **Floating Sunday Fathers**: Mapped the Sunday of the Fathers of the 7th Ecumenical Council (October 11) using the dynamic floating rule `sunday_fathers_seventh_council` mapping to the closest Sunday within October 8–14.
  - **Formatting & Citation Standards**: Styled "Say the Black, Do the Red" rubrics, gold border blockquotes, pill badges for vestments/fasting, and tooltipped citations.
  - **Liturgical Sourcing & Prefixes**: Dynamic prokeimena retrieval from Horologion JSONs, gendered saint sessional prefixes, and `include_ceremonial` digest pruning.
  - **Backend-Driven UI Classification**: Classifications, badges, and categories are centralized in the backend (`engine/calendar.py`), which the cantor dashboard frontend consumes directly.
  - **Sunday Override Precedence**: On Sundays with a Vigil/Polyeleos commemoration, the engine combines Sunday resurrectional readings with the saint's overridden readings sequentially.
  - **Apostles' Fast Fasting Logic**: Configured the fasting window (Monday after All Saints until June 28) with Lviv Synod fasting rules.
  - **Exceptions**: Daily Compline and Midnight Office (plus static Liturgy elements) are suppressed in the digest quick-reference format for normal weekdays with simple services (rank >= 4) per canonical quick-reference formatting rules (note: external human-authored digest PDFs are rejected per Master Rule 3; the sole rubric authority is the **2010 Lviv Typikon**).
  - **Context Window & Native Gemini Mandate (`GLOBAL_SYSTEM_RULES.md` §3)**: Every 10 turns, re-read `.agents/AGENTS.md` to prevent context dilution. Third-party LLM APIs (`DEEPSEEK_API_KEY`, OpenAI, Anthropic) are strictly banned across the ecosystem.

## The Cold Storage Documentation
All heavy architectural documentation, deep audits, and gap reports have been archived into `docs/` and `reports/`. **Do not store session history or heavy audits inside `.agents/` (which must remain `< 250 KB` combined with `_brain/`).**

If you need to research a specific rule or find a past audit, look in:
- `docs/master_unimplemented_roadmap.md`: Inventory of historically abandoned/decoupled plans (Pyodide Wasm, MEI, CS Translation, Yasinovsky).
- `.agents/skills/terminology_enforcer/references/authoritative_sourcing_assessment.md`: Audit of canonical sources, UGCC terminology, and visual aesthetics standards.
- `docs/historical_artifacts/legacy_brain_control/`: Archived historical architecture, audit, and knowledge documents.
- `docs/ARCHITECTURE.md` & `docs/MASTER_FEATURE_STATUS.md`: System design rules and feature status.
- `reports/audits/FORENSIC_AUDIT_REPORT.md`: Comprehensive forensic audit ledger.


## Session Handoff & Artifact Archiving
When you complete a major body of work, the planning artifacts you generate (like `implementation_plan.md`, `task.md`, and `walkthrough.md`) are created in your ephemeral `.gemini/` app-data directory. Because these get "resolved" and lost between sessions, **you must copy your final artifacts into the project repository** before concluding your session:
- Copy your current conversation's `implementation_plan.md`, `task.md`, and `walkthrough.md` into `docs/historical_artifacts/session_history/<date>/` (never into `.agents/`).

Use `docs/MASTER_FEATURE_STATUS.md` and `.agents/STATE.md` for the most up-to-date triage of Started, Completed, and Abandoned features.
