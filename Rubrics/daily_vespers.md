# Daily Vespers: Typikon Rubrics
## Derived from `01h_struct_vespers.json` & `02a_logic_general.json`, verified against 2010 Lviv Typikon (Dolnytsky Part I & II) & 1996 Ordo Celebrationis

> **Canonical Authority (Layer 1 — Typikon Structural Law):**
> - Primary Choreography: `Ordo_Celebrationis_1996_CLEAN.md` (§29–§49)
> - Service Structure: `Final_Dolnytsky_part1_structure.md` (§1.2.2)
> - General Paradigms: `Final_Dolnytsky_part2_general_rubrics.md` (`§2.2 L133–L179`, `§2.3 L201–L218`, `§2.9 L450–L468`, `§2.14 L657–L670`, `§2.20 L872–L882`)
> - **Service-Rank Scope**: Daily Vespers governs **all** non-Polyeleos weekdays (`CASE_02`, `CASE_02a`, `CASE_02b` including Weekday Saints on 6 with Great Doxology at Matins), Friday evenings for Saturday without Polyeleos (`CASE_03`, `CASE_03a`), Weekday Forefeasts (`CASE_09`), Weekday Afterfeasts with Simple Saint (`CASE_14`), and **Weekday Apodoses (`CASE_20`)**.

---

# § INLINE RUBRICS

---

## 1. The Enarxis (Opening) & Psalm 103
**JSON node:** `beginning_daily` / `psalm_103_simple`
**Authority:** `Ordo §29–§31`; `Dolnytsky Part I §1.2.2`

The priest vests in the **epitrachelion only** (never the phelonion). The Royal Doors remain **closed** throughout Daily Vespers.
He exits through the northern door and stands before the closed Royal Doors. Making a small bow, he exclaims: *"Blessed is our God, always, now and ever, and unto ages of ages."*
Following *"Amen"* and the introductory prayers, Psalm 103 is read simply by the reader, while the priest recites the Prayers of Light quietly before the closed Royal Doors.

---

## 2. The Great Litany
**JSON node:** `great_litany`
**Authority:** `Ordo §31, §44`; `Dolnytsky Part I §1.2.2`

The deacon (or priest before the closed Royal Doors) recites the Great Litany (*"In peace let us pray to the Lord"*), followed by the exclamation *"For to You belongs all glory, honor, and worship..."*

---

## 3. The Kathisma & Small Litany
**JSON node:** `kathisma_daily` / `small_litany`
**Authority:** `Ordo §32`; `Dolnytsky Part I §2`; `Dolnytsky Part II §2.2 (L137), §2.3 (L208), §2.20 (L876)`

The Psalter stichology follows the seasonal matrix (with Small Litany following when a Kathisma is read):
- **Summer Season (All Saints to Sep 21)**: Mon Eve Kathisma 6; Tue Eve Kathisma 9; Wed Eve Kathisma 12; Thu Eve Kathisma 15; Fri Eve Kathisma 18; Sun Eve None.
- **Winter Season (Sep 22 to Dec 19; Jan 15 to Cheesefare)**: Weekday Evenings (Mon–Fri) Kathisma 18.
- **Great Lent**: Sunday Eve Kathisma 4; Weekday Evenings (Mon–Fri) Kathisma 18.
- **Bright Week & Great Feasts / Vigil Eves**: Psalter stichology is omitted (`Dolnytsky Part II §2.2 L137`).

---

## 4. Lord, I Have Cried (6 Stichera) & Censing
**JSON node:** `lord_i_have_cried_6`
**Authority:** `Ordo §33, §45`; `Dolnytsky Part II §2.2 (L138–L141, L174–L178), §2.3 (L209–L212), §2.20 (L877)`

*At Daily Vespers, the count of stichera is always **6**.*
During *"Lord, I have cried,"* the priest (or deacon) performs the standard censing of the Holy Table, sanctuary, iconostasis, choirs, and people—the **only** censing at Daily Vespers.

