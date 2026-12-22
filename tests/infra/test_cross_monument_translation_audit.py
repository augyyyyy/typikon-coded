"""
Deterministic unit & regression tests for scripts/audit_cross_monument_translation.py.
Covers 5-language normalization, S1..S4 drift detection (including S4_ADJACENT_SHIFT_PROOF),
root-cause classification, universal_corpus_extractor.py forensic anchors, and full-population
audit deliverable invariants across all 41+ non-2010_lviv_typikon monuments.
"""

from __future__ import annotations

import json
from pathlib import Path

from scripts.audit_cross_monument_translation import (
    DEFAULT_HANDOFF_MD,
    DEFAULT_OUTPUT_JSON,
    DEFAULT_OUTPUT_MD,
    classify_monument_root_cause,
    detect_adjacent_shifts,
    inspect_extractor_root_causes,
    normalize_source_text,
    score_bilingual_pair,
)


def test_five_language_normalization() -> None:
    # Church Slavonic: combining accents, superscript, old Cyrillic, titlo
    cu_norm = normalize_source_text("Пѣ́снь а҃, гл҃асъ д҃. Бцⷣа и Гдⷭ҇ь Іису́съ Хрⷭ҇то́съ", "cu")
    assert "песн" in cu_norm
    assert "глас" in cu_norm
    assert "богородиц" in cu_norm or "бца" in cu_norm

    # Polytonic Greek -> monotonic lowercase
    grc_norm = normalize_source_text("Εἰς τὸν Ὄρθρον, Ἦχος δʹ, Θεοτοκίον, Εἱρμός", "grc")
    assert "ορθρον" in grc_norm
    assert "ηχος" in grc_norm
    assert "θεοτοκιον" in grc_norm
    assert "ειρμος" in grc_norm

    # Latin ecclesiastical normalization
    la_norm = normalize_source_text("Synodus Præsulibus & Episcopis in Ecclesiæ Liturgia", "la")
    assert "synodus" in la_norm
    assert "praesulibus" in la_norm
    assert "episcopis" in la_norm
    assert "ecclesiae" in la_norm

    # Ukrainian & Russian lowercase + accent strip
    uk_norm = normalize_source_text("На Вечірні співаємо Стихири на Господи, взиваю", "uk")
    assert "вечірні" in uk_norm and "стихири" in uk_norm


def test_clean_pairs_zero_false_positives() -> None:
    clean_units = [
        {
            "physical_unit_id": "U1",
            "alignment_method": "NW_DIRECT",
            "source_text": "На Вечерни поемъ стихиры на Господи воззвахъ, гласъ 1.",
            "english_text": "At Vespers we sing the stichera at Lord, I have cried, Tone 1.",
        },
        {
            "physical_unit_id": "U2",
            "alignment_method": "NW_DIRECT",
            "source_text": "На Утрени поемъ канонъ, песнь 3, ирмосъ и тропари.",
            "english_text": "At Matins we sing the canon, Ode 3, the irmos and troparia.",
        },
        {
            "physical_unit_id": "U3",
            "alignment_method": "NW_DIRECT",
            "source_text": "Слава: кондакъ, и ныне: богородиченъ, потомъ отпустъ.",
            "english_text": "Glory: kontakion, both now: theotokion, then the dismissal.",
        },
        {
            "physical_unit_id": "U4",
            "alignment_method": "NW_DIRECT",
            "source_text": "На Литургии поемъ прокименъ, апостолъ и евангелие.",
            "english_text": "At the Liturgy we sing the prokimenon, the Epistle, and the Gospel.",
        },
    ]
    res = detect_adjacent_shifts(clean_units, lang="cu")
    assert res["unaligned_units"] == 0
    assert res["s1_anchor_mismatch_count"] == 0
    assert res["s2_numeral_mismatch_count"] == 0
    assert res["s4_adjacent_shift_units"] == 0
    assert res["s4_contiguous_runs_ge3"] == 0


