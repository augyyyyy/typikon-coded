# Stamford Short Typikon Package Architecture

The 2014 Stamford Divine Office ("4. Short Typicon") sidecar compiler lives in `scripts/compile_stamford_office.py` and the 5-module package `scripts/stamford_short_typikon/` (strictly isolated from `engine/` and `digest/`).

## 1. Module Map (`scripts/stamford_short_typikon/` + `compile_stamford_office.py`)

| Module | Role & Exports |
| :--- | :--- |
| `scripts/compile_stamford_office.py` | CLI entrypoint (`build_arg_parser()`, `main()`, `SUPPORTED_SERVICES`, `--dry-run` preflight JSON receipt, file-to-file compilation into `reports/digests/generated_digests/`). |
| `scripts/stamford_short_typikon/__init__.py` | Package facade exporting `StamfordPolicyOptions` and `StamfordShortTypikonCompiler` (imports `assembler.py`, `corpus_loader.py`, `paschalion_math.py`, and `short_typicon_rules.py`). |
| `scripts/stamford_short_typikon/assembler.py` | Active `__init__.py`-imported booklet assembler mixin rendering `_Propers.md` and linear countdown-interleaved `_Full.md` outputs with zero ellipsis truncation (`ellipsis_count == 0`). |
| `scripts/stamford_short_typikon/corpus_loader.py` | Loads verbatim diplomatic text from `Data/Service Books/Recensions/Stamford Divine Office/JSON/assets/` (`14` JSON files, `2,848` populated content keys / `2,854` entries) without mutating source JSONs. |
| `scripts/stamford_short_typikon/paschalion_math.py` | Computes Gregorian and Julian Pascha dates, Pentecostarion/Triodion offsets, Tone of the Week, and Eothinon cycle for any target `date`. |
| `scripts/stamford_short_typikon/short_typicon_rules.py` | Implements Short Typicon Cases 1–4, Great Fast / Holy Week / Pascha service selection, civil-evening Vespers shifts, and parish policy flags (`--patron`, `--no-palamas`, `--eucharist-on-sunday`, `--christ-the-king`, `--western-feasts`). |

## 2. Invariants & Verification
- **Strict Scope Isolation**: `scripts/stamford_short_typikon/` never imports `RuthenianEngine` or `TypikonDigestGenerator`, and never modifies `Royal Doors` or `Shared_Lexicon` shards.
- **Zero Chat Prayer Text**: `compile_stamford_office.py` emits only structural metadata JSON to stdout (`liturgical_date`, `commemoration`, `short_typicon_case`, `tone`, `eothinon`, `ellipsis_count`, `absolute_path`, `editorial_notes`).
- **Verification**:
  ```powershell
  $env:PYTHONPATH="." ; .venv\Scripts\python.exe scripts/compile_stamford_office.py --date 2026-12-06 --service daily-office --mode both --dry-run
  $env:PYTHONPATH="." ; .venv\Scripts\python.exe -m pytest tests/infra/test_stamford_short_typikon.py -q --tb=short
  ```
