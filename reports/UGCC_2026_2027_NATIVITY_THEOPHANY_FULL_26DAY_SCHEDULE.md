# Maximal UGCC Parish Liturgical Schedule: Nativity–Theophany Cycle (2026–2027)
**Window:** Sunday, December 20, 2026 – Thursday, January 14, 2027 (26 Liturgical Days, Gregorian / Revised Julian Fixed Calendar)  
**Status:** Canonical Persistent Liturgical Schedule Reference (Stage 1B)  
**Authorities:** 1996 _Ordo Celebrationis_ > 2010 Lviv / Dolnytsky _Typikon_ (Parts I–V) > Liturgicon  
**Related Poster Brief (Major Days Only):** `Data/Inbox/parish_schedules/st_josaphat_2026_2027_nativity_theophany_poster_brief.md`

---

## I. Canonical Authorities, 2026–2027 Calendar Topology & Master Structural Rules

### 1. Canonical Authority Hierarchy & Engine Resolution
All dates, day-of-week collisions, service types, hymn stacks, and scripture pericopes below are resolved deterministically from the `RuthenianEngine` ([calendar.py](engine/calendar.py), [liturgy.py](engine/resolvers/liturgy.py), [hours.py](engine/resolvers/hours.py), [compline.py](engine/resolvers/compline.py)) and cross-verified against the UGCC authority hierarchy:
1. **1996 _Ordo Celebrationis_**: [Ordo_Celebrationis_1996_CLEAN.md](Data/Service%20Books/Typikon/Ordo/Ordo_Celebrationis_1996_CLEAN.md) (`§§ 1–244` & Notes).
2. **2010 Lviv / Dolnytsky _Typikon_ (Parts II–V & Intro)**: [Final_Dolnytsky_intro.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_intro.md), [Final_Dolnytsky_part2_general_rubrics.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part2_general_rubrics.md), [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md), [Final_Dolnytsky_part5_temple.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part5_temple.md), [Final_footnotes.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_footnotes.md), and [Dolnytsky_Typikon_Master.md](Data/Service%20Books/Typikon/Dolnytsky_Typikon_Master.md).
3. **Synodal, Euchological & Menaion Witnesses**: 1891 Lviv Provincial Synod ([1891_lviv_synod_part1_decrees_faith_hierarchy.md](Data/Service%20Books/Typikon/Monuments/1891_Lviv_Provincial_Synod/1891_lviv_synod_part1_decrees_faith_hierarchy.md)), 1606 Striatyn _Trebnyk_ ([1606_striatyn_balaban_trebnyk_complete.md](Data/Service%20Books/Monuments/1606_Striatyn_Euchologion___Trebnyk_of_Teodor_%26_Hedeon_Balaban/1606_striatyn_balaban_trebnyk_complete.md)), 1761 Pochaiv December & January _Menaia_ ([1761_pochaiv_minea_04_dec_part1_month-of-december.md](Data/Service%20Books/Monuments/1761_Pochaiv_Menaion_%28December%29/1761_pochaiv_minea_04_dec_part1_month-of-december.md), [1761_pochaiv_minea_05_jan_part1_month-of-january.md](Data/Service%20Books/Monuments/1761_Pochaiv_Menaion_%28January%29/1761_pochaiv_minea_05_jan_part1_month-of-january.md)), and Dolnytsky Part I ([Final_Dolnytsky_part1_structure.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part1_structure.md)).

### 2. Fixed Calendar vs. Dual Paschalion Matrix (2026–2027)
Fixed Menaion dates and weekdays (`Dec 20, 2026` = Sunday through `Jan 14, 2027` = Thursday) are identical on both the **Revised Julian Calendar** (UGCC in Ukraine since September 1, 2023, retaining the **Julian Paschalion**: Pascha 2026 = `2026-04-12`, Pascha 2027 = `2027-05-02`, Publican & Pharisee = `2027-02-21`) and the **Full Gregorian Calendar** (North American / diaspora Gregorian UGCC using the **Gregorian Paschalion**: Pascha 2026 = `2026-04-05`, Pascha 2027 = `2027-03-28`, Publican & Pharisee = `2027-01-17`). Because 2026 Pascha differs by 1 week, Octoechos Sunday Tones, Matins Resurrectional Gospels (Eothina), and sequential Pentecost weekday pericopes shift by `+1` under the Gregorian Paschalion:

| Sunday Date | Menaion / Cycle Title (Identical in Both) | Revised Julian + Julian Paschalion (Ukraine) | Full Gregorian + Gregorian Paschalion (Diaspora) | Primary Liturgy Pericopes |
| :--- | :--- | :--- | :--- | :--- |
| **Sun, Dec 20, 2026** | **Sunday before Nativity (Holy Ancestors / Fathers)**; Forefeast Day 1; St. Ignatius the God-bearer (`[6 SM]`) | **29th Sun. after Pentecost** — **Tone 4**, **Eothinon 7** (`John 20:1–10`) | **30th Sun. after Pentecost** — **Tone 5**, **Eothinon 8** (`John 20:11–18`) | **Holy Fathers:** `Heb 11:9–10, 17–23, 32–40`; `Matt 1:1–25` |
| **Sun, Dec 27, 2026** | **Sunday after Nativity (Holy Kinsmen: Joseph, David, James)**; Protomartyr Stephen (`[4 A+G]` / `[GT DOX]`) | **30th Sun. after Pentecost** — **Tone 5**, **Eothinon 8** (`John 20:11–18`) | **31st Sun. after Pentecost** — **Tone 6**, **Eothinon 9** (`John 20:19–31`) | **Sun. after Nativity:** `Gal 1:11–19`; `Matt 2:13–23`<br>**St. Stephen:** `Acts 6:8–7:5, 47–60`; `Matt 21:33–42` |
| **Sun, Jan 3, 2027** | **Sunday before Theophany**; Forefeast Day 2; Prophet Malachi & Martyr Gordius (`[4 A+G]`) | **31st Sun. after Pentecost** — **Tone 6**, **Eothinon 9** (`John 20:19–31`) | **32nd Sun. after Pentecost** — **Tone 7**, **Eothinon 10** (`John 21:1–14`) | **Sun. before Theophany:** `2 Tim 4:5–8`; `Mark 1:1–8` |
| **Sun, Jan 10, 2027** | **Sunday after Theophany**; St. Gregory of Nyssa & Ven. Dometian (`[4 A+G]`) | **32nd Sun. after Pentecost** — **Tone 7**, **Eothinon 10** (`John 21:1–14`) | **Sun. after Theophany + Zacchaeus** — **Tone 8**, **Eothinon 11** (`John 21:15–25`) | **Sun. after Theophany:** `Eph 4:7–13`; `Matt 4:12–17`<br>*(+ Greg. Zacchaeus: `1 Tim 4:9–15`; `Luke 19:1–10`)* |

