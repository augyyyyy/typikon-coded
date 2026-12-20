# Great Matins: Typikon Rubrics
## Derived from `01i_struct_matins.json` & `02a_logic_general.json`, verified against 2010 Lviv Typikon (Dolnytsky Parts I & II) & 1996 Ordo Celebrationis

> **Canonical Authority (Layer 1 — Typikon Structural Law):**
> - Primary Choreography: `Ordo_Celebrationis_1996_CLEAN.md` (§60–§80)
> - Service Structure: `Final_Dolnytsky_part1_structure.md` (§1.5)
> - General Paradigms: `Final_Dolnytsky_part2_general_rubrics.md` (`§2.1 L80–L111`, `§2.4 L276–L304`, `§2.5 L323–L337`, `§2.6 L367–L378`, `§2.10 L518–L535`)

---

# § INLINE RUBRICS

---

## 1. The Enarxis (Opening) & Six Psalms
**JSON node:** `matins_opening` / `great_litany`
**Authority:** `Ordo §60–§64`; `Dolnytsky Part I §1.5`

The opening choreography differs based on whether Matins is joined to an All-Night Vigil.

**[Great Matins WITH All-Night Vigil]** (`Ordo §60`)
Following *"The blessing of the Lord be upon you..."* at the end of Vespers, the priest closes the Royal Doors, removes his phelonion, and exits through the northern door to stand before the closed Royal Doors while the reader chants *"Glory to God in the highest..."* (3x), *"O Lord, open my lips..."* (2x), and the Six Psalms, during which the priest recites the Morning Prayers quietly.

**[Great Matins WITHOUT Vigil]** (`Ordo §61–§64`)
Vested in the epitrachelion, the priest stands before the closed Royal Doors, bows, and exclaims *"Blessed is our God..."* During Psalms 19 & 20, the priest censes the Holy Table, sanctuary, iconostasis, choirs, and people, then exclaims *"Glory to the Holy, Consubstantial..."* and the Six Psalms begin. Following the Six Psalms, the Great Litany (`great_litany`) is sung.

---

## 2. "God Is the Lord" & Troparia
**JSON node:** `god_is_the_lord`
**Authority:** `Ordo §65`; `Dolnytsky Part II §2.1 (L82–L83), §2.5 (L325), §2.10 (L520)`

The deacon/cantor intones *"God is the Lord"* in the appointed tone (Sunday: Tone of the Week; Weekday Polyeleos/Feast: Tone of the Saint/Feast Troparion). *See Appendix A for Troparia combinations.*

---

## 3. The Kathismata and Sessional Hymns
**JSON node:** `kathismata_block`
**Authority:** `Ordo §66`; `Dolnytsky Part II §2.1 (L84), §2.4, §2.5 (L326), §2.6 (L370)`

Two appointed Kathismata are read/chanted (e.g., Kathismata 2 & 3 on ordinary Sundays), each followed by a Small Litany and Sessional Hymns. On Sundays with a Polyeleos or Vigil saint (`CASE_04, 06`), the saint's sessional hymns shift into the post-Polyeleos stack (*Appendix B*).

---

## 4. The Third Stichology Slot (Kathisma 17 or Polyeleos) & Evlogitaria
**JSON node:** `polyeleos_choice`
**Authority:** `Ordo §67–§68`; `Dolnytsky Part II §2.1 (L85), §2.5 (L326), §2.10 (L521)`

- *On Sundays (`CASE_01`)*: Following the second Kathisma, either **Kathisma 17** (*"The Blameless"*, Psalm 118) or **Kathisma 19 (Polyeleos, Psalms 134–135)** is appointed per `Dolnytsky Part II §2.1 (L85)`:
  - **Kathisma 17** is read on Sundays between the Apodosis of the Exaltation of the Cross (**September 21**) and the Forefeast of the Nativity (**December 20**), and outside the winter Polyeleos season.
  - **Polyeleos (Kathisma 19)** is sung on Sundays between the Apodosis of Theophany (**January 14**) and the **1st Sunday of Great Lent** (and in the Typikon winter/festal window where prescribed), as well as on every Feast or Saint of Polyeleos rank or higher (`CASE_04–07, 10–12, 15–18`).
- *Evlogitaria of the Resurrection (`"Blessed are You, O Lord"` / `"The Angelic Host"`)*: Sung immediately after Kathisma 17 or Polyeleos on all Sundays, **except** on Great Feasts of the Lord (`CASE_10`, `§2.10 L521`).

---

## 5. Hypakoe & Gradual (Hymns of Ascents)
**JSON node:** `graduals_block`
**Authority:** `Ordo §69`; `Dolnytsky Part II §2.1 (L85–L86), §2.5 (L327), §2.6 (L370), §2.10 (L522)`

