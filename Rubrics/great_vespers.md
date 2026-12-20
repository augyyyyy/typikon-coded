# Great Vespers: Typikon Rubrics
## Derived from `01h_struct_vespers.json` & `02a_logic_general.json`, verified against 2010 Lviv Typikon (Dolnytsky Part I & II) & 1996 Ordo Celebrationis

> **Canonical Authority (Layer 1 — Typikon Structural Law):**
> - Primary Choreography: `Ordo_Celebrationis_1996_CLEAN.md` (§29–§61)
> - Service Structure: `Final_Dolnytsky_part1_structure.md` (§1.2.1, L24–L240)
> - General Paradigms: `Final_Dolnytsky_part2_general_rubrics.md` (§§2.1, 2.4–2.8, 2.10–2.13, 2.15–2.19)
> - **Service-Rank Boundary**: Weekday Simple Saints (`CASE_02`), Weekday Saints on 6 / Great Doxology without Polyeleos (`CASE_02b`, Dolnytsky Part II §2.2 L135, L178), Saturdays without Polyeleos (`CASE_03`), Weekday Forefeasts (`CASE_09`), Weekday Afterfeasts with Simple Saint (`CASE_14`), and Weekday Apodoses (`CASE_20`, Dolnytsky Part II §2.20 L874–L881) are served at **Daily Vespers**, NOT Great Vespers. The lowest weekday rank prescribing Great Vespers is a **Polyeleos Saint** (`CASE_05`, Dolnytsky Part II §2.5 L310–L317).

---

# § INLINE RUBRICS

---

## 1. The Enarxis (Opening) & Psalm 103
**JSON node:** `vesting_rite` / `opening_vigil` / `horologion.psalm_103_vigil`
**Authority:** `Ordo §53–§56`; `Dolnytsky Part I §1.2.1.1–2 (L26–L73)`

The choreography differs depending on whether an All-Night Vigil is prescribed.

**[Great Vespers WITH All-Night Vigil]** (`Ordo §54–§56`; `Dolnytsky Part I §1.2.1.1–2 L28–L72`)
The priest vests over the rason in the epitrachelion and phelonion. The Royal Doors are opened. Preceded by the deacon(s), the priest (or deacon where customary, `Ordo §55`) censes the Holy Table from four sides, the sanctuary, the iconostasis, the choirs, and the people, then exclaims *"Bless, O Lord"* (or deacon *"Master, bless"*). Returning to the Holy Table, the priest exclaims aloud: *"Glory to the Holy, Consubstantial, Life-Creating, and Undivided Trinity, always, now and ever, and unto ages of ages."* Following *"Amen,"* the choir sings *"Come, let us worship"* (3x) and begins Psalm 103.
*Crucial Rubric (`Ordo §56`):* The Royal Doors are immediately **closed**. The priest removes the phelonion and, vested in the epitrachelion alone, exits via the northern door to stand before the closed Royal Doors and recite the Prayers of Light quietly.

**[Great Vespers WITHOUT Vigil]** (`Ordo §29–§31`)
The priest vests in the epitrachelion only, exits via the northern door to stand before the **closed** Royal Doors, makes a small bow, and exclaims: *"Blessed is our God, always, now and ever, and unto ages of ages."* Following *"Amen"* and the introductory prayers, Psalm 103 is chanted/read while the priest recites the Prayers of Light quietly before the closed Royal Doors.

---

## 2. The Great Litany (Litany of Peace)
**JSON node:** `great_litany`
**Authority:** `Ordo §31, §44`; `Dolnytsky Part I §1.2.1.2 (L74–L82)`

Following Psalm 103, the deacon (or priest before the Royal Doors if without a deacon) sings the Great Litany (*"In peace let us pray to the Lord"*), concluded by the priest's exclamation *"For to You belongs all glory, honor, and worship..."*

---

## 3. The Kathisma ("Blessed Is the Man") & Small Litany
**JSON node:** `kathisma_vigil` / `small_litany`
**Authority:** `Ordo §32`; `Dolnytsky Part I §1.2.1.2 (L84–L92)`; `Dolnytsky Part II §2.1, §2.5 (L312), §2.10 (L512)`

