# -*- coding: utf-8 -*-
"""
assembler.py
============
Deterministic UTF-8 Markdown worship sheet assembler and Zero-Ellipsis /
Zero-Key-Leak quality gate for the Stamford Short Typicon sidecar.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Optional

from scripts.stamford_short_typikon.short_typicon_rules import (
    ResolvedService,
    StamfordResolvedPlan,
)

RAW_KEY_LEAK_RE = re.compile(
    r"(?:\{\{[^}]+\}\}|\b(?:horologion|octoechos|menaion|eothinon|pentecostarion|triodion)\.[a-z0-9_.]+\b)"
)


@dataclass(frozen=True)
class CompiledOutputFile:
    """Metadata for a single written `.md` worship sheet."""

    mode: str
    path: str
    absolute_path: str
    sections: int
    lines: int
    bytes: int
    ellipsis_count: int


@dataclass(frozen=True)
class StamfordCompileReceipt:
    """JSON-serializable receipt returned by `StamfordShortTypikonCompiler.compile()`."""

    requested_date: str
    liturgical_date: str
    service: str
    mode: str
    paschalion: str
    short_typicon_case: str
    case_description: str
    stamford_symbol: str
    symbol_glyph: str
    tone: Optional[int]
    eothinon: Optional[int]
    commemoration: str
    common_used: Optional[str]
    editorial_notes: list[str]
    outputs: list[CompiledOutputFile]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _slug_service_name(service_req: str) -> str:
    parts = [p for p in re.split(r"[-_\s]+", service_req.strip()) if p]
    return "_".join(p.capitalize() for p in parts) or "Office"


def render_markdown_document(plan: StamfordResolvedPlan, mode: str) -> tuple[str, int]:
    """Render either `propers` or `full` Markdown document from `plan`."""
    if mode not in {"propers", "full"}:
        raise ValueError(f"Invalid render mode '{mode}'. Expected 'propers' or 'full'.")

    dm = plan.day_math
    mode_badge = "Variable Propers Only" if mode == "propers" else "Complete Linear Service (Ordinaries + Propers)"
    svc_heading = (
        plan.services[0].display_title
        if len(plan.services) == 1
        else "Daily Divine Office (" + ", ".join(s.display_title for s in plan.services) + ")"
    )

    meta_bits: list[str] = [dm.weekday_name]
    if dm.tone is not None:
        meta_bits.append(f"Tone {dm.tone}")
    if dm.eothinon is not None:
        meta_bits.append(f"Matins Gospel {dm.eothinon}")
    if plan.symbol_glyph:
        meta_bits.append(f"Stamford Rank `{plan.symbol_glyph}` ({plan.stamford_symbol})")
    else:
        meta_bits.append("Stamford Rank: Simple")

    header_lines: list[str] = [
        f"# Stamford Divine Office — {svc_heading} ({dm.liturgical_date.strftime('%B %d, %Y')})",
        f"**{' | '.join(meta_bits)}**  ",
        f"**Commemoration**: {plan.commemoration_title}  ",
        f"**Short Typicon Rule**: {plan.case_description} (`{plan.short_typicon_case}`)  ",
        f"**Edition & Mode**: *The Divine Office* (Eparchy of Stamford, rev. 2014) — {mode_badge}",
    ]

    if plan.editorial_notes:
        note_block_lines = ["> [!NOTE]"]
        for note in plan.editorial_notes:
            note_block_lines.append(f"> * {note}")
        header_lines.append("")
        header_lines.append("\n".join(note_block_lines))

    total_sections = 0
    service_blocks: list[str] = []
    multi_service = len(plan.services) > 1

    for svc in plan.services:
        slots = svc.propers_slots if mode == "propers" else svc.full_slots
        rendered_slots: list[str] = []
        sec_idx = 0
        for sl in slots:
            body = sl.body.strip()
            if not body:
                continue
            sec_idx += 1
            total_sections += 1
            h_prefix = "###" if multi_service else "##"
            rendered_slots.append(f"{h_prefix} {sec_idx}. {sl.title}\n\n{body}")

        if not rendered_slots:
            continue
        joined_slots = "\n\n---\n\n".join(rendered_slots)
        if multi_service:
            service_blocks.append(f"## {svc.display_title}\n\n{joined_slots}")
        else:
            service_blocks.append(joined_slots)

    body_md = "\n\n===\n\n".join(service_blocks).replace("\n\n===\n\n", "\n\n---\n\n")
    full_doc = "\n".join(header_lines) + "\n\n---\n\n" + body_md + "\n"

    # Quality Gates: Zero-Ellipsis & Zero-Key-Leak
    ellipsis_count = full_doc.count("...") + full_doc.count("\u2026")
    if ellipsis_count > 0:
        raise ValueError(
            f"Zero-Ellipsis Gate failed on {dm.liturgical_date} ({mode}): found {ellipsis_count} ellipsis occurrence(s)."
        )
    leak_match = RAW_KEY_LEAK_RE.search(full_doc)
    if leak_match:
        raise ValueError(
            f"Raw internal key leak detected in {dm.liturgical_date} ({mode}): '{leak_match.group(0)}'"
        )

    return full_doc, total_sections


def write_compiled_outputs(
    plan: StamfordResolvedPlan,
    service_request: str,
    mode: str,
    project_root: Path,
    output_dir: Optional[Path] = None,
) -> list[CompiledOutputFile]:
    """Write `_Propers.md`, `_Full.md`, or both to gitignored `reports/digests/generated_digests/`."""
    target_dir = output_dir or (project_root / "reports" / "digests" / "generated_digests")
    target_dir.mkdir(parents=True, exist_ok=True)

    modes_to_write = ["propers", "full"] if mode == "both" else [mode]
    svc_slug = _slug_service_name(service_request)
    date_iso = plan.day_math.liturgical_date.isoformat()

    written: list[CompiledOutputFile] = []
    for m in modes_to_write:
        mode_slug = "Propers" if m == "propers" else "Full"
        filename = f"Stamford_{svc_slug}_{mode_slug}_{date_iso}.md"
        out_path = target_dir / filename
        doc_text, sec_count = render_markdown_document(plan, m)
        with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(doc_text)

        try:
            rel_posix = out_path.resolve().relative_to(project_root.resolve()).as_posix()
        except ValueError:
            rel_posix = out_path.as_posix()

        written.append(
            CompiledOutputFile(
                mode=m,
                path=rel_posix,
                absolute_path=out_path.resolve().as_posix(),
                sections=sec_count,
                lines=doc_text.count("\n"),
                bytes=len(doc_text.encode("utf-8")),
                ellipsis_count=0,
            )
        )
    return written
