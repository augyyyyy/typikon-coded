"""
Deterministic Parish Liturgical Schedule Exporter (Surface #5).

Generates canonical Markdown liturgical schedules directly from RuthenianEngine
in <2 seconds for typical 26-day windows across any UGCC Calendar x Paschalion regime.
"""

from __future__ import annotations

import argparse
from datetime import date, timedelta
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine import RuthenianEngine


REGIME_TO_ENGINE_ARGS: Dict[str, Tuple[str, str]] = {
    "full_gregorian": ("gregorian", "gregorian"),
    "revised_julian_paschalion": ("julian", "gregorian"),
    "old_julian": ("julian", "julian"),
}

DAY_NAMES = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]


def _parse_mm_dd(val: Optional[str]) -> Optional[Tuple[int, int]]:
    if not val:
        return None
    parts = val.strip().split("-")
    if len(parts) != 2:
        raise ValueError(f"Expected MM-DD for --temple-feast, got {val!r}")
    return (int(parts[0]), int(parts[1]))


def generate_schedule_markdown(
    start_date: date,
    end_date: date,
    regime: str = "full_gregorian",
    temple_archetype: str = "simple_saint",
    temple_feast: Optional[Tuple[int, int]] = None,
    temple_patron: str = "St. Nicholas",
    mode: str = "full-parish",
    engine: Optional[RuthenianEngine] = None,
) -> str:
    """Render a deterministic Markdown parish liturgical schedule for [start_date..end_date]."""
    if regime not in REGIME_TO_ENGINE_ARGS:
        raise ValueError(f"Unsupported regime {regime!r}; choose from {list(REGIME_TO_ENGINE_ARGS)}")
    paschalion, calendar_source = REGIME_TO_ENGINE_ARGS[regime]

    if engine is None:
        engine = RuthenianEngine(
            base_dir=str(REPO_ROOT),
            paschalion=paschalion,
            calendar_source=calendar_source,
            temple_feast_date=temple_feast,
            temple_patron=temple_patron,
            temple_type=temple_archetype if temple_archetype != "none" else "saint",
            use_almanac_cache=False,
        )

    days_count = (end_date - start_date).days + 1
    if days_count <= 0:
        raise ValueError("end_date must be >= start_date")

    rows: List[Dict[str, Any]] = []
    for i in range(days_count):
        dt = start_date + timedelta(days=i)
        ctx = engine.get_liturgical_context(dt)
        rub = engine.resolve_rubrics(ctx)
        kat = engine.resolve_katavasia(ctx) if hasattr(engine, "resolve_katavasia") else {}
        fast = engine.resolve_fasting_rule(ctx, rub) if hasattr(engine, "resolve_fasting_rule") else {}
        vest = engine.resolve_vestment_color(ctx, rub) if hasattr(engine, "resolve_vestment_color") else {}
        rows.append({"date": dt, "ctx": ctx, "rub": rub, "kat": kat, "fast": fast, "vest": vest})

    lines: List[str] = [
        f"# UGCC Parish Liturgical Schedule ({start_date.isoformat()} to {end_date.isoformat()})",
        f"**Window:** {start_date.isoformat()} – {end_date.isoformat()} ({days_count} Liturgical Days)",
        f"**Regime:** `{regime}` (`paschalion={paschalion}`, `calendar_source={calendar_source}`)",
        f"**Mode:** `{mode}` | **Temple:** `{temple_archetype}` (`{temple_patron}`, feast=`{temple_feast}`)",
        "**Authorities:** 1996 _Ordo Celebrationis_ > 2010 Lviv / Dolnytsky _Typikon_ (Parts I–V) > Liturgicon",
        "",
        "---",
        "",
        "## I. Day-by-Day Summary Matrix",
        "",
        "| Civil Date | Day | Menologion | Tone / Eothinon | Commemoration & Rank | Liturgy | Vespers | Matins | Katavasia |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]

    for row in rows:
        dt = row["date"]
        ctx = row["ctx"]
        v = row["rub"].get("variables", {})
        dow = ctx.get("day_of_week", (dt.weekday() + 1) % 7)
        men = f"{ctx.get('month'):02d}-{ctx.get('day'):02d}"
        tone_str = f"T{ctx.get('tone')}" if ctx.get("tone") is not None else "—"
        eoth_str = f"E{ctx.get('eothinon')}" if ctx.get("eothinon") is not None else "—"
        title = ctx.get("dolnytsky_title") or row["rub"].get("title") or "Ferial Day"
        spec_sun = ctx.get("specific_menaion_sunday") or {}
        if spec_sun.get("joined_triodion_id") == "sunday_zacchaeus" and "Zacchaeus" not in title:
            title = f"{title} + Sunday of Zacchaeus"
        rank_code = ctx.get("dolnytsky_rank_code") or ""
        lit = v.get("liturgy_type") or "liturgy_chrysostom"
        vesp = v.get("vespers_type") or "daily_vespers"
        mat = v.get("matins_type") or "daily_matins"
        kat_id = (row["kat"].get("katavasia_id") or row["kat"].get("id") or "—") if isinstance(row["kat"], dict) else (str(row["kat"]) if row["kat"] else "—")
        lines.append(
            f"| `{dt.isoformat()}` | {DAY_NAMES[dow]} | `{men}` | {tone_str} / {eoth_str} | {title} `{rank_code}` | `{lit}` | `{vesp}` | `{mat}` | `{kat_id}` |"
        )

    if mode in ("full-parish", "clergy-rubrics"):
        lines.extend(["", "---", "", "## II. Detailed Daily Rubrics", ""])
        for row in rows:
            dt = row["date"]
            ctx = row["ctx"]
            v = row["rub"].get("variables", {})
            dow = ctx.get("day_of_week", (dt.weekday() + 1) % 7)
            title = ctx.get("dolnytsky_title") or row["rub"].get("title") or "Ferial Day"
            spec_sun = ctx.get("specific_menaion_sunday") or {}
            if spec_sun.get("joined_triodion_id") == "sunday_zacchaeus" and "Zacchaeus" not in title:
                title = f"{title} + Sunday of Zacchaeus"
            rank_code = ctx.get("dolnytsky_rank_code") or ""
            lines.append(f"### {dt.isoformat()} ({DAY_NAMES[dow]}) — {title} `{rank_code}`")
            lines.append(f"- **Menologion:** `{ctx.get('month'):02d}-{ctx.get('day'):02d}` | **Pascha Offset:** `{ctx.get('pascha_offset'):+d}` | **Tone:** `{ctx.get('tone')}` | **Eothinon:** `{ctx.get('eothinon')}`")
            if ctx.get("floating_commemorations"):
                lines.append(f"- **Floating Commemorations:** `{', '.join(ctx['floating_commemorations'])}`")
            lines.append(
                f"- **Services:** Liturgy=`{v.get('liturgy_type') or 'liturgy_chrysostom'}`, "
                f"Vespers=`{v.get('vespers_type') or 'daily_vespers'}`, "
                f"Compline=`{v.get('compline_type') or 'small_compline'}`, "
                f"Hours=`{v.get('hours_type') or 'structure_standard'}`, "
                f"Matins=`{v.get('matins_type') or 'daily_matins'}`, "
                f"Doxology=`{v.get('doxology_type')}`, Polyeleos=`{v.get('has_polyeleos')}`"
            )
            if v.get("water_blessing"):
                lines.append(f"- **Water Blessing:** `{v.get('water_blessing')}`")
            kat_id = (row["kat"].get("katavasia_id") or row["kat"].get("id")) if isinstance(row["kat"], dict) else row["kat"]
            if kat_id:
                lines.append(f"- **Katavasia:** `{kat_id}`")
            if isinstance(row["fast"], dict) and row["fast"]:
                fast_desc = row["fast"].get("note") or row["fast"].get("type", "standard")
                vest_obj = row["vest"] if isinstance(row["vest"], dict) else {}
                vest_desc = vest_obj.get("color", "bright")
                if vest_obj.get("alt"):
                    vest_desc = f"{vest_desc} (alt: {vest_obj['alt']})"
                lines.append(f"- **Fasting:** `{row['fast'].get('type', 'standard')}` ({fast_desc}) | **Vestments:** `{vest_desc}`")
            if mode == "clergy-rubrics" and row["rub"].get("_trace"):
                lines.append(f"- **Trace:** `{' | '.join(row['rub']['_trace'])}`")
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Deterministic UGCC Parish Schedule Markdown Exporter")
    p.add_argument("--start", required=True, help="Start civil date (YYYY-MM-DD)")
    p.add_argument("--end", required=True, help="End civil date (YYYY-MM-DD)")
    p.add_argument("--regime", choices=list(REGIME_TO_ENGINE_ARGS.keys()), default="full_gregorian")
    p.add_argument("--temple-archetype", choices=["none", "lord", "theotokos", "vigil_or_polyeleos_saint", "simple_saint"], default="simple_saint")
    p.add_argument("--temple-feast", default=None, help="Temple feast MM-DD")
    p.add_argument("--temple-patron", default="St. Nicholas")
    p.add_argument("--mode", choices=["flyer", "full-parish", "clergy-rubrics"], default="full-parish")
    p.add_argument("--out", default=None, help="Optional output .md file path")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_arg_parser().parse_args(argv)
    start_dt = date.fromisoformat(args.start)
    end_dt = date.fromisoformat(args.end)
    temple_feast = _parse_mm_dd(args.temple_feast)

    md = generate_schedule_markdown(
        start_date=start_dt,
        end_date=end_dt,
        regime=args.regime,
        temple_archetype=args.temple_archetype,
        temple_feast=temple_feast,
        temple_patron=args.temple_patron,
        mode=args.mode,
    )
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(md, encoding="utf-8")
        print(f"Wrote {out_path} ({len(md)} bytes)")
    else:
        print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
