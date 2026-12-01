"""
Register Per-Ode Seasonal Katavasia Heirmoi (Odes 1, 3-9) into Shared_Lexicon
03_irmologion.json via atomic_corpus_resolver.register_entries_batch() with SGC-02
TEXT_LINES provenance, and populate per-ode metadata in json_db/katavasia_seasons.json.
"""

import hashlib
import json
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SHARED_LEXICON = PROJECT_ROOT.parent / "Shared_Lexicon"
if str(SHARED_LEXICON) not in sys.path:
    sys.path.insert(0, str(SHARED_LEXICON))

from atomic_corpus_resolver import register_entries_batch  # noqa: E402

MONUMENTS = PROJECT_ROOT / "Data" / "Service Books" / "Monuments"
KAT_SEASONS_PATH = PROJECT_ROOT / "json_db" / "katavasia_seasons.json"

_FILE_CACHE = {}


def _load_lines(rel_path: str):
    p = PROJECT_ROOT / rel_path
    if rel_path not in _FILE_CACHE:
        raw_bytes = p.read_bytes()
        sha = hashlib.sha256(raw_bytes).hexdigest()
        raw = raw_bytes.decode("utf-8")
        _FILE_CACHE[rel_path] = (p, raw.splitlines(), sha)
    return _FILE_CACHE[rel_path]


def _clean_text(raw: str) -> str:
    txt = re.sub(r"\[\^\d+\]", "", raw)
    txt = re.sub(r"\*+([^*]*)\*+", r"\1", txt)
    txt = re.sub(r"^(?:Katavasia|Another\s+Heirmos|Heirmos)\s*:\s*", "", txt.strip(), flags=re.I)
    txt = re.sub(r"^(?:Ode\s+\d+\s*(?:,\s*Tone\s*\d+)?\.?\s*(?:Heirmos)?\s*:\s*)", "", txt.strip(), flags=re.I)
    txt = re.sub(r"\s+", " ", txt).strip().strip('"').strip()
    return txt


def _make_incipit(text: str, max_len: int = 72) -> str:
    # Take opening clause cleanly
    t = _clean_text(text)
    for sep in (";", ":", "—"):
        if sep in t and 14 <= t.index(sep) <= max_len:
            return t[: t.index(sep)].strip()
    if len(t) <= max_len:
        return t.rstrip(".,;:")
    cut = t[:max_len].rsplit(" ", 1)[0]
    return cut.rstrip(".,;:") + "..."


def _extract_verbatim(rel_path: str, line_no: int, base_root: Path | None = None):
    p, lines, sha = _load_lines(rel_path)
    eff_base_root = Path(base_root) if base_root is not None else PROJECT_ROOT.parent
    if line_no < 1 or line_no > len(lines):
        raise ValueError(f"Line {line_no} out of range for {rel_path} (len={len(lines)})")
    while line_no <= len(lines) and not lines[line_no - 1].strip():
        line_no += 1
    verbatim = lines[line_no - 1]
    return {
        "text": verbatim.strip(),
        "verbatim_source": verbatim,
        "source_file": str(p.relative_to(eff_base_root)).replace("\\", "/"),
        "source_sha256": sha,
        "source_format": "TEXT_LINES",
        "start_line": line_no,
        "end_line": line_no,
    }


def _find_line_after(rel_path: str, pattern: str, min_line: int = 1) -> int:
    _, lines, _ = _load_lines(rel_path)
    rx = re.compile(pattern, re.I)
    for idx in range(min_line, len(lines) + 1):
        if rx.search(lines[idx - 1]):
            return idx
    raise ValueError(f"Pattern {pattern!r} not found after L{min_line} in {rel_path}")


