import ast
import os
import re
from pathlib import Path
import pytest

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]

# Directories subject to strict AST anti-pattern linting
ENGINE_DIRS = [
    WORKSPACE_ROOT / "digest" / "formatters",
    WORKSPACE_ROOT / "engine" / "resolvers",
]

RUBRIC_SENTENCE_PATTERNS = [
    re.compile(r'\*At Lord, I Call.*we sing \d+', re.IGNORECASE),
    re.compile(r'At the Aposticha:.*we sing \d+', re.IGNORECASE),
    re.compile(r'Troparia:.*First Hour.*Third Hour', re.IGNORECASE),
]

DATE_LITERAL_PATTERN = re.compile(r'^(202\d-\d{2}-\d{2}|\d{2}-\d{2})$')


def test_no_hardcoded_static_rubric_returns_in_formatters():
    """
    AST Linter: Forbids static hardcoded rubric strings inside digest formatters.
    Every rubric string must be dynamically constructed from resolver output dicts.
    """
    violations = []
    
    for target_dir in ENGINE_DIRS:
        if not target_dir.exists():
            continue
        for py_file in target_dir.glob("*.py"):
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            
            for node in ast.walk(tree):
                # Check all return statements
                if isinstance(node, ast.Return) and isinstance(node.value, ast.Constant):
                    val = node.value.value
                    if isinstance(val, str):
                        for pat in RUBRIC_SENTENCE_PATTERNS:
                            if pat.search(val):
                                violations.append(
                                    f"{py_file.name}:{node.lineno} -> Hardcoded static rubric return: '{val[:60]}...'"
                                )
                                
    assert not violations, f"Anti-Pattern Detected: Hardcoded static rubric strings found:\n" + "\n".join(violations)


def test_no_hardcoded_calendar_date_branches():
    """
    AST Linter: Forbids hardcoding date-specific logic (e.g. if date == '2026-08-24')
    inside engine resolvers and formatters. All logic must be generic to ranks, seasons, and tones.
    """
    violations = []
    
    for target_dir in ENGINE_DIRS:
        if not target_dir.exists():
            continue
        for py_file in target_dir.glob("*.py"):
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            
            for node in ast.walk(tree):
                if isinstance(node, ast.Compare):
                    # Check left and comparators for date literals
                    for comp_node in [node.left] + node.comparators:
                        if isinstance(comp_node, ast.Constant) and isinstance(comp_node.value, str):
                            if DATE_LITERAL_PATTERN.match(comp_node.value.strip()):
                                violations.append(
                                    f"{py_file.name}:{node.lineno} -> Hardcoded date literal comparison: '{comp_node.value}'"
                                )
                                
    assert not violations, f"Anti-Pattern Detected: Hardcoded date comparisons found:\n" + "\n".join(violations)


def test_stichera_resolver_never_returns_empty_distribution_on_active_vespers():
    """
    Dynamic Contract Test: Ensures resolve_vespers_stichera always populates
    a non-empty distribution list for any date where total_count > 0.
    """
    from datetime import date
    from ruthenian_engine import RuthenianEngine
    
    engine = RuthenianEngine()
    
    # Test a representative sample of dates across the year
    test_dates = [
        date(2026, 8, 24), # Weekday simple/6-stichera saint
        date(2026, 8, 23), # Ordinary Sunday
        date(2026, 7, 6),  # Sunday + Polyeleos
        date(2026, 8, 6),  # Great Feast
        date(2026, 2, 23), # Clean Monday
    ]
    
    for d in test_dates:
        ctx = engine.get_liturgical_context(d)
        rubrics = engine.resolve_rubrics(ctx)
        enriched = {**ctx, **rubrics.get("variables", {}), "variables": rubrics.get("variables", {})}
        
        stichera_res = engine.resolve_vespers_stichera(enriched)
        if stichera_res and stichera_res.get("total_count", 0) > 0:
            dist = stichera_res.get("distribution", [])
            assert len(dist) > 0, f"Anti-Pattern Detected: Date {d} resolved total_count={stichera_res.get('total_count')} but empty distribution list!"


DO09_RUNTIME_SIGNAL_TOKENS = (
    "logger.",
    "logging.",
    "print(",
    "_record_runtime_error",
    "_handle_resolver_exception",
    "record_runtime_error",
    "handle_resolver_exception",
    "unresolved_refs",
    "[RESOLVE ERROR",
    "[ERROR",
    "[Logic Error",
    "[Generator Error",
    "send_error",
    "send_json_error",
    "traceback.format_exc",
    "load_errors",
)


def _iter_do09_runtime_files():
    targets = []
    for root_name in ("engine", "digest"):
        root_dir = WORKSPACE_ROOT / root_name
        if root_dir.exists():
            targets.extend(sorted(root_dir.rglob("*.py")))
    server_py = WORKSPACE_ROOT / "Data" / "prototypes" / "cantor_dashboard" / "server.py"
    if server_py.exists():
        targets.append(server_py)
    return targets