- *On Sundays (`CASE_01`)*: Resurrectional **Hypakoe** of the tone, followed by the **Gradual** of the Tone of the Week.
- *On Weekday Polyeleos/Vigil/Feasts (`CASE_05, 07, 10, 12`)*: Post-Polyeleos Sessional Hymn of the Feast/Saint (no Hypakoe), followed by the **1st Antiphon of Tone 4** (*"From my youth..."*) as the Gradual.
- *On Sundays with a Polyeleos/Vigil Saint (`CASE_04, 06`)*: Both the Hypakoe and the stacked Sessional Hymns of the Saint are taken (*Appendix B*).

---

## 6. The Matins Gospel, Psalm 50, & Anointing
**JSON node:** `gospel_rite`
**Authority:** `Ordo §70–§73`; `Dolnytsky Part II §2.1 (L87–L89), §2.5 (L328), §2.6 (L371), §2.10 (L522)`

As the Gradual ends, the priest vests in the **phelonion**, opens the Royal Doors, and during *"Let everything that breathes praise the Lord"* censes the Holy Table, sanctuary, iconostasis, choirs, and people.
- *On Sundays*: One of the 11 Resurrectional Morning Gospels (Eothina) is read; *"Having beheld the Resurrection of Christ"* is sung, followed by Psalm 50 and *"Jesus having risen from the tomb..."*
- *On Weekday Feasts/Polyeleos*: The festal/saint Gospel is read (*"Having beheld the Resurrection"* is omitted on weekdays, except specific feasts such as the Exaltation of the Cross), followed by Psalm 50 and the festal/saint post-Gospel sticheron.
- *Anointing (Myrovania)*: Performed with the oil blessed at Vigil Vespers during the Canon when an All-Night Vigil is celebrated (`CASE_06, 07, 10–12, 17, 18`); omitted when Matins is served without Vigil (`Ordo §72`).

---

## 7. The Canons, Katavasia, Magnificat, & Exapostilarion
**JSON node:** `canon_block`
**Authority:** `Ordo §74–§76`; `Dolnytsky Part II §2.1 (L90–L104), §2.5 (L329–L334), §2.10 (L523–L529)`

- **Canons**: Combined from Octoechos, Triodion/Pentecostarion (when applicable), and Menaion to **14 troparia per ode** (or **12** on Great Feasts of the Lord/Theotokos with irmoi sung twice, `§2.10 L523–L524`). Only the **irmos** of the first canon is sung (*Appendix C*).
- **Katavasia**: The seasonal Katavasia is sung after every ode at Great Matins (`§2.1 L97, §2.5 L331`).
- **Ode 3 & Ode 6 Interludes**: After Ode 3, Sessional Hymn (and Kontakion/Ikos of the saint on Sundays); after Ode 6, Kontakion and Ikos (Resurrectional on Sundays; festal/saint on weekday feasts).
- **Ode 9 (Magnificat)**: *"My soul magnifies the Lord"* with *"More honorable than the Cherubim"* is sung—**except** on Great Feasts of the Lord and Theotokos (`CASE_10, 11, 12`), where proper festal refrains replace it (`§2.10 L528`).
- **Preamble & Exapostilarion**:
  - *On Sundays*: **"Holy is the Lord our God"** (3x) in the tone of the Sunday Prokeimenon (*"It is truly meet"* is omitted), followed by the Sunday Exapostilarion matching the Morning Gospel (1–11) (`§2.1 L102`).
  - *On Weekday Feasts/Polyeleos*: **"It is truly meet"** (omitting *"Holy is the Lord"*), followed by the festal/saint Exapostilarion (`§2.5 L334, §2.10 L529`).

---

## 8. The Praises (Lauds — Psalms 148–150)
**JSON node:** `praises`
**Authority:** `Ordo §77`; `Dolnytsky Part II §2.1 (L105–L107), §2.5 (L335), §2.10 (L530)`

- *On Sundays*: **8 stichera** (8 Resurrection; or 4 Resurrection + 4 Saint on Polyeleos/Vigil/Saint-on-6 with Praises); ☨ Glory: Morning Gospel Sticheron (Eothinon 1–11); Both now: *"Most Blessed are You, O Virgin Theotokos..."*
- *On Weekday Polyeleos/Vigil/Great Feasts*: **4 stichera** to the Saint or Feast (`§2.5 L335, §2.10 L530`); ☨ Glory: Doxastikon; Both now: Theotokion (or of the Feast).

---

## 9. The Great Doxology
**JSON node:** `great_doxology`
**Authority:** `Ordo §78`; `Dolnytsky Part I §1.5`