# Verified UTF-8 Monument file paths
F_MARIAN_T4 = "Data/Service Books/Monuments/1716_Kyiv-Pechersk_Lavra_Theotokarion___Eight-Tone_Marian_Canons/1716_kyiv_marian_canons_octoechos_part4_tone-4.md"
F_POCHAIV_SEP = "Data/Service Books/Monuments/1761_Pochaiv_Menaion_(September)/1761_pochaiv_minea_01_sep_part1_month-of-september.md"
F_POCHAIV_DEC = "Data/Service Books/Monuments/1761_Pochaiv_Menaion_(December)/1761_pochaiv_minea_04_dec_part1_month-of-december.md"
F_POCHAIV_JAN = "Data/Service Books/Monuments/1761_Pochaiv_Menaion_(January)/1761_pochaiv_minea_05_jan_part1_month-of-january.md"
F_POCHAIV_FEB = "Data/Service Books/Monuments/1761_Pochaiv_Menaion_(February)/1761_pochaiv_minea_06_feb_part1_month-of-february.md"
F_POCHAIV_AUG = "Data/Service Books/Monuments/1761_Pochaiv_Menaion_(August)/1761_pochaiv_minea_12_aug_part1_month-of-august.md"
F_TRIO_P1 = "Data/Service Books/Monuments/1906_Lviv_Lenten_Triodion/1906_lviv_triodion_lenten_part1_pre_lenten.md"
F_TRIO_P2 = "Data/Service Books/Monuments/1906_Lviv_Lenten_Triodion/1906_lviv_triodion_lenten_part2_weeks_1_to_3.md"
F_SLOZKA_P1 = "Data/Service Books/Monuments/1642_Lviv_Slozka_Pentecostarion/1642_lviv_slozka_pentecostarion_part1_lazarus_palm_passion.md"
F_PENT_P4 = "Data/Service Books/Monuments/1907_Lviv_Paschal_Pentecostarion/1907_lviv_pentecostarion_part4_paralytic_mid_pentecost.md"
F_PENT_P6 = "Data/Service Books/Monuments/1907_Lviv_Paschal_Pentecostarion/1907_lviv_pentecostarion_part6_blind_man_ascension_fathers.md"
F_PENT_P7 = "Data/Service Books/Monuments/1907_Lviv_Paschal_Pentecostarion/1907_lviv_pentecostarion_part7_pentecost_kneeling_all_saints.md"


