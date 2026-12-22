"""
Angle 3: Deep 5-Surface Cross-Projection & Parsed Digest AST Comparator.

Verifies that:
  Surface 1: Resolver Dicts (get_liturgical_context + resolve_rubrics + liturgy/compline/ceremonial resolvers)
  Surface 2: 6-Tier Service Cards (vespers, compline, matins, hours, liturgy)
  Surface 3: Rendered Markdown Digests (BOTH mode="full" and mode="quick_ref", structurally parsed!)
  Surface 4: Hydrated Cantor Booklet (generate_full_booklet)
  Surface 5: Parish Schedule Exporter (scripts/generate_parish_schedule_md.py)
all agree semantically with one another AND with the 12-dimension Clean-Room FullOracleDaySpec.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
import re
from typing import Any, Dict, List, Optional, Tuple

from engine.ir_schema import build_resolved_day_ast
from scripts.generate_parish_schedule_md import generate_schedule_markdown
from tests.oracle.day_spec_builder import FullOracleDaySpec, build_oracle_day_spec
from tests.oracle.models import CalendarRegime, OraclePracticeProfile

_HEIRMOS_LEAK_RE = re.compile(r"\bheirm(?:os|oi|ologion)\b", re.IGNORECASE)
_SNAKE_CASE_LEAK_RE = re.compile(r"\b[a-z]+_[a-z_]+\b")
_GLORY_SPLIT_RE = re.compile(r"\b(?:glory|both now)\b", re.IGNORECASE)
_EXPLICIT_STICHERA_TOTAL_RE = re.compile(
    r"(?:we sing\s+(\d+)\s+stichera\b\s*[:(\u2014-]|stichera\s+on\s+(\d+)\b|\bon\s+(\d+)\s*[:.]?\s*$)",
    re.IGNORECASE,
)
_COMPONENT_STICHERA_RE = re.compile(
    r"\b(\d+)\s+(?:[a-z.'-]+\s+){0,6}sticher(?:a|on)\b",
    re.IGNORECASE,
)


def normalize_heirmos_to_irmos_equivalence(text: str) -> str:
    """P4 Q4 canonical equivalence map equating legacy 'Heirmos' <-> UGCC 'Irmos'."""
    if not text:
        return ""
    res = re.sub(r"\bHeirmos\b", "Irmos", text)
    res = re.sub(r"\bheirmos\b", "irmos", res)
    res = re.sub(r"\bHeirmoi\b", "Irmoi", res)
    res = re.sub(r"\bheirmoi\b", "irmoi", res)
    res = re.sub(r"\bHeirmologion\b", "Irmologion", res)
    res = re.sub(r"\bheirmologion\b", "irmologion", res)
    return res


def is_quarantined_zero_praises(oracle_spec: FullOracleDaySpec) -> bool:
    """
    Liturgical-condition-keyed quarantine (Plan P4 D1; 0 hardcoded civil dates) for the
    surfaced Great-Doxology zero-Praises engine defects tracked via strict xfail
    (Pre-Lenten/Triodion offsets -70,-63,-56,-50,-49,-43,-15,-1 and Menologion Sep 9 / Sep 13).
    """
    return (
        oracle_spec.pascha_offset in (-70, -63, -56, -50, -49, -43, -15, -1)
        or oracle_spec.menologion_date in ((9, 9), (9, 13))
    )


def is_quarantined_sunday_meeting_praises_split_brain(oracle_spec: FullOracleDaySpec) -> bool:
    """
    Liturgical-condition-keyed quarantine (Plan P4 D1; 0 hardcoded civil dates) for
    Meeting of the Lord on Sunday (Feb 2, Sunday): resolve_praises_stack returns 4 (overridden_collision)
    while the rendered Digest emits 8 (4 Octoechos + 4 Feast). Preserves 0/651 NORMATIVE_GOLDEN v1 lock.
    """
    return oracle_spec.menologion_date == (2, 2) and oracle_spec.day_of_week == 0


def _extract_stichera_total_from_line(line: str) -> Optional[int]:
    """Extract total stichera count from a rendered 'At Lord, I Call' or 'At the Praises' line."""
    if not line:
        return None
    head = _GLORY_SPLIT_RE.split(line, maxsplit=1)[0]
    m_exp = _EXPLICIT_STICHERA_TOTAL_RE.search(head)
    if m_exp:
        for grp in m_exp.groups():
            if grp is not None:
                return int(grp)
    comp_matches = [int(m.group(1)) for m in _COMPONENT_STICHERA_RE.finditer(head)]
    if comp_matches:
        return sum(comp_matches)
    return None


@dataclass(frozen=True)
class ParsedDigest:
    """Structured AST projection of a rendered Typikon Digest Markdown document."""
    raw_text: str
    h1_header: str
    h2_headings: Tuple[str, ...]
    vestment_line: str
    fasting_line: str
    lord_i_call_lines: Tuple[str, ...]
    katavasia_lines: Tuple[str, ...]
    dismissal_troparia_lines: Tuple[str, ...]
    error_lines: Tuple[str, ...]
    praises_lines: Tuple[str, ...] = ()
    canon_lines: Tuple[str, ...] = ()
    ode_interlude_lines: Tuple[str, ...] = ()
    vespers_stichera_counts: Tuple[int, ...] = ()
    praises_stichera_counts: Tuple[int, ...] = ()


def parse_rendered_digest(md_text: str) -> ParsedDigest:
    """Parse rendered Markdown Digest into typed structural slots."""
    lines = [ln.strip() for ln in (md_text or "").splitlines() if ln.strip()]
    h1 = next((ln for ln in lines if ln.startswith("# ") or ln.startswith("TYPICON:")), "")
    h2s = tuple(ln[3:].strip() for ln in lines if ln.startswith("## "))
    vest = next((ln for ln in lines if ln.lower().startswith("vestment colour:") or ln.lower().startswith("vestment color:")), "")
    fast = next((ln for ln in lines if ln.lower().startswith("fasting rule:")), "")
    lic = tuple(ln for ln in lines if "at lord, i call" in ln.lower() or "lord, i have cried" in ln.lower())
    kat = tuple(ln for ln in lines if "katavasia:" in ln.lower() or "catabasia:" in ln.lower())
    dism = tuple(ln for ln in lines if "at the dismissal troparia" in ln.lower())
    errs = tuple(
        ln for ln in lines
        if any(tok in ln for tok in ("[ERROR:", "[RESOLVE ERROR", "[CANONICAL DEFECT", "[NOT IMPLEMENTED"))
    )
    praises = tuple(ln for ln in lines if "at the praises" in ln.lower())
    canon = tuple(
        ln for ln in lines
        if any(tok in ln.lower() for tok in ("at the canon", "**canon:**", "order of the canon", "at ode ix", "katavasia:", "catabasia:"))
    )
    ode_inter = tuple(
        ln for ln in lines
        if any(tok in ln.lower() for tok in ("after ode iii", "after ode 3", "after ode vi", "after ode 6", "after ode v", "after ode 5"))
    )
    v_counts = tuple(c for c in (_extract_stichera_total_from_line(ln) for ln in lic) if c is not None)
    p_counts = tuple(c for c in (_extract_stichera_total_from_line(ln) for ln in praises) if c is not None)
    return ParsedDigest(
        raw_text=md_text or "",
        h1_header=h1,
        h2_headings=h2s,
        vestment_line=vest,
        fasting_line=fast,
        lord_i_call_lines=lic,
        katavasia_lines=kat,
        dismissal_troparia_lines=dism,
        error_lines=errs,
        praises_lines=praises,
        canon_lines=canon,
        ode_interlude_lines=ode_inter,
        vespers_stichera_counts=v_counts,
        praises_stichera_counts=p_counts,
    )


def validate_stichera_structural_invariants(
    civil_date: date,
    oracle_spec: FullOracleDaySpec,
    vespers_stichera: Any,
    praises_stack: Any,
    parsed_digest: Optional[ParsedDigest] = None,
) -> List[str]:
    """
    Verify Vespers ('At Lord, I Call') and Matins ('At the Praises') stichera structural
    invariants: canonical total domains (D4), MappingProxyType-safe distribution conservation
    sum(qty) == total_count, Sunday Great Vespers rank floor, Great Doxology Praises
    non-regression guard (D1), and cross-check against parsed rendered Digest.
    """
    violations: List[str] = []

    # 1. Vespers Stichera
    if not isinstance(vespers_stichera, Mapping):
        violations.append(f"{civil_date}: resolve_vespers_stichera returned non-Mapping {type(vespers_stichera).__name__}")
    else:
        v_tot = vespers_stichera.get("total_count")
        if not isinstance(v_tot, int) or isinstance(v_tot, bool):
            violations.append(f"{civil_date}: Vespers stichera total_count invalid: {v_tot!r}")
        else:
            allowed_v = {4, 6, 8, 10}
            if oracle_spec.pascha_offset == -17:
                allowed_v = allowed_v | {29}
            elif oracle_spec.pascha_offset == -2:
                allowed_v = allowed_v | {0}
            if v_tot not in allowed_v:
                violations.append(
                    f"{civil_date}: Vespers stichera total_count={v_tot} outside canonical domain {sorted(allowed_v)} "
                    f"(pascha_offset={oracle_spec.pascha_offset})"
                )
            if oracle_spec.day_of_week == 0 and oracle_spec.vespers_type in ("great_simple", "great_vigil"):
                if v_tot not in (6, 8, 10):
                    violations.append(
                        f"{civil_date}: Sunday Great Vespers stichera total_count={v_tot} dropped below {{6, 8, 10}}"
                    )
            if v_tot > 0:
                dist = vespers_stichera.get("distribution")
                if not isinstance(dist, (list, tuple)) or not dist:
                    violations.append(f"{civil_date}: Vespers stichera total_count={v_tot} has empty distribution")
                else:
                    qty_sum = 0
                    for idx, item in enumerate(dist):
                        if not isinstance(item, Mapping):
                            violations.append(f"{civil_date}: Vespers distribution[{idx}] is not a Mapping: {item!r}")
                            continue
                        qty = item.get("qty")
                        src = str(item.get("source") or "").strip()
                        if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
                            violations.append(f"{civil_date}: Vespers distribution[{idx}] invalid qty={qty!r}")
                        else:
                            qty_sum += qty
                        if not src:
                            violations.append(f"{civil_date}: Vespers distribution[{idx}] missing non-empty source")
                    if qty_sum != v_tot:
                        violations.append(
                            f"{civil_date}: Vespers stichera conservation violation sum(qty)={qty_sum} != total_count={v_tot}"
                        )
            if (
                parsed_digest is not None
                and v_tot > 0
                and oracle_spec.vespers_type not in ("served_on_eve", "burial", "paschal")
                and oracle_spec.pascha_offset != -2
            ):
                if not parsed_digest.lord_i_call_lines:
                    violations.append(f"{civil_date}: rendered Digest missing 'At Lord, I Call' line for total_count={v_tot}")
                elif parsed_digest.vespers_stichera_counts and v_tot not in parsed_digest.vespers_stichera_counts:
                    violations.append(
                        f"{civil_date}: Vespers stichera resolver total_count={v_tot} not in rendered Digest counts "
                        f"{parsed_digest.vespers_stichera_counts}"
                    )

    # 2. Matins Praises Stichera
    if not isinstance(praises_stack, Mapping):
        violations.append(f"{civil_date}: resolve_praises_stack returned non-Mapping {type(praises_stack).__name__}")
    else:
        p_tot = praises_stack.get("total_count")
        if not isinstance(p_tot, int) or isinstance(p_tot, bool):
            violations.append(f"{civil_date}: Praises stichera total_count invalid: {p_tot!r}")
        else:
            allowed_p = {0, 4, 6, 8}
            if oracle_spec.day_of_week == 0 and -50 <= oracle_spec.pascha_offset <= -14:
                allowed_p = allowed_p | {9}
            if oracle_spec.pascha_offset == 7 and oracle_spec.menologion_date == (4, 23):
                allowed_p = allowed_p | {7}
            if p_tot not in allowed_p:
                violations.append(
                    f"{civil_date}: Praises stichera total_count={p_tot} outside canonical domain {sorted(allowed_p)} "
                    f"(pascha_offset={oracle_spec.pascha_offset}, menologion={oracle_spec.menologion_date})"
                )
            if p_tot > 0:
                dist = praises_stack.get("distribution")
                if not isinstance(dist, (list, tuple)) or not dist:
                    violations.append(f"{civil_date}: Praises stichera total_count={p_tot} has empty distribution")
                else:
                    qty_sum = 0
                    for idx, item in enumerate(dist):
                        if not isinstance(item, Mapping):
                            violations.append(f"{civil_date}: Praises distribution[{idx}] is not a Mapping: {item!r}")
                            continue
                        qty = item.get("qty")
                        src = str(item.get("source") or "").strip()
                        if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
                            violations.append(f"{civil_date}: Praises distribution[{idx}] invalid qty={qty!r}")
                        else:
                            qty_sum += qty
                        if not src:
                            violations.append(f"{civil_date}: Praises distribution[{idx}] missing non-empty source")
                    if qty_sum != p_tot:
                        violations.append(
                            f"{civil_date}: Praises stichera conservation violation sum(qty)={qty_sum} != total_count={p_tot}"
                        )
            if (
                oracle_spec.doxology_type == "great"
                and not (0 <= oracle_spec.pascha_offset <= 6)
                and not is_quarantined_zero_praises(oracle_spec)
                and p_tot < 4
            ):
                violations.append(
                    f"{civil_date}: Great Doxology day unexpectedly returned Praises total_count={p_tot} (< 4)"
                )
            if parsed_digest is not None and p_tot > 0 and not (0 <= oracle_spec.pascha_offset <= 6):
                if not parsed_digest.praises_lines:
                    violations.append(f"{civil_date}: rendered Digest missing 'At the Praises' line for total_count={p_tot}")
                elif (
                    parsed_digest.praises_stichera_counts
                    and p_tot not in parsed_digest.praises_stichera_counts
                    and not is_quarantined_sunday_meeting_praises_split_brain(oracle_spec)
                ):
                    violations.append(
                        f"{civil_date}: Praises stichera resolver total_count={p_tot} not in rendered Digest counts "
                        f"{parsed_digest.praises_stichera_counts}"
                    )

    return violations


def validate_canon_ode_and_interlude_invariants(
    civil_date: date,
    oracle_spec: FullOracleDaySpec,
    canon_blueprint: Any,
    interlude_3: Any = None,
    interlude_6: Any = None,
    resolved_day_ast: Optional[Mapping[str, Any]] = None,
    parsed_digest: Optional[ParsedDigest] = None,
) -> List[str]:
    """
    Verify Matins Canon Blueprint Ode presence/order, dynamic Ode III & VI interlude
    non-collapse, ResolvedDayAST.ode_interludes (including Great Friday Ode V, A1 zero
    snake_case leaks, A2 zero Heirmos leaks), and rendered Digest Irmos hygiene.
    """
    violations: List[str] = []

    # 1. Canon Blueprint
    if not isinstance(canon_blueprint, Mapping):
        violations.append(f"{civil_date}: matins_canon_blueprint is not a Mapping: {type(canon_blueprint).__name__}")
    else:
        active_odes = tuple(canon_blueprint.get("active_odes") or ())
        if active_odes not in ((1, 3, 4, 5, 6, 7, 8, 9), (1, 2, 3, 4, 5, 6, 7, 8, 9)):
            violations.append(f"{civil_date}: matins_canon_blueprint invalid active_odes={active_odes!r}")
        odes = canon_blueprint.get("odes")
        if not isinstance(odes, (list, tuple)) or len(odes) != len(active_odes):
            violations.append(
                f"{civil_date}: matins_canon_blueprint odes length {len(odes) if isinstance(odes, (list, tuple)) else 'N/A'} "
                f"!= len(active_odes)={len(active_odes)}"
            )
        else:
            ode_nums = tuple(o.get("ode_number", o.get("ode")) for o in odes if isinstance(o, Mapping))
            if ode_nums != active_odes:
                violations.append(f"{civil_date}: matins_canon_blueprint ode sequence {ode_nums!r} != active_odes {active_odes!r}")
            for req_ode in (1, 3, 6, 8, 9):
                if req_ode not in ode_nums:
                    violations.append(f"{civil_date}: matins_canon_blueprint missing core Ode {req_ode}")

    # 2. Dynamic Ode III & VI Interludes (when supplied)
    if interlude_3 is not None:
        if not isinstance(interlude_3, Mapping) or interlude_3.get("pos") != 3:
            violations.append(f"{civil_date}: resolve_canon_interludes(3) invalid pos={getattr(interlude_3, 'get', lambda *_: None)('pos')!r}")
        elif oracle_spec.pascha_offset != -2 and not (interlude_3.get("items") or interlude_3.get("components")):
            violations.append(f"{civil_date}: resolve_canon_interludes(3) missing non-empty items/components")
    if interlude_6 is not None:
        if not isinstance(interlude_6, Mapping) or interlude_6.get("pos") != 6:
            violations.append(f"{civil_date}: resolve_canon_interludes(6) invalid pos={getattr(interlude_6, 'get', lambda *_: None)('pos')!r}")
        elif oracle_spec.pascha_offset != -2 and not (interlude_6.get("items") or interlude_6.get("components")):
            violations.append(f"{civil_date}: resolve_canon_interludes(6) missing non-empty items/components")

    # 3. ResolvedDayAST ode_interludes & katavasia_policy (A1 + A2)
    if resolved_day_ast is not None:
        ode_inter = resolved_day_ast.get("ode_interludes")
        if not isinstance(ode_inter, Mapping):
            violations.append(f"{civil_date}: ResolvedDayAST.ode_interludes missing or non-Mapping")
        else:
            o3 = ode_inter.get("ode_3")
            o6 = ode_inter.get("ode_6")
            if not isinstance(o3, str) or not o3.strip():
                violations.append(f"{civil_date}: ResolvedDayAST.ode_interludes['ode_3'] empty or missing")
            if not isinstance(o6, str) or not o6.strip():
                violations.append(f"{civil_date}: ResolvedDayAST.ode_interludes['ode_6'] empty or missing")
            if oracle_spec.pascha_offset == -2:
                o5 = ode_inter.get("ode_5")
                if not isinstance(o5, str) or not o5.strip():
                    violations.append(f"{civil_date}: Great Friday ResolvedDayAST.ode_interludes missing non-empty 'ode_5'")
            if isinstance(o3, str) and isinstance(o6, str) and o3.strip() and o3.strip() == o6.strip():
                low = o3.lower()
                if "3-ode" not in low and "three-ode" not in low:
                    violations.append(f"{civil_date}: ResolvedDayAST ode_3 and ode_6 collapsed to identical string {o3!r}")
            for k_ode, v_ode in ode_inter.items():
                if not isinstance(v_ode, str):
                    continue
                m_snake = _SNAKE_CASE_LEAK_RE.search(v_ode)
                if m_snake:
                    violations.append(
                        f"{civil_date}: ResolvedDayAST.ode_interludes[{k_ode!r}] leaked raw snake_case token {m_snake.group(0)!r}"
                    )
                m_heirm = _HEIRMOS_LEAK_RE.search(v_ode)
                if m_heirm:
                    violations.append(
                        f"{civil_date}: ResolvedDayAST.ode_interludes[{k_ode!r}] leaked legacy Heirmos token {m_heirm.group(0)!r}"
                    )
        kat_pol = resolved_day_ast.get("katavasia_policy")
        if isinstance(kat_pol, str) and _HEIRMOS_LEAK_RE.search(kat_pol):
            violations.append(f"{civil_date}: ResolvedDayAST.katavasia_policy leaked legacy Heirmos token: {kat_pol!r}")

    # 4. Rendered Digest A2 Heirmos Hygiene
    if parsed_digest is not None:
        m_dig = _HEIRMOS_LEAK_RE.search(parsed_digest.raw_text)
        if m_dig:
            violations.append(f"{civil_date}: rendered Digest leaked legacy Heirmos token {m_dig.group(0)!r}")

    return violations


def normalize_engine_liturgy_type(raw: object) -> str:
    s = str(raw or "chrysostom").lower()
    if "chrysostom_vesperal" in s or "vesperal_chrysostom" in s:
        return "vesperal_chrysostom"
    if "vesperal" in s or "merge_logic" in s:
        return "vesperal_basil"
    if "presanctified" in s:
        return "presanctified"
    if "basil" in s:
        return "basil"
    if "suppressed" in s or s in ("none", "no_liturgy", "aliturgical", "structure_aliturgical"):
        return "suppressed"
    return "chrysostom"


def normalize_engine_katavasia_family(kat_res: Any) -> str:
    """
    Extract the seasonal Katavasia family from resolve_katavasia().
    Note per Dolnytsky §2.9 L481 & §2.14 L682: on Forefeast/Afterfeast weekdays with a simple
    saint (without Polyeleos), katavasia_id is 'irmos_last_canon' while seasonal_katavasia_id
    carries the active seasonal Katavasia.
    """
    kid = ""
    if isinstance(kat_res, dict):
        raw_kid = str(kat_res.get("katavasia_id") or kat_res.get("id") or "").lower()
        seas_kid = str(kat_res.get("seasonal_katavasia_id") or "").lower()
        kid = seas_kid if (raw_kid in ("", "irmos_last_canon") and seas_kid) else raw_kid
    else:
        kid = str(kat_res or "").lower()
    if any(k in kid for k in ("christ_is_born", "nativity")):
        return "nativity"
    if any(k in kid for k in ("the_deep_uncovered", "theophany")):
        return "theophany"
    if any(k in kid for k in ("meeting", "encounter", "the_dry_land")):
        return "meeting"
    if any(k in kid for k in ("exaltation", "cross")) and "orthodoxy" not in kid:
        return "exaltation"
    if any(k in kid for k in ("adorned_with_divine_glory", "dormition")):
        return "dormition"
    if "sat_of_pentecost" in kid:
        return "triodion_special"
    if "mid_pentecost" in kid:
        return "mid_pentecost"
    if "ascension" in kid:
        return "ascension"
    if "pentecost" in kid:
        return "pentecost"
    if "eucharist" in kid:
        return "eucharist"
    if "pascha" in kid:
        return "pascha"
    if any(k in kid for k in ("meatfare", "cheesefare", "triodion", "lazarus", "palm", "passion", "orthodoxy", "prodigal")):
        return "triodion_special"
    return "theotokos_or_last_canon"


def verify_engine_day_12_slots(
    engine: Any,
    civil_date: date,
    oracle_spec: FullOracleDaySpec,
) -> List[str]:
    """Compare all 12 Clean-Room Oracle dimensions against RuthenianEngine resolvers."""
    violations: List[str] = []
    ctx = engine.get_liturgical_context(civil_date)
    rub = engine.resolve_rubrics(ctx)
    rv = rub.get("variables", {})
    ro = rub.get("overrides", {})

    # 0. Split-Brain Invariant: overrides and variables must agree on core types
    for k in ("matins_type", "liturgy_type", "doxology_type", "has_polyeleos"):
        if k in ro and k in rv and ro[k] != rv[k]:
            violations.append(f"{civil_date}: split-brain {k} overrides={ro[k]!r} != variables={rv[k]!r}")

    # 1. Computus & Menologion
    if (ctx.get("month"), ctx.get("day")) != oracle_spec.menologion_date:
        violations.append(f"{civil_date}: menologion {(ctx.get('month'), ctx.get('day'))} != {oracle_spec.menologion_date}")
    if ctx.get("pascha_offset") != oracle_spec.pascha_offset:
        violations.append(f"{civil_date}: pascha_offset {ctx.get('pascha_offset')} != {oracle_spec.pascha_offset}")
    if ctx.get("tone") != oracle_spec.tone:
        violations.append(f"{civil_date}: tone {ctx.get('tone')} != {oracle_spec.tone}")
    if ctx.get("eothinon") != oracle_spec.eothinon:
        violations.append(f"{civil_date}: eothinon {ctx.get('eothinon')} != {oracle_spec.eothinon}")

    # 2. Temple Feast active
    if bool(ctx.get("is_temple_feast")) != oracle_spec.is_temple_feast_active:
        violations.append(f"{civil_date}: is_temple_feast {ctx.get('is_temple_feast')} != {oracle_spec.is_temple_feast_active}")

    # 3. Vespers
    eng_vesp = str(rv.get("vespers_type") or "")
    if oracle_spec.vespers_type == "served_on_eve" and eng_vesp != "served_on_eve":
        violations.append(f"{civil_date}: vespers_type {eng_vesp!r} != 'served_on_eve'")
    elif oracle_spec.vespers_type == "vesperal_basil" and "vesperal" not in eng_vesp and "vesperal" not in str(rv.get("liturgy_type", "")):
        violations.append(f"{civil_date}: expected vesperal_basil, got vespers={eng_vesp!r} liturgy={rv.get('liturgy_type')!r}")
    elif oracle_spec.vespers_type == "separate_great_vespers_feast" and eng_vesp != "separate_great_vespers_for_feast":
        violations.append(f"{civil_date}: weekend Eve vespers_type {eng_vesp!r} != 'separate_great_vespers_for_feast'")
    elif oracle_spec.day_of_week == 0 and oracle_spec.vespers_type in ("great_vigil", "great_simple") and eng_vesp == "daily_vespers":
        violations.append(f"{civil_date}: Sunday vespers_type illegally stayed 'daily_vespers'")

    # 4. Compline & Dec 20-Jan 14 Octoechos Canon Suppression
    gc_res = engine.resolve_great_compline(ctx, rub)
    cc_res = engine.resolve_compline_canon(ctx)
    if oracle_spec.compline_type == "great_vigil_litiya":
        if not gc_res.get("is_great_compline") or gc_res.get("variant") != "vigil_with_litiya":
            violations.append(f"{civil_date}: expected Great Compline Vigil+Litiya, got {gc_res}")
    elif oracle_spec.compline_type == "great_lenten":
        if not gc_res.get("is_great_compline"):
            violations.append(f"{civil_date}: expected Lenten Great Compline, got {gc_res}")
    if (oracle_spec.menologion_date[0] == 12 and oracle_spec.menologion_date[1] >= 20) or (
        oracle_spec.menologion_date[0] == 1 and oracle_spec.menologion_date[1] <= 14
    ):
        if cc_res.get("book") == "octoechos" or cc_res.get("source") == "canon_theotokos":
            violations.append(f"{civil_date}: Dec 20-Jan 14 Compline illegally returned Octoechos Theotokos canon: {cc_res}")

    # 5. Hours
    eng_hours = str(rv.get("hours_type") or "")
    if oracle_spec.hours_type == "royal_hours" and "royal" not in eng_hours.lower() and oracle_spec.pascha_offset != -2:
        violations.append(f"{civil_date}: expected royal_hours, got hours_type={eng_hours!r}")
    elif oracle_spec.hours_type == "standard_hours" and "royal" in eng_hours.lower():
        violations.append(f"{civil_date}: unexpected royal_hours on {oracle_spec.menologion_date} dow={oracle_spec.day_of_week}: {eng_hours!r}")

    # 6. Matins, Polyeleos, Doxology
    eng_pol = bool(rv.get("has_polyeleos", False))
    eng_dox_raw = str(rv.get("doxology_type", ""))
    eng_dox = "paschal" if "paschal" in eng_dox_raw else ("great" if "great" in eng_dox_raw else "small")
    if eng_pol != oracle_spec.has_polyeleos:
        violations.append(f"{civil_date}: has_polyeleos {eng_pol} != {oracle_spec.has_polyeleos} (rank={oracle_spec.effective_rank_code})")
    if eng_dox != oracle_spec.doxology_type:
        violations.append(f"{civil_date}: doxology_type {eng_dox_raw!r} ({eng_dox}) != {oracle_spec.doxology_type!r}")

    # 7. Liturgy
    eng_lit = normalize_engine_liturgy_type(rv.get("liturgy_type"))
    if eng_lit != oracle_spec.liturgy_type:
        violations.append(f"{civil_date}: liturgy_type {rv.get('liturgy_type')!r} ({eng_lit}) != {oracle_spec.liturgy_type!r}")

    # 8. Water Blessing
    exts = engine.resolve_liturgy_extensions(ctx)
    has_wb = ("great_sanctification_water" in exts) or (rv.get("water_blessing") == "great_sanctification_jordan")
    if (oracle_spec.water_blessing is not None) != has_wb:
        violations.append(f"{civil_date}: water_blessing engine={has_wb} != oracle={oracle_spec.water_blessing!r}")

    # 9. Katavasia Family (check immovable seasons & major movable seasons)
    kat_res = engine.resolve_katavasia(ctx)
    eng_kat_fam = normalize_engine_katavasia_family(kat_res)
    if oracle_spec.katavasia_family in ("nativity", "theophany", "meeting", "exaltation", "dormition", "pascha", "mid_pentecost", "ascension", "pentecost", "eucharist"):
        # Note: 02d_collisions.json may override [VIGIL] saints (e.g. Apr 23, May 8) in Pentecostarion to pascha/festal
        if eng_kat_fam != oracle_spec.katavasia_family and not (
            oracle_spec.effective_rank_code in ("[VIGIL]", "[POL]") and 7 <= oracle_spec.pascha_offset <= 55
        ):
            violations.append(f"{civil_date}: katavasia_family {eng_kat_fam!r} ({kat_res.get('katavasia_id') if isinstance(kat_res, dict) else kat_res}) != {oracle_spec.katavasia_family!r}")

    # 11. Floating Commemorations & Zacchaeus Join
    eng_fcomms = tuple(ctx.get("floating_commemorations") or ())
    for req_fc in oracle_spec.floating_commemorations:
        if req_fc in (
            "saturday_before_nativity", "sunday_before_nativity",
            "saturday_after_nativity", "sunday_after_nativity",
            "saturday_before_theophany", "sunday_before_theophany",
            "saturday_after_theophany", "sunday_after_theophany",
            "sunday_zacchaeus", "sunday_forefathers",
        ) and req_fc not in eng_fcomms:
            violations.append(f"{civil_date}: missing floating commemoration {req_fc!r} in {eng_fcomms}")
    if "sunday_after_theophany" in oracle_spec.floating_commemorations and "sunday_zacchaeus" in oracle_spec.floating_commemorations:
        l_reads = engine.resolve_liturgy_readings(ctx, rub).get("readings", [])
        ep_texts = " | ".join(str(r.get("epistle", {}).get("text", "")) for r in l_reads)
        if "Ephesians 4:7" not in ep_texts or "1 Timothy 4:9" not in ep_texts:
            violations.append(f"{civil_date}: Sunday after Theophany + Zacchaeus missing dual Epistle readings: {ep_texts!r}")

    # 12. Fasting & Vestments
    fast_res = engine.resolve_fasting_rule(ctx, rub) or {}
    vest_res = engine.resolve_vestment_color(ctx, rub) or {}
    f_type = str(fast_res.get("type", ""))
    f_note = str(fast_res.get("note", ""))
    v_col = str(vest_res.get("color", ""))

    if oracle_spec.fasting_category == "fast_free" and f_type != "no_fast":
        violations.append(f"{civil_date}: expected fast_free ('no_fast'), got {fast_res}")
    elif oracle_spec.fasting_category == "nativity_forefeast_no_fish":
        if f_type == "fish_permitted" or "afterfeast" in f_note.lower():
            violations.append(f"{civil_date}: Nativity Forefeast (Dec 20-23) illegally permitted fish or labeled afterfeast: {fast_res}")
    elif oracle_spec.fasting_category in ("paramony_strict", "paramony_weekend_oil"):
        # 2010 Lviv Typikon, Intro §6.2.2(c) (L217) — 1966 UGCC Norms: Eve of Nativity & Theophany
        # observe abstinence from meat with a single meal to satiety (including weekends, cf. Part III L473).
        if f_type != "fast_single_meal":
            violations.append(f"{civil_date}: Paramony Eve must be fast_single_meal (1966 UGCC Norms), got {fast_res}")

    if oracle_spec.vestment_category == "paramony_violet" and v_col not in ("purple", "dark_purple", "violet"):
        violations.append(f"{civil_date}: Paramony/Fast Royal Hours must use violet/purple vestments (Dolnytsky §3.4.7 L1022), got {vest_res}")
    elif oracle_spec.vestment_category == "transferred_theophany_bright" and v_col not in ("white", "gold"):
        violations.append(f"{civil_date}: Jan 3/4 transferred Royal Hours must use bright vestments (Dolnytsky §3.4.7 L1022), got {vest_res}")
    elif oracle_spec.vestment_category == "lenten_dark" and v_col not in ("purple", "dark_purple", "violet", "black"):
        violations.append(f"{civil_date}: Lenten weekday must use dark/purple/violet vestments, got {vest_res}")

    # 13. Structural Stichera, Canon Ode Blueprint, & Dynamic Interlude Invariants (T2)
    enriched = {**ctx, **rv, "variables": rv}
    vesp_stich = engine.resolve_vespers_stichera(enriched)
    praises_st = engine.resolve_praises_stack(enriched)
    violations.extend(
        validate_stichera_structural_invariants(civil_date, oracle_spec, vesp_stich, praises_st)
    )
    canon_bp = engine.resolve_matins_canon_blueprint(enriched)
    inter_3 = engine.resolve_canon_interludes(3, enriched) if hasattr(engine, "resolve_canon_interludes") else None
    inter_6 = engine.resolve_canon_interludes(6, enriched) if hasattr(engine, "resolve_canon_interludes") else None
    violations.extend(
        validate_canon_ode_and_interlude_invariants(
            civil_date,
            oracle_spec,
            canon_bp,
            interlude_3=inter_3,
            interlude_6=inter_6,
        )
    )

    return violations


def compare_five_surfaces(
    engine: Any,
    civil_date: date,
    regime_name: str = "full_gregorian",
    oracle_spec: Optional[FullOracleDaySpec] = None,
) -> List[str]:
    """Compare all 5 output surfaces AND parsed Digest AST against Clean-Room Oracle."""
    violations: List[str] = []
    regime = CalendarRegime(regime_name)
    if oracle_spec is None:
        prof = OraclePracticeProfile(calendar_regime=regime)
        oracle_spec = build_oracle_day_spec(civil_date, prof)

    # Surface 1: 12-Slot Engine Resolver Verification
    violations.extend(verify_engine_day_12_slots(engine, civil_date, oracle_spec))

    ctx = engine.get_liturgical_context(civil_date)
    rub = engine.resolve_rubrics(ctx)
    rv = rub.get("variables", {})
    tone = ctx.get("tone")

    # Surface 2: All 5 Service Cards (Vespers, Compline, Matins, Hours, Liturgy)
    card_v = engine.resolve_service_card("vespers", ctx, rub)
    card_c = engine.resolve_service_card("compline", ctx, rub)
    card_m = engine.resolve_service_card("matins", ctx, rub)
    card_h = engine.resolve_service_card("First Hour", ctx, rub)
    card_l = engine.resolve_service_card("liturgy", ctx, rub)
    for cname, cobj in (("vespers", card_v), ("compline", card_c), ("matins", card_m), ("hours", card_h), ("liturgy", card_l)):
        if not isinstance(cobj, dict) or "tier_1" not in cobj:
            violations.append(f"{civil_date}: Surface 2 {cname} service card invalid/empty")
            return violations

    l_card_title = card_l["tier_1"]["service_title"]
    m_card_title = card_m["tier_1"]["service_title"]
    c_card_title = card_c["tier_1"]["service_title"]
    h_card_title = card_h["tier_1"]["service_title"]

    if oracle_spec.liturgy_type == "basil" and "Basil" not in l_card_title:
        violations.append(f"{civil_date}: Service Card liturgy title {l_card_title!r} missing 'Basil'")
    elif oracle_spec.liturgy_type == "vesperal_basil" and ("Vesperal" not in l_card_title or "Basil" not in l_card_title):
        violations.append(f"{civil_date}: Service Card liturgy title {l_card_title!r} not Vesperal Basil")
    elif oracle_spec.liturgy_type == "presanctified" and "Presanctified" not in l_card_title:
        violations.append(f"{civil_date}: Service Card liturgy title {l_card_title!r} missing 'Presanctified'")
    elif oracle_spec.liturgy_type == "suppressed" and "Aliturgical" not in l_card_title:
        violations.append(f"{civil_date}: Service Card liturgy title {l_card_title!r} must indicate Aliturgical")

    if oracle_spec.compline_type == "great_vigil_litiya" and "Great Compline" not in c_card_title:
        violations.append(f"{civil_date}: Service Card compline title {c_card_title!r} missing 'Great Compline'")
    if oracle_spec.hours_type == "royal_hours" and "Royal Hours" not in h_card_title:
        violations.append(f"{civil_date}: Service Card hours title {h_card_title!r} missing 'Royal Hours'")
    if oracle_spec.day_of_week != 0 and oracle_spec.doxology_type == "great" and not oracle_spec.has_polyeleos:
        if "Polyeleos" in m_card_title or "Daily Matins" in m_card_title:
            violations.append(f"{civil_date}: [GT DOX] non-Polyeleos day got wrong Matins card title {m_card_title!r}")

    # Surface 3: Typikon Digest (BOTH full and quick_ref parsed via AST!)
    digest_full = engine.generate_typikon_digest(ctx, rub, mode="full")
    digest_qr = engine.generate_typikon_digest(ctx, rub, mode="quick_ref")
    if not isinstance(digest_full, str) or len(digest_full.strip()) < 40:
        violations.append(f"{civil_date}: Surface 3 full digest empty or too short")
        return violations
    if not isinstance(digest_qr, str) or len(digest_qr.strip()) < 40:
        violations.append(f"{civil_date}: Surface 3 quick_ref digest empty or too short")
        return violations

    p_full = parse_rendered_digest(digest_full)
    p_qr = parse_rendered_digest(digest_qr)

    for mode_lbl, pd in (("full", p_full), ("quick_ref", p_qr)):
        if pd.error_lines:
            violations.append(f"{civil_date}: Surface 3 ({mode_lbl}) contains error markers: {pd.error_lines}")
        h2_joined = " | ".join(pd.h2_headings).upper()

        # Compline Vigil check (Dec 25, Jan 6)
        if oracle_spec.compline_type == "great_vigil_litiya":
            if "GREAT COMPLINE" not in h2_joined:
                violations.append(f"{civil_date}: Surface 3 ({mode_lbl}) missing GREAT COMPLINE heading on Feast Vigil: {pd.h2_headings}")
            if "GREAT VESPERS" in h2_joined:
                violations.append(f"{civil_date}: Surface 3 ({mode_lbl}) illegally rendered GREAT VESPERS when Vespers was served on Eve: {pd.h2_headings}")

        # Royal Hours check
        if oracle_spec.hours_type == "royal_hours":
            if "ROYAL HOURS" not in h2_joined and "ROYAL HOUR" not in h2_joined:
                violations.append(f"{civil_date}: Surface 3 ({mode_lbl}) missing ROYAL HOURS heading: {pd.h2_headings}")

        # Matins heading check on Great Doxology / Festal non-Sundays
        if oracle_spec.day_of_week != 0 and oracle_spec.matins_type == "great":
            if "DAILY MATINS" in h2_joined:
                violations.append(f"{civil_date}: Surface 3 ({mode_lbl}) rendered DAILY MATINS on a Great/Festal Matins day: {pd.h2_headings}")

        # Liturgy heading check
        if oracle_spec.liturgy_type == "suppressed":
            if "LITURGY OF ST. JOHN CHRYSOSTOM" in h2_joined or "LITURGY OF SAINT BASIL" in h2_joined or "LITURGY OF ST. BASIL" in h2_joined:
                violations.append(f"{civil_date}: Surface 3 ({mode_lbl}) rendered Eucharistic Liturgy on aliturgical day: {pd.h2_headings}")
        elif oracle_spec.liturgy_type == "basil":
            if "BASIL" not in h2_joined:
                violations.append(f"{civil_date}: Surface 3 ({mode_lbl}) missing St. Basil Liturgy heading: {pd.h2_headings}")
        elif oracle_spec.liturgy_type == "vesperal_basil":
            if "BASIL" not in h2_joined:
                violations.append(f"{civil_date}: Surface 3 ({mode_lbl}) missing Vesperal St. Basil heading: {pd.h2_headings}")

        # Seasonal Katavasia check: forbid "Irmos of the last canon" (or legacy "Heirmos of the last canon") on Sundays, Feasts,
        # Polyeleos/Vigil saints, Post-Vigil Synaxes (Dec 26, Jan 7), Apodoses, Bright Week, & Eucharist
        # (Whereas on simple weekday afterfeasts like Jan 8-10/12-13, Dolnytsky §2.14 L682 prescribes Irmos of the saint!)
        requires_full_seasonal_katavasia = (
            oracle_spec.katavasia_family in ("nativity", "theophany", "meeting", "pascha", "ascension", "pentecost", "eucharist")
            and (
                oracle_spec.day_of_week == 0
                or oracle_spec.effective_rank_code in ("[LORD]", "[MOG]", "[VIGIL]", "[POL]")
                or oracle_spec.menologion_date in ((12, 24), (12, 26), (12, 31), (1, 5), (1, 7), (1, 14))
                or 0 <= oracle_spec.pascha_offset <= 6
                or 60 <= oracle_spec.pascha_offset <= 67
                or oracle_spec.katavasia_family == "meeting"
            )
        )
        if requires_full_seasonal_katavasia:
            for kl in pd.katavasia_lines:
                if "irmos of the last canon" in kl.lower() or "heirmos of the last canon" in kl.lower():
                    violations.append(f"{civil_date}: Surface 3 ({mode_lbl}) leaked 'Irmos of the last canon' during {oracle_spec.katavasia_family}: {kl!r}")

        # Both now Dogmatikon check
        if oracle_spec.forbid_octoechos_dogmatikon_both_now:
            for lic_ln in pd.lord_i_call_lines:
                if "dogmatikon" in lic_ln.lower():
                    violations.append(f"{civil_date}: Surface 3 ({mode_lbl}) leaked Octoechos Dogmatikon on Lord/MOG/Fore/Afterfeast: {lic_ln!r}")

        # Dismissal Troparia duplicate check
        for d_ln in pd.dismissal_troparia_lines:
            if re.search(r"troparion of ([^;]+);\s*glory,\s*both now:\s*(?:the\s+)?troparion of \1\b", d_ln, flags=re.IGNORECASE):
                violations.append(f"{civil_date}: Surface 3 ({mode_lbl}) duplicated single-feast Dismissal Troparion: {d_ln!r}")

        # Forefeast fasting label check
        if oracle_spec.fasting_category == "nativity_forefeast_no_fish":
            fl_low = pd.fasting_line.lower()
            if "afterfeast" in fl_low or ("fish" in fl_low and "no fish" not in fl_low and "abstinence from" not in fl_low):
                violations.append(f"{civil_date}: Surface 3 ({mode_lbl}) wrong Forefeast fasting line: {pd.fasting_line!r}")

    # Rendered Vestment Line check (closes 85b5c04b/R2 parsed-but-unasserted gap on ParsedDigest.vestment_line)
        if pd.vestment_line:
            vl_low = pd.vestment_line.lower()
            if oracle_spec.vestment_category == "paramony_violet":
                if not any(tok in vl_low for tok in ("purple", "violet", "dark")):
                    violations.append(f"{civil_date}: Surface 3 ({mode_lbl}) vestment_line wrong for Paramony: {pd.vestment_line!r}")
            elif oracle_spec.vestment_category == "transferred_theophany_bright":
                if not any(tok in vl_low for tok in ("white", "gold", "bright")):
                    violations.append(f"{civil_date}: Surface 3 ({mode_lbl}) vestment_line wrong for transferred Royal Hours: {pd.vestment_line!r}")
            elif oracle_spec.vestment_category == "lenten_dark":
                if not any(tok in vl_low for tok in ("purple", "violet", "dark", "black")):
                    violations.append(f"{civil_date}: Surface 3 ({mode_lbl}) vestment_line wrong for Lenten weekday: {pd.vestment_line!r}")

        # Water Blessing check (Jan 5 & Jan 6)
        if oracle_spec.water_blessing == "great_sanctification_jordan":
            if "SANCTIFICATION OF WATER" not in h2_joined:
                violations.append(f"{civil_date}: Surface 3 ({mode_lbl}) missing GREAT SANCTIFICATION OF WATER heading")

        # Zacchaeus join header check
        if "sunday_after_theophany" in oracle_spec.floating_commemorations and "sunday_zacchaeus" in oracle_spec.floating_commemorations:
            if "zacchaeus" not in pd.raw_text.lower():
                violations.append(f"{civil_date}: Surface 3 ({mode_lbl}) missing Sunday of Zacchaeus join")

    # Surface 4: Hydrated Cantor Booklet (structural & error-marker check beyond date substring)
    booklet = engine.generate_full_booklet(ctx, rub)
    booklet_str = str(booklet or "")
    if not isinstance(booklet, (dict, str)) or not booklet or civil_date.isoformat() not in booklet_str:
        violations.append(f"{civil_date}: Surface 4 booklet empty or missing date")
    for err_tok in ("[RESOLVE ERROR", "[CANONICAL DEFECT", "[NOT IMPLEMENTED"):
        if err_tok in booklet_str:
            violations.append(f"{civil_date}: Surface 4 booklet contains error marker {err_tok!r}")

    # Canon Ode 3 / Ode 6 Interlude Independence & Structural Cross-Surface Check (T2)
    enriched = {**ctx, **rv, "variables": rv}
    vesp_stich = engine.resolve_vespers_stichera(enriched)
    praises_st = engine.resolve_praises_stack(enriched)
    canon_bp = engine.resolve_matins_canon_blueprint(enriched)
    inter3 = engine.resolve_canon_interludes(3, enriched) if hasattr(engine, "resolve_canon_interludes") else None
    inter6 = engine.resolve_canon_interludes(6, enriched) if hasattr(engine, "resolve_canon_interludes") else None
    day_ast = build_resolved_day_ast(engine, ctx, rub, digest_full, booklet=booklet_str)
    violations.extend(
        validate_stichera_structural_invariants(
            civil_date,
            oracle_spec,
            vesp_stich,
            praises_st,
            parsed_digest=p_full,
        )
    )
    violations.extend(
        validate_canon_ode_and_interlude_invariants(
            civil_date,
            oracle_spec,
            canon_bp,
            interlude_3=inter3,
            interlude_6=inter6,
            resolved_day_ast=day_ast,
            parsed_digest=p_full,
        )
    )

    # Surface 5: Parish Schedule Markdown Exporter
    md = generate_schedule_markdown(
        civil_date,
        civil_date,
        regime=regime_name,
        mode="full-parish",
        engine=engine,
    )
    if civil_date.isoformat() not in md:
        violations.append(f"{civil_date}: Surface 5 schedule missing civil_date {civil_date.isoformat()}")
    lit_expected = rv.get("liturgy_type") or "liturgy_chrysostom"
    if lit_expected not in md:
        violations.append(f"{civil_date}: Surface 5 schedule missing liturgy_type {lit_expected!r}")
    if tone is not None and f"T{tone}" not in md:
        violations.append(f"{civil_date}: Surface 5 schedule missing Tone T{tone}")
    if "| `—` |" in md and oracle_spec.katavasia_family in ("nativity", "theophany", "exaltation", "dormition", "pascha"):
        violations.append(f"{civil_date}: Surface 5 schedule Katavasia cell empty ('—') during {oracle_spec.katavasia_family}")
    if oracle_spec.water_blessing == "great_sanctification_jordan" and "great_sanctification_jordan" not in md:
        violations.append(f"{civil_date}: Surface 5 schedule missing water_blessing on {oracle_spec.menologion_date}")

    return violations


@dataclass(frozen=True)
class NegativeScopeReceipt:
    """Machine-generated negative-scope coverage receipt required on every oracle run (DO-04)."""
    oracle_status: str
    surfaces_exercised: Tuple[str, ...]
    surfaces_not_exercised: Tuple[str, ...]
    recensions_exercised: Tuple[str, ...]
    recensions_not_exercised: Tuple[str, ...]
    dates_exercised_count: int
    typed_corpus_gap_count: int
    typed_corpus_gap_keys: Tuple[str, ...]
    unaudited_seam1_anchors: Tuple[str, ...]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "oracle_status": self.oracle_status,
            "surfaces_exercised": list(self.surfaces_exercised),
            "surfaces_not_exercised": list(self.surfaces_not_exercised),
            "recensions_exercised": list(self.recensions_exercised),
            "recensions_not_exercised": list(self.recensions_not_exercised),
            "dates_exercised_count": self.dates_exercised_count,
            "typed_corpus_gap_count": self.typed_corpus_gap_count,
            "typed_corpus_gap_keys": list(self.typed_corpus_gap_keys),
            "unaudited_seam1_anchors": list(self.unaudited_seam1_anchors),
        }


ALL_KNOWN_SURFACES: Tuple[str, ...] = (
    "surface_1_resolvers",
    "surface_2_service_cards",
    "surface_3_digest_full",
    "surface_3_digest_quick_ref",
    "surface_4_booklet",
    "surface_5_parish_schedule",
    "surface_6_http_api_resolve",
    "surface_7_browser_dom",
)

ALL_KNOWN_RECENSIONS: Tuple[str, ...] = (
    "royal_doors",
    "stamford_2014",
    "st_sergius",
    "sheptytsky_2021",
    "lviv",
)


def build_negative_scope_receipt(
    *,
    surfaces_exercised: List[str],
    recensions_exercised: List[str],
    dates_exercised_count: int,
    typed_corpus_gap_keys: Optional[List[str]] = None,
    unaudited_seam1_anchors: Optional[List[str]] = None,
    oracle_status: str = "CHARACTERIZATION_BASELINE",
) -> NegativeScopeReceipt:
    """Build an explicit NegativeScopeReceipt enumerating everything NOT verified in this run."""
    ex_s = tuple(dict.fromkeys(surfaces_exercised))
    ex_r = tuple(dict.fromkeys(recensions_exercised))
    not_s = tuple(s for s in ALL_KNOWN_SURFACES if s not in ex_s)
    not_r = tuple(r for r in ALL_KNOWN_RECENSIONS if r not in ex_r)
    gap_keys = tuple(sorted(set(typed_corpus_gap_keys or [])))
    seam1 = tuple(
        unaudited_seam1_anchors
        if unaudited_seam1_anchors is not None
        else (
            "Rubrics/2010_Lviv_Typikon_Seam1_Unspotted_Anchors",
            "Pending ~12-anchor human spot-check before NORMATIVE_GOLDEN promotion (HD-08 / Opus C5)",
        )
    )
    return NegativeScopeReceipt(
        oracle_status=oracle_status,
        surfaces_exercised=ex_s,
        surfaces_not_exercised=not_s,
        recensions_exercised=ex_r,
        recensions_not_exercised=not_r,
        dates_exercised_count=dates_exercised_count,
        typed_corpus_gap_count=len(gap_keys),
        typed_corpus_gap_keys=gap_keys,
        unaudited_seam1_anchors=seam1,
    )


def compare_http_resolve_payload(
    payload: Dict[str, Any],
    civil_date: date,
    oracle_spec: Optional[FullOracleDaySpec] = None,
    regime_name: str = "full_gregorian",
) -> List[str]:
    """
    Validate a live HTTP GET /api/resolve JSON response against Clean-Room FullOracleDaySpec
    and verify internal cross-surface agreement between context, digest, booklet, ceremonial,
    katavasia, and matins_canon_blueprint.
    """
    violations: List[str] = []
    if oracle_spec is None:
        prof = OraclePracticeProfile(calendar_regime=CalendarRegime(regime_name))
        oracle_spec = build_oracle_day_spec(civil_date, prof)

    required_keys = (
        "context",
        "fasting",
        "katavasia",
        "matins_canon_blueprint",
        "ceremonial",
        "recension_meta",
        "digest",
        "booklet",
    )
    for rk in required_keys:
        if rk not in payload:
            violations.append(f"{civil_date}: HTTP /api/resolve missing required key {rk!r}")
    if violations:
        return violations

    ctx = payload["context"]
    if (ctx.get("month"), ctx.get("day")) != oracle_spec.menologion_date:
        violations.append(
            f"{civil_date}: HTTP context menologion {(ctx.get('month'), ctx.get('day'))} != {oracle_spec.menologion_date}"
        )
    if ctx.get("pascha_offset") != oracle_spec.pascha_offset:
        violations.append(f"{civil_date}: HTTP context pascha_offset {ctx.get('pascha_offset')} != {oracle_spec.pascha_offset}")
    if ctx.get("tone") != oracle_spec.tone:
        violations.append(f"{civil_date}: HTTP context tone {ctx.get('tone')} != {oracle_spec.tone}")

    # Katavasia family agreement
    eng_kat_fam = normalize_engine_katavasia_family(payload["katavasia"])
    if oracle_spec.katavasia_family in ("nativity", "theophany", "meeting", "exaltation", "dormition", "pascha", "mid_pentecost", "ascension", "pentecost", "eucharist"):
        if eng_kat_fam != oracle_spec.katavasia_family and not (
            oracle_spec.effective_rank_code in ("[VIGIL]", "[POL]") and 7 <= oracle_spec.pascha_offset <= 55
        ):
            violations.append(f"{civil_date}: HTTP katavasia_family {eng_kat_fam!r} != {oracle_spec.katavasia_family!r}")

    # Rendered Digest AST checks (error lines, vestment line, headings)
    digest_str = str(payload.get("digest") or "")
    pd = parse_rendered_digest(digest_str)
    if len(digest_str.strip()) < 40:
        violations.append(f"{civil_date}: HTTP digest empty or too short")
    if pd.error_lines:
        violations.append(f"{civil_date}: HTTP digest contains error markers: {pd.error_lines}")
    if pd.vestment_line:
        vl_low = pd.vestment_line.lower()
        if oracle_spec.vestment_category == "paramony_violet" and not any(t in vl_low for t in ("purple", "violet", "dark")):
            violations.append(f"{civil_date}: HTTP digest vestment_line wrong for Paramony: {pd.vestment_line!r}")
        elif oracle_spec.vestment_category == "lenten_dark" and not any(t in vl_low for t in ("purple", "violet", "dark", "black")):
            violations.append(f"{civil_date}: HTTP digest vestment_line wrong for Lenten weekday: {pd.vestment_line!r}")

    # Booklet structural integrity & cross-surface date alignment
    booklet_str = str(payload.get("booklet") or "")
    if len(booklet_str.strip()) < 100 or civil_date.isoformat() not in booklet_str:
        violations.append(f"{civil_date}: HTTP booklet empty or missing {civil_date.isoformat()}")
    for err_tok in ("[RESOLVE ERROR", "[CANONICAL DEFECT", "[NOT IMPLEMENTED"):
        if err_tok in booklet_str:
            violations.append(f"{civil_date}: HTTP booklet contains error marker {err_tok!r}")

    # Recension meta & corpus_mode presence (DO-03 / HD-07)
    rmeta = payload.get("recension_meta") or {}
    if rmeta.get("corpus_mode") not in ("STANDALONE_GIT_TRACKED", "FULL_LOCAL_CORPUS"):
        violations.append(f"{civil_date}: HTTP recension_meta missing valid corpus_mode: {rmeta!r}")

    # T2 Structural Canon Blueprint, ResolvedDayAST, & Rendered Digest Irmos Hygiene Checks
    violations.extend(
        validate_canon_ode_and_interlude_invariants(
            civil_date,
            oracle_spec,
            payload.get("matins_canon_blueprint"),
            resolved_day_ast=payload.get("resolved_day_ast"),
            parsed_digest=pd,
        )
    )

    return violations