- *On Saturday evenings* (for Sunday, `CASE_01, 04, 06, 08, 11, 13, 15, 17, 19`): The entire 1st Kathisma (*"Blessed is the man"*, all 3 antiphons) is sung.
- *On weekday evenings* preceding a Polyeleos or Vigil saint (`CASE_05, 07, 16, 18`): Only the **1st antiphon** of the 1st Kathisma is sung (`Dolnytsky Part II §2.5 L312, §2.7 L391`).
- *On weekday Great Feasts of the Lord* (`CASE_10`): The Kathisma is **omitted** on weekdays; on Saturday evening for Sunday all 3 antiphons are sung; on Sunday evening for Monday the 1st antiphon is sung (`Dolnytsky Part II §2.10 L512`).
- *After the Kathisma*: The Small Litany is sung (`small_litany`).

---

## 4. Lord, I Have Cried (Stichera at the Lamplighting Psalms)
**JSON node:** `censing_lord_i_have_cried` / `lord_i_have_cried_10`
**Authority:** `Ordo §33`; `Dolnytsky Part I §1.2.1.2 (L94–L102)`; `Dolnytsky Part II §§2.1, 2.4–2.8, 2.10–2.13, 2.15–2.19`

During the singing of *"Lord, I have cried,"* the deacon (or priest without a deacon) censes the Holy Table, sanctuary, iconostasis, choirs, and people (`Ordo §33`).

- *On Saturday evenings for Sunday* (`CASE_01, 04, 06, 08, 11, 13, 15, 17, 19`): **10 stichera** (Resurrection + Saint/Feast), ☨ Glory: *doxastikon* (if appointed), Both now: *Dogmatikon of the tone* (except Feast of the Lord / Theotokos rules in Appendix A).
- *On Great Feasts of the Lord* (`CASE_10`, `Dolnytsky Part II §2.10 L513`) and *Weekday Great Feasts of the Theotokos / Vigil Saints* (`CASE_07, 12, 18`): **8 stichera** (all to the Feast or Saint; `CASE_16, 18` combine Afterfeast + Saint).
- *On Weekdays with a Polyeleos Saint* (`CASE_05`, `Dolnytsky Part II §2.5 L313`): **6 or 8 stichera**, all to the saint, according to the provision of the Menaion. *(Note: A weekday Saint on 6 / Great Doxology WITHOUT Polyeleos is served at **Daily Vespers**, `CASE_02b`, never Great Vespers.)*

*See Appendix A for the complete paradigm distribution matrix.*

---

## 5. The Evening Entrance & O Joyful Light
**JSON node:** `censing_entrance` / `doors_entrance` / `entrance_great`
**Authority:** `Ordo §34, §46, §50–§51`; `Dolnytsky Part I §1.2.1.3 (L104–L132)`

*At Great Vespers, an Entrance is always made.* The priest vests in the phelonion; at *"Glory..."* the Royal Doors are opened, and clergy exit via the northern door with censer (and Gospel on feasts with Gospel readings at Vespers), recite the Prayer of the Entrance quietly before the Royal Doors, exclaim *"Wisdom! Stand aright!"*, and enter through the Royal Doors while *"O Joyful Light"* is sung.

---

## 6. Prokeimenon and Old Testament Readings (Paremias)
**JSON node:** `prokeimenon_readings`
**Authority:** `Ordo §35, §47`; `Dolnytsky Part I §1.2.1.4 (L134–L148)`; `Dolnytsky Part II §2.5 (L314), §2.10 (L514)`

- *On Saturday evenings*: The Prokeimenon *"The Lord reigns"* (`Psalm 92`) is sung; if a Polyeleos, Vigil, or Great Feast coincides, 3 Old Testament readings (Paremias) follow (`Dolnytsky Part II §2.6 L362`).
- *On weekday Polyeleos, Vigil, and Great Feasts*: The daily Prokeimenon of the day is sung (or Great Prokeimenon if Friday evening for Saturday on a Feast of the Lord, `§2.10 L514`), followed by 3 Paremias to the saint or feast.

---