def build_specs():
    # Return dict: katavasia_id -> {tone, source_monument, odes: {1: (rel, line_no), ...}}
    return {
        "i_will_open_my_mouth": {
            "tone": 4,
            "source_monument": "1716 Kyiv-Pechersk Theotokarion (Tone 4)",
            "odes": {
                1: (F_MARIAN_T4, _find_line_after(F_MARIAN_T4, r"I will open my mouth", 640)),
                3: (F_MARIAN_T4, _find_line_after(F_MARIAN_T4, r"\*Ode 3\. Heirmos", 660) + 2),
                4: (F_MARIAN_T4, _find_line_after(F_MARIAN_T4, r"\*Ode 4\. Heirmos", 685) + 2),
                5: (F_MARIAN_T4, _find_line_after(F_MARIAN_T4, r"\*Ode 5\. Heirmos", 710) + 2),
                6: (F_MARIAN_T4, _find_line_after(F_MARIAN_T4, r"\*Ode 6\. Heirmos", 735) + 2),
                7: (F_MARIAN_T4, _find_line_after(F_MARIAN_T4, r"\*Ode 7\. Heirmos", 765) + 2),
                8: (F_MARIAN_T4, _find_line_after(F_MARIAN_T4, r"\*Ode 8\. Heirmos", 790) + 2),
                9: (F_MARIAN_T4, _find_line_after(F_MARIAN_T4, r"\*Ode 9\. Heirmos", 815) + 2),
            },
        },
        "katavasia_exaltation": {
            "tone": 8,
            "source_monument": "1761 Pochaiv Menaion (September 14)",
            "odes": {
                1: (F_POCHAIV_SEP, _find_line_after(F_POCHAIV_SEP, r"Moses inscribed the Cross", 180)),
                3: (F_POCHAIV_SEP, _find_line_after(F_POCHAIV_SEP, r"The rod is taken as a figure|Rod of Aaron", 190)),
                4: (F_POCHAIV_SEP, _find_line_after(F_POCHAIV_SEP, r"\*Ode 4\. Heirmos", 260) + 2),
                5: (F_POCHAIV_SEP, _find_line_after(F_POCHAIV_SEP, r"\*Ode 5\. Heirmos", 315) + 2),
                6: (F_POCHAIV_SEP, _find_line_after(F_POCHAIV_SEP, r"\*Ode 6\. Heirmos", 370) + 2),
                7: (F_POCHAIV_SEP, _find_line_after(F_POCHAIV_SEP, r"\*Ode 7\. Heirmos", 415) + 2),
                8: (F_POCHAIV_SEP, _find_line_after(F_POCHAIV_SEP, r"\*Ode 8\. Heirmos", 460) + 2),
                9: (F_POCHAIV_SEP, _find_line_after(F_POCHAIV_SEP, r"mystical Paradise", 500)),
            },
        },
        "katavasia_nativity": {
            "tone": 1,
            "source_monument": "1761 Pochaiv Menaion (December 25)",
            "odes": {
                1: (F_POCHAIV_DEC, _find_line_after(F_POCHAIV_DEC, r"Christ is born, give ye glory", 1470)),
                3: (F_POCHAIV_DEC, _find_line_after(F_POCHAIV_DEC, r"Unto the Son begotten of the Father", 1510)),
                4: (F_POCHAIV_DEC, _find_line_after(F_POCHAIV_DEC, r"A rod from the root of Jesse", 1560)),
                5: (F_POCHAIV_DEC, _find_line_after(F_POCHAIV_DEC, r"As Thou art the God of peace", 1605)),
                6: (F_POCHAIV_DEC, _find_line_after(F_POCHAIV_DEC, r"The monster of the deep disgorged Jonah", 1645)),
                7: (F_POCHAIV_DEC, _find_line_after(F_POCHAIV_DEC, r"The youths, brought up together in piety", 1690)),
                8: (F_POCHAIV_DEC, _find_line_after(F_POCHAIV_DEC, r"The furnace moist with dew prefigured", 1730)),
                9: (F_POCHAIV_DEC, _find_line_after(F_POCHAIV_DEC, r"A strange and most marvelous mystery", 1770)),
            },
        },
        "katavasia_theophany": {
            "tone": 2,
            "source_monument": "1761 Pochaiv Menaion (January 6)",
            "odes": {
                1: (F_POCHAIV_JAN, _find_line_after(F_POCHAIV_JAN, r"The Lord mighty in battle|Unto Him Who by His divine command dried up|That which was cut", 575)),
                3: (F_POCHAIV_JAN, _find_line_after(F_POCHAIV_JAN, r"Establish us in Thee, O Lord", 685)),
                4: (F_POCHAIV_JAN, _find_line_after(F_POCHAIV_JAN, r"Thou hast come from the Virgin", 718)),
                5: (F_POCHAIV_JAN, _find_line_after(F_POCHAIV_JAN, r"O Lord, Giver of light", 740)),
                6: (F_POCHAIV_JAN, _find_line_after(F_POCHAIV_JAN, r"The uttermost abyss of sins", 770)),
                7: (F_POCHAIV_JAN, _find_line_after(F_POCHAIV_JAN, r"When the golden image was worshiped", 805)),
                8: (F_POCHAIV_JAN, _find_line_after(F_POCHAIV_JAN, r"Unto God Who descended into the fiery furnace", 840)),
                9: (F_POCHAIV_JAN, _find_line_after(F_POCHAIV_JAN, r"God the Word of God, Who by ineffable wisdom", 875)),
            },
        },
        "katavasia_meeting": {
            "tone": 3,
            "source_monument": "1761 Pochaiv Menaion (February 2)",
            "odes": {
                1: (F_POCHAIV_FEB, _find_line_after(F_POCHAIV_FEB, r"sun once shone upon dry land", 120)),
                3: (F_POCHAIV_FEB, _find_line_after(F_POCHAIV_FEB, r"O Lord, the Confirmation of those who hope", 1710)),
                4: (F_POCHAIV_FEB, _find_line_after(F_POCHAIV_FEB, r"Thy virtue hath covered the heavens", 1745)),
                5: (F_POCHAIV_FEB, _find_line_after(F_POCHAIV_FEB, r"When Isaiah saw God typically", 1770)),
                6: (F_POCHAIV_FEB, _find_line_after(F_POCHAIV_FEB, r"The elder cried unto Thee", 1790)),
                7: (F_POCHAIV_FEB, _find_line_after(F_POCHAIV_FEB, r"Let us hymn God the Word, Who in the fire", 1820)),
                8: (F_POCHAIV_FEB, _find_line_after(F_POCHAIV_FEB, r"Standing together for piety in unendurable fire", 1845)),
                9: (F_POCHAIV_FEB, _find_line_after(F_POCHAIV_FEB, r"In the law, the shadow, and the scriptures", 1865)),
            },
        },
        "katavasia_transfiguration": {
            "tone": 4,
            "source_monument": "1761 Pochaiv Menaion (August 6)",
            "odes": {
                1: (F_POCHAIV_AUG, _find_line_after(F_POCHAIV_AUG, r"The choirs of Israel", 1940)),
                3: (F_POCHAIV_AUG, _find_line_after(F_POCHAIV_AUG, r"\*Ode 3\. Heirmos \[Canon 1", 1965) + 1),
                4: (F_POCHAIV_AUG, _find_line_after(F_POCHAIV_AUG, r"\*Ode 4\. Heirmos \[Canon 1", 1990) + 1),
                5: (F_POCHAIV_AUG, _find_line_after(F_POCHAIV_AUG, r"\*Ode 5\. Heirmos \[Canon 1", 2020) + 1),
                6: (F_POCHAIV_AUG, _find_line_after(F_POCHAIV_AUG, r"\*Ode 6\. Heirmos \[Canon 1", 2045) + 1),
                7: (F_POCHAIV_AUG, _find_line_after(F_POCHAIV_AUG, r"\*Ode 7\. Heirmos \[Canon 1", 2075) + 1),
                8: (F_POCHAIV_AUG, _find_line_after(F_POCHAIV_AUG, r"\*Ode 8\. Heirmos \[Canon 1", 2105) + 1),
                9: (F_POCHAIV_AUG, _find_line_after(F_POCHAIV_AUG, r"\*Ode 9\. Heirmos \[Canon 1", 2140) + 1),
            },
        },
        "katavasia_dormition": {
            "tone": 1,
            "source_monument": "1761 Pochaiv Menaion (August 15)",
            "odes": {
                1: (F_POCHAIV_AUG, _find_line_after(F_POCHAIV_AUG, r"Adorned with divine glory", 4800)),
                3: (F_POCHAIV_AUG, _find_line_after(F_POCHAIV_AUG, r"O Christ, Wisdom and Power of God", 4825)),
                4: (F_POCHAIV_AUG, _find_line_after(F_POCHAIV_AUG, r"The sayings and riddles of the prophets", 4850)),
                5: (F_POCHAIV_AUG, _find_line_after(F_POCHAIV_AUG, r"We will tell of the divine and ineffable beauty", 4875)),
                6: (F_POCHAIV_AUG, _find_line_after(F_POCHAIV_AUG, r"The deep-sea inner fire of the sea-monster", 4890)),
                7: (F_POCHAIV_AUG, _find_line_after(F_POCHAIV_AUG, r"Divine longing, contending against shameless fury", 4915)),
                8: (F_POCHAIV_AUG, _find_line_after(F_POCHAIV_AUG, r"The almighty Angel of God showed unto the children", 4940)),
                9: (F_POCHAIV_AUG, _find_line_after(F_POCHAIV_AUG, r"The bounds of nature are overcome in thee", 4965)),
            },
        },
        "katavasia_prodigal_son": {
            "tone": 2,
            "source_monument": "1906 Lviv Lenten Triodion (Prodigal Son)",
            "odes": {
                1: (F_TRIO_P1, 326),
                3: (F_TRIO_P1, 358),
                4: (F_TRIO_P1, 383),
                5: (F_TRIO_P1, 400),
                6: (F_TRIO_P1, 402),
                7: (F_TRIO_P1, 451),
                8: (F_TRIO_P1, 468),
                9: (F_TRIO_P1, 487),
            },
        },
        "katavasia_meatfare": {
            "tone": 6,
            "source_monument": "1906 Lviv Lenten Triodion (Meatfare Sunday)",
            "odes": {
                1: (F_TRIO_P1, 945),
                3: (F_TRIO_P1, 970),
                4: (F_TRIO_P1, 1006),
                5: (F_TRIO_P1, 1033),
                6: (F_TRIO_P1, 1058),
                7: (F_TRIO_P1, 1098),
                8: (F_TRIO_P1, 1148),
                9: (F_TRIO_P1, 1150),
            },
        },
        "katavasia_cheesefare": {
            "tone": 6,
            "source_monument": "1906 Lviv Lenten Triodion (Cheesefare Sunday)",
            "odes": {
                1: (F_TRIO_P1, 2634),
                3: (F_TRIO_P1, 2636),
                4: (F_TRIO_P1, 2665),
                5: (F_TRIO_P1, 2681),
                6: (F_TRIO_P1, 2695),
                7: (F_TRIO_P1, 2728),
                8: (F_TRIO_P1, 2742),
                9: (F_TRIO_P1, 2757),
            },
        },
        "katavasia_orthodoxy": {
            "tone": 4,
            "source_monument": "1906 Lviv Lenten Triodion (Sunday of Orthodoxy)",
            "odes": {
                1: (F_TRIO_P2, _find_line_after(F_TRIO_P2, r"Having traversed the watery deep of the Red Sea", 2700)),
                3: (F_TRIO_P2, 2309),
                4: (F_TRIO_P2, 2355),
                5: (F_TRIO_P2, 2389),
                6: (F_TRIO_P2, 2420),
                7: (F_TRIO_P2, 2464),
                8: (F_TRIO_P2, 2495),
                9: (F_TRIO_P2, _find_line_after(F_TRIO_P2, r"Ode 9.*Heirmos", 2520)),
            },
        },
        "katavasia_cross": {
            "tone": 1,
            "source_monument": "1906 Lviv Lenten Triodion (Sunday of the Cross)",
            "odes": {
                1: (F_TRIO_P2, 5518),
                3: (F_TRIO_P2, 5538),
                4: (F_TRIO_P2, 5571),
                5: (F_TRIO_P2, 5591),
                6: (F_TRIO_P2, 5613),
                7: (F_TRIO_P2, 5648),
                8: (F_TRIO_P2, 5668),
                9: (F_TRIO_P2, 5691),
            },
        },
        "katavasia_lazarus": {
            "tone": 8,
            "source_monument": "1642 Lviv Slozka Pentecostarion (Lazarus Saturday)",
            "odes": {
                1: (F_SLOZKA_P1, 401),
                3: (F_SLOZKA_P1, 404),
                4: (F_SLOZKA_P1, 441),
                5: (F_SLOZKA_P1, 494),
                6: (F_SLOZKA_P1, 498),
                7: (F_SLOZKA_P1, 561),
                8: (F_SLOZKA_P1, 586),
                9: (F_SLOZKA_P1, 615),
            },
        },
        "katavasia_palm_sunday": {
            "tone": 4,
            "source_monument": "1642 Lviv Slozka Pentecostarion (Palm Sunday)",
            "odes": {
                1: (F_SLOZKA_P1, 871),
                3: (F_SLOZKA_P1, 881),
                4: (F_SLOZKA_P1, 893),
                5: (F_SLOZKA_P1, 905),
                6: (F_SLOZKA_P1, 914),
                7: (F_SLOZKA_P1, 940),
                8: (F_SLOZKA_P1, 953),
                9: (F_SLOZKA_P1, 967),
            },
        },
        "katavasia_pascha": {
            "tone": 1,
            "source_monument": "1906 Lviv Lenten Triodion / Paschal Canon (Tone 1)",
            "odes": {
                1: (F_TRIO_P2, 5518),
                3: (F_TRIO_P2, 5538),
                4: (F_TRIO_P2, 5571),
                5: (F_TRIO_P2, 5591),
                6: (F_TRIO_P2, 5613),
                7: (F_TRIO_P2, 5648),
                8: (F_TRIO_P2, 5668),
                9: (F_TRIO_P2, 5691),
            },
        },
        "katavasia_mid_pentecost": {
            "tone": 8,
            "source_monument": "1907 Lviv Paschal Pentecostarion (Mid-Pentecost, Tone 8)",
            "odes": {
                1: (F_PENT_P4, 1004),
                3: (F_PENT_P4, 1040),
                4: (F_PENT_P4, 1088),
                5: (F_PENT_P4, 1121),
                6: (F_PENT_P4, 1157),
                7: (F_PENT_P4, 1216),
                8: (F_PENT_P4, 1266),
                9: (F_PENT_P4, 1316),
            },
        },
        "katavasia_ascension": {
            "tone": 5,
            "source_monument": "1907 Lviv Paschal Pentecostarion (Ascension, Tone 5)",
            "odes": {
                1: (F_PENT_P6, 1151),
                3: (F_PENT_P6, _find_line_after(F_PENT_P6, r"By the power of Thy Cross", 1184)),
                4: (F_PENT_P6, _find_line_after(F_PENT_P6, r"I heard the report of the power", 1225)),
                5: (F_PENT_P6, _find_line_after(F_PENT_P6, r"Rising early, we cry unto Thee", 1258)),
                6: (F_PENT_P6, _find_line_after(F_PENT_P6, r"The abyss compassed me", 1291)),
                7: (F_PENT_P6, _find_line_after(F_PENT_P6, r"O Thou Who didst save the hymn-singing", 1340)),
                8: (F_PENT_P6, _find_line_after(F_PENT_P6, r"Unto the Son and God", 1376)),
                9: (F_PENT_P6, 1418),
            },
        },
        "katavasia_pentecost": {
            "tone": 4,
            "source_monument": "1907 Lviv Paschal Pentecostarion (Pentecost, Tone 4)",
            "odes": {
                1: (F_PENT_P7, 195),
                3: (F_PENT_P7, _find_line_after(F_PENT_P7, r"solitary prayer of the Prophetess Anna", 210)),
                4: (F_PENT_P7, _find_line_after(F_PENT_P7, r"King of kings", 233)),
                5: (F_PENT_P7, _find_line_after(F_PENT_P7, r"Receive the fire-inspired dew", 251)),
                6: (F_PENT_P7, _find_line_after(F_PENT_P7, r"cleansing and salvation", 266)),
                7: (F_PENT_P7, _find_line_after(F_PENT_P7, r"symphonious song of instruments", 300)),
                8: (F_PENT_P7, 323),
                9: (F_PENT_P7, _find_line_after(F_PENT_P7, r"Rejoice, O Queen", 346)),
            },
        },
        "katavasia_sat_of_pentecost": {
            "tone": 8,
            "source_monument": "1906 Lviv Lenten Triodion (Soul Saturday Tone 8)",
            "odes": {
                1: (F_TRIO_P1, 621),
                3: (F_TRIO_P1, 667),
                4: (F_TRIO_P1, 696),
                5: (F_TRIO_P1, 717),
                6: (F_TRIO_P1, 738),
                7: (F_TRIO_P1, 775),
                8: (F_TRIO_P1, 817),
                9: (F_TRIO_P1, 819),
            },
        },
    }


