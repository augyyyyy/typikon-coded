import glob
import json
from datetime import date, timedelta
from pathlib import Path

from ruthenian_engine import RuthenianEngine


def _oracle_julian_pascha(year: int) -> date:
    """Self-contained Meeus Julian Easter algorithm converted to proleptic Gregorian date."""
    a = year % 4
    b = year % 7
    c = year % 19
    d = (19 * c + 15) % 30
    e = (2 * a + 4 * b - d + 34) % 7
    month = (d + e + 114) // 31
    day = ((d + e + 114) % 31) + 1
    julian_delta = (year // 100) - (year // 400) - 2
    return date(year, month, day) + timedelta(days=julian_delta)


def test_calculate_pascha_dynamic_julian_delta_1583_to_2200():
    eng = RuthenianEngine(paschalion="julian")
    for yr in (1583, 1600, 1699, 1700, 1799, 1800, 1899, 1900, 2000, 2026, 2099, 2100, 2199, 2200):
        expected = _oracle_julian_pascha(yr)
        assert eng.calculate_pascha(yr) == expected, f"Julian Pascha mismatch for {yr}"
        assert isinstance(eng.calculate_pascha(yr), date)


def test_resolver_registry_splits_colliding_structure_ids():
    eng = RuthenianEngine()
    reg = eng.resolver_registry
    assert hasattr(reg, "scoped_registry")
    # Colliding structure_standard across 01a (Hour 1) and 01e (Typika) must be distinct entries
    assert ("01a_struct_hour_1.json", "structure_standard") in reg.scoped_registry
    assert ("01e_struct_typika.json", "structure_standard") in reg.scoped_registry
    assert ("01j_struct_liturgy.json", "liturgy_presanctified") in reg.scoped_registry
    assert ("01l_struct_presanctified.json", "liturgy_presanctified") in reg.scoped_registry
    assert ("01h_struct_vespers.json", "structure_suppressed") in reg.scoped_registry
    assert ("01j_struct_liturgy.json", "structure_suppressed") in reg.scoped_registry
    # Scoped lookup must permit each file's own resolvers and reject cross-file leaks
    assert reg.is_allowed("structure_standard", "resolve_hours_collision", structure_file="01a_struct_hour_1.json")
    assert not reg.is_allowed("structure_standard", "resolve_beatitudes", structure_file="01a_struct_hour_1.json")
    assert reg.is_allowed("structure_standard", "resolve_beatitudes", structure_file="01e_struct_typika.json")
    assert reg.is_allowed("liturgy_presanctified", "resolve_presanctified_readings", structure_file="01l_struct_presanctified.json")
    assert reg.is_allowed("liturgy_presanctified", "resolve_lenten_prokeimenon", structure_file="01j_struct_liturgy.json")


def test_01a_to_01n_ref_keys_have_zero_raw_missing_placeholders():
    eng = RuthenianEngine()
    refs = set()

    def walk(obj):
        if isinstance(obj, dict):
            if "ref_key" in obj and obj.get("type") != "component_ref":
                refs.add(obj["ref_key"])
            for v in obj.values():
                walk(v)
        elif isinstance(obj, list):
            for v in obj:
                walk(v)

    for p in sorted(glob.glob("json_db/01*_struct_*.json")):
        walk(json.loads(Path(p).read_text(encoding="utf-8")))

    raw_missing = []
    sgc04_gaps = []
    for k in sorted(refs):
        res = eng.get_text(k)
        src = res.get("source") if isinstance(res, dict) else ""
        content = (res.get("content") or "") if isinstance(res, dict) else str(res)
        if src == "SGC-04 Canonical Gap":
            sgc04_gaps.append(k)
        elif src == "System Logic" or res.get("is_missing") or "[MISSING" in content:
            raw_missing.append((k, src, content[:80]))

    assert not raw_missing, f"Unresolved non-SGC04 ref_keys in 01a..01n: {raw_missing}"
    assert len(sgc04_gaps) == 7, f"Expected 7 typed SGC-04 gaps, got {len(sgc04_gaps)}: {sgc04_gaps}"


def test_index_to_master_collation_and_royal_doors_fpc_hydration():
    eng = RuthenianEngine()
    # INDEX_TO_MASTER collation lookup must return non-empty rationale for an attested Shard 01 entry
    rationale = eng._load_shard_entry_collation(
        "ORDINARIUM_PRIMITIVES", "HOR-COMMON-ALL_OFFICES-ORDINARY-INVITATORY_3X"
    )
    assert rationale, "Expected non-empty adjudication_rationale from INDEX_TO_MASTER shard"

    # At least 635 genuine Royal Doors keys hydrated from FPC
    rd_count = 0
    for p in sorted(glob.glob("Data/Service Books/Recensions/Royal Doors/JSON/assets/text_*.json")):
        jd = json.loads(Path(p).read_text(encoding="utf-8"))
        for v in jd.values():
            if isinstance(v, dict) and v.get("source") == "Royal Doors":
                rd_count += 1
    assert rd_count >= 635, f"Expected >= 635 Royal Doors hydrated keys, got {rd_count}"