## 7. Litanies (Fervent Supplication, Vouchsafe, & Supplication)
**JSON node:** `litanies_fervent_supplication`
**Authority:** `Ordo §36, §48`; `Dolnytsky Part I §1.2.1.5 (L150–L156)`

The Litany of Fervent Supplication (*"Let us all say..."*), *"Vouchsafe, O Lord,"* and the Litany of Supplication (*"Let us complete our evening prayer..."*) with the Prayer of Bowing of Heads.

---

## 8. The Litiya (All-Night Vigil Only)
**JSON node:** `litiya_rite` (`01j_struct_litiya.json`: `litiya_procession`, `litiya_censing`, `litiya_petitions`, `return_procession`)
**Authority:** `Ordo §57`; `Dolnytsky Part I §1.2.1.6 (L158–L181)`

- *If Great Vespers is served with an All-Night Vigil*: Clergy and choir process to the narthex singing the Litiya stichera, cense the narthex, and sing the Litiya petitions (*"O God, save Your people..."*), *"Hear us, O God..."*, *"Peace be with all"*, and *"Sovereign Lord Most Merciful..."* before returning to the nave. *(Layer-1 Provenance Note: Neither Dolnytsky Part I §1.2.1.6 nor Ordo §57 prescribes numeric "Lord, have mercy" counts; Horologion repetition counts are deferred to Layer 2/4 verification, and local parish abridgments such as `12x` belong strictly to Layer 3.)*
- *If Great Vespers is standalone (without Vigil)*: The Litiya is omitted.

---

## 9. Aposticha
**JSON node:** `aposticha`
**Authority:** `Ordo §38, §57`; `Dolnytsky Part I §1.2.1.7 (L184)`; `Dolnytsky Part II §§2.1, 2.4–2.8, 2.10–2.19`

- *On Sundays*: 4 Resurrection stichera of the Octoechos with refrains. ☨ Glory: *doxastikon of the saint* (if appointed), Both now: *Theotokion from Sunday Aposticha in the tone of the doxastikon* (or of the feast/forefeast/afterfeast on `CASE_08, 11, 13, 15, 17, 19`).
- *On weekday Polyeleos/Vigil saints*: All stichera to the saint with his refrains; ☨ Glory: *doxastikon*, Both now: *Sunday Aposticha Theotokion in the tone of the doxastikon*.
- *On Feasts of the Lord and Theotokos*: All stichera of the feast.

*See Appendix B for complete distribution.*

---

## 10. Canticle of Simeon & Trisagion Prayers
**JSON node:** `nunc_dimittis_trisagion`
**Authority:** `Ordo §39`; `Dolnytsky Part I §1.2.1.7 (L184–L186)`

*"Now You may dismiss Your servant, O Master..."*, Trisagion prayers, *"Our Father,"* and exclamation *"For Yours is the kingdom..."*

---

## 11. Dismissal Troparia & Blessing of Loaves (Artoklasia)
**JSON node:** `troparia_resurrectional` / `artoklasia_rite`
**Authority:** `Ordo §40, §57–§59`; `Dolnytsky Part I §1.2.1.7–8 (L198–L222)`

- *With All-Night Vigil (Artoklasia)*: The priest censes the five loaves, wheat, wine, and oil on the tetrapod during the troparia (`Dolnytsky Part I §1.2.1.7 L198–L202` — sung **without** *"Glory, Both now"*) and blesses them (`Ordo §58`, `Dolnytsky §1.2.1.8 L204–L222`).
- *Standalone Great Vespers (without Vigil)*: No Artoklasia; troparia are sung with *"Glory, Both now"* per paradigm case.

*See Appendix C for exact troparion sequences.*

---

## 12. Friday Evening Override (Leavetaking of the Tone)
**Authority:** `Dolnytsky Part II §2.3 (L209), §2.7 (L392), §2.20 (L877)`

On *Friday evening for Saturday*, the *1st Theotokion (Dogmatikon) of the departing current tone* is always taken at *"Both now"* on *"Lord, I have cried"*—except on Feasts of the Lord, Feasts of the Theotokos, and the Apodoses of Nativity, Theophany, and Pentecost, where *"Both now"* remains of the Feast.