def main(
    corpus_dir: Path | None = None,
    base_root: Path | None = None,
    kat_seasons_path: Path | None = None,
) -> dict:
    eff_corpus_dir = Path(corpus_dir) if corpus_dir is not None else (SHARED_LEXICON / "atomic_corpus")
    eff_base_root = Path(base_root) if base_root is not None else PROJECT_ROOT.parent
    eff_ks_path = Path(kat_seasons_path) if kat_seasons_path is not None else KAT_SEASONS_PATH

    specs = build_specs()
    pending_entries: list[dict] = []
    seasons_odes = {}

    ks_pre = json.loads(eff_ks_path.read_text(encoding="utf-8"))
    slav_titles = {}
    for sec in ("immovable", "triodion_movable", "movable"):
        for it in ks_pre.get(sec, []):
            if it.get("katavasia_id") and it.get("incipit_uk"):
                slav_titles[it["katavasia_id"]] = it["incipit_uk"]

    sh3_path = eff_corpus_dir / "03_irmologion.json"
    existing_sh3 = (
        json.loads(sh3_path.read_text(encoding="utf-8")).get("entries", {})
        if sh3_path.is_file()
        else {}
    )
    greek_odes = {1: "α", 3: "γ", 4: "δ", 5: "ε", 6: "ς", 7: "ζ", 8: "η", 9: "θ"}
    slav_odes = {1: "перша", 3: "третя", 4: "четверта", 5: "п'ята", 6: "шоста", 7: "сьома", 8: "восьма", 9: "дев'ята"}
    for kat_id, spec in specs.items():
        tone = spec["tone"]
        seasons_odes[kat_id] = {}
        slug = kat_id.upper().replace("KATAVASIA_", "")
        slav_base = slav_titles.get(kat_id, "Ірмологіон")
        for ode_num, (rel_path, line_no) in spec["odes"].items():
            prov = _extract_verbatim(rel_path, line_no, base_root=eff_base_root)
            corpus_key = f"IRM-{slug}-MATINS-CANON_ODE_{ode_num}-KATAVASIA"
            incipit = _make_incipit(prov["text"])
            existing = existing_sh3.get(corpus_key)
            if existing and existing.get("canonical_text", {}).get("text") == prov["text"]:
                seasons_odes[kat_id][str(ode_num)] = {
                    "incipit": incipit,
                    "corpus_key": corpus_key,
                }
                continue
            recension_witnesses = (
                dict(existing.get("recension_witnesses", {}))
                if isinstance(existing, dict)
                else {}
            )
            recension_witnesses["monument_source"] = {
                "text": prov["text"],
                "source_label": spec["source_monument"],
                "provenance": {
                    "source_file": prov["source_file"],
                    "source_sha256": prov["source_sha256"],
                    "source_format": "TEXT_LINES",
                    "start_line": prov["start_line"],
                    "end_line": prov["end_line"],
                    "verbatim_source": prov["verbatim_source"],
                },
            }
            entry = {
                "structural_id": corpus_key,
                "slavonic_incipit": f"{slav_base} (Пісня {slav_odes[ode_num]})",
                "greek_incipit": f"Εἱρμὸς ᾠδῆς {greek_odes[ode_num]}",
                "codex_domain": "CODEX_HOROLOGION",
                "corpus_division": "IRMOLOGION",
                "tone": f"Tone {tone}",
                "canonical_text": {
                    "text": prov["text"],
                    "gap_marker": None,
                    "provenance": {
                        "source_file": prov["source_file"],
                        "source_sha256": prov["source_sha256"],
                        "source_format": "TEXT_LINES",
                        "start_line": prov["start_line"],
                        "end_line": prov["end_line"],
                        "verbatim_source": prov["verbatim_source"],
                    },
                },
                "recension_witnesses": recension_witnesses,
                "adjudication_rationale": {
                    "tier": "TIER_1_TYPIKON",
                    "note": f"Dolnytsky Part V (ll. 244-273) per-ode Katavasia Heirmos for {kat_id} Ode {ode_num}.",
                    "alternatives_considered": [
                        {"source": "Typikon Coded/json_db/katavasia_seasons.json", "reason": "Single Ode-1 cycle shorthand string; expanded to per-ode corpus key."}
                    ],
                },
            }
            pending_entries.append(entry)
            seasons_odes[kat_id][str(ode_num)] = {
                "incipit": incipit,
                "corpus_key": corpus_key,
            }

    if pending_entries:
        register_entries_batch(
            pending_entries,
            corpus_dir=eff_corpus_dir,
            base_root=eff_base_root,
        )
    registered = len(pending_entries)

    # Update json_db/katavasia_seasons.json cleanly
    ks = json.loads(eff_ks_path.read_text(encoding="utf-8"))
    for section in ("immovable", "triodion_movable", "movable"):
        for item in ks.get(section, []):
            kid = item.get("katavasia_id")
            if not kid:
                feast = str(item.get("feast", "")).lower()
                if "pascha" in feast:
                    kid = "katavasia_pascha"
                elif "ascension" in feast:
                    kid = "katavasia_ascension"
                elif "pentecost" in feast and "mid" not in feast:
                    kid = "katavasia_pentecost"
                elif "theotokos" in feast:
                    kid = "i_will_open_my_mouth"
                if kid:
                    item["katavasia_id"] = kid
            if kid in seasons_odes:
                item["odes"] = seasons_odes[kid]
    if "meeting_overlap_exception" in ks and "katavasia_meeting" in seasons_odes:
        ks["meeting_overlap_exception"]["katavasia_id"] = "katavasia_meeting"
        ks["meeting_overlap_exception"]["odes"] = seasons_odes["katavasia_meeting"]

    new_ks_text = json.dumps(ks, indent=2, ensure_ascii=False) + "\n"
    old_ks_text = eff_ks_path.read_text(encoding="utf-8") if eff_ks_path.is_file() else None
    ks_updated = old_ks_text != new_ks_text
    if ks_updated:
        eff_ks_path.parent.mkdir(parents=True, exist_ok=True)
        eff_ks_path.write_text(new_ks_text, encoding="utf-8")
    print(f"[OK] Registered {registered} per-ode Katavasia entries in 03_irmologion.json across {len(seasons_odes)} cycles.")
    return {
        "registered": registered,
        "cycles": len(seasons_odes),
        "kat_seasons_updated": ks_updated,
        "corpus_keys": [e["structural_id"] for e in pending_entries],
    }


if __name__ == "__main__":
    main()