def test_s4_adjacent_shift_proof_recovers_plus_one_run() -> None:
    sources = [
        "На Вечерни поемъ стихиры, гласъ 1.",
        "На Утрени читаемъ кафизму 2 и полиелей.",
        "Поемъ канонъ, песнь 3, ирмосъ и катавасию.",
        "Слава: кондакъ 4, и ныне: богородиченъ.",
        "На Литургии прокименъ, апостолъ и евангелие 5.",
        "На Повечерии поемъ псаломъ 6 и отпустъ.",
    ]
    englishes = [
        "At Vespers we sing the stichera, Tone 1.",
        "At Matins we read Kathisma 2 and the Polyeleos.",
        "We sing the Canon, Ode 3, the Irmos and Katavasia.",
        "Glory: Kontakion 4, Both now: Theotokion.",
        "At the Liturgy, Prokimenon, Epistle, and Gospel 5.",
        "At Compline we sing Psalm 6 and the Dismissal.",
    ]
    # Shift English by -1 so src[i] matches eng[i+1] (best_shift_k == +1)
    shifted_units = [
        {
            "physical_unit_id": f"SHIFT_{i}",
            "alignment_method": "NW_DIRECT",
            "source_text": sources[i],
            "english_text": englishes[(i - 1) % len(englishes)],
        }
        for i in range(len(sources))
    ]
    res = detect_adjacent_shifts(shifted_units, lang="cu")
    assert res["s4_adjacent_shift_units"] >= 4
    assert res["s4_contiguous_runs_ge3"] >= 1
    assert res["s4_sample_runs"][0]["shift_k"] == 1


def test_root_cause_classifier() -> None:
    comp_ok = {"eng_to_src_char_ratio": 1.1, "empty_final_md_files": 0, "ai_condensation_hits": 0}
    comp_bad = {"eng_to_src_char_ratio": 0.4, "empty_final_md_files": 0, "ai_condensation_hits": 0}
    drift_high = {"unaligned_pct": 25.0, "s4_adjacent_shift_pct": 8.0, "s4_contiguous_runs_ge3": 5, "any_s123_drift_pct": 30.0}
    drift_low = {"unaligned_pct": 2.0, "s4_adjacent_shift_pct": 1.0, "s4_contiguous_runs_ge3": 0, "any_s123_drift_pct": 5.0}

    assert classify_monument_root_cause(False, comp_ok, None, 1.1) == "UNEXTRACTED"
    assert classify_monument_root_cause(True, comp_bad, drift_high, 1.1) == "NEEDS_UPSTREAM_RETRANSLATION"
    assert classify_monument_root_cause(True, comp_ok, drift_high, 1.1) == "ALIGNER_ONLY_FIX"
    assert classify_monument_root_cause(True, comp_ok, drift_low, 1.1) == "CLEAN_OR_LOW"


def test_extractor_forensic_line_anchors() -> None:
    ef = inspect_extractor_root_causes()
    assert ef["exists"] is True
    anc = ef["verified_line_anchors"]
    assert anc["classify_alignment_anchor"] is not None
    assert anc["align_bilingual_leaf_blocks"] is not None
    assert anc["pair_score"] is not None
    assert anc["heirmos_only_role_tag"] is not None
    assert (anc["windowed_proportional_slice"] is not None) or (anc.get("v51_barrier_aligner") is not None)


def test_generated_audit_deliverables_and_benchmark_invariants() -> None:
    assert DEFAULT_OUTPUT_JSON.exists(), "cross_monument_translation_audit.json must exist"
    assert DEFAULT_OUTPUT_MD.exists(), "cross_monument_translation_audit.md must exist"
    assert DEFAULT_HANDOFF_MD.exists(), "HANDOFF_20261221_UNIVERSAL_EXTRACTOR_V51_ALIGNER_FIX.md must exist"

    data = json.loads(DEFAULT_OUTPUT_JSON.read_text(encoding="utf-8"))
    assert data["audit_mode"] == "STRICT_READ_ONLY_ZERO_MUTATION"
    assert data["scope"]["non_2010_lviv_monuments"] >= 41
    assert data["scope"]["benchmark_monument_included"] is True
    assert len(data["sme02_vision_arbitrations"]) >= 4

    # Verify Seam-1 calibration benchmark reproduction for 2010_lviv_typikon
    bench = [m for m in data["monuments"] if m["monument_id"] == "2010_lviv_typikon"]
    assert len(bench) == 1
    assert bench[0]["drift"]["total_units"] == 5829
    assert bench[0]["drift"]["unaligned_units"] == 1119

    # Verify handoff doc contains v5.1.0 contract sections
    handoff_txt = DEFAULT_HANDOFF_MD.read_text(encoding="utf-8")
    assert "v5.1.0" in handoff_txt
    assert "Hard Structural Synchronization Barriers" in handoff_txt
    assert "physical_unit_id_migration_map.json" in handoff_txt
