# -*- coding: utf-8 -*-
"""
Wave 3 DO-10 Part A — Full 365-Day Zero-Leak Invariant Suite & Sync CLI Gate.

Sweeps all 365 days of 2026 (2026-01-01 .. 2026-12-31) through
RuthenianEngine(load_atomic_corpus=False) verifying:
- Zero exceptions across all 365 days.
- Zero Heirmos / Heirmoi / Heirmologion leaks (HD-05).
- Zero "Procession to the narthex" Litiya shadow leaks (HD-06).
- Exact HD-04 invariant across all 52 Sundays + 313 weekdays: zero "All-Night Vigil"
  when vigil_profile is False and rank is not [VIGIL]/[LORD]/[MOG]/[THEOTOKOS].
- Zero unresolved placeholder/leak tokens ({{, }}, Tone None, of None, KeyError, Traceback).
- Valid ResolvedDayAST v1.0.0 on every single day (non-empty sections, valid
  service_combination, valid katavasia_policy, valid ode_interludes with ode_3 & ode_6).
- All 13 synodal override dates + 5 lviv_1899_transfer_to_sunday dates in
  calendar_regime="ugcc_official" produce zero crashes, zero leaks, and valid AST.
- scripts/sync_external_corpora.py --check --json exits 0 with valid JSON schema & 0 errors.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

from engine.ir_schema import RESOLVED_DAY_AST_VERSION, build_resolved_day_ast
from ruthenian_engine import RuthenianEngine

REPO_ROOT = Path(__file__).resolve().parents[2]
SYNC_CLI_PATH = REPO_ROOT / "scripts" / "sync_external_corpora.py"
CALENDAR_TYPIKON_PATH = REPO_ROOT / "json_db" / "calendar_typikon.json"

_LEAK_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("HD05_HEIRMOS", re.compile(r"\bheirm(?:os|oi|ologion)\b", re.IGNORECASE)),
    ("HD06_LITIYA_SHADOW", re.compile(r"Procession to the narthex", re.IGNORECASE)),
    ("UNRESOLVED_OPEN_BRACES", re.compile(r"\{\{")),
    ("UNRESOLVED_CLOSE_BRACES", re.compile(r"\}\}")),
    ("TONE_NONE", re.compile(r"Tone None")),
    ("OF_NONE", re.compile(r"\bof None\b")),
    ("KEY_ERROR", re.compile(r"KeyError")),
    ("TRACEBACK", re.compile(r"Traceback")),
)

_VIGIL_RANK_CODES = frozenset({"[VIGIL]", "[LORD]", "[MOG]", "[THEOTOKOS]"})
_VIGIL_DOLNYTSKY_RANKS = frozenset({"VIGIL", "LORD", "THEOTOKOS"})


def _validate_ast_invariants(
    day: date,
    ctx: dict,
    ast: dict,
    expected_regime: str,
) -> list[str]:
    failures: list[str] = []
    if ast.get("schema_version") != RESOLVED_DAY_AST_VERSION:
        failures.append(f"{day}: bad schema_version={ast.get('schema_version')!r}")
    if ast.get("date") != day.isoformat():
        failures.append(f"{day}: date mismatch ast={ast.get('date')!r}")
    if ast.get("calendar_regime") != expected_regime:
        failures.append(f"{day}: calendar_regime={ast.get('calendar_regime')!r} != {expected_regime!r}")

    sections = ast.get("sections")
    if not isinstance(sections, list) or len(sections) == 0:
        failures.append(f"{day}: empty or missing AST sections")

    combo = ast.get("service_combination")
    if not isinstance(combo, dict) or not str(combo.get("label", "")).strip():
        failures.append(f"{day}: invalid service_combination={combo!r}")
    else:
        if not isinstance(combo.get("is_all_night_vigil"), bool):
            failures.append(f"{day}: service_combination.is_all_night_vigil not bool")
        # HD-04 invariant: vigil_profile is False -> All-Night Vigil only on [VIGIL]/[LORD]/[MOG]/[THEOTOKOS]
        emits_vigil = bool(combo.get("is_all_night_vigil")) or ("All-Night Vigil" in str(combo.get("label", "")))
        rank_code = str(ctx.get("rank_code") or ctx.get("dolnytsky_rank_code") or ctx.get("fixed_rank_code") or "")
        dolnytsky_rank = str(ctx.get("dolnytsky_rank") or "").upper()
        is_allowed_vigil = (rank_code in _VIGIL_RANK_CODES) or (dolnytsky_rank in _VIGIL_DOLNYTSKY_RANKS)
        if emits_vigil and not is_allowed_vigil:
            failures.append(
                f"{day}: HD-04 violation — emitted '{combo.get('label')}' "
                f"with rank_code={rank_code!r}, dolnytsky_rank={dolnytsky_rank!r}, "
                f"period={ctx.get('period')!r}, dow={ctx.get('day_of_week')!r}"
            )

    kat = ast.get("katavasia_policy")
    if not isinstance(kat, dict) or not isinstance(kat.get("appointed"), bool):
        failures.append(f"{day}: invalid katavasia_policy={kat!r}")

    interludes = ast.get("ode_interludes")
    if not isinstance(interludes, dict) or "ode_3" not in interludes or "ode_6" not in interludes:
        failures.append(f"{day}: invalid ode_interludes={interludes!r}")

    return failures


def test_wave3_365_day_2026_zero_leak_and_ast_invariants():
    eng = RuthenianEngine(
        base_dir=str(REPO_ROOT),
        version="royal_doors",
        calendar_regime="typikon_2010",
        load_atomic_corpus=False,
    )
    assert eng.corpus_mode == "STANDALONE_GIT_TRACKED"

    start = date(2026, 1, 1)
    sunday_count = 0
    weekday_count = 0
    failures: list[str] = []

    for offset in range(365):
        day = start + timedelta(days=offset)
        try:
            ctx = eng.get_liturgical_context(day)
            rub = eng.resolve_rubrics(ctx)
            digest = eng.generate_typikon_digest(ctx, rub, mode="full")
            ast = build_resolved_day_ast(
                eng,
                ctx,
                rub,
                digest,
                fasting=eng.resolve_fasting_rule(ctx),
                vestment=eng.resolve_vestment_color(ctx, rub),
                katavasia=eng.resolve_katavasia(ctx),
            )
        except Exception as exc:
            failures.append(f"{day}: EXCEPTION {type(exc).__name__}: {exc}")
            continue

        if ctx.get("day_of_week") == 0:
            sunday_count += 1
        else:
            weekday_count += 1

        if not isinstance(digest, str) or len(digest.strip()) == 0:
            failures.append(f"{day}: empty digest")
            continue

        for label, rx in _LEAK_PATTERNS:
            m = rx.search(digest)
            if m:
                snippet = digest[max(0, m.start() - 35) : min(len(digest), m.end() + 35)].replace("\n", " ")
                failures.append(f"{day}: {label} leak -> {snippet!r}")

        failures.extend(_validate_ast_invariants(day, ctx, ast, expected_regime="typikon_2010"))

    assert sunday_count == 52, f"Expected 52 Sundays in 2026, got {sunday_count}"
    assert weekday_count == 313, f"Expected 313 non-Sunday days in 2026, got {weekday_count}"
    assert failures == [], f"Found {len(failures)} failures across 365-day sweep:\n" + "\n".join(failures[:25])


def test_wave3_ugcc_official_synodal_overrides_and_transfer_dates():
    raw_cal = json.loads(CALENDAR_TYPIKON_PATH.read_text(encoding="utf-8"))
    synodal_keys = sorted(
        k for k, v in raw_cal.items() if isinstance(v, dict) and "ugcc_synodal_override" in v
    )
    transfer_keys = sorted(
        k for k, v in raw_cal.items() if isinstance(v, dict) and "lviv_1899_transfer_to_sunday" in v
    )
    assert len(synodal_keys) == 13, f"Expected 13 synodal override dates, got {len(synodal_keys)}"
    assert len(transfer_keys) == 5, f"Expected 5 transfer_to_sunday dates, got {len(transfer_keys)}"

    target_dates: list[date] = []
    for key in sorted(set(synodal_keys) | set(transfer_keys)):
        m_str, d_str = key.split("-")
        target_dates.append(date(2026, int(m_str), int(d_str)))

    eng_ugcc = RuthenianEngine(
        base_dir=str(REPO_ROOT),
        version="royal_doors",
        calendar_regime="ugcc_official",
        load_atomic_corpus=False,
    )
    assert eng_ugcc.calendar_regime == "ugcc_official"

    failures: list[str] = []
    for day in target_dates:
        try:
            ctx = eng_ugcc.get_liturgical_context(day)
            rub = eng_ugcc.resolve_rubrics(ctx)
            digest = eng_ugcc.generate_typikon_digest(ctx, rub, mode="full")
            ast = build_resolved_day_ast(
                eng_ugcc,
                ctx,
                rub,
                digest,
                fasting=eng_ugcc.resolve_fasting_rule(ctx),
                vestment=eng_ugcc.resolve_vestment_color(ctx, rub),
                katavasia=eng_ugcc.resolve_katavasia(ctx),
            )
        except Exception as exc:
            failures.append(f"{day}: EXCEPTION {type(exc).__name__}: {exc}")
            continue

        for label, rx in _LEAK_PATTERNS:
            m = rx.search(digest)
            if m:
                snippet = digest[max(0, m.start() - 35) : min(len(digest), m.end() + 35)].replace("\n", " ")
                failures.append(f"{day}: {label} leak -> {snippet!r}")

        failures.extend(_validate_ast_invariants(day, ctx, ast, expected_regime="ugcc_official"))

    assert failures == [], f"Found {len(failures)} failures in ugcc_official regime:\n" + "\n".join(failures[:25])


def test_wave3_do09_sync_external_corpora_cli_check_json():
    proc = subprocess.run(
        [sys.executable, str(SYNC_CLI_PATH), "--check", "--json"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        timeout=60,
    )
    assert proc.returncode == 0, f"CLI exited {proc.returncode}: stderr={proc.stderr}"
    payload = json.loads(proc.stdout)

    assert payload["schema_version"] == "1.0.0"
    assert payload["tool"] == "sync_external_corpora.py"
    assert payload["mode"] == "check"

    summary = payload["summary"]
    assert summary["error_count"] == 0
    assert summary["overall_status"] in ("OK", "DRIFT")
    assert summary["standalone_layers_ok"] == summary["standalone_layers_total"]
    assert summary["standalone_layers_total"] >= 5
    assert summary["total_files"] > 50
    assert summary["total_records"] > 1000

    layers_by_id = {ly["layer_id"]: ly for ly in payload["layers"]}
    for required_layer in (
        "json_db_calendars",
        "json_db_logic_and_structures",
        "recension_royal_doors",
        "recension_stamford",
        "assets_stamford",
    ):
        assert required_layer in layers_by_id
        ly = layers_by_id[required_layer]
        assert ly["tier"] == "STANDALONE_GIT_TRACKED"
        assert ly["available"] is True
        assert ly["status"] == "OK"
        assert ly["file_count"] > 0
        assert isinstance(ly["layer_sha256"], str) and len(ly["layer_sha256"]) == 64

    assert "shared_atomic_corpus" in layers_by_id
    assert layers_by_id["shared_atomic_corpus"]["read_only"] is True
