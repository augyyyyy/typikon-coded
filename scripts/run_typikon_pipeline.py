#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
run_typikon_pipeline.py
=======================
Unified argparse subcommand CLI routing Typikon Coded's 18 core 2010 Lviv
Typikon compilation, trace, index, and Stage-4 Hub ingestion workflows behind
a single deterministic entrypoint with --dry-run and <= 2,000 B JSON stdout.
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

PIPELINE_COMMANDS: dict[str, tuple[str, str]] = {
    "annual-almanac": ("scripts/generate_annual_almanac.py", "Generate annual liturgical almanac"),
    "forensic-day": ("scripts/forensic_day_bundle.py", "Generate white-box forensic day bundle"),
    "monthly-trace": ("scripts/generate_monthly_trace.py", "Generate monthly typikon logic trace"),
    "weekly-trace": ("scripts/generate_weekly_trace.py", "Generate weekly typikon logic trace"),
    "range-trace": ("scripts/generate_range_trace.py", "Generate date-range typikon logic trace"),
    "parish-schedule": ("scripts/generate_parish_schedule_md.py", "Generate parish schedule Markdown"),
    "service-book": ("engine/service_book_compiler.py", "Compile worship-ready service booklet"),
    "encyclopedia": ("scripts/generate_encyclopedia.py", "Generate grounding encyclopedia Markdown"),
    "json-index": ("scripts/generate_json_index.py", "Generate JSON database index"),
    "python-index": ("scripts/generate_python_index.py", "Generate Python module index"),
    "missing-report": ("scripts/generate_missing_report.py", "Generate missing key/resolver report"),
    "inbox-ingest": ("scripts/run_inbox_ingestion.py", "Run Data/Inbox/ Tracks 1-3 ingestion"),
    "ingest-monuments": ("scripts/ingest_monument_corpora.py", "Ingest 41 promoted monument corpora"),
    "sweep-wave1": ("scripts/sweep_wave1_inbox_and_shard06.py", "Sweep Wave-1 inbox and Shard 06"),
    "sync-codex-spine": ("scripts/sync_50_codex_spine.py", "Sync 50-codex spine & evidence manifests"),
    "register-primitives": ("scripts/register_hub_atomic_primitives.py", "Register Hub atomic primitives"),
    "register-katavasia": ("scripts/register_seasonal_katavasia_odes.py", "Register seasonal katavasia odes"),
    "sync-master-keys": ("scripts/sync_master_key_registry.py", "Sync master key registry"),
    "export-canonical-rubrics": ("scripts/export_canonical_rubrics.py", "Compile canonical Layer-1 Rubric JSON exports"),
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
        description="Unified Typikon Coded Builder, Trace, & Hub Ingestion CLI.",
        parents=[common],
    )
    subparsers = parser.add_subparsers(dest="subcommand", required=True)
    for name, (_, help_text) in PIPELINE_COMMANDS.items():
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
    rel_script, _ = PIPELINE_COMMANDS[args.subcommand]
    script_path = PROJECT_ROOT / rel_script
    extra_args = [a for a in (args.extra_args or []) if a != "--"]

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