---

## 13. Conclusion & Dismissal
**JSON node:** `dismissal_vigil` / `dismissal_great`
**Authority:** `Ordo §40, §59–§60`; `Dolnytsky Part I §1.2.1.9 (L224–L232)`

- *If Vigil*: Psalm 33 (*"I will bless the Lord at all times"* to *"shall not lack any good thing"*), *"The blessing of the Lord be upon you..."*, and immediate transition to Great Matins (*"Glory to God in the highest..."* and Six Psalms, `Ordo §60`).
- *If Standalone Great Vespers*: Great Dismissal (*"Wisdom!"*, *"More honorable..."*, full Great Dismissal).

---
---

# § APPENDIX

---

## Appendix A: Lord, I Have Cried — Paradigm Matrix (Great Vespers Only)
**Authority:** `Final_Dolnytsky_part2_general_rubrics.md` (`§§2.1, 2.4–2.8, 2.10–2.13, 2.15–2.19`)

| Paradigm | Occasion | Total | Distribution | Glory / Both Now |
| :--- | :--- | :---: | :--- | :--- |
| **CASE_01** | Sunday + 1 Simple Saint (`§2.1 L55`) | **10** | 7 Res + 3 Saint | Glory: Saint (if any); Now: Dogmatikon of tone |
| **CASE_01a** | Sunday + 2 Simple Saints (`§2.1 L56`) | **10** | 4 Res + 3 St1 + 3 St2 | Glory: St2 (or St1); Now: Dogmatikon of tone |
| **CASE_01_6st** | Sunday + Saint on 6 (`§2.1 L57`) | **10** | 6 Res + 4 Saint | Glory: Saint; Now: Dogmatikon of tone |
| **CASE_04** | Sunday + Polyeleos (`§2.4 L268`) | **10** | 4 Res + 6 Saint | Glory: Saint; Now: Dogmatikon of tone |
| **CASE_05** | Weekday + Polyeleos (`§2.5 L313`) | **6 or 8** | All 6 or 8 to Saint | Glory: Saint; Now: Dogmatikon of current tone |
| **CASE_06** | Sunday + Vigil (`§2.6 L361`) | **10** | 4 Res + 6 Saint | Glory: Saint; Now: Dogmatikon of tone |
| **CASE_07** | Weekday + Vigil (`§2.7 L392`) | **8** | All 8 to Saint | Glory: Saint; Now: Dogmatikon in tone of Glory (Fri Eve: departing tone) |
| **CASE_08** | Sunday + Forefeast (`§2.8 L414–L416`) | **10** | 4 Res + 3 Forefeast + 3 Saint (or 3+3+4 if St on 6) | Glory: Forefeast (or Saint if Doxastikon); Now: Dogmatikon of tone |
| **CASE_10** | Feast of the Lord (`§2.10 L513`) | **8** | All 8 to Feast | Glory, Both now: Feast |
| **CASE_11** | Sunday + Feast of Theotokos (`§2.11 L559`) | **10** | 4 Res + 6 Feast | Glory: Feast; Now: Dogmatikon of tone (or Feast per Typikon) |
| **CASE_12** | Weekday Feast of Theotokos (`§2.12 L596`) | **8** | All 8 to Feast | Glory, Both now: Feast |
| **CASE_13** | Sunday + Afterfeast + Simple Saint (`§2.13 L618`) | **10** | 4 Res + 3 Afterfeast + 3 Saint | Glory: Afterfeast (or Saint); Now: Dogmatikon of tone |
| **CASE_15** | Sunday + Afterfeast + Polyeleos (`§2.15 L707`) | **10** | 4 Res + 3 Afterfeast + 3 Saint (or 4+6 per Menaion) | Glory: Saint; Now: Dogmatikon of tone |
| **CASE_16** | Weekday + Afterfeast + Polyeleos (`§2.16 L750`) | **8** | 3 Afterfeast + 5 Saint (or per Menaion) | Glory: Saint; Now: Feast |
| **CASE_17** | Sunday + Afterfeast + Vigil (`§2.17 L797`) | **10** | 4 Res + 6 Saint (or 4+3+3) | Glory: Saint; Now: Dogmatikon of tone |
| **CASE_18** | Weekday + Afterfeast + Vigil (`§2.18 L815`) | **8** | 3 Afterfeast + 5 Saint | Glory: Saint; Now: Feast |
| **CASE_19** | Sunday + Apodosis (`§2.19 L833`) | **10** | 4 Res + 6 Feast | Glory: Feast; Now: Dogmatikon of tone |

