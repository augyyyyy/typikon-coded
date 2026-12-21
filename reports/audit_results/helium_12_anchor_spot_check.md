# Post-Wave-2 `Helium 365+35` 12-Anchor Human Spot-Check Pack (`HD-08` / `G4`)

> **Oracle Status:** `CHARACTERIZATION_BASELINE` (Locked per `G4` / `HD-08` — **DO NOT** promote to `NORMATIVE_GOLDEN` until explicit human spot-check sign-off below)  
> **Generated (UTC):** `2026-12-21T18:57:12Z`  
> **Baseline Artifact:** [`reports/audit_results/helium_365_35_characterization_baseline.json`](helium_365_35_characterization_baseline.json)  
> **Baseline SHA-256:** `f425ee9bb96e7c7a3dae885d1a035ea4850240dc656c5e4c770d9ab57baf98fd`  
> **Authority Standard:** `2010 Lviv Typikon` (Isidor Dolnytsky, Parts I–V) + `1996 Ordo Celebrationis` (`Rubrics/*.md` & `Data/Service Books/Typikon/readable_parts/Final_Dolnytsky_*.md`)

---

## 1. Post-Wave-2 `Helium 365+35` Live Sweep Receipt

Executed via `scripts/run_helium_365_35_sweep.py` after Wave 2 (`DO-06..DO-11`) and the Stage 6 `great_matins_simple -> great_matins` alias remediation in `engine/generation.py` (which eliminated the single `2026-02-21` St. Theodore Saturday structure-lookup error exposed by Stage 5's `G2` sanitizer removal):

| Gate / Metric | Verified Value | Acceptance Threshold | Status |
| :--- | :--- | :--- | :---: |
| **Unique Dates Swept (`365 + 35×8 + 10` boundary)** | `651 / 651` | `651 / 651` | PASS |
| **HTTP `/api/resolve` Errors** | `0 / 651` | `0` | PASS |
| **Oracle Parity Violations (`compare_http_resolve_payload`)** | `0 / 651` (`0` total violations) | `0` | PASS |
| **Playwright Chromium DOM Checks (`24`-date matrix)** | `24 / 24` (`0` page errors, `0` console errors) | `24 / 24` | PASS |
| **Live Server `PeakWorkingSet` RAM** | `219.27 MB` (`176.00 MB` final WS) | `<= 450.0 MB` | PASS |
| **HTTP `/api/resolve` Latency Distribution** | `p50=155.25 ms`, `p95=211.90 ms`, `p99=232.82 ms`, `max=246.18 ms` | `p95 <= 500.0 ms` | PASS |
| **Wall Clock Duration** | `117.34 s` | — | RECORDED |
| **Corpus Mode (`healthz`)** | `STANDALONE_GIT_TRACKED` | `STANDALONE_GIT_TRACKED` | PASS |
| **Oracle Promotion State** | `CHARACTERIZATION_BASELINE` | Held until `HD-08` sign-off | LOCKED (`G4`) |

---

## 2. Summary Matrix of the 12 Canonical Anchors

| # | Anchor Category | Date (2026) | Rank / Tone | `ResolvedDayAST` Service Combination | Katavasia (`katavasia_policy`) | Digest Gaps / `Heirmos` Hits | Digest SHA-16 |
| :---: | :--- | :---: | :---: | :--- | :--- | :---: | :---: |
| **01** | **Pascha** | `2026-04-05` (Sun) | `1` / Tone `1` | `Paschal Vespers + Bright Matins + St. John Chrysostom` | `"The Resurrection Day"` (Tone 1) | `0` / `0` | `abe6617eabc063e9` |
| **02** | **Great Friday** | `2026-04-03` (Fri) | `1` / — | `Passion Burial Vespers + Passion Matins + Aliturgical (No Liturgy)` | `"Triodion Canon Heirmos"` *(see Advisory A2)* | `0` / `0` | `1f3853211226bf60` |
| **03** | **Palm Sunday** | `2026-03-29` (Sun) | `1` / — | `Great Vespers + Great Matins (Separate) + St. John Chrysostom` | `"The springs of the deep were revealed"` (Tone 4) | `0` / `0` | `531d71dd38d19ddd` |
| **04** | **Pentecost** | `2026-05-24` (Sun) | `1` / Tone `7` | `Kneeling Vespers + Great Matins + St. John Chrysostom` | `"Divine"` (Tone 4) | `0` / `0` | `fbde68181b7dd22f` |
| **05** | **Nativity of Our Lord** | `2026-12-25` (Fri) | `1` / Tone `5` | `Vespers (Merged) + Great Matins + St. John Chrysostom` | `"Christ is born"` (Tone 1) | `0` / `0` | `639ff08de46e02b4` |
| **06** | **Theophany of Our Lord** | `2026-01-06` (Tue) | `1` / Tone `5` | `Vespers (Merged) + Great Matins + St. John Chrysostom` | `"The depths"` (Tone 2) | `0` / `0` | `4593e9373c5d63f2` |
| **07** | **Annunciation on Lenten Weekday** | `2026-03-25` (Wed) | `1` / Tone `8` | `All-Night Vigil (Chrysostom Vesperal)` | `"I will open"` (Tone 4) | `0` / `0` | `15c3610838b9a2c3` |
| **08** | **Transfiguration of Our Lord** | `2026-08-06` (Thu) | `1` / Tone `1` | `All-Night Vigil (St. John Chrysostom)` | `"Having traced the Cross"` (Tone 8) | `0` / `0` | `9689326ccd86a40c` |
| **09** | **Dormition of the Theotokos** | `2026-08-15` (Sat) | `1` / Tone `2` | `All-Night Vigil (St. John Chrysostom)` | `"Adorned"` (Tone 1) | `0` / `0` | `0bf2745ffcef8deb` |
| **10** | **Ordinary Sunday w/ Polyeleos/Resurrection** | `2026-10-18` (Sun) | `2` / Tone `4` | `Great Vespers + Great Matins (Separate) + St. John Chrysostom` | `"I will open"` (Tone 4) | `0` / `0` | `1963d18de2e4f163` |
| **11** | **Simple Weekday Afterfeast** | `2026-08-07` (Fri) | `5` / Tone `1` | `Daily Vespers + Daily Matins + St. John Chrysostom` | `"The people of Israel"` (Tone 4, `irmos_last_canon`) | `0` / `0` | `1e68e8aa9dc6724e` |
| **12** | **Temple Feast Collision (St. Nicholas on Sun)** | `2026-12-06` (Sun) | `2` / Tone `3` | `All-Night Vigil (St. John Chrysostom)` *(with `temple_feast_date='12-06'`)* | `"Christ is born"` (Tone 1) | `0` / `0` | `2fd20ef2bf12c858` *(base date)* |

---

## 3. Side-by-Side Verification Against `Rubrics/*.md` & `2010 Lviv Typikon`

### Anchor 01 — Pascha (`2026-04-05`, Sunday, `pascha_offset=0`)
- **Engine / `ResolvedDayAST` Output**:
  - **Title**: `The Resurrection of Our Lord (Pascha)` | **Rank**: `1` | **Tone**: `1`
  - **Service Combination**: `Paschal Vespers + Bright Matins + St. John Chrysostom` (`hours_label: Paschal Hours`, `is_all_night_vigil: false`)
  - **Katavasia**: `katavasia_pascha` — `"The Resurrection Day"` (Tone 1; Pascha to Mid-Pentecost eve)
  - **Vestments / Fasting**: `Bright (Red or gold).` | `fasting_summary`: `""` *(see Advisory A3)*
  - **Ode Interludes**: Ode III: `Sessional of the Feast; glory_both_now_feast_theotokion` *(see Advisory A1)* | Ode VI: `Kontakion of the Feast; Ikos of the Feast`
  - **Sections**: `General Info`, `Vespers`, `Matins`, `Hours`, `Divine Liturgy` (`0` gaps, `0` `Heirmos` hits, `9,920` chars)
  - **Baseline Fingerprint**: `digest_sha256_16=abe6617eabc063e9`, `booklet_sha256_16=4e3e51df111c6ac6`
- **Canonical Citations (`2010 Lviv Typikon` & `Rubrics/*.md`)**:
  - `Rubrics/great_matins.md` (`L1–L100`), `Rubrics/hours.md` (`L1–L109`), `Rubrics/liturgy_chrysostom.md` (`L19–L100`)
  - `Data/Service Books/Typikon/readable_parts/Final_Dolnytsky_part4_triodion.md` §4.2.8 (`L1492`, *Resurrection Matins*) & §4.2.9 (`L1576`, *On the Day of Resurrection in the Evening*)
- **Human Spot-Check**: `[ ] Approved` / `[ ] Needs Follow-Up`

### Anchor 02 — Great Friday (`2026-04-03`, Friday, `pascha_offset=-2`)
- **Engine / `ResolvedDayAST` Output**:
  - **Title**: `Great and Holy Friday` | **Rank**: `1` | **Tone**: `None`
  - **Service Combination**: `Passion Burial Vespers + Passion Matins + Aliturgical (No Liturgy)` (`hours_label: Royal Hours`, `liturgy_type: structure_suppressed`)
  - **Katavasia**: `katavasia_passion_week` — `"Triodion Canon Heirmos"` *(see Advisory A2)*
  - **Vestments / Fasting**: `Dark (Black).` | `Great Friday: Strict fast, complete abstinence from food.`
  - **Ode Interludes**: Ode III: `Sessional of the Feast; glory_both_now_feast_theotokion` *(see Advisory A1)* | Ode VI: `Kontakion of the Feast; Ikos of the Feast`
  - **Sections**: `General Info`, `Vespers`, `Compline`, `Midnight Office`, `Matins`, `Hours` (`0` Divine Liturgy section — canonical aliturgical day; `0` gaps, `0` `Heirmos` hits in digest, `3,940` chars)
  - **Baseline Fingerprint**: `digest_sha256_16=1f3853211226bf60`, `booklet_sha256_16=d5e1c188890fa525`
- **Canonical Citations (`2010 Lviv Typikon` & `Rubrics/*.md`)**:
  - `Rubrics/great_vespers.md` (`L12–L98`), `Rubrics/lenten_matins.md` (`L96`, *Bridegroom/Passion Matins*), `Rubrics/hours.md` (`L109`, *Royal Hours*), `Rubrics/typika.md` (`L92`)
  - `Data/Service Books/Typikon/readable_parts/Final_Dolnytsky_part4_triodion.md` §4.2.5 (`L1278`, *Great Friday*)
- **Human Spot-Check**: `[ ] Approved` / `[ ] Needs Follow-Up`

### Anchor 03 — Palm Sunday (`2026-03-29`, Sunday, `pascha_offset=-7`)
- **Engine / `ResolvedDayAST` Output**:
  - **Title**: `Palm Sunday` | **Rank**: `1` | **Tone**: `None`
  - **Service Combination**: `Great Vespers + Great Matins (Separate) + St. John Chrysostom` (`hours_label: Standard Hours`, `is_all_night_vigil: false`)
  - **Katavasia**: `katavasia_palm_sunday` — `"The springs of the deep were revealed"` (Tone 4)
  - **Vestments / Fasting**: `Bright (Green or gold).` | `Palm Sunday: Fish, oil, and wine permitted.`
  - **Ode Interludes**: Ode III: `Sessional Hymn of Palm Sunday (twice).` | Ode VI: `Kontakion and Ikos of Palm Sunday.`
  - **Sections**: `General Info`, `Vespers` (Small + Great), `Compline`, `Midnight Office`, `Matins`, `Hours`, `Divine Liturgy`, `Synodal Footnotes` (`11` footnotes: `20, 57, 69, 77, 91, 118...`; `0` gaps, `0` `Heirmos` hits, `23,052` chars)
  - **Baseline Fingerprint**: `digest_sha256_16=531d71dd38d19ddd`, `booklet_sha256_16=048f6c63f9e6f091`
- **Canonical Citations (`2010 Lviv Typikon` & `Rubrics/*.md`)**:
  - `Rubrics/great_vespers.md` (`L50–L98`), `Rubrics/great_matins.md` (`L29–L100`), `Rubrics/liturgy_chrysostom.md` (`L33–L100`)
  - `Data/Service Books/Typikon/readable_parts/Final_Dolnytsky_part4_triodion.md` §4.2.2 (`L1102`, *Flower Sunday (Palm Sunday)*)
- **Human Spot-Check**: `[ ] Approved` / `[ ] Needs Follow-Up`

### Anchor 04 — Pentecost (`2026-05-24`, Sunday, `pascha_offset=+49`)
- **Engine / `ResolvedDayAST` Output**:
  - **Title**: `Pentecost (Sunday of the Holy Trinity)` | **Rank**: `1` | **Tone**: `7`
  - **Service Combination**: `Kneeling Vespers + Great Matins + St. John Chrysostom` (`vespers_type: kneeling_vespers`, `hours_label: Standard Hours`)
  - **Katavasia**: `katavasia_pentecost` — `"Divine"` (Tone 4; Pentecost Sunday to Apodosis, Dolnytsky L272)
  - **Vestments / Fasting**: `Bright (Green).` | `Fast-free week, no fasting restrictions.`
  - **Ode Interludes**: Ode III: `Sessional Hymn of Pentecost (twice).` | Ode VI: `Kontakion and Ikos of Pentecost.`
  - **Sections**: `General Info`, `Vespers` (×2), `Compline`, `Midnight Office`, `Matins`, `Hours`, `Divine Liturgy`, `Synodal Footnotes` (`11` footnotes; `0` gaps, `0` `Heirmos` hits, `22,524` chars)
  - **Baseline Fingerprint**: `digest_sha256_16=fbde68181b7dd22f`, `booklet_sha256_16=a1dbc68f96a2d572`
- **Canonical Citations (`2010 Lviv Typikon` & `Rubrics/*.md`)**:
  - `Rubrics/great_vespers.md` (`L16–L98`), `Rubrics/great_matins.md` (`L29–L100`), `Rubrics/liturgy_chrysostom.md` (`L33–L100`)
  - `Data/Service Books/Typikon/readable_parts/Final_Dolnytsky_part4_triodion.md` §4.2.19 (`L2064`, *Sunday of Pentecost*)
- **Human Spot-Check**: `[ ] Approved` / `[ ] Needs Follow-Up`

### Anchor 05 — Nativity of Our Lord (`2026-12-25`, Friday, `pascha_offset=+264`)
- **Engine / `ResolvedDayAST` Output**:
  - **Title**: `NATIVITY OF CHRIST` | **Rank**: `1` | **Tone**: `5`
  - **Service Combination**: `Vespers (Merged) + Great Matins + St. John Chrysostom` (`vespers_type: served_on_eve -> structure_suppressed`, Great Compline + Great Matins + Chrysostom)
  - **Katavasia**: `katavasia_nativity` — `"Christ is born"` (Tone 1; `11/21 – 12/31`)
  - **Vestments / Fasting**: `Bright (White or gold).` | `fasting_summary`: `""` *(see Advisory A3)*
  - **Ode Interludes**: Ode III: `Sessional Hymn of the Nativity (twice).` | Ode VI: `Kontakion and Ikos of the Nativity.`
  - **Sections**: `General Info`, `Compline`, `Matins`, `Hours`, `Divine Liturgy`, `Synodal Footnotes` (`15` footnotes: `6, 20, 21, 57, 69, 77...`; `0` gaps, `0` `Heirmos` hits, `24,295` chars)
  - **Baseline Fingerprint**: `digest_sha256_16=639ff08de46e02b4`, `booklet_sha256_16=a842ad6e2188c59d`
- **Canonical Citations (`2010 Lviv Typikon` & `Rubrics/*.md`)**:
  - `Rubrics/compline.md` (`L74–L109`, *Great Compline*), `Rubrics/great_matins.md` (`L15–L100`), `Rubrics/liturgy_chrysostom.md` (`L33–L100`)
  - `Data/Service Books/Typikon/readable_parts/Final_Dolnytsky_part3_menaion.md` §3.4.8 (`L1092`, *December: Nativity of our Lord Jesus Christ*)
- **Human Spot-Check**: `[ ] Approved` / `[ ] Needs Follow-Up`

### Anchor 06 — Theophany of Our Lord (`2026-01-06`, Tuesday, `pascha_offset=-89`)
- **Engine / `ResolvedDayAST` Output**:
  - **Title**: `HOLY THEOPHANY` | **Rank**: `1` | **Tone**: `5`
  - **Service Combination**: `Vespers (Merged) + Great Matins + St. John Chrysostom` (`vespers_type: served_on_eve -> structure_suppressed`)
  - **Katavasia**: `katavasia_theophany` — `"The depths"` (Tone 2; `1/1 – 1/14`)
  - **Vestments / Fasting**: `Bright (White or gold).` | `fasting_summary`: `""` *(see Advisory A3)*
  - **Ode Interludes**: Ode III: `Sessional Hymn of Theophany (twice).` | Ode VI: `Kontakion and Ikos of Theophany.`
  - **Sections**: `General Info`, `Compline`, `Matins`, `Hours`, `Divine Liturgy`, `Synodal Footnotes` (`13` footnotes), `GREAT SANCTIFICATION OF WATER` (`0` gaps, `0` `Heirmos` hits, `24,569` chars)
  - **Baseline Fingerprint**: `digest_sha256_16=4593e9373c5d63f2`, `booklet_sha256_16=f95eaa72380bc77a`
- **Canonical Citations (`2010 Lviv Typikon` & `Rubrics/*.md`)**:
  - `Rubrics/compline.md` (`L74–L109`), `Rubrics/great_matins.md` (`L15–L100`), `Rubrics/liturgy_chrysostom.md` (`L33–L100`)
  - `Data/Service Books/Typikon/readable_parts/Final_Dolnytsky_part3_menaion.md` §3.5.4 (`L1708`, *January: Holy Theophany*)
- **Human Spot-Check**: `[ ] Approved` / `[ ] Needs Follow-Up`

### Anchor 07 — Annunciation on Lenten Weekday (`2026-03-25`, Wednesday of 6th Week of Lent, `pascha_offset=-11`)
- **Engine / `ResolvedDayAST` Output**:
  - **Title**: `ANNUNCIATION OF THE MOST HOLY VIRGIN MARY` | **Rank**: `1` | **Tone**: `8`
  - **Service Combination**: `All-Night Vigil (Chrysostom Vesperal)` (`vespers_type: great_vespers_vigil`, `matins_type: great_matins`, `liturgy_type: liturgy_chrysostom_vesperal` — correctly overrides Lenten Wednesday Presanctified!)
  - **Katavasia**: `i_will_open_my_mouth` — `"I will open"` (Tone 4; `2/10 – 7/31`)
  - **Vestments / Fasting**: `Bright (Blue or light blue).` | `Fish and wine permitted on the Annunciation.`
  - **Ode Interludes**: Ode III: `Sessional Hymn of the Annunciation (twice).` | Ode VI: `Kontakion and Ikos of the Annunciation.`
  - **Sections**: `General Info`, `Vespers` (×2), `Vesperal Liturgy`, `Matins`, `Hours`, `Synodal Footnotes` (`12` footnotes; `0` gaps, `0` `Heirmos` hits, `26,356` chars)
  - **Baseline Fingerprint**: `digest_sha256_16=15c3610838b9a2c3`, `booklet_sha256_16=6cd25b93a890e3e8`
- **Canonical Citations (`2010 Lviv Typikon` & `Rubrics/*.md`)**:
  - `Rubrics/great_vespers.md` (`L50–L98`), `Rubrics/great_matins.md` (`L29–L100`), `Rubrics/liturgy_chrysostom.md` (`L19–L100`)
  - `Data/Service Books/Typikon/readable_parts/Final_Dolnytsky_part3_menaion.md` §3.7.3 (`L3226`, *March: Annunciation to the Most Holy Theotokos* — Lenten weekday Vesperal Chrysostom rule)
- **Human Spot-Check**: `[ ] Approved` / `[ ] Needs Follow-Up`

### Anchor 08 — Transfiguration of Our Lord (`2026-08-06`, Thursday, `pascha_offset=+123`)
- **Engine / `ResolvedDayAST` Output**:
  - **Title**: `TRANSFIGURATION` | **Rank**: `1` | **Tone**: `1`
  - **Service Combination**: `All-Night Vigil (St. John Chrysostom)` (`is_all_night_vigil: true`, `vespers_type: great_vespers_vigil`, `matins_type: great_matins`, `liturgy_type: liturgy_chrysostom`)
  - **Katavasia**: `katavasia_exaltation` — `"Having traced the Cross"` (Tone 8; `8/1 – 8/6`)
  - **Vestments / Fasting**: `Bright (White or gold).` | `No fasting restrictions.`
  - **Ode Interludes**: Ode III: `Sessional Hymn of the Transfiguration (twice).` | Ode VI: `Kontakion and Ikos of the Transfiguration.`
  - **Sections**: `General Info`, `Vespers` (×2), `Matins`, `Hours`, `Divine Liturgy`, `Synodal Footnotes` (`11` footnotes; `0` gaps, `0` `Heirmos` hits, `24,519` chars)
  - **Baseline Fingerprint**: `digest_sha256_16=9689326ccd86a40c`, `booklet_sha256_16=f2159165eaeac7a6`
- **Canonical Citations (`2010 Lviv Typikon` & `Rubrics/*.md`)**:
  - `Rubrics/great_vespers.md` (`L89`, *The Litiya*), `Rubrics/great_matins.md` (`L45–L100`), `Rubrics/liturgy_chrysostom.md` (`L33–L100`)
  - `Data/Service Books/Typikon/readable_parts/Final_Dolnytsky_part3_menaion.md` §3.12.2 (`L5055`, *August: Transfiguration of the Lord*)
- **Human Spot-Check**: `[ ] Approved` / `[ ] Needs Follow-Up`

### Anchor 09 — Dormition of the Theotokos (`2026-08-15`, Saturday, `pascha_offset=+132`)
- **Engine / `ResolvedDayAST` Output**:
  - **Title**: `DORMITION OF THE MOST HOLY THEOTOKOS` | **Rank**: `1` | **Tone**: `2`
  - **Service Combination**: `All-Night Vigil (St. John Chrysostom)` (`is_all_night_vigil: true`, `vespers_type: great_vespers_vigil`, `matins_type: great_matins`, `liturgy_type: liturgy_chrysostom`)
  - **Katavasia**: `katavasia_dormition` — `"Adorned"` (Tone 1; `8/14 – 8/23`)
  - **Vestments / Fasting**: `Bright (Blue or light blue).` | `No fasting restrictions.`
  - **Ode Interludes**: Ode III: `Sessional Hymn of the Dormition (twice).` | Ode VI: `Kontakion and Ikos of the Dormition.`
  - **Sections**: `General Info`, `Vespers` (×2), `Matins`, `Hours`, `Divine Liturgy`, `Synodal Footnotes` (`12` footnotes; `0` gaps, `0` `Heirmos` hits, `24,745` chars)
  - **Baseline Fingerprint**: `digest_sha256_16=0bf2745ffcef8deb`, `booklet_sha256_16=a118d55fab37d192`
- **Canonical Citations (`2010 Lviv Typikon` & `Rubrics/*.md`)**:
  - `Rubrics/great_vespers.md` (`L89`, *The Litiya*), `Rubrics/great_matins.md` (`L45–L100`), `Rubrics/liturgy_chrysostom.md` (`L33–L100`)
  - `Data/Service Books/Typikon/readable_parts/Final_Dolnytsky_part3_menaion.md` §3.12.3 (`L5061`, *August: Dormition of the Most Holy Theotokos*)
- **Human Spot-Check**: `[ ] Approved` / `[ ] Needs Follow-Up`

### Anchor 10 — Ordinary Sunday with Polyeleos/Resurrection (`2026-10-18`, Sunday — Apostle & Evangelist Luke, `pascha_offset=+196`)
- **Engine / `ResolvedDayAST` Output**:
  - **Title**: `Ap. and Evangelist Luke` | **Rank**: `2` (Polyeleos on Sunday) | **Tone**: `4`
  - **Service Combination (`HD-04` Verified)**: `Great Vespers + Great Matins (Separate) + St. John Chrysostom` (`is_all_night_vigil: false` — never mislabeled as All-Night Vigil!)
  - **Katavasia**: `i_will_open_my_mouth` — `"I will open"` (Tone 4; `9/22 – 11/20`)
  - **Vestments / Fasting**: `Bright (Gold).` | `No fasting restrictions.`
  - **Ode Interludes (`DO-07` Verified)**: Ode III: `Kontakion, Ikos, and Sessional Hymn of Apostle and Evangelist Luke; Glory, Both now: Theotokion from the Menaion.` | Ode VI: `Resurrection Kontakion and Ikos in Tone IV.`
  - **Sections**: `General Info`, `Vespers`, `Compline`, `Midnight Office`, `Matins`, `Hours`, `Divine Liturgy`, `Synodal Footnotes` (`13` footnotes; `0` gaps, `0` `Heirmos` hits, `24,906` chars)
  - **Baseline Fingerprint**: `digest_sha256_16=1963d18de2e4f163`, `booklet_sha256_16=5345b144168559b4`
- **Canonical Citations (`2010 Lviv Typikon` & `Rubrics/*.md`)**:
  - `Rubrics/great_vespers.md` (`L12–L98`), `Rubrics/great_matins.md` (`L45`, *Third Stichology Slot / Polyeleos & Evlogitaria*; `L77`, *Canons & Katavasia*), `Rubrics/liturgy_chrysostom.md` (`L60–L76`)
  - `Data/Service Books/Typikon/readable_parts/Final_Dolnytsky_part2_general_rubrics.md` §2.4 (`L261`, *Saint with Polyeleos on a Sunday*)
- **Human Spot-Check**: `[ ] Approved` / `[ ] Needs Follow-Up`

### Anchor 11 — Simple Weekday Afterfeast (`2026-08-07`, Friday — Afterfeast of Transfiguration, `pascha_offset=+124`)
- **Engine / `ResolvedDayAST` Output**:
  - **Title**: `Saint of the Day (8-7)` (Ven. Martyr Dometius in Afterfeast of Transfiguration) | **Rank**: `5` | **Tone**: `1` | **Period**: `afterfeast`
  - **Service Combination**: `Daily Vespers + Daily Matins + St. John Chrysostom` (`is_all_night_vigil: false`)
  - **Katavasia**: `irmos_last_canon` — `"The people of Israel"` (Tone 4; `is_afterfeast_last_canon: true` — *Irmos of the last canon sung after Odes 3, 6, 8, and 9*)
  - **Vestments / Fasting**: `Bright (White or gold).` | `Oil and wine permitted (afterfeast relaxation).`
  - **Ode Interludes**: Ode III: `Kontakion, Ikos, and Sessional Hymn of Venerable Martyr Dometius; Glory, Both now: Sessional Hymn of the Transfiguration.` | Ode VI: `Kontakion and Ikos of the Transfiguration.`
  - **Sections**: `General Info`, `Vespers`, `Compline`, `Midnight Office`, `Matins`, `Hours`, `Divine Liturgy`, `Synodal Footnotes` (`1` footnote: `174`; `0` gaps, `0` `Heirmos` hits, `14,871` chars)
  - **Baseline Fingerprint**: `digest_sha256_16=1e68e8aa9dc6724e`, `booklet_sha256_16=75690d99b8c7c2db`
- **Canonical Citations (`2010 Lviv Typikon` & `Rubrics/*.md`)**:
  - `Rubrics/daily_vespers.md` (`L46–L96`), `Rubrics/daily_matins.md` (`L55–L92`, *Canons & Katavasia*), `Rubrics/liturgy_chrysostom.md` (`L60–L76`)
  - `Data/Service Books/Typikon/readable_parts/Final_Dolnytsky_part2_general_rubrics.md` (`L25`, *In an Afterfeast*, §2.14)
- **Human Spot-Check**: `[ ] Approved` / `[ ] Needs Follow-Up`

### Anchor 12 — Temple Feast Collision (`2026-12-06`, Sunday — St. Nicholas Temple Feast, `temple_feast_date='12-06'`, `temple_patron='St. Nicholas'`, `temple_type='saint'`)
- **Engine / `ResolvedDayAST` Output**:
  - **Title**: `St. Nicholas the Wonderworker` | **Rank**: `2` (Elevated Vigil/Temple collision on Sunday) | **Tone**: `3`
  - **Service Combination**: `All-Night Vigil (St. John Chrysostom)` (`is_all_night_vigil: true`, `vespers_type: great_vespers_vigil`, `matins_type: great_matins`, `liturgy_type: liturgy_chrysostom`)
  - **Katavasia**: `katavasia_nativity` — `"Christ is born"` (Tone 1; `11/21 – 12/31`)
  - **Vestments / Fasting**: `Bright (Gold).` | `Nativity Fast: Fish, wine, and oil permitted for the feast.`
  - **Ode Interludes**: Ode III: `Kontakion, Ikos, and Sessional Hymn of Hierarch Nicholas the Wonderworker; Glory, Both now: Theotokion from the Menaion.` | Ode VI: `Resurrection Kontakion and Ikos in Tone III.`
  - **Sections**: `General Info`, `Vespers` (×2), `Compline`, `Midnight Office`, `Matins`, `Hours`, `Divine Liturgy`, `Synodal Footnotes` (`14` footnotes: `20, 36, 57, 69...`; `0` gaps, `0` `Heirmos` hits, `25,317` chars)
  - **Base-Date Fingerprint** *(non-temple default sweep)*: `digest_sha256_16=2fd20ef2bf12c858`, `booklet_sha256_16=3d8c759089250697`
- **Canonical Citations (`2010 Lviv Typikon` & `Rubrics/*.md`)**:
  - `Rubrics/great_vespers.md` (`L50–L98`), `Rubrics/great_matins.md` (`L45–L100`), `Rubrics/liturgy_chrysostom.md` (`L60–L76`)
  - `Data/Service Books/Typikon/readable_parts/Final_Dolnytsky_part5_temple.md` §5.2 (`L35`, *Chapter II: Temple Rubrics*; `L161`, *Temple Of A Saint On The Sundays*)
- **Human Spot-Check**: `[ ] Approved` / `[ ] Needs Follow-Up`

---

## 4. Transparent Operator Spot-Check Advisories (Found During Anchor Extraction)

In strict compliance with `HD-08` and the Honesty Protocol, the following three minor cosmetic items were observed in `ResolvedDayAST` metadata across the 12 anchors (none cause HTTP errors, digest gaps, or parity violations, and all `651/651` dates pass):

1. **Advisory A1 (`ode_interludes.ode_3` raw token on Pascha & Great Friday)**: On Anchors 01 (`2026-04-05`) and 02 (`2026-04-03`), `ast["ode_interludes"]["ode_3"]` emits `"Sessional of the Feast; glory_both_now_feast_theotokion"` (unhumanized `glory_both_now_feast_theotokion` token in the structured interlude summary).
2. **Advisory A2 (`katavasia_policy.incipit` spelling on Great Friday)**: On Anchor 02 (`2026-04-03`), `katavasia_policy["incipit"]` reads `"Triodion Canon Heirmos"` (legacy `"Heirmos"` spelling in the katavasia fallback metadata, while the digest body itself has `0` `Heirmos` hits per `HD-05`).
3. **Advisory A3 (`fasting_summary` empty string on Pascha / Nativity / Theophany)**: On Anchors 01, 05, and 06, `ast["fasting_summary"]` is `""` (rather than an explicit `"Fast-free / Feast of the Lord — no fasting restrictions."` string as emitted on Pentecost/Transfiguration/Dormition).

---

## 5. Operator Sign-Off Gate (`G4` / `HD-08`)

- **Current Status**: `oracle_status = "CHARACTERIZATION_BASELINE"` (unchanged in `reports/audit_results/helium_365_35_characterization_baseline.json`).
- **Promotion Rule**: Do **NOT** change `oracle_status` to `"NORMATIVE_GOLDEN"` until the operator reviews Anchors 01–12 and Advisories A1–A3 above and grants explicit sign-off in a follow-up turn.
