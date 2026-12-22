"""
Ruthenian Engine - TextDBMixin
Extracted from ruthenian_engine.py during Phase 1 modularization.
"""

from collections import OrderedDict
from collections.abc import Mapping
import copy
from datetime import date, timedelta
import json
import logging
import os
import re
import sqlite3

logger = logging.getLogger(__name__)

_LEAN_SQLITE_CONNS: dict[str, sqlite3.Connection] = {}
_LEAN_BYTE_INDEX_CACHE: dict[tuple[str, float], tuple[dict[str, tuple[int, int]], dict[str, tuple[str, int, int]]]] = {}
_LEAN_CORPUS_ENTRY_CACHE: "OrderedDict[tuple[str, str], dict]" = OrderedDict()
_MAX_LEAN_CORPUS_CACHE = 2048


def _normalize_atomic_corpus_entry(sid: str, entry: Mapping) -> dict:
    """Normalize a raw Shared_Lexicon master_liturgical_corpus entry into TextDBMixin record shape."""
    resolved_sid = str(entry.get("structural_id") or sid)
    canon = entry.get("canonical_text") or {}
    rationale = entry.get("adjudication_rationale") or {}
    text_val = canon.get("text") if canon.get("text") is not None else (canon.get("gap_marker") or "")
    return {
        "id": resolved_sid,
        "structural_id": resolved_sid,
        "content": text_val,
        "slavonic_incipit": entry.get("slavonic_incipit"),
        "greek_incipit": entry.get("greek_incipit"),
        "codex_domain": entry.get("codex_domain"),
        "corpus_division": entry.get("corpus_division"),
        "tone": entry.get("tone"),
        "gap_marker": canon.get("gap_marker"),
        "provenance": canon.get("provenance"),
        "recension_witnesses": entry.get("recension_witnesses") or entry.get("english_reception_witnesses") or {},
        "historical_source_witnesses": entry.get("historical_source_witnesses") or {},
        "podoben_id": rationale.get("podoben_id"),
        "parent_heirmos_id": rationale.get("parent_heirmos_id"),
        "canonical_slot_id": rationale.get("canonical_slot_id"),
        "attesting_codex_ids": rationale.get("attesting_codex_ids") or [],
        "slavonic_witnesses_stacked": rationale.get("slavonic_witnesses_stacked") or {},
        "source": f"Shared Atomic Corpus ({entry.get('corpus_division', 'MASTER')})",
    }


def _source_matches_recension(provenance, target_rec: str) -> bool:
    """Return True iff provenance source_file verifiably belongs to target_rec (never disguising Stamford)."""
    if isinstance(provenance, Mapping):
        sf = str(provenance.get("source_file") or provenance.get("source") or "").lower()
    else:
        sf = str(provenance or "").lower()
    if not sf:
        return False
    norm = (target_rec or "").lower()
    if norm == "royal_doors":
        return ("royal doors" in sf or "royaldoors" in sf) and "stamford" not in sf
    if norm == "lviv":
        return any(tok in sf for tok in ("lviv", "dolnytsky", "galician")) and "stamford" not in sf
    if norm in ("sheptytsky_2021", "sheptytsky", "sheptytsky_printed"):
        return "sheptytsky" in sf and "stamford" not in sf
    if norm in ("stamford_2014", "stamford"):
        return "stamford" in sf
    return False


import threading

_LEAN_SQLITE_LOCAL = threading.local()
_LEAN_CACHE_LOCK = threading.Lock()


def _get_lean_sqlite_conn(db_path: str):
    if not os.path.exists(db_path):
        return None
    conns = getattr(_LEAN_SQLITE_LOCAL, "conns", None)
    if conns is None:
        conns = {}
        _LEAN_SQLITE_LOCAL.conns = conns
    conn = conns.get(db_path)
    if conn is not None:
        return conn
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        conns[db_path] = conn
        return conn
    except sqlite3.Error as exc:
        logger.warning("Lean atomic corpus SQLite open failed for %s: %s", db_path, exc)
        return None


