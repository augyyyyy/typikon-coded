#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Deterministic Synodal Footnotes Synchronizer (Stage B1 Seam-1 Patch & Stage B2 Markdown Sync).

Modes:
  --apply-seam1-patch
      Applies reports/audit_results/track_b_synodal_footnotes_b1_patch.json
      directly to json_db/synodal_footnotes.json (61 Final_footnotes.md live
      defects + fn[562] anchor fix + subkeys 380a/733a + global HD-05
      Irmos/Irmoi/Irmologion normalization).
  --from-markdown <path>
      Stage B2 (Barrier 8): parses a verified Final_footnotes.md v5.1.0 file
      and synchronizes text/text_en into json_db/synodal_footnotes.json while
      preserving structured routing metadata (typikon_part, section, services,
      tags, triggers, anchors) and enforcing HD-05 Irmos normalization.
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
else:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = REPO_ROOT / "json_db" / "synodal_footnotes.json"
DEFAULT_PATCH_PATH = REPO_ROOT / "reports" / "audit_results" / "track_b_synodal_footnotes_b1_patch.json"

_IRMOS_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bHeirmologion\b"), "Irmologion"),
    (re.compile(r"\bheirmologion\b"), "irmologion"),
    (re.compile(r"\bHeirmoi\b"), "Irmoi"),
    (re.compile(r"\bheirmoi\b"), "irmoi"),
    (re.compile(r"\bHeirmos\b"), "Irmos"),
    (re.compile(r"\bheirmos\b"), "irmos"),
)

_FN_DEF_RE = re.compile(r"^\[\^([0-9]+[a-z]?)\]:\s*(.*)$")


def normalize_irmos_ugcc(text: str) -> str:
    """Normalize non-UGCC Heirmos/Heirmoi/Heirmologion forms to Irmos/Irmoi/Irmologion (HD-05)."""
    if not text:
        return text
    out = text
    for pat, repl in _IRMOS_PATTERNS:
        out = pat.sub(repl, out)
    return out


def _normalize_all_entries_hd05(db: dict[str, dict[str, Any]]) -> int:
    """Apply HD-05 Irmos normalization globally across text, text_en, and anchor_snippet fields."""
    changed = 0
    for entry in db.values():
        entry_changed = False
        for field in ("text", "text_en"):
            val = entry.get(field)
            if isinstance(val, str):
                norm = normalize_irmos_ugcc(val)
                if norm != val:
                    entry[field] = norm
                    entry_changed = True
        anchors = entry.get("anchors")
        if isinstance(anchors, list):
            for anchor in anchors:
                if isinstance(anchor, dict) and isinstance(anchor.get("anchor_snippet"), str):
                    snip = anchor["anchor_snippet"]
                    norm_snip = normalize_irmos_ugcc(snip)
                    if norm_snip != snip:
                        anchor["anchor_snippet"] = norm_snip
                        entry_changed = True
        if entry_changed:
            changed += 1
    return changed


