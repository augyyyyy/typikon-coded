# Stamford Short Typikon: Cases 1–4, 25 Service Slugs, & Policy Flags

This playbook documents the complete CLI flag matrix and Short Typicon Cases 1–4 for `scripts/compile_stamford_office.py`, isolated strictly from the 2010 Lviv Typikon Hub (`RuthenianEngine`).

## 1. Date & Civil-Evening Disambiguation
- `--date YYYY-MM-DD` (required): Target ISO date.
- Default behavior (`--civil-evening` omitted): `--service vespers` compiles **Eve Vespers for liturgical day `YYYY-MM-DD`**.
- `--civil-evening`: Shifts evening offices (`vespers`, `small-compline`, `great-compline`) to the incoming liturgical day `YYYY-MM-DD + 1` when prose specifies a civil evening (*"Sunday evening Vespers"*, *"Vespers tonight"*, *"Friday night Compline"*).

## 2. Supported `--service` Slugs (25 Slugs)
| Category | Supported `--service` Slugs |
| :--- | :--- |
| **Daily & Composite** | `daily-office` (Eve Vespers + Matins + Hours 1/3/6/9 + Short Typicon Liturgy Hymn Summary, or Great Fast / Holy Week / Pascha bundle) |
| **Fixed Hours & Offices** | `vespers`, `matins`, `hours`, `hour-1`, `hour-3`, `hour-6`, `hour-9`, `typica`, `small-compline`, `great-compline`, `nocturn` |
| **Liturgy & Propers** | `liturgy-propers`, `liturgy` |
| **Great Fast / Holy Week / Pascha** | `royal-hours`, `paschal-hours`, `passion-matins`, `shroud-vespers`, `jerusalem-matins`, `paschal-matins`, `kneeling-vespers`, `matins-with-prostrations` |
| **Occasional Services** | `te-deum`, `supplication`, `panakhyda` |

## 3. Output Modes (`--mode`) & `--dry-run`
- `--mode both` (default): Compiles both `_Propers.md` (variables-only sheet) and `_Full.md` (countdown-interleaved linear worship booklet).
- `--mode propers`: Compiles `_Propers.md` only.
- `--mode full`: Compiles `_Full.md` only.
- `--dry-run`: Emits a compact `<= 2,000 B` JSON preflight receipt (`status: "DRY_RUN"`, `disk_writes: 0`) without writing to `reports/digests/generated_digests/`.

## 4. Short Typicon Cases 1–4 (Section "4. Short Typicon")
1. **Case 1 (Simple Weekday / Ordinary Rank)**: Standard weekday or simple saint commemoration with Octoechos/Menaion propers.
2. **Case 2 (Polyeleos / Great Saint on Weekday)**: Elevated saint commemoration with Polyeleos/Festal Matins Gospel & stichera distribution.
3. **Case 3 (Sunday + Feast / Forefeast / Afterfeast)**: Sunday Resurrectional framework combined with Menaion/Triodion/Pentecostarion propers.
4. **Case 4 (Temple Patron Feast)**: Activated by `--patron`; overrides Sunday Matins with Festal Prokimenon & Gospel for the parish patron.

## 5. Parish Policy Flags
- `--paschalion {gregorian,julian}` (default: `gregorian`)
- `--patron`: Enable Short Typicon Case 4 temple patron override.
- `--no-palamas`: Omit 2014 Appendix propers of St. Gregory Palamas on 2nd Sunday of Great Fast.
- `--eucharist-on-sunday`: Move Feast of the Most Holy Eucharist from Thursday (`+60`) to Sunday (`+63`).
- `--christ-the-king {october,fifth-before-nativity,off}` (default: `october`)
- `--western-feasts {on,off}` (default: `on`)