def _is_silent_except_body(body):
    if not body:
        return True
    if len(body) == 1:
        stmt = body[0]
        if isinstance(stmt, (ast.Pass, ast.Continue, ast.Break)):
            return True
        if isinstance(stmt, ast.Return):
            if stmt.value is None:
                return True
            if isinstance(stmt.value, ast.Constant) and stmt.value.value in (None, "", False):
                return True
            if isinstance(stmt.value, (ast.List, ast.Dict, ast.Tuple)) and not (
                getattr(stmt.value, "elts", None) or getattr(stmt.value, "keys", None)
            ):
                return True
    return False


def _is_broad_except_handler(node: ast.ExceptHandler) -> bool:
    if node.type is None:
        return True
    if isinstance(node.type, ast.Name) and node.type.id in ("Exception", "BaseException"):
        return True
    if isinstance(node.type, ast.Tuple):
        for elt in node.type.elts:
            if isinstance(elt, ast.Name) and elt.id in ("Exception", "BaseException"):
                return True
    return False


def _handler_has_explicit_signal(node: ast.ExceptHandler, src_lines: list[str]) -> bool:
    for sub in ast.walk(node):
        if isinstance(sub, ast.Raise):
            return True
    segment = "\n".join(src_lines[node.lineno - 1 : node.end_lineno])
    return any(token in segment for token in DO09_RUNTIME_SIGNAL_TOKENS)


def test_do09_zero_silent_or_bare_except_ratchet():
    """
    DO-09 Absolute-Zero AST Ratchet (Plan P3 / T1):
    Enforces hard 0 ceiling across `engine/`, `digest/`, and `cantor_dashboard/server.py`:
      1. 0 bare `except:` handlers
      2. 0 silent `pass` / `continue` / `break` / empty-`return` handlers (0 escape hatches)
      3. 0 unlogged broad `except Exception:` / `except BaseException:` handlers
    """
    violations = []
    for py_file in _iter_do09_runtime_files():
        src = py_file.read_text(encoding="utf-8")
        src_lines = src.splitlines()
        tree = ast.parse(src, filename=str(py_file))
        rel_path = py_file.relative_to(WORKSPACE_ROOT).as_posix()
        for node in ast.walk(tree):
            if not isinstance(node, ast.ExceptHandler):
                continue
            flags = []
            if node.type is None:
                flags.append("BARE_EXCEPT")
            if _is_silent_except_body(node.body):
                flags.append("SILENT_HANDLER")
            if _is_broad_except_handler(node) and not _handler_has_explicit_signal(node, src_lines):
                flags.append("UNLOGGED_BROAD_EXCEPT")
            if flags:
                violations.append(f"{rel_path}:{node.lineno} [{', '.join(flags)}]")

    assert not violations, (
        "DO-09 Silent-except AST Ratchet VIOLATION (ceiling = 0):\n"
        + "\n".join(violations)
    )


HEIRMOS_LITERAL_PATTERN = re.compile(r"\bheirm(?:os|oi|ologion)\b", re.IGNORECASE)
_HEIRMOS_SANITIZER_PATTERNS = frozenset({
    r"\bHeirmos\b",
    r"\bheirmos\b",
    r"\bHeirmoi\b",
    r"\bheirmoi\b",
    r"\bHeirmologion\b",
    r"\bheirmologion\b",
})


def test_no_raw_heirmos_emitter_literals_in_digest():
    """
    AST Source-Hygiene Gate (Plan P4 / T2 — UGCC Royal Doors Master Rule 8):
    Forbids raw 'Heirmos' / 'Heirmoi' / 'Heirmologion' emitter string literals anywhere
    under `digest/**/*.py`, allowlisting ONLY:
      1. `digest/base.py:humanize_key` DB-key lookup predicate `"heirmos"`
      2. `digest/base.py:generate` belt-and-suspenders regex sanitizer patterns.
    """
    digest_root = WORKSPACE_ROOT / "digest"
    violations = []

    for py_file in sorted(digest_root.rglob("*.py")):
        src = py_file.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=str(py_file))
        rel_path = py_file.relative_to(WORKSPACE_ROOT).as_posix()

        func_by_line = {}

        class _FuncTracker(ast.NodeVisitor):
            def __init__(self):
                self.stack = []

            def visit_FunctionDef(self, node):
                self.stack.append(node.name)
                for ln in range(node.lineno, (node.end_lineno or node.lineno) + 1):
                    func_by_line[ln] = self.stack[-1]
                self.generic_visit(node)
                self.stack.pop()

            visit_AsyncFunctionDef = visit_FunctionDef

        _FuncTracker().visit(tree)

        for node in ast.walk(tree):
            if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
                continue
            val = node.value
            if not HEIRMOS_LITERAL_PATTERN.search(val):
                continue
            enclosing_fn = func_by_line.get(node.lineno, "<module>")
            if rel_path == "digest/base.py" and enclosing_fn == "humanize_key" and val == "heirmos":
                continue
            if rel_path == "digest/base.py" and enclosing_fn == "generate" and val in _HEIRMOS_SANITIZER_PATTERNS:
                continue
            violations.append(
                f"{rel_path}:{node.lineno} [{enclosing_fn}] -> raw Heirmos emitter literal: {val[:80]!r}"
            )

    assert not violations, (
        "Anti-Pattern Detected: Raw Heirmos/Heirmoi/Heirmologion emitter literals in digest/:\n"
        + "\n".join(violations)
    )
