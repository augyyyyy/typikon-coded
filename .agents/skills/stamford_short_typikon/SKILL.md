---
name: Stamford Short Typikon
description: Deterministically compiles worship-ready Markdown booklets (_Propers.md and linear _Full.md) exclusively from the 2014 Stamford Divine Office ("4. Short Typicon") via scripts/compile_stamford_office.py for natural-language prose requests.
---
## Trigger Conditions
Activate **only** when the user's prose explicitly requests a **Stamford**, **Stamford Divine Office**, or **"short typikon" / "Short Typicon"** service, booklet, or propers sheet.
- **Strict Scope Isolation**: Never invoke this skill for general liturgical requests that do not mention Stamford or the Short Typicon; the default workspace authority remains the **2010 Lviv Typikon** (`RuthenianEngine` / `typikon_digest_generator.py`).

## Turn-1 Deterministic Prose-Routing Procedure
Never generate, transcribe, or paste liturgical prayer text in chat or terminal stdout. Always transform local files deterministically on Turn 1 using `scripts/compile_stamford_office.py`:

1. **Resolve Target Date (`--date YYYY-MM-DD`)**:
   - Convert natural-language dates (*"today"*, *"this Sunday"*, *"St. Nicholas 2026"*, *"Pascha 2027"*) to ISO `YYYY-MM-DD`.
   - **Vespers Disambiguation**: By default, `--date YYYY-MM-DD --service vespers` compiles Eve Vespers *for* liturgical day `YYYY-MM-DD`. Pass `--civil-evening` **only** when prose explicitly specifies a civil evening (*"Sunday evening Vespers"*, *"Vespers tonight"*, *"Friday night Compline"*), shifting evening offices to `YYYY-MM-DD + 1`.

2. **Select Service (`--service`)**:
   - Unqualified date/feast -> `daily-office` (compiles Eve Vespers + Matins + Hours 1/3/6/9 + Short Typicon Liturgy Hymn Summary, or seasonal Great Fast / Holy Week / Pascha bundle).
   - Explicit office -> `vespers`, `matins`, `hours`, `hour-1`, `hour-3`, `hour-6`, `hour-9`, `royal-hours`, `paschal-hours`, `typica`, `small-compline`, `great-compline`, `nocturn`, `liturgy-propers`, `passion-matins`, `shroud-vespers`, `jerusalem-matins`, `paschal-matins`, `kneeling-vespers`, `matins-with-prostrations`, `te-deum`, `supplication`, or `panakhyda`.

3. **Select Output Mode (`--mode`)**:
   - Unqualified -> `both` (writes both `_Propers.md` and linear countdown-interleaved `_Full.md`).
   - Explicit *"propers"* / *"variables only"* -> `propers`.
   - Explicit *"full"* / *"complete booklet"* -> `full`.

4. **Apply Optional Parish Policy Flags (Only When Requested)**:
   - `--patron` (Short Typicon Case 4 temple patron: Festal Prokimenon & Gospel at Sunday Matins)
   - `--paschalion julian` (default: `gregorian`)
   - `--no-palamas` (omit 2014 Appendix St. Gregory Palamas on 2nd Sunday of Lent)
   - `--eucharist-on-sunday` (move Holy Eucharist from Thursday `+60` to Sunday `+63`)
   - `--christ-the-king {october,fifth-before-nativity,off}` (default: `october`)
   - `--western-feasts {on,off}` (default: `on`)

5. **Execute CLI Compiler**:
   ```powershell
   $env:PYTHONPATH="." ; .venv\Scripts\python.exe scripts/compile_stamford_office.py --date <YYYY-MM-DD> --service <service> --mode <mode>
   ```

## Response & Verification Checklist
- Confirm `ellipsis_count == 0` for every file in the JSON stdout receipt.
- Present clickable forward-slash Markdown file links built from each output's `absolute_path`.
- Summarize the JSON receipt (`liturgical_date`, `commemoration`, `short_typicon_case`, `tone`, `eothinon`, and any `editorial_notes` such as verbatim `(name)` placeholders or singular Common rubrics) without quoting prayer text in chat.