> **Gregorian Paschalion Collision on Jan 10, 2027:** Under Gregorian Pascha (`March 28, 2027`), the Sunday of the Publican and the Pharisee falls on `January 17, 2027`, leaving only **one** Sunday (`Jan 10`) between Theophany (`Jan 6`) and the Triodion. Per Dolnytsky Part III `§3.4` Intro ([Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L607-L611), l. 656) and Footnote `[^290]` ([Final_footnotes.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_footnotes.md#L294-L297)), the 32nd Sunday (Zacchaeus) is **joined** to the Sunday after Theophany on `Jan 10`. Under the Julian Paschalion (`Pascha May 2, 2027`), Zacchaeus falls on `February 14, 2027`.

---

### 3. Master Rubrical & Structural Rules for 2026–2027

1. **Weekday Eve Topology (`Dec 24` = Thursday; `Jan 5` = Tuesday) — Royal Hours & St. Basil vs. St. John Chrysostom:**
   - Because **Nativity (`Dec 25`) falls on Friday** and **Theophany (`Jan 6`) falls on Wednesday**, both Eves (`Dec 24` Thursday and `Jan 5` Tuesday) fall on **ordinary weekdays (Monday–Friday)**.
   - **No Back-Transfer of Royal Hours:** Royal Hours + Typika are celebrated **on the morning of the Eve itself** (`Thu Dec 24` and `Tue Jan 5`); transfer to the preceding Friday occurs *only* when the Eve falls on Saturday or Sunday ([Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L999-L1079) `§§ 3.4.6–3.4.7`, `§3.5.3` l. 1704; [1891_lviv_synod_part1_decrees_faith_hierarchy.md](Data/Service%20Books/Typikon/Monuments/1891_Lviv_Provincial_Synod/1891_lviv_synod_part1_decrees_faith_hierarchy.md#L380-L386) Title IV Ch. IV `§I.2`).
   - **Typika Abbreviation on Weekday Eves:** Because the Vesperal Divine Liturgy follows on the same day, the Typika after the Ninth Royal Hour **omits** the Beatitude stichera, Epistle, Gospel, Creed, and Psalm 33, retaining `Psalms 102 & 145`, `"Only-begotten Son"`, the Beatitudes without stichera, `"Remember us, O Lord"`, `"Relax, remit, forgive"`, `"Our Father"`, Forefeast Kontakion, `Lord, have mercy (40x)`, `"All-holy Trinity"`, `"Blessed be the name of the Lord" (3x)`, and Dismissal ([Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1054-L1078) `§3.4.7`).
   - **Vesperal Divine Liturgy of St. Basil on the Eve; St. John Chrysostom on the Feast Day:** On `Thu Dec 24` and `Tue Jan 5` (late morning / midday after Royal Hours), **Great Vespers is united directly to the Divine Liturgy of St. Basil the Great** (`8` Prophecies on Dec 24; `13` Prophecies on Jan 5). Consequently, on **Nativity Day (`Fri Dec 25`)** and **Theophany Day (`Wed Jan 6`)**, the **Divine Liturgy of St. John Chrysostom** is celebrated. St. Basil is served on Dec 25 / Jan 6 *only* when the Eve falls on Saturday or Sunday—i.e., when the Feast falls on Sunday or Monday ([Ordo_Celebrationis_1996_CLEAN.md](Data/Service%20Books/Typikon/Ordo/Ordo_Celebrationis_1996_CLEAN.md#L2732-L2739) `§34` & Notes `[48]`, `[50]`; [Final_Dolnytsky_part1_structure.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part1_structure.md#L622-L628) `§1.7`; [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1004-L1005) `§3.4.6`, `§3.4.8` ll. 1096–1143; [liturgy.py](engine/resolvers/liturgy.py#L243-L259)). Private/"read" Liturgies are forbidden on both Eves ([Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1108) `§3.4.8`).
2. **All-Night Vigils (`Great Compline + Matins` vs. `Great Vespers + Matins` vs. Separate Offices):**
   - **Nativity (`Thu Dec 24` evening) & Theophany (`Tue Jan 5` evening):** Because Great Vespers was already served with St. Basil's Liturgy, the Festal All-Night Vigil begins with **Great Compline** (substituting the Festal Troparion after Part I and Festal Kontakion after Part II, concluding at the Small Doxology) **+ Litiya & Artoklasia (blessing of 5 loaves, wheat, wine, and oil) + Festal Matins + First Hour** ([Ordo_Celebrationis_1996_CLEAN.md](Data/Service%20Books/Typikon/Ordo/Ordo_Celebrationis_1996_CLEAN.md#L440-L618) `§§ 53–84` & Note `[86]` l. 2788; [Final_Dolnytsky_part1_structure.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part1_structure.md#L400-L407) `§1.3.3`; [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1170-L1183) `§3.4.8`, `§3.5.4` l. 1724).
   - **Circumcision & St. Basil (`Thu Dec 31` evening → `Fri Jan 1`, Rank `[VIGIL]`):** Afternoon **Small Vespers**, then **All-Night Vigil** uniting **Great Vespers (with Entrance, `3` Prophecies, Litiya, Artoklasia) + Festal Matins + First Hour** ([Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1556-L1606) `§3.5.1` Case 1; [Final_Dolnytsky_part5_temple.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part5_temple.md#L1239-L1249) `§5.5`).
   - **Sundays (`Dec 20, Dec 27, Jan 3, Jan 10`) & Polyeleos Weekday (`Mon Jan 11`, St. Theodosius):** Celebrated as **separate evening and morning offices**: Saturday/preceding evening **Great Vespers** (after afternoon Small Vespers on Sundays per `Ordo` `§30`) + **Small Compline**, and morning **Midnight Office + Sunday/Polyeleos Matins + First Hour** ([Ordo_Celebrationis_1996_CLEAN.md](Data/Service%20Books/Typikon/Ordo/Ordo_Celebrationis_1996_CLEAN.md#L2720-L2725) Note `[37]`; [Final_Dolnytsky_part2_general_rubrics.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part2_general_rubrics.md#L746-L786) `§2.16`).
   - **Synaxis Days (`Sat Dec 26` & `Thu Jan 7`, Rank `[GT DOX]`):** Evening of Dec 25 / Jan 6 has **Vespers with Entrance and the Great Prokeimenon** (`Tone 7` `"Who is so great a God"` on Dec 25 evening; `Tone 7` `"Our God is in heaven and on earth"` on Jan 6 evening), omitting the Kathisma because of the preceding night's Vigil; morning Matins follows the **Small type up to the Canon** (no Polyeleos or Matins Gospel) and the **Great type from the Canon to the end** (sung **Great Doxology**) ([Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1192-L1250) `§3.4.9`, `§3.5.5` ll. 1730–1786).
3. **Two-Saturday / Two-Sunday Bridge Between Nativity and Theophany (Dolnytsky Row 6):**
   - When Nativity falls on Wednesday, Thursday, or **Friday (`2026-12-25`)**, exactly **two Saturdays (`Dec 26`, `Jan 2`) and two Sundays (`Dec 27`, `Jan 3`)** fall between Nativity and Theophany, so every Saturday/Sunday Epistle and Gospel after Nativity and before Theophany is read on its own proper day with zero transfers or omissions ([Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1459-L1468) `§3.4.12` Table Row 6).
4. **Seasonal Compline, Midnight Office & Katavasia Overrides (`Dec 20 – Jan 14`):**
   - **Small Compline:** From **December 20 through January 14**, the Octoechos Canon to the Theotokos at Small Compline is **suppressed**. During the Forefeasts (`Dec 20–23`, `Jan 2–4`), the proper **Menaion Forefeast Canon / Triodion** is sung at Small Compline; during the Afterfeasts (`Dec 25–31`, `Jan 6–14`), Small Compline has **no Canon** unless a displaced minor saint's canon istransferred there ([Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L992) `§3.4.6`, `§3.4.9` l. 1228, `§3.5.5` ll. 1750, 1801).
   - **Midnight Office:** On Afterfeast days, the usual weekday/Saturday troparia after the 1st Trisagion are replaced by the **Troparion of the Feast**, and after the 2nd Trisagion by the **Kontakion of the Feast** (or of the Synaxis on `Dec 26` and `Jan 7`) ([Final_Dolnytsky_part1_structure.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part1_structure.md#L414-L420) `§1.4`; `§3.4.9` l. 1232; `§3.5.5` l. 1756).
   - **Katavasia Shift:** **Tone 1 `"Christ is born"`** from `Dec 20` through `Dec 31`; shifts at Matins of **January 1** to **Tone 2 `"The depths of the sea"`** through `Jan 14` (sung after every ode on Sundays, Vigils, Polyeleos, Synaxes, and Apodoses; after Odes 3, 6, 8, 9 on ordinary weekdays) ([Final_Dolnytsky_part1_structure.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part1_structure.md#L566) `§1.5.3`; [Final_Dolnytsky_part5_temple.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part5_temple.md#L521-L522) `§5.3.I`).
5. **Great & Lesser Sanctifications of Water:**
   - **Great Sanctification of Water (Jordan Blessing):** Celebrated **twice** in UGCC parish law: **(1)** on **Tuesday, January 5** immediately after the Prayer behind the Ambo of the Vesperal Divine Liturgy of St. Basil (inside the church/narthex), and **(2)** more solemnly on **Wednesday, January 6** after the Prayer behind the Ambo of the Festal Divine Liturgy of St. John Chrysostom (with procession to an outdoor river/well/cross of ice or tetrapod) ([Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1106) `§3.4.8`, `§3.5.4` ll. 1708–1722; [1891_lviv_synod_part1_decrees_faith_hierarchy.md](Data/Service%20Books/Typikon/Monuments/1891_Lviv_Provincial_Synod/1891_lviv_synod_part1_decrees_faith_hierarchy.md#L380-L386) Title IV Ch. IV `§I.2`; [1606_striatyn_balaban_trebnyk_complete.md](Data/Service%20Books/Monuments/1606_Striatyn_Euchologion___Trebnyk_of_Teodor_%26_Hedeon_Balaban/1606_striatyn_balaban_trebnyk_complete.md#L5816-L5885) Part XXXI).
   - **Lesser Sanctification of Water:** Not obligatorily bound to every 1st of the month in modern UGCC rubrics (Dolnytsky fn. `[^454]` in [Dolnytsky_Typikon_Master.md](Data/Service%20Books/Typikon/Dolnytsky_Typikon_Master.md#L13098-L13102) notes the ancient monthly 1st-of-the-month obligation ceased outside August 1), **except**: **(a)** obligatorily before/at the Liturgy (after the Prayer behind the Ambo) on the parish's **Patronal / Temple Feast** ([Dolnytsky_Typikon_Master.md](Data/Service%20Books/Typikon/Dolnytsky_Typikon_Master.md#L9266) `§5.2.1`) if the parish patron falls on `Dec 20–Jan 5` or `Jan 7–14` (never `Jan 6`, which has the Great Sanctification), and **(b)** optionally on **January 1** (1st of the month / Civil New Year Moleben, *"and whenever thou wilt, for every necessity"* per [1606_striatyn_balaban_trebnyk_complete.md](Data/Service%20Books/Monuments/1606_Striatyn_Euchologion___Trebnyk_of_Teodor_%26_Hedeon_Balaban/1606_striatyn_balaban_trebnyk_complete.md#L5633) Part XXX and [1891_lviv_synod_part1_decrees_faith_hierarchy.md](Data/Service%20Books/Typikon/Monuments/1891_Lviv_Provincial_Synod/1891_lviv_synod_part1_decrees_faith_hierarchy.md#L389) Title IV Ch. IV `§II.3`).
6. **Fasting & Prostration Discipline:**
   - **Dec 20–23:** Final days of the Nativity Fast (*Pylypivka*) — no meat/dairy/eggs (wine & oil on Sun Dec 20 and Tue Dec 22; strict/xerophagy on Mon Dec 21 & Wed Dec 23 in classical monastic Typikon; abstention from meat on Wed/Fri under the 1966 Slipyj Particular Law norms in [Final_Dolnytsky_intro.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_intro.md#L214-L218)).
   - **Thu Dec 24 (Eve of Nativity):** **Strict Fast & Abstinence** (no meat, dairy, or eggs; Holy Supper / *Sviata Vecheria* after the Vesperal Liturgy / first evening star; [Final_Dolnytsky_intro.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_intro.md#L217)). Prostrations cease from Great Vespers of Dec 24 ([Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1142) `§3.4.8`).
   - **Dec 25 – Jan 4 (*Zahalnytsia* / Compact Fast-Free Period):** Complete dispensation from all fasting and abstinence, including **Friday Dec 25**, **Wednesday Dec 30**, and **Friday Jan 1** ([Final_Dolnytsky_intro.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_intro.md#L215); [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1190) `§3.4.8`; [Final_footnotes.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_footnotes.md#L732-L734) fn. `[^727]`).
   - **Tue Jan 5 (Eve of Theophany / *Paramon*):** **Strict Fast & Abstinence** ([Final_Dolnytsky_intro.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_intro.md#L217); `§3.5.3` l. 1704; fn. `[^346]`).
   - **Wed Jan 6 (Holy Theophany):** **Fast-Free** (Great Feast of the Lord overrides Wednesday abstinence: [Final_Dolnytsky_intro.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_intro.md#L215); fn. `[^727]`).
   - **Jan 7–14 (Afterfeast of Theophany):** Regular Wednesday/Friday discipline resumes (`Fri Jan 8` and `Wed Jan 13`), mitigated to wine & oil in the classical Typikon (`02b_05_january.json`), or Friday meat abstinence under 1966 UGCC Particular Law ([Final_Dolnytsky_intro.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_intro.md#L216)).

---

## II. Complete Day-by-Day Maximal Parish Schedule (Dec 20, 2026 – Jan 14, 2027)

*(Each liturgical day begins at Vespers on the **preceding civil evening**, per [Ordo_Celebrationis_1996_CLEAN.md](Data/Service%20Books/Typikon/Ordo/Ordo_Celebrationis_1996_CLEAN.md#L213-L216) `§23`.)*

---

### Day 1 — Sunday, December 20, 2026
**Sunday before the Nativity of Christ (Holy Ancestors / Fathers); Forefeast of Nativity (Day 1); Hieromartyr Ignatius the God-bearer**  
- **Rank:** Sunday + Polyeleos Floating Feast of Holy Fathers + Forefeast + Six-Stichera Saint (`[6 SM]`) — [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L878-L982) `§3.4.5`; [02k_logic_collisions.json](json_db/02k_logic_collisions.json#L3170-L3215)  
- **Tone & Eothinon:** **Tone 4, Eothinon 7** *(Julian Paschalion, 29th Sun.)* | **Tone 5, Eothinon 8** *(Gregorian Paschalion, 30th Sun.)*  
- **Vestments & Fast:** Bright (Gold/White); Nativity Fast (wine & oil permitted).
- **Liturgical Cycle:**
  1. **Sat Dec 19 Afternoon — Small Vespers:** `4` Resurrectional stichera, Sunday Aposticha, Resurrectional Troparion & Kontakion (`Ordo` `§30`).
  2. **Sat Dec 19 Evening — Great Vespers:** Full Kathisma 1 (*"Blessed is the man"*); At Psalm 140 (*Lord, I Call*): `10` stichera (`4` Resurrectional + `3` Holy Fathers + `3` St. Ignatius [or Forefeast per `§3.4.5` Case 2 ll. 920–930]); *Glory*: Holy Fathers; *Both now*: Dogmatic Theotokion of the Tone; **Entrance with Censer**; Prokeimenon `"The Lord is King"` (Tone 6); **`3` Old Testament Readings of the Holy Fathers** (`Gen 14:14–20`; `Deut 1:8–11, 15–17`; `Deut 10:14–21` per [1761_pochaiv_minea_04_dec_part1_month-of-december.md](Data/Service%20Books/Monuments/1761_Pochaiv_Menaion_%28December%29/1761_pochaiv_minea_04_dec_part1_month-of-december.md#L5275-L5278); note: if St. Ignatius's Polyeleos/Vigil rank is kept locally, `Wis 3:1–9; 5:15–6:3; 4:7–15` are also appointed); Resurrectional Aposticha (*Glory*: Fathers; *Both now*: Forefeast); Dismissal Troparia: Resurrectional, *Glory*: Fathers (and Ignatius), *Both now*: Forefeast (`"Prepare, O Bethlehem"`, Tone 4).
  3. **Sat Dec 19 Night — Small Compline:** **Octoechos Theotokos Canon omitted**; **Forefeast Canon of Nativity** is sung (`§3.4.6` l. 992); Kontakia of Fathers & Forefeast.
  4. **Sun Dec 20 Early Morning — Sunday Midnight Office:** Kathisma 9? No—Triadic Canon of the Tone + `"It is truly right"`, Triadika, Hypakoe of the Tone (`Ordo` `§§ 67–69`).
  5. **Sun Dec 20 Morning — Sunday Matins + First Hour:** `"God is the Lord"` (Resurrectional Troparion `2x`, Fathers/Ignatius, *Both now*: Forefeast); Kathismata `2 & 3` + Resurrectional Sessional Hymns; Kathisma 17 / Evlogitaria (`"Blessed are You, O Lord"`, Tone 5); Hypakoe & Gradual Hymns of the Tone; Matins Gospel: **Eothinon 7** (`John 20:1–10`, Jul.) or **Eothinon 8** (`John 20:11–18`, Greg.); `"Having beheld the Resurrection"`; Psalm 50; Canons (`14`: Resurrection `4` + Forefeast `4` + Holy Fathers `6` [with St. Ignatius at Compline/combined per `§3.4.5` l. 946]); **Katavasia (every ode):** Tone 1 `"Christ is born"` (`§5.3.I` l. 521); After Ode 3: Kontakion/Ikos of Forefeast & Sessional Hymns of Ignatius/Fathers; After Ode 6: Kontakion & Ikos of Holy Fathers; Ode 9: `"More honorable"` (sung); Exapostilaria (Eothinon + Fathers + Forefeast); Praises (`8`: `4` Resurrectional + `4` Holy Fathers; *Glory*: Gospel Sticheron; *Both now*: `"Most blessed are You"`); **Great Doxology**; Resurrectional Troparion; **First Hour** appended directly (`Ordo` `§82`).
  6. **Sun Dec 20 Mid-Morning — Third & Sixth Hours + Divine Liturgy of St. John Chrysostom:**
     - **Typical Psalms & Beatitudes** (`6` of Tone + `4` of Fathers Ode 3 [or `4` Tone + `4` Fathers Ode 3 + `4` Forefeast Ode 6]).
     - **Entrance:** Sunday (`"Come, let us worship... risen from the dead"`); Troparia: Resurrectional, Holy Fathers, St. Ignatius, Forefeast; Kontakia: Resurrectional, Holy Fathers, *Glory*: St. Ignatius, *Both now*: Forefeast (`"Today the Virgin comes to the cave"`, Tone 3) (`§2.8` l. 430; `§3.4.5` ll. 972–980).
     - **Trisagion**; **Prokeimenon:** Tone 4 Song of the Fathers (`"Blessed are You, O Lord, the God of our fathers"`).
     - **Epistle:** `Hebrews 11:9–10, 17–23, 32–40` (Holy Fathers; + Ignatius `Heb 10:32–38` if kept).
     - **Alleluia:** Tone 4 (`"O God, with our ears have we heard"`).
     - **Gospel:** `Matthew 1:1–25` (Genealogy & Birth of Christ; + Ignatius `Mark 9:33–41` if kept).
     - **Megalynarion:** `"It is truly right"`; **Communion Hymn:** `"Praise the Lord from the heavens"` + `"Rejoice in the Lord, O you righteous"`.

---

### Day 2 — Monday, December 21, 2026
**Forefeast of Nativity (Day 2); Martyr Juliana of Nicomedia (`[4 TR]`)**  
- **Citations:** [Final_Dolnytsky_part2_general_rubrics.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part2_general_rubrics.md#L472-L506) `§2.10`; [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L984-L996) `§3.4.6`  
- **Vestments & Fast:** Bright/Red; Nativity Fast (strict/meatless weekday).
- **Liturgical Cycle:**
  1. **Sun Dec 20 Evening — Daily Vespers:** No Kathisma (`§1.1` Sunday evening rule); Psalm 140 (`6`: `3` Forefeast + `3` Martyr; *Glory, both now*: Forefeast); No Entrance; Prokeimenon `"Behold now, bless the Lord"` (Tone 8); Forefeast Aposticha; Troparia: Martyr Juliana, *Glory, both now*: Forefeast.
  2. **Small Compline:** **Forefeast Canon / Triodion** from Menaion (no Octoechos Theotokos Canon, `§3.4.6` l. 992); Kontakion of Forefeast.
  3. **Mon Dec 21 Morning — Daily Midnight Office** (Kathisma 17) **+ Daily Matins:** `"God is the Lord"` (Forefeast Troparion `2x`, *Glory*: Martyr, *Both now*: Forefeast); `2` Kathismata; Canons: Forefeast (`6`) + Martyr (`4`), **Katavasia `"Christ is born"`** after Odes 3, 6, 8, 9; `"More honorable"`; Exapostilarion of Martyr & Forefeast; Read Praises (`Ps 148–150`); Forefeast Aposticha; **Small Doxology** (read); Litanies & Dismissal + **First Hour**.
  4. **Hours III, VI (+ IX) + Divine Liturgy of St. John Chrysostom:** Daily Antiphons; Troparia of Forefeast, Angels/Temple, & Martyr; *Glory*: Kontakion of Martyr/Temple, *Both now*: Forefeast Kontakion; Weekday Prokeimenon Tone 4 (`"He makes His angels spirits"`); **Epistle & Gospel:** `Hebrews 8:7–13` & `Mark 8:11–21` *(Jul. Wk 30 Mon)* | `Hebrews 11:17–31` & `Mark 9:42–10:1` *(Greg. Wk 31 Mon)*; `"It is truly right"`; Communion `"He makes His angels spirits"`.

---

### Day 3 — Tuesday, December 22, 2026
**Forefeast of Nativity (Day 3); Great Martyr Anastasia (`[4 A+G]`)**  
- **Citations:** Dolnytsky `§2.10`, `§3.4.6`; [Final_Dolnytsky_part5_temple.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part5_temple.md#L721) `§5.3.4`  
- **Vestments & Fast:** Bright/Red; Nativity Fast (wine & oil).
- **Liturgical Cycle:**
  1. **Mon Dec 21 Evening — Daily Vespers:** Kathisma 18; Psalm 140 (`6`: `3` Forefeast + `3` St. Anastasia; *Glory*: Saint, *Both now*: Forefeast); Prokeimenon of Monday Evening (Tone 4); Forefeast Aposticha; Troparia: St. Anastasia, *Glory, both now*: Forefeast.
  2. **Small Compline:** **Menaion Forefeast Canon / Triodion** (`§3.4.6` l. 992); Kontakia of Saint & Forefeast.
  3. **Tue Dec 22 Morning — Daily Midnight Office + Daily Matins + First Hour:** `"God is the Lord"` (Forefeast + St. Anastasia); `2` Kathismata; Canons: Forefeast (`6`) + St. Anastasia (`4`), Katavasia `"Christ is born"` (Odes 3, 6, 8, 9); `"More honorable"`; Read Praises; Forefeast Aposticha; **Small Doxology** + **First Hour**.
  4. **Hours III, VI (+ IX) + Divine Liturgy of St. John Chrysostom:** Daily Antiphons; Troparia of Forefeast & St. Anastasia; *Glory*: Kontakion of St. Anastasia, *Both now*: Forefeast Kontakion; Prokeimenon of Forerunner (Tone 7) & Martyr (Tone 4 `"Wondrous is God in His saints"`); **Epistles:** Weekday (`Heb 9:8–10, 15–23` [Jul.] | `Heb 12:14–27` [Greg.]) + Martyr (`2 Tim 2:1–10` or `2 Cor 6:1–10`); **Gospels:** Weekday (`Mark 8:22–26` [Jul.] | `Mark 10:2–12` [Greg.]) + Martyr (`John 15:17–16:2` or `Luke 7:36–50`); Communion `"In everlasting remembrance"`.

---

### Day 4 — Wednesday, December 23, 2026
**Forefeast of Nativity (Day 4); Ten Holy Martyrs of Crete (`[4 A+G]`)**  
- **Citations:** Dolnytsky `§2.10`, `§3.4.6` ll. 988–996  
- **Vestments & Fast:** Bright/Red; Nativity Fast (strict Wednesday abstinence).
- **Liturgical Cycle:**
  1. **Tue Dec 22 Evening — Daily Vespers:** Kathisma 18; Psalm 140 (`6`: `3` Forefeast + `3` Martyrs; *Glory, both now*: Forefeast); Prokeimenon of Tuesday Evening (Tone 1); Forefeast Aposticha; Troparia: Martyrs, *Glory, both now*: Forefeast.
  2. **Small Compline:** **Menaion Forefeast Triodion/Canon** (note: `§3.4.6` l. 996 notes the Royal Hours psalms/stichera are *not* transferred here because Dec 24 is Thursday!).
  3. **Wed Dec 23 Morning — Daily Midnight Office + Daily Matins + First Hour:** `"God is the Lord"` (Forefeast + Martyrs); `2` Kathismata; Canons: Forefeast (`6`/`8`) + Martyrs (`4`), Katavasia `"Christ is born"` (Odes 3, 6, 8, 9); `"More honorable"`; **Sung Praises** (`4` Forefeast stichera per `§3.4.6` l. 995 on Dec 22–24); Forefeast Aposticha; **Small Doxology** + **First Hour** (*note: First Hour concludes separately today if Royal Hours begin fresh on Thursday morning*).
  4. **Hours III, VI (+ IX) + Divine Liturgy of St. John Chrysostom:** Daily Antiphons; Troparia of Forefeast & Martyrs; *Glory*: Martyrs, *Both now*: Forefeast; Prokeimenon Tone 3 (Theotokos) & Tone 4 (Martyrs); **Epistles:** Weekday (`Heb 10:1–18` [Jul.] | `James 1:1–18` [Greg.]) + Martyrs (`Eph 6:10–17` or `2 Tim 2:1–10`); **Gospels:** Weekday (`Mark 8:30–34` [Jul.] | `Mark 10:11–16` [Greg.]) + Martyrs (`Luke 21:12–19` or `John 15:17–16:2`); Communion `"I will take the cup of salvation"` + `"Rejoice in the Lord"`.

---

### Day 5 — Thursday, December 24, 2026
**Eve of the Nativity of Our Lord (*Navechiria Rizdva*); Venerable Martyr Eugenia (`[4 NO]`)**  
- **Rank:** Strict Fast Eve of a Great Feast of the Lord on a Weekday (`Thursday`) — [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1000-L1183) `§§ 3.4.6–3.4.8`; [Ordo_Celebrationis_1996_CLEAN.md](Data/Service%20Books/Typikon/Ordo/Ordo_Celebrationis_1996_CLEAN.md#L2732-L2739) `§34` & Notes `[48]`, `[50]`; [02h_logic_royal_hours.json](json_db/02h_logic_royal_hours.json); [02f_logic_vesperal_liturgy.json](json_db/02f_logic_vesperal_liturgy.json)  
- **Vestments & Fast:** **Violet/Dark** for Matins & Royal Hours (`§3.4.7` l. 1022 & fn. `[^308]`), shifting to **Bright (White/Gold)** for Vesperal Liturgy & All-Night Vigil; **Strict Fast & Abstinence** all day until *Sviata Vecheria*.
- **Liturgical Cycle:**
  1. **Wed Dec 23 Evening — Daily Vespers:** Kathisma 18; Psalm 140 (`6`: `3` Eve + `3` St. Eugenia; *Glory, both now*: Eve); Prokeimenon Tone 5; Eve Aposticha; Troparia: St. Eugenia, *Glory, both now*: Eve (`"Mary was once enrolled with the aged Joseph"`, Tone 4).
  2. **Wed Dec 23 Night — Small Compline:** Menaion Eve Triodion/Canon (`§3.4.6` l. 992); Kontakion `"Today the Virgin comes to the cave"` (Tone 3).
  3. **Thu Dec 24 Early Morning — Daily Midnight Office + Eve Matins:** `"God is the Lord"` (Eve Troparion `"Mary was once enrolled"` `2x`, *Glory*: St. Eugenia, *Both now*: Eve); `2` Kathismata; Canons of Eve (`6`) & St. Eugenia (`4`), Katavasia `"Christ is born"`; Sung Praises (`4` Eve); Eve Aposticha; **Small Doxology**; Litanies & **Full Dismissal** (*First Hour is NOT appended to Matins because the Royal Hours are sung separately at ~8:00 AM*, `§3.4.7` l. 1018).
  4. **Thu Dec 24 Morning (~8:00 AM) — ROYAL HOURS OF NATIVITY + ABBREVIATED TYPIKA** ([Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1014-L1079) `§3.4.7`; [1761_pochaiv_minea_04_dec_part1_month-of-december.md](Data/Service%20Books/Monuments/1761_Pochaiv_Menaion_%28December%29/1761_pochaiv_minea_04_dec_part1_month-of-december.md#L7866-L8095)):
     - Holy Doors open; Priest brings the Holy Gospel out to a tetrapod/analogion in the middle of the nave; full censing at Hours I & IX, lesser censing at Hours III & VI (`§3.4.7` ll. 1022–1050).
     - **First Royal Hour:** Psalms `5, 44, 45`; Troparion `"Mary was once enrolled"` (Tone 4); `3` Idiomela of Sophronius of Jerusalem (`"Prepare, O Bethlehem"`, `"Now the prophetic sign"`, `"Thus says Joseph to the Virgin"`); Prokeimenon Tone 4 (`"The Lord said to Me"`); **Prophecy:** `Micah 5:2–4`; **Epistle:** `Hebrews 1:1–12`; **Gospel:** `Matthew 1:18–25`; Kontakion `"Today the Virgin comes"`.
     - **Third Royal Hour:** Psalms `66, 86, 50` *(or `16, 66, 86` per `02h_logic_royal_hours.json`)*; Idiomela (`"This is our God"`, `"Before Your birth"`, `"Joseph, tell us"`); Prokeimenon Tone 4 (`"Unto us a Child is born"`); **Prophecy:** `Baruch 3:35–4:4`; **Epistle:** `Galatians 3:23–29`; **Gospel:** `Luke 2:1–20`.
     - **Sixth Royal Hour:** Psalms `71, 131, 90` *(or `53, 71, 131`)*; Idiomela (`"Come, O faithful"`, `"Hear, O heaven"`, `"Come, O Christ-bearing people"`); Prokeimenon Tone 4 (`"From the womb before the morning star"`); **Prophecy:** `Isaiah 7:10–16; 8:1–4, 8–10`; **Epistle:** `Hebrews 1:10–2:3`; **Gospel:** `Matthew 2:1–12`.
     - **Ninth Royal Hour:** Psalms `109, 110, 85` *(or `83, 109, 110`)*; Idiomela (`"Herod was astonished"`, `"When Joseph was wounded with sorrow"`, and solemn canonarch proclamation in center of church: **Tone 6 `"Today He Who holds the whole creation in His hand is born of the Virgin"`**); Prokeimenon Tone 4 (`"Mother Zion shall say"`); **Prophecy:** `Isaiah 9:6–7`; **Epistle:** `Hebrews 2:11–18`; **Gospel:** `Matthew 2:13–23`.
     - **Abbreviated Typika** (`Psalms 102 & 145`, `"Only-begotten Son"`, Beatitudes without stichera, `"Remember us"`, `"Relax, remit"`, `"Our Father"`, Kontakion `"Today the Virgin comes"`, `40x Lord, have mercy`, `"Blessed be the name"`, Dismissal; `§3.4.7` ll. 1054–1078).
  5. **Thu Dec 24 Midday / Early Afternoon — VESPERAL DIVINE LITURGY OF ST. BASIL THE GREAT** ([Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1096-L1143) `§3.4.8`; [02f_logic_vesperal_liturgy.json](json_db/02f_logic_vesperal_liturgy.json#L88-L148)):
     - Begins with `"Blessed is the Kingdom"` (`Ordo` `§34` Note `[50]`), Psalm 103, Litany of Peace, No Kathisma; At Psalm 140: **`8` Festal Idiomela of Nativity** (Tone 2, `"Come, let us rejoice in the Lord"`; *Glory, both now*: `"When Augustus reigned alone upon earth"`).
     - **Little Entrance with the Holy Gospel** (`"O Joyful Light"`); Prokeimenon of Thursday Evening (Tone 6: `"My help comes from the Lord"`).
     - **`8` Old Testament Prophecies of Nativity:**
       1. `Genesis 1:1–13`
       2. `Numbers 24:2–3, 5–9, 17–18`
       3. `Micah 5:2–4` — followed by **Tone 6 Troparion `"Secretly You were born in the cave"`** + verses of `Psalm 86`
       4. `Isaiah 11:1–10`
       5. `Baruch 3:35–4:4`
       6. `Daniel 2:31–36, 44–45` — followed by **Tone 6 Troparion `"You shone forth from a Virgin"`** + verses of `Psalm 92`
       7. `Isaiah 9:6–7`
       8. `Isaiah 7:10–16; 8:1–4, 9–10`
     - Small Litany (`"For holy are You, O our God"`) + **Trisagion** (`"Holy God"` — *not* `"As many as"` on the Eve, `§3.4.8` l. 1134).
     - **Prokeimenon:** Tone 1 (`"The Lord said to Me: You are My Son, today have I begotten You"`).
     - **Epistle:** `Hebrews 1:1–12`.
     - **Alleluia:** Tone 5 (`"The Lord said to my Lord: Sit at My right hand"`).
     - **Gospel:** `Luke 2:1–20`.
     - **Anaphora of St. Basil the Great:** Megalynarion `"In You, O Woman full of grace"` *(note: Dolnytsky `§3.4.8` l. 1136 notes later Sluzhebnyk editions also print Nativity Ode 9 Irmos)*; Communion Hymn `"Praise the Lord from the heavens"`; `"We have seen the true light"`; Dismissal.
     - **Candle Ceremony in Nave:** Immediately after Dismissal, a lighted candle (representing the Star of Bethlehem) is set on the tetrapod in the center of the church, and clergy and choir chant the **Nativity Troparion (`"Your Nativity, O Christ our God"`, Tone 4)** and *Glory, both now*, **Nativity Kontakion (`"Today the Virgin gives birth to the Transcendent One"`, Tone 3)** (`§3.4.8` l. 1139).

---

### Day 6 — Friday, December 25, 2026
**THE NATIVITY IN THE FLESH OF OUR LORD, GOD, AND SAVIOR JESUS CHRIST (`[LORD]`)**  
- **Citations:** [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1170-L1191) `§3.4.8`; [Ordo_Celebrationis_1996_CLEAN.md](Data/Service%20Books/Typikon/Ordo/Ordo_Celebrationis_1996_CLEAN.md#L440-L618) `§§ 53–84` & Note `[86]`; [liturgy.py](engine/resolvers/liturgy.py#L243-L259)  
- **Vestments & Fast:** **Bright (White/Gold)**; **Fast-Free** (*Zahalnytsia* begins; Friday abstinence abolished).
- **Liturgical Cycle:**
  1. **Thu Dec 24 Evening / Night — FESTAL ALL-NIGHT VIGIL OF NATIVITY (`Great Compline + Litiya + Festal Matins + First Hour`):**
     - **Great Compline:** Opening with censing; Part I (`Ps 4, 6, 12, 24, 30, 90`), **`"God is with us!"`** sung solemnly by alternating choirs, Creed, prayers; **instead of `"Illumine my eyes"`**, chant **Nativity Troparion** (`"Your Nativity"`). Part II (`Ps 50, 101`, Prayer of Manasseh); **instead of `"Have mercy on us, O Lord"`**, chant **Nativity Kontakion** (`"Today the Virgin gives birth"`). Part III (`Ps 69, 142`), **Sung Great/Small Doxology** (Compline text) → proceeds directly into **Litiya** (`Ordo` `§64`, `§84` Note `[86]`; `§1.3.3` l. 402; `§3.4.8` ll. 1170–1176).
     - **Litiya & Artoklasia (in Narthex):** `4` Nativity Litiya stichera (Tone 1, `"Heaven and earth are united today"`, *Glory*: Tone 5, *Both now*: Tone 6), Litiya prayers; Aposticha going back into nave; **Blessing of Five Loaves, Wheat, Wine, and Oil** singing **`"Your Nativity, O Christ our God"` (`3x`)**; Psalm 33 to `"shall not lack any good thing"`.
     - **Festal Matins:** `"Blessed be He Who comes"` / Six Psalms; `"God is the Lord"` + **Nativity Troparion (`3x`)**; Kathismata (`2` & `3`) + Festal Sessional Hymns; **Polyeleos** (`Psalms 134 & 135`) + **Festal Magnification** (*"We magnify You, O Christ the Giver of Life, Who for our sakes are now born in the flesh of the unwedded and Most Pure Virgin Mary"*); Festal Sessional Hymn; **1st Antiphon of Tone 4** (`"From my youth"`); Festal Prokeimenon Tone 4 (`"From the womb before the morning star"`); **Matins Gospel:** `Matthew 1:18–25`; Psalm 50 + Festal Post-Gospel Sticheron (Tone 6 `"All things are filled with joy today"`); **Two Nativity Canons** (Cosmas of Maiuma `"Christ is born"` + Iambic Canon of John of Damascus `"Saved the people"`, `14` troparia total) with **Katavasia `"Christ is born"`** after every ode; After Ode 3: Hypakoe (Tone 8); After Ode 6: Kontakion (`"Today the Virgin gives birth"`) & Ikos (`"Bethlehem has opened Eden"`); **Ode 9:** Festal Megalynaria (`"Magnify, O my soul..."` — `"More honorable"` is **not** sung); Festal Exapostilarion (`"Our Savior, the Dayspring from the East"`, `3x`); **Praises** (`4` Festal stichera, Tone 4; *Glory*: Tone 6 `"When it was time"`; *Both now*: Tone 2 `"Today Christ is born in Bethlehem"`); **Sung Great Doxology**; Nativity Troparion; Litanies & Festal Dismissal; Anointing with blessed oil + **First Hour** (Nativity Troparion & Kontakion).
  2. **Fri Dec 25 Morning — Third & Sixth Hours + FESTAL DIVINE LITURGY OF ST. JOHN CHRYSOSTOM** (*St. Basil is NOT served today because St. Basil was served on Thursday Eve*, `§3.4.6` l. 1004):
     - **Festal Antiphons of Nativity:** Antiphon 1 (`Ps 110`, refrain *"Through the prayers of the Theotokos"*), Antiphon 2 (`Ps 111`, refrain *"Save us, O Son of God, born of the Virgin, who sing to You: Alleluia"* + `"Only-begotten Son"`), Antiphon 3 (`Ps 109`, refrain = **Nativity Troparion**).
     - **Entrance Hymn (Isodikon):** *"From the womb before the morning star have I begotten You; the Lord has sworn and will not repent: You are a priest forever according to the order of Melchizedek. Save us, O Son of God, born of the Virgin..."*
     - **Hymns:** Nativity Troparion (`Tone 4`), *Glory, both now*, Nativity Kontakion (`Tone 3`).
     - **Instead of Trisagion:** **`"As many as have been baptized into Christ, have put on Christ. Alleluia"`** ([liturgy.py](engine/resolvers/liturgy.py#L712)).
     - **Prokeimenon:** Tone 8 (`"Let all the earth worship You and sing to You"`).
     - **Epistle:** `Galatians 4:4–7`.
     - **Alleluia:** Tone 1 (`"The heavens declare the glory of God"`).
     - **Gospel:** `Matthew 2:1–12` (Adoration of the Magi).
     - **Instead of `"It is truly right"`:** Ode 9 Refrain + Irmos (`"Magnify, O my soul, the Virgin more honorable... Mystical paradise are You, O Theotokos"`, Tone 1).
     - **Communion Hymn:** `"The Lord has sent redemption to His people. Alleluia"`; **Instead of `"We have seen the true light"`:** Nativity Troparion (`liturgy.py` l. 1351); Festal Dismissal (*"May He Who was born in a cavern and lay in a manger for our salvation, Christ our true God..."*).
     - *(If Nativity is the Parish Temple Patron: **Lesser Sanctification of Water** per `§5.2.1`.)*

---

### Day 7 — Saturday, December 26, 2026
**Saturday after Nativity; Synaxis of the Most Holy Theotokos and St. Joseph the Betrothed (`[GT DOX]`); Hieromartyr Euthymius of Sardis (transferred)**  
- **Citations:** [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1192-L1260) `§3.4.9` & `§3.4.10` Case 1 (ll. 1332–1340)  
- **Vestments & Fast:** Bright (White/Gold, or Marian Blue/Gold); **Fast-Free**.
- **Liturgical Cycle:**
  1. **Fri Dec 25 Evening — Festal Vespers with Entrance:** **No Kathisma** (omitted due to preceding Vigil, `§3.4.9` l. 1205); Psalm 140 (`8` Festal stichera, Tone 2; *Glory, both now*: Tone 8 `"Come, let us sing the praises of the Mother of the Savior"`); **Entrance with Censer**; **Great Prokeimenon, Tone 7:** **`"Who is so great a God as our God? You are the God Who alone works wonders"`** (`3` verses); Festal Aposticha; Nativity Troparion (`3x` or *Glory, both now* Theotokion per `§3.4.9` l. 1222).
  2. **Small Compline:** **No Canon** (or Canon of Hieromartyr Euthymius if read here per `§3.4.9` l. 1200; Octoechos Theotokos Canon omitted, l. 1228); Kontakion of the Synaxis (`"He Who before the morning star"`, Tone 6).
  3. **Sat Dec 26 Morning — Saturday Midnight Office** (Kathisma 9; Nativity Troparion after 1st Trisagion, Synaxis Kontakion after 2nd Trisagion, `§3.4.9` l. 1232) **+ Synaxis Matins + First Hour:** *Small Matins up to Canon, Great Matins from Canon to end* (`§3.4.9` l. 1234): `"God is the Lord"` + Nativity Troparion (`3x`); `2` Kathismata + Festal Sessional Hymns; Psalm 50 (no Polyeleos or Matins Gospel); **Both Nativity Canons** (`14`), Katavasia `"Christ is born"`; After Ode 3: Nativity Hypakoe/Sessional; After Ode 6: **Kontakion & Ikos of the Synaxis** (`"He Who before the morning star"`, Tone 6); Ode 9: Festal Megalynaria (no `"More honorable"`); Exapostilarion of Nativity (`3x`); Praises (`4` Nativity; *Glory*: Tone 6 `"Today the invisible nature"`; *Both now*: `"Today Christ is born"`); **Sung Great Doxology**; Nativity Troparion + **First Hour**.
  4. **Hours III, VI (+ IX) + Divine Liturgy of St. John Chrysostom:**
     - **Antiphons:** Daily/Festal Antiphons of Nativity (`§3.4.9` l. 1252: 1st & 2nd Festal, 3rd with Nativity Troparion; Entrance `"From the womb"` / `"Blessed is He"`).
     - **Hymns:** Nativity Troparion; *Glory*: Kontakion of the Synaxis (Tone 6), *Both now*: Nativity Kontakion (Tone 3).
     - **Trisagion** (`"Holy God"`); **Prokeimenon:** Tone 3 Magnificat (`"My soul magnifies the Lord"`).
     - **Epistles (`2`):** **(1) Saturday after Nativity:** `1 Timothy 6:11–16`; **(2) Synaxis:** `Hebrews 2:11–18` (`§3.4.10` Case 1 l. 1338).
     - **Alleluia:** Tone 8 (`"Arise, O Lord, into Your resting place"`).
     - **Gospels (`2`):** **(1) Saturday after Nativity:** `Matthew 12:15–21`; **(2) Synaxis:** `Matthew 2:13–23` (Flight into Egypt).
     - **Instead of `"It is truly right"`:** Ode 9 Irmos of Nativity; **Communion Hymn:** `"The Lord has sent redemption"` + `"Blessed are they whom You have chosen"`; Post-Communion: Nativity Troparion.

---

### Day 8 — Sunday, December 27, 2026
**Sunday after the Nativity of Christ: Holy & Righteous Kinsmen of God (Joseph the Betrothed, King David, and James the Brother of the Lord); Holy Protomartyr & Archdeacon Stephen (`[4 A+G]` / `[GT DOX]`); *(Ven. Theodore Graptos `[4 TR]` transferred/Compline)***  
- **Citations:** [Final_Dolnytsky_part2_general_rubrics.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part2_general_rubrics.md#L610-L660) `§2.13`; [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1368-L1416) `§3.4.11` & `§3.4.13` l. 1492; [Final_footnotes.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_footnotes.md#L735-L738) fn. `[^728]` *(1901 Lviv Ordinariate elevating St. Stephen to `[GT DOX]`)*  
- **Tone & Eothinon:** **Tone 5, Eothinon 8** *(Julian, 30th Sun.)* | **Tone 6, Eothinon 9** *(Gregorian, 31st Sun.)*  
- **Vestments & Fast:** Bright (Gold/White or Festive Red); **Fast-Free**.
- **Liturgical Cycle:**
  1. **Sat Dec 26 Afternoon — Small Vespers** (`Ordo` `§30`).
  2. **Sat Dec 26 Evening — Great Vespers:** Kathisma 1 (full); Psalm 140 (`10`: `4` Resurrectional + `3` Holy Kinsmen + `3` St. Stephen; *Glory*: Holy Kinsmen [`"Make memory of David"`, Tone 6], *Both now*: Dogmatic Theotokion of the Tone); **Entrance with Censer**; Prokeimenon `"The Lord is King"`; Resurrectional Aposticha (*Glory*: St. Stephen, *Both now*: Nativity); Dismissal Troparia: Resurrectional, St. Stephen, *Glory*: Holy Kinsmen (`"Proclaim the wonder, O Joseph"`, Tone 2), *Both now*: Nativity (`§3.4.11` l. 1384).
  3. **Small Compline:** Canon of Ven. Theodore Graptos (displaced second saint per `§2.13` l. 614; no Octoechos Theotokos Canon); Kontakia of St. Stephen, Holy Kinsmen, & Nativity.
  4. **Sun Dec 27 Early Morning — Sunday Midnight Office** (Triadic Canon of the Tone).
  5. **Sun Dec 27 Morning — Sunday Matins + First Hour:** `"God is the Lord"` (Resurrectional `2x`, St. Stephen, Holy Kinsmen, *Both now*: Nativity); `2` Kathismata + Resurrectional Sessional Hymns; Evlogitaria; Hypakoe & Graduals of the Tone; **Matins Gospel:** **Eothinon 8** (`John 20:11–18`, Jul.) | **Eothinon 9** (`John 20:19–31`, Greg.); `"Having beheld the Resurrection"`; Psalm 50; Canons (`14`: Resurrection `4` + Nativity `4` + St. Stephen `3` + Holy Kinsmen `3` [or Resurrection `4` + Kinsmen `6` + Stephen `4` per `§3.4.11` l. 1398]); **Katavasia (every ode):** `"Christ is born"`; After Ode 3: Kontakion/Ikos of Nativity & Sessional of Stephen/Kinsmen; After Ode 6: Kontakion & Ikos of Holy Kinsmen (`"Today godly David is filled with joy"`, Tone 3); Ode 9: **`"More honorable"` IS sung on Sundays** (`§2.13` l. 636; `§3.4.11` l. 1403); Exapostilaria (Eothinon + Stephen + Kinsmen + Nativity); Praises (`8`: `4` Resurrectional + `4` Kinsmen/Nativity; *Glory*: Gospel Sticheron; *Both now*: `"Most blessed are You"`); **Great Doxology**; Resurrectional Troparion + **First Hour**.
  6. **Hours III & VI + Divine Liturgy of St. John Chrysostom:**
     - **Antiphons:** Typical Psalms & Beatitudes (`6` Tone + `4` Kinsmen Ode 3, or Festal Antiphons per local custom noted in `§2.13` l. 651).
     - **Entrance:** Sunday (`"Come, let us worship... risen from the dead"`); **Troparia:** Resurrectional, Nativity, Holy Kinsmen, St. Stephen; **Kontakia:** Resurrectional, St. Stephen (`"Yesterday the Master came to us in the flesh"`, Tone 3), *Glory*: Holy Kinsmen (Tone 3), *Both now*: Nativity (Tone 3).
     - **Trisagion**; **Prokeimena:** Tone of the Week + Tone 4 of Holy Kinsmen (`"Wondrous is God in His saints"`) [+ St. Stephen Tone 8 `"Their proclamation"`].
     - **Epistles:** **(1) Sunday after Nativity:** `Galatians 1:11–19`; **(2) St. Stephen:** `Acts 6:8–7:5, 47–60` *(+ sequential 30th/31st Sun. `Col 3:12–16` [Jul.] or `1 Tim 1:15–17` [Greg.] if un-abbreviated per Dolnytsky fn. `[^336]`)*.
     - **Alleluia:** Tone of Week + Tone 4 (`"Remember, O Lord, David"`).
     - **Gospels:** **(1) Sunday after Nativity:** `Matthew 2:13–23`; **(2) St. Stephen:** `Matthew 21:33–42` *(+ sequential `Luke 18:18–27` [Jul.] or `Luke 18:35–43` [Greg.] if un-abbreviated)*.
     - **Instead of `"It is truly right"`:** `"It is truly right"` *(per `§2.13` l. 657 on Sunday in Afterfeast, or Ode 9 Irmos of Nativity where customary)*; **Communion Hymn:** `"Praise the Lord"` + `"Rejoice in the Lord"` / `"In everlasting remembrance"`; Post-Communion: Nativity Troparion.

---

### Day 9 — Monday, December 28, 2026
**Afterfeast of Nativity (Day 4); 20,000 Holy Martyrs Burned in Nicomedia (`[4 A+G]`)**  
- **Citations:** [Final_Dolnytsky_part2_general_rubrics.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part2_general_rubrics.md#L662-L698) `§2.14`  
- **Vestments & Fast:** Bright/Red; **Fast-Free**.
- **Liturgical Cycle:**
  1. **Sun Dec 27 Evening — Daily Vespers:** No Kathisma; Psalm 140 (`6`: `3` Nativity + `3` Martyrs; *Glory, both now*: Nativity); Prokeimenon `"Behold now, bless the Lord"`; Nativity Aposticha; Troparia: Martyrs, *Glory, both now*: Nativity.
  2. **Small Compline:** **No Canon** (`§3.4.9` l. 1228); Kontakion of Nativity.
  3. **Mon Dec 28 Morning — Daily Midnight Office** (Nativity Troparion & Kontakion) **+ Daily Matins + First Hour:** `"God is the Lord"` (Nativity + Martyrs); `2` Kathismata; Canons: Nativity (`6`) + Martyrs (`4`), Katavasia `"Christ is born"` (Odes 3, 6, 8, 9); `"More honorable"`; Read Praises; Nativity Aposticha; **Small Doxology** + **First Hour**.
  4. **Hours III, VI (+ IX) + Divine Liturgy of St. John Chrysostom:** Daily Antiphons of Nativity (`§2.14` l. 690); Troparia of Nativity & Martyrs; *Glory*: Martyrs, *Both now*: Nativity; Prokeimenon of Nativity (Tone 8) & Martyrs (Tone 4); **Epistles:** Weekday (`Heb 11:17–31` [Jul.] | `James 2:14–26` [Greg.]) + Martyrs (`Rom 8:28–39` or `2 Tim 2:1–10`); **Gospels:** Weekday (`Mark 9:42–10:1` [Jul.] | `Mark 10:46–52` [Greg.]) + Martyrs (`Luke 21:12–19` or `John 15:17–16:2`); **Instead of `"It is truly right"`:** Ode 9 Irmos of Nativity; Communion: `"The Lord has sent redemption"` + `"Rejoice in the Lord"`; Post-Communion: Nativity Troparion.

---

### Day 10 — Tuesday, December 29, 2026
**Afterfeast of Nativity (Day 5); 14,000 Holy Innocents Slain by Herod in Bethlehem (`[4 A+G]`); Ven. Marcellus**  
- **Citations:** Dolnytsky `§2.14`, [Final_Dolnytsky_part5_temple.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part5_temple.md#L730) `§5.3.4`  
- **Vestments & Fast:** Bright/Red; **Fast-Free**.
- **Liturgical Cycle:**
  1. **Mon Dec 28 Evening — Daily Vespers:** Kathisma 18; Psalm 140 (`3` Nativity + `3` Holy Innocents; *Glory*: Innocents, *Both now*: Nativity); Prokeimenon Tone 4; Nativity Aposticha (*Glory*: Innocents, *Both now*: Nativity); Troparia: Holy Innocents (`"Accept the sufferings of the Saints"`, Tone 1), *Glory, both now*: Nativity.
  2. **Small Compline:** No Canon (or Ven. Marcellus); Kontakia of Innocents & Nativity.
  3. **Tue Dec 29 Morning — Daily Midnight Office + Daily Matins + First Hour:** `"God is the Lord"` (Nativity + Holy Innocents); `2` Kathismata; Canons: Nativity (`6`) + Holy Innocents (`4`), Katavasia `"Christ is born"` (Odes 3, 6, 8, 9); `"More honorable"`; Read Praises; Nativity Aposticha; **Small Doxology** + **First Hour**.
  4. **Hours III, VI (+ IX) + Divine Liturgy of St. John Chrysostom:** Daily Antiphons of Nativity; Troparia of Nativity & Holy Innocents; *Glory*: Kontakion of Holy Innocents (`"When the King was born in Bethlehem"`, Tone 6), *Both now*: Nativity Kontakion; **Epistles:** Weekday (`Heb 12:14–27` [Jul.] | `James 3:1–10` [Greg.]) + Holy Innocents (`Heb 2:11–18` or `2 Cor 5:15–21`); **Gospels:** Weekday (`Mark 10:2–12` [Jul.] | `Mark 11:11–23` [Greg.]) + Holy Innocents (`Matt 2:13–23`); Ode 9 Irmos of Nativity; Communion: Nativity + `"Rejoice in the Lord"`.

---

### Day 11 — Wednesday, December 30, 2026
**Afterfeast of Nativity (Day 6); Martyr Anysia of Thessalonica (`[4 NO]`)**  
- **Citations:** Dolnytsky `§2.14`, `§3.4.8` l. 1190, fn. `[^727]`  
- **Vestments & Fast:** Bright (White/Gold); **Fast-Free** (*Zahalnytsia* overrides Wednesday abstinence!).
- **Liturgical Cycle:**
  1. **Tue Dec 29 Evening — Daily Vespers:** Kathisma 18; Psalm 140 (`3` Nativity + `3` Martyr Anysia; *Glory, both now*: Nativity); Prokeimenon Tone 1; Nativity Aposticha; Troparia: Martyr, *Glory, both now*: Nativity.
  2. **Small Compline:** No Canon; Nativity Kontakion.
  3. **Wed Dec 30 Morning — Daily Midnight Office + Daily Matins + First Hour:** `"God is the Lord"` (Nativity + Martyr); `2` Kathismata; Canons: Nativity (`6`) + Martyr (`4`), Katavasia `"Christ is born"` (Odes 3, 6, 8, 9); `"More honorable"`; Read Praises; Nativity Aposticha; **Small Doxology** + **First Hour**.
  4. **Hours III, VI (+ IX) + Divine Liturgy of St. John Chrysostom:** Daily Antiphons of Nativity; Troparia of Nativity & Martyr; *Glory*: Martyr, *Both now*: Nativity; Prokeimenon & Alleluia of Nativity; **Epistle & Gospel:** `James 1:1–18` & `Mark 10:11–16` *(Jul. Wk 31 Wed)* | `James 3:11–4:6` & `Mark 11:23–26` *(Greg. Wk 32 Wed)*; Ode 9 Irmos of Nativity; Communion `"The Lord has sent redemption"`.

---

### Day 12 — Thursday, December 31, 2026
**Apodosis (Leave-taking) of the Nativity of Our Lord (`[GT DOX]`); *(Ven. Melania the Younger transferred/Compline)***  
- **Citations:** [Final_Dolnytsky_part2_general_rubrics.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part2_general_rubrics.md#L828) `§2.19` Note 1 & `§2.20` (ll. 872–905); [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1496-L1500) `§3.4.14`  
- **Vestments & Fast:** **Bright (White/Gold)**; **Fast-Free**.
- **Liturgical Cycle:**
  1. **Wed Dec 30 Evening — Apodosis Vespers:** Kathisma 18; Psalm 140 (`6` Festal stichera of Nativity; *Glory, both now*: Nativity); **No Entrance** (`§2.20` l. 886); Prokeimenon of Wednesday Evening (Tone 5); Festal Aposticha of Nativity Day; Nativity Troparion (`1x`). *(Ven. Melania's service is sung at Compline or transferred to Dec 30 per `§2.19` Note 1 l. 828.)*
  2. **Small Compline:** Canon of Ven. Melania (if read here; no Octoechos Canon); Nativity Kontakion.
  3. **Thu Dec 31 Morning — Daily Midnight Office** (Nativity Troparion & Kontakion) **+ Apodosis Festal Matins + First Hour:** `"God is the Lord"` + Nativity Troparion (`3x`); `2` Kathismata + Festal Sessional Hymns; **No Polyeleos and No Matins Gospel** (`§2.20` ll. 891–892: omitted on weekday Apodosis); Psalm 50; **Both Nativity Canons** (`12` or `14`), **Katavasia `"Christ is born"`** (last day of Nativity Katavasia!); After Ode 3: Nativity Hypakoe/Sessional; After Ode 6: Nativity Kontakion & Ikos; **Ode 9:** Festal Megalynaria (no `"More honorable"`); Nativity Exapostilarion (`3x`); **Sung Praises** (`4` Nativity; *Glory*, *Both now* of Feast); **Sung Great Doxology**; Nativity Troparion + **First Hour** (Nativity Troparion & Kontakion alone).
  4. **Hours III, VI (+ IX) + Divine Liturgy of St. John Chrysostom:**
     - **Festal Antiphons of Nativity** (`§2.20` l. 901), Entrance `"From the womb"` / Festal, Nativity Troparion & Kontakion alone.
     - **Trisagion** (`"Holy God"` — `"As many as"` is sung *only* on Dec 25, `§2.20` l. 902).
     - **Prokeimenon (Tone 8), Alleluia (Tone 1), Ode 9 Irmos, Communion (`"The Lord has sent redemption"`), and Post-Communion (`"Your Nativity"`) of Nativity.**
     - **Epistle & Gospel:** Weekday sequential reading per `§2.20` l. 904: `James 1:19–27` *(or `1:19–3:1`)* & `Mark 10:17–27` *(Jul. Wk 31 Thu)* | `James 4:7–5:9` & `Mark 11:27–33` *(Greg. Wk 32 Thu)* *(note: [02b_04_december.json](json_db/02b_04_december.json) also records the Menaion Apodosis selection `Galatians 3:8–12` & `Luke 2:20–40`)*.

---

### Day 13 — Friday, January 1, 2027
**THE CIRCUMCISION OF OUR LORD, GOD, AND SAVIOR JESUS CHRIST; OUR FATHER AMONG THE SAINTS BASIL THE GREAT, ARCHBISHOP OF CAESAREA IN CAPPADOCIA (`[VIGIL]`)**  
- **Citations:** [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1556-L1615) `§3.5.1` Case 1 (`1 January on Weekdays`); [Final_footnotes.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_footnotes.md#L337-L345) fns. `[^338]–[^345]`  
- **Vestments & Fast:** **Bright (White/Gold)**; **Fast-Free** (*Zahalnytsia* overrides Friday abstinence!).
- **Liturgical Cycle:**
  1. **Thu Dec 31 Late Afternoon — Small Vespers:** `4` stichera of St. Basil, Aposticha of St. Basil, Troparia of St. Basil & Circumcision (`§3.5.1` l. 1559).
  2. **Thu Dec 31 Evening — ALL-NIGHT VIGIL (`Great Vespers + Litiya + Festal Matins + First Hour`):**
     - **Great Vespers:** `"Blessed is the man"` (1st Stasis of Kathisma 1); Psalm 140 (`8` stichera: `4` Circumcision [Tone 8] + `4` St. Basil [Tone 4]; *Glory*: St. Basil Tone 8, *Both now*: Circumcision Tone 8); **Entrance with Censer**; Prokeimenon of Thursday Evening (Tone 6 `"My help comes from the Lord"`); **`3` Old Testament Readings** (`Genesis 17:1–2, 4–12, 14`; `Proverbs 8:22–30`; `Proverbs 10:31–11:12`); **Litiya** (Stichera of St. Basil, *Glory*: St. Basil, *Both now*: Circumcision); Aposticha of St. Basil (*Glory*: St. Basil, *Both now*: Circumcision); **Artoklasia (Blessing of Loaves):** **Troparion of St. Basil (`2x`) + Troparion of Circumcision (`1x`)** (`§3.5.1` l. 1579).
     - **Festal Matins:** `"God is the Lord"` (Circumcision Troparion `2x`, *Glory*: St. Basil, *Both now*: Circumcision); Kathismata (`2` & `3`) + Festal Sessional Hymns; **Polyeleos** (`Ps 134–135`) + **Magnification of St. Basil** (*"We magnify You, O holy hierarch Father Basil..."*); Sessional Hymn; 1st Antiphon of Tone 4; Prokeimenon Tone 1 (`"My mouth shall speak wisdom"`); **Matins Gospel:** `John 10:9–16`; Psalm 50 + Sticheron of St. Basil; **Canons** (`14`: Circumcision `6` + St. Basil `8`); **Katavasia (every ode) SHIFTS TODAY to Tone 2 Theophany: `"The depths of the sea"`** (`§5.3.I` l. 522); After Ode 3: Kontakion/Ikos of St. Basil & Sessionals; After Ode 6: Kontakion & Ikos of Circumcision; Ode 9: `"More honorable"` *(sung, or Festal refrains per Menaion)*; Exapostilaria (St. Basil + Circumcision); **Praises** (`6`: `3` Circumcision + `3` St. Basil; *Glory*: St. Basil Tone 6, *Both now*: Circumcision Tone 8); **Sung Great Doxology**; Troparia (St. Basil, *Glory, both now* Circumcision); Anointing + **First Hour**.
  3. **Fri Jan 1 Morning — Hours III & VI + DIVINE LITURGY OF ST. BASIL THE GREAT:**
     - **Antiphons:** **Daily Antiphons** (`"It is good to give thanks to the Lord"` — explicitly prescribed by Dolnytsky `§3.5.1` l. 1608 because Circumcision is a `1`-day Vigil rank, not one of the 12 Great Feasts with 3 Festal Antiphons, though Typical Psalms + Beatitudes are also seen in some books).
     - **Entrance:** Weekday/Festal (`"Come, let us worship... wondrous in the saints"` / `"Who rose from the dead"` per fn. `[^345]`); **Hymns:** Troparion of Circumcision (`"Enthroned on high"`, Tone 1), Troparion of St. Basil (`"Into all the world"`, Tone 1); *Glory*: Kontakion of St. Basil (`"You appeared as an unshakable foundation"`, Tone 4), *Both now*: Kontakion of Circumcision (`"The Lord of all undergoes circumcision"`, Tone 3) (`liturgy.py` ll. 365–372).
     - **Trisagion** (`"Holy God"`); **Prokeimena:** Tone 6 Circumcision (`"Save Your people, O Lord"`) + Tone 1 St. Basil (`"My mouth shall speak wisdom"`).
     - **Epistles (`2`):** **(1) Circumcision:** `Colossians 2:8–12`; **(2) St. Basil:** `Hebrews 7:26–8:2`.
     - **Alleluia:** Tone 8 (`"You Who shepherd Israel"`) + Tone 2 (`"The mouth of the righteous"`).
     - **Gospels (`2`):** **(1) Circumcision:** `Luke 2:20–21, 40–52`; **(2) St. Basil:** `Luke 6:17–23` *(or `John 10:9–16` per Dolnytsky fn. `[^342]`)*.
     - **Anaphora of St. Basil the Great:** Megalynarion **`"In You, O Woman full of grace"`** *(fn. `[^345]` notes some Sluzhebnyky print Circumcision Ode 9 Irmos)*; **Communion Hymns:** `"Praise the Lord from the heavens"` + `"In everlasting remembrance"`; `"We have seen the true light"`; Proper Dismissal of Circumcision & St. Basil.
     - **Optional Extra Parish Rites (Jan 1):** Thanksgiving Moleben for the Civil New Year + optional **Lesser Sanctification of Water** (if observed on the 1st of the month / Patronal Feast of St. Basil per `§5.2.1` & Striatyn *Trebnyk* Part XXX).

---

### Day 14 — Saturday, January 2, 2027
**Saturday before Theophany; Forefeast of Theophany (Day 1); St. Sylvester, Pope of Rome (`[4 TR]`)**  
- **Citations:** [Final_Dolnytsky_part2_general_rubrics.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part2_general_rubrics.md#L440-L470) `§2.9`; [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1676-L1689) `§3.5.2`  
- **Vestments & Fast:** Bright (White/Gold); **Fast-Free**. *(Note: In Dolnytsky `§3.5.2` & Pochaiv Menaion, St. Sylvester is on Jan 2; in the Part V table `§5.3.5` l. 737–738, Sylvester is printed on line 3 while Jan 2 is marked `Forefeast of Theophany [4 TR]`.)*
- **Liturgical Cycle:**
  1. **Fri Jan 1 Evening — Daily Vespers:** No Kathisma (preceding Vigil) or Kathisma 18; Psalm 140 (`6`: `3` Forefeast + `3` St. Sylvester; *Glory*: Forefeast, *Both now*: Dogmatic Theotokion of the departing Tone — Tone 4 Jul. / Tone 5 Greg., `§2.9` l. 463); Prokeimenon of Friday Evening (Tone 7); Forefeast Aposticha (omitting Martyrikon/Necrosimon, `§2.9` l. 465); Troparia: St. Sylvester, *Glory, both now*: Forefeast (`"Prepare yourself, O Zebulun"`, Tone 4).
  2. **Small Compline:** **Menaion Forefeast Triodion/Canon** (no Octoechos Canon); Forefeast Kontakion (`"Today the Lord has entered the waters of the Jordan"`, Tone 4).
  3. **Sat Jan 2 Morning — Saturday Midnight Office** (Kathisma 9) **+ Daily Matins + First Hour:** `"God is the Lord"` (Forefeast + St. Sylvester); Kathismata `16 & 17`; Canons: Forefeast (`6`) + St. Sylvester (`4`), **Katavasia `"The depths of the sea"`** (Odes 3, 6, 8, 9); `"More honorable"`; Read Praises; Forefeast Aposticha; **Small Doxology** + **First Hour**.
  4. **Hours III, VI (+ IX) + Divine Liturgy of St. John Chrysostom:** Daily Antiphons; Troparia of Forefeast & St. Sylvester (+ All Saints/Temple per `§2.9`); *Glory*: St. Sylvester, *Both now*: Forefeast Kontakion; Saturday Prokeimenon Tone 8 (`"Be glad in the Lord"`); **Epistle & Gospel of Saturday before Theophany:** `1 Timothy 3:14–4:5` & `Matthew 3:1–11` (`§3.5.2` l. 1686); `"It is truly right"`; Communion `"Blessed are they whom You have chosen"`.

---

### Day 15 — Sunday, January 3, 2027
**Sunday before Theophany; Forefeast of Theophany (Day 2); Holy Prophet Malachi & Martyr Gordius (`[4 A+G]`)**  
- **Citations:** [Final_Dolnytsky_part2_general_rubrics.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part2_general_rubrics.md#L408-L438) `§2.8`; [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1690-L1699) `§3.5.2`  
- **Tone & Eothinon:** **Tone 6, Eothinon 9** *(Julian, 31st Sun.)* | **Tone 7, Eothinon 10** *(Gregorian, 32nd Sun.)*  
- **Vestments & Fast:** Bright (White/Gold); **Fast-Free**. *(Per `§2.8` l. 409, when two saints occur on a Forefeast Sunday, the second saint's canon is transferred/read at Compline.)*
- **Liturgical Cycle:**
  1. **Sat Jan 2 Afternoon — Small Vespers.**
  2. **Sat Jan 2 Evening — Great Vespers:** Kathisma 1 (full); Psalm 140 (`10`: `4` Resurrectional + `3` Forefeast + `3` Prophet/Martyr; *Glory*: Forefeast, *Both now*: Dogmatic Theotokion of the Tone); **Entrance with Censer**; Prokeimenon `"The Lord is King"`; Resurrectional Aposticha (*Glory, both now*: Forefeast); Dismissal Troparia: Resurrectional, Saint, *Glory, both now*: Forefeast (`"Prepare yourself, O Zebulun"`, Tone 4).
  3. **Small Compline:** **Menaion Forefeast Canon** (+ displaced Saint canon; no Octoechos Theotokos Canon); Resurrectional & Forefeast Kontakia.
  4. **Sun Jan 3 Early Morning — Sunday Midnight Office.**
  5. **Sun Jan 3 Morning — Sunday Matins + First Hour:** `"God is the Lord"` (Resurrectional `2x`, Saint, *Both now*: Forefeast); `2` Kathismata; Evlogitaria; Hypakoe & Graduals of the Tone; **Matins Gospel:** **Eothinon 9** (`John 20:19–31`, Jul.) | **Eothinon 10** (`John 21:1–14`, Greg.); `"Having beheld the Resurrection"`; Psalm 50; Canons (`14`: Resurrection `4` + Theotokos `2` + Forefeast `4` + Saint `4` per `§2.8` l. 422); **Katavasia (every ode):** Tone 2 `"The depths of the sea"`; After Ode 3: Kontakion/Ikos & Sessionals of Saint & Forefeast; After Ode 6: Resurrectional Kontakion & Ikos; Ode 9: `"More honorable"` (sung); Exapostilaria (Eothinon + Forefeast); Praises (`8`: `4` Resurrectional + `4` Forefeast [with Gospel Sticheron at *Glory*], *Both now*: `"Most blessed are You"`); **Great Doxology** + **First Hour**.
  6. **Hours III & VI + Divine Liturgy of St. John Chrysostom:** Typical Psalms & Beatitudes (`6` Tone + `4` Forefeast Ode 6); Entrance: Sunday; Troparia: Resurrectional, Forefeast, Temple/Saint; Kontakia: Resurrectional, Temple/Saint, *Both now*: Forefeast (`"Today the Lord has entered the waters"`, Tone 4); Prokeimenon Tone 6 (`"Save Your people, O Lord"`, Sunday before Theophany); **Epistle of Sunday before Theophany:** `2 Timothy 4:5–8`; Alleluia Tone 8; **Gospel of Sunday before Theophany:** `Mark 1:1–8` (Preaching of John the Baptist); `"It is truly right"`; Communion `"Praise the Lord from the heavens"`.

---

### Day 16 — Monday, January 4, 2027
**Forefeast of Theophany (Day 3); Synaxis of the Seventy Holy Apostles (`[4 A+G]`); Ven. Theoctistus**  
- **Citations:** Dolnytsky `§2.10`, [Final_Dolnytsky_part5_temple.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part5_temple.md#L739) `§5.3.5`  
- **Vestments & Fast:** Bright (White/Gold); **Last Day of the Fast-Free Period (*Zahalnytsia*)**.
- **Liturgical Cycle:**
  1. **Sun Jan 3 Evening — Daily Vespers:** No Kathisma; Psalm 140 (`3` Forefeast + `3` 70 Apostles; *Glory*: Apostles, *Both now*: Forefeast); Prokeimenon `"Behold now, bless the Lord"`; Forefeast Aposticha; Troparia: 70 Apostles, *Glory, both now*: Forefeast.
  2. **Small Compline:** **Menaion Forefeast Triodion/Canon** (+ Ven. Theoctistus); Kontakia of 70 Apostles & Forefeast.
  3. **Mon Jan 4 Morning — Daily Midnight Office + Daily Matins + First Hour:** `"God is the Lord"` (Forefeast + 70 Apostles); `2` Kathismata; Canons: Forefeast (`6`) + 70 Apostles (`4`), Katavasia `"The depths"` (Odes 3, 6, 8, 9); `"More honorable"`; Sung Praises (`4` Forefeast); Forefeast Aposticha; **Small Doxology** + **First Hour**.
  4. **Hours III, VI (+ IX) + Divine Liturgy of St. John Chrysostom:** Daily Antiphons; Troparia of Forefeast & 70 Apostles; *Glory*: 70 Apostles, *Both now*: Forefeast; Prokeimenon Tone 4 (Angels) & Tone 8 (Apostles `"Their proclamation"`); **Epistles:** Weekday (`James 2:14–26` [Jul.] | `1 Pet 2:21–3:9` [Greg.]) + 70 Apostles (`Rom 16:1–16` or `1 Cor 4:9–16`); **Gospels:** Weekday (`Mark 10:46–52` [Jul.] | `Mark 12:13–17` [Greg.]) + 70 Apostles (`Luke 10:1–15` or `10:16–21`); Communion `"He makes His angels spirits"` + `"Their proclamation"`.

---

### Day 17 — Tuesday, January 5, 2027
**Eve of Holy Theophany (*Navechiria Bohoiavlennia* / *Shchedryi Vechir*); Hieromartyr Theopemptus & Martyr Theonas; Ven. Syncletica (`[4 NO]`)**  
- **Rank:** Strict Fast Eve of a Great Feast of the Lord on a Weekday (`Tuesday`) — [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1700-L1725) `§§ 3.5.3–3.5.4`; [1891_lviv_synod_part1_decrees_faith_hierarchy.md](Data/Service%20Books/Typikon/Monuments/1891_Lviv_Provincial_Synod/1891_lviv_synod_part1_decrees_faith_hierarchy.md#L380-L386) Title IV Ch. IV `§I.2`; [1606_striatyn_balaban_trebnyk_complete.md](Data/Service%20Books/Monuments/1606_Striatyn_Euchologion___Trebnyk_of_Teodor_%26_Hedeon_Balaban/1606_striatyn_balaban_trebnyk_complete.md#L5816-L5885) Part XXXI; [1761_pochaiv_minea_05_jan_part1_month-of-january.md](Data/Service%20Books/Monuments/1761_Pochaiv_Menaion_%28January%29/1761_pochaiv_minea_05_jan_part1_month-of-january.md#L12571-L12655)  
- **Vestments & Fast:** **Violet/Dark** for Matins & Royal Hours (`§3.4.7` l. 1022), shifting to **Bright (White/Gold)** for Vesperal Liturgy, Jordan Water Blessing, & All-Night Vigil; **Strict Fast & Abstinence** all day (`§3.5.3` l. 1704; 1966 Slipyj norms).
- **Liturgical Cycle:**
  1. **Mon Jan 4 Evening — Daily Vespers:** Kathisma 18; Psalm 140 (`3` Eve + `3` Saints; *Glory, both now*: Eve); Prokeimenon Tone 4; Eve Aposticha; Troparia: Saints, *Glory, both now*: Eve (`"Once the River Jordan turned back"`, Tone 4).
  2. **Mon Jan 4 Night — Small Compline:** Menaion Eve Triodion/Canon; Kontakion (`"Today the Lord has entered the waters of the Jordan"`, Tone 4).
  3. **Tue Jan 5 Early Morning — Daily Midnight Office + Eve Matins:** `"God is the Lord"` (Eve Troparion `"Once the River Jordan turned back"` `2x`, *Glory*: Saints, *Both now*: Eve); `2` Kathismata; Canons of Eve (`6`), Martyrs (`4`), & Syncletica (`4`), Katavasia `"The depths"`; Sung Praises (`4` Eve); Eve Aposticha; **Small Doxology**; Litanies & **Full Dismissal** (*First Hour NOT appended*).
  4. **Tue Jan 5 Morning (~8:00 AM) — ROYAL HOURS OF THEOPHANY + ABBREVIATED TYPIKA** ([1761_pochaiv_minea_05_jan_part1_month-of-january.md](Data/Service%20Books/Monuments/1761_Pochaiv_Menaion_%28January%29/1761_pochaiv_minea_05_jan_part1_month-of-january.md#L12572-L12653); [02h_logic_royal_hours.json](json_db/02h_logic_royal_hours.json)):
     - Holy Doors open; Gospel placed on analogion in nave; full censing at Hours I & IX, lesser censing at Hours III & VI.
     - **First Royal Hour:** Psalms `5, 22, 26` *(Pochaiv 1761; `5, 44, 28` in `02h_logic_royal_hours.json`)*; Troparion `"Once the River Jordan"` (Tone 4); `3` Idiomela (`"Today the nature of the waters is sanctified"`, `"As a man You came to the river"`, `"Toward the voice of one crying"`); Prokeimenon Tone 4 (`"The Lord thundered from heaven"`); **Prophecy:** `Isaiah 35:1–10`; **Epistle:** `Acts 13:25–33`; **Gospel:** `Matthew 3:1–11`; Kontakion `"Today the Lord has entered the waters"`.
     - **Third Royal Hour:** Psalms `28, 41, 50` *(or `16, 28, 41`)*; Idiomela (`"The hand of the Forerunner"`, `"The Trinity, our God"`, `"Coming in the flesh to the Jordan"`); Prokeimenon Tone 6 (`"The waters saw You, O God"`); **Prophecy:** `Isaiah 1:16–20`; **Epistle:** `Acts 19:1–8`; **Gospel:** `Mark 1:1–8`.
     - **Sixth Royal Hour:** Psalms `73, 76, 90` *(or `53, 73, 90`)*; Idiomela (`"Thus says the Lord to John"`, `"Today the prophecy of the psalm"`, `"Why do you turn back your waters, O Jordan?"`); Prokeimenon Tone 4 (`"Your way was in the sea"`); **Prophecy:** `Isaiah 12:3–6`; **Epistle:** `Romans 6:3–11`; **Gospel:** `Mark 1:9–15`.
     - **Ninth Royal Hour:** Psalms `92, 113, 85` *(or `83, 92, 113`)*; Idiomela (`"Awesome it was to behold"`, `"When the Forerunner saw the Lord"`, and solemn center-nave proclamation: **Tone 5 `"Raise up your hand that touched the undefiled head of the Master"`**); Prokeimenon Tone 3 (`"The Lord is my light and my salvation"`); **Prophecy:** `Isaiah 49:8–15`; **Epistle:** `Titus 2:11–14; 3:4–7`; **Gospel:** `Matthew 3:13–17`.
     - **Abbreviated Typika** (omitting Beatitude stichera, Epistle/Gospel, Creed, and Psalm 33 per `§3.4.7` ll. 1054–1078).
  5. **Tue Jan 5 Midday — VESPERAL DIVINE LITURGY OF ST. BASIL THE GREAT + FIRST GREAT SANCTIFICATION OF WATER** ([Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1708-L1722) `§3.5.4`; [02f_logic_vesperal_liturgy.json](json_db/02f_logic_vesperal_liturgy.json#L150-L216)):
     - Begins with `"Blessed is the Kingdom"`, Psalm 103, Litany of Peace, No Kathisma; At Psalm 140: **`8` Festal Stichera of Theophany** (Tone 2, `"To illumine those in darkness"`).
     - **Entrance with the Holy Gospel** (`"O Joyful Light"`); Prokeimenon of Tuesday Evening (Tone 1: `"Your mercy, O Lord, shall follow me"`).
     - **`13` Old Testament Prophecies of Theophany** *(counted as `13` in full Menaion / `11` in abridged Slavonic count per `§3.4.8` l. 1130)*:
       1. `Genesis 1:1–13`
       2. `Exodus 14:15–18, 21–23, 27–29`
       3. `Exodus 15:22–16:1` — followed by **Tone 5 Troparion `"You Who created the world"`** + verses of `Psalm 66`
       4. `Joshua 3:7–8, 15–17`
       5. `4 Kingdoms (2 Kings) 2:6–14`
       6. `4 Kingdoms (2 Kings) 2:19–22` — followed by **Tone 6 Troparion `"In the splendors of Your saints"`** + verses of `Psalm 92`
       7. `Isaiah 35:1–10`
       8. `Isaiah 55:1–13`
       9. `Isaiah 12:3–6`
       10. `Isaiah 1:16–20`
       11. `Genesis 32:1–10`
       12. `Exodus 2:5–10`
       13. `Judges 6:36–40`
     - Small Litany + **Trisagion** (`"Holy God"`); **Prokeimenon:** Tone 3 (`"The Lord is my light and my salvation"`).
     - **Epistle:** `1 Corinthians 9:19–27`; **Alleluia:** Tone 6 (`"My heart has poured forth a good word"`); **Gospel:** `Luke 3:1–18`.
     - **Anaphora of St. Basil the Great:** Megalynarion `"In You, O Woman full of grace"` *(or Ode 9 Irmos per later Sluzhebnyk note)*; Communion `"Praise the Lord from the heavens"`; `"We have seen the true light"`.
     - **FIRST CELEBRATION OF THE GREAT SANCTIFICATION OF WATER (Immediately after the Prayer behind the Ambo, `§3.5.4` ll. 1708–1720):** Clergy process through the Holy Doors to the water vessel in the nave/narthex singing **Tone 8 `"The voice of the Lord upon the waters"` (`3x`)**, `"Today the nature of the waters is sanctified"`, `"As a man You came to the river"`; **3 Prophecies of Isaiah** (`Isa 35:1–10`; `Isa 55:1–13`; `Isa 12:3–6`); Prokeimenon Tone 3 (`"The Lord is my light"`); **Epistle:** `1 Corinthians 10:1–4`; Alleluia Tone 4 (`"The voice of the Lord upon the waters"`); **Gospel:** `Mark 1:9–11`; Great Litany with special water-blessing petitions; silent prayer `"O Lord Jesus Christ, Only-begotten Son"`; solemn aloud proclamation **`"Great are You, O Lord, and marvelous are Your works"` (`3x`)** + consecratory epiclesis (*with triple immersion of lit tri-candles in UGCC usage per Dolnytsky fn. `[^350]`, hand blessing, triple breathing in cross-form, and triple immersion of the Precious Cross while singing **Tone 1 `"When You, O Lord, were baptized in the Jordan"` (`3x`)***); sprinkling of sanctuary, temple, and faithful while singing Tone 6 `"Let us praise, O faithful, the greatness of God's dispensation"`; `"Blessed be the name of the Lord"` (`3x`), Psalm 33, partaking of Jordan water & antidoron, and Dismissal! *(Note: Because the Great Sanctification is performed here, the separate candle/troparion rite of Dec 24 is omitted, `§3.5.4` l. 1718.)*

---

### Day 18 — Wednesday, January 6, 2027
**THE HOLY THEOPHANY (BAPTISM) OF OUR LORD, GOD, AND SAVIOR JESUS CHRIST (`[LORD]`)**  
- **Citations:** [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1708-L1725) `§3.5.4`; [1891_lviv_synod_part1_decrees_faith_hierarchy.md](Data/Service%20Books/Typikon/Monuments/1891_Lviv_Provincial_Synod/1891_lviv_synod_part1_decrees_faith_hierarchy.md#L380-L386) Title IV Ch. IV `§I.2`; [liturgy.py](engine/resolvers/liturgy.py#L243-L259)  
- **Vestments & Fast:** **Bright (White/Gold)**; **Fast-Free** (Feast of the Lord overrides Wednesday abstinence, `Final_Dolnytsky_intro.md` l. 215 & fn. `[^727]`).
- **Liturgical Cycle:**
  1. **Tue Jan 5 Evening — FESTAL ALL-NIGHT VIGIL OF THEOPHANY (`Great Compline + Litiya + Festal Matins + First Hour`):**
     - **Great Compline:** Same festal structure as Nativity Vigil: `"God is with us!"`; after Part I: **Theophany Troparion** (`"When You, O Lord, were baptized in the Jordan"`, Tone 1); after Part II: **Theophany Kontakion** (`"You have appeared today to the universe"`, Tone 4); after Small Doxology → **Litiya** (`§3.5.4` l. 1724; `Ordo` Note `[86]`).
     - **Litiya & Artoklasia:** Festal Litiya stichera (Tone 4 `"He Who clothes Himself with light as with a garment"`, *Glory*, *Both now* Tone 8 `"Today creation is enlightened"`); Aposticha; **Blessing of Five Loaves** singing **`"When You, O Lord, were baptized in the Jordan"` (`3x`)**; Psalm 33.
     - **Festal Matins:** `"God is the Lord"` + **Theophany Troparion (`3x`)**; Kathismata (`2` & `3`) + Festal Sessional Hymns; **Polyeleos** + **Festal Magnification** (*"We magnify You, O Christ the Giver of Life, Who for our sakes are now baptized in the flesh by John in the waters of the Jordan"*); Festal Sessional Hymn; 1st Antiphon of Tone 4; Prokeimenon Tone 4 (`"The sea saw and fled; Jordan turned back"`); **Matins Gospel:** `Mark 1:9–11`; Psalm 50 + Festal Sticheron (Tone 6 `"God the Word appeared in the flesh"`); **Two Theophany Canons** (Cosmas of Maiuma `"The depths of the sea"` + Iambic Canon of John of Damascus `"Cleanses with water"`, `14` total) with **Katavasia `"The depths"`** after every ode; After Ode 3: Hypakoe (Tone 5); After Ode 6: Kontakion (`"You have appeared today"`) & Ikos (`"Galilee of the Gentiles"`); **Ode 9:** Festal Megalynaria (`"Magnify, O my soul..."` — no `"More honorable"`); Exapostilarion (`"The Savior, Who is grace and truth, has appeared"`, `3x`); **Praises** (`4` Festal stichera, Tone 1; *Glory*: Tone 6 `"You clothed Yourself in the waters"`; *Both now*: Tone 2 `"Today Christ has come to the Jordan"`); **Sung Great Doxology**; Theophany Troparion; Anointing + **First Hour**.
  2. **Wed Jan 6 Morning — Hours III & VI + FESTAL DIVINE LITURGY OF ST. JOHN CHRYSOSTOM + SECOND (SOLEMN / OUTDOOR) GREAT SANCTIFICATION OF WATER:**
     - *(St. John Chrysostom is served because St. Basil was served on Tuesday Eve, `§3.4.6` l. 1004 & `§3.5.3`.)*
     - **Festal Antiphons of Theophany:** Antiphon 1 (`Ps 113`), Antiphon 2 (`Ps 114`, refrain *"Save us, O Son of God, baptized by John in the Jordan, who sing to You: Alleluia"* + `"Only-begotten Son"`), Antiphon 3 (`Ps 117`, refrain = **Theophany Troparion**).
     - **Entrance Hymn (Isodikon):** *"Blessed is He Who comes in the name of the Lord! God is the Lord and has appeared to us! Save us, O Son of God, baptized by John in the Jordan..."*
     - **Hymns:** Theophany Troparion (`Tone 1`), *Glory, both now*, Theophany Kontakion (`Tone 4`).
     - **Instead of Trisagion:** **`"As many as have been baptized into Christ, have put on Christ. Alleluia"`** (`liturgy.py` l. 721).
     - **Prokeimenon:** Tone 4 (`"Blessed is He Who comes in the name of the Lord; God is the Lord and has appeared to us"`).
     - **Epistle:** `Titus 2:11–14; 3:4–7`.
     - **Alleluia:** Tone 4 (`"Bring to the Lord, O sons of God, bring to the Lord young rams"`).
     - **Gospel:** `Matthew 3:13–17` (Baptism of Christ in the Jordan).
     - **Instead of `"It is truly right"`:** Ode 9 Refrain + Irmos (`"Magnify, O my soul... Every tongue is at a loss to praise You worthily"`, Tone 2).
     - **Communion Hymn:** `"The grace of God has appeared for the salvation of all. Alleluia"`; **Instead of `"We have seen the true light"`:** Theophany Troparion (`liturgy.py` l. 1363).
     - **SECOND (MORE SOLEMN) GREAT SANCTIFICATION OF WATER (Immediately after the Prayer behind the Ambo, `§3.5.4` ll. 1708, 1722 & Lviv Synod Title IV Ch. IV `§I.2`):** Solemn cross-and-banner procession outdoors to a river/lake/ice-cross (or prepared Jordan font) chanting `"The voice of the Lord upon the waters"`, the complete Great Sanctification order (`Isa 35:1–10; 55:1–13; 12:3–6`; `1 Cor 10:1–4`; `Mark 1:9–11`; Great Litany; `"Great are You, O Lord"`; triple candle/hand/breath/Cross immersion singing `"When You, O Lord, were baptized"`), return to church singing `"Let us praise, O faithful"`, `"Blessed be the name"`, Psalm 33, and Festal Dismissal (*"May He Who deigned to be baptized by John in the Jordan for our salvation, Christ our true God..."*). *(Pastoral Jordan House Blessings begin today through Jan 14.)*

---

### Day 19 — Thursday, January 7, 2027
**Synaxis of the Holy, Glorious Prophet, Forerunner, and Baptist John (`[GT DOX]`)**  
- **Citations:** [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1730-L1786) `§3.5.5` Case I (`On Weekdays`)  
- **Vestments & Fast:** Bright (White/Gold); No fast.
- **Liturgical Cycle:**
  1. **Wed Jan 6 Evening — Festal Vespers with Entrance:** **No Kathisma** (omitted due to preceding Vigil, `§3.5.5` l. 1733); Psalm 140 (`6`: `3` Theophany + `3` Forerunner; *Glory*: Forerunner, *Both now*: Theophany); **Entrance with Censer**; **Great Prokeimenon, Tone 7:** **`"Our God is in heaven and on earth; all things whatsoever He has willed, He has done"`** (`3` verses, `§3.5.5` l. 1740); Festal Aposticha (*Glory*: Forerunner, *Both now*: Theophany); Troparia: Forerunner (`"The memory of the righteous is celebrated with hymns of praise"`, Tone 2), *Glory, both now*: Theophany.
  2. **Small Compline:** **No Canon** (Octoechos Theotokos Canon omitted, `§3.5.5` l. 1750); Kontakion of Forerunner (`"The Jordan trembled at Your bodily coming"`, Tone 6) & Theophany.
  3. **Thu Jan 7 Morning — Daily Midnight Office** (Theophany Troparion & Forerunner Kontakion, `§3.5.5` l. 1756) **+ Synaxis Matins + First Hour:** *Small Matins up to Canon, Great Matins from Canon to end* (`§3.5.5` l. 1758): `"God is the Lord"` (Theophany `2x`, *Glory*: Forerunner, *Both now*: Theophany); `2` Kathismata + Festal Sessionals; Psalm 50 (no Polyeleos or Matins Gospel); **Three Canons (`14`):** 1st Theophany (`6`) + 2nd Theophany (`4`) + Forerunner (`4`), Katavasia `"The depths"`; After Ode 3: Kontakion/Ikos of Theophany & Sessionals; After Ode 6: Kontakion & Ikos of Forerunner; Ode 9: `"More honorable"` omitted (Festal & Forerunner refrains); Exapostilaria (Forerunner + Theophany); Sung Praises (`4` Forerunner; *Glory*: Forerunner, *Both now*: Theophany); **Sung Great Doxology**; Troparia (Forerunner, *Glory, both now*: Theophany) + **First Hour**.
  4. **Hours III, VI (+ IX) + Divine Liturgy of St. John Chrysostom:** Festal/Daily Antiphons of Theophany (`§3.5.5` l. 1778); Entrance: Festal; Troparia of Theophany & Forerunner; *Glory*: Kontakion of Forerunner (Tone 6), *Both now*: Kontakion of Theophany (Tone 4); Trisagion (`"Holy God"`); **Prokeimenon:** Tone 7 Forerunner (`"The righteous man shall rejoice in the Lord"`); **Epistle:** `Acts 19:1–8` *(+ weekday `James 4:7–5:9` [Jul.] | `1 Pet 4:12–5:5` [Greg.] if kept)*; **Alleluia:** Tone 4; **Gospel:** `John 1:29–34` (`"Behold the Lamb of God"`); **Instead of `"It is truly right"`:** Ode 9 Irmos of Theophany; **Communion Hymn:** `"The grace of God"` + `"In everlasting remembrance"`; Post-Communion: Theophany Troparion.

---

### Day 20 — Friday, January 8, 2027
**Afterfeast of Theophany (Day 3); Ven. George the Chozebite & Ven. Domnica (`[4 NO]`)**  
- **Citations:** Dolnytsky `§2.14`  
- **Vestments & Fast:** Bright (White/Gold); Friday abstinence (wine & oil permitted in classical Afterfeast Typikon; meatless Friday under 1966 UGCC law).
- **Liturgical Cycle:**
  1. **Thu Jan 7 Evening — Daily Vespers:** Kathisma 18; Psalm 140 (`3` Theophany + `3` Saints; *Glory, both now*: Theophany); Prokeimenon Tone 6; Theophany Aposticha; Troparia: Saints, *Glory, both now*: Theophany.
  2. **Small Compline:** No Canon; Theophany Kontakion.
  3. **Fri Jan 8 Morning — Daily Midnight Office + Daily Matins + First Hour:** `"God is the Lord"` (Theophany + Saints); `2` Kathismata; Canons: Theophany (`6`) + George (`4`) + Domnica (`4`), Katavasia `"The depths"` (Odes 3, 6, 8, 9); `"More honorable"`; Read Praises; Theophany Aposticha; **Small Doxology** + **First Hour**.
  4. **Hours III, VI (+ IX) + Divine Liturgy of St. John Chrysostom:** Daily Antiphons of Theophany; Troparia of Theophany & Saints; *Glory*: Saints, *Both now*: Theophany; Prokeimenon & Alleluia of Theophany; **Epistle & Gospel:** `1 Peter 1:1–2, 10–12; 2:6–10` & `Mark 12:1–12` *(Jul. Wk 32 Fri)* | `2 Peter 1:1–10` & `Mark 13:1–8` *(Greg. Wk 33 Fri)*; Ode 9 Irmos of Theophany; Communion `"The grace of God"`; Post-Communion: Theophany Troparion.

---

### Day 21 — Saturday, January 9, 2027
**Saturday after Theophany; Martyr Polyeuctus (`[4 TR]`)**  
- **Citations:** [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1833-L1842) `§3.5.6` Case I; Dolnytsky `§2.15`  
- **Vestments & Fast:** Bright (White/Gold); No fast.
- **Liturgical Cycle:**
  1. **Fri Jan 8 Evening — Daily Vespers:** Kathisma 18; Psalm 140 (`3` Theophany + `3` Martyr; *Glory*: Theophany, *Both now*: Dogmatikon of the departing Tone, `§2.15`); Prokeimenon Tone 7; Theophany Aposticha (no Necrosimon); Troparia: Martyr Polyeuctus, *Glory, both now*: Theophany.
  2. **Small Compline:** No Canon; Theophany Kontakion.
  3. **Sat Jan 9 Morning — Saturday Midnight Office** (Theophany Troparion & Kontakion) **+ Daily Matins + First Hour:** `"God is the Lord"` (Theophany + Martyr); Kathismata `16 & 17`; Canons: Theophany (`6`) + Martyr (`4`), Katavasia `"The depths"` (Odes 3, 6, 8, 9); `"More honorable"`; Read Praises; Theophany Aposticha; **Small Doxology** + **First Hour**.
  4. **Hours III, VI (+ IX) + Divine Liturgy of St. John Chrysostom:** Daily Antiphons of Theophany; Troparia of Theophany & Martyr; *Glory*: Martyr, *Both now*: Theophany; Prokeimenon Tone 4 (Theophany) & Tone 8 (Saturday); **Epistle & Gospel of Saturday after Theophany:** `Ephesians 6:10–17` & `Matthew 4:1–11` (Temptation of Christ in the Wilderness, `§3.5.6` l. 1840); Ode 9 Irmos of Theophany; Communion `"The grace of God"` + `"Blessed are they whom You have chosen"`; Post-Communion: Theophany Troparion.

---

### Day 22 — Sunday, January 10, 2027
**Sunday after Theophany; St. Gregory of Nyssa & Ven. Dometian of Melitene (`[4 A+G]`) *(+ Sunday of Zacchaeus under Gregorian Paschalion)***  
- **Citations:** Dolnytsky `§2.13`; [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1849-L1858) `§3.5.7` Case I; `§3.4` Intro ll. 609, 656 & fn. `[^290]`  
- **Tone & Eothinon:** **Tone 7, Eothinon 10** *(Julian, 32nd Sun.)* | **Tone 8, Eothinon 11** *(Gregorian, Sun. after Theophany + Zacchaeus)*  
- **Vestments & Fast:** Bright (White/Gold); No fast. *(Per `§2.13` l. 614, second saint Ven. Dometian is sung at Compline/transferred.)*
- **Liturgical Cycle:**
  1. **Sat Jan 9 Afternoon — Small Vespers.**
  2. **Sat Jan 9 Evening — Great Vespers:** Kathisma 1 (full); Psalm 140 (`10`: `4` Resurrectional + `3` Theophany + `3` St. Gregory of Nyssa; *Glory*: Theophany [or Saint], *Both now*: Dogmatic Theotokion of the Tone); **Entrance with Censer**; Prokeimenon `"The Lord is King"`; Resurrectional Aposticha (*Glory, both now*: Theophany); Dismissal Troparia: Resurrectional, St. Gregory, *Glory, both now*: Theophany.
  3. **Small Compline:** Canon of Ven. Dometian (displaced saint; no Octoechos Canon); Resurrectional, St. Gregory, & Theophany Kontakia.
  4. **Sun Jan 10 Early Morning — Sunday Midnight Office.**
  5. **Sun Jan 10 Morning — Sunday Matins + First Hour:** `"God is the Lord"` (Resurrectional `2x`, St. Gregory, *Both now*: Theophany); `2` Kathismata; Evlogitaria; Hypakoe & Graduals of the Tone; **Matins Gospel:** **Eothinon 10** (`John 21:1–14`, Jul.) | **Eothinon 11** (`John 21:15–25`, Greg.); `"Having beheld the Resurrection"`; Psalm 50; Canons (`14`: Resurrection `4` + Theophany `6` + St. Gregory `4`); **Katavasia (every ode):** Tone 2 `"The depths"`; After Ode 3: Kontakion/Ikos & Sessionals of Saint & Feast; After Ode 6: Resurrectional Kontakion & Ikos; Ode 9: **`"More honorable"` IS sung** (`§2.13` l. 636); Exapostilaria (Eothinon + Saint + Theophany); Praises (`8`: `4` Resurrectional + `4` Theophany [with Gospel Sticheron at *Glory*], *Both now*: `"Most blessed are You"`); **Great Doxology** + **First Hour**.
  6. **Hours III & VI + Divine Liturgy of St. John Chrysostom:**
     - **Antiphons:** Typical Psalms & Beatitudes (`6` Tone + `4` Theophany Ode 6, or Festal Antiphons per local custom, `§2.13` l. 651); Entrance: Sunday.
     - **Hymns:** Troparia of Resurrection, Theophany, & St. Gregory; Kontakia of Resurrection, *Glory*: St. Gregory, *Both now*: Theophany.
     - **Trisagion**; **Prokeimenon:** Tone 1 Sunday after Theophany (`"Let Your mercy, O Lord, be upon us"`) + Tone of Week / St. Gregory (`Tone 7`).
     - **Epistle(s):** **Sunday after Theophany:** `Ephesians 4:7–13` *(+ under Gregorian Paschalion, **Zacchaeus:** `1 Timothy 4:9–15`, fn. `[^290]`; + St. Gregory `1 Cor 12:7–11` if kept)*.
     - **Alleluia:** Tone 5 (`"I will sing of Your mercies, O Lord, forever"`).
     - **Gospel(s):** **Sunday after Theophany:** `Matthew 4:12–17` (`"The people sitting in darkness have seen a great light"`) *(+ under Gregorian Paschalion, **Zacchaeus:** `Luke 19:1–10`; + St. Gregory `Matt 10:1, 5–8` if kept)*.
     - **Megalynarion:** `"It is truly right"` (`§2.13` l. 657; or Ode 9 Irmos of Theophany); **Communion Hymn:** `"Praise the Lord from the heavens"`; Post-Communion: Theophany Troparion.

---

### Day 23 — Monday, January 11, 2027
**Afterfeast of Theophany (Day 6); Venerable Theodosius the Cenobiarch (`[POL]`)**  
- **Citations:** [Final_Dolnytsky_part2_general_rubrics.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part2_general_rubrics.md#L746-L786) `§2.16` (`Afterfeast with a Polyeleos Saint on Weekdays`); [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1871) `§3.5.8`  
- **Vestments & Fast:** Bright (White/Gold); No fast.
- **Liturgical Cycle:**
  1. **Sun Jan 10 Evening — Great Vespers (without Vigil):** No Kathisma (Sunday evening, `§2.16` l. 752); Psalm 140 (`8`: `3` Theophany + `5` St. Theodosius; *Glory*: St. Theodosius, *Both now*: Theophany); **Entrance with Censer**; Prokeimenon `"Behold now, bless the Lord"` (Tone 8); **`3` Old Testament Readings of the Venerable** (`Wisdom 3:1–9`; `Wisdom 5:15–6:3`; `Wisdom 4:7–15`); Theophany Aposticha (*Glory*: St. Theodosius, *Both now*: Theophany); Troparia: St. Theodosius (`"With the streams of your tears"`, Tone 8), *Glory, both now*: Theophany.
  2. **Small Compline:** No Canon; Kontakia of St. Theodosius & Theophany.
  3. **Mon Jan 11 Morning — Daily Midnight Office + Polyeleos Festal Matins + First Hour:** `"God is the Lord"` (Theophany `2x`, *Glory*: St. Theodosius, *Both now*: Theophany); `2` Kathismata; **Polyeleos** (`Ps 134–135`) + **Magnification of Ven. Theodosius**; Sessional Hymn; 1st Antiphon of Tone 4; Prokeimenon Tone 7 (`"Precious in the sight of the Lord is the death of His saints"`); **Matins Gospel:** `Matthew 11:27–30`; Psalm 50 + Sticheron of St. Theodosius; Canons (`14`: Theophany `6` + St. Theodosius `8`), **Katavasia (every ode):** Tone 2 `"The depths"`; After Ode 3: Kontakion/Ikos of Theophany & Sessionals; After Ode 6: Kontakion & Ikos of St. Theodosius (`"Planted in the courts of your Lord"`, Tone 8); Ode 9: `"More honorable"` (sung); Exapostilaria (Saint + Feast); **Sung Praises** (`4` Saint; *Glory*: Saint, *Both now*: Theophany); **Sung Great Doxology**; Troparia (Saint, *Glory, both now*: Theophany) + **First Hour**.
  4. **Hours III, VI (+ IX) + Divine Liturgy of St. John Chrysostom:** Daily Antiphons of Theophany (or Beatitudes: `4` Feast + `4` Saint Ode 6, `§2.16` l. 780); Troparia of Theophany & St. Theodosius; *Glory*: Kontakion of St. Theodosius, *Both now*: Theophany; Prokeimenon of Theophany (Tone 4) & Venerable (Tone 7); **Epistles:** Weekday (`1 Pet 2:21–3:9` [Jul. & Greg. Wk 33/34 Mon]) + St. Theodosius (`2 Corinthians 4:6–15`); **Gospels:** Weekday (`Mark 12:13–17`) + St. Theodosius (`Matthew 11:27–30` or `Luke 6:17–23`); Ode 9 Irmos of Theophany; Communion `"The grace of God"` + `"In everlasting remembrance"`; Post-Communion: Theophany Troparion.

---

### Day 24 — Tuesday, January 12, 2027
**Afterfeast of Theophany (Day 7); Martyr Tatiana of Rome (`[4 NO]`)**  
- **Citations:** Dolnytsky `§2.14`, [Final_Dolnytsky_part5_temple.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part5_temple.md#L747) `§5.3.5`  
- **Vestments & Fast:** Bright/Red; No fast.
- **Liturgical Cycle:**
  1. **Mon Jan 11 Evening — Daily Vespers:** Kathisma 18; Psalm 140 (`3` Theophany + `3` Martyr Tatiana; *Glory, both now*: Theophany); Prokeimenon Tone 4; Theophany Aposticha; Troparia: Martyr, *Glory, both now*: Theophany.
  2. **Small Compline:** No Canon; Theophany Kontakion.
  3. **Tue Jan 12 Morning — Daily Midnight Office + Daily Matins + First Hour:** `"God is the Lord"` (Theophany + Martyr); `2` Kathismata; Canons: Theophany (`6`) + Martyr (`4`), Katavasia `"The depths"` (Odes 3, 6, 8, 9); `"More honorable"`; Read Praises; Theophany Aposticha; **Small Doxology** + **First Hour**.
  4. **Hours III, VI (+ IX) + Divine Liturgy of St. John Chrysostom:** Daily Antiphons of Theophany; Troparia of Theophany & Martyr; *Glory*: Martyr, *Both now*: Theophany; Prokeimenon & Alleluia of Theophany; **Epistle & Gospel:** `1 Peter 3:10–22` & `Mark 12:18–27` *(Wk 33/34 Tue)*; Ode 9 Irmos of Theophany; Communion `"The grace of God"`; Post-Communion: Theophany Troparion.

---

### Day 25 — Wednesday, January 13, 2027
**Afterfeast of Theophany (Day 8); Holy Martyrs Hermylus and Stratonicus (`[4 TR]`) *(+ Venerable Fathers Slain at Sinai & Raithu `[4 A+G]` transferred from Jan 14 per Dolnytsky `§2.19` Note 1)***  
- **Citations:** [Final_Dolnytsky_part2_general_rubrics.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part2_general_rubrics.md#L828) `§2.19` Note 1; [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1877) `§3.5.9`  
- **Vestments & Fast:** Bright (White/Gold); Wednesday abstinence (wine & oil permitted in classical Afterfeast Typikon).
- **Liturgical Cycle:**
  1. **Tue Jan 12 Evening — Daily Vespers:** Kathisma 18; Psalm 140 (`3` Theophany + `3` Martyrs Hermylus & Stratonicus [or `2` Feast + `2` Martyrs + `2` Sinai/Raithu Fathers if transferred here per `§2.19` Note 1]; *Glory*: Sinai Fathers/Martyrs, *Both now*: Theophany); Prokeimenon Tone 1; Theophany Aposticha; Troparia: Martyrs (+ Sinai Fathers), *Glory, both now*: Theophany.
  2. **Small Compline:** No Canon (or Canon of Sinai/Raithu Fathers if sung at Compline rather than transferred); Theophany Kontakion.
  3. **Wed Jan 13 Morning — Daily Midnight Office + Daily Matins + First Hour:** `"God is the Lord"` (Theophany + Martyrs/Sinai Fathers); `2` Kathismata; Canons: Theophany (`6`) + Martyrs (`4`) (+ Sinai Fathers `4` if transferred here), Katavasia `"The depths"` (Odes 3, 6, 8, 9); `"More honorable"`; Read Praises; Theophany Aposticha; **Small Doxology** + **First Hour**.
  4. **Hours III, VI (+ IX) + Divine Liturgy of St. John Chrysostom:** Daily Antiphons of Theophany; Troparia of Theophany & Martyrs (+ Sinai Fathers); *Glory*: Martyrs/Fathers, *Both now*: Theophany; **Epistle & Gospel:** `1 Peter 4:1–11` & `Mark 12:28–37` *(+ Sinai Fathers `Rom 8:28–39` & `Matt 4:25–5:12` if transferred here)*; Ode 9 Irmos of Theophany; Communion `"The grace of God"`; Post-Communion: Theophany Troparion.

---

### Day 26 — Thursday, January 14, 2027
**Apodosis (Leave-taking) of the Holy Theophany of Our Lord (`[GT DOX]`); *(Venerable Fathers Slain at Sinai & Raithu `[4 A+G]` transferred to Jan 13 or Compline)***  
- **Citations:** [Final_Dolnytsky_part2_general_rubrics.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part2_general_rubrics.md#L872-L905) `§2.20`; [Final_Dolnytsky_part3_menaion.md](Data/Service%20Books/Typikon/Monuments/2010_Lviv_Typikon/Final_Dolnytsky_part3_menaion.md#L1877) `§3.5.9`  
- **Vestments & Fast:** **Bright (White/Gold)**; No fast.
- **Liturgical Cycle:**
  1. **Wed Jan 13 Evening — Apodosis Vespers:** Kathisma 18; Psalm 140 (`6` Festal stichera of Theophany; *Glory, both now*: Theophany); **No Entrance** (`§2.20` l. 886); Prokeimenon of Wednesday Evening (Tone 5); Festal Aposticha of Theophany Day; Theophany Troparion (`1x`). *(Sinai & Raithu Fathers are transferred to Jan 13 or read at Compline per `§2.19` Note 1 l. 828 & `§3.5.9`.)*
  2. **Small Compline:** Canon of Sinai/Raithu Fathers (if not transferred to Jan 13; last day of Octoechos Theotokos Canon suppression, `§3.4.6` l. 992); Theophany Kontakion.
  3. **Thu Jan 14 Morning — Daily Midnight Office** (Theophany Troparion & Kontakion) **+ Apodosis Festal Matins + First Hour:** `"God is the Lord"` + **Theophany Troparion (`3x`)**; `2` Kathismata + Festal Sessional Hymns; **No Polyeleos and No Matins Gospel** (`§2.20` ll. 891–892); Psalm 50; **Both Theophany Canons** (`12` or `14`), **Katavasia `"The depths of the sea"`** (final day of Theophany Katavasia; shifts on Jan 15 to `"Dry land appeared"`, Tone 3 Meeting of the Lord, `§5.3.I` l. 523); After Ode 3: Theophany Hypakoe; After Ode 6: Theophany Kontakion & Ikos; **Ode 9:** Festal Megalynaria (no `"More honorable"`); Theophany Exapostilarion (`3x`); **Sung Praises** (`4` Theophany; *Glory*, *Both now* of Feast); **Sung Great Doxology**; Theophany Troparion + **First Hour** (Theophany Troparion & Kontakion alone).
  4. **Hours III, VI (+ IX) + Divine Liturgy of St. John Chrysostom:**
     - **Festal Antiphons of Theophany** (`§2.20` l. 901), Entrance `"Blessed is He Who comes..."`, Theophany Troparion & Kontakion alone.
     - **Trisagion** (`"Holy God"`, `§2.20` l. 902; `liturgy.py` l. 721).
     - **Prokeimenon (Tone 4), Alleluia (Tone 4), Ode 9 Irmos (`"Magnify, O my soul... Every tongue is at a loss"`), Communion (`"The grace of God has appeared"`), and Post-Communion (`"When You, O Lord, were baptized"`) of Theophany.**
     - **Epistle & Gospel:** Weekday sequential reading per `§2.20` l. 904: `1 Peter 4:12–5:5` & `Mark 12:38–44` *(Wk 33/34 Thu)* *(note: [02b_05_january.json](json_db/02b_05_january.json) also records `Acts 19:1–8` & `John 1:29–34`)*.
     - **Solemn Festal Dismissal of Theophany** (*concluding the 26-day Nativity–Theophany festal cycle at the close of the Divine Liturgy; on Thursday evening Jan 14, Vespers for Jan 15 [Sts. Paul of Thebes & John the Hut-dweller] resumes the ordinary Octoechos/Menaion cycle*).

---

---

## III. Engine Gaps & Canonical Test-Suite Diagnosis (Tracked for Stage 2)

During canonical verification of this 26-day schedule against the 2010 Lviv / Dolnytsky _Typikon_ and 1996 _Ordo Celebrationis_, four Dec–Jan engine/data gaps and two test-suite blind spots were identified and deferred to Stage 2:

1. **Four Dec–Jan Engine / Data Gaps:**
   - **Floating Menaion Saturdays & Sundays (`Dec 26–31`, `Jan 2–14`):** Missing *Saturday/Sunday after Nativity* and *before/after Theophany* collision rules, plus the Gregorian `Jan 10, 2027` *Sunday after Theophany + Zacchaeus* join when *Publican & Pharisee* falls on `Jan 17` (Dolnytsky `§3.4` Intro & fn. `[^290]`).
   - **Weekday Vigil Composition (`Thu Dec 24`, `Tue Jan 5`):** When Nativity/Theophany Eves fall on Monday–Friday, the engine did not assemble **Great Compline + Litiya & Artoklasia + Festal Matins (+ First Hour)** as the All-Night Vigil (*Ordo* `§§ 53–84`, Dolnytsky `§1.3.3`, `§3.4.8`, `§3.5.4`).
   - **Great Sanctification of Water Slots (`Tue Jan 5`, `Wed Jan 6`):** Missing top-level service/post-Ambo rite slots for both Jordan Blessings (`§3.5.4`, 1891 Lviv Synod Title IV Ch. IV `§I.2`).
   - **Small Compline Octoechos-Canon Suppression (`Dec 20 – Jan 14`):** `engine/resolvers/compline.py` did not suppress the Octoechos Canon to the Theotokos across the Dec 20 – Jan 14 cycle (`§3.4.6`, `§3.4.9`, `§3.5.5`).

2. **Test-Suite Blind Spots Replaced in Stage 2:**
   - `scripts/audit_canonical_truth_pipeline.py` (`26 invariants / 5 contracts`) focused ~80% on negative formatting/key-leak hygiene plus September Exaltation checks across its 365-day loops.
   - `tests/test_service_day_multi_audit.py` restricted `ServiceDayMultiAuditor` to 10 hardcoded dates in 2026 (skipping all of December) while `scripts/service_day_multi_auditor.py` currently fails collection on `from scratch.audit_recursive_resolvers import ...` (archived at `scripts/archived_pipelines/4f025ce6_audit_recursive_resolvers.py`).
   - **Stage 2 Plan:** Build an independent, book-derived **Dolnytsky Parts I–V + _Ordo_ Canonical Specification Oracle** (`tests/canonical_oracle/`) verifying every service and slot positively across all `365/366` days and all `70` Paschal year-shapes (`35` keys × Common/Leap) in both Gregorian and Julian Paschalions (`Slot → Service → Day → Week/Octave → Month → Year & 70-Shape Universe`).
