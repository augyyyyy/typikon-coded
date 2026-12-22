#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
run_typikon_audit.py
====================
Unified argparse subcommand CLI routing Typikon Coded's 15 audit, linter,
citation, anti-placeholder, and canonical oracle scripts behind a single
deterministic verification surface with --dry-run and <= 2,000 B JSON stdout.
"""

from __future__ import annotations

import argparse
import io
import json
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
else:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

AUDIT_COMMANDS: dict[str, tuple[str, str]] = {
    "lint-db": ("scripts/lint_liturgical_db.py", "Dual-recension liturgical DB linter"),
    "validate-db": ("scripts/validate_db.py", "JSON database structural validator"),
    "audit-inbox": ("scripts/audit_inbox_handoffs.py", "Read-only Data/Inbox/ handoff auditor"),
    "audit-citations": ("scripts/audit_citations.py", "Dolnytsky/Ordo citation auditor"),
    "citation-matrix": ("scripts/generate_citation_matrix.py", "Master citation matrix generator"),
    "audit-day-cards": ("scripts/audit_day_cards.py", "7-card maximalist day-card auditor"),
    "audit-context": ("scripts/audit_liturgical_context.py", "Liturgical context auditor"),
    "audit-booklet": ("scripts/audit_service_booklet.py", "Service booklet output auditor"),
    "audit-docs": ("scripts/audit_documentation_integrity.py", "Markdown & code-sync doc auditor"),
    "anti-pattern-search": ("scripts/anti_pattern_searcher.py", "Engine/digest anti-pattern scanner"),
    "lint-anti-placeholder": ("scripts/lint_anti_placeholder.py", "Placeholder & stub linter"),
    "verify-coverage": ("scripts/verify_function_coverage.py", "Resolver & formatter coverage verifier"),
    "fuzz-pentecostarion": ("scripts/pentecostarion_fuzzer.py", "Pentecostarion movable-cycle fuzzer"),
    "stress-dolnytsky": ("scripts/stress_test_dolnytsky.py", "Multi-year Dolnytsky stress test"),
    "canonical-oracle": ("scripts/run_canonical_oracle.py", "Layer-1 + Layer-2 canonical oracle"),
    "audit-canonical-rubrics": ("scripts/export_canonical_rubrics.py", "Canonical Rubric export determinism & drift verifier"),
    "audit-text-hygiene": ("scripts/ocr_and_rubric_hygiene_gate.py", "Blocking OCR/mojibake & Canonical Rubric provenance gate"),
}

DEFAULT_SUBCOMMAND_ARGS: dict[str, list[str]] = {
    "audit-canonical-rubrics": ["--check"],
}

MAX_JSON_BYTES = 2000


def _emit_compact_json(payload: dict) -> None:
    """Serialize payload as UTF-8 JSON strictly <= 2,000 bytes."""
    raw = json.dumps(payload, ensure_ascii=False)
    if len(raw.encode("utf-8")) <= MAX_JSON_BYTES:
        print(raw)
        return
    trimmed = dict(payload)
    for key in ("stdout_tail", "stderr_tail"):
        if key in trimmed and isinstance(trimmed[key], str):
            trimmed[key] = trimmed[key][-300:]
    raw = json.dumps(trimmed, ensure_ascii=False)
    while len(raw.encode("utf-8")) > MAX_JSON_BYTES and trimmed.get("stdout_tail"):
        trimmed["stdout_tail"] = trimmed["stdout_tail"][50:]
        raw = json.dumps(trimmed, ensure_ascii=False)
    while len(raw.encode("utf-8")) > MAX_JSON_BYTES and trimmed.get("stderr_tail"):
        trimmed["stderr_tail"] = trimmed["stderr_tail"][50:]
        raw = json.dumps(trimmed, ensure_ascii=False)
    print(raw)


def build_arg_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--dry-run",
        action="store_true",
        default=argparse.SUPPRESS,
        help="Validate subcommand & target script without executing it.",
    )

    parser = argparse.ArgumentParser(
        description="Unified Typikon Coded Canonical Audit & Linter CLI.",
        parents=[common],
    )
    subparsers = parser.add_subparsers(dest="subcommand", required=True)
    for name, (_, help_text) in AUDIT_COMMANDS.items():
        sp = subparsers.add_parser(name, help=help_text, parents=[common])
        sp.add_argument(
            "extra_args",
            nargs=argparse.REMAINDER,
            help="Optional arguments forwarded to the underlying script (prefix with -- if needed).",
        )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    dry_run = bool(getattr(args, "dry_run", False))
    rel_script, _ = AUDIT_COMMANDS[args.subcommand]
    script_path = PROJECT_ROOT / rel_script
    extra_args = [a for a in (args.extra_args or []) if a != "--"]
    if not extra_args and args.subcommand in DEFAULT_SUBCOMMAND_ARGS:
        extra_args = list(DEFAULT_SUBCOMMAND_ARGS[args.subcommand])

    if dry_run:
        _emit_compact_json({
            "status": "DRY_RUN",
            "subcommand": args.subcommand,
            "script": rel_script,
            "script_exists": script_path.is_file(),
            "extra_args": extra_args,
        })
        return 0 if script_path.is_file() else 1

    if not script_path.is_file():
        _emit_compact_json({
            "status": "ERROR",
            "subcommand": args.subcommand,
            "script": rel_script,
            "error": "Target script not found",
        })
        return 1

    proc = subprocess.run(
        [sys.executable, str(script_path), *extra_args],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    _emit_compact_json({
        "status": "PASS" if proc.returncode == 0 else "FAIL",
        "subcommand": args.subcommand,
        "script": rel_script,
        "returncode": proc.returncode,
        "stdout_tail": (proc.stdout or "").strip()[-600:],
        "stderr_tail": (proc.stderr or "").strip()[-400:],
    })
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
