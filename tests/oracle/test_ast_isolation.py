"""
AST Isolation Gate for Clean-Room Canonical Oracle.

Mechanically forbids any tests/oracle/spec_*.py or tests/oracle/models.py
from importing engine/, digest/, ruthenian_engine, or typikon_digest_generator.
"""

from __future__ import annotations

import ast
from pathlib import Path

ORACLE_DIR = Path(__file__).resolve().parent
FORBIDDEN_TOP_LEVEL = {
    "engine",
    "digest",
    "ruthenian_engine",
    "typikon_digest_generator",
}


def _collect_imported_roots(py_path: Path) -> set[str]:
    tree = ast.parse(py_path.read_text(encoding="utf-8"), filename=str(py_path))
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                roots.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    return roots


def test_clean_room_specs_have_zero_engine_or_digest_imports():
    extra_clean_room = [
        p for p in (ORACLE_DIR / "models.py", ORACLE_DIR / "day_spec_builder.py", ORACLE_DIR / "equivalence_basis.py")
        if p.exists()
    ]
    spec_files = extra_clean_room + sorted(ORACLE_DIR.glob("spec_*.py"))
    assert len(spec_files) >= 4, "Expected models.py + day_spec_builder.py + spec_*.py files"

    violations: list[str] = []
    for path in spec_files:
        imported = _collect_imported_roots(path)
        bad = imported & FORBIDDEN_TOP_LEVEL
        if bad:
            violations.append(f"{path.name} imports forbidden modules: {sorted(bad)}")

    assert not violations, "Clean-room Oracle isolation violated:\n" + "\n".join(violations)