- *Ordinary Weekday + Simple Saint (`CASE_02`)*: **6 stichera** — 3 Octoechos + 3 Saint; ☨ Glory, Both now: *Theotokion* (on Wed/Fri, *Stavrotheotokion*), or Glory: *Saint Doxastikon*, Both now: *Octoechos Theotokion in tone of Doxastikon and weekday* (`§2.2 L138–L139`).
- *Two Saints (`CASE_02a`)*: Octoechos suppressed; 3 First Saint + 3 Second Saint (`§2.2 L140`).
- *Saint on 6 / Great Doxology without Polyeleos (`CASE_02b`)*: Octoechos suppressed; all **6 stichera** to the saint (`§2.2 L141, L174–L178`). On a Great Doxology saint (`§2.2 Note 4 L178`), *"Both now"* takes the Dogmatikon and Aposticha are proper, yet Vespers remains **Daily Vespers** (no Entrance, no Paremias).
- *Weekday Apodosis (`CASE_20`, `§2.20 L877`)*: All **6 stichera** of the Feast; ☨ Glory, Both now: *of the Feast* (on Friday evening: Dogmatikon of the departing tone).

*See Appendix A for the complete 6-stichera paradigm matrix.*

---

## 5. O Joyful Light (No Entrance)
**JSON node:** `entrance_suppression`
**Authority:** `Ordo §34`; `Dolnytsky Part I §1.2.2`; `Dolnytsky Part II §2.20 (L878)`

**There is no Entrance** at Daily Vespers (consequently no Prayer of the Entrance and no phelonion). Standing before the closed Royal Doors at the conclusion of the stichera, the priest exclaims *"Wisdom! Stand aright!"* and *"O Joyful Light"* is read (or chanted simply).

---

## 6. Prokeimenon & Vouchsafe, O Lord
**JSON node:** `prokeimenon_daily` / `vouchsafe_read`
**Authority:** `Ordo §35–§36`; `Dolnytsky Part II §2.2 (L142), §2.3 (L213), §2.20 (L878)`

The priest exclaims *"Let us be attentive! Peace be with all!"* and *"Wisdom! Be attentive!"* The daily Prokeimenon is chanted. There are **no Old Testament readings (Paremias)** and the Litany of Fervent Supplication (*"Let us all say"*) is **omitted** here. *"Vouchsafe, O Lord"* is read immediately after the Prokeimenon.

---

## 7. Litany of Supplication
**Authority:** `Ordo §36`; `Dolnytsky Part I §1.2.2`

The Litany of Supplication (*"Let us complete our evening prayer..."*) is recited, followed by the Prayer of Bowing of Heads.

---

## 8. Aposticha
**JSON node:** `aposticha`
**Authority:** `Ordo §38`; `Dolnytsky Part II §2.2 (L143–L144), §2.3 (L214–L215), §2.20 (L879)`

- *Ordinary Weekdays (`CASE_02`)*: Octoechos Aposticha stichera with weekday refrains; ☨ Glory: *saint doxastikon* (if any), Both now: *Octoechos Aposticha Theotokion* (or Stavrotheotokion Wed/Fri).
- *Saint on 6 with Great Doxology (`CASE_02b`, `§2.2 L178`)*: Proper Aposticha of the saint with Sunday Theotokion.
- *Friday Eve for Saturday (`CASE_03`, `§2.3 L214`)*: 3 Martyria stichera of the Octoechos.
- *Weekday Apodosis (`CASE_20`, `§2.20 L879`)*: All stichera of the Feast from Great Vespers.

---

## 9. Canticle of Simeon & Trisagion Prayers
**JSON node:** `nunc_dimittis_read` / `trisagion`
**Authority:** `Ordo §39`; `Dolnytsky Part I §1.2.2`

*"Now You may dismiss Your servant..."* (read), Trisagion prayers, *"Our Father,"* and exclamation *"For Yours is the kingdom..."*

---

## 10. Troparia
**JSON node:** `troparia_daily`
**Authority:** `Ordo §40`; `Dolnytsky Part II §2.2 (L145–L146), §2.3 (L216–L217), §2.20 (L880)`

