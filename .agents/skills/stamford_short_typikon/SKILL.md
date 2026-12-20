---
name: Stamford Short Typikon
description: Deterministically compiles worship-ready Markdown booklets (_Propers.md and linear _Full.md) exclusively from the 2014 Stamford Divine Office ("4. Short Typicon") via scripts/compile_stamford_office.py for natural-language prose requests.
---
## Trigger Conditions
Activate **only** when the user's prose explicitly requests a **Stamford**, **Stamford Divine Office**, or **"short typikon" / "Short Typicon"** service, booklet, or propers sheet.
- **Strict Scope Isolation**: Never invoke this skill for general liturgical requests that do not mention Stamford or the Short Typicon; the default workspace authority remains the **2010 Lviv Typikon** (`RuthenianEngine` / `typikon_digest_generator.py`).

## Progressive-Disclosure References
- [short_typicon_cases_and_services.md](references/short_typicon_cases_and_services.md) — 25 supported `--service` slugs, Short Typicon Cases 1–4, date/evening disambiguation, and parish policy flags.
- [stamford_package_architecture.md](references/stamford_package_architecture.md) — 5-module `scripts/stamford_short_typikon/` package map (`__init__.py`, `assembler.py`, `corpus_loader.py`, `paschalion_math.py`, `short_typicon_rules.py`) and `compile_stamford_office.py`.

## Turn-1 Deterministic Prose-Routing Procedure
Never generate, transcribe, or paste liturgical prayer text in chat or terminal stdout. Transform local files deterministically on Turn 1 using `scripts/compile_stamford_office.py`:

1. **Resolve Target Date (`--date YYYY-MM-DD`)**: Convert natural-language dates to ISO `YYYY-MM-DD`. By default, `--service vespers` compiles Eve Vespers *for* liturgical day `YYYY-MM-DD`; pass `--civil-evening` only when prose specifies a civil evening.
2. **Select Service (`--service`) & Mode (`--mode`)**: Unqualified date/feast -> `daily-office`; explicit office -> any of the 25 supported slugs in [short_typicon_cases_and_services.md](references/short_typicon_cases_and_services.md). Unqualified mode -> `both` (`_Propers.md` + `_Full.md`).
3. **Apply Parish Policy Flags (Only When Requested)**: `--patron`, `--paschalion julian`, `--no-palamas`, `--eucharist-on-sunday`, `--christ-the-king`, `--western-feasts`.
4. **Execute CLI Compiler** (or `--dry-run` for preflight receipt):
   ```powershell
   $env:PYTHONPATH="." ; .venv\Scripts\python.exe scripts/compile_stamford_office.py --date <YYYY-MM-DD> --service <service> --mode <mode>
   ```

## Response & Verification Checklist
- Confirm `ellipsis_count == 0` for every file in the JSON stdout receipt.
- Present clickable forward-slash Markdown file links from each output's `absolute_path`.
- Summarize `liturgical_date`, `commemoration`, `short_typicon_case`, `tone`, `eothinon`, and `editorial_notes` without quoting prayer text in chat.
