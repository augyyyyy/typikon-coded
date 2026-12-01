# -*- coding: utf-8 -*-
"""
stamford_short_typikon
======================
Isolated sidecar compiler for the 2014 Stamford Divine Office ("4. Short Typicon").
Strictly decoupled from the canonical 2010 Lviv Typikon Hub (`RuthenianEngine`).
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Optional

from scripts.stamford_short_typikon.assembler import (
    CompiledOutputFile,
    StamfordCompileReceipt,
    render_markdown_document,
    write_compiled_outputs,
)
from scripts.stamford_short_typikon.corpus_loader import (
    StamfordCorpusLoader,
    StamfordCorpusMissingError,
    get_project_root,
)
from scripts.stamford_short_typikon.paschalion_math import (
    StamfordDayMath,
    StamfordPolicyOptions,
    calculate_pascha,
    resolve_stamford_day_math,
)
from scripts.stamford_short_typikon.short_typicon_rules import (
    StamfordResolvedPlan,
    StamfordShortTypiconResolver,
)


class StamfordShortTypikonCompiler:
    """High-level facade for deterministic Stamford Divine Office compilation."""

    def __init__(
        self, project_root: Optional[Path] = None, use_cache: bool = True
    ) -> None:
        self.project_root = project_root or get_project_root()
        self.loader = StamfordCorpusLoader(
            project_root=self.project_root, use_cache=use_cache
        )
        self.resolver = StamfordShortTypiconResolver(self.loader)

    def resolve_only(
        self,
        requested_date: date,
        service: str = "daily-office",
        options: Optional[StamfordPolicyOptions] = None,
    ) -> StamfordResolvedPlan:
        opts = options or StamfordPolicyOptions()
        svc_norm = service.strip().lower().replace("_", "-")
        shift_vesp = svc_norm in {"vespers", "small-compline", "great-compline"}
        day_math = resolve_stamford_day_math(
            requested_date=requested_date,
            options=opts,
            shift_for_vespers=shift_vesp,
        )
        return self.resolver.resolve_plan(day_math, svc_norm, opts)

    def compile(
        self,
        requested_date: date,
        service: str = "daily-office",
        mode: str = "both",
        options: Optional[StamfordPolicyOptions] = None,
        output_dir: Optional[Path] = None,
    ) -> StamfordCompileReceipt:
        mode_norm = mode.strip().lower()
        if mode_norm not in {"both", "propers", "full"}:
            raise ValueError(
                f"Invalid mode '{mode}'. Expected 'both', 'propers', or 'full'."
            )
        plan = self.resolve_only(
            requested_date=requested_date, service=service, options=options
        )
        written = write_compiled_outputs(
            plan=plan,
            service_request=service,
            mode=mode_norm,
            project_root=self.project_root,
            output_dir=output_dir,
        )
        return StamfordCompileReceipt(
            requested_date=plan.day_math.requested_date.isoformat(),
            liturgical_date=plan.day_math.liturgical_date.isoformat(),
            service=service.strip().lower().replace("_", "-"),
            mode=mode_norm,
            paschalion=plan.day_math.paschalion,
            short_typicon_case=plan.short_typicon_case,
            case_description=plan.case_description,
            stamford_symbol=plan.stamford_symbol,
            symbol_glyph=plan.symbol_glyph,
            tone=plan.day_math.tone,
            eothinon=plan.day_math.eothinon,
            commemoration=plan.commemoration_title,
            common_used=plan.common_used,
            editorial_notes=plan.editorial_notes,
            outputs=written,
        )


__all__ = [
    "CompiledOutputFile",
    "StamfordCompileReceipt",
    "StamfordCorpusLoader",
    "StamfordCorpusMissingError",
    "StamfordDayMath",
    "StamfordPolicyOptions",
    "StamfordResolvedPlan",
    "StamfordShortTypikonCompiler",
    "calculate_pascha",
    "render_markdown_document",
    "resolve_stamford_day_math",
]