def apply_seam1_patch(
    db_path: Path = DEFAULT_DB_PATH,
    patch_path: Path = DEFAULT_PATCH_PATH,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Apply the verified Stage B1 Seam-1 patch bundle to json_db/synodal_footnotes.json."""
    if not db_path.is_file():
        raise FileNotFoundError(f"Synodal footnotes DB not found: {db_path}")
    if not patch_path.is_file():
        raise FileNotFoundError(f"Seam-1 patch file not found: {patch_path}")

    db: dict[str, dict[str, Any]] = json.loads(db_path.read_text(encoding="utf-8"))
    patch_doc: dict[str, Any] = json.loads(patch_path.read_text(encoding="utf-8"))
    patches: list[dict[str, Any]] = patch_doc.get("patches", [])

    updated_text = 0
    inserted_subkeys: list[str] = []
    updated_anchors = 0

    for rec in patches:
        key = str(rec["footnote_key"])
        action = rec.get("action", "update_text")
        repaired_en = normalize_irmos_ugcc(str(rec.get("repaired_en", "")))
        sic_note = str(rec.get("editorial_sic_note", "")).strip()

        if action == "update_text":
            if key not in db:
                raise KeyError(f"Patch target footnote_key '{key}' not found in {db_path}")
            entry = db[key]
            entry["text"] = repaired_en
            entry["text_en"] = repaired_en
            if sic_note:
                entry["editorial_sic_note"] = sic_note
            updated_text += 1

        elif action == "insert_subkey":
            base_key = re.sub(r"[a-z]+$", "", key)
            base_entry = db.get(base_key, {})
            new_entry: dict[str, Any] = {
                "id": f"footnote_{key}",
                "number": key,
                "text": repaired_en,
                "text_en": repaired_en,
                "category": rec.get("category", base_entry.get("category", "rubric_alternative")),
                "authority": base_entry.get("authority", "Dolnytsky Typikon (1891 Synod of Lviv)"),
                "typikon_part": rec.get("typikon_part", base_entry.get("typikon_part", "part_3_menaion")),
                "section": rec.get("section", base_entry.get("section", "")),
                "services": rec.get("services", base_entry.get("services", ["Vespers"])),
                "tags": rec.get("tags", []),
                "triggers": rec.get("triggers", {}),
                "anchors": rec.get("anchors", []),
            }
            if sic_note:
                new_entry["editorial_sic_note"] = sic_note
            db[key] = new_entry
            inserted_subkeys.append(key)

        elif action == "update_anchor_snippet":
            if key not in db:
                raise KeyError(f"Anchor patch target footnote_key '{key}' not found in {db_path}")
            entry = db[key]
            old_str = str(rec["anchor_replace_old"])
            new_str = str(rec["anchor_replace_new"])
            replaced_here = 0
            for anchor in entry.get("anchors", []):
                if isinstance(anchor, dict) and isinstance(anchor.get("anchor_snippet"), str):
                    if old_str in anchor["anchor_snippet"]:
                        anchor["anchor_snippet"] = anchor["anchor_snippet"].replace(old_str, new_str)
                        replaced_here += 1
            if repaired_en:
                entry["text"] = repaired_en
                entry["text_en"] = repaired_en
            if sic_note:
                entry["editorial_sic_note"] = sic_note
            updated_anchors += replaced_here

        else:
            raise ValueError(f"Unsupported patch action '{action}' for footnote_key '{key}'")

    hd05_normalized = _normalize_all_entries_hd05(db)

    if not dry_run:
        db_path.write_text(json.dumps(db, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return {
        "mode": "apply-seam1-patch",
        "dry_run": dry_run,
        "db_path": str(db_path),
        "patch_path": str(patch_path),
        "total_footnotes": len(db),
        "updated_text": updated_text,
        "inserted_subkeys": inserted_subkeys,
        "updated_anchors": updated_anchors,
        "hd05_irmos_normalized_entries": hd05_normalized,
    }


def parse_footnotes_markdown(md_path: Path) -> dict[str, str]:
    """Parse [^N]: footnote definitions from a Markdown footnotes file."""
    lines = md_path.read_text(encoding="utf-8").splitlines()
    parsed: dict[str, list[str]] = {}
    current_key: str | None = None

    for line in lines:
        m = _FN_DEF_RE.match(line)
        if m:
            current_key = m.group(1)
            parsed[current_key] = [m.group(2).strip()]
        elif current_key is not None:
            if line.startswith(("    ", "\t")):
                parsed[current_key].append(line.strip())
            elif line.strip() == "":
                continue
            else:
                current_key = None

    return {
        k: normalize_irmos_ugcc(" ".join(part for part in parts if part).strip())
        for k, parts in parsed.items()
    }


def _load_migration_old_to_new(md_path: Path, migration_map_path: Path | None = None) -> dict[str, str] | None:
    """Load old_db_key -> v51_md_key bijection from footnote_id_migration_map.json if available."""
    candidate = migration_map_path or (md_path.parent / "footnote_id_migration_map.json")
    if not candidate.is_file():
        return None
    fm = json.loads(candidate.read_text(encoding="utf-8"))
    o2n = {str(k): str(v) for k, v in fm.get("old_to_new", {}).items() if v is not None}
    # Reconcile Stage-5 B1 restored subkeys (380a=UKR L384 -> v5.1.0 #382, 733a=UKR L740 -> v5.1.0 #736)
    # and Stage-5 B1 de-duplicated 783/784 (783 -> v5.1.0 #786, 784 -> v5.1.0 #787).
    if fm.get("new_canonical_total_footnotes") == 788:
        o2n["380a"] = "382"
        o2n["733a"] = "736"
        o2n["783"] = "786"
        o2n["784"] = "787"
    return o2n


def sync_from_markdown(
    md_path: Path,
    db_path: Path = DEFAULT_DB_PATH,
    dry_run: bool = False,
    migration_map_path: Path | None = None,
) -> dict[str, Any]:
    """Synchronize footnote text from a verified Final_footnotes.md into json_db/synodal_footnotes.json."""
    if not md_path.is_file():
        raise FileNotFoundError(f"Markdown footnotes file not found: {md_path}")
    if not db_path.is_file():
        raise FileNotFoundError(f"Synodal footnotes DB not found: {db_path}")

    db: dict[str, dict[str, Any]] = json.loads(db_path.read_text(encoding="utf-8"))
    md_map = parse_footnotes_markdown(md_path)
    o2n = _load_migration_old_to_new(md_path, migration_map_path=migration_map_path)

    updated = 0
    unmatched_in_db: list[str] = []
    unmatched_in_md: list[str] = []
    used_md_keys: set[str] = set()

    if o2n is not None:
        for db_key, entry in db.items():
            md_key = o2n.get(db_key)
            if md_key is None or md_key not in md_map:
                unmatched_in_md.append(db_key)
                continue
            used_md_keys.add(md_key)
            text = md_map[md_key]
            changed = False
            if entry.get("text") != text or entry.get("text_en") != text:
                entry["text"] = text
                entry["text_en"] = text
                changed = True
            if entry.get("v51_canonical_number") != md_key:
                entry["v51_canonical_number"] = md_key
                changed = True
            if changed:
                updated += 1
        unmatched_in_db = sorted(set(md_map.keys()) - used_md_keys)
    else:
        for key, text in md_map.items():
            if key in db:
                if db[key].get("text") != text or db[key].get("text_en") != text:
                    db[key]["text"] = text
                    db[key]["text_en"] = text
                    updated += 1
            else:
                unmatched_in_db.append(key)

    hd05_normalized = _normalize_all_entries_hd05(db)

    if not dry_run:
        db_path.write_text(json.dumps(db, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return {
        "mode": "from-markdown",
        "dry_run": dry_run,
        "md_path": str(md_path),
        "db_path": str(db_path),
        "migration_map_used": o2n is not None,
        "parsed_markdown_footnotes": len(md_map),
        "total_db_footnotes": len(db),
        "updated_entries": updated,
        "unmatched_keys_in_db": unmatched_in_db,
        "unmatched_keys_in_md": unmatched_in_md,
        "hd05_irmos_normalized_entries": hd05_normalized,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Synchronize json_db/synodal_footnotes.json deterministically.")
    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument(
        "--apply-seam1-patch",
        action="store_true",
        help="Apply Stage B1 Seam-1 patch bundle to json_db/synodal_footnotes.json.",
    )
    mode_group.add_argument(
        "--from-markdown",
        type=Path,
        metavar="MD_PATH",
        help="Stage B2: synchronize text from a verified Final_footnotes.md file.",
    )
    parser.add_argument(
        "--db-path",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to synodal_footnotes.json (default: json_db/synodal_footnotes.json).",
    )
    parser.add_argument(
        "--patch-file",
        type=Path,
        default=DEFAULT_PATCH_PATH,
        help="Path to Seam-1 patch JSON (used with --apply-seam1-patch).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Compute changes and print summary without writing to disk.",
    )
    args = parser.parse_args(argv)

    if args.apply_seam1_patch:
        summary = apply_seam1_patch(db_path=args.db_path, patch_path=args.patch_file, dry_run=args.dry_run)
    else:
        summary = sync_from_markdown(md_path=args.from_markdown, db_path=args.db_path, dry_run=args.dry_run)

    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
