# -*- coding: utf-8 -*-
"""
compile_stamford_office.py
==========================
Deterministic CLI compiler for the 2014 Stamford Divine Office ("4. Short Typicon").
Compiles worship-ready Markdown booklets (`_Propers.md`, `_Full.md`, or `both`)
file-to-file into gitignored `reports/digests/generated_digests/` and prints
a compact JSON structural receipt to stdout (zero prayer text emitted to stdout).
"""

from __future__ import annotations

import argparse
import io
import json
import sys
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
else:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from scripts.stamford_short_typikon import (  # noqa: E402
    StamfordPolicyOptions,
    StamfordShortTypikonCompiler,
)

SUPPORTED_SERVICES: tuple[str, ...] = (
    "daily-office",
    "vespers",
    "small-compline",
    "great-compline",
    "nocturn",
    "matins",
    "hours",
    "hour-1",
    "hour-3",
    "hour-6",
    "hour-9",
    "royal-hours",
    "paschal-hours",
    "typica",
    "liturgy-propers",
    "liturgy",
    "passion-matins",
    "shroud-vespers",
    "jerusalem-matins",
    "paschal-matins",
    "kneeling-vespers",
    "matins-with-prostrations",
    "te-deum",
    "supplication",
    "panakhyda",
)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Compile deterministic worship Markdown sheets exclusively from the 2014 Stamford Divine Office."
    )
    parser.add_argument(
        "--date",
        required=True,
        help="Target ISO date YYYY-MM-DD (liturgical date by default; pass --civil-evening for civil evening Vespers).",
    )
    parser.add_argument(
        "--service",
        default="daily-office",
        choices=SUPPORTED_SERVICES,
        help="Service to compile (default: daily-office = Eve Vespers + Matins + Hours + Liturgy Hymn Summary).",
    )
    parser.add_argument(
        "--mode",
        default="both",
        choices=("both", "propers", "full"),
        help="Output mode: both (_Propers.md + _Full.md), propers, or full (default: both).",
    )
    parser.add_argument(
        "--paschalion",
        default="gregorian",
        choices=("gregorian", "julian"),
        help="Paschalion calendar calculation (default: gregorian).",
    )
    parser.add_argument(
        "--civil-evening",
        action="store_true",
        help="Interpret --date as a civil evening (shifts Vespers/Compline to incoming liturgical day YYYY-MM-DD + 1).",
    )
    parser.add_argument(
        "--patron",
        action="store_true",
        help="Enable Stamford Short Typicon Case 4 temple patron override (Festal Prokimenon & Gospel at Sunday Matins).",
    )
    parser.add_argument(
        "--no-palamas",
        action="store_true",
        help="Omit the 2014 Appendix propers of St. Gregory Palamas on the 2nd Sunday of the Great Fast.",
    )
    parser.add_argument(
        "--eucharist-on-sunday",
        action="store_true",
        help="Celebrate Feast of the Most Holy Eucharist on the Sunday after All Saints (+63) instead of Thursday (+60).",
    )
    parser.add_argument(
        "--christ-the-king",
        default="october",
        choices=("october", "fifth-before-nativity", "off"),
        help="Placement policy for Feast of Christ the King (default: october = last Sunday of October).",
    )
    parser.add_argument(
        "--western-feasts",
        default="on",
        choices=("on", "off"),
        help="Enable or disable Stamford's post-Pentecost & October devotional feasts (default: on).",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Optional custom output directory (defaults to reports/digests/generated_digests).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Emit a compact <= 2,000 B JSON preflight receipt without writing files to disk.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    target_date = date.fromisoformat(args.date)
    if args.dry_run:
        out_dir = str(Path(args.output_dir)) if args.output_dir else "reports/digests/generated_digests"
        print(
            json.dumps(
                {
                    "status": "DRY_RUN",
                    "requested_date": target_date.isoformat(),
                    "service": args.service,
                    "mode": args.mode,
                    "paschalion": args.paschalion,
                    "civil_evening": bool(args.civil_evening),
                    "patron": bool(args.patron),
                    "output_dir": out_dir,
                    "disk_writes": 0,
                },
                ensure_ascii=False,
            )
        )
        return 0
    options = StamfordPolicyOptions(
        paschalion=args.paschalion,
        civil_evening=bool(args.civil_evening),
        is_patron_feast=bool(args.patron),
        include_palamas=not bool(args.no_palamas),
        eucharist_on_sunday=bool(args.eucharist_on_sunday),
        christ_the_king=args.christ_the_king,
        western_feasts=(args.western_feasts == "on"),
    )
    out_dir = Path(args.output_dir) if args.output_dir else None

    compiler = StamfordShortTypikonCompiler(project_root=PROJECT_ROOT, use_cache=True)
    receipt = compiler.compile(
        requested_date=target_date,
        service=args.service,
        mode=args.mode,
        options=options,
        output_dir=out_dir,
    )
    print(json.dumps(receipt.to_dict(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
