import json
from pathlib import Path

from ruthenian_engine import RuthenianEngine

REPO_ROOT = Path(__file__).resolve().parents[2]
RD_JSON_DIR = REPO_ROOT / "Data" / "Service Books" / "Recensions" / "Royal Doors" / "JSON"
RD_ASSETS_DIR = RD_JSON_DIR / "assets"
MANIFEST_PATH = RD_JSON_DIR / "_asset_coverage_manifest.json"


def test_royal_doors_asset_coverage_manifest_parity():
    """Verify _asset_coverage_manifest.json matches all 15 Royal Doors asset files and lists only genuinely {} files."""
    assert MANIFEST_PATH.is_file(), f"Missing coverage manifest: {MANIFEST_PATH}"
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    disk_files = sorted(RD_ASSETS_DIR.glob("*.json"))
    assert len(disk_files) == 15, f"Expected 15 JSON files in {RD_ASSETS_DIR}, found {len(disk_files)}"

    actual_empty = set()
    manifest_assets = manifest.get("assets") or {}
    assert set(manifest_assets.keys()) == {p.name for p in disk_files}

    for p in disk_files:
        data = json.loads(p.read_text(encoding="utf-8"))
        assert isinstance(data, dict)
        total_keys = len(data)
        content_keys = len([k for k in data if k != "file_metadata"])
        entry = manifest_assets[p.name]
        assert entry["total_keys"] == total_keys, f"total_keys mismatch for {p.name}"
        assert entry["content_keys"] == content_keys, f"content_keys mismatch for {p.name}"
        assert entry.get("provenance"), f"Missing provenance for {p.name}"
        if total_keys == 0:
            actual_empty.add(p.name)
            assert entry["status"] == "documented_source_absent"
        else:
            assert entry["status"] == "hydrated"

    documented_absent = set(manifest.get("documented_absent_assets") or [])
    assert documented_absent == actual_empty, (
        f"documented_absent_assets mismatch: manifest={sorted(documented_absent)} vs disk={sorted(actual_empty)}"
    )
    assert manifest.get("total_asset_files") == len(disk_files)
    assert manifest.get("documented_absent_count") == len(actual_empty)
    assert manifest.get("hydrated_asset_count") == len(disk_files) - len(actual_empty)


def test_royal_doors_loader_fallback_and_triodion_hydration():
    """Verify RuthenianEngine loads {} Royal Doors shards cleanly, falls back to Stamford, and resolves hydrated Triodion."""
    eng = RuthenianEngine(version="royal_doors")
    rd_shards = eng.recension_book_shards.get("royal_doors") or {}

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    for absent_fname in manifest["documented_absent_assets"]:
        book_key = absent_fname.replace("text_", "").replace(".json", "")
        assert book_key in rd_shards, f"Expected {book_key} in recension_book_shards['royal_doors']"
        assert rd_shards[book_key]["count"] == 0

    assert rd_shards["lenten_triodion"]["count"] > 0
    assert rd_shards["floral_triodion"]["count"] > 0
    assert "sunday_of_the_publican_and_pharisee" in eng.royal_doors_db
    assert "lazarus_saturday" in eng.royal_doors_db

    # Verify fallback to Stamford for source-absent Royal Doors domains (Horologion, Eothinon, Theotokia, Weekdays)
    for fallback_key in (
        "horologion.vespers.psalm_103",
        "eothinon.1.gospel",
        "theotokion.tone_1.resurrectional",
        "weekday.monday.troparion",
    ):
        res = eng.get_text(fallback_key)
        assert isinstance(res, dict) and not res.get("is_missing"), f"Fallback failed for {fallback_key}: {res}"
        assert (res.get("content") or "").strip(), f"Empty fallback content for {fallback_key}"

    # Verify nested Triodion resolution via Royal Doors primary_db
    res_tri = eng._resolve_variable_ref(
        "stichera_triodion",
        {"triodion_day_key": "sunday_publican_pharisee", "tone": 1},
    )
    assert isinstance(res_tri, dict) and not res_tri.get("is_missing")
    assert (res_tri.get("content") or "").strip()
