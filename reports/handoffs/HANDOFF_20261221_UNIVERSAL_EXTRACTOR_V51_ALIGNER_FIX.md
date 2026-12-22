# Stage-1 -> Stage-6 Handoff: `universal_corpus_extractor.py` `v5.1.0` Section-Anchored Aligner & ID-Stability Spec

- **Generated (UTC)**: `2026-12-22T00:07:08.423960+00:00`
- **Originating Spoke**: `Typikon Coded` (Stage 1 / Plan P1)
- **Consuming Stage**: `Translation` Stage 6 (Plan P2 Track A — `2010_lviv_typikon` `v5.1.0` + Monument-0-scoped extractor upgrade) & Future Legacy-Monument Remediation Epoch
- **Audit Evidence**: `reports/audit_results/cross_monument_translation_audit.json` & `reports/audit_results/cross_monument_translation_audit.md`

## 1. Verified Root-Cause Forensics (`Translation/scripts/universal_corpus_extractor.py`)

1. **Single-Language Anchor Classifier (`L1893`)**: `classify_alignment_anchor(txt, is_slavonic: bool)` treats all source languages as Church Slavonic (`пѣснь`, `гласъ`), failing on Ukrainian (`uk`), Russian (`ru`), Polytonic Greek (`grc`), and Latin (`la`).
2. **UGCC Terminology Blindspot (`L2012`)**: English `role_tag` matches `"heirmos"` only, ignoring canonical UGCC `"irmos"`.
3. **Unbounded Permissive Needleman-Wunsch (`L2052`, `L2104`)**: `BODY+BODY` scores `+28` (+10 length bonus) vs. gap penalty `-12`, causing silent wrong-pair `NW_DIRECT` emissions whenever source/English block counts differ by `>= 1`.
4. **Proportional Window Drift (`L3270`)**: Large synthetic part-leaves (`len(e) > 60 and len(s) > 30`) slice proportional `win_e = 28` windows (`int((start_e / n_e) * n_s) - 6`), locking early paragraph-count drift into permanent cascading misalignment.
5. **Cross-Spoke `02l` ID Breakage**: `2486 / 8165` (`30.45%`) non-`POD.*` IDs in `02l_monument_ceremonial_index.json` fail to resolve against `v5.0.0` corpora because `v5.0.0` regenerated `physical_unit_id` suffixes without a migration map.

## 2. Concrete `v5.1.0` Section-Anchored Aligner & ID-Stability Contract (For Stage 6 Track A)

1. **Hard Structural Synchronization Barriers**: Partition each leaf/part on Markdown headings (`#`/`##`/`###`), numbered rubric/section markers (`§`, `1.2.3`, `Глава`, `Частина`, `Caput`, `Ode 1..9`), and physical folio/page tags BEFORE running local NW DP so a paragraph delta in Section A can never slip into Section B.
2. **5-Language Anchor Classifier (`source_language: str`)**: Replace `is_slavonic: bool` with language-aware normalization (`cu`, `uk`, `ru`, `grc`, `la`) and accept both UGCC `irmos/irmoi` and legacy `heirmos/heirmoi` during role-tag matching.
3. **Mismatch Rejection & Bounded `1:K` / `K:1` Merge-Split**: Require positive bilingual anchor/numeral or structural-barrier support when lengths diverge; never emit `NW_DIRECT` when `S1_ANCHOR_MISMATCH` + `S4_ADJACENT_SHIFT_PROOF` indicate a `±1..3` neighbor is a strictly better match.
4. **Deterministic `physical_unit_id` Stability & Migration Map**: Emit `physical_unit_id_migration_map.json` alongside every `v5.1.0` corpus whenever unit numbering changes, and preserve stable section-keyed prefixes so `Typikon Coded` `02l_monument_ceremonial_index.json` and `Shared_Lexicon` shards stay `100%` referentially intact (`0` dangling IDs).
5. **Mandatory Post-Extraction CI Gate (Gate 9 in `verify_publication_edition.py`)**:
   - `UNALIGNED <= 5.0%` on Monument 0 (`2010_lviv_typikon`).
   - `S4_ADJACENT_SHIFT_PROOF` contiguous shifted runs (`>= 3` consecutive units) == `0`.
   - `0` dangling `02l_monument_ceremonial_index.json` references after `Stage 7b` sync.
   - `0` non-UGCC `"Heirmos"`/`"Tropar"`/`"Kondak"` terms in newly translated `2010_lviv_typikon` English files.

## 3. Non-`2010_lviv_typikon` Remediation Queue Breakdown (Staged Advisories Only — Out of Scope for Stage 6)

- **`ALIGNER_ONLY_FIX` (`32` monuments — `$0` re-translation, fixable by `v5.1.0` aligner rerun)**:
  `1491_krakow_fiol_horologion`, `1491_krakow_fiol_octoechos`, `1600s_prykarpattia_ms_octoechos`, `1604_striatyn_balaban_liturgikon`, `1617_kyiv_kopystensky_horologion`, `1629_kyiv_octoechos`, `1630_lviv_octoechos`, `1640_kyiv_triodion`, `1642_lviv_slozka_pentecostarion`, `1716_kyiv_marian_canons_octoechos`, `1738_univ_festal_offices`, `1741_pochaiv_festal_offices`, `1757_pochaiv_festal_offices`, `1761_pochaiv_minea_01_sep`, `1761_pochaiv_minea_03_nov`, `1761_pochaiv_minea_04_dec`, `1761_pochaiv_minea_05_jan`, `1761_pochaiv_minea_06_feb`, `1761_pochaiv_minea_10_jun`, `1761_pochaiv_minea_11_jul`, `1761_pochaiv_minea_12_aug`, `1763_kyiv_caves_fathers_services`, `1773_pochaiv_general_menaion`, `1785_kyiv_caves_fathers_services`, `1852_doskovsky_typikon`, `1888_violakis_typikon`, `1891_lviv_synod`, `1895_dmitrievsky_vol1`, `1899_dolnytsky_typikon`, `1905_lviv_nativity_theophany`, `1906_lviv_triodion_lenten`, `1907_lviv_pentecostarion`
- **`NEEDS_UPSTREAM_RETRANSLATION` (`4` monuments — requires English completeness repair before `v5.1.0`)**:
  `1606_striatyn_balaban_trebnyk`, `1895_lviv_octoechos`, `1901_mikita_typikon`, `1910_skaballanovich_typikon`
- **`UNEXTRACTED` (`1` monuments)**:
  `1714_chernihiv_communion_rule`
- **Aggregate Non-`2010_lviv` Drift Baseline**: `23,110 / 211,742` (`10.91%`) `UNALIGNED`, `10,100 / 148,499` (`6.8%`) `S4_ADJACENT_SHIFT_PROOF`, `142` contiguous shifted runs `>= 3`.