def _get_lean_byte_index(idx_path: str):
    if not os.path.exists(idx_path):
        return None
    try:
        mtime = os.stat(idx_path).st_mtime
        cache_key = (idx_path, mtime)
        with _LEAN_CACHE_LOCK:
            cached = _LEAN_BYTE_INDEX_CACHE.get(cache_key)
            if cached is not None:
                return cached
        with open(idx_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        dots = data.get("dots") or {}
        sid_to_loc: dict[str, tuple[int, int]] = {}
        dot_to_loc: dict[str, tuple[str, int, int]] = {}
        for dot_k, meta in dots.items():
            if isinstance(meta, list) and len(meta) >= 3:
                sid, off, length = meta[0], int(meta[1]), int(meta[2])
                loc = (off, length)
                dot_to_loc[dot_k] = (str(sid or dot_k), off, length)
                if sid:
                    sid_to_loc[sid] = loc
        with _LEAN_CACHE_LOCK:
            _LEAN_BYTE_INDEX_CACHE.clear()
            _LEAN_BYTE_INDEX_CACHE[cache_key] = (sid_to_loc, dot_to_loc)
            return _LEAN_BYTE_INDEX_CACHE[cache_key]
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        logger.warning("Lean atomic corpus byte index load failed for %s: %s", idx_path, exc)
        return None

from engine.immutable_store import EMPTY_MAPPING, freeze_top_level, get_corpus_store

from engine.genome_bridge import (
    ALL_VALID_DOT_BOOKS,
    is_process_epoch_tainted,
    is_valid_v11_dot,
    load_json_bom_safe,
    normalize_slavonic_stem,
    verify_packet_untainted,
)

LEGACY_KEY_ALIASES = {
    # Vespers
    "horologion.litany_great": "horologion.vespers.great_litany",
    "horologion.litany_fervent": "horologion.vespers.fervent_litany",
    "horologion.litany_supplication": "horologion.vespers.supplication_litany",
    "horologion.litany_small": "horologion.common.small_litany",
    "horologion.psalm_103": "horologion.vespers.psalm_103",
    "horologion.psalm_140": "horologion.vespers.psalm_140",
    "horologion.psalm_141": "horologion.vespers.psalm_141",
    "horologion.psalm_142": "horologion.matins.psalm_142",
    "horologion.psalm_129": "horologion.vespers.psalm_129",
    "horologion.psalm_116": "horologion.vespers.psalm_116",
    "horologion.o_gladsome_light_read": "horologion.vespers.phos_hilaron_read",
    "horologion.vouchsafe_o_lord": "horologion.vespers.vouchsafe_o_lord",
    "horologion.nunc_dimittis": "horologion.vespers.nunc_dimittis",
    "horologion.psalm_33": "horologion.vespers.psalm_33",
    "horologion.it_is_a_good_thing": "horologion.vespers.it_is_a_good_thing",

    # Matins
    "horologion.hexapsalmos": "horologion.matins.hexapsalmos",
    "horologion.six_psalms": "horologion.matins.six_psalms",
    "horologion.god_is_the_lord_verses": "horologion.matins.god_is_the_lord_verses",
    "horologion.polyeleos": "horologion.matins.polyeleos",
    "horologion.praises_psalms": "horologion.matins.praises_psalms",
    "horologion.doxology_great": "horologion.matins.great_doxology",
    "horologion.doxology_small_read": "horologion.matins.small_doxology_read",
    "horologion.invitatory_3x": "horologion.matins.invitatory_3x",
    "horologion.o_lord_open_lips": "horologion.matins.open_lips",
    "horologion.glory_to_god_highest": "horologion.matins.glory_to_god_highest",
    "horologion.glory_to_holy": "horologion.matins.glory_to_holy",
    "horologion.blessing_vigil": "horologion.matins.blessing_vigil",
    "horologion.vigil_bridge_blessing": "horologion.matins.vigil_bridge_blessing",

    # Compline
    "horologion.prayer_compline_spotless": "horologion.compline.prayer_spotless",
    "horologion.prayer_compline_grant_us": "horologion.compline.prayer_grant_us",
    "horologion.prayer_manasses": "horologion.compline.prayer_manasseh",
    "horologion.troparia_compline_day_passed": "horologion.compline.troparia_day_passed",
    "horologion.dismissal_great_compline_standard": "horologion.compline.dismissal_great_standard",
    "horologion.litany_final_compline": "horologion.compline.final_litany",
    "horologion.psalm_4": "horologion.compline.psalm_4",
    "horologion.psalm_6": "horologion.compline.psalm_6",
    "horologion.psalm_12": "horologion.compline.psalm_12",
    "horologion.psalm_24": "horologion.compline.psalm_24",
    "horologion.psalm_30": "horologion.compline.psalm_30",
    "horologion.psalm_90": "horologion.compline.psalm_90",

    # Hours
    "horologion.prayer_hour_1_christ_true_light": "horologion.hours.hour_1.prayer_christ_true_light",
    "horologion.prayer_the_first_hour": "horologion.hours.hour_1.ordinary_prayer",
    "horologion.verses_hour_1_order_my_steps": "horologion.hours.hour_1.verses_order_steps",
    "horologion.prayer_the_third_hour": "horologion.hours.hour_3.ordinary_prayer",
    "horologion.verses_hour_3_blessed_is_the_lord": "horologion.hours.hour_3.verses_blessed_is_lord",
    "horologion.prayer_hour_3_mardari": "horologion.hours.hour_3.prayer_mardari",
    "horologion.prayer_hour_6_god_and_lord_of_hosts": "horologion.hours.hour_6.prayer_lord_of_hosts",
    "horologion.prayer_the_sixth_hour": "horologion.hours.hour_6.ordinary_prayer",
    "horologion.verses_hour_6_compassions_quickly": "horologion.hours.hour_6.verses_compassions_quickly",
    "horologion.prayer_hour_9_master_lord": "horologion.hours.hour_9.prayer_master_lord",
    "horologion.prayer_the_ninth_hour": "horologion.hours.hour_9.ordinary_prayer",
    "horologion.verses_hour_9_forsake_not": "horologion.hours.hour_9.verses_forsake_not",
    "horologion.prayer_hours_thou_who": "horologion.hours.prayer_thou_who_at_all_times",

    # Common Ordinaries
    "horologion.creed": "horologion.common.creed",
    "horologion.axion_estin": "horologion.common.axion_estin",
    "horologion.blessed_be_name_3x": "horologion.common.blessed_be_name_3x",
    "horologion.lord_have_mercy_3x": "horologion.common.lord_have_mercy_3x",
    "horologion.lord_have_mercy_12": "horologion.common.lord_have_mercy_12",
    "horologion.lord_have_mercy_40": "horologion.common.lord_have_mercy_40",
    "horologion.remit_pardon": "horologion.common.remit_pardon",
    "horologion.blessing_common": "horologion.common.blessing",
    "horologion.our_father": "horologion.common.our_father",
    "horologion.trisagion_block": "horologion.common.trisagion_block",
}

EXTENDED_KEY_ALIASES = {
    "components.prothesis_rite": "liturgikon.prothesis_rite",
    "components.great_entrance_rite": "liturgikon.great_entrance_rite",
    "components.communion_rite": "liturgikon.communion_rite",
    "prothesis_rite": "liturgikon.prothesis_rite",
    "great_entrance_rite": "liturgikon.great_entrance_rite",
    "communion_rite": "liturgikon.communion_rite",
    "typical_psalms": "liturgikon.antiphons.typical_psalms",
    "weekday_antiphons": "liturgikon.antiphons.weekday_antiphons",
    "festal_antiphons": "liturgikon.antiphons.festal_antiphons",
    "horologion.only_begotten": "horologion.common.only_begotten",
    "only_begotten": "horologion.common.only_begotten",
    "trisagion_standard": "liturgikon.trisagion_standard",
    "horologion.trisagion": "liturgikon.trisagion_standard",
    "as_many_as_baptized": "liturgikon.as_many_as_baptized",
    "as_many_baptized": "liturgikon.as_many_as_baptized",
    "before_thy_cross": "liturgikon.before_thy_cross",
    "cherubic_hymn_standard": "liturgikon.cherubic_hymn_standard",
    "cherubic_hymn_holy_thursday": "liturgikon.cherubic_hymn_holy_thursday",
    "cherubic_hymn_holy_saturday": "liturgikon.cherubic_hymn_holy_saturday",
    "cherubic_hymn_presanctified": "liturgikon.cherubic_hymn_presanctified",
    "anaphora_chrysostom": "liturgikon.anaphora_chrysostom",
    "anaphora_basil": "liturgikon.anaphora_basil",
    "ambo_prayer": "liturgikon.ambo_prayer",
    "blessing_kingdom": "liturgikon.blessing_kingdom",
    "litanies_catechumens": "liturgikon.litanies_catechumens",
    "in_thee_rejoiceth": "liturgikon.in_thee_rejoiceth",
    "horologion.in_thee_rejoiceth": "liturgikon.in_thee_rejoiceth",
    "paschal_zadostoinyk": "liturgikon.paschal_zadostoinyk",
    "we_have_seen_true_light": "liturgikon.we_have_seen_true_light",
    "horologion.psalm_50": "horologion.matins.psalm_50",
    "horologion.magnificat": "horologion.matins.magnificat",
    "horologion.dismissal_full": "horologion.common.dismissal_full",
    "horologion.dismissal_great": "horologion.common.dismissal_great",
    "horologion.dismissal_small": "horologion.common.dismissal_small",
    "triodion.presanctified.opening": "liturgikon.blessing_kingdom",
    "triodion.let_my_prayer_arise": "liturgikon.let_my_prayer_arise",
    "triodion.now_the_powers": "liturgikon.cherubic_hymn_presanctified",
    "triodion.communion_presanctified": "liturgikon.communion.presanctified",
    "triodion.dismissal_presanctified": "liturgikon.dismissal_presanctified",
    "liturgikon.litanies_catechumens_presanctified": "liturgikon.litanies_catechumens",
    "horologion.litany_before_communion": "liturgikon.litany_before_communion",
    # 01a..01n Canonical Structure Ref-Key Aliases (23)
    "horologion.gladsome_light": "horologion.o_gladsome_light_read",
    "horologion.it_is_truly_meet": "horologion.axion_estin",
    "horologion.trisagion_our_father": "horologion.trisagion_block",
    "horologion.o_come_let_us_worship_3x": "horologion.invitatory_3x",
    "horologion.litany_have_mercy": "horologion.lord_have_mercy_12",
    "horologion.let_us_bless": "horologion.blessed_be_name_3x",
    "horologion.we_praise_bless_worship": "horologion.glory_to_holy",
    "horologion.dismissal_paschal": "pentecostarion.dismissal_paschal_full",
    "horologion.dismissal_intermediate_great_friday": "horologion.dismissal_great_friday",
    "horologion.entrance_prayer": "hor.daily_office.vespers.ordinary.entrance_prayer",
    "horologion.litiya_prayers": "horologion.litany_fervent",
    "triodion.prayer_st_ephrem_16": "triodion.prayer_st_ephrem",
    "triodion.troparion_glorious_disciples_triple": "triodion.troparion_glorious_disciples",
    "triodion.aposticha_great_friday": "pentecostarion.great_friday.vespers.stichera_aposticha",
    "triodion.praises_great_friday_6": "triodion.praises_great_friday",
    "triodion.evlogitaria_resurrection": "OCT-SUNDAY_MATINS_OBIKHOD_EVLOGI-MATINS-RESURRECTIONAL_EVLOGITARIA_AFTER_PSALM_118-ANHELSKYY_SOBOR_UDYVYSYA",
    "triodion.exapostilarion_bridegroom": "tri.ordinary.liturgy.exapostilarion_of_the_bridegroom_service.chertoh_tvoy_spase",
    "triodion.exapostilarion_bridal_chamber_3x": "tri.ordinary.liturgy.exapostilarion_of_the_bridegroom_service.chertoh_tvoy_spase",
    "triodion.alleluia_great_saturday": "pen.f_138r.great_and_holy_saturday_ma.refran_alleluia.the_paraecclesiarch_strike",
    "triodion.to_thee_belongs_glory": "horologion.glory_to_god_highest",
    "triodion.beatitudes_great_friday_9": "tri.great_canon_thursday.liturgy.beatitudes.1",
    "triodion.prokeimenon_great_saturday": "hor.daily_office.vespers.great_prokeimenon.hide_not_your_face",
    "pentecostarion.homily_chrysostom": "pen.f_210r.at_matins_384.devotional_prayer.the_catechetical_homily_of",
}

SGC04_CANONICAL_GAPS = {
    "liturgikon.water_blessing_prayers": {
        "title": "Water Blessing Prayers",
        "gap_marker": "[UNRESOLVED_CANONICAL_GAP: liturgikon.water_blessing_prayers — Prayers for the Blessing of Water (Trebnyk/Liturgikon)]",
    },
    "octoechos.anabathmoi_tone5_antiphon1": {
        "title": "Anabathmoi Tone 5 Antiphon 1",
        "gap_marker": "[UNRESOLVED_CANONICAL_GAP: octoechos.anabathmoi_tone5_antiphon1 — Octoechos Tone 5 Gradual Antiphon 1 (Great Saturday Matins)]",
    },
    "triodion.prokeimenon_passion_friday": {
        "title": "Prokeimenon Passion Friday",
        "gap_marker": "[UNRESOLVED_CANONICAL_GAP: triodion.prokeimenon_passion_friday — Prokeimenon of Great Friday Passion Matins]",
    },
    "triodion.troparion_behold_bridegroom_3x": {
        "title": "Troparion: Behold, the Bridegroom (3x)",
        "gap_marker": "[UNRESOLVED_CANONICAL_GAP: triodion.troparion_behold_bridegroom_3x — Troparion 'Behold, the Bridegroom comes at midnight' (3x)]",
    },
    "triodion.troparion_behold_bridegroom_once": {
        "title": "Troparion: Behold, the Bridegroom (1x)",
        "gap_marker": "[UNRESOLVED_CANONICAL_GAP: triodion.troparion_behold_bridegroom_once — Troparion 'Behold, the Bridegroom comes at midnight' (1x)]",
    },
    "triodion.troparion_noble_joseph": {
        "title": "Troparion: The Noble Joseph",
        "gap_marker": "[UNRESOLVED_CANONICAL_GAP: triodion.troparion_noble_joseph — Troparion 'The Noble Joseph' (Tone 2)]",
    },
    "triodion.troparion_thou_hast_redeemed": {
        "title": "Troparion: Thou Hast Redeemed Us",
        "gap_marker": "[UNRESOLVED_CANONICAL_GAP: triodion.troparion_thou_hast_redeemed — Troparion 'Thou hast redeemed us from the curse of the Law' (Great Friday)]",
    },
}

ATOMIC_CORPUS_HUB_ALIASES = {
    "horologion.common.creed": "ORD.PRIM.CREED",
    "horologion.common.axion_estin": "ORD.PRIM.MORE_HONORABLE",
    "horologion.common.our_father": "ORD.PRIM.OUR_FATHER",
    "horologion.common.lord_have_mercy_3x": "ORD.PRIM.KYRIES_THREEFOLD",
    "horologion.common.lord_have_mercy_12": "ORD.PRIM.KYRIES_TWELVEFOLD",
    "horologion.common.blessing": "ORD.PRIM.INITIAL_BLESSING",
    "horologion.common.trisagion_block": "ORD.PRIM.TRISAGION",
    "horologion.matins.blessing_vigil": "HOR.PRIM.CONSUBSTANTIAL_BLESSING",
    "horologion.matins.glory_to_holy": "HOR.PRIM.CONSUBSTANTIAL_BLESSING",
    "horologion.glory_to_holy": "HOR.PRIM.CONSUBSTANTIAL_BLESSING",
    "horologion.matins.great_doxology": "HOR.PRIM.GREAT_DOXOLOGY",
    "horologion.matins.small_doxology_read": "ORD.PRIM.SMALL_DOXOLOGY",
    "horologion.matins.hexapsalmos": "HOR.PRIM.HEXAPSALMOS",
    "horologion.matins.six_psalms": "HOR.PRIM.HEXAPSALMOS",
    "horologion.matins.praises_psalms": "HOR.PRIM.PRAISES_PSALMS",
    "horologion.matins.invitatory_3x": "HOR.COMMON.INVITATORY_3X",
    "horologion.vespers.nunc_dimittis": "HOR.VESP.NUNC_DIMITTIS",
    "horologion.vespers.phos_hilaron_read": "HOR.VESP.PHOS_HILARON",
    "horologion.vespers.vouchsafe_o_lord": "HOR.VESP.VOUCHSAFE_O_LORD",
    "horologion.vespers.psalm_33": "HOR.VESP.PSALM_33",
    "horologion.dismissal_full": "ORD.PRIM.DAILY_MAJOR_DISMISSAL",
    "horologion.dismissal_great": "ORD.PRIM.DAILY_MAJOR_DISMISSAL",
    "horologion.dismissal_small": "ORD.PRIM.MINOR_DISMISSAL",
    "horologion.common.dismissal_full": "ORD.PRIM.DAILY_MAJOR_DISMISSAL",
    "horologion.common.dismissal_great": "ORD.PRIM.DAILY_MAJOR_DISMISSAL",
    "horologion.common.dismissal_small": "ORD.PRIM.MINOR_DISMISSAL",
    "horologion.only_begotten": "LIT.PRIM.O_MONOGENES",
    "horologion.common.only_begotten": "LIT.PRIM.O_MONOGENES",
    "only_begotten": "LIT.PRIM.O_MONOGENES",
    "horologion.protection_christians": "ORD.PRIM.STEADFAST_PROTECTRESS",
    "liturgikon.ambo_prayer": "LIT.PRIM.AMBO_PRAYER",
    "liturgikon.blessing_kingdom": "LIT.PRIM.KINGDOM_BLESSING",
    "liturgikon.litanies_catechumens": "LIT.PRIM.LITANY_OF_CATECHUMENS",
    "triodion.presanctified.opening": "LIT.PRIM.KINGDOM_BLESSING",
    "liturgikon.litanies_catechumens_presanctified": "LIT.PRIM.LITANY_OF_CATECHUMENS",
    "menaion.0908.troparion": "MEN.0908.TROPARION.APOLYTIKION",
    "menaion.09_08.troparion": "MEN.0908.TROPARION.APOLYTIKION",
    "menaion.0908.liturgy.troparion": "MEN.0908.TROPARION.APOLYTIKION",
    "octoechos.dogmatikon_tone_2": "OCT.T2.SAT_VESP.LIC.DOGMATIKON",
    "tone_2.sat_vespers.dogmatikon": "OCT.T2.SAT_VESP.LIC.DOGMATIKON",
    "tone_2.sat_vespers.stichera_resurrection_1": "OCT.T2.SAT_VESP.LIC.STICHERON_1",
    "tone_3.sat_vespers.stichera_resurrection_1": "OCT.T3.SAT_VESP.LIC.STICHERON_1",
}

_JSON_FILE_CACHE = {}
_ASSETS_DIR_CACHE = {}
_ATOMIC_CORPUS_CACHE = {}
_MONUMENT_CORPUS_CACHE = {}
_WITNESS_CUBE_CACHE = {}
_BACKBONE_ALIAS_CACHE = {}
_MEDIA_INDEX_CACHE = {}
_SHARD_COLLATION_CACHE = {}

CANONICAL_BOOK_PREFIXES_13 = (
    "men", "oct", "pen", "typ", "tri", "gmen", "irm",
    "lit", "hor", "trb", "psa", "aka", "syn",
)
_CANONICAL_BOOK_PREFIXES_13_SET = frozenset(CANONICAL_BOOK_PREFIXES_13)
_ALL_VALID_DOT_BOOKS_SET = frozenset(ALL_VALID_DOT_BOOKS) | _CANONICAL_BOOK_PREFIXES_13_SET

RECENSION_DISPLAY_LABELS = {
    "royal_doors": "Royal Doors",
    "royal_doors_web": "Royal Doors",
    "stamford_2014": "Stamford 2014",
    "stamford": "Stamford 2014",
    "st_sergius": "St. Sergius",
    "sheptytsky_2021": "Sheptytsky 2021",
    "sheptytsky_printed": "Sheptytsky 2021",
    "lviv": "Lviv",
    "atomic_corpus": "Shared Atomic Corpus",
}


def humanize_key(key):
    """
    Format a database key into a human-readable title for cantor / UI displays.
    """
    if not key:
        return ""
    if isinstance(key, Mapping):
        key = key.get("title") or key.get("source") or key.get("ref_key", "")
    key = str(key).strip()

    # Extract the relevant suffix
    parts = key.split(".")
    suffix = parts[-1]
    special_map = {
        "prayer_holy_trinity_all_creating": "Prayer to the Most Holy Trinity",
        "prayer_eustratius": "Prayer of St. Eustratius",
        "prayer_mardarius": "Prayer of St. Mardarius",
        "prayer_first": "First Prayer of the Midnight Office",
        "prayer_second": "Second Prayer of the Midnight Office",
        "fathers_seventh_council": "the Holy Fathers of the Seventh Ecumenical Council",
    }
    if suffix.lower() in special_map:
        return special_map[suffix.lower()]
    return suffix.replace("_", " ").title()


class TextDBMixin:

    """Mixin providing text db methods for RuthenianEngine."""


    def _load_json(self, path_to_json):
        try:
            if os.path.isabs(path_to_json):
                abs_path = path_to_json
            else:
                abs_path = os.path.abspath(os.path.join(self.base_dir, path_to_json))
                
            if not os.path.exists(abs_path):
                 return {}
            stat = os.stat(abs_path)
            cache_key = (abs_path, stat.st_mtime)
            if cache_key not in _JSON_FILE_CACHE:
                with open(abs_path, 'r', encoding='utf-8') as f:
                    _JSON_FILE_CACHE[cache_key] = json.load(f)
            cached = _JSON_FILE_CACHE[cache_key]
            # Deep-copy small mutable logic files (< 256 KB); shallow-copy large asset dictionaries
            if stat.st_size < 262144:
                return copy.deepcopy(cached)
            return dict(cached) if isinstance(cached, Mapping) else list(cached)
        except Exception as e:
            print(f"ERROR loading JSON {path_to_json}: {e}")
            return {}


    def _load_text_db(self, filename):
        # Look in the mapped content folder
        path = os.path.join(self.json_db, self.content_folder, filename)
        if not os.path.exists(path):
             return {}
        return self._load_json(path)


    def _load_recension_book_shards(self, rec_dir, combined_db, ordinaries_db, propers_db, recension_key):
        """
        Loads modular per-book JSON shards from a recension assets directory (`rec_dir`).
        Preserves canonical load order first (so supplements overlay base files), then auto-discovers
        any additional `text_*.json` shards in the directory, classifying each shard into
        `ordinaries` (Horologion / Liturgikon) vs. `propers` (Octoechos / Menaion / Triodion / Pentecostarion).
        """
        abs_dir = os.path.abspath(os.path.join(self.base_dir, rec_dir))
        if not os.path.exists(abs_dir):
            return
        canonical_order = [
            "text_horologion.json",
            "text_horologion_supplement.json",
            "text_liturgikon.json",
            "text_menaion.json",
            "text_eothinon.json",
            "text_octoechos.json",
            "text_pentecostarion.json",
            "text_triodion.json",
            "text_lenten_triodion.json",
            "text_floral_triodion.json",
            "text_weekdays.json",
            "text_theotokia.json",
        ]
        existing_files = [
            f for f in sorted(os.listdir(abs_dir))
            if f.endswith(".json") and f != "text_general_menaion.json"
        ]
        ordered_files = [f for f in canonical_order if f in existing_files] + [
            f for f in existing_files if f not in canonical_order
        ]
        shard_registry = self.recension_book_shards.setdefault(recension_key, {})
        for fname in ordered_files:
            rel_path = f"{rec_dir}/{fname}"
            data = self._load_json(rel_path)
            if not isinstance(data, Mapping):
                continue
            combined_db.update(data)
            lower_name = fname.lower()
            is_ordinary = ("horologion" in lower_name) or ("liturgikon" in lower_name)
            domain = "ordinaries" if is_ordinary else "propers"
            if is_ordinary:
                ordinaries_db.update(data)
            else:
                propers_db.update(data)
            book_key = fname.replace("text_", "").replace(".json", "")
            shard_registry[book_key] = {
                "domain": domain,
                "file": fname,
                "count": len(data),
            }


    def _load_external_assets(self, asset_path, label="External"):
        """
        Recursively loads all JSON files in the specified directory and merges them into text_db.
        This allows external assets (Fixed or Variable recensions) to override or supplement internal ones.
        
        Args:
            asset_path: Path to the directory containing JSON assets.
            label: A label for logging purposes (e.g., "Fixed", "Variable").
        """
        print(f"Engine: Scanning {label} Recension assets at [{asset_path}]...")
        count = 0
        for root, dirs, files in os.walk(asset_path):
            for file in files:
                if file.endswith(".json"):
                    path = os.path.join(root, file)
                    try:
                        with open(path, 'r', encoding='utf-8') as f:
                            data = json.load(f)
                            # If it's a bulk file (dict of ID -> Asset), update all
                            if isinstance(data, Mapping):
                                # Check if it's a single asset (has "id" and "content") or a collection
                                if "id" in data and "content" in data:
                                    self.text_db[data["id"]] = data
                                    count += 1
                                else:
                                    # Assume collection key->value
                                    self.text_db.update(data)
                                    count += len(data)
                    except Exception as e:
                        print(f"Error loading {label} asset {file}: {e}")
        print(f"Engine: Loaded {count} {label} Recension assets.")


    def _load_versioned_texts(self, specific_path=None, target_db=None):
        """
        Load texts from asset-based directory structure OR specific file.
        Recursively scans assets/stamford/ directory if no path provided.
        """
        if target_db is None:
            target_db = self.text_db

        if specific_path:
             # Direct load mode
             data = self._load_json(specific_path)
             if isinstance(data, Mapping):
                 target_db.update(data)
             return

        assets_base = os.path.abspath(os.path.join(self.base_dir, "assets", self.content_folder))
        if not os.path.exists(assets_base):
            print(f"Warning: Assets directory not found: {assets_base}")
            return

        if assets_base in _ASSETS_DIR_CACHE:
            cached_assets = _ASSETS_DIR_CACHE[assets_base]
            target_db.update(cached_assets)
            print(f"Engine: Loaded {len(cached_assets)} assets from {assets_base}")
            return

        # Load ID map first
        id_map_path = os.path.join(assets_base, "_id_map.json")
        id_map = {}
        if os.path.exists(id_map_path):
            with open(id_map_path, 'r', encoding='utf-8') as f:
                id_map = json.load(f)
        
        # Recursively load all JSON assets
        loaded_assets = {}
        count = 0
        for root, dirs, files in os.walk(assets_base):
            for file in files:
                if file.endswith('.json') and file != '_id_map.json':
                    asset_path = os.path.join(root, file)
                    try:
                        with open(asset_path, 'r', encoding='utf-8') as f:
                            asset_data = json.load(f)
                        
                        # Get original ID from asset or from ID map
                        if isinstance(asset_data, Mapping) and '_original_id' in asset_data:
                            asset_id = asset_data['_original_id']
                        else:
                            # Fallback: use filename hash to lookup in ID map
                            file_hash = os.path.splitext(file)[0]
                            asset_id = id_map.get(file_hash, file_hash)
                        
                        loaded_assets[asset_id] = asset_data
                        count += 1
                    except Exception as e:
                        print(f"Error loading {asset_path}: {e}")
        _ASSETS_DIR_CACHE[assets_base] = loaded_assets
        target_db.update(loaded_assets)
        print(f"Engine: Loaded {count} assets from {assets_base}")


    def _load_atomic_corpus(self):
        """
        Loads the 5-Shard Unified Atomic Key-Value Liturgical Corpus
        (../Shared_Lexicon/atomic_corpus/00_core_primitives_index.json or master_liturgical_corpus.json,
        98,435 runtime-verified entries across Shards 01..05) into self.atomic_corpus_db and
        self.atomic_corpus_aliases, while keeping the 879,540-entry hub_slot_alias_index.json
        isolated in lazy _BACKBONE_ALIAS_CACHE so curated Royal Doors keys are never hijacked.

        DO-11 / Locked G3: Freezes atomic_corpus_db & atomic_corpus_aliases at top-level
        MappingProxyType via process-singleton ImmutableCorpusStore to avoid multi-second
        recursive freezing latency on 83k+ entries.
        """
        self.atomic_corpus_db = EMPTY_MAPPING
        self.atomic_corpus_aliases = EMPTY_MAPPING
        fast_index_path = os.path.abspath(
            os.path.join(self.base_dir, "..", "Shared_Lexicon", "atomic_corpus", "00_core_primitives_index.json")
        )
        master_corpus_path = os.path.abspath(
            os.path.join(self.base_dir, "..", "Shared_Lexicon", "atomic_corpus", "master_liturgical_corpus.json")
        )
        corpus_path = fast_index_path if os.path.exists(fast_index_path) else master_corpus_path
        if not os.path.exists(corpus_path):
            return
        try:
            if corpus_path == fast_index_path and os.path.exists(master_corpus_path):
                with open(fast_index_path, "r", encoding="utf-8") as _hdr_f:
                    _hdr = _hdr_f.read(512)
                if '"entry_format"' in _hdr or '"by_book_family"' in _hdr:
                    corpus_path = master_corpus_path
            stat = os.stat(corpus_path)
            cache_key = (corpus_path, stat.st_mtime)
            if cache_key in _ATOMIC_CORPUS_CACHE:
                cached_db, cached_aliases = _ATOMIC_CORPUS_CACHE[cache_key]
                self.atomic_corpus_db = freeze_top_level(cached_db)
                self.atomic_corpus_aliases = freeze_top_level(cached_aliases)
                return

            def _build_raw_atomic_corpus():
                raw_db = {}
                raw_aliases = {}
                with open(corpus_path, "r", encoding="utf-8") as f:
                    master_data = json.load(f)
                entries = master_data.get("entries", {})
                alias_counts: dict[str, int] = {}
                for sid, entry in entries.items():
                    canon = entry.get("canonical_text", {})
                    rationale = entry.get("adjudication_rationale") or {}
                    text_val = canon.get("text") if canon.get("text") is not None else (canon.get("gap_marker") or "")
                    record = {
                        "id": sid,
                        "structural_id": sid,
                        "content": text_val,
                        "slavonic_incipit": entry.get("slavonic_incipit"),
                        "greek_incipit": entry.get("greek_incipit"),
                        "codex_domain": entry.get("codex_domain"),
                        "corpus_division": entry.get("corpus_division"),
                        "tone": entry.get("tone"),
                        "gap_marker": canon.get("gap_marker"),
                        "provenance": canon.get("provenance"),
                        "recension_witnesses": entry.get("recension_witnesses") or entry.get("english_reception_witnesses") or {},
                        "podoben_id": rationale.get("podoben_id"),
                        "parent_heirmos_id": rationale.get("parent_heirmos_id"),
                        "canonical_slot_id": rationale.get("canonical_slot_id"),
                        "attesting_codex_ids": rationale.get("attesting_codex_ids") or [],
                        "slavonic_witnesses_stacked": rationale.get("slavonic_witnesses_stacked") or {},
                        "source": f"Shared Atomic Corpus ({entry.get('corpus_division', 'MASTER')})",
                    }
                    raw_db[sid] = record
                    c_slot = rationale.get("canonical_slot_id")
                    if c_slot:
                        raw_aliases.setdefault(c_slot, sid)
                    for alias in set(rationale.get("hub_key_aliases", [])):
                        alias_counts[alias] = alias_counts.get(alias, 0) + 1
                        raw_aliases[alias] = sid
                # Evict all multi-entry collided / composite group aliases and cross-service mis-mapped
                # aliases (e.g., `.vespers.` pointing to `-LITTLE_VESPERS-` / `-LITURGY-` / `-MATINS-`).
                for collided_alias, cnt in alias_counts.items():
                    if cnt > 1:
                        raw_aliases.pop(collided_alias, None)
                for a_key, a_sid in list(raw_aliases.items()):
                    if ".vespers." in a_key and "little_vespers" not in a_key and any(
                        bad_svc in a_sid for bad_svc in ("-LITTLE_VESPERS-", "-LITURGY-", "-MATINS-", "-THIRD_HOUR-", "-SIXTH_HOUR-")
                    ):
                        raw_aliases.pop(a_key, None)
                    elif ".matins." in a_key and any(
                        bad_svc in a_sid for bad_svc in ("-LITTLE_VESPERS-", "-VESPERS-", "-LITURGY-")
                    ):
                        raw_aliases.pop(a_key, None)
                for hub_key, sid in ATOMIC_CORPUS_HUB_ALIASES.items():
                    resolved_sid = sid if sid in raw_db else raw_aliases.get(sid)
                    if resolved_sid and resolved_sid in raw_db:
                        raw_aliases[hub_key] = resolved_sid
                for legacy_key, new_key in LEGACY_KEY_ALIASES.items():
                    if new_key in raw_aliases:
                        raw_aliases.setdefault(legacy_key, raw_aliases[new_key])
                for ext_key, new_key in EXTENDED_KEY_ALIASES.items():
                    if new_key in raw_aliases:
                        raw_aliases.setdefault(ext_key, raw_aliases[new_key])
                for skip_alias in (
                    "horologion.litany_great",
                    "horologion.vespers.great_litany",
                    "horologion.litany_fervent",
                    "horologion.vespers.fervent_litany",
                    "menaion.0914.troparion",
                    "menaion.09_14.troparion",
                    "menaion.0914.liturgy.troparion",
                    "menaion.0914.vespers.troparion",
                ):
                    raw_aliases.pop(skip_alias, None)
                return raw_db, raw_aliases

            frozen_db, frozen_aliases = get_corpus_store().get_or_load_atomic_corpus(
                corpus_path,
                stat.st_mtime,
                _build_raw_atomic_corpus,
            )
            self.atomic_corpus_db = frozen_db
            self.atomic_corpus_aliases = frozen_aliases
            _ATOMIC_CORPUS_CACHE[cache_key] = (frozen_db, frozen_aliases)
        except Exception as e:
            print(f"Warning: Failed to load Shared Atomic Corpus at {corpus_path}: {e}")

    def _ensure_monument_corpus_index(self) -> dict:
        """
        Lazily builds and caches the process-wide multi-index over all 41 promoted
        {monument_id}_atomic_corpus.json, 33 {monument_id}_propers_corpus.json, and
        31 {monument_id}_podoben_grid.json deliverables.
        """
        abs_base = os.path.abspath(self.base_dir)
        if abs_base in _MONUMENT_CORPUS_CACHE:
            return _MONUMENT_CORPUS_CACHE[abs_base]

        index_data = {
            "monuments": {},
            "by_corpus_id": {},
            "by_monument_id": {},
            "by_unit_class": {},
            "by_unit_subtype": {},
            "by_podoben_id": {},
            "by_lxx_ref": {},
            "by_lxx_norm": {},
            "propers_paths": {},
            "propers_cache": {},
            "podoben_paths": {},
            "podoben_cache": {},
            "podoben_models": {},
        }

        ceremonial_idx = getattr(self, "monument_ceremonial_index", None)
        if not ceremonial_idx:
            ceremonial_idx = self._load_json("json_db/02l_monument_ceremonial_index.json")
            self.monument_ceremonial_index = ceremonial_idx

        registry = (ceremonial_idx or {}).get("monument_registry", {})
        index_data["podoben_models"] = dict((ceremonial_idx or {}).get("podoben_models_index", {}))

        # Discover atomic corpus paths from registry first, plus filesystem scan fallback
        atomic_paths = {}
        for mid, meta in registry.items():
            rel_atomic = meta.get("atomic_corpus_path")
            if rel_atomic:
                full_p = os.path.join(abs_base, rel_atomic)
                if os.path.exists(full_p):
                    atomic_paths[mid] = full_p
            rel_prop = meta.get("propers_corpus_path")
            if rel_prop:
                full_prop = os.path.join(abs_base, rel_prop)
                if os.path.exists(full_prop):
                    index_data["propers_paths"][mid] = full_prop
            rel_pod = meta.get("podoben_grid_path")
            if rel_pod:
                full_pod = os.path.join(abs_base, rel_pod)
                if os.path.exists(full_pod):
                    index_data["podoben_paths"][mid] = full_pod

        if len(atomic_paths) < 41:
            for scan_sub in (
                os.path.join(abs_base, "Data", "Service Books", "Typikon", "Monuments"),
                os.path.join(abs_base, "Data", "Service Books", "Monuments"),
            ):
                if not os.path.exists(scan_sub):
                    continue
                for root_d, _, files in os.walk(scan_sub):
                    for fn in sorted(files):
                        if fn.endswith("_atomic_corpus.json"):
                            mid = fn[: -len("_atomic_corpus.json")]
                            atomic_paths.setdefault(mid, os.path.join(root_d, fn))
                        elif fn.endswith("_propers_corpus.json"):
                            mid = fn[: -len("_propers_corpus.json")]
                            index_data["propers_paths"].setdefault(mid, os.path.join(root_d, fn))
                        elif fn.endswith("_podoben_grid.json"):
                            mid = fn[: -len("_podoben_grid.json")]
                            index_data["podoben_paths"].setdefault(mid, os.path.join(root_d, fn))

        for mid, apath in sorted(atomic_paths.items()):
            try:
                with open(apath, "r", encoding="utf-8") as f:
                    cdata = json.load(f)
            except Exception as e:
                print(f"Warning: Failed to load monument atomic corpus {apath}: {e}")
                continue

            units = cdata.get("units", [])
            index_data["monuments"][mid] = {
                "monument_id": mid,
                "monument_title": cdata.get("monument_title", mid),
                "monument_type": cdata.get("monument_type", ""),
                "corpus_schema": cdata.get("corpus_schema", "3.0.0"),
                "total_atomic_units": len(units),
                "summary": cdata.get("summary", {}),
                "has_propers_corpus": mid in index_data["propers_paths"],
                "has_podoben_grid": mid in index_data["podoben_paths"],
            }
            index_data["by_monument_id"][mid] = units

            for u in units:
                cid = u.get("corpus_id")
                if not cid:
                    continue
                index_data["by_corpus_id"][cid] = u

                # Register Typikon Coded shorthand aliases: {monument_id}:Pxxxx.Uxxx and {monument_id}:Cxxx.Pxxxx.Uxxx
                parts = cid.split(".")
                if len(parts) >= 2:
                    pu_tail = ".".join(parts[-2:])
                    index_data["by_corpus_id"].setdefault(f"{mid}:{pu_tail}", u)
                if len(parts) >= 3:
                    cpu_tail = ".".join(parts[-3:])
                    index_data["by_corpus_id"].setdefault(f"{mid}:{cpu_tail}", u)

                hm = u.get("hymnographic_metadata") or {}
                prop_item_id = hm.get("propers_item_id")
                if prop_item_id:
                    index_data["by_corpus_id"].setdefault(prop_item_id, u)

                u_class = u.get("unit_class")
                if u_class:
                    index_data["by_unit_class"].setdefault(u_class, []).append(u)

                u_sub = u.get("unit_subtype")
                if u_sub:
                    index_data["by_unit_subtype"].setdefault(u_sub, []).append(u)
                raw_sub = u.get("raw_unit_subtype")
                if raw_sub and raw_sub != u_sub:
                    index_data["by_unit_subtype"].setdefault(raw_sub, []).append(u)

                pod_id = hm.get("podoben_id")
                if pod_id:
                    index_data["by_podoben_id"].setdefault(pod_id, []).append(u)

                em = u.get("euchological_and_rubrical_metadata") or {}
                lxx_ref = em.get("lxx_or_biblical_ref")
                if lxx_ref:
                    index_data["by_lxx_ref"].setdefault(lxx_ref, []).append(u)
                    norm_lxx = str(lxx_ref).strip().lower()
                    index_data["by_lxx_norm"].setdefault(norm_lxx, []).append(u)

        index_data["by_class"] = index_data["by_unit_class"]
        index_data["by_subtype"] = index_data["by_unit_subtype"]
        index_data["by_podoben"] = index_data["by_podoben_id"]
        index_data["by_lxx"] = index_data["by_lxx_ref"]

        _MONUMENT_CORPUS_CACHE[abs_base] = index_data
        return index_data

    def list_registered_monument_corpora(self) -> dict:
        """Returns the registry of all 41 ingested monument corpora and their unit counts."""
        ceremonial_idx = getattr(self, "monument_ceremonial_index", None)
        if ceremonial_idx and ceremonial_idx.get("monument_registry"):
            return dict(ceremonial_idx["monument_registry"])
        idx = self._ensure_monument_corpus_index()
        return dict(idx["monuments"])

    def get_monument_atomic_unit(self, corpus_id: str, monument_id: str = None):
        """
        Retrieves an exact atomic liturgical unit by its canonical `corpus_id`
        (e.g. `TYP.2010_LVIV_TYPIKON.C001.P0001.U001`), shorthand (`2010_lviv_typikon:P0001.U001`),
        or `propers_item_id`.
        """
        if not corpus_id:
            return None
        idx = self._ensure_monument_corpus_index()
        key = str(corpus_id).strip()
        unit = idx["by_corpus_id"].get(key)
        if unit is None and monument_id:
            unit = idx["by_corpus_id"].get(f"{monument_id}:{key}")
        if unit is not None and monument_id and unit.get("monument_id") != monument_id:
            return None
        return dict(unit) if unit is not None else None

    def query_monument_atomic_units(
        self,
        *,
        corpus_id: str = None,
        monument_id: str = None,
        unit_class: str = None,
        unit_subtype: str = None,
        podoben_id: str = None,
        lxx_or_biblical_ref: str = None,
        is_conditional: bool = None,
        actor: str = None,
        realia: str = None,
        liturgical_cycle: str = None,
        structural_slot: str = None,
        limit: int = None,
    ) -> list:
        """
        Multi-indexed rule-resolution query across all 41 registered `*_atomic_corpus.json` monuments.
        Supports filtering by:
        - `corpus_id` (exact canonical ID or shorthand)
        - `monument_id` (single string or iterable of monument_ids)
        - `unit_class` (`PROPER_HYMN`, `SACERDOTAL_PRAYER`, `LITANY_OR_DIALOGUE`,
          `FIXED_ORDINARY_OR_LECTION`, `RUBRIC_OR_STATUTE`)
        - `unit_subtype` (including `COLLISION_MARKIAN_RULE`, `NOMOCANON_CANON_OR_DEGREE`,
          `SACRAMENTAL_CAUTELA`, `PASCHAL_ODE_EKTENIA_EXCLAMATION`)
        - `podoben_id` (e.g. `POD.T3.DEVA_DNESS`)
        - `lxx_or_biblical_ref` (exact or normalized substring match, e.g. `Ps 50`)
        - `is_conditional`, `actor`, `realia`, `liturgical_cycle`, `structural_slot`
        """
        idx = self._ensure_monument_corpus_index()

        if corpus_id is not None:
            single = idx["by_corpus_id"].get(str(corpus_id).strip())
            candidates = [single] if single is not None else []
        elif podoben_id is not None:
            candidates = list(idx["by_podoben_id"].get(podoben_id, []))
        elif lxx_or_biblical_ref is not None and lxx_or_biblical_ref in idx["by_lxx_ref"]:
            candidates = list(idx["by_lxx_ref"][lxx_or_biblical_ref])
        elif unit_subtype is not None:
            candidates = list(idx["by_unit_subtype"].get(unit_subtype, []))
        elif unit_class is not None and monument_id is None:
            candidates = list(idx["by_unit_class"].get(unit_class, []))
        elif monument_id is not None:
            if isinstance(monument_id, (list, tuple, set)):
                candidates = []
                for m in monument_id:
                    candidates.extend(idx["by_monument_id"].get(m, []))
            else:
                candidates = list(idx["by_monument_id"].get(monument_id, []))
        else:
            candidates = []
            for m_units in idx["by_monument_id"].values():
                candidates.extend(m_units)

        mon_filter_set = None
        if monument_id is not None:
            if isinstance(monument_id, (list, tuple, set)):
                mon_filter_set = set(monument_id)
            else:
                mon_filter_set = {str(monument_id)}

        lxx_norm_query = (
            str(lxx_or_biblical_ref).replace(".", "").strip().lower()
            if lxx_or_biblical_ref is not None
            else None
        )
        slot_query = str(structural_slot).strip().lower() if structural_slot is not None else None
        cycle_query = str(liturgical_cycle).strip().upper() if liturgical_cycle is not None else None

        results = []
        for u in candidates:
            if mon_filter_set is not None and u.get("monument_id") not in mon_filter_set:
                continue
            if unit_class is not None and u.get("unit_class") != unit_class:
                continue
            if unit_subtype is not None and u.get("unit_subtype") != unit_subtype and u.get("raw_unit_subtype") != unit_subtype:
                continue
            hm = u.get("hymnographic_metadata") or {}
            if podoben_id is not None and hm.get("podoben_id") != podoben_id:
                continue
            em = u.get("euchological_and_rubrical_metadata") or {}
            if lxx_norm_query is not None:
                u_lxx = str(em.get("lxx_or_biblical_ref") or "").replace(".", "").strip().lower()
                if not u_lxx or (u_lxx != lxx_norm_query and lxx_norm_query not in u_lxx):
                    continue
            if is_conditional is not None and bool(em.get("is_conditional")) != bool(is_conditional):
                continue
            if actor is not None and actor not in (em.get("actors_referenced") or []):
                continue
            if realia is not None and realia not in (em.get("realia_referenced") or []):
                continue
            if cycle_query is not None:
                u_cycle = str((u.get("coordinates") or {}).get("cycle") or "").strip().upper()
                if u_cycle != cycle_query:
                    continue
            if slot_query is not None:
                u_slot = str(em.get("structural_slot") or "").strip().lower()
                if slot_query not in u_slot:
                    continue

            results.append(u)
            if limit is not None and len(results) >= limit:
                break

        return results

    def get_monument_propers_corpus(self, monument_id: str):
        """Loads and caches `{monument_id}_propers_corpus.json` for the specified monument."""
        idx = self._ensure_monument_corpus_index()
        alias_map = {
            "1902_lviv_samohlasen": "1895_lviv_octoechos",
            "1902_lviv_samohlasen_tone1": "1895_lviv_octoechos",
            "1600_ostroryk_octoechos": "1600s_prykarpattia_ms_octoechos",
            "1600_ostroryk_octoechos_tone1": "1600s_prykarpattia_ms_octoechos",
            "1630_lviv_octoechos_tone1": "1630_lviv_octoechos",
            "1639_lviv_octoechos": "1629_kyiv_octoechos",
            "1639_lviv_octoechos_tone1": "1629_kyiv_octoechos",
            "1644_lviv_octoechos": "1491_krakow_fiol_octoechos",
            "1644_lviv_octoechos_tone1": "1491_krakow_fiol_octoechos",
        }
        norm_id = alias_map.get(monument_id, monument_id)
        if norm_id in idx["propers_cache"]:
            return idx["propers_cache"][norm_id]
        p_path = idx["propers_paths"].get(norm_id)
        if not p_path or not os.path.exists(p_path):
            return None
        with open(p_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        items = data.get("items") or data.get("propers") or []
        if "propers" not in data:
            data["propers"] = items
        seen_primary_aliases: set[str] = set()
        for it in items:
            acid = it.get("atomic_corpus_id") or it.get("corpus_id")
            if acid and acid in idx["by_corpus_id"]:
                target_u = idx["by_corpus_id"][acid]
                iid = it.get("item_id")
                if iid:
                    idx["by_corpus_id"].setdefault(iid, target_u)
                    idx["by_corpus_id"].setdefault(f"{norm_id}:{iid}", target_u)
                d_alias = it.get("dot_alias")
                if d_alias:
                    if norm_id == "1895_lviv_octoechos" and d_alias not in seen_primary_aliases:
                        idx["by_corpus_id"][d_alias] = target_u
                        seen_primary_aliases.add(d_alias)
                    else:
                        idx["by_corpus_id"].setdefault(d_alias, target_u)
                    idx["by_corpus_id"].setdefault(f"{norm_id}:{d_alias}", target_u)
        idx["propers_cache"][norm_id] = data
        return data

    def get_monument_podoben_grid(self, monument_id: str):
        """Loads and caches `{monument_id}_podoben_grid.json` for the specified monument."""
        idx = self._ensure_monument_corpus_index()
        if monument_id in idx["podoben_cache"]:
            return idx["podoben_cache"][monument_id]
        p_path = idx["podoben_paths"].get(monument_id)
        if not p_path or not os.path.exists(p_path):
            return None
        with open(p_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        idx["podoben_cache"][monument_id] = data
        return data

    def resolve_podoben_model(self, podoben_id: str, monument_id: str = None) -> dict:
        """
        Resolves a canonical `podoben_id` (e.g. `POD.T3.DEVA_DNESS`) across the 31
        `*_podoben_grid.json` tables and links all matching atomic units.
        """
        idx = self._ensure_monument_corpus_index()
        model_meta = idx["podoben_models"].get(podoben_id)
        units = self.query_monument_atomic_units(podoben_id=podoben_id, monument_id=monument_id)
        return {
            "podoben_id": podoben_id,
            "model_metadata": model_meta,
            "matched_units_count": len(units),
            "total_matching_hymn_units": len(units),
            "units": units,
        }

    # --- Stage 4 Witness Coordinate Cube & Multi-Witness Read-Through ---

    def _get_shared_lexicon_dir(self) -> str:
        return os.path.abspath(os.path.join(self.base_dir, "..", "Shared_Lexicon"))

    def _ensure_backbone_alias_map(self) -> dict:
        """
        Lazily loads Shared_Lexicon/atomic_corpus/hub_slot_alias_index.json (879,540 aliases)
        into _BACKBONE_ALIAS_CACHE without polluting self.atomic_corpus_aliases (preserving
        curated Royal Doors primary recension keys).
        """
        alias_path = os.path.join(self._get_shared_lexicon_dir(), "atomic_corpus", "hub_slot_alias_index.json")
        if not os.path.exists(alias_path):
            return {}
        stat = os.stat(alias_path)
        cache_key = (alias_path, stat.st_mtime)
        if cache_key not in _BACKBONE_ALIAS_CACHE:
            with open(alias_path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            aliases = raw.get("aliases", raw) if isinstance(raw, Mapping) else {}
            _BACKBONE_ALIAS_CACHE[cache_key] = dict(aliases) if isinstance(aliases, Mapping) else {}
        return _BACKBONE_ALIAS_CACHE[cache_key]

    def _ensure_backbone_reverse_alias_map(self) -> dict:
        """
        Lazily builds and caches reverse mappings from canonical uppercase structural_id ->
        canonical 5-segment lowercase dot coordinate (`dot_5seg`) and legacy 2/3/4-segment Hub slot IDs
        (`legacy_3seg`) from `hub_slot_alias_index.json` in `_BACKBONE_ALIAS_CACHE`.
        """
        alias_path = os.path.join(self._get_shared_lexicon_dir(), "atomic_corpus", "hub_slot_alias_index.json")
        if not os.path.exists(alias_path):
            return {"dot_5seg": {}, "legacy_3seg": {}}
        stat = os.stat(alias_path)
        rev_cache_key = ("_reverse", alias_path, stat.st_mtime)
        if rev_cache_key not in _BACKBONE_ALIAS_CACHE:
            backbone_aliases = self._ensure_backbone_alias_map()
            dot_5seg: dict[str, str] = {}
            legacy_3seg: dict[str, list[str]] = {}
            for alias_key, canonical_sid in backbone_aliases.items():
                if not isinstance(alias_key, str) or not isinstance(canonical_sid, str):
                    continue
                if ":" in alias_key:
                    continue
                parts = alias_key.split(".")
                if len(parts) == 5 and parts[0] in _ALL_VALID_DOT_BOOKS_SET and alias_key == alias_key.lower():
                    dot_5seg.setdefault(canonical_sid, alias_key)
                elif len(parts) in (2, 3, 4) and alias_key == alias_key.lower():
                    legacy_3seg.setdefault(canonical_sid, []).append(alias_key)
            for sid_k, leg_list in legacy_3seg.items():
                if len(leg_list) > 1:
                    leg_list.sort(key=lambda x: (0 if len(x.split(".")) == 3 else 1, x))
            _BACKBONE_ALIAS_CACHE[rev_cache_key] = {
                "dot_5seg": dot_5seg,
                "legacy_3seg": legacy_3seg,
            }
        return _BACKBONE_ALIAS_CACHE[rev_cache_key]

    def resolve_slot_alias_bidirectional(self, slot_or_coord: str) -> dict:
        """
        Bidirectionally resolves any canonical 5-segment lowercase dot coordinate
        (`<book>.<locus>.<office>.<section>.<slot>` across all 13 books), legacy Typikon Coded
        3-segment slot ID, or canonical uppercase hyphenated `structural_id` losslessly through
        `Shared_Lexicon/atomic_corpus/hub_slot_alias_index.json`.
        """
        raw = str(slot_or_coord or "").strip()
        if not raw:
            return {
                "input": raw,
                "resolved": False,
                "canonical_structural_id": None,
                "canonical_dot_5seg": None,
                "legacy_3seg_ids": [],
                "book_prefix": None,
            }

        backbone_aliases = self._ensure_backbone_alias_map()
        rev_map = self._ensure_backbone_reverse_alias_map()
        dot_5seg_map = rev_map.get("dot_5seg") or {}
        legacy_3seg_map = rev_map.get("legacy_3seg") or {}

        canon_alias = LEGACY_KEY_ALIASES.get(raw, EXTENDED_KEY_ALIASES.get(raw, raw))
        canonical_sid = None

        for cand in (raw, raw.lower(), canon_alias, canon_alias.lower()):
            if cand in backbone_aliases:
                canonical_sid = backbone_aliases[cand]
                break

        if not canonical_sid:
            cand_up = raw.upper()
            if (
                cand_up in dot_5seg_map
                or cand_up in legacy_3seg_map
                or (hasattr(self, "atomic_corpus_db") and self.atomic_corpus_db and cand_up in self.atomic_corpus_db)
            ):
                canonical_sid = cand_up
            elif hasattr(self, "atomic_corpus_aliases") and self.atomic_corpus_aliases:
                canonical_sid = self.atomic_corpus_aliases.get(raw) or self.atomic_corpus_aliases.get(canon_alias)

        if not canonical_sid and "-" in raw:
            cand_up = raw.upper()
            if cand_up in self._ensure_backbone_valid_sids():
                canonical_sid = cand_up

        dot_5seg = dot_5seg_map.get(canonical_sid) if canonical_sid else None
        if not dot_5seg and "." in raw:
            raw_low = raw.lower()
            parts = raw_low.split(".")
            if len(parts) == 5 and parts[0] in _ALL_VALID_DOT_BOOKS_SET and raw_low in backbone_aliases:
                dot_5seg = raw_low

        legacy_3segs = list(legacy_3seg_map.get(canonical_sid, [])) if canonical_sid else []

        book_prefix = None
        if dot_5seg:
            book_prefix = dot_5seg.split(".", 1)[0]
        elif canonical_sid and "-" in canonical_sid:
            p0 = canonical_sid.split("-", 1)[0].lower()
            if p0 in _ALL_VALID_DOT_BOOKS_SET:
                book_prefix = p0

        return {
            "input": raw,
            "resolved": bool(canonical_sid),
            "canonical_structural_id": canonical_sid,
            "canonical_dot_5seg": dot_5seg,
            "legacy_3seg_ids": legacy_3segs,
            "book_prefix": book_prefix,
        }

    def normalize_dot_coordinate(self, slot_or_coord: str) -> str | None:
        """Normalizes a legacy 3-segment slot ID, 5-segment dot coordinate, or structural_id to canonical 5-segment lowercase dot format."""
        return self.resolve_slot_alias_bidirectional(slot_or_coord).get("canonical_dot_5seg")

    def resolve_canonical_structural_id(self, slot_or_coord: str) -> str | None:
        """Resolves a 5-segment dot coordinate or legacy 3-segment slot ID to its canonical uppercase structural_id."""
        return self.resolve_slot_alias_bidirectional(slot_or_coord).get("canonical_structural_id")

    def _get_monument_media_resolver(self):
        """Lazily loads Drive-offline-safe MonumentMediaIndex from Shared_Lexicon."""
        sl_dir = self._get_shared_lexicon_dir()
        if sl_dir in _MEDIA_INDEX_CACHE:
            return _MEDIA_INDEX_CACHE[sl_dir]
        media_py = os.path.join(sl_dir, "monument_media_index.py")
        media_json = os.path.join(sl_dir, "data", "monument_media_index.json")
        if not os.path.exists(media_py) or not os.path.exists(media_json):
            _MEDIA_INDEX_CACHE[sl_dir] = None
            return None
        try:
            import importlib.util
            import sys as _sys
            from pathlib import Path as _Path

            mod_name = "_shared_lexicon_monument_media_index"
            if mod_name in _sys.modules:
                mod = _sys.modules[mod_name]
            else:
                spec = importlib.util.spec_from_file_location(mod_name, media_py)
                mod = importlib.util.module_from_spec(spec)
                _sys.modules[mod_name] = mod
                spec.loader.exec_module(mod)
            inst = mod.MonumentMediaIndex(_Path(media_json))
            _MEDIA_INDEX_CACHE[sl_dir] = (inst, mod.format_media_uri_record)
            return _MEDIA_INDEX_CACHE[sl_dir]
        except (OSError, json.JSONDecodeError, ImportError, AttributeError, ValueError) as exc:
            logger.warning("Failed to load MonumentMediaIndex from %s: %s", sl_dir, exc)
            _MEDIA_INDEX_CACHE[sl_dir] = None
            return None

    def _ensure_backbone_valid_sids(self) -> set:
        """
        Lazily caches the full 249,690-slot structural_id set from
        `Shared_Lexicon/atomic_corpus/00_service_books_backbone.json` so unattested
        5-segment skeleton slots resolve cleanly in `get_slot_witness_stack()`.
        """
        bb_path = os.path.join(
            self._get_shared_lexicon_dir(), "atomic_corpus", "00_service_books_backbone.json"
        )
        if not os.path.exists(bb_path):
            return set()
        stat = os.stat(bb_path)
        cache_key = ("_backbone_sids", bb_path, stat.st_mtime)
        if cache_key not in _BACKBONE_ALIAS_CACHE:
            with open(bb_path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            slots = raw.get("slots", raw) if isinstance(raw, Mapping) else {}
            _BACKBONE_ALIAS_CACHE[cache_key] = set(slots.keys()) if isinstance(slots, Mapping) else set()
        return _BACKBONE_ALIAS_CACHE[cache_key]

    @staticmethod
    def _expand_witness_slot_candidates(query: str) -> list[str]:
        """
        Expands Octoechos, Menaion, Eothinon, Triodion, and Pentecostarion Hub keys into
        canonical 5-segment `structural_id` and `atomic_corpus_aliases` / `hub_slot_alias_index.json`
        lookup candidates exclusively for Stage 4 witness-stack inspection (zero impact on `get_text()`).
        Prioritizes canonical single-item / curated slot candidates ahead of un-numbered
        composite group keys (which collide across multiple hymns in `hub_slot_alias_index.json`),
        while retaining `query` so Hub recension witnesses (`royal_doors`, `stamford_2014`)
        continue to synthesize cleanly.
        """
        if not query:
            return []
        prioritized_cands: list[str] = []
        trailing_cands: list[str] = []
        canon = LEGACY_KEY_ALIASES.get(query, EXTENDED_KEY_ALIASES.get(query, query))

        tone1_curated_map = {
            "tone_1.sat_vespers.dogmatikon": "octoechos.tone_1.saturday_vespers.dogmatikon",
            "tone_1.sat_vespers.theotokion": "octoechos.tone_1.saturday_vespers.dogmatikon",
            "tone_1.sat_vespers.theotokion_lord_i_call": "octoechos.tone_1.saturday_vespers.dogmatikon",
            "octoechos.dogmatikon_tone_1": "octoechos.tone_1.saturday_vespers.dogmatikon",
            "tone_1.sat_vespers.stichera_resurrection_1": "octoechos.tone_1.saturday_vespers.stichera_resurrection_1",
            "tone_1.sat_vespers.aposticha_1": "octoechos.tone_1.saturday_vespers.aposticha_1",
        }
        if query in tone1_curated_map:
            prioritized_cands.append(tone1_curated_map[query])

        m_trop_tone = re.match(r"^octoechos\.troparion_tone_(\d+)$", query)
        if m_trop_tone:
            t_num = m_trop_tone.group(1)
            prioritized_cands.extend([
                f"OCT-T{t_num}-SAT_VESPERS-TROPARION-1",
                f"tone_{t_num}.sat_vespers.troparion_1",
            ])
            trailing_cands.append(f"tone_{t_num}.troparion.resurrection")

        m_tone = re.match(r"^(?:octoechos\.)?tone_(\d+)\.(?:sunday\.)?([a-z0-9_]+)\.([a-z0-9_]+)$", query)
        if m_tone:
            t_num, svc, slot = m_tone.groups()
            svc_norm = {
                "saturday_vespers": "sat_vespers",
                "sunday_matins": "sun_matins",
                "sunday_vespers": "sun_vespers",
            }.get(svc, svc)
            svc_up = svc_norm.upper()

            if svc_norm == "troparion" and slot == "resurrection":
                prioritized_cands.extend([
                    f"OCT-T{t_num}-SAT_VESPERS-TROPARION-1",
                    f"tone_{t_num}.sat_vespers.troparion_1",
                ])
                trailing_cands.append(f"tone_{t_num}.troparion.resurrection")
            elif slot in ("stichera_lord_i_call", "stichera_resurrection"):
                prioritized_cands.extend([
                    f"OCT-T{t_num}-{svc_up}-STICHERA_LORD_I_CALL-1",
                    f"tone_{t_num}.{svc_norm}.stichera_lord_i_call_1",
                    f"tone_{t_num}.{svc_norm}.stichera_resurrection_1",
                ])
                if t_num == "1" and svc_norm == "sat_vespers":
                    prioritized_cands.append("octoechos.tone_1.saturday_vespers.stichera_resurrection_1")
            elif slot in ("stichera_aposticha", "aposticha_resurrection", "aposticha"):
                prioritized_cands.extend([
                    f"OCT-T{t_num}-{svc_up}-STICHERA_APOSTICHA-1",
                    f"tone_{t_num}.{svc_norm}.stichera_aposticha_1",
                    f"tone_{t_num}.{svc_norm}.aposticha_1",
                ])
                if t_num == "1" and svc_norm == "sat_vespers":
                    prioritized_cands.append("octoechos.tone_1.saturday_vespers.aposticha_1")
            elif slot in ("troparia", "troparion", "troparion_resurrection"):
                prioritized_cands.extend([
                    f"OCT-T{t_num}-{svc_up}-TROPARION-1",
                    f"tone_{t_num}.{svc_norm}.troparion_1",
                    f"tone_{t_num}.{svc_norm}.troparion",
                ])
                if svc_norm == "sat_vespers":
                    trailing_cands.append(f"tone_{t_num}.troparion.resurrection")
            elif slot in ("sessionals", "sessional_resurrection_1", "sessional"):
                prioritized_cands.extend([
                    f"OCT-T{t_num}-{svc_up}-SESSIONALS-1",
                    f"tone_{t_num}.{svc_norm}.sessionals_1",
                    f"tone_{t_num}.{svc_norm}.sessional_1",
                ])
            elif slot == "stichera_praises":
                prioritized_cands.extend([
                    f"OCT-T{t_num}-{svc_up}-STICHERA_PRAISES-1",
                    f"tone_{t_num}.{svc_norm}.stichera_praises_1",
                ])
            elif slot == "canon":
                prioritized_cands.extend([
                    f"OCT-T{t_num}-{svc_up}-CANON_ODE_1-C1_IRMOS",
                    f"OCT-T{t_num}-{svc_up}-CANON_ODE_1-C1_1",
                    f"OCT-T{t_num}-{svc_up}-CANON-1",
                ])

            slot_alts = [slot]
            m_res_num = re.match(r"^stichera_resurrection_v?(\d+)$", slot)
            if m_res_num:
                slot_alts.append(f"stichera_lord_i_call_{m_res_num.group(1)}")
            elif slot in ("dogmatikon", "theotokion", "theotokion_lord_i_call"):
                slot_alts.extend([
                    "stichera_lord_i_call_glory_both_now",
                    "dogmatikon",
                    "theotokion_lord_i_call",
                    "stichera_lord_i_call_both_now",
                ])
            elif slot == "doxastichon_lord_i_call":
                slot_alts.extend(["stichera_lord_i_call_glory", "stichera_lord_i_call_glory_both_now"])
            elif slot == "doxastichon_aposticha":
                slot_alts.extend(["stichera_aposticha_glory", "aposticha_glory"])
            elif slot == "theotokion_aposticha":
                slot_alts.extend(["stichera_aposticha_glory_both_now", "stichera_aposticha_both_now", "aposticha_both_now"])
            elif slot == "doxastichon_praises":
                slot_alts.extend(["stichera_praises_glory", "praises_glory"])
            elif slot == "theotokion_praises":
                slot_alts.extend(["stichera_praises_both_now", "stichera_praises_glory_both_now", "praises_both_now"])

            for s_alt in slot_alts:
                trailing_cands.append(f"tone_{t_num}.{svc_norm}.{s_alt}")

        # Menaion 3-part / 4-part keys (menaion.0908.* and menaion.09_08.*)
        m_men = re.match(r"^menaion\.(\d{2})_?(\d{2})\.(.+)$", query)
        if m_men:
            mm, dd, rest = m_men.groups()
            mmdd = f"{mm}{dd}"
            mm_dd = f"{mm}_{dd}"
            trailing_cands.extend([f"menaion.{mmdd}.{rest}", f"menaion.{mm_dd}.{rest}"])
            if rest in ("vespers.stichera_lord_i_call", "vespers.stichera_vespers", "stichera_vespers", "stichera_lord_i_call"):
                prioritized_cands.append(f"MEN-{mmdd}-VESPERS-STICHERA_LORD_I_CALL-1")
                trailing_cands.append(f"menaion.{mmdd}.vespers.stichera_lord_i_call")
            elif rest in ("vespers.doxastichon_lord_i_call", "vespers.doxastikon", "vespers.stichera_lord_i_call_glory"):
                prioritized_cands.extend([
                    f"MEN-{mmdd}-VESPERS-STICHERA_LORD_I_CALL-GLORY",
                    f"MEN-{mmdd}-VESPERS-DOXASTICHON_LORD_I_CALL-GLORY",
                    f"MEN-{mmdd}-VESPERS-STICHERA_LORD_I_CALL-GLORY_BOTH_NOW",
                ])
                trailing_cands.append(f"menaion.{mmdd}.vespers.doxastichon_lord_i_call")
            elif rest in ("vespers.theotokion_lord_i_call", "vespers.stichera_lord_i_call_both_now"):
                prioritized_cands.extend([
                    f"MEN-{mmdd}-VESPERS-STICHERA_LORD_I_CALL-BOTH_NOW",
                    f"MEN-{mmdd}-VESPERS-STICHERA_LORD_I_CALL-GLORY_BOTH_NOW",
                ])
            elif rest in ("vespers.aposticha", "vespers.stichera_aposticha", "aposticha"):
                prioritized_cands.extend([
                    f"MEN-{mmdd}-VESPERS-STICHERA_APOSTICHA-1",
                    f"MEN-{mmdd}-VESPERS-APOSTICHA-1",
                ])
                trailing_cands.extend([f"menaion.{mmdd}.vespers.aposticha", f"menaion.{mmdd}.vespers.stichera_aposticha"])
            elif rest in ("vespers.doxastichon_aposticha", "vespers.aposticha_glory", "vespers.stichera_aposticha_glory"):
                prioritized_cands.extend([
                    f"MEN-{mmdd}-VESPERS-STICHERA_APOSTICHA-GLORY",
                    f"MEN-{mmdd}-VESPERS-DOXASTICHON_APOSTICHA-GLORY",
                    f"MEN-{mmdd}-VESPERS-STICHERA_APOSTICHA-GLORY_BOTH_NOW",
                ])
            elif rest in ("vespers.theotokion_aposticha", "vespers.aposticha_both_now", "vespers.stichera_aposticha_both_now"):
                prioritized_cands.extend([
                    f"MEN-{mmdd}-VESPERS-STICHERA_APOSTICHA-BOTH_NOW",
                    f"MEN-{mmdd}-VESPERS-STICHERA_APOSTICHA-GLORY_BOTH_NOW",
                ])
            elif rest in ("vespers.litiya", "vespers.stichera_litiya", "litiya"):
                prioritized_cands.extend([
                    f"MEN-{mmdd}-VESPERS-LITIYA-1",
                    f"MEN-{mmdd}-VESPERS-STICHERA_LITIYA-1",
                    f"MEN-{mmdd}-LITTLE_VESPERS-LITIYA-1",
                ])
                trailing_cands.extend([f"menaion.{mmdd}.vespers.litiya", f"menaion.{mmdd}.vespers.stichera_litiya"])
            elif rest in ("troparion", "vespers.troparion", "liturgy.troparion", "matins.troparion"):
                prioritized_cands.extend([
                    f"MEN-{mmdd}-TROPARION-CURATED-APOLYTIKION",
                    f"MEN-{mmdd}-VESPERS-TROPARION-1",
                    f"MEN-{mmdd}-GENERAL-TROPARION-1",
                    f"MEN-{mmdd}-LITURGY-TROPARION-1",
                ])
                trailing_cands.append(f"menaion.{mmdd}.troparion")
            elif rest in ("kontakion", "liturgy.kontakion", "matins.kontakion"):
                prioritized_cands.extend([
                    f"MEN-{mmdd}-GENERAL-KONTAKION-1",
                    f"MEN-{mmdd}-MATINS-KONTAKION-1",
                    f"MEN-{mmdd}-LITURGY-KONTAKION-1",
                ])
                trailing_cands.append(f"menaion.{mmdd}.kontakion")
            elif rest in ("matins.sessional", "matins.sessionals", "sessional"):
                prioritized_cands.append(f"MEN-{mmdd}-MATINS-SESSIONALS-1")
            elif rest in ("matins.exapostilarion", "exapostilarion"):
                prioritized_cands.append(f"MEN-{mmdd}-MATINS-EXAPOSTILARION-1")
            elif rest in ("matins.stichera_praises", "stichera_praises"):
                prioritized_cands.append(f"MEN-{mmdd}-MATINS-STICHERA_PRAISES-1")
            elif rest == "matins.doxastichon_praises":
                prioritized_cands.extend([
                    f"MEN-{mmdd}-MATINS-STICHERA_PRAISES-GLORY",
                    f"MEN-{mmdd}-MATINS-DOXASTICHON_PRAISES-GLORY",
                ])
            elif rest in ("matins.canon", "canon"):
                prioritized_cands.extend([
                    f"MEN-{mmdd}-MATINS-CANON_ODE_1-C1_IRMOS",
                    f"MEN-{mmdd}-MATINS-CANON_ODE_1-IRMOS",
                    f"MEN-{mmdd}-MATINS-CANON_ODE_1-C1_1",
                ])

        # Reverse expansion for canonical 5-segment Menaion structural_ids (MEN-{mm}{dd}-*)
        # back to underscore-free Hub recension keys in royal_doors_db / stamford_db.
        m_men_sid = re.match(
            r"^MEN-(\d{2})(\d{2})-([A-Z0-9_]+)-([A-Z0-9_]+)(?:-([A-Z0-9_]+))?$",
            query,
        )
        if m_men_sid:
            mm, dd, seg3, seg4, _seg5 = m_men_sid.groups()
            mmdd = f"{mm}{dd}"
            if seg3 == "TROPARION" or seg4 == "TROPARION":
                trailing_cands.extend([
                    f"menaion.{mmdd}.troparion",
                    f"menaion.{mmdd}.vespers.troparion",
                    f"menaion.{mm}_{dd}.troparion",
                ])
            elif seg3 == "KONTAKION" or seg4 == "KONTAKION":
                trailing_cands.extend([
                    f"menaion.{mmdd}.kontakion",
                    f"menaion.{mm}_{dd}.kontakion",
                ])

        # Eothinon keys (eothinon.1.stichera, eothinon_1_stichera, horologion.eothinon_01, etc.)
        m_eoth = re.match(
            r"^(?:horologion\.)?eothinon[._](\d+)(?:[._]([a-z0-9_]+))?$",
            query,
        )
        if m_eoth:
            e_num = int(m_eoth.group(1))
            e_slot = m_eoth.group(2) or "gospel"
            if 1 <= e_num <= 11:
                if e_slot in ("gospel", "pericope"):
                    prioritized_cands.append(f"HOR-EOTHINON_{e_num:02d}-MATINS-GOSPEL-PERICOPE")
                    trailing_cands.append(f"eothinon.{e_num}.gospel")
                elif e_slot in ("stichera", "doxastikon", "hymn", "sticheron"):
                    prioritized_cands.append(f"HOR-EOTHINON_{e_num:02d}-MATINS-STICHERA_PRAISES-DOXASTIKON")
                    trailing_cands.append(f"eothinon.{e_num}.stichera")
                elif e_slot == "exapostilarion":
                    prioritized_cands.append(f"HOR-EOTHINON_{e_num:02d}-MATINS-EXAPOSTILARION-1")
                    trailing_cands.append(f"eothinon.{e_num}.exapostilarion")

        # Triodion & Pentecostarion keys (triodion.<day>.<rest>, pentecostarion.<day>.<rest>)
        m_tp = re.match(r"^(triodion|pentecostarion)\.([a-z0-9_]+)\.(.+)$", query)
        if m_tp:
            tp_book, tp_day, tp_rest = m_tp.groups()
            tp_pref = "TRI" if tp_book == "triodion" else "PEN"
            day_up = tp_day.upper()
            if tp_rest in ("vespers.stichera_lord_i_call", "sat_vespers.stichera_vespers", "vespers.stichera_vespers"):
                prioritized_cands.extend([
                    f"{tp_pref}-{day_up}-VESPERS-STICHERA_LORD_I_CALL-1",
                    f"{tp_pref}-{day_up}-COMPLINE-STICHERA_LORD_I_CALL-1",
                ])
                trailing_cands.append(f"{tp_book}.{tp_day}.vespers.stichera_lord_i_call")
            elif tp_rest in ("vespers.stichera_aposticha", "vespers.aposticha", "sat_vespers.aposticha"):
                prioritized_cands.extend([
                    f"{tp_pref}-{day_up}-VESPERS-STICHERA_APOSTICHA-1",
                    f"{tp_pref}-{day_up}-COMPLINE-STICHERA_APOSTICHA-1",
                ])
                trailing_cands.extend([
                    f"{tp_book}.{tp_day}.vespers.stichera_aposticha",
                    f"{tp_book}.{tp_day}.vespers.aposticha",
                ])
            elif tp_rest in ("vespers.doxastichon_lord_i_call", "vespers.doxastikon"):
                prioritized_cands.extend([
                    f"{tp_pref}-{day_up}-VESPERS-STICHERA_LORD_I_CALL-GLORY",
                    f"{tp_pref}-{day_up}-VESPERS-DOXASTICHON_LORD_I_CALL-GLORY",
                    f"{tp_pref}-{day_up}-VESPERS-STICHERA_LORD_I_CALL-GLORY_BOTH_NOW",
                ])
            elif tp_rest == "vespers.doxastichon_aposticha":
                prioritized_cands.extend([
                    f"{tp_pref}-{day_up}-VESPERS-STICHERA_APOSTICHA-GLORY",
                    f"{tp_pref}-{day_up}-VESPERS-DOXASTICHON_APOSTICHA-GLORY",
                    f"{tp_pref}-{day_up}-VESPERS-STICHERA_APOSTICHA-GLORY_BOTH_NOW",
                ])
            elif tp_rest in ("troparion", "vespers.troparion"):
                prioritized_cands.extend([
                    f"{tp_pref}-{day_up}-VESPERS-TROPARION-1",
                    f"{tp_pref}-{day_up}-GENERAL-TROPARION-1",
                ])
            elif tp_rest in ("kontakion", "matins.kontakion"):
                prioritized_cands.extend([
                    f"{tp_pref}-{day_up}-GENERAL-KONTAKION-1",
                    f"{tp_pref}-{day_up}-MATINS-KONTAKION-1",
                ])
            elif tp_rest in ("matins.sessional", "matins.sessionals", "sun_matins.sessional"):
                prioritized_cands.extend([
                    f"{tp_pref}-{day_up}-MATINS-SESSIONALS-1",
                    f"{tp_pref}-{day_up}-MATINS-SESSIONAL-1",
                ])
            elif tp_rest in ("matins.exapostilarion", "sun_matins.exapostilarion"):
                prioritized_cands.append(f"{tp_pref}-{day_up}-MATINS-EXAPOSTILARION-1")
            elif tp_rest in ("matins.stichera_praises", "sun_matins.stichera_praises"):
                prioritized_cands.append(f"{tp_pref}-{day_up}-MATINS-STICHERA_PRAISES-1")
            elif tp_rest in ("matins.canon", "sun_matins.canon"):
                prioritized_cands.extend([
                    f"{tp_pref}-{day_up}-MATINS-CANON_ODE_1-C1_IRMOS",
                    f"{tp_pref}-{day_up}-MATINS-CANON_ODE_1-C1_1",
                    f"{tp_pref}-{day_up}-MATINS-CANON-1",
                ])

        cands: list[str] = []
        for cand_k in prioritized_cands + [query, canon] + trailing_cands:
            if cand_k and cand_k not in cands:
                cands.append(cand_k)
        return cands

    def _get_witness_cube_with_indexes(self) -> tuple[dict, dict]:
        """
        Internal loader returning `(cube_data, runtime_indexes)` without mutating `cube_data`
        with private `_runtime_indexes` keys.
        """
        cube_path = os.path.join(
            self._get_shared_lexicon_dir(), "atomic_corpus", "06_witness_coordinate_cube_index.json"
        )
        if not os.path.exists(cube_path):
            return {}, {}
        stat = os.stat(cube_path)
        cache_key = (cube_path, stat.st_mtime)
        if cache_key not in _WITNESS_CUBE_CACHE:
            with open(cube_path, "r", encoding="utf-8") as f:
                cube_data = json.load(f)
            units = cube_data.get("stage1a_units") or []
            if not units and isinstance(cube_data.get("rolling_shards"), (list, tuple)):
                cube_dir = os.path.dirname(cube_path)
                hydrated_units: list = []
                for shard_meta in cube_data["rolling_shards"]:
                    if isinstance(shard_meta, Mapping) and shard_meta.get("file"):
                        sp = os.path.join(cube_dir, str(shard_meta["file"]))
                        if os.path.isfile(sp):
                            with open(sp, "r", encoding="utf-8") as sf:
                                sdata = json.load(sf)
                            hydrated_units.extend(sdata.get("stage1a_units") or [])
                units = hydrated_units
                cube_data["stage1a_units"] = units
            slot_to_indices: dict = {}
            pod_to_indices: dict = {}
            irm_to_indices: dict = {}
            uid_to_index: dict = {}
            cuid_to_indices: dict = {}
            presanctified_cherubic_indices: list = []

            for idx_u, u in enumerate(units):
                if is_process_epoch_tainted(u.get("epoch")):
                    continue
                uid = u.get("uid")
                if uid:
                    uid_to_index[uid] = idx_u
                cuid = u.get("cuid")
                if cuid:
                    cuid_to_indices.setdefault(cuid, []).append(idx_u)
                for s in u.get("slots") or []:
                    slot_to_indices.setdefault(s, []).append(idx_u)
                pod_val = u.get("pod")
                if pod_val:
                    pod_to_indices.setdefault(pod_val, []).append(idx_u)
                irm_val = u.get("irm")
                if irm_val:
                    irm_to_indices.setdefault(irm_val, []).append(idx_u)
                dip_low = str(u.get("dip") or "").lower()
                if (
                    ("нын" in dip_low or "нин" in dip_low)
                    and ("сил" in dip_low or "сыл" in dip_low)
                    and "небес" in dip_low
                ):
                    presanctified_cherubic_indices.append(idx_u)

            l3b_sqlite_path = os.path.join(
                self._get_shared_lexicon_dir(), "atomic_corpus", "witness_coordinate_cube.sqlite"
            )
            if os.path.isfile(l3b_sqlite_path):
                import sqlite3

                con = sqlite3.connect(f"file:{l3b_sqlite_path}?mode=ro", uri=True)
                try:
                    for m_key, m_val in con.execute("SELECT key, value_json FROM cube_metadata").fetchall():
                        if m_key not in cube_data or cube_data.get(m_key) in (None, {}, []):
                            try:
                                cube_data[m_key] = json.loads(m_val)
                            except (json.JSONDecodeError, TypeError) as exc:
                                logger.warning("Malformed cube_metadata JSON for key %r: %s", m_key, exc)
                finally:
                    con.close()

            pod_models_ci = {str(k).upper(): k for k in (cube_data.get("podoben_models") or {})}
            pod_aliases_ci = {str(k).lower(): v for k, v in (cube_data.get("podoben_alias_map") or {}).items()}
            heirmoi_ci = {str(k).upper(): k for k in (cube_data.get("sunday_heirmoi") or {})}

            runtime_indexes = {
                "slot_to_indices": slot_to_indices,
                "pod_to_indices": pod_to_indices,
                "irm_to_indices": irm_to_indices,
                "uid_to_index": uid_to_index,
                "cuid_to_indices": cuid_to_indices,
                "presanctified_cherubic_indices": presanctified_cherubic_indices,
                "pod_models_ci": pod_models_ci,
                "pod_aliases_ci": pod_aliases_ci,
                "heirmoi_ci": heirmoi_ci,
                "l3b_sqlite_path": l3b_sqlite_path if os.path.exists(l3b_sqlite_path) else None,
            }
            _WITNESS_CUBE_CACHE[cache_key] = (cube_data, runtime_indexes)
        return _WITNESS_CUBE_CACHE[cache_key]

    def query_witness_cube_incipit(self, query_text: str, limit: int = 25) -> list[dict]:
        """
        BR-03 L3b SQLite / Shared_Lexicon/query_witness_cube.py fallback for incipit token
        lookup after `by_incipit_word` eviction from L3a `06_witness_coordinate_cube_index.json`.
        """
        import sqlite3

        tokens = [t for t in re.split(r"\s+", str(query_text or "").strip().lower()) if t]
        if not tokens:
            return []
        cube, rt = self._get_witness_cube_with_indexes()
        units_all = cube.get("stage1a_units") or []
        l3b_path = rt.get("l3b_sqlite_path") or os.path.join(
            self._get_shared_lexicon_dir(), "atomic_corpus", "witness_coordinate_cube.sqlite"
        )
        if not os.path.exists(l3b_path):
            return []
        matched_indices: list[int] = []
        con = sqlite3.connect(f"file:{l3b_path}?mode=ro", uri=True)
        try:
            cur = con.cursor()
            placeholders = ",".join("?" for _ in tokens)
            rows = cur.execute(
                f"SELECT unit_idx FROM incipit_word_index WHERE token IN ({placeholders}) "
                f"GROUP BY unit_idx ORDER BY COUNT(DISTINCT token) DESC, unit_idx ASC LIMIT ?",
                (*tokens, int(limit)),
            ).fetchall()
            matched_indices = [int(r[0]) for r in rows]
        finally:
            con.close()
        results: list[dict] = []
        for idx_u in matched_indices:
            if 0 <= idx_u < len(units_all):
                results.append(copy.deepcopy(units_all[idx_u]))
        return results

    def get_witness_cube_index(self) -> dict:
        """
        Process-cached Stage 4 read-through over
        `Shared_Lexicon/atomic_corpus/06_witness_coordinate_cube_index.json`
        (23,102 Stage-1A notated chant units across 25 active / 38 registered codices,
        72 duplicate leaf scans flagged, 7 Stage-1C symbolic runs, 23 Score Fact KB records).
        Returns a clean public copy free of private `_runtime_indexes` keys and isolated
        from caller-side mutations on top-level summary/metadata dictionaries.
        """
        cube_data, _ = self._get_witness_cube_with_indexes()
        if not cube_data:
            return {}
        out = dict(cube_data)
        out.pop("_runtime_indexes", None)
        for mutable_meta_key in ("summary", "monuments", "stage1c_symbolic_witnesses", "score_fact_kb_pointers"):
            if mutable_meta_key in out:
                out[mutable_meta_key] = copy.deepcopy(out[mutable_meta_key])
        return out

    def _load_shard_entry_collation(self, corpus_division: str, structural_id: str) -> dict:
        """Lazily reads `adjudication_rationale` (including `witness_collation_matrix`) from Shard 01..05
        or via O(1) byte-slice into `master_liturgical_corpus.json` when `storage_mode == 'INDEX_TO_MASTER'`."""
        shard_map = {
            "ORDINARIUM_PRIMITIVES": "01_ordinarium_primitives.json",
            "STICHERARION": "02_sticherarion.json",
            "IRMOLOGION": "03_irmologion.json",
            "KANONNIK": "04_kanonnik.json",
            "STATUTES_AND_LEXICA": "05_typikon_and_statutes.json",
        }
        shard_file = shard_map.get(corpus_division or "")
        if not shard_file:
            return {}
        sl_corpus_dir = os.path.join(self._get_shared_lexicon_dir(), "atomic_corpus")
        shard_path = os.path.join(sl_corpus_dir, shard_file)
        if not os.path.exists(shard_path):
            return {}
        stat = os.stat(shard_path)
        cache_key = (shard_path, stat.st_mtime)
        if cache_key not in _SHARD_COLLATION_CACHE:
            with open(shard_path, "r", encoding="utf-8") as f:
                sdata = json.load(f)
            _SHARD_COLLATION_CACHE[cache_key] = (
                sdata.get("storage_mode"),
                sdata.get("master_file") or "master_liturgical_corpus.json",
                sdata.get("entries", {}),
            )
        storage_mode, master_file, entries = _SHARD_COLLATION_CACHE[cache_key]
        ent = entries.get(structural_id) or {}
        if ent and "adjudication_rationale" in ent:
            return copy.deepcopy(ent.get("adjudication_rationale") or {})
        if storage_mode == "INDEX_TO_MASTER" and "master_offset" in ent and "master_length" in ent:
            master_path = os.path.join(sl_corpus_dir, master_file)
            if os.path.exists(master_path):
                try:
                    with open(master_path, "rb") as mf:
                        mf.seek(int(ent["master_offset"]))
                        raw_slice = mf.read(int(ent["master_length"])).decode("utf-8")
                    full_ent = json.loads(raw_slice)
                    return copy.deepcopy(full_ent.get("adjudication_rationale") or {})
                except (OSError, json.JSONDecodeError, ValueError, KeyError, UnicodeDecodeError) as exc:
                    logger.warning("Failed to load shard collation slice from %s: %s", master_path, exc)
                    return {}
        return {}

    def get_slot_witness_stack(
        self,
        key_or_sid: str,
        *,
        include_duplicate_scans: bool = False,
        include_shard_collation: bool = False,
        strict_corpus_mode: bool | None = None,
        active_recension: str | None = None,
    ) -> dict:
        """
        Resolves multi-stratum textual, paleographical Stage-1A, symbolic Stage-1C, and
        Score Fact KB witnesses for any Hub key, 5-segment `structural_id`, `POD.*` model ID
        (or `automela.*` / `podoben_alias_map` key), `HEIRMOS.*` ID, or Stage-1A `chant_unit_id`:
        - Collapses the 72 `"dup": true` duplicate leaf scans by default (`include_duplicate_scans=False`).
        - Maps `liturgikon.cherubic_hymn_presanctified` / `LIT-CHERUBIC_HYMN_PRESANCTIFIED-GENERAL-GENERAL-1`
          to its notated Stage-1A `IRM_*` witnesses even though the skeleton slot is unattested in Shard 01.
        - Resolves portable `LITURGICAL_LIBRARY_ROOT/...` scan/PDF paths Drive-offline safely via
          `Shared_Lexicon/monument_media_index.py` (emitting `file_uri` iff `verified_on_disk == True`).
        - Optionally loads full Shard 01..05 `witness_collation_matrix` / `witness_stack[]` when
          `include_shard_collation=True`.
        """
        query = str(key_or_sid or "").strip()
        cube, rt = self._get_witness_cube_with_indexes()
        units_all = cube.get("stage1a_units") or []

        canon_q = LEGACY_KEY_ALIASES.get(query, EXTENDED_KEY_ALIASES.get(query, query))
        expanded_cands = self._expand_witness_slot_candidates(query)
        presanctified_keys = {
            "liturgikon.cherubic_hymn_presanctified",
            "cherubic_hymn_presanctified",
            "triodion.now_the_powers",
            "PROP.TRIOD.CHERUBIC_PRESANCTIFIED",
            "LIT-CHERUBIC_HYMN_PRESANCTIFIED-GENERAL-GENERAL-1",
        }
        is_presanctified_cherubic = (query in presanctified_keys) or (canon_q in presanctified_keys)

        # 1. Resolve canonical 5-segment structural_id (consulting Witness Cube + Hub aliases + Backbone 00)
        resolved_sid = None
        valid_bb_sids = None
        cube_by_coord = cube.get("by_coordinate") or {}

        if hasattr(self, "atomic_corpus_db") and self.atomic_corpus_db:
            for cand_q in expanded_cands:
                if cand_q in self.atomic_corpus_db:
                    resolved_sid = cand_q
                    break
                if cand_q in ATOMIC_CORPUS_HUB_ALIASES:
                    cand_a = ATOMIC_CORPUS_HUB_ALIASES[cand_q]
                    resolved_sid = cand_a if cand_a in self.atomic_corpus_db else self.atomic_corpus_aliases.get(cand_a)
                    if resolved_sid:
                        break
                if hasattr(self, "atomic_corpus_aliases") and cand_q in self.atomic_corpus_aliases:
                    resolved_sid = self.atomic_corpus_aliases[cand_q]
                    break
                if "-" in cand_q and re.match(r"^[A-Z0-9_]+(?:-[A-Z0-9_]+){3,}$", cand_q):
                    if valid_bb_sids is None:
                        valid_bb_sids = self._ensure_backbone_valid_sids()
                    if cand_q in valid_bb_sids:
                        resolved_sid = cand_q
                        break

        backbone_aliases = self._ensure_backbone_alias_map()
        backbone_sid = None
        for cand_q in expanded_cands:
            if cand_q in backbone_aliases:
                cand_bb = backbone_aliases[cand_q]
                if not (
                    ".vespers." in cand_q
                    and "little_vespers" not in cand_q
                    and any(b in cand_bb for b in ("-LITTLE_VESPERS-", "-LITURGY-", "-MATINS-"))
                ):
                    backbone_sid = cand_bb
                    break
            if "-" in cand_q and re.match(r"^[A-Za-z0-9_]+(?:-[A-Za-z0-9_]+){3,}$", cand_q):
                if valid_bb_sids is None:
                    valid_bb_sids = self._ensure_backbone_valid_sids()
                cand_up = cand_q.upper()
                if cand_up in valid_bb_sids:
                    backbone_sid = cand_up
                    break
        if not resolved_sid and backbone_sid:
            resolved_sid = backbone_sid
        if not resolved_sid:
            for cand_q in expanded_cands:
                if cand_q in cube_by_coord:
                    resolved_sid = cand_q
                    break
        if is_presanctified_cherubic and not resolved_sid:
            resolved_sid = "LIT-CHERUBIC_HYMN_PRESANCTIFIED-GENERAL-GENERAL-1"

        # Recognize direct 5-segment unattested skeleton structural_ids from 00_service_books_backbone.json
        if not resolved_sid and query and "-" in query and re.match(r"^[A-Za-z0-9_]+(?:-[A-Za-z0-9_]+){3,}$", query):
            q_up = query.upper()
            if q_up in (self.atomic_corpus_db or {}):
                resolved_sid = q_up
            else:
                if valid_bb_sids is None:
                    valid_bb_sids = self._ensure_backbone_valid_sids()
                if q_up in valid_bb_sids:
                    resolved_sid = q_up
                elif q_up.split("-", 1)[0] in {
                    "HOR", "LIT", "OCT", "MEN", "GMEN", "TRI", "PEN", "IRM", "TRB", "PARALIT", "TYP", "SYN", "PEDAG"
                }:
                    resolved_sid = q_up

        entry_rec = (
            self.atomic_corpus_db.get(resolved_sid)
            if (resolved_sid and hasattr(self, "atomic_corpus_db") and self.atomic_corpus_db)
            else None
        )

        # 2. Resolve canonical podoben_id & parent_heirmos_id (case-insensitively and across automela.* aliases)
        pod_alias_map = cube.get("podoben_alias_map") or {}
        pod_aliases_ci = rt.get("pod_aliases_ci") or {}
        pod_models_ci = rt.get("pod_models_ci") or {}
        heirmoi_ci = rt.get("heirmoi_ci") or {}

        direct_pod_alias_hit = pod_alias_map.get(query) or (pod_aliases_ci.get(query.lower()) if query else None)
        direct_pod_model_hit = pod_models_ci.get(query.upper()) if query else None
        is_direct_podoben_query = bool(
            direct_pod_alias_hit or direct_pod_model_hit or (query and query.upper().startswith("POD."))
        )
        podoben_id = (
            direct_pod_alias_hit
            or direct_pod_model_hit
            or (entry_rec.get("podoben_id") if entry_rec else None)
        )

        direct_heirmos_hit = heirmoi_ci.get(query.upper()) if query else None
        heirmos_id = (
            direct_heirmos_hit
            or (entry_rec.get("parent_heirmos_id") if entry_rec else None)
        )
        if not heirmos_id and resolved_sid:
            m_irm = re.match(r"^IRM-T(\d+)-SUN_MATINS-ODE(\d+)-IRMOS$", resolved_sid)
            if m_irm:
                heirmos_id = f"HEIRMOS.T{m_irm.group(1)}.ODE{m_irm.group(2)}"

        # 3. Collect Stage-1A unit indices across slot, backbone slot, chant_unit_id, uid, heirmos, podoben, or Presanctified
        matched_indices: list[int] = []
        seen_idx: set[int] = set()

        def _add_indices(idx_list):
            for ix in idx_list or []:
                if ix not in seen_idx and 0 <= ix < len(units_all):
                    seen_idx.add(ix)
                    matched_indices.append(ix)

        slot_idx_map = rt.get("slot_to_indices") or {}
        for slot_cand in set(expanded_cands) | {resolved_sid, backbone_sid}:
            if slot_cand and slot_cand in slot_idx_map:
                _add_indices(slot_idx_map[slot_cand])

        by_cuid = cube.get("by_chant_unit_id") or rt.get("cuid_to_indices") or {}
        if query in by_cuid:
            _add_indices(by_cuid[query])
        uid_map = rt.get("uid_to_index") or {}
        if query in uid_map:
            _add_indices([uid_map[query]])

        if is_presanctified_cherubic:
            _add_indices(rt.get("presanctified_cherubic_indices") or [])

        if heirmos_id:
            _add_indices((rt.get("irm_to_indices") or {}).get(heirmos_id, []))
        if podoben_id and is_direct_podoben_query:
            _add_indices((rt.get("pod_to_indices") or {}).get(podoben_id, []))

        # Also bridge curated slots <-> their non-CURATED Saturday Vespers / Sunday Matins backbone counterparts
        curated_backbone_pairs = {
            "OCT-T1-SAT_VESPERS-CURATED-DOGMATIKON": "OCT-T1-SAT_VESPERS-STICHERA_LORD_I_CALL-DOGMATIKON",
            "OCT-T1-SAT_VESPERS-STICHERA_LORD_I_CALL-DOGMATIKON": "OCT-T1-SAT_VESPERS-CURATED-DOGMATIKON",
            "OCT-T1-SAT_VESPERS-CURATED-STICHERA_1": "OCT-T1-SAT_VESPERS-STICHERA_LORD_I_CALL-1",
            "OCT-T1-SAT_VESPERS-STICHERA_LORD_I_CALL-1": "OCT-T1-SAT_VESPERS-CURATED-STICHERA_1",
            "OCT-T1-SAT_VESPERS-CURATED-APOSTICHA_1": "OCT-T1-SAT_VESPERS-STICHERA_APOSTICHA-1",
            "OCT-T1-SAT_VESPERS-STICHERA_APOSTICHA-1": "OCT-T1-SAT_VESPERS-CURATED-APOSTICHA_1",
            "OCT-T1-SAT_VESPERS-TROPARION-1": "OCT-T1-SUN_MATINS-TROPARION-1",
            "OCT-T1-SUN_MATINS-TROPARION-1": "OCT-T1-SAT_VESPERS-TROPARION-1",
            "OCT-T2-SAT_VESP-CURATED_LIC-DOGMATIKON": "OCT-T2-SAT_VESPERS-STICHERA_LORD_I_CALL-GLORY_BOTH_NOW",
            "OCT-T2-SAT_VESP-CURATED_LIC-STICHERON_1": "OCT-T2-SAT_VESPERS-STICHERA_LORD_I_CALL-1",
            "OCT-T2-SAT_VESPERS-STICHERA_LORD_I_CALL-1": "OCT-T2-SAT_VESP-CURATED_LIC-STICHERON_1",
            "OCT-T3-SAT_VESP-CURATED_LIC-STICHERON_1": "OCT-T3-SAT_VESPERS-STICHERA_LORD_I_CALL-1",
            "OCT-T3-SAT_VESPERS-STICHERA_LORD_I_CALL-1": "OCT-T3-SAT_VESP-CURATED_LIC-STICHERON_1",
        }
        if resolved_sid in curated_backbone_pairs and not matched_indices:
            _add_indices(slot_idx_map.get(curated_backbone_pairs[resolved_sid], []))
        if resolved_sid == "OCT-T1-SAT_VESPERS-CURATED-DOGMATIKON" and not matched_indices:
            _add_indices(slot_idx_map.get("OCT-T1-SAT_VESPERS-DOGMATIKON-1", []))

        # If entry_rec has attesting irm_* witnesses in recension_witnesses and matched_indices is still empty,
        # pull shard collation witness_stack UIDs lazily so curated Shard 01..04 slots expose their collated Stage-1A scans
        shard_rationale = None
        if entry_rec and (include_shard_collation or (not matched_indices and any(k.startswith("irm_") for k in (entry_rec.get("recension_witnesses") or {})))):
            shard_rationale = self._load_shard_entry_collation(entry_rec.get("corpus_division"), resolved_sid)
            wcm = (shard_rationale or {}).get("witness_collation_matrix") or {}
            for _cid, cinfo in (wcm.get("notated_codices") or {}).items():
                if isinstance(cinfo, Mapping):
                    for ws_item in cinfo.get("witness_stack") or []:
                        if isinstance(ws_item, Mapping):
                            ws_cuid = ws_item.get("chant_unit_id")
                            if ws_cuid and ws_cuid in by_cuid:
                                _add_indices(by_cuid[ws_cuid])

        media_bundle = self._get_monument_media_resolver()
        media_idx = media_bundle[0] if media_bundle else None
        fmt_uri_fn = media_bundle[1] if media_bundle else None
        chant_codices_meta = (cube.get("monuments") or {}).get("chant_codices") or {}

        duplicate_scans_collapsed = 0
        stage1a_witnesses: list[dict] = []
        for ix in matched_indices:
            u = units_all[ix]
            if is_process_epoch_tainted(u.get("epoch")):
                continue
            if u.get("dup") and not include_duplicate_scans:
                duplicate_scans_collapsed += 1
                continue
            slug = u.get("slug") or ""
            scan_rel = u.get("scan") or ""
            codex_meta = chant_codices_meta.get(slug) or {}
            portable_dir = codex_meta.get("portable_dir")
            portable_scan = f"{portable_dir}/{scan_rel}" if (portable_dir and scan_rel) else None

            media_info = None
            if media_idx is not None and slug:
                leaf_name = os.path.basename(scan_rel) if scan_rel else ""
                resolved_leaf = media_idx.resolve_stage1a_leaf(slug, leaf_name) if leaf_name else None
                if resolved_leaf:
                    portable_scan = resolved_leaf.get("portable_scan_path") or portable_scan
                    media_info = resolved_leaf.get("scan_uri_info")
                elif portable_scan and fmt_uri_fn is not None:
                    media_info = fmt_uri_fn(portable_scan, media_idx.lib_root)

            if media_info is None:
                media_info = {
                    "portable_path": portable_scan,
                    "file_uri": None,
                    "verified_on_disk": False,
                    "drive_status": "UNAVAILABLE",
                }

            stage1a_witnesses.append({
                "unit_uid": u.get("uid"),
                "chant_unit_id": u.get("cuid"),
                "storage_slug": slug,
                "codex_id": codex_meta.get("codex_id"),
                "folio": u.get("fol"),
                "pdf_page": u.get("ppg"),
                "tone": u.get("tone"),
                "genre": u.get("gen"),
                "diplomatic_slavonic": u.get("dip"),
                "scan_geometry": u.get("geom"),
                "google_model_epoch_id": u.get("epoch"),
                "is_duplicate_scan": bool(u.get("dup")),
                "duplicate_of": u.get("dup_of"),
                "portable_scan_path": portable_scan,
                "media_uri_info": media_info,
            })

        # 4. Match Stage-1C certified symbolic witnesses (7 runs)
        certified_runs = (cube.get("stage1c_symbolic_witnesses") or {}).get("certified_runs") or []
        stage1c_matches: list[dict] = []
        sid_upper = (resolved_sid or query).upper()
        for run in certified_runs:
            wid = str(run.get("witness_id") or "")
            matched_s1c = False
            if wid.upper() == query.upper() or wid.upper() == sid_upper:
                matched_s1c = True
            elif wid == "IRM.T1.ODE1_TVOYA_POBEDITELNAYA" and (
                heirmos_id == "HEIRMOS.T1.ODE1" or sid_upper in ("IRM-T1-SUN_MATINS-ODE1-IRMOS", "OCT-T1-SUN_MATINS-CANON_ODE_1-C1_IRMOS")
            ):
                matched_s1c = True
            elif wid == "IRM.T1.CANON_HEIRMOI_FULL" and (
                (heirmos_id and heirmos_id.startswith("HEIRMOS.T1.")) or sid_upper.startswith("IRM-T1-SUN_MATINS-ODE")
            ):
                matched_s1c = True
            elif wid == "ORD.VIGIL.PSALM103_AND_GREAT_LITANY" and sid_upper in (
                "HOR-DAILY_OFFICE-VESPERS-ORDINARY-PSALM_103",
                "HOR-DAILY_OFFICE-VESPERS-ORDINARY-GREAT_LITANY",
            ):
                matched_s1c = True
            elif wid == "OCT.T1.DOGMATIKON_VSEMIRNUYU_SLAVU" and sid_upper in (
                "OCT-T1-SAT_VESPERS-CURATED-DOGMATIKON",
                "OCT-T1-SAT_VESPERS-STICHERA_LORD_I_CALL-DOGMATIKON",
            ):
                matched_s1c = True
            elif wid == "OCT.T1.PSALM140_SAMOHLASEN_FORMULA" and sid_upper in (
                "HOR-DAILY_OFFICE-VESPERS-ORDINARY-PSALM_140",
                "OCT-T1-SAT_VESPERS-CURATED-STICHERA_1",
                "OCT-T1-SAT_VESPERS-STICHERA_LORD_I_CALL-1",
            ):
                matched_s1c = True
            elif wid == "PODOBEN.T5.PREPODOBNE_OTCHE" and podoben_id == "POD.T5.PREPODOBNE_OTCHE":
                matched_s1c = True
            elif wid == "MEN.FEB02.GREAT_VESPERS_BOOKLET" and (
                sid_upper.startswith("MEN-0202-") or canon_q.startswith(("menaion.02_02.", "menaion.0202."))
            ):
                matched_s1c = True
            if matched_s1c:
                stage1c_matches.append(copy.deepcopy(run))

        # 5. Match Score Fact KB pointers (22 podoben pointers / 23 total records)
        sfkb_map = cube.get("score_fact_kb_pointers") or {}
        sfkb_matches: list[dict] = []
        if podoben_id and podoben_id in sfkb_map:
            sfkb_matches.append(copy.deepcopy(sfkb_map[podoben_id]))
        else:
            for sf_entry in sfkb_map.values():
                if query in (sf_entry.get("score_fact_kb_ids") or []) or query == sf_entry.get("score_fact_kb_id"):
                    sfkb_matches.append(copy.deepcopy(sf_entry))

        recension_witnesses = copy.deepcopy(
            entry_rec.get("recension_witnesses")
            or entry_rec.get("english_reception_witnesses")
            or {}
        ) if entry_rec else {}
        slavonic_stacked = copy.deepcopy(entry_rec.get("slavonic_witnesses_stacked") or {}) if entry_rec else {}

        # Supplement curated Hub recension witnesses (Royal Doors & Stamford 2014) when present on disk,
        # respecting strict_corpus_mode so cross-recension witnesses are omitted when strict isolation is active.
        strict_active = (
            bool(strict_corpus_mode)
            if strict_corpus_mode is not None
            else bool(getattr(self, "strict_corpus_mode", False))
        )
        active_ver = active_recension or getattr(self, "version_id", "royal_doors")
        rec_lookup_keys = (
            ["liturgikon.cherubic_hymn_presanctified"]
            if is_presanctified_cherubic
            else [k for k in expanded_cands if k]
        )
        rd_map = getattr(self, "royal_doors_db", {}) or {}
        st_map = getattr(self, "stamford_db", {}) or {}
        if "royal_doors" not in recension_witnesses and (not strict_active or active_ver == "royal_doors"):
            for rk in rec_lookup_keys:
                rd_val = rd_map.get(rk)
                if isinstance(rd_val, Mapping) and rd_val.get("content") and not self._is_stub_record(rd_val):
                    recension_witnesses["royal_doors"] = {"text": rd_val["content"], "source": "Royal Doors"}
                    break
        if "stamford_2014" not in recension_witnesses and "stamford_or_1988_source" not in recension_witnesses and (
            not strict_active or active_ver in ("stamford_2014", "stamford")
        ):
            for rk in rec_lookup_keys:
                st_val = st_map.get(rk)
                if isinstance(st_val, Mapping) and st_val.get("content") and not self._is_stub_record(st_val):
                    recension_witnesses["stamford_2014"] = {"text": st_val["content"], "source": "Stamford 2014"}
                    break

        result = {
            "query": query,
            "resolved_structural_id": resolved_sid,
            "podoben_id": podoben_id,
            "parent_heirmos_id": heirmos_id,
            "podoben_model": copy.deepcopy((cube.get("podoben_models") or {}).get(podoben_id)) if podoben_id else None,
            "winner_free_collation": True,
            "witness_display_tiebreak_order": list(recension_witnesses.keys()),
            "recension_witnesses": recension_witnesses,
            "slavonic_witnesses_stacked": slavonic_stacked,
            "stage1a_notated_witnesses": stage1a_witnesses,
            "stage1a_count": len(stage1a_witnesses),
            "duplicate_scans_collapsed": duplicate_scans_collapsed,
            "stage1c_symbolic_witnesses": stage1c_matches,
            "score_fact_kb_pointers": sfkb_matches,
        }
        if include_shard_collation:
            if shard_rationale is None and entry_rec and resolved_sid:
                shard_rationale = self._load_shard_entry_collation(entry_rec.get("corpus_division"), resolved_sid)
            result["shard_collation_rationale"] = shard_rationale or {}
            wcm_out = (shard_rationale or {}).get("witness_collation_matrix") or {}
            flat_ws = []
            for codex_k, codex_v in (wcm_out.get("notated_codices") or {}).items():
                if isinstance(codex_v, Mapping):
                    for ws_it in codex_v.get("witness_stack") or []:
                        if isinstance(ws_it, Mapping):
                            item_copy = dict(ws_it)
                            item_copy.setdefault("codex_key", codex_k)
                            flat_ws.append(item_copy)
            result["witness_stack"] = flat_ws
        return result

    @staticmethod
    def _is_stub_record(val) -> bool:
        """Returns True if a text database entry contains an unhydrated '[STUB]' placeholder or '[GAP' marker."""
        if not val:
            return False
        if isinstance(val, Mapping):
            raw = val.get("content", val.get("text", ""))
            if isinstance(raw, Mapping):
                raw = raw.get("text", raw.get("en", ""))
            raw_str = str(raw)
        else:
            raw_str = str(val)
        return bool(re.search(r'(\[STUB\]|\bSTUB:|\[GAP_|\[UNPOPULATED)', raw_str, re.IGNORECASE))

    @staticmethod
    def _is_unpopulated_gap(val) -> bool:
        """Returns True only if a record is empty or an unpopulated '[GAP_...]' marker without text."""
        if not val:
            return True
        if isinstance(val, Mapping):
            raw = val.get("content", val.get("text", ""))
            if isinstance(raw, Mapping):
                raw = raw.get("text", raw.get("en", ""))
            raw_str = str(raw).strip()
        else:
            raw_str = str(val).strip()
        if not raw_str:
            return True
        return bool(re.search(r'(\[GAP_|\[UNPOPULATED)', raw_str, re.IGNORECASE))

    @staticmethod
    def _normalize_ugcc_text(text: str) -> str:
        """
        Normalizes raw text at the engine/output boundary to UGCC Royal Doors standards
        without mutating diplomatic witness JSON files on disk:
        - Strips '[STUB]' and 'STUB:' markers
        - Replaces 'prokimenon'/'prokimena' -> 'Prokeimenon'/'Prokeimena' (case-preserving)
        - Replaces 'anabathmoi' -> 'Gradual' (case-preserving)
        """
        if not text or not isinstance(text, str):
            return text
        text = re.sub(r'\[STUB\]\s*', '', text, flags=re.IGNORECASE)
        text = re.sub(r'\bSTUB:\s*', '', text, flags=re.IGNORECASE)

        def _repl_prok(m):
            word = m.group(0)
            suffix = "a" if word.lower().endswith("a") else "on"
            if word.isupper():
                return f"PROKEIMEN{suffix.upper()}"
            if word[0].isupper():
                return f"Prokeimen{suffix}"
            return f"prokeimen{suffix}"

        text = re.sub(r'\bprokimen(?:on|a)\b', _repl_prok, text, flags=re.IGNORECASE)

        def _repl_anab(m):
            word = m.group(0)
            if word.isupper():
                return "GRADUAL"
            if word[0].isupper():
                return "Gradual"
            return "gradual"

        text = re.sub(r'\banabathmoi\b', _repl_anab, text, flags=re.IGNORECASE)
        return text.strip() if text.startswith(" ") else text

    def apply_profile_terminology_glossary(self, text: str, profile_id: str | None = None) -> str:
        """
        Q9 profile-projection-time terminology glossary application.
        Applies `ugcc_royal_doors_modern_en` (or profile-configured glossary) strictly
        at projection time without mutating Stage-1A historical sources on disk.
        """
        if not text or not isinstance(text, str):
            return text
        out = self._normalize_ugcc_text(text)
        profiles_cfg = getattr(self, "modern_english_profiles", {}) or {}
        glossaries = profiles_cfg.get("terminology_glossaries") or {}
        parish_prof = getattr(self, "parish_profile", {}) or {}
        glossary_id = parish_prof.get("terminology_glossary")
        if not glossary_id and profile_id:
            prof_entry = (profiles_cfg.get("profiles") or {}).get(profile_id) or {}
            glossary_id = prof_entry.get("terminology_glossary")
        glossary = glossaries.get(glossary_id or "ugcc_royal_doors_modern_en") or {}
        replacements = glossary.get("replacements") or {}
        for src_term, dst_term in replacements.items():
            if src_term and dst_term and src_term in out:
                out = re.sub(rf"\b{re.escape(src_term)}\b", dst_term, out)
        return out

    def _classify_key_domain(self, text_id: str) -> str:
        """
        Classifies a liturgical key into 'ordinaries' (Horologion / Liturgikon / Ordinarium)
        vs. 'propers' (Octoechos / Menaion / Triodion / Pentecostarion / General Menaion),
        consulting the loaded per-book domain shard dictionaries first.
        """
        if not text_id:
            return "propers"
        raw_tid = str(text_id).strip()
        tid = raw_tid
        if tid in LEGACY_KEY_ALIASES:
            tid = LEGACY_KEY_ALIASES[tid]
        if tid in EXTENDED_KEY_ALIASES:
            tid = EXTENDED_KEY_ALIASES[tid]

        ord_dbs = (
            getattr(self, "royal_doors_ordinaries_db", None),
            getattr(self, "stamford_ordinaries_db", None),
            getattr(self, "st_sergius_ordinaries_db", None),
            getattr(self, "sheptytsky_ordinaries_db", None),
        )
        prop_dbs = (
            getattr(self, "royal_doors_propers_db", None),
            getattr(self, "stamford_propers_db", None),
            getattr(self, "st_sergius_propers_db", None),
            getattr(self, "sheptytsky_propers_db", None),
        )
        in_ord = any(isinstance(d, Mapping) and (tid in d or raw_tid in d) for d in ord_dbs if d)
        in_prop = any(isinstance(d, Mapping) and (tid in d or raw_tid in d) for d in prop_dbs if d)
        if in_ord:
            return "ordinaries"
        if in_prop:
            return "propers"

        if tid.startswith(("horologion.", "liturgikon.", "ORD.", "HOR.", "LIT.", "components.", "hor.", "lit.", "trb.", "psa.", "typ.")):
            return "ordinaries"
        return "propers"

    def _query_atomic_corpus_lean_slot(self, text_id: str, canon_id: str):
        """
        Lazy O(1) lean-mode witness read-through combining read-only SQLite `hub_slot_aliases`
        (`witness_coordinate_cube.sqlite`) + `master_dot_byte_index.json` `f.seek()` into
        `master_liturgical_corpus.json` (<15 MB RAM, graceful no-op if absent).
        """
        base_dir = getattr(self, "base_dir", "")
        if not base_dir:
            return None
        sl_dir = os.path.abspath(os.path.join(base_dir, "..", "Shared_Lexicon", "atomic_corpus"))
        db_path = os.path.join(sl_dir, "witness_coordinate_cube.sqlite")
        idx_path = os.path.join(sl_dir, "master_dot_byte_index.json")
        corpus_path = os.path.join(sl_dir, "master_liturgical_corpus.json")
        if not (os.path.exists(idx_path) and os.path.exists(corpus_path)):
            return None

        idx_pair = _get_lean_byte_index(idx_path)
        if not idx_pair:
            return None
        sid_to_loc, dot_to_loc = idx_pair

        tid_str = str(text_id or "").strip()
        cand_keys = [k for k in (tid_str, canon_id, tid_str.lower()) if k]
        sid = None
        loc = None

        # 1. Direct SID or dot-key match in byte index
        for ck in cand_keys:
            if ck in sid_to_loc:
                sid = ck
                loc = sid_to_loc[ck]
                break
            if ck in dot_to_loc:
                dot_sid, dot_off, dot_len = dot_to_loc[ck]
                sid = dot_sid
                loc = (dot_off, dot_len)
                break

        # 2. O(1) SQLite hub_slot_aliases lookup
        if not loc:
            conn = _get_lean_sqlite_conn(db_path)
            if conn is not None:
                try:
                    cur = conn.cursor()
                    for ck in cand_keys:
                        row = cur.execute(
                            "SELECT canonical_slot_id FROM hub_slot_aliases WHERE alias_key = ? LIMIT 1",
                            (ck,),
                        ).fetchone()
                        if row and row[0]:
                            cand_sid = str(row[0])
                            if (
                                ".vespers." in ck
                                and "little_vespers" not in ck
                                and any(b in cand_sid for b in ("-LITTLE_VESPERS-", "-LITURGY-", "-MATINS-"))
                            ):
                                continue
                            if ".matins." in ck and any(
                                b in cand_sid for b in ("-LITTLE_VESPERS-", "-VESPERS-", "-LITURGY-")
                            ):
                                continue
                            if cand_sid in sid_to_loc:
                                sid = cand_sid
                                loc = sid_to_loc[cand_sid]
                                break
                except sqlite3.Error as exc:
                    logger.warning("Lean atomic corpus SQLite query failed for %s: %s", tid_str, exc)

        if not (sid and loc):
            return None

        cache_key = (corpus_path, sid)
        with _LEAN_CACHE_LOCK:
            cached = _LEAN_CORPUS_ENTRY_CACHE.get(cache_key)
            if cached is not None:
                _LEAN_CORPUS_ENTRY_CACHE.move_to_end(cache_key)
                return cached

        off, length = loc
        try:
            with open(corpus_path, "rb") as fh:
                fh.seek(off)
                raw_bytes = fh.read(length)
            raw_entry = json.loads(raw_bytes.decode("utf-8"))
            if not isinstance(raw_entry, Mapping):
                return None
            record = _normalize_atomic_corpus_entry(sid, raw_entry)
            with _LEAN_CACHE_LOCK:
                _LEAN_CORPUS_ENTRY_CACHE[cache_key] = record
                if len(_LEAN_CORPUS_ENTRY_CACHE) > _MAX_LEAN_CORPUS_CACHE:
                    _LEAN_CORPUS_ENTRY_CACHE.popitem(last=False)
            return record
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            logger.warning("Lean atomic corpus byte seek failed for %s (%s): %s", sid, corpus_path, exc)
            return None

    def _resolve_from_atomic_corpus(self, text_id: str, target_rec: str, strict_mode: bool = False):
        """
        Resolves a differentiated recension witness from the 5-Shard Shared Atomic Corpus
        (`self.atomic_corpus_db` or lazy O(1) lean-mode SQLite + byte-offset read-through)
        if present and non-stubbed for `target_rec`, or from the 41-Monument Universal
        Atomic Corpus when `text_id` is a monument `corpus_id`.

        Enforces strict recension-witness / provenance verification so Stamford canonical
        text is NEVER disguised as `royal_doors`, `lviv`, or `sheptytsky_2021`.
        """
        tid_str = str(text_id or "").strip()
        if (
            ":P" in tid_str
            or ":C" in tid_str
            or (
                tid_str.startswith(("TYP.", "TRE.", "ANT.", "SYN.", "LEX.", "HOR.", "OCT.", "LIT.", "TRI.", "PEN."))
                and (".C" in tid_str or ".T" in tid_str or ".P" in tid_str)
            )
        ):
            mon_unit = self.get_monument_atomic_unit(tid_str)
            if mon_unit:
                cid = mon_unit.get("corpus_id", tid_str)
                eng_txt = mon_unit.get("english_text") or ""
                return {
                    "id": text_id,
                    "structural_id": cid,
                    "corpus_id": cid,
                    "monument_id": mon_unit.get("monument_id"),
                    "unit_class": mon_unit.get("unit_class"),
                    "unit_subtype": mon_unit.get("unit_subtype"),
                    "content": eng_txt,
                    "slavonic_incipit": mon_unit.get("slavonic_incipit"),
                    "slavonic_text": mon_unit.get("slavonic_text"),
                    "coordinates": mon_unit.get("coordinates"),
                    "hymnographic_metadata": mon_unit.get("hymnographic_metadata"),
                    "euchological_and_rubrical_metadata": mon_unit.get("euchological_and_rubrical_metadata"),
                    "provenance": mon_unit.get("provenance"),
                    "source": f"Monument Atomic Corpus ({mon_unit.get('monument_id')})",
                    "recension_resolved": mon_unit.get("monument_id") or "atomic_corpus",
                    "slot_provenance": "HISTORICAL_WITNESS",
                }
        canon_id = LEGACY_KEY_ALIASES.get(text_id, EXTENDED_KEY_ALIASES.get(text_id, text_id))
        sid = None
        is_direct_sid = False
        entry_rec = None
        if hasattr(self, "atomic_corpus_db") and self.atomic_corpus_db:
            if text_id in self.atomic_corpus_db:
                sid = text_id
                is_direct_sid = True
            elif canon_id in self.atomic_corpus_db:
                sid = canon_id
                is_direct_sid = True
            elif hasattr(self, "atomic_corpus_aliases"):
                sid = self.atomic_corpus_aliases.get(text_id) or self.atomic_corpus_aliases.get(canon_id)
            if not sid:
                backbone_aliases = self._ensure_backbone_alias_map()
                for cand_k in (text_id, tid_str.lower(), canon_id):
                    cand_bb = backbone_aliases.get(cand_k)
                    if cand_bb and not (
                        ".vespers." in cand_k
                        and "little_vespers" not in cand_k
                        and any(b in cand_bb for b in ("-LITTLE_VESPERS-", "-LITURGY-", "-MATINS-"))
                    ):
                        sid = cand_bb
                        break
            if sid:
                entry_rec = self.atomic_corpus_db.get(sid)
        if not entry_rec:
            entry_rec = self._query_atomic_corpus_lean_slot(text_id, canon_id)
            if entry_rec:
                sid = entry_rec.get("structural_id") or tid_str
                is_direct_sid = (tid_str == sid) or (canon_id == sid)
        if not entry_rec:
            return None

        witnesses = entry_rec.get("recension_witnesses") or {}
        hist_witnesses = entry_rec.get("historical_source_witnesses") or {}
        provenance = entry_rec.get("provenance")
        norm_rec = (target_rec or "royal_doors").lower()
        is_explicit_hub_alias = (text_id in ATOMIC_CORPUS_HUB_ALIASES) or (canon_id in ATOMIC_CORPUS_HUB_ALIASES)

        # Direct atomic_corpus lookup or explicit gap_marker
        if norm_rec == "atomic_corpus" or entry_rec.get("gap_marker"):
            raw_text = entry_rec.get("content")
            if raw_text and (entry_rec.get("gap_marker") or not self._is_stub_record(raw_text)):
                out = copy.deepcopy(entry_rec)
                out["id"] = text_id
                out["content"] = raw_text
                out["recension_resolved"] = "atomic_corpus" if norm_rec == "atomic_corpus" else norm_rec
                out["slot_provenance"] = "TYPED_CORPUS_GAP" if entry_rec.get("gap_marker") else "NATIVE_RECENSION"
                return out
            return None

        if norm_rec == "royal_doors":
            w_obj = witnesses.get("royal_doors")
            if isinstance(w_obj, Mapping) and w_obj.get("text") and not self._is_stub_record(w_obj.get("text")):
                out = copy.deepcopy(entry_rec)
                out["id"] = text_id
                out["content"] = w_obj["text"]
                w_src = w_obj.get("source") or "Royal Doors"
                out["source"] = w_src if "Shared Atomic Corpus" in w_src else f"{w_src} (Shared Atomic Corpus)"
                out["recension_resolved"] = "royal_doors"
                out["slot_provenance"] = "NATIVE_RECENSION"
                out["is_fallback"] = False
                return out
            if _source_matches_recension(provenance, "royal_doors"):
                raw_text = entry_rec.get("content")
                if raw_text and not self._is_stub_record(raw_text):
                    out = copy.deepcopy(entry_rec)
                    out["id"] = text_id
                    out["content"] = raw_text
                    out["recension_resolved"] = "royal_doors"
                    out["slot_provenance"] = "NATIVE_RECENSION"
                    out["is_fallback"] = False
                    return out
            if not strict_mode and (is_direct_sid or is_valid_v11_dot(tid_str)[0]):
                raw_text = entry_rec.get("content")
                if raw_text and not self._is_stub_record(raw_text):
                    out = copy.deepcopy(entry_rec)
                    out["id"] = text_id
                    out["content"] = raw_text
                    is_st = _source_matches_recension(provenance, "stamford_2014")
                    fb_rec = "stamford_2014" if is_st else "atomic_corpus"
                    fb_label = "Stamford 2014" if is_st else "Shared Atomic Corpus"
                    out["requested_recension"] = "royal_doors"
                    out["recension_resolved"] = fb_rec
                    out["slot_provenance"] = "FALLBACK_RECENSION"
                    out["is_fallback"] = True
                    out["provenance_pill"] = f"[Fallback: {fb_label}]"
                    if is_st:
                        out["deprecation_status"] = "DEPRECATED_WITNESS_ONLY"
                    return out
            return None

        if norm_rec == "lviv":
            for w_key in ("galician_synodal_critical", "lviv_2010", "lviv"):
                w_obj = witnesses.get(w_key)
                if isinstance(w_obj, Mapping) and w_obj.get("text") and not self._is_stub_record(w_obj.get("text")):
                    out = copy.deepcopy(entry_rec)
                    out["id"] = text_id
                    out["content"] = w_obj["text"]
                    w_src = w_obj.get("source") or "Galician Synodal Critical (Lviv)"
                    out["source"] = w_src if "Shared Atomic Corpus" in w_src else f"{w_src} (Shared Atomic Corpus)"
                    out["recension_resolved"] = "lviv"
                    out["slot_provenance"] = "NATIVE_RECENSION"
                    out["is_fallback"] = False
                    return out
            if _source_matches_recension(provenance, "lviv"):
                raw_text = entry_rec.get("content")
                if raw_text and not self._is_stub_record(raw_text):
                    out = copy.deepcopy(entry_rec)
                    out["id"] = text_id
                    out["content"] = raw_text
                    out["recension_resolved"] = "lviv"
                    out["slot_provenance"] = "NATIVE_RECENSION"
                    out["is_fallback"] = False
                    return out
            if not strict_mode:
                for hw_key, badge_label in (
                    ("1617_kyiv_kopystensky_horologion", "1617 Kyiv Horologion"),
                    ("1491_krakow_fiol_horologion", "1491 Fiol Horologion"),
                    ("kyivan_prenikonian_critical", "Kyivan Pre-Nikonian"),
                ):
                    hw_obj = witnesses.get(hw_key) or hist_witnesses.get(hw_key)
                    if isinstance(hw_obj, Mapping) and hw_obj.get("text") and not self._is_stub_record(hw_obj.get("text")):
                        out = copy.deepcopy(entry_rec)
                        out["id"] = text_id
                        out["content"] = hw_obj["text"]
                        out["source"] = hw_obj.get("source") or f"{badge_label} (Shared Atomic Corpus)"
                        out["recension_resolved"] = "lviv"
                        out["is_fallback"] = False
                        out["slot_provenance"] = "HISTORICAL_WITNESS"
                        out["provenance_pill"] = f"[Witness: {badge_label}]"
                        return out
            return None

        if norm_rec in ("stamford_2014", "stamford"):
            if is_explicit_hub_alias or _source_matches_recension(provenance, "stamford_2014"):
                raw_text = entry_rec.get("content")
                if raw_text and not self._is_stub_record(raw_text):
                    out = copy.deepcopy(entry_rec)
                    out["id"] = text_id
                    out["content"] = raw_text
                    out["recension_resolved"] = "stamford_2014"
                    out["slot_provenance"] = "NATIVE_RECENSION"
                    out["is_fallback"] = False
                    out["deprecation_status"] = "DEPRECATED_WITNESS_ONLY"
                    return out
            for w_key in ("stamford_2014", "stamford_or_1988_source"):
                w_obj = witnesses.get(w_key)
                if isinstance(w_obj, Mapping) and w_obj.get("text") and not self._is_stub_record(w_obj.get("text")):
                    out = copy.deepcopy(entry_rec)
                    out["id"] = text_id
                    out["content"] = w_obj["text"]
                    w_src = w_obj.get("source") or "Stamford 2014"
                    out["source"] = w_src if "Shared Atomic Corpus" in w_src else f"{w_src} (Shared Atomic Corpus)"
                    out["recension_resolved"] = "stamford_2014"
                    out["slot_provenance"] = "NATIVE_RECENSION"
                    out["is_fallback"] = False
                    out["deprecation_status"] = "DEPRECATED_WITNESS_ONLY"
                    return out
            return None

        if norm_rec == "st_sergius":
            w_obj = witnesses.get("st_sergius")
            if isinstance(w_obj, Mapping) and w_obj.get("text") and not self._is_stub_record(w_obj.get("text")):
                out = copy.deepcopy(entry_rec)
                out["id"] = text_id
                out["content"] = w_obj["text"]
                w_src = w_obj.get("source") or "St. Sergius"
                out["source"] = w_src if "Shared Atomic Corpus" in w_src else f"{w_src} (Shared Atomic Corpus)"
                out["recension_resolved"] = "st_sergius"
                out["slot_provenance"] = "NATIVE_RECENSION"
                out["is_fallback"] = False
                return out
            return None

        if norm_rec in ("sheptytsky_2021", "sheptytsky", "sheptytsky_printed"):
            w_obj = witnesses.get("sheptytsky_2021")
            if isinstance(w_obj, Mapping) and w_obj.get("text") and not self._is_stub_record(w_obj.get("text")):
                out = copy.deepcopy(entry_rec)
                out["id"] = text_id
                out["content"] = w_obj["text"]
                out["source"] = w_obj.get("source") or "Sheptytsky Institute Academic Translation"
                out["recension_resolved"] = "sheptytsky_2021"
                out["slot_provenance"] = "NATIVE_RECENSION"
                out["is_fallback"] = False
                return out
            if _source_matches_recension(provenance, "sheptytsky_2021"):
                raw_text = entry_rec.get("content")
                if raw_text and not self._is_stub_record(raw_text):
                    out = copy.deepcopy(entry_rec)
                    out["id"] = text_id
                    out["content"] = raw_text
                    out["recension_resolved"] = "sheptytsky_2021"
                    out["slot_provenance"] = "NATIVE_RECENSION"
                    out["is_fallback"] = False
                    return out
            return None

        return None

    def _expand_st_sergius_candidate_keys(self, text_id: str) -> list:
        """
        Maps standard engine keys (`tone_1.sat_vespers.stichera_resurrection`,
        `octoechos.tone_1.saturday_vespers.stichera_resurrection_1`,
        `menaion.09_08.vespers.stichera_lord_i_call`, etc.) to St. Sergius corpus key conventions.
        """
        cands = [text_id]
        canon = LEGACY_KEY_ALIASES.get(text_id, EXTENDED_KEY_ALIASES.get(text_id, text_id))
        if canon not in cands:
            cands.append(canon)

        # Tone mapping: support both 3-part and 4-part tone keys
        m_tone = re.match(
            r"^(?:octoechos\.)?tone_(\d+)\.(?:sunday\.)?([a-z0-9_]+)\.([a-z0-9_]+)$",
            text_id,
        )
        if m_tone:
            t_num, svc, slot = m_tone.groups()
            svc_map = {
                "sat_vespers": "vespers",
                "saturday_vespers": "vespers",
                "vespers": "vespers",
                "sun_matins": "matins",
                "sunday_matins": "matins",
                "matins": "matins",
                "liturgy": "liturgy",
            }
            s_norm = svc_map.get(svc, svc)

            # Check for numbered resurrection stichera (1..7)
            m_stich_num = re.match(r"^(?:stichera_resurrection|stichera_lord_i_call)_v?(\d+)$", slot)
            if m_stich_num:
                n = int(m_stich_num.group(1))
                if n <= 3:
                    cands.append(f"tone_{t_num}.sat_vespers_great.stichera_lord_i_call_{n}")
                elif n == 4:
                    cands.append(f"tone_{t_num}.sat_vespers_great.stichera_lord_i_call_anatolius")
                else:
                    cands.append(f"tone_{t_num}.sat_vespers_great.stichera_lord_i_call_anatolius_{n - 3}")

            slot_variants = [slot]
            if slot in ("stichera_resurrection", "stichera_lord_i_call"):
                slot_variants = ["stichera_lord_i_call_1", "stichera_lord_i_call", "stichera_resurrection"]
            elif slot in ("stichera_aposticha", "aposticha_resurrection", "aposticha"):
                slot_variants = ["stichera_aposticha_1", "aposticha", "stichera_aposticha"]
            elif slot in ("troparia", "troparion_resurrection", "troparion"):
                slot_variants = ["troparion_1", "troparion", "troparia"]
            elif slot in ("theotokion", "dogmatikon"):
                slot_variants = ["stichera_lord_i_call_dogmatic", "dogmatikon", "theotokion"]
            for sv in slot_variants:
                cands.append(f"tone_{t_num}.sat_vespers_great.{sv}")
                cands.append(f"octoechos.tone_{t_num}.{s_norm}.{sv}")
                cands.append(f"tone_{t_num}.{svc}.{sv}")

        # Menaion mapping: menaion.0908.* <-> menaion.09_08.*
        m_men = re.match(r"^menaion\.(\d{2})_?(\d{2})\.(.+)$", text_id)
        if m_men:
            mm, dd, rest = m_men.groups()
            cands.append(f"menaion.{mm}_{dd}.{rest}")
            cands.append(f"menaion.{mm}{dd}.{rest}")
            if rest in ("vespers.stichera_lord_i_call", "stichera_lord_i_call"):
                cands.append(f"menaion.{mm}_{dd}.sat_vespers_great.stichera_lord_i_call_1")
                cands.append(f"menaion.{mm}_{dd}.vespers.stichera_lord_i_call_1")
            if "." not in rest:
                cands.append(f"menaion.{mm}_{dd}.vespers.{rest}")
                cands.append(f"menaion.{mm}_{dd}.sat_vespers_great.{rest}_1")
                cands.append(f"menaion.{mm}_{dd}.liturgy.{rest}")
                cands.append(f"menaion.{mm}_{dd}.matins.{rest}")

        seen = set()
        dedup = []
        for k in cands:
            if k not in seen:
                seen.add(k)
                dedup.append(k)
        return dedup

    def _expand_symbolic_slot_key(self, text_id: str, context: dict) -> list:
        """
        Expands symbolic resolver slot keys (e.g., `troparion_resurrection`, `theotokion_resurrection`,
        `troparion_day_of_week`, `theotokion_daily`, `troparion_feast`, `kontakion_feast`)
        into concrete corpus keys using `context`.
        """
        if not context or not text_id:
            return []
        tone = context.get("tone") or 1
        dow = context.get("day_of_week")
        day_names = {0: "sunday", 1: "monday", 2: "tuesday", 3: "wednesday", 4: "thursday", 5: "friday", 6: "saturday"}
        day_name = day_names.get(dow, "monday")

        dt = context.get("date")
        mm_dd = None
        mmdd = None
        if dt:
            if hasattr(dt, "month") and hasattr(dt, "day"):
                mm_dd = f"{dt.month:02d}_{dt.day:02d}"
                mmdd = f"{dt.month:02d}{dt.day:02d}"
            elif isinstance(dt, str) and len(dt) >= 10:
                parts = dt.split("-")
                if len(parts) >= 3:
                    try:
                        mm_dd = f"{int(parts[1]):02d}_{int(parts[2]):02d}"
                        mmdd = f"{int(parts[1]):02d}{int(parts[2]):02d}"
                    except (ValueError, IndexError, TypeError) as exc:
                        logger.debug("Skipping MM-DD expansion for date %r: %s", dt, exc)

        expanded = []
        if text_id in ("troparion_resurrection", "resurrection_troparion"):
            expanded.extend([
                f"tone_{tone}.troparion.resurrection",
                f"tone_{tone}.sat_vespers.troparia",
                f"octoechos.tone_{tone}.vespers.troparion",
                f"octoechos.troparion_tone_{tone}",
            ])
        elif text_id in (
            "theotokion_resurrection",
            "theotokion_dismissal_resurrection",
            "theotokion_sunday_by_tone",
            "theotokion_aposticha_sunday_in_tone_of_doxastikon",
            "theotokion_aposticha_sunday_in_tone_of_doxastikon_else_current_tone",
            "theotokion_after_doxastikon",
            "theotokion_horologion_or_octoechos",
        ):
            expanded.extend([
                f"theotokia.dismissal_sunday_tone_{tone}",
                f"tone_{tone}.sat_vespers.theotokion",
                f"octoechos.dogmatikon_tone_{tone}",
            ])
        elif text_id in ("theotokion_daily", "theotokion_weekday"):
            expanded.extend([
                f"theotokia.dismissal_weekday_{day_name}",
                f"tone_{tone}.sat_vespers.theotokion",
            ])
        elif text_id == "troparion_day_of_week":
            expanded.append(f"weekdays.{day_name}.troparion")
        elif text_id == "kontakion_day_of_week":
            expanded.append(f"weekdays.{day_name}.kontakion")
        elif text_id in ("troparion_feast", "trop_feast", "troparion_saint", "trop_saint", "troparion_saint_if_any", "troparion_forefeast", "trop_forefeast"):
            if mm_dd:
                expanded.extend([
                    f"menaion.{mm_dd}.troparion",
                    f"menaion.{mmdd}.troparion",
                    f"menaion.{mmdd}.liturgy.troparion",
                    f"menaion.{mm_dd}.vespers.troparion",
                ])
        elif text_id in ("kontakion_feast", "kont_feast", "kontakion_saint", "kont_saint", "kontakion_saint_if_any", "kontakion_forefeast", "kont_forefeast"):
            if mm_dd:
                expanded.extend([
                    f"menaion.{mm_dd}.kontakion",
                    f"menaion.{mmdd}.kontakion",
                    f"menaion.{mmdd}.liturgy.kontakion",
                    f"menaion.{mm_dd}.matins.kontakion",
                ])
        elif text_id in ("stichera_feast", "stichera_saint", "stichera_forefeast", "stichera_afterfeast"):
            if mm_dd:
                expanded.extend([
                    f"menaion.{mmdd}.vespers.stichera_lord_i_call",
                    f"menaion.{mm_dd}.vespers.stichera_lord_i_call",
                    f"menaion.{mm_dd}.stichera_vespers",
                    f"menaion.{mmdd}.vespers.stichera_vespers",
                ])
        elif text_id in ("doxastikon_feast", "feast_doxastikon", "doxastikon_saint", "saint_doxastikon", "doxastikon_forefeast"):
            if mm_dd:
                expanded.extend([
                    f"menaion.{mmdd}.vespers.doxastichon_lord_i_call",
                    f"menaion.{mm_dd}.vespers.doxastichon_lord_i_call",
                    f"menaion.{mm_dd}.vespers.stichera_lord_i_call_glory",
                    f"menaion.{mm_dd}.vespers.doxastikon",
                    f"menaion.{mmdd}.vespers.doxastikon",
                ])
        elif text_id in ("aposticha_feast", "aposticha_saint", "aposticha_forefeast", "aposticha_afterfeast"):
            if mm_dd:
                expanded.extend([
                    f"menaion.{mmdd}.vespers.stichera_aposticha",
                    f"menaion.{mm_dd}.vespers.stichera_aposticha",
                    f"menaion.{mm_dd}.vespers.aposticha",
                    f"menaion.{mmdd}.vespers.aposticha",
                ])
        return expanded

    @staticmethod
    def _resolve_cantorial_directive(text_id: str, context: dict = None):
        """
        Distinguishes Psalter Kathisma references (`horologion.kathisma_1..20`, `kathisma_1..20`)
        and Biblical Lectionary pericope citations (`wisdom_3_1_9`, `isaiah_*`, `proverbs_*`, etc.)
        from true unpopulated hymn/prayer corpus gaps, returning a clean cantorial rubric directive.
        """
        if not text_id:
            return None
        tid = str(text_id).strip().lower()
        tail = tid.split(".")[-1]

        # 1. Psalter Kathisma Directives
        m_kath = re.match(r"^(?:horologion\.)?kathisma_(\d+)$", tid)
        if m_kath:
            k_num = int(m_kath.group(1))
            psalm_ranges = {
                1: "Psalms 1–8", 2: "Psalms 9–16", 3: "Psalms 17–23", 4: "Psalms 24–31",
                5: "Psalms 32–36", 6: "Psalms 37–45", 7: "Psalms 46–54", 8: "Psalms 55–63",
                9: "Psalms 64–69", 10: "Psalms 70–76", 11: "Psalms 77–84", 12: "Psalms 85–90",
                13: "Psalms 91–100", 14: "Psalms 101–104", 15: "Psalms 105–108", 16: "Psalms 109–117",
                17: "Psalm 118", 18: "Psalms 119–133 (Songs of Ascent)", 19: "Psalms 134–142", 20: "Psalms 143–150",
            }
            p_range = psalm_ranges.get(k_num, f"Kathisma {k_num}")
            return {
                "id": text_id,
                "title": f"Kathisma {k_num} ({p_range})",
                "rubric": f"Cantorial Directive — Psalter Kathisma {k_num} ({p_range})",
                "content": f"Read Kathisma {k_num} ({p_range}) from the Psalter (3 Stases with Small Litanies as prescribed by the Typikon).",
                "source": "Psalter Rubric Directive",
                "is_cantorial_directive": True,
                "is_missing": False,
            }
        if tail == "kathisma_psalm":
            return {
                "id": text_id,
                "title": "Appointed Kathisma of the Psalter",
                "rubric": "Cantorial Directive — Psalter Kathisma",
                "content": "Read the appointed Kathisma from the Psalter according to the day of the week and season.",
                "source": "Psalter Rubric Directive",
                "is_cantorial_directive": True,
                "is_missing": False,
            }

        # 2. Biblical Pericope / Prophetologion / Lectionary References
        biblical_books = {
            "genesis": "Genesis",
            "exodus": "Exodus",
            "leviticus": "Leviticus",
            "numbers": "Numbers",
            "deuteronomy": "Deuteronomy",
            "joshua": "Joshua",
            "judges": "Judges",
            "1_kings": "1 Kings (3 Kingdoms)",
            "2_kings": "2 Kings (4 Kingdoms)",
            "1_chronicles": "1 Chronicles",
            "2_chronicles": "2 Chronicles",
            "job": "Job",
            "proverbs": "Proverbs",
            "wisdom": "Wisdom of Solomon",
            "isaiah": "the Prophecy of Isaiah",
            "jeremiah": "the Prophecy of Jeremiah",
            "ezekiel": "the Prophecy of Ezekiel",
            "daniel": "the Prophecy of Daniel",
            "joel": "the Prophecy of Joel",
            "jonah": "the Prophecy of Jonah",
            "micah": "the Prophecy of Micah",
            "zephaniah": "the Prophecy of Zephaniah",
            "zechariah": "the Prophecy of Zechariah",
            "malachi": "the Prophecy of Malachi",
            "acts": "the Acts of the Apostles",
            "romans": "St. Paul's Epistle to the Romans",
            "1_corinthians": "St. Paul's First Epistle to the Corinthians",
            "2_corinthians": "St. Paul's Second Epistle to the Corinthians",
            "galatians": "St. Paul's Epistle to the Galatians",
            "ephesians": "St. Paul's Epistle to the Ephesians",
            "philippians": "St. Paul's Epistle to the Philippians",
            "colossians": "St. Paul's Epistle to the Colossians",
            "1_thessalonians": "St. Paul's First Epistle to the Thessalonians",
            "2_thessalonians": "St. Paul's Second Epistle to the Thessalonians",
            "1_timothy": "St. Paul's First Epistle to Timothy",
            "2_timothy": "St. Paul's Second Epistle to Timothy",
            "titus": "St. Paul's Epistle to Titus",
            "hebrews": "the Epistle to the Hebrews",
            "james": "the Universal Epistle of St. James",
            "1_peter": "the First Universal Epistle of St. Peter",
            "2_peter": "the Second Universal Epistle of St. Peter",
            "1_john": "the First Universal Epistle of St. John",
            "jude": "the Universal Epistle of St. Jude",
            "matthew": "the Holy Gospel according to St. Matthew",
            "mark": "the Holy Gospel according to St. Mark",
            "luke": "the Holy Gospel according to St. Luke",
            "john": "the Holy Gospel according to St. John",
        }
        for prefix, book_title in biblical_books.items():
            if tail == prefix or tail.startswith(f"{prefix}_"):
                rest = tail[len(prefix):].strip("_")
                nums = [p for p in rest.split("_") if p.isdigit()]
                if len(nums) == 3:
                    ref_cite = f" ({nums[0]}:{nums[1]}–{nums[2]})"
                elif len(nums) == 4:
                    ref_cite = f" ({nums[0]}:{nums[1]}–{nums[2]}:{nums[3]})"
                elif len(nums) == 2:
                    ref_cite = f" ({nums[0]}:{nums[1]})"
                elif len(nums) == 1:
                    ref_cite = f" {nums[0]}"
                elif len(nums) >= 5:
                    ch = nums[0]
                    v_list = [int(x) for x in nums[1:]]
                    # Format contiguous ranges vs separate clauses cleanly
                    # e.g. [10, 7, 3, 13, 16] -> 10:7; 3:13-16 vs [8, 22, 23, 27, 30] -> 8:22-23, 27-30
                    if len(nums) == 5 and int(nums[2]) < int(nums[1]):
                        ref_cite = f" ({nums[0]}:{nums[1]}; {nums[2]}:{nums[3]}–{nums[4]})"
                    elif len(v_list) % 2 == 0 and all(v_list[i] <= v_list[i + 1] for i in range(0, len(v_list), 2)):
                        segs = [
                            f"{v_list[i]}–{v_list[i + 1]}" if v_list[i] != v_list[i + 1] else f"{v_list[i]}"
                            for i in range(0, len(v_list), 2)
                        ]
                        ref_cite = f" ({ch}:{', '.join(segs)})"
                    else:
                        ref_cite = f" ({ch}:{', '.join(nums[1:])})"
                elif rest:
                    ref_cite = f" ({rest.replace('_', ' ').title()})"
                else:
                    ref_cite = ""
                return {
                    "id": text_id,
                    "title": f"Reading from {book_title}{ref_cite}",
                    "rubric": f"Lectionary Directive — {book_title}{ref_cite}",
                    "content": f"Reading from {book_title}{ref_cite} from the Lectionary / Prophetologion.",
                    "source": "Lectionary Rubric Directive",
                    "is_cantorial_directive": True,
                    "is_missing": False,
                }

        # 3. Lenten Triodion / Prophetologion Lectionary Keys (e.g., triodion.genesis.week_1.day_3, menaion.*.readings_1)
        m_lenten_lec = re.match(
            r"^triodion\.(genesis|exodus|job|proverbs|isaiah|wisdom|ezekiel|jeremiah)\.week_(\d+)\.day_(\d+)$",
            tid,
        )
        if m_lenten_lec:
            b_key, wk, dy = m_lenten_lec.groups()
            book_title = biblical_books.get(b_key, b_key.title())
            day_names = {
                "0": "Sunday", "1": "Monday", "2": "Tuesday", "3": "Wednesday",
                "4": "Thursday", "5": "Friday", "6": "Saturday", "7": "Sunday",
            }
            day_label = day_names.get(dy, f"Day {dy}")
            ref_cite = f" (Week {wk} of Great Lent, {day_label})"
            return {
                "id": text_id,
                "title": f"Reading from {book_title}{ref_cite}",
                "rubric": f"Prophetologion Directive — {book_title}{ref_cite}",
                "content": f"Reading from {book_title}{ref_cite} from the Lenten Prophetologion.",
                "source": "Lectionary Rubric Directive",
                "is_cantorial_directive": True,
                "is_missing": False,
            }

        m_paremia = re.match(r"^(?:([a-z0-9_]+)_)?(?:readings|paremia)_(\d+)$", tail)
        if m_paremia:
            prefix_label, num_str = m_paremia.groups()
            ord_label = f"Paremia Reading {num_str}"
            if prefix_label:
                clean_prefix = prefix_label.replace("_", " ").title()
                ord_label = f"{clean_prefix} Readings {num_str} ({ord_label})"
            return {
                "id": text_id,
                "title": ord_label,
                "rubric": f"Lectionary Directive — {ord_label}",
                "content": f"Read {ord_label} appointed for the Feast/Saint from the Lectionary / Prophetologion.",
                "source": "Lectionary Rubric Directive",
                "is_cantorial_directive": True,
                "is_missing": False,
            }

        return None


    def get_text(self, text_id, logic_requirement=None, context=None, *, include_witness_summary: bool = False):
        """
        Public accessor for text_db.
        Implements domain-aware recension resolution ('ordinaries' vs. 'propers') and deterministic fallback:
          0. Custom in-memory overlay (`context['custom_overlay']`)
          1. Selected Active Recension for domain (via Shared Atomic Corpus witness + modular recension DB)
          2. Deterministic Fallback Chain (unless `strict_corpus_mode` is True):
             Selected Recension -> Royal Doors -> Stamford 2014 -> General Menaion (for minor saints)
          3. Psalter / Biblical Lectionary Cantorial Directive handler
          4. Structured Unresolved Canonical Gap (`is_missing=True`, `canonical_gap_badge`)
          5. Optional Stage 4 witness-cube summary (`include_witness_summary=True`, default `False`).
        """
        resolved_lookup_key = str(text_id or "")

        def _attach_opt_in_witness_summary(res_obj):
            if not include_witness_summary or not isinstance(res_obj, Mapping):
                return res_obj
            if "witness_summary" in res_obj:
                return res_obj
            raw_tid = str(text_id or "")
            target_ws_key = str(
                res_obj.get("structural_id")
                or (resolved_lookup_key if resolved_lookup_key and resolved_lookup_key != raw_tid else None)
                or res_obj.get("id")
                or res_obj.get("canonical_gap_key")
                or resolved_lookup_key
                or raw_tid
            )
            stack = self.get_slot_witness_stack(
                target_ws_key,
                include_duplicate_scans=False,
                include_shard_collation=False,
                strict_corpus_mode=strict_mode,
                active_recension=active_rec,
            )
            res_obj["witness_summary"] = {
                "resolved_structural_id": stack.get("resolved_structural_id"),
                "podoben_id": stack.get("podoben_id"),
                "parent_heirmos_id": stack.get("parent_heirmos_id"),
                "recension_witness_count": len(stack.get("recension_witnesses") or {}),
                "slavonic_stacked_count": len(stack.get("slavonic_witnesses_stacked") or {}),
                "stage1a_notated_count": stack.get("stage1a_count", 0),
                "stage1c_symbolic_count": len(stack.get("stage1c_symbolic_witnesses") or []),
                "score_fact_kb_count": len(stack.get("score_fact_kb_pointers") or []),
            }
            return res_obj
        item = None
        explicit_recension = context.get("recension") if context else None
        strict_mode = bool(
            (context and context.get("strict_corpus_mode"))
            or getattr(self, "strict_corpus_mode", False)
        )
        domain = self._classify_key_domain(text_id)

        # Determine active target recension for this key's domain (Ordinaries vs. Propers)
        if context and domain == "ordinaries" and context.get("ordinaries_recension"):
            active_rec = self.version_map.get(context["ordinaries_recension"], context["ordinaries_recension"])
        elif context and domain == "propers" and context.get("propers_recension"):
            active_rec = self.version_map.get(context["propers_recension"], context["propers_recension"])
        elif explicit_recension:
            # If split recensions are configured on the engine and context.recension is just the default version_id,
            # respect the engine's domain split
            ord_eng = getattr(self, "ordinaries_recension", getattr(self, "version_id", "royal_doors"))
            prop_eng = getattr(self, "propers_recension", getattr(self, "version_id", "royal_doors"))
            if ord_eng != prop_eng and explicit_recension == getattr(self, "version_id", None):
                active_rec = ord_eng if domain == "ordinaries" else prop_eng
            else:
                active_rec = self.version_map.get(explicit_recension, explicit_recension) if hasattr(self, "version_map") else explicit_recension
        else:
            if domain == "ordinaries":
                active_rec = getattr(self, "ordinaries_recension", getattr(self, "version_id", "royal_doors"))
            else:
                active_rec = getattr(self, "propers_recension", getattr(self, "version_id", "royal_doors"))

        def db_get(db, key):
            if not db:
                return None
            val = db.get(key)
            if not val and key in LEGACY_KEY_ALIASES:
                val = db.get(LEGACY_KEY_ALIASES[key])
            if not val and key in EXTENDED_KEY_ALIASES:
                val = db.get(EXTENDED_KEY_ALIASES[key])
            if not val:
                for legacy, new_alias in LEGACY_KEY_ALIASES.items():
                    if new_alias == key:
                        val = db.get(legacy)
                        if val:
                            break
            if not val:
                for ext_k, new_alias in EXTENDED_KEY_ALIASES.items():
                    if new_alias == key:
                        val = db.get(ext_k)
                        if val:
                            break
            return val

        language = context.get("language", "en") if context else "en"

        # Parse Year from Date
        year = None
        if context and "date" in context:
            dt = context["date"]
            if hasattr(dt, "year"):
                year = dt.year
            elif isinstance(dt, str) and len(dt) >= 4:
                try:
                    year = int(dt[:4])
                except (ValueError, TypeError) as exc:
                    logger.debug("Skipping year parse for date %r: %s", dt, exc)

        # Helper: Compile sequential indexed stichera or doxology suffixes
        def compile_sequential_text(db, base_id, source_name):
            indexed_items = []
            idx = 1
            while True:
                test_id = f"{base_id}_{idx}"
                cand = db_get(db, test_id)
                if not cand:
                    break
                indexed_items.append(copy.deepcopy(cand))
                idx += 1
            
            for suffix in ["_glory", "_both_now", "_glory_both_now"]:
                cand = db_get(db, f"{base_id}{suffix}")
                if cand:
                    indexed_items.append(copy.deepcopy(cand))
            
            if indexed_items:
                content_parts = []
                segments = []
                verses = []
                for it in indexed_items:
                    part = it.get("content", "")
                    if isinstance(part, Mapping):
                        part = part.get("en") or part.get("text") or ""
                    if "verse" in it:
                        v = it['verse']
                        part = f"Verse: {v}\n{part}"
                        verses.append(v)
                    else:
                        verses.append(None)
                    content_parts.append(part)
                    segments.append(it.get("content", ""))
                
                return {
                    "id": base_id,
                    "content": "\n\n".join(content_parts),
                    "_segments": segments,
                    "_verses": verses,
                    "source": source_name
                }
            return None

        # Helper: Look up key in a specific recension tier (Atomic Corpus Witness + Modular Shards)
        def lookup_in_recension_tier(target_rec, candidate_key):
            # Enforce language boundaries to prevent language collision bug on legacy comparison DBs
            if language == "en" and target_rec in ["stamford_printed", "stamford_web_2026"]:
                return None
            if language == "uk" and target_rec in ["sheptytsky_printed", "royal_doors_web"]:
                return None

            # 1. Legacy web/printed comparison DBs (when explicitly requested)
            if target_rec in ("sheptytsky_printed", "stamford_printed", "royal_doors_web", "stamford_web_2026"):
                if target_rec == "royal_doors_web" and language == "en" and year and hasattr(self, "royal_doors_drift_db") and self.royal_doors_drift_db:
                    dt = context.get("date") if context else None
                    mm_dd = None
                    if dt:
                        if hasattr(dt, "month") and hasattr(dt, "day"):
                            mm_dd = f"{dt.month:02d}_{dt.day:02d}"
                        elif isinstance(dt, str) and len(dt) >= 10:
                            parts = dt.split("-")
                            if len(parts) >= 3:
                                try:
                                    mm_dd = f"{int(parts[1]):02d}_{int(parts[2]):02d}"
                                except (ValueError, IndexError, TypeError) as exc:
                                    logger.debug("Skipping drift-db MM-DD parse for date %r: %s", dt, exc)
                    if mm_dd:
                        parts = candidate_key.split(".")
                        if len(parts) >= 3:
                            element_key = ".".join(parts[2:])
                            pairs = self.royal_doors_drift_db.get((mm_dd, element_key))
                            if pairs:
                                for pair in pairs:
                                    if year in pair.get("years1", []):
                                        return {
                                            "id": candidate_key,
                                            "content": pair.get("text1", ""),
                                            "source": f"Royal Doors Web Drift ({year})"
                                        }
                                    elif year in pair.get("years2", []):
                                        return {
                                            "id": candidate_key,
                                            "content": pair.get("text2", ""),
                                            "source": f"Royal Doors Web Drift ({year})"
                                        }
                db_attr = f"{target_rec}_db"
                db = getattr(self, db_attr, None)
                if db:
                    res = db_get(db, candidate_key)
                    if res and not self._is_stub_record(res):
                        return copy.deepcopy(res)
                    seq = compile_sequential_text(db, candidate_key, target_rec.replace("_", " ").title())
                    if seq:
                        return seq
                return None

            # 2. Primary Modular Recensions: royal_doors, stamford_2014, st_sergius, sheptytsky_2021, lviv
            def _is_curated_atomic_hub_override(cand_k: str, canon_key: str) -> bool:
                if cand_k in ATOMIC_CORPUS_HUB_ALIASES or canon_key in ATOMIC_CORPUS_HUB_ALIASES:
                    return True
                if not hasattr(self, "atomic_corpus_aliases") or not hasattr(self, "atomic_corpus_db"):
                    return False
                sid_hit = self.atomic_corpus_aliases.get(cand_k) or self.atomic_corpus_aliases.get(canon_key)
                if not sid_hit or sid_hit not in self.atomic_corpus_db:
                    return False
                rec_hit = self.atomic_corpus_db[sid_hit]
                return bool(
                    rec_hit.get("corpus_division") == "ORDINARIUM_PRIMITIVES"
                    or "CURATED" in sid_hit
                    or "royal_doors" in (rec_hit.get("recension_witnesses") or {})
                )

            if target_rec == "royal_doors":
                canon_k = LEGACY_KEY_ALIASES.get(candidate_key, EXTENDED_KEY_ALIASES.get(candidate_key, candidate_key))
                is_hub_alias = _is_curated_atomic_hub_override(candidate_key, canon_k)
                rd_domain_db = getattr(self, f"royal_doors_{domain}_db", None)
                rd_direct = (db_get(self.royal_doors_db, candidate_key) if hasattr(self, "royal_doors_db") else None) or (db_get(rd_domain_db, candidate_key) if rd_domain_db else None)
                if rd_direct and not self._is_stub_record(rd_direct) and not is_hub_alias:
                    return copy.deepcopy(rd_direct)
                atom_res = self._resolve_from_atomic_corpus(candidate_key, "royal_doors", strict_mode=strict_mode)
                if atom_res:
                    return atom_res
                if rd_direct and not self._is_unpopulated_gap(rd_direct):
                    return copy.deepcopy(rd_direct)
                if hasattr(self, "royal_doors_db") and self.royal_doors_db:
                    seq = compile_sequential_text(self.royal_doors_db, candidate_key, "Royal Doors")
                    if seq:
                        return seq
                if rd_domain_db:
                    seq_dom = compile_sequential_text(rd_domain_db, candidate_key, "Royal Doors")
                    if seq_dom:
                        return seq_dom
                if hasattr(self, "royal_doors_web_db") and self.royal_doors_web_db and language == "en":
                    web_res = db_get(self.royal_doors_web_db, candidate_key)
                    if web_res and not self._is_unpopulated_gap(web_res):
                        return copy.deepcopy(web_res)
                return None

            if target_rec in ("stamford_2014", "stamford"):
                canon_k = LEGACY_KEY_ALIASES.get(candidate_key, EXTENDED_KEY_ALIASES.get(candidate_key, candidate_key))
                is_hub_alias = _is_curated_atomic_hub_override(candidate_key, canon_k)
                st_domain_db = getattr(self, f"stamford_{domain}_db", None)
                st_direct = (db_get(self.stamford_db, candidate_key) if hasattr(self, "stamford_db") else None) or (db_get(st_domain_db, candidate_key) if st_domain_db else None)
                if st_direct and not self._is_stub_record(st_direct) and not is_hub_alias:
                    out_st = copy.deepcopy(st_direct)
                    if isinstance(out_st, dict):
                        out_st["deprecation_status"] = "DEPRECATED_WITNESS_ONLY"
                    return out_st
                atom_res = self._resolve_from_atomic_corpus(candidate_key, "stamford_2014", strict_mode=strict_mode)
                if atom_res:
                    if isinstance(atom_res, dict):
                        atom_res["deprecation_status"] = "DEPRECATED_WITNESS_ONLY"
                    return atom_res
                if st_direct and not self._is_unpopulated_gap(st_direct):
                    out_st = copy.deepcopy(st_direct)
                    if isinstance(out_st, dict):
                        out_st["deprecation_status"] = "DEPRECATED_WITNESS_ONLY"
                    return out_st
                if hasattr(self, "stamford_db") and self.stamford_db:
                    seq = compile_sequential_text(self.stamford_db, candidate_key, "Stamford 2014")
                    if seq:
                        if isinstance(seq, dict):
                            seq["deprecation_status"] = "DEPRECATED_WITNESS_ONLY"
                        return seq
                if st_domain_db:
                    seq_dom = compile_sequential_text(st_domain_db, candidate_key, "Stamford 2014")
                    if seq_dom:
                        if isinstance(seq_dom, dict):
                            seq_dom["deprecation_status"] = "DEPRECATED_WITNESS_ONLY"
                        return seq_dom
                if hasattr(self, "text_db") and self.text_db:
                    t_res = db_get(self.text_db, candidate_key)
                    if t_res and not self._is_unpopulated_gap(t_res):
                        return copy.deepcopy(t_res)
                    seq_t = compile_sequential_text(self.text_db, candidate_key, "Stamford 2014")
                    if seq_t:
                        return seq_t
                return None

            if target_rec == "st_sergius":
                if hasattr(self, "st_sergius_db") and self.st_sergius_db:
                    direct_ss = db_get(self.st_sergius_db, candidate_key)
                    if direct_ss and not self._is_unpopulated_gap(direct_ss):
                        return copy.deepcopy(direct_ss)
                ss_domain_db = getattr(self, f"st_sergius_{domain}_db", None)
                if ss_domain_db:
                    direct_dom = db_get(ss_domain_db, candidate_key)
                    if direct_dom and not self._is_unpopulated_gap(direct_dom):
                        return copy.deepcopy(direct_dom)
                atom_res = self._resolve_from_atomic_corpus(candidate_key, "st_sergius", strict_mode=strict_mode)
                if atom_res:
                    return atom_res
                if hasattr(self, "st_sergius_db") and self.st_sergius_db:
                    for ss_key in self._expand_st_sergius_candidate_keys(candidate_key):
                        cand = db_get(self.st_sergius_db, ss_key)
                        if cand and not self._is_unpopulated_gap(cand):
                            return copy.deepcopy(cand)
                        seq = compile_sequential_text(self.st_sergius_db, ss_key, "St. Sergius Unabridged")
                        if seq:
                            return seq
                return None

            if target_rec == "sheptytsky_2021":
                sh_domain_db = getattr(self, f"sheptytsky_{domain}_db", None)
                if sh_domain_db:
                    direct_sh = db_get(sh_domain_db, candidate_key)
                    if direct_sh and not self._is_unpopulated_gap(direct_sh):
                        return copy.deepcopy(direct_sh)
                atom_res = self._resolve_from_atomic_corpus(candidate_key, "sheptytsky_2021", strict_mode=strict_mode)
                if atom_res:
                    return atom_res
                if hasattr(self, "sheptytsky_printed_db") and self.sheptytsky_printed_db and language == "en":
                    sh_res = db_get(self.sheptytsky_printed_db, candidate_key)
                    if sh_res and not self._is_unpopulated_gap(sh_res):
                        return copy.deepcopy(sh_res)
                    months_map = {
                        "jan": "01", "feb": "02", "mar": "03", "apr": "04",
                        "may": "05", "jun": "06", "jul": "07", "aug": "08",
                        "sep": "09", "oct": "10", "nov": "11", "dec": "12",
                    }
                    m_men = re.match(r"^menaion\.(\d{2})_?(\d{2})\.(?:.*?\.)?([a-z0-9_]+)$", candidate_key)
                    m_mon = re.match(r"^menaion\.([a-z]{3})_(\d{2})\.(?:.*?\.)?([a-z0-9_]+)$", candidate_key) if not m_men else None
                    mm = dd = elem = None
                    if m_men:
                        mm, dd, elem = m_men.groups()
                    elif m_mon and m_mon.group(1) in months_map:
                        mm, dd, elem = months_map[m_mon.group(1)], m_mon.group(2), m_mon.group(3)
                    if mm and dd and elem:
                        for sh_k in (
                            f"menaion.{mm}{dd}.liturgy.{elem}",
                            f"menaion.{mm}{dd}.vespers.{elem}",
                            f"menaion.{mm}{dd}.matins.{elem}",
                            f"menaion.{mm}{dd}.{elem}",
                            f"menaion.{mm}_{dd}.liturgy.{elem}",
                            f"menaion.{mm}_{dd}.{elem}",
                        ):
                            sh_res = db_get(self.sheptytsky_printed_db, sh_k)
                            if sh_res and not self._is_unpopulated_gap(sh_res):
                                return copy.deepcopy(sh_res)
                return None

            if target_rec in ("lviv", "atomic_corpus"):
                if target_rec == "lviv":
                    if language == "uk" and hasattr(self, "lviv_2010_uk_db") and self.lviv_2010_uk_db:
                        uk_res = db_get(self.lviv_2010_uk_db, candidate_key)
                        if uk_res and not self._is_unpopulated_gap(uk_res):
                            return copy.deepcopy(uk_res)
                        m_uk = re.match(r"^menaion\.(\d{2})_?(\d{2})\.(?:.*?\.)?([a-z0-9_]+)$", candidate_key)
                        if m_uk:
                            mm, dd, elem = m_uk.groups()
                            for uk_k in (
                                f"menaion.{mm}{dd}.liturgy.{elem}",
                                f"menaion.{mm}{dd}.vespers.{elem}",
                                f"menaion.{mm}{dd}.matins.{elem}",
                                f"menaion.{mm}{dd}.{elem}",
                            ):
                                uk_res = db_get(self.lviv_2010_uk_db, uk_k)
                                if uk_res and not self._is_unpopulated_gap(uk_res):
                                    return copy.deepcopy(uk_res)
                    lv_domain_db = getattr(self, f"lviv_{domain}_db", None)
                    if lv_domain_db:
                        lv_res = db_get(lv_domain_db, candidate_key)
                        if lv_res and not self._is_unpopulated_gap(lv_res):
                            return copy.deepcopy(lv_res)
                    if hasattr(self, "lviv_db") and self.lviv_db:
                        lv_res = db_get(self.lviv_db, candidate_key)
                        if lv_res and not self._is_unpopulated_gap(lv_res):
                            return copy.deepcopy(lv_res)
                    lv_map = getattr(self, "lviv_witness_key_map", None) or {}
                    mapped_sid = lv_map.get(candidate_key)
                    if mapped_sid:
                        atom_mapped = self._resolve_from_atomic_corpus(mapped_sid, "lviv", strict_mode=strict_mode)
                        if atom_mapped:
                            atom_mapped["id"] = candidate_key
                            return atom_mapped
                atom_res = self._resolve_from_atomic_corpus(candidate_key, target_rec, strict_mode=strict_mode)
                if atom_res:
                    return atom_res
                if hasattr(self, "text_db") and self.text_db:
                    t_res = db_get(self.text_db, candidate_key)
                    if t_res and not self._is_unpopulated_gap(t_res):
                        return copy.deepcopy(t_res)
                return None

            # Generic custom `<target_rec>_db` attribute lookup
            db_attr = f"{target_rec}_db"
            db = getattr(self, db_attr, None)
            if db:
                res = db_get(db, candidate_key)
                if res and not self._is_unpopulated_gap(res):
                    return copy.deepcopy(res)
                return compile_sequential_text(db, candidate_key, target_rec.replace("_", " ").title())
            return None

        # -1. Explicit Custom In-Memory Overlay Lookup (Highest Priority)
        if context and not item:
            custom_overlay = context.get("custom_overlay") or context.get("overlay_db")
            if isinstance(custom_overlay, Mapping):
                cand = db_get(custom_overlay, text_id)
                if cand:
                    if isinstance(cand, str):
                        item = {"id": text_id, "content": cand, "source": "Custom Overlay"}
                    else:
                        item = copy.deepcopy(cand)
                if not item:
                    item = compile_sequential_text(custom_overlay, text_id, "Custom Overlay")

        # 0. Primary Active Recension Lookup (including symbolic key expansion & 5-seg dot round-trip if needed)
        candidate_keys = [text_id] + self._expand_symbolic_slot_key(text_id, context)
        if isinstance(text_id, str) and "." in text_id:
            dot_parts = text_id.strip().lower().split(".")
            if len(dot_parts) == 5 and dot_parts[0] in _ALL_VALID_DOT_BOOKS_SET:
                bi = self.resolve_slot_alias_bidirectional(text_id)
                for leg_k in bi.get("legacy_3seg_ids") or []:
                    if leg_k not in candidate_keys:
                        candidate_keys.append(leg_k)
                if dot_parts[0] == "men" and re.match(r"^\d{4}$", dot_parts[1]):
                    mmdd = dot_parts[1]
                    mm_dd = f"{mmdd[:2]}_{mmdd[2:]}"
                    sec_slot = f"{dot_parts[3]}_{dot_parts[4]}" if dot_parts[4].isdigit() else dot_parts[3]
                    for m_cand in (
                        f"menaion.{mmdd}.{dot_parts[2]}.{sec_slot}",
                        f"menaion.{mm_dd}.{dot_parts[2]}.{sec_slot}",
                        f"menaion.{mmdd}.{sec_slot}",
                        f"menaion.{mm_dd}.{sec_slot}",
                    ):
                        if m_cand not in candidate_keys:
                            candidate_keys.append(m_cand)
        resolved_recension = None

        if not item:
            for c_key in candidate_keys:
                item = lookup_in_recension_tier(active_rec, c_key)
                if item:
                    resolved_recension = active_rec
                    resolved_lookup_key = c_key
                    break

        # 1. Deterministic Fallback Chain (disabled when strict_corpus_mode is True)
        if not item and not strict_mode:
            if active_rec in ("stamford_printed", "stamford_web_2026", "sheptytsky_printed", "royal_doors_web"):
                if language == "en":
                    fallback_chain = {
                        "stamford_printed": ["sheptytsky_printed", "royal_doors_web"],
                        "stamford_web_2026": ["sheptytsky_printed", "royal_doors_web"],
                        "sheptytsky_printed": ["royal_doors_web"],
                        "royal_doors_web": []
                    }.get(active_rec, [])
                else:
                    fallback_chain = {
                        "sheptytsky_printed": ["stamford_printed", "stamford_web_2026"],
                        "royal_doors_web": ["stamford_printed", "stamford_web_2026"],
                        "stamford_printed": ["stamford_web_2026"],
                        "stamford_web_2026": []
                    }.get(active_rec, [])

                for fb_rec in fallback_chain:
                    for c_key in candidate_keys:
                        item = lookup_in_recension_tier(fb_rec, c_key)
                        if item:
                            resolved_recension = fb_rec
                            resolved_lookup_key = c_key
                            warn_msg = f"WARNING: Key '{text_id}' missing in '{active_rec}' for language '{language}'. Falling back to '{fb_rec}'."
                            if hasattr(self, "log"):
                                self.log(warn_msg)
                            elif hasattr(self, "trace_log"):
                                self.trace_log.append(warn_msg)
                            else:
                                print(warn_msg)
                            break
                    if item:
                        break

            # Standard Fallback Chain: Selected Recension -> Royal Doors -> Stamford 2014
            if not item:
                std_fallbacks = []
                for fb_cand in ("royal_doors", "stamford_2014"):
                    if fb_cand != active_rec:
                        std_fallbacks.append(fb_cand)
                for fb_rec in std_fallbacks:
                    for c_key in candidate_keys:
                        item = lookup_in_recension_tier(fb_rec, c_key)
                        if item:
                            resolved_recension = fb_rec
                            resolved_lookup_key = c_key
                            break
                    if item:
                        break

            # Legacy/direct text_db & propers_web_db fallback
            if not item and hasattr(self, "text_db") and self.text_db:
                for c_key in candidate_keys:
                    item = db_get(self.text_db, c_key)
                    if item and not self._is_unpopulated_gap(item):
                        resolved_recension = "stamford_2014"
                        resolved_lookup_key = c_key
                        break
                    item = None

            if not item and hasattr(self, "propers_web_db") and self.propers_web_db:
                for c_key in candidate_keys:
                    item = db_get(self.propers_web_db, c_key)
                    if item:
                        resolved_lookup_key = c_key
                    if not item:
                        m = re.match(r'menaion\.([a-z]{3})_(\d{2})\.(?:.*?\.)?([a-z_]+)$', c_key)
                        if m:
                            months = {'jan': '01', 'feb': '02', 'mar': '03', 'apr': '04', 'may': '05', 'jun': '06', 'jul': '07', 'aug': '08', 'sep': '09', 'oct': '10', 'nov': '11', 'dec': '12'}
                            mo_str, day_str, elem = m.groups()
                            mo_num = months.get(mo_str)
                            if mo_num:
                                for cand_k in [
                                    f'menaion.{mo_num}{day_str}.liturgy.{elem}_{language}',
                                    f'menaion.{mo_num}{day_str}.vespers.{elem}_{language}',
                                    f'menaion.{mo_num}{day_str}.matins.{elem}_{language}',
                                    f'menaion.{mo_num}{day_str}.{elem}_{language}',
                                    f'menaion.{mo_num}{day_str}.liturgy.{elem}_en',
                                    f'menaion.{mo_num}{day_str}.{elem}_en'
                                ]:
                                    item = db_get(self.propers_web_db, cand_k)
                                    if item:
                                        resolved_recension = "royal_doors"
                                        resolved_lookup_key = c_key
                                        break
                    if item:
                        break

            # Explicit non-strict Shared Atomic Corpus fallback when atomic_corpus_db is loaded
            # (zero silent/disguised fallbacks; preserves STANDALONE_GIT_TRACKED golden v1 parity)
            if not item and getattr(self, "atomic_corpus_db", None):
                for c_key in candidate_keys:
                    atom_fb = self._resolve_from_atomic_corpus(c_key, "atomic_corpus", strict_mode=False)
                    if atom_fb and not atom_fb.get("gap_marker") and not self._is_unpopulated_gap(atom_fb):
                        item = atom_fb
                        resolved_recension = "atomic_corpus"
                        resolved_lookup_key = c_key
                        break

        # 1.5 Dynamic Variable Resolution
        if not item and context:
            resolved_val = self._resolve_variable_ref(text_id, context, logic_requirement=logic_requirement)
            if resolved_val:
                if isinstance(resolved_val, Mapping):
                    if "_unresolved_concrete_key" in resolved_val:
                        resolved_lookup_key = str(resolved_val["_unresolved_concrete_key"])
                    else:
                        resolved_id = resolved_val.get("id") or resolved_val.get("canonical_gap_key")
                        if resolved_id:
                            resolved_lookup_key = str(resolved_id)
                        item = resolved_val
                elif isinstance(resolved_val, str) and resolved_val != text_id:
                    resolved_lookup_key = resolved_val
                    item = self.get_text(
                        resolved_val,
                        logic_requirement,
                        context,
                        include_witness_summary=include_witness_summary,
                    )

        if item:
            # Deep copy to avoid mutation
            item = copy.deepcopy(item)
            if isinstance(item, str):
                item = {"id": text_id, "content": item, "source": "System Logic"}
            elif isinstance(item, Mapping) and not item.get("id") and not item.get("is_missing"):
                item["id"] = resolved_lookup_key or text_id
            
            # Attach fallback provenance pill whenever resolved from a different recension (zero silent fallbacks)
            if (
                resolved_recension
                and active_rec
                and resolved_recension != active_rec
            ):
                fb_label = RECENSION_DISPLAY_LABELS.get(resolved_recension, resolved_recension.replace("_", " ").title())
                item["is_fallback"] = True
                item["requested_recension"] = active_rec
                item["recension_resolved"] = resolved_recension
                item["slot_provenance"] = "FALLBACK_RECENSION"
                item["provenance_pill"] = f"[Fallback: {fb_label}]"
            elif resolved_recension:
                item.setdefault("recension_resolved", resolved_recension)
                item.setdefault("is_fallback", False)
                item.setdefault("slot_provenance", "NATIVE_RECENSION")

            if (
                resolved_recension in ("stamford_2014", "stamford")
                or item.get("recension_resolved") in ("stamford_2014", "stamford")
            ):
                item["deprecation_status"] = "DEPRECATED_WITNESS_ONLY"

            # 1.1 Content Processing
            if isinstance(item, Mapping) and "content" in item:
                raw_text = item["content"]
                if isinstance(raw_text, Mapping):
                    if "text" in raw_text:
                        inner = raw_text["text"]
                        if isinstance(inner, Mapping):
                            raw_text = inner.get("en") or next(iter(inner.values())) if inner else ""
                        else:
                            raw_text = str(inner)
                    else:
                        raw_text = raw_text.get("en") or next(iter(raw_text.values())) if raw_text else ""
                raw_text = self._normalize_ugcc_text(str(raw_text))
                
                # Sanitization: Strip instructions in () or ending in :
                # e.g. "(Spec. Mel.: ...):" -> moved to metadata
                rubric_matches = re.findall(r'\((.*?)\):?', raw_text)
                if rubric_matches:
                    item["_rubrics"] = item.get("_rubrics", []) + [self._normalize_ugcc_text(r) for r in rubric_matches]
                    # Remove from spoken text
                    clean_content = re.sub(r'\(.*?\):?', '', raw_text).strip()
                else:
                    clean_content = raw_text

                # Musical Syntax: Handle * and **
                # Store segments for musical phrasing
                item["_segments"] = [s.strip() for s in clean_content.split("*") if s.strip()]
                item["content"] = self._normalize_ugcc_text(clean_content.replace("*", "").replace("  ", " ")) # Spoken text
            if isinstance(item, Mapping):
                if "title" in item and isinstance(item["title"], str):
                    item["title"] = self._normalize_ugcc_text(item["title"])
                if "rubric" in item and isinstance(item["rubric"], str):
                    item["rubric"] = self._normalize_ugcc_text(item["rubric"])
                
            return _attach_opt_in_witness_summary(item)
        
        # 2. General Menaion Fallback (when not in strict_corpus_mode)
        if not strict_mode and self.general_menaion_db:
            saint_class_str = ""
            st_name = "Saint"
            if context:
                saint_class_str = context.get("saint_class", "") or ""
                st_name = context.get("st_name") or context.get("feast_title") or "Saint"
                if not saint_class_str and isinstance(context.get("dolnytsky_data"), Mapping):
                    dd = context["dolnytsky_data"]
                    saint_class_str = dd.get("category") or dd.get("saint_class") or ""
                    st_name = dd.get("title") or st_name

            if saint_class_str:
                key_parts = text_id.split(".")
                suffix = key_parts[-1]
                if suffix in ("troparion_saint", "trop_saint", "troparion_feast", "trop_feast", "troparion_saint_if_any"):
                    suffix = "troparion"
                elif suffix in ("kontakion_saint", "kont_saint", "kontakion_feast", "kont_feast", "kontakion_saint_if_any"):
                    suffix = "kontakion"
                elif len(key_parts) > 2 and "stichera" in key_parts[-2]:
                    suffix = f"{key_parts[-2]}.{suffix}"

                saint_classes = saint_class_str.split(",")
                for st_class in saint_classes:
                    st_class = st_class.strip().lower()
                    if not st_class:
                        continue
                    generic_id = f"general.{st_class}.{suffix}"
                    
                    fallback_item = self.general_menaion_db.get(generic_id)
                    if fallback_item:
                        rendered_item = copy.deepcopy(fallback_item)
                        if "content" in rendered_item and isinstance(rendered_item["content"], str):
                            rendered_item["content"] = rendered_item["content"].replace("{{name}}", st_name)
                        cat_label = st_class.replace("_", " ").title()
                        rendered_item["_source"] = f"General Menaion ({st_class})"
                        rendered_item["is_fallback"] = True
                        rendered_item["requested_recension"] = active_rec
                        rendered_item["recension_resolved"] = "general_menaion"
                        rendered_item["slot_provenance"] = "FALLBACK_RECENSION"
                        rendered_item["provenance_pill"] = f"[General Menaion: {cat_label}]"
                        return _attach_opt_in_witness_summary(rendered_item)

        # 3. Psalter Kathisma & Biblical Lectionary Cantorial Directive Handler
        directive_item = self._resolve_cantorial_directive(text_id, context)
        if directive_item:
            return _attach_opt_in_witness_summary(directive_item)

        # 3.5 Typed SGC-04 Canonical Gaps
        if text_id in SGC04_CANONICAL_GAPS:
            gap_info = SGC04_CANONICAL_GAPS[text_id]
            return _attach_opt_in_witness_summary({
                "title": gap_info["title"],
                "content": gap_info["gap_marker"],
                "source": "SGC-04 Canonical Gap",
                "slot_provenance": "TYPED_CORPUS_GAP",
                "strict_corpus_mode": bool(strict_mode),
                "recension_requested": active_rec or getattr(self, "version_id", "royal_doors"),
                "is_missing": True,
                "is_canonical_gap": True,
                "gap_marker": gap_info["gap_marker"],
                "canonical_gap_key": text_id,
                "canonical_gap_badge": gap_info["gap_marker"],
            })

        # 4. Missing Handler (Human-readable clean placeholder + structured TYPED_CORPUS_GAP metadata; HD-01)
        humanized = self.canonical_humanize_key(text_id)
        req_str = f" | Required by: {logic_requirement}" if logic_requirement else ""
        if explicit_recension and not (
            getattr(self, "ordinaries_recension", None) != getattr(self, "propers_recension", None)
            and explicit_recension == getattr(self, "version_id", None)
        ):
            rec_name = explicit_recension.replace("_", " ").title()
        elif active_rec:
            rec_name = RECENSION_DISPLAY_LABELS.get(active_rec, active_rec.replace("_", " ").title())
        else:
            rec_name = getattr(self, "version_id", "royal_doors").replace("_", " ").title()
        gap_badge = (
            f"[TYPED_CORPUS_GAP: {rec_name} | {text_id}]"
            if strict_mode
            else f"[UNRESOLVED_CANONICAL_GAP: {text_id}]"
        )
        return _attach_opt_in_witness_summary({
            "title": humanized,
            "content": f"[{humanized} (Missing in {rec_name}{req_str})]",
            "source": "System Logic",
            "slot_provenance": "TYPED_CORPUS_GAP",
            "strict_corpus_mode": bool(strict_mode),
            "recension_requested": active_rec or getattr(self, "version_id", "royal_doors"),
            "is_missing": True,
            "is_canonical_gap": True,
            "canonical_gap_key": text_id,
            "canonical_gap_badge": gap_badge,
        })

    @staticmethod
    def canonical_humanize_key(key: str) -> str:
        """Canonically humanizes internal chant keys and identifiers to standard liturgical English."""
        if not key:
            return ""
        m_wk_dy = re.match(r"^([a-z0-9_]+)\.([a-z0-9_]+)\.week_(\d+)\.day_(\d+)$", key.lower())
        if m_wk_dy:
            book_part, item_part, wk, dy = m_wk_dy.groups()
            return f"{book_part.replace('_', ' ').title()} {item_part.replace('_', ' ').title()} (Week {wk}, Day {dy})"

        dot_parts = key.strip().lower().split(".")
        if len(dot_parts) == 5 and dot_parts[0] in _ALL_VALID_DOT_BOOKS_SET:
            book_labels = {
                "men": "Menaion", "oct": "Octoechos", "pen": "Pentecostarion", "typ": "Typikon",
                "tri": "Triodion", "gmen": "General Menaion", "irm": "Irmologion", "lit": "Liturgicon",
                "hor": "Horologion", "trb": "Trebnyk", "psa": "Psalter", "aka": "Akathist",
                "syn": "Synaxarion", "lex": "Lexicon", "paralit": "Paraliturgical", "pedag": "Pedagogical",
            }
            bk = book_labels.get(dot_parts[0], dot_parts[0].upper())
            rest = " ".join(p.replace("_", " ").title() for p in dot_parts[1:])
            return f"{bk} {rest}"

        raw_base = key.split(".")[-1].lower()
        base = re.sub(r'_\d+$', '', raw_base)
        
        canon_map = {
            "aposticha_feast": "Stichera of the Feast",
            "aposticha_forefeast": "Stichera of the Forefeast",
            "aposticha_afterfeast": "Stichera of the Feast",
            "aposticha_saint": "Stichera of the Saint",
            "aposticha_theotokos": "Stichera of the Theotokos",
            "aposticha_resurrection": "Stichera of the Resurrection",
            "aposticha_daily": "Daily Aposticha",
            "stichera_feast": "Stichera of the Feast",
            "stichera_forefeast": "Stichera of the Forefeast",
            "stichera_afterfeast": "Stichera of the Feast",
            "stichera_saint": "Stichera of the Saint",
            "stichera_theotokos": "Stichera of the Theotokos",
            "stichera_resurrection": "Stichera of the Resurrection",
            "doxastikon_saint": "Doxastikon of the Saint",
            "doxastikon_feast": "Doxastikon of the Feast",
            "doxastikon_forefeast": "Doxastikon of the Forefeast",
            "theotokion_feast": "Theotokion of the Feast",
            "theotokion_forefeast": "Theotokion of the Forefeast",
            "theotokion_afterfeast": "Theotokion of the Feast",
            "theotokion_saint": "Theotokion of the Saint",
            "theotokion_resurrection": "Theotokion of the Resurrection",
            "feast_theotokion": "Theotokion of the Feast",
            "forefeast_theotokion": "Theotokion of the Forefeast",
            "afterfeast_theotokion": "Theotokion of the Feast",
            "saint_doxastikon": "Doxastikon of the Saint",
            "feast_doxastikon": "Doxastikon of the Feast",
            "trop_feast": "Troparion of the Feast",
            "troparion_feast": "Troparion of the Feast",
            "trop_forefeast": "Troparion of the Forefeast",
            "troparion_forefeast": "Troparion of the Forefeast",
            "trop_saint": "Troparion of the Saint",
            "troparion_saint": "Troparion of the Saint",
            "kont_feast": "Kontakion of the Feast",
            "kontakion_feast": "Kontakion of the Feast",
            "kont_saint": "Kontakion of the Saint",
            "kontakion_saint": "Kontakion of the Saint",
            "troparion_saint_if_any": "Troparion of the Saint",
            "troparion_day_of_week": "Troparion of the Day",
            "troparion_temple": "Troparion of the Temple",
            "theotokion_daily": "Daily Theotokion",
            "kontakion_saint_if_any": "Kontakion of the Saint",
            "kontakion_day_of_week": "Kontakion of the Day",
            "kontakion_temple": "Kontakion of the Temple",
            "prayer_holy_trinity_all_creating": "Prayer to the Most Holy Trinity",
            "prayer_eustratius": "Prayer of St. Eustratius",
            "prayer_mardarius": "Prayer of St. Mardarius",
            "prayer_first": "First Prayer of the Midnight Office",
            "prayer_second": "Second Prayer of the Midnight Office",
            "theotokion_aposticha_sunday_in_tone_of_doxastikon": "Theotokion from the Octoechos in the tone of the Doxastikon",
            "theotokion_aposticha_sunday_in_tone_of_doxastikon_else_current_tone": "Theotokion from the Octoechos in the tone of the Doxastikon",
            "theotokion_after_doxastikon": "Theotokion from the Octoechos in the tone of the Doxastikon",
            "theotokion_horologion_or_octoechos": "Theotokion from the Horologion or Octoechos",
        }
        if base in canon_map:
            return canon_map[base]
            
        m = re.match(r"^(aposticha|stichera|doxastikon|theotokion|troparion|kontakion|sessional|exapostilarion)_(feast|forefeast|afterfeast|saint|theotokos|resurrection|temple|cross|day)$", base)
        if m:
            h_type, subj = m.groups()
            h_clean = "Stichera" if h_type == "aposticha" else h_type.capitalize()
            return f"{h_clean} of the {subj.capitalize()}"

        m_rev = re.match(r"^(feast|forefeast|afterfeast|saint|theotokos|resurrection)_(doxastikon|theotokion|troparion|kontakion|sessional|exapostilarion|stichera|aposticha)$", base)
        if m_rev:
            subj, h_type = m_rev.groups()
            h_clean = "Stichera" if h_type == "aposticha" else h_type.capitalize()
            return f"{h_clean} of the {subj.capitalize()}"
            
        m_trop = re.match(r"^(trop|kont)_(feast|forefeast|afterfeast|saint|theotokos|resurrection|temple|cross|day)$", base)
        if m_trop:
            h_type, subj = m_trop.groups()
            h_clean = "Troparion" if h_type == "trop" else "Kontakion"
            return f"{h_clean} of the {subj.capitalize()}"
            
        return base.replace("_", " ").title()

    # --- Phase 8: Advanced Collision Logic (Double Feasts) ---


    def _find_fuzzy_key(self, container, prefix):
        """Helper to find a key in container starting with prefix."""
        if not isinstance(container, Mapping):
            return None
        for k in container.keys():
            if k.startswith(prefix):
                return k
        return None


    def _resolve_variable_ref(self, ref_key, context, logic_requirement=None):
        """
        Resolves a dynamic reference like 'stichera_resurrection' to a concrete key
        like 'tone_1.sat_vespers.stichera_lord_i_call' based on context.
        """
        def _try_concrete_candidates(cand_keys: list[str]):
            valid_cands = [ck for ck in cand_keys if ck and ck != ref_key]
            for ck in valid_cands:
                res_item = self.get_text(ck, logic_requirement=logic_requirement, context=context)
                if isinstance(res_item, Mapping) and not res_item.get("is_missing"):
                    if not res_item.get("id"):
                        res_item["id"] = ck
                    return res_item
            if valid_cands:
                return {"_unresolved_concrete_key": valid_cands[0]}
            return None

        tone = context.get("tone", 1)

        # Mapping table for abstract variable_refs -> ordered concrete DB key candidates
        mapping: dict[str, list[str]] = {
            "stichera_resurrection": [f"tone_{tone}.sat_vespers.stichera_lord_i_call"],
            "aposticha_resurrection": [f"tone_{tone}.sat_vespers.stichera_aposticha"],
            "troparion_resurrection": [
                f"tone_{tone}.troparion.resurrection",
                f"tone_{tone}.sat_vespers.troparia",
            ],
            "sessional_resurrection_1": [f"tone_{tone}.sun_matins.sessionals"],
            "stichera_praises": [f"tone_{tone}.sun_matins.stichera_praises"],
        }

        # Eothinon mapping (supports eothinon_gospel, eothinon_number, and eothinon context keys)
        eothinon_id = (
            context.get("eothinon_gospel")
            or context.get("eothinon_number")
            or context.get("eothinon")
            or 1
        )
        mapping.update({
            "eothinon_gospel": [f"eothinon.{eothinon_id}.gospel", f"eothinon_{eothinon_id}_gospel"],
            "eothinon_hymn": [f"eothinon.{eothinon_id}.stichera", f"eothinon_{eothinon_id}_stichera"],
            "eothinon_gospel_sticheron": [f"eothinon.{eothinon_id}.stichera", f"eothinon_{eothinon_id}_stichera"],
            "exapostilarion_resurrection": [
                f"eothinon.{eothinon_id}.exapostilarion",
                f"eothinon_{eothinon_id}_exapostilarion",
            ],
        })

        # Triodion Mapping (flat recension keys first, then legacy nested root fallback)
        triodion_key = context.get("triodion_day_key")
        if triodion_key:
            logic_entry = self.triodion_logic.get("logic_map", {}).get(triodion_key, {})
            text_key = logic_entry.get("text_key") or logic_entry.get("variables", {}).get("text_key")

            tri_slugs: list[str] = []
            for raw_tk in (triodion_key, text_key):
                if not raw_tk:
                    continue
                s = str(raw_tk)
                if s.startswith("triodion."):
                    s = s[len("triodion."):]
                for cand_s in (
                    s,
                    re.sub(r"^sunday_of_the_", "", s).replace("_and_", "_"),
                    re.sub(r"^sunday_", "", s),
                    f"{re.sub(r'^sunday_', '', s)}_sunday" if s.startswith("sunday_") else None,
                ):
                    if cand_s and cand_s not in tri_slugs:
                        tri_slugs.append(cand_s)

            tri_slot_map = {
                "stichera_triodion": ("vespers.stichera_lord_i_call", "vespers.stichera_vespers"),
                "aposticha_triodion": ("vespers.stichera_aposticha", "vespers.aposticha"),
                "canon_triodion": ("matins.canon",),
                "exapostilarion_triodion": ("matins.exapostilarion",),
                "stichera_praises_triodion": ("matins.stichera_praises",),
                "sessional_triodion": ("matins.sessional", "matins.sessionals"),
            }
            if ref_key in tri_slot_map and tri_slugs:
                tri_cands = [
                    f"triodion.{slug}.{sub_slot}"
                    for slug in tri_slugs
                    for sub_slot in tri_slot_map[ref_key]
                ]
                for t_ck in tri_cands:
                    res_t = self.get_text(t_ck, logic_requirement=logic_requirement, context=context)
                    if isinstance(res_t, Mapping) and not res_t.get("is_missing"):
                        res_t.setdefault("id", t_ck)
                        return res_t

            root = None
            if text_key:
                root = (
                    (self.primary_db.get(text_key) if hasattr(self, "primary_db") and self.primary_db is not None else None)
                    or (self.backup_db.get(text_key) if hasattr(self, "backup_db") and self.backup_db else None)
                    or self.text_db.get(text_key)
                )

            if root:
                def get_triodion_content(service_prefix, section_prefix):
                    service_key = self._find_fuzzy_key(root, service_prefix)
                    if service_key:
                        section_key = self._find_fuzzy_key(root[service_key], section_prefix)
                        if section_key:
                            return root[service_key][section_key]
                    return None

                result = None
                if ref_key == "stichera_triodion":
                    result = get_triodion_content("saturday_vespers", "stichera_at_o_lord")
                elif ref_key == "aposticha_triodion":
                    result = get_triodion_content("saturday_vespers", "aposticha")
                elif ref_key == "canon_triodion":
                    result = get_triodion_content("sunday_matins", "ode_9")
                elif ref_key == "exapostilarion_triodion":
                    result = get_triodion_content("sunday_matins", "exapostilarion")
                elif ref_key == "stichera_praises_triodion":
                    result = get_triodion_content("sunday_matins", "stichera_at_the_praises")
                elif ref_key == "sessional_triodion":
                    result = get_triodion_content("sunday_matins", "sessional")

                if result is not None:
                    fallback_tri_id = (
                        f"triodion.{tri_slugs[0]}.{tri_slot_map[ref_key][0]}"
                        if (tri_slugs and ref_key in tri_slot_map)
                        else ref_key
                    )
                    if isinstance(result, (list, tuple)):
                        return {"id": fallback_tri_id, "content": "\n\n".join(result), "title": "Triodion Prop"}
                    if isinstance(result, str):
                        return {"id": fallback_tri_id, "content": result, "title": "Triodion Prop"}
                    if isinstance(result, Mapping):
                        out_tri = copy.deepcopy(result)
                        out_tri.setdefault("id", fallback_tri_id)
                        return out_tri
                    return result

        # Menaion Mapping (supports both menaion.0908 and menaion.09_08 base keys)
        menaion_key = context.get("menaion_key")
        if menaion_key:
            men_bases = [menaion_key]
            m_mk = re.match(r"^menaion\.(\d{2})_?(\d{2})$", str(menaion_key))
            if m_mk:
                mm, dd = m_mk.groups()
                for b_cand in (f"menaion.{mm}{dd}", f"menaion.{mm}_{dd}"):
                    if b_cand not in men_bases:
                        men_bases.append(b_cand)

            men_suffixes = {
                "stichera_menaion": ("vespers.stichera_lord_i_call",),
                "aposticha_menaion": ("vespers.stichera_aposticha", "vespers.aposticha"),
                "litiya_menaion": ("vespers.stichera_litiya", "vespers.litiya"),
                "sessional_menaion": ("matins.sessional", "matins.sessionals"),
                "exapostilarion_menaion": ("matins.exapostilarion",),
                "stichera_praises_menaion": ("matins.stichera_praises",),
                "canon_menaion": ("matins.canon",),
            }.get(ref_key)
            if men_suffixes:
                men_cands = [f"{mb}.{sfx}" for mb in men_bases for sfx in men_suffixes]
                return _try_concrete_candidates(men_cands)

        # Pentecostarion Mapping
        pentecostarion_key = context.get("pentecostarion_day_key")
        if pentecostarion_key:
            p_base = (
                pentecostarion_key
                if str(pentecostarion_key).startswith("pentecostarion.")
                else f"pentecostarion.{pentecostarion_key}"
            )
            mapping.update({
                "stichera_pentecostarion": [
                    f"{p_base}.vespers.stichera_lord_i_call",
                    f"{pentecostarion_key}.sat_vespers.stichera_vespers",
                ],
                "aposticha_pentecostarion": [
                    f"{p_base}.vespers.stichera_aposticha",
                    f"{p_base}.vespers.aposticha",
                    f"{pentecostarion_key}.sat_vespers.aposticha",
                ],
                "sessional_pentecostarion": [
                    f"{p_base}.matins.sessional",
                    f"{pentecostarion_key}.sun_matins.sessional",
                ],
                "canon_pentecostarion": [
                    f"{p_base}.matins.canon",
                    f"{pentecostarion_key}.sun_matins.canon",
                ],
                "exapostilarion_pentecostarion": [
                    f"{p_base}.matins.exapostilarion",
                    f"{pentecostarion_key}.sun_matins.exapostilarion",
                ],
                "stichera_praises_pentecostarion": [
                    f"{p_base}.matins.stichera_praises",
                    f"{pentecostarion_key}.sun_matins.stichera_praises",
                ],
            })

        # Special Logic Keys
        if ref_key == "vespers_readings_logic":
            if context.get("pentecostarion_day_key") == "thomas_sunday":
                return {"title": "Readings", "content": "Prokimenon (Saturday). There are no readings."}

        if ref_key in mapping:
            return _try_concrete_candidates(mapping[ref_key])

        # Assets Map Fallback Check
        if hasattr(self, "assets_map") and self.assets_map:
            for domain, domain_data in self.assets_map.get("asset_domains", {}).items():
                domain_map = domain_data.get("map", {})
                if ref_key in domain_map:
                    mapped_path = domain_map[ref_key]
                    if domain == "menaion":
                        parts = mapped_path.split("/")
                        if len(parts) >= 3:
                            month = parts[0]
                            day = parts[1]
                            filename = parts[2].replace(".json", "")
                            section = "vespers" if filename in ("litiya", "stichera_vespers", "stichera_vespers_great", "aposticha") else "matins"
                            concrete_key = f"menaion.{month}{day}.{section}.{filename}"
                            exists = (
                                (hasattr(self, "primary_db") and self.primary_db is not None and concrete_key in self.primary_db)
                                or (hasattr(self, "backup_db") and self.backup_db and concrete_key in self.backup_db)
                                or concrete_key in self.text_db
                            )
                            if exists:
                                return _try_concrete_candidates([concrete_key])

        return None


    def _load_menaion_files(self):
        if not os.path.exists(self.json_db): return
        
        # 1. Load common logic files
        files = sorted([f for f in os.listdir(self.json_db) if f.startswith("02b_") and "index" not in f])
        for f in files:
            data = self._load_json(os.path.join(self.json_db, f))
            if "month_settings" in data:
                self.menaion_logic[data["month_settings"]["month_id"]] = data["month_settings"]
                
        # 2. Load version-specific logic overrides (deep merge by month_id)
        version_id = getattr(self, "version_id", None)
        if version_id:
            version_dir = os.path.join(self.json_db, version_id)
            if os.path.exists(version_dir):
                version_files = sorted([f for f in os.listdir(version_dir) if f.startswith("02b_") and "index" not in f])
                for f in version_files:
                    data = self._load_json(os.path.join(version_dir, f))
                    if "month_settings" in data:
                        month_id = data["month_settings"]["month_id"]
                        if month_id in self.menaion_logic:
                            # Merge days
                            if "days" in data["month_settings"]:
                                if "days" not in self.menaion_logic[month_id]:
                                    self.menaion_logic[month_id]["days"] = {}
                                self.menaion_logic[month_id]["days"].update(data["month_settings"]["days"])
                            # Merge floating rules
                            if "floating_rules" in data["month_settings"]:
                                if "floating_rules" not in self.menaion_logic[month_id]:
                                    self.menaion_logic[month_id]["floating_rules"] = {}
                                self.menaion_logic[month_id]["floating_rules"].update(data["month_settings"]["floating_rules"])
                        else:
                            self.menaion_logic[month_id] = data["month_settings"]


class TextDB:
    """
    Convenience wrapper providing TextDB access using the Ruthenian Engine.
    """
    def __new__(cls, *args, **kwargs):
        from engine import RuthenianEngine
        return RuthenianEngine(*args, **kwargs)

