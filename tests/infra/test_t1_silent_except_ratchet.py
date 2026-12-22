# -*- coding: utf-8 -*-
"""
T1 / DO-09 Silent-Except Ratchet & Dual-Mode Observability Test Suite (Plan P3).

Verifies:
1. Absolute-zero DO-09 AST ceiling across engine/, digest/, and cantor_dashboard/server.py.
2. Parish-mode (`strict_corpus_mode=False`) fault injection records structured runtime errors,
   logs warnings via `typikon.runtime`, preserves `_last_runtime_errors` past
   `_sanitize_digest_output()`, merges `kind='runtime_error'` into `ResolvedDayAST['unresolved_refs']`,
   and surfaces `[RESOLVE ERROR: ...]` in digest output.
3. Strict-mode (`strict_corpus_mode=True`) fault injection fails fast by re-raising.
4. `ResolverRegistry` logs errors and populates `load_errors` on corrupted JSON.
5. Hot-path `parse_rank_integer` and `safe_calculate_rank` handle all edge cases cleanly.
"""

from datetime import date
import logging
from pathlib import Path
import pytest

from engine.ir_schema import RESOLVED_DAY_AST_VERSION, build_resolved_day_ast
from engine.resolver_registry import ResolverRegistry
from engine.utils.diagnostics import (
    handle_resolver_exception,
    record_runtime_error,
    safe_calculate_rank,
)
from engine.utils.type_utils import parse_rank_integer
from ruthenian_engine import RuthenianEngine
from tests.infra.test_anti_pattern_ast import test_do09_zero_silent_or_bare_except_ratchet


@pytest.fixture(scope="module")
def shared_engine():
    return RuthenianEngine()


def test_t1_do09_ast_ratchet_ceiling_zero():
    """Delegates to the canonical DO-09 absolute-zero AST ratchet."""
    test_do09_zero_silent_or_bare_except_ratchet()


@pytest.mark.parametrize(
    "raw_val,expected",
    [
        (None, 6),
        (1, 1),
        (3, 3),
        (2.9, 2),
        ("1", 1),
        (" 4 ", 4),
        ("+2", 2),
        ("-1", -1),
        ("rank_vigil_lord", 1),
        ("THEOTOKOS", 1),
        ("rank_polyeleos", 2),
        ("GT_DOX", 3),
        ("rank_simple_6", 4),
        ("SIMPLE", 5),
        ("rank_simple_4", 6),
        ("NO", 6),
        ("unknown_gibberish", 6),
        ("²", 6),
    ],
)
def test_parse_rank_integer_edge_cases_without_exceptions(raw_val, expected):
    assert parse_rank_integer(raw_val) == expected


def test_safe_calculate_rank_handles_narrow_errors(caplog):
    class BrokenEngine:
        def calculate_rank(self, ctx):
            raise KeyError("missing_key")

    with caplog.at_level(logging.DEBUG, logger="typikon.runtime"):
        assert safe_calculate_rank(BrokenEngine(), {}, default=4) == 4
    assert any("calculate_rank fallback" in r.message for r in caplog.records)


def test_parish_mode_fault_injection_surfaces_and_preserves_ast_errors(shared_engine, monkeypatch, caplog):
    """
    In parish mode (strict_corpus_mode=False), unexpected resolver failures must:
    - log warning to `typikon.runtime`
    - append to `engine._last_runtime_errors` (immune to `_sanitize_digest_output`)
    - surface `[RESOLVE ERROR: ...]` in digest output
    - merge `kind == 'runtime_error'` into `ResolvedDayAST['unresolved_refs']`
    """
    monkeypatch.setattr(shared_engine, "strict_corpus_mode", False, raising=False)
    ctx = shared_engine.get_liturgical_context(date(2026, 8, 23))
    rubrics = shared_engine.resolve_rubrics(ctx)

    def boom_katavasia(*args, **kwargs):
        raise RuntimeError("injected_katavasia_failure")

    def boom_footnotes(*args, **kwargs):
        raise RuntimeError("injected_footnotes_failure")

    monkeypatch.setattr(shared_engine, "resolve_katavasia", boom_katavasia)
    monkeypatch.setattr(shared_engine, "resolve_synodal_footnotes", boom_footnotes)

    with caplog.at_level(logging.WARNING, logger="typikon.runtime"):
        digest = shared_engine.generate_typikon_digest(ctx, rubrics, mode="quick_reference")

    assert "[RESOLVE ERROR:" in digest
    assert "katavasia" in digest.lower()
    assert "footnotes" in digest.lower()
    assert len(shared_engine._last_runtime_errors) >= 2
    assert any("injected_katavasia_failure" in r.message for r in caplog.records)
    assert any("injected_footnotes_failure" in r.message for r in caplog.records)

    ast_payload = build_resolved_day_ast(
        shared_engine,
        context=ctx,
        rubrics=rubrics,
        digest=digest,
    )
    assert ast_payload["schema_version"] == RESOLVED_DAY_AST_VERSION
    runtime_entries = [
        ref for ref in ast_payload["unresolved_refs"] if ref.get("kind") == "runtime_error"
    ]
    assert len(runtime_entries) >= 2
    assert any(ref.get("component") == "resolve_katavasia" for ref in runtime_entries)


def test_strict_mode_fault_injection_fails_fast(shared_engine, monkeypatch):
    """In strict mode (strict_corpus_mode=True), unexpected resolver failures must re-raise."""
    monkeypatch.setattr(shared_engine, "strict_corpus_mode", True, raising=False)
    ctx = shared_engine.get_liturgical_context(date(2026, 8, 23))
    rubrics = shared_engine.resolve_rubrics(ctx)

    def boom_footnotes(*args, **kwargs):
        raise RuntimeError("strict_mode_boom")

    monkeypatch.setattr(shared_engine, "resolve_synodal_footnotes", boom_footnotes)

    with pytest.raises(RuntimeError, match="strict_mode_boom"):
        shared_engine.generate_typikon_digest(ctx, rubrics, mode="quick_reference")


def test_handle_resolver_exception_dual_mode():
    class DummyEngine:
        def __init__(self, strict: bool):
            self.strict_corpus_mode = strict
            self._last_runtime_errors = []

    parish = DummyEngine(strict=False)
    msg = handle_resolver_exception(parish, "resolve_beatitudes", RuntimeError("parish_err"))
    assert msg == "[RESOLVE ERROR: resolve_beatitudes: parish_err]"
    assert len(parish._last_runtime_errors) == 1
    assert parish._last_runtime_errors[0]["kind"] == "runtime_error"

    strict = DummyEngine(strict=True)
    with pytest.raises(RuntimeError, match="strict_err"):
        handle_resolver_exception(strict, "resolve_beatitudes", RuntimeError("strict_err"))
    assert len(strict._last_runtime_errors) == 1


def test_resolver_registry_records_corrupted_json_load_errors(tmp_path: Path, caplog):
    jdb = tmp_path / "json_db"
    jdb.mkdir(parents=True)
    (jdb / "01a_struct_corrupt.json").write_text("{not valid json", encoding="utf-8")
    (jdb / "00_components.json").write_text("{also invalid", encoding="utf-8")

    with caplog.at_level(logging.ERROR, logger="engine.resolver_registry"):
        reg = ResolverRegistry(str(tmp_path))

    assert len(reg.load_errors) == 2
    assert any(err["component"] == "ResolverRegistry.build_registry" for err in reg.load_errors)
    assert any(err["component"] == "ResolverRegistry.build_registry.components" for err in reg.load_errors)
    assert len(caplog.records) >= 2