*Prohibited from Great Vespers (Daily Vespers Only): `CASE_02`, `CASE_02a`, `CASE_02b` (Weekday Great Doxology on 6), `CASE_03`, `CASE_03a`, `CASE_09`, `CASE_14`, `CASE_20` (Weekday Apodosis).*

### Triodion (Lenten Saturday Evenings)
- **Publican & Pharisee**: 7 Resurrection + 3 Triodion.
- **Prodigal Son / Meatfare / Cheesefare / Sundays of Great Lent**: 6 Resurrection + 4 Triodion. ☨ Glory: *Triodion doxastikon*, Both now: *Dogmatikon of the current tone*.

---

## Appendix B: Aposticha — Distribution
**Authority:** `Final_Dolnytsky_part2_general_rubrics.md` (`§§2.1, 2.4–2.8, 2.10–2.19`)

- **Sundays (Ordinary / Polyeleos / Vigil)**: 4 Resurrection stichera of the Octoechos; ☨ Glory: *doxastikon of the saint or Triodion* (if appointed); Both now: *Sunday Aposticha Theotokion in the tone of the doxastikon*.
- **Sundays with Forefeast, Afterfeast, or Apodosis (`CASE_08, 13, 15, 17, 19`)**: 4 Resurrection stichera; ☨ Glory: *saint* (if doxastikon) or *feast*; Both now: *of the feast / forefeast / afterfeast*.
- **Weekday Polyeleos or Vigil Saint (`CASE_05, 07`)**: All stichera to the saint with his refrains; ☨ Glory: *doxastikon*; Both now: *Sunday Aposticha Theotokion in the tone of the doxastikon*.
- **Feasts of the Lord and Theotokos (`CASE_10, 12`)**: All stichera of the feast.

---

## Appendix C: Troparia — Complete Distribution
**Authority:** `Final_Dolnytsky_part1_structure.md §1.2.1.7 (L198–L202)`; `Final_Dolnytsky_part2_general_rubrics.md`

### At the Blessing of Loaves (All-Night Vigil Only — WITHOUT *"Glory, Both now"*)
- *Feast of the Lord or Theotokos (`CASE_10, 11, 12`)*: Festal Troparion (**3x**, without *"Glory, Both now"*, `Dolnytsky Part I §1.2.1.7 L199`).
- *Sunday + Vigil Saint (`CASE_06, 17`)*: **"Rejoice, O Virgin Theotokos"** (**2x**), Saint Troparion (**1x**), without *"Glory, Both now"* (`L200`).
- *Weekday + Vigil Saint (`CASE_07, 18`)*: Saint Troparion (**2x**), **"Rejoice, O Virgin Theotokos"** (**1x**), without *"Glory, Both now"* (`L201`).
- *(Standalone Polyeleos without Vigil has no Artoklasia and follows the Standalone rules below.)*

### At Standalone Great Vespers (Without Vigil / Artoklasia)
- *Sunday + 1 Saint (`CASE_01, 04`)*: Resurrection Troparion (1x), ☨ Glory: Saint (1x), Both now: Sunday Dismissal Theotokion in the tone of the Saint (or Resurrection Theotokion if no Saint troparion).
- *Sunday + 2 Saints (`CASE_01a`)*: Resurrection (1x), First Saint (1x), ☨ Glory: Second Saint (1x), Both now: Sunday Dismissal Theotokion in the tone of the Second Saint.
- *Weekday Polyeleos (`CASE_05`, `§2.5 L316`)*: Saint Troparion (1x), ☨ Glory, Both now: Sunday Dismissal Theotokion in the tone of the Saint's troparion.
- *Feast of the Lord or Theotokos (if standalone)*: Festal Troparion (1x).