- *1 Saint (`CASE_02`)*: Troparion of the saint; ☨ Glory, Both now: *Daily Dismissal Theotokion* from the Horologion in the tone of the saint's troparion and day of the week (`§2.2 L145`). *(On `CASE_02b` Great Doxology / `CASE_03` Friday Eve for Saturday: Sunday Dismissal Theotokion, `§2.2 L178, §2.3 L216`.)*
- *2 Saints (`CASE_02a`)*: First Saint; ☨ Glory: Second Saint; Both now: *Dismissal Theotokion* in the tone of the Second Saint (`§2.2 L146`).
- *Weekday Apodosis (`CASE_20`, `§2.20 L880`)*: Troparion of the Feast once.

---

## 11. Litany of Fervent Supplication & Dismissal
**JSON node:** `litany_have_mercy` / `dismissal_daily`
**Authority:** `Ordo §40, §49`; `Dolnytsky Part II §2.3 (L218), §2.20 (L881)`

The shortened Litany *"Have mercy on us, O God..."* (`litany_have_mercy`) is recited, followed by the **Middle Dismissal** before the closed Royal Doors (except Friday evening for Saturday `CASE_03`, which takes the **Great Dismissal** in view of the leavetaking of the tone, `Dolnytsky Part II §2.3 L218`).

---
---

# § APPENDIX

---

## Appendix A: Lord, I Have Cried — Paradigm Matrix (Daily Vespers — Always 6 Stichera)
**Authority:** `Final_Dolnytsky_part2_general_rubrics.md` (`§§2.2, 2.3, 2.9, 2.14, 2.20`)

| Paradigm | Occasion | Total | Distribution | Glory / Both Now |
| :--- | :--- | :---: | :--- | :--- |
| **CASE_02** | Weekday + 1 Simple Saint (`§2.2 L138`) | **6** | 3 Octoechos + 3 Saint | Glory: Saint (if any); Now: Daily Theotokion (Wed/Fri: Stavrotheotokion) |
| **CASE_02a** | Weekday + 2 Simple Saints (`§2.2 L140`) | **6** | 3 First Saint + 3 Second Saint | Glory: Second (or First) Saint; Now: Daily Theotokion |
| **CASE_02b** | Weekday Saint on 6 / Great Doxology (`§2.2 L141, L178`) | **6** | All 6 to Saint (Octoechos suppressed) | Glory: Saint; Now: Daily Theotokion (Great Doxology rank: Dogmatikon) |
| **CASE_03** | Friday Eve for Sat + 1 Simple Saint (`§2.3 L209`) | **6** | 3 Saint + 3 Octoechos *(reversed order)* | Glory: Saint (if any); Now: Dogmatikon of departing tone |
| **CASE_03a** | Friday Eve for Sat + 2 Simple Saints (`§2.3 L211`) | **6** | 3 First Saint + 3 Second Saint | Glory: Saint; Now: Dogmatikon of departing tone |
| **CASE_09** | Weekday + Forefeast + Simple Saint (`§2.9 L459`) | **6** | 3 Forefeast + 3 Saint | Glory: Saint (if any); Now: Forefeast |
| **CASE_14** | Weekday + Afterfeast + Simple Saint (`§2.14 L661`) | **6** | 3 Afterfeast + 3 Saint | Glory: Saint (if any); Now: Afterfeast |
| **CASE_20** | Weekday Apodosis of a Feast (`§2.20 L877`) | **6** | All 6 to Feast (no Entrance, no Paremias) | Glory, Both now: Feast (Fri Eve: Dogmatikon of departing tone) |

### Triodion (Great Lent Daily Vespers)
- **Lenten Weekdays (Mon–Fri) + Simple Saint**: 3 Triodion + 3 Menaion Saint.
- **Holy Week (Mon–Wed)**: 6 Triodion.
- **Glory/Now**: ☨ Glory: *Saint doxastikon* (if any), Both now: *Theotokion in tone of doxastikon* (else ☨ Glory, Both now: *Triodion Theotokion*).
