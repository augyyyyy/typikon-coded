#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Refresh EDA-4 governance: EPOCH_PIN.json subagent_dispatch_model='inherit', hooks.json 1-entry check, & SKILL.md <= 4,000 B."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.genome_bridge import load_json_bom_safe  # noqa: E402


def refresh_governance(
    *,
    epoch_pin_path: Path,
    subagent_model: str,
    hooks_path: Path,
    skills_glob: str,
    max_skill_bytes: int,
) -> dict:
    # 1. Update _brain/EPOCH_PIN.json
    ep = load_json_bom_safe(epoch_pin_path)
    prev_sub = ep.get("subagent_dispatch_model")
    ep["subagent_dispatch_model"] = subagent_model
    ep["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
    epoch_pin_path.write_text(json.dumps(ep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 2. Verify/normalize .agents/hooks.json to 1 direct Python entry per event
    hooks_doc = load_json_bom_safe(hooks_path)
    gov = hooks_doc.get("typikon-coded-governance") or {}
    event_counts: dict[str, int] = {}
    for ev in ("SessionStart", "PreInvocation", "PreToolUse", "Stop"):
        entries = gov.get(ev) or []
        if not isinstance(entries, list) or len(entries) != 1:
            raise ValueError(f"hooks.json event '{ev}' must have exactly 1 entry, got {len(entries)}")
        event_counts[ev] = len(entries)

    # 3. Verify all .agents/skills/*/SKILL.md <= max_skill_bytes
    skill_sizes: dict[str, int] = {}
    oversized: list[str] = []
    for sp in sorted(REPO_ROOT.glob(skills_glob)):
        sz = sp.stat().st_size
        rel = sp.relative_to(REPO_ROOT).as_posix()
        skill_sizes[rel] = sz
        if sz > max_skill_bytes:
            oversized.append(f"{rel} ({sz} B > {max_skill_bytes} B)")
    if oversized:
        raise ValueError(f"Oversized SKILL.md files: {oversized}")

    return {
        "status": "EDA4_GOVERNANCE_REFRESHED",
        "previous_subagent_dispatch_model": prev_sub,
        "subagent_dispatch_model": ep["subagent_dispatch_model"],
        "hooks_event_counts": event_counts,
        "skill_count": len(skill_sizes),
        "max_skill_bytes_observed": max(skill_sizes.values()) if skill_sizes else 0,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Refresh EDA-4 governance configs and validate cliffs.")
    parser.add_argument("--epoch-pin", default="_brain/EPOCH_PIN.json")
    parser.add_argument("--set-subagent-model", default="inherit")
    parser.add_argument("--hooks", default=".agents/hooks.json")
    parser.add_argument("--skills-glob", default=".agents/skills/*/SKILL.md")
    parser.add_argument("--max-skill-bytes", type=int, default=4000)
    args = parser.parse_args(argv)

    res = refresh_governance(
        epoch_pin_path=(REPO_ROOT / args.epoch_pin).resolve(),
        subagent_model=args.set_subagent_model,
        hooks_path=(REPO_ROOT / args.hooks).resolve(),
        skills_glob=args.skills_glob,
        max_skill_bytes=args.max_skill_bytes,
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
