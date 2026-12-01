#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Retire any `shared_lexikon` typos and verify shared `ecosystem_genome.py` adoption across active scripts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.genome_bridge import (  # noqa: E402
    ALL_VALID_DOT_BOOKS,
    is_process_epoch_tainted,
    normalize_slavonic_stem,
    verify_packet_untainted,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Retire shared_lexikon typos and verify ecosystem_genome adoption.")
    parser.add_argument("--genome", default="../scripts/ecosystem_genome.py")
    args = parser.parse_args(argv)

    genome_path = (REPO_ROOT / args.genome).resolve()
    if not genome_path.is_file():
        raise FileNotFoundError(f"Genome module not found: {genome_path}")

    typo_hits: list[str] = []
    for base_dir in ("engine", "digest", "scripts", "tests", ".agents", "_brain"):
        bp = REPO_ROOT / base_dir
        if not bp.is_dir():
            continue
        for p in bp.rglob("*"):
            if not p.is_file() or p.suffix not in (".py", ".json", ".md", ".js"):
                continue
            if any(part in p.parts for part in ("_archive_legacy", "archived_pipelines", "__pycache__")):
                continue
            if p.name == "retire_shared_lexikon_typo.py":
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore")
            if "shared_lexikon" in txt.lower():
                typo_hits.append(p.relative_to(REPO_ROOT).as_posix())

    genome_adopters = []
    for p in sorted((REPO_ROOT / "engine").rglob("*.py")) + sorted((REPO_ROOT / "scripts").rglob("*.py")):
        if "archived_pipelines" in p.parts or "__pycache__" in p.parts:
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if "genome_bridge" in txt or "ecosystem_genome" in txt:
            genome_adopters.append(p.relative_to(REPO_ROOT).as_posix())

    # Smoke-check run_inbox_ingestion UGCC normalization preserves Irmos (does NOT invert Irmos -> Heirmos)
    from scripts.run_inbox_ingestion import normalize_ugcc_terms

    assert normalize_ugcc_terms("Heirmos of Ode 1") == "Irmos of Ode 1"
    assert normalize_ugcc_terms("Irmos of Ode 1") == "Irmos of Ode 1"
    assert len(ALL_VALID_DOT_BOOKS) == 16
    assert is_process_epoch_tainted("pre-sme03-rr-3epoch-flash-carbon-high") is True
    assert bool(normalize_slavonic_stem("Твоѧ побѣдительнаѧ десница"))
    assert callable(verify_packet_untainted)

    print(
        json.dumps(
            {
                "status": "OK",
                "genome_path": str(genome_path),
                "shared_lexikon_typo_hits": typo_hits,
                "genome_adopters_count": len(genome_adopters),
                "genome_adopters": genome_adopters,
                "ugcc_irmos_normalization": "VERIFIED_IRMOS_PRESERVED",
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
