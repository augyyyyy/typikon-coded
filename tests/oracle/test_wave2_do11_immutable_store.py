# -*- coding: utf-8 -*-
"""
Wave 2 Stage 5 (DO-10 / DO-11 & Locked Decisions G2 / G3) Verification Suite.

Verifies:
- G3 (ImmutableCorpusStore hybrid freezing depth):
  1. All STANDALONE_GIT_TRACKED corpus/calendar/logic dicts are recursively deep-frozen
     (MappingProxyType / tuple) so top-level and nested post-__init__ mutations raise TypeError.
  2. Multi-config cached RuthenianEngine instances share identical frozen objects via
     the process-singleton ImmutableCorpusStore without memory duplication.
  3. Opt-in atomic_corpus_db / atomic_corpus_aliases (load_atomic_corpus=True) are
     frozen at top-level MappingProxyType (raising TypeError on top-level mutation)
     without recursively deep-freezing 83k+ nested entry records.
  4. Clean-process multi-config standalone PeakWorkingSet <= 450 MB.
- G2 (DO-09 cosmetic sanitizer replacement):
  1. Never silently drops `.json` or `.txt:l` lines; records them in _last_unresolved_refs.
  2. Never silently rewrites raw DB keys or snake_case identifiers; records them in
     _last_unresolved_refs and renders `[UNRESOLVED_REF: <key>]` in strict_corpus_mode=True
     or humanized label + `[ref-warning]` in default parish mode.
  3. Preserves canonical Tone Roman numerals (`Tone_4` -> `Tone IV`) and explicit
     `[TYPED_CORPUS_GAP: ...]` badges with zero false unresolved_refs.
- DO-10 (Hygiene):
  1. Duplicate dashboard annual_pattern_analysis_2026.json removed while canonical
     json_db/almanac/annual_pattern_analysis_2026.json remains intact.
  2. requirements.txt has zero unused requests/python-dotenv entries.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from types import MappingProxyType

import pytest

from engine.immutable_store import freeze_nested, freeze_top_level, get_corpus_store, thaw_to_plain
from ruthenian_engine import RuthenianEngine

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_g3_freeze_nested_and_top_level_primitives():
    sample = {
        "a": {"b": [1, {"c": "x"}]},
        "tags": {"one", "two"},
    }
    frozen = freeze_nested(sample)
    assert isinstance(frozen, MappingProxyType)
    assert isinstance(frozen["a"], MappingProxyType)
    assert isinstance(frozen["a"]["b"], tuple)
    assert isinstance(frozen["a"]["b"][1], MappingProxyType)
    assert isinstance(frozen["tags"], frozenset)

    with pytest.raises(TypeError):
        frozen["new"] = 1
    with pytest.raises(TypeError):
        frozen["a"]["b"] = ()
    with pytest.raises(TypeError):
        frozen["a"]["b"][1]["c"] = "mutated"

    thawed = thaw_to_plain(frozen)
    assert isinstance(thawed, dict)
    assert isinstance(thawed["a"]["b"], list)
    assert thawed["a"]["b"][1]["c"] == "x"

    top_only = freeze_top_level({"k": {"nested": 1}})
    assert isinstance(top_only, MappingProxyType)
    assert isinstance(top_only["k"], dict)
    with pytest.raises(TypeError):
        top_only["k2"] = {}


def test_g3_standalone_stores_deep_frozen_and_shared_across_configs():
    eng_greg = RuthenianEngine(
        base_dir=str(REPO_ROOT),
        version="royal_doors",
        paschalion="gregorian",
        calendar_regime="typikon_2010",
        load_atomic_corpus=False,
    )
    eng_jul = RuthenianEngine(
        base_dir=str(REPO_ROOT),
        version="royal_doors",
        paschalion="julian",
        calendar_regime="typikon_2010",
        strict_corpus_mode=True,
        load_atomic_corpus=False,
    )
    eng_ugcc = RuthenianEngine(
        base_dir=str(REPO_ROOT),
        version="stamford_2014",
        paschalion="gregorian",
        calendar_regime="ugcc_official",
        load_atomic_corpus=False,
    )

    assert eng_greg.corpus_mode == "STANDALONE_GIT_TRACKED"
    assert eng_jul.corpus_mode == "STANDALONE_GIT_TRACKED"

    # Shared identity across multi-config instances via process-singleton ImmutableCorpusStore
    assert eng_greg.royal_doors_db is eng_jul.royal_doors_db
    assert eng_greg.royal_doors_db is eng_ugcc.royal_doors_db
    assert eng_greg.stamford_db is eng_ugcc.stamford_db
    assert eng_greg.general_cases is eng_jul.general_cases
    assert eng_greg.general_cases is eng_ugcc.general_cases
    assert eng_greg.dolnytsky_movable is eng_ugcc.dolnytsky_movable
    assert eng_greg.dolnytsky_fixed is eng_jul.dolnytsky_fixed
    # Distinct regimes stay distinct frozen objects
    assert eng_greg.dolnytsky_fixed is not eng_ugcc.dolnytsky_fixed

    # Top-level and nested mutations MUST raise TypeError
    for store_name in (
        "royal_doors_db",
        "stamford_db",
        "general_menaion_db",
        "dolnytsky_fixed",
        "dolnytsky_movable",
        "katavasia_seasons",
        "general_cases",
        "collision_db",
        "components",
        "menaion_logic",
    ):
        store_obj = getattr(eng_greg, store_name)
        assert isinstance(store_obj, MappingProxyType), f"{store_name} is not MappingProxyType"
        with pytest.raises(TypeError):
            store_obj["__illegal_mutation__"] = "boom"

    # Nested dict mutation inside dolnytsky_fixed and royal_doors_db MUST raise TypeError
    first_cal_key = next(iter(eng_greg.dolnytsky_fixed))
    nested_cal = eng_greg.dolnytsky_fixed[first_cal_key]
    assert isinstance(nested_cal, MappingProxyType)
    with pytest.raises(TypeError):
        nested_cal["__illegal_nested__"] = True

    first_rd_key = next(
        k for k, v in eng_greg.royal_doors_db.items() if isinstance(v, MappingProxyType)
    )
    with pytest.raises(TypeError):
        eng_greg.royal_doors_db[first_rd_key]["__illegal_nested__"] = "nope"

    # daily_cycle is deeply frozen (tuple of MappingProxyType)
    assert isinstance(eng_greg.daily_cycle, tuple)
    assert isinstance(eng_greg.daily_cycle[0], MappingProxyType)
    with pytest.raises(TypeError):
        eng_greg.daily_cycle[0]["name"] = "Mutated"

    stats = get_corpus_store().stats()
    assert stats["standalone_bundles"] >= 1
    assert stats["calendar_fixed"] >= 2


def test_g3_atomic_corpus_top_level_frozen_when_opted_in():
    shared_corpus_dir = REPO_ROOT.parent / "Shared_Lexicon" / "atomic_corpus"
    has_local_corpus = (
        (shared_corpus_dir / "00_core_primitives_index.json").exists()
        or (shared_corpus_dir / "master_liturgical_corpus.json").exists()
    )
    if not has_local_corpus:
        pytest.skip("Local Shared_Lexicon/atomic_corpus not mounted in this environment.")

    eng1 = RuthenianEngine(base_dir=str(REPO_ROOT), load_atomic_corpus=True)
    eng2 = RuthenianEngine(base_dir=str(REPO_ROOT), paschalion="julian", load_atomic_corpus=True)

    assert eng1.corpus_mode == "FULL_LOCAL_CORPUS"
    assert len(eng1.atomic_corpus_db) > 0
    assert isinstance(eng1.atomic_corpus_db, MappingProxyType)
    assert isinstance(eng1.atomic_corpus_aliases, MappingProxyType)
    assert eng1.atomic_corpus_db is eng2.atomic_corpus_db
    assert eng1.atomic_corpus_aliases is eng2.atomic_corpus_aliases

    # Top-level mutation blocked
    with pytest.raises(TypeError):
        eng1.atomic_corpus_db["__illegal_top_level__"] = {}
    with pytest.raises(TypeError):
        eng1.atomic_corpus_aliases["__illegal_alias__"] = "x"

    # Hybrid depth check: nested entry records stay plain dicts (top-level freeze only)
    sample_entry = next(iter(eng1.atomic_corpus_db.values()))
    assert isinstance(sample_entry, dict)


def test_g3_clean_process_multi_config_peak_working_set_under_450_mb():
    probe = (
        "import ctypes, json, os\n"
        "from ctypes import wintypes\n"
        "from ruthenian_engine import RuthenianEngine\n"
        "engines = [\n"
        "    RuthenianEngine(base_dir='.', version='royal_doors', paschalion='gregorian', calendar_regime='typikon_2010', load_atomic_corpus=False),\n"
        "    RuthenianEngine(base_dir='.', version='royal_doors', paschalion='julian', calendar_regime='typikon_2010', strict_corpus_mode=True, load_atomic_corpus=False),\n"
        "    RuthenianEngine(base_dir='.', version='royal_doors', paschalion='gregorian', calendar_regime='ugcc_official', load_atomic_corpus=False),\n"
        "    RuthenianEngine(base_dir='.', version='stamford_2014', paschalion='gregorian', calendar_regime='typikon_2010', load_atomic_corpus=False),\n"
        "]\n"
        "shared = all(e.royal_doors_db is engines[0].royal_doors_db for e in engines)\n"
        "rss_mb = 0.0\n"
        "if os.name == 'nt':\n"
        "    class PMC(ctypes.Structure):\n"
        "        _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD),\n"
        "            ('PeakWorkingSetSize', ctypes.c_size_t), ('WorkingSetSize', ctypes.c_size_t),\n"
        "            ('QuotaPeakPagedPoolUsage', ctypes.c_size_t), ('QuotaPagedPoolUsage', ctypes.c_size_t),\n"
        "            ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t), ('QuotaNonPagedPoolUsage', ctypes.c_size_t),\n"
        "            ('PagefileUsage', ctypes.c_size_t), ('PeakPagefileUsage', ctypes.c_size_t)]\n"
        "    k32 = ctypes.WinDLL('kernel32', use_last_error=True)\n"
        "    k32.GetCurrentProcess.restype = wintypes.HANDLE\n"
        "    psapi = ctypes.WinDLL('psapi', use_last_error=True)\n"
        "    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]\n"
        "    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL\n"
        "    c = PMC(); c.cb = ctypes.sizeof(c)\n"
        "    if psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(c), c.cb):\n"
        "        rss_mb = round(c.PeakWorkingSetSize / (1024 * 1024), 2)\n"
        "print('__MEM_JSON__' + json.dumps({'peak_rss_mb': rss_mb, 'shared': shared}))\n"
    )
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO_ROOT)
    proc = subprocess.run(
        [sys.executable, "-c", probe],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        timeout=60,
    )
    payload = None
    for line in proc.stdout.splitlines():
        if line.startswith("__MEM_JSON__"):
            payload = json.loads(line[len("__MEM_JSON__"):])
    assert payload is not None, f"Missing __MEM_JSON__ marker in stdout: {proc.stdout}"
    assert payload["shared"] is True
    assert 0 < payload["peak_rss_mb"] <= 450.0, (
        f"Multi-config PeakWorkingSet {payload['peak_rss_mb']} MB exceeded 450 MB ceiling"
    )


def test_g2_cosmetic_sanitizer_never_drops_or_silently_rewrites():
    sample_raw = "\n".join([
        "Tone_4 Resurrection Troparion",
        "Ref leak from json_db/01i_struct_matins.json and source.txt:l42",
        "Missing DB key: menaion.oct_01.aposticha_1",
        "Missing internal key: Eothinon_1_theotokion",
        "Valid badge: [TYPED_CORPUS_GAP: octoechos.tone1.missing_key]",
    ])

    eng_parish = RuthenianEngine(
        base_dir=str(REPO_ROOT),
        strict_corpus_mode=False,
        load_atomic_corpus=False,
    )
    parish_out = eng_parish._sanitize_digest_output(sample_raw)
    assert "Tone IV Resurrection Troparion" in parish_out
    # Line containing .json/.txt:l MUST NOT be dropped
    assert "Ref leak from" in parish_out
    assert "[ref-warning]" in parish_out
    assert "[TYPED_CORPUS_GAP: octoechos.tone1.missing_key]" in parish_out
    kinds_parish = {r["kind"] for r in eng_parish._last_unresolved_refs}
    assert {"file_path", "db_key", "internal_key"}.issubset(kinds_parish)
    raws_parish = {r["raw"] for r in eng_parish._last_unresolved_refs}
    assert "menaion.oct_01.aposticha_1" in raws_parish
    assert "Eothinon_1_theotokion" in raws_parish
    assert "octoechos.tone1.missing_key" not in raws_parish

    eng_strict = RuthenianEngine(
        base_dir=str(REPO_ROOT),
        strict_corpus_mode=True,
        load_atomic_corpus=False,
    )
    strict_out = eng_strict._sanitize_digest_output(sample_raw)
    assert "[UNRESOLVED_REF: json_db/01i_struct_matins.json]" in strict_out
    assert "[UNRESOLVED_REF: source.txt:l42]" in strict_out
    assert "[UNRESOLVED_REF: menaion.oct_01.aposticha_1]" in strict_out
    assert "[UNRESOLVED_REF: Eothinon_1_theotokion]" in strict_out
    assert "[TYPED_CORPUS_GAP: octoechos.tone1.missing_key]" in strict_out
    assert len(eng_strict._last_unresolved_refs) >= 4

    # Clean text produces zero unresolved_refs
    clean_out = eng_strict._sanitize_digest_output("Tone_2 Great Vespers: Lord, I have cried.")
    assert clean_out == "Tone II Great Vespers: Lord, I have cried."
    assert eng_strict._last_unresolved_refs == []


def test_do10_hygiene_duplicate_almanac_and_requirements():
    assert not (REPO_ROOT / "Data" / "prototypes" / "cantor_dashboard" / "annual_pattern_analysis_2026.json").exists()
    assert (REPO_ROOT / "json_db" / "almanac" / "annual_pattern_analysis_2026.json").is_file()

    req_lines = [
        ln.strip().lower()
        for ln in (REPO_ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]
    assert "requests" not in req_lines
    assert "python-dotenv" not in req_lines