The priest exclaims *"Glory to You Who have shown us the light!"* At Great Matins, the Great Doxology is **always sung**, concluding with the sung Trisagion (*"Holy God..."*).

---

## 10. Dismissal Troparion & Conclusion
**JSON node:** `post_doxology_event` / `conclusion`
**Authority:** `Ordo §79–§80`; `Dolnytsky Part II §2.1 (L108–L111), §2.5 (L336–L337)`

- *On Sundays*: Resurrection Dismissal Troparion alone — odd tones (1, 3, 5, 7): *"Today salvation has come to the world"*; even tones (2, 4, 6, 8): *"Having risen from the tomb"* (`§2.1 L108–L110`).
- *On Weekday Polyeleos/Vigil*: Saint troparion; ☨ Glory, Both now: Sunday Dismissal Theotokion in tone of the saint (`§2.5 L336`).
- *On Great Feasts*: Festal troparion once.
- Followed by Litanies and Great Dismissal (or direct transition to First Hour if Vigil).

---
---

# § APPENDIX

---

## Appendix A: "God Is the Lord" Troparia Combinations
**Authority:** `Final_Dolnytsky_part2_general_rubrics.md §2.1 (L82–L83), §2.5 (L325), §2.10 (L520)`

- *Sunday + Simple Saint (`CASE_01`)*: Sunday troparion (2x); ☨ Glory: Saint (1x); Both now: Sunday Theotokion in tone of Saint.
- *Sunday + Two Saints (`CASE_01a`)*: Sunday (1x), First Saint (1x); ☨ Glory: Second Saint (1x); Both now: Sunday Theotokion in tone of Second Saint.
- *Weekday Polyeleos / Vigil (`CASE_05, 07`)*: Saint troparion (2x); ☨ Glory, Both now: Sunday Theotokion in tone of Saint.
- *Feast of the Lord (`CASE_10`)*: Festal troparion (2x); ☨ Glory, Both now: Festal troparion (1x).

---

## Appendix B: Sunday Polyeleos / Vigil Sessional Hymn "Double Stack"
**Authority:** `Final_Dolnytsky_part2_general_rubrics.md §2.6 (L370)`

When a Polyeleos or Vigil saint falls on Sunday (`CASE_04, 06`):
1. *After Kathisma 1*: Resurrectional Sessional Hymns (Tone of Week).
2. *After Kathisma 2*: Resurrectional Sessional Hymns (Tone of Week).
3. *After Polyeleos & Evlogitaria*: Resurrectional Hypakoe, 1st Sessional Hymn of Saint, 2nd Sessional Hymn of Saint, ☨ Glory: 3rd (Polyeleos) Sessional Hymn of Saint, Both now: its Theotokion.

---

## Appendix C: Canon Distribution Mathematics
**Authority:** `Final_Dolnytsky_part2_general_rubrics.md §2.1 (L90–L104), §2.5 (L329–L330), §2.6 (L372–L373), §2.10 (L523–L524)`

*(Only the irmoi of the FIRST canon are sung; other irmoi serve as melodic models.)*
- **Sunday + Simple Saint on 4 (`CASE_01`, on 14)**: Resurrection (w/ irmos) 4 + Cross-Resurrection 3 + Theotokos 3 + Saint 4 = 14.
- **Sunday + Saint on 6 (`CASE_01_6st`, on 14)**: Resurrection (w/ irmos) 4 + Cross-Resurrection 2 + Theotokos 2 + Saint 6 = 14 (`§2.1 L104`).
- **Sunday + Two Saints (`CASE_01a`, on 14)**: Resurrection (w/ irmos) 4 + Theotokos 2 + First Saint 4 + Second Saint 4 = 14 (`§2.1 L103`).
- **Sunday + Polyeleos / Vigil (`CASE_04, 06`, on 14)**: Resurrection (w/ irmos) 4 + Theotokos 2 + Saint 8 = 14 (`§2.6 L373`).
- **Weekday Polyeleos / Vigil (`CASE_05, 07`, on 14)**: Theotokos Canon (w/ irmos) 6 + Saint 8 = 14 (`§2.5 L330`; three pre-eminent feasts omit Theotokos canon, `§2.7 L403`).
- **Feast of the Lord or Theotokos (`CASE_10, 12`, on 12)**: Festal Canon(s) 12 (irmoi sung twice, `§2.10 L524`).
- **Sundays of Great Lent (on 14)**: Resurrection (w/ irmos) 4 + Cross-Resurrection 2 + Theotokos 2 + Triodion 6 = 14 (Menaion transferred).
- **Publican & Pharisee / Prodigal Son (on 14)**: Resurrection (w/ irmos) 4 + Cross-Resurrection/Theotokos 2 + Triodion 4 + Menaion 4 = 14.
