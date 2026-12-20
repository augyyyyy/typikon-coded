# -*- coding: utf-8 -*-
"""
v10B Fleet Dot-Coordinate Propagation Smoke Tests:
Verifies bidirectional lossless resolution of canonical 5-segment lowercase dot
coordinates (<book>.<locus>.<office>.<section>.<slot> across all 13 canonical books:
men, oct, pen, typ, tri, gmen, irm, lit, hor, trb, psa, aka, syn) and legacy
Typikon Coded 3-segment slot IDs in both `engine.text_db.TextDBMixin` and
`scripts.run_inbox_ingestion` via `../Shared_Lexicon/atomic_corpus/hub_slot_alias_index.json`.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from engine.text_db import CANONICAL_BOOK_PREFIXES_13, TextDBMixin
from scripts import run_inbox_ingestion

REPO_ROOT = Path(__file__).resolve().parent.parent

SAMPLES_13_BOOKS: dict[str, tuple[str, str]] = {
    "men": ("men.1224.royal_hours.ordinary.idiomelon_1", "MEN-1224-ROYAL_HOURS-ORDINARY-IDIOMELON_1"),
    "oct": ("oct.t1.sat_vespers.stichera_lord_i_call.1", "OCT-T1-SAT_VESPERS-STICHERA_LORD_I_CALL-1"),
    "pen": ("pen.canon_pascha.matins.canon_ode_1.1", "PEN-CANON_PASCHA-MATINS-CANON_ODE_1-1"),
    "typ": (
        "typ.typikon.opening_section.ceremonial_action.introductory_material",
        "TYP-TYPIKON-OPENING_SECTION-CEREMONIAL_ACTION-INTRODUCTORY_MATERIAL",
    ),
    "tri": ("tri.lenten_weekday.vespers.stichera_lord_i_call.1", "TRI-LENTEN_WEEKDAY-VESPERS-STICHERA_LORD_I_CALL-1"),
    "gmen": ("gmen.prophet.vespers.stichera_lord_i_call.1", "GMEN-PROPHET-VESPERS-STICHERA_LORD_I_CALL-1"),
    "irm": ("irm.t2.canon_1.ode_7.irmos", "IRM-T2-CANON_1-ODE_7-IRMOS"),
    "lit": ("lit.basil.liturgy.great_litany.chain_002", "LIT-BASIL-LITURGY-GREAT_LITANY-CHAIN_002"),
    "hor": ("hor.daily_office.matins.exapostilarion.1", "HOR-DAILY_OFFICE-MATINS-EXAPOSTILARION-1"),
    "trb": ("trb.water_great.rite.great_litany.chain_005", "TRB-WATER_GREAT-RITE-GREAT_LITANY-CHAIN_005"),
    "psa": ("psa.kathisma_01.stasis_1.psalm.001", "PSA-KATHISMA_01-STASIS_1-PSALM-001"),
    "aka": ("aka.theotokos.service.kontakion.01", "AKA-THEOTOKOS-SERVICE-KONTAKION-01"),
    "syn": (
        "syn.synodal_canons.opening_section.visual_ornament_or_mar.introductory_material",
        "SYN-SYNODAL_CANONS-OPENING_SECTION-VISUAL_ORNAMENT_OR_MAR-INTRODUCTORY_MATERIAL",
    ),
}

LEGACY_3SEG_SAMPLES: list[tuple[str, str, str]] = [
    (
        "tone_1.sat_vespers.stichera_lord_i_call_1",
        "OCT-T1-SAT_VESPERS-STICHERA_LORD_I_CALL-1",
        "oct.t1.sat_vespers.stichera_lord_i_call.1",
    ),
    (
        "tone_2.sat_vespers.stichera_lord_i_call_1",
        "OCT-T2-SAT_VESPERS-STICHERA_LORD_I_CALL-1",
        "oct.t2.sat_vespers.stichera_lord_i_call.1",
    ),
    (
        "tone_4.thu_matins.stichera_aposticha_1",
        "OCT-T4-THU_MATINS-STICHERA_APOSTICHA-1",
        "oct.t4.thu_matins.stichera_aposticha.1",
    ),
]


class _DummyTextDB(TextDBMixin):
    def __init__(self) -> None:
        self.base_dir = str(REPO_ROOT)
        self.version_id = "royal_doors"
        self.version_map = {}
        self._load_atomic_corpus()


@pytest.fixture(scope="module")
def text_db() -> _DummyTextDB:
    return _DummyTextDB()


def test_canonical_13_book_prefixes_bidirectional_text_db(text_db: _DummyTextDB) -> None:
    assert set(SAMPLES_13_BOOKS.keys()) == set(CANONICAL_BOOK_PREFIXES_13)
    for book, (dot_5seg, expected_sid) in SAMPLES_13_BOOKS.items():
        fwd = text_db.resolve_slot_alias_bidirectional(dot_5seg)
        assert fwd["resolved"] is True
        assert fwd["canonical_structural_id"] == expected_sid
        assert fwd["canonical_dot_5seg"] == dot_5seg
        assert fwd["book_prefix"] == book

        rev = text_db.resolve_slot_alias_bidirectional(expected_sid)
        assert rev["resolved"] is True
        assert rev["canonical_structural_id"] == expected_sid
        assert rev["canonical_dot_5seg"] == dot_5seg
        assert rev["book_prefix"] == book
        assert text_db.normalize_dot_coordinate(expected_sid) == dot_5seg
        assert text_db.resolve_canonical_structural_id(dot_5seg) == expected_sid


def test_legacy_3seg_bidirectional_text_db(text_db: _DummyTextDB) -> None:
    for legacy_3seg, expected_sid, expected_dot5 in LEGACY_3SEG_SAMPLES:
        res_leg = text_db.resolve_slot_alias_bidirectional(legacy_3seg)
        assert res_leg["resolved"] is True
        assert res_leg["canonical_structural_id"] == expected_sid
        assert res_leg["canonical_dot_5seg"] == expected_dot5
        assert legacy_3seg in res_leg["legacy_3seg_ids"]
        assert text_db.normalize_dot_coordinate(legacy_3seg) == expected_dot5

        res_sid = text_db.resolve_slot_alias_bidirectional(expected_sid)
        assert legacy_3seg in res_sid["legacy_3seg_ids"]
        assert res_sid["canonical_dot_5seg"] == expected_dot5

        atom = text_db._resolve_from_atomic_corpus(expected_dot5, "royal_doors")
        assert atom is not None
        assert atom["structural_id"] == expected_sid


def test_run_inbox_ingestion_bidirectional_13_books_and_legacy() -> None:
    for book, (dot_5seg, expected_sid) in SAMPLES_13_BOOKS.items():
        fwd = run_inbox_ingestion.resolve_slot_coordinate_bidirectional(dot_5seg)
        assert fwd["resolved"] is True
        assert fwd["canonical_structural_id"] == expected_sid
        assert fwd["canonical_dot_5seg"] == dot_5seg
        assert fwd["book_prefix"] == book

        assert run_inbox_ingestion.normalize_slot_coordinate(expected_sid) == dot_5seg
        assert run_inbox_ingestion.resolve_canonical_structural_id(dot_5seg) == expected_sid

    for legacy_3seg, expected_sid, expected_dot5 in LEGACY_3SEG_SAMPLES:
        res = run_inbox_ingestion.resolve_slot_coordinate_bidirectional(legacy_3seg)
        assert res["resolved"] is True
        assert res["canonical_structural_id"] == expected_sid
        assert res["canonical_dot_5seg"] == expected_dot5
        assert legacy_3seg in res["legacy_3seg_ids"]
