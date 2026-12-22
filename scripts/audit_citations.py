import os
import re
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from scripts.generate_citation_matrix import CitationMatrixGenerator
from scripts.ocr_and_rubric_hygiene_gate import (
    audit_target_path,
    scan_text_for_ocr_defects,
)

ENCYCLOPEDIA_DIR = ROOT_DIR / "docs" / "encyclopedia"
RUBRICS_DIR = ROOT_DIR / "Rubrics"
EXPORT_DIR = ROOT_DIR / "Data" / "Output" / "canonical_rubric_exports"
JSON_DB_DIR = ROOT_DIR / "json_db"
DOLNYTSKY_PATH = ROOT_DIR / "Data" / "Service Books" / "Typikon" / "Dolnytsky_Typikon_Master.md"
ORDO_PATH = ROOT_DIR / "Data" / "Service Books" / "Typikon" / "Ordo" / "Ordo_Celebrationis_1996_CLEAN.md"

MD_EXCLUDE = {
    "encyclopedia_persona_and_rules.md",
    "encyclopedia_proposed_topics.md",
    "encyclopedia_typikon_search_methodology.md",
    "master_citation_matrix.md",
    "encyclopedia_service_audit_template.md",
    "INDEX.md",
}

MD_CITATION_PATTERN = re.compile(
    r"(?:Authority:\s*`?(?:Dolnytsky|Ordo)|Dolnytsky\s+(?:Part|Line|L\d+|§|\d+\.\d+)|Ordo\s+(?:Part|Line|L\d+|§)|Dolnytsky_Typikon_Master\.md|Ordo_Celebrationis)",
    re.IGNORECASE,
)

JSON_REF_PATTERN = re.compile(
    r"(?:dolnytsky|ordo|pentecostarion|triodion|oktoechos|octoechos|typikon|liturgicon|footnotes|horologion)",
    re.IGNORECASE,
)

RUBRIC_BANNED_TERMS = (
    "holy doors",
    "sedalion",
    "heirmos",
    "heirmoi",
    "last supper",
    "prokimenon",
    "prokimena",
    "anabathmoi",
)


def _collect_struct_node_ids() -> set[str]:
    ids: set[str] = set()
    for fp in sorted(JSON_DB_DIR.glob("01*_struct_*.json")):
        data = json.loads(fp.read_text(encoding="utf-8"))

        def _walk(obj):
            if isinstance(obj, dict):
                if isinstance(obj.get("id"), str):
                    ids.add(obj["id"])
                for v in obj.values():
                    _walk(v)
            elif isinstance(obj, list):
                for item in obj:
                    _walk(item)

        _walk(data)
    return ids


def audit_markdown_files():
    """Scans encyclopedia markdown files in docs/encyclopedia for valid authority citations and verifies primary sources exist."""
    print("[INFO] Auditing Encyclopedia Markdown files...")
    if not ENCYCLOPEDIA_DIR.exists():
        print(f"[ERROR] Encyclopedia directory not found at: {ENCYCLOPEDIA_DIR}")
        return False, [f"Encyclopedia directory not found: {ENCYCLOPEDIA_DIR}"]

    if not DOLNYTSKY_PATH.exists() or not ORDO_PATH.exists():
        return False, ["Primary source files (Dolnytsky or Ordo) missing on disk."]

    with open(DOLNYTSKY_PATH, "r", encoding="utf-8") as f:
        dol_text = f.read()
    with open(ORDO_PATH, "r", encoding="utf-8") as f:
        ordo_text = f.read()

    if not dol_text.strip() or not ordo_text.strip():
        return False, ["Primary source files (Dolnytsky or Ordo) are empty."]

    errors = []
    files_checked = 0

    for file_path in sorted(ENCYCLOPEDIA_DIR.glob("*.md")):
        if file_path.name not in MD_EXCLUDE:
            files_checked += 1
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()

                if not MD_CITATION_PATTERN.search(content):
                    errors.append(f"Markdown file missing valid citation: {file_path.name}")
            except Exception as e:
                errors.append(f"Error reading {file_path.name}: {e}")

    print(f"   Checked {files_checked} encyclopedia markdown files.")
    return len(errors) == 0, errors


def audit_rubrics_files():
    """Audits all Rubrics/*.md files for Dolnytsky/Ordo citations, valid 01*_struct node IDs, UGCC terms, and OCR hygiene."""
    print("[INFO] Auditing Rubrics/*.md files...")
    if not RUBRICS_DIR.exists():
        return False, [f"Rubrics directory not found: {RUBRICS_DIR}"]

    valid_node_ids = _collect_struct_node_ids()
    errors = []
    files_checked = 0

    for file_path in sorted(RUBRICS_DIR.glob("*.md")):
        files_checked += 1
        content = file_path.read_text(encoding="utf-8")

        if not MD_CITATION_PATTERN.search(content):
            errors.append(f"Rubrics/{file_path.name} missing Dolnytsky/Ordo authority citation")

        # Validate every backticked JSON node reference
        for ref_line in re.findall(r"\*\*JSON nodes?:\*\*\s*(.+)", content):
            for tok in re.findall(r"`([a-zA-Z0-9_.\-]+)`", ref_line):
                if tok not in valid_node_ids and not tok.endswith(".json"):
                    errors.append(f"Rubrics/{file_path.name} references unknown JSON node '{tok}'")

        # Enforce UGCC Royal Doors terminology
        for banned in RUBRIC_BANNED_TERMS:
            if re.search(rf"\b{re.escape(banned)}\b", content, re.IGNORECASE):
                errors.append(f"Rubrics/{file_path.name} contains banned terminology '{banned}'")

        # Blocking OCR/mojibake hygiene scan
        for defect in scan_text_for_ocr_defects(content, f"Rubrics/{file_path.name}", is_markdown=True):
            errors.append(
                f"Rubrics/{file_path.name} OCR/hygiene defect [{defect['defect_class']}]: {defect.get('snippet', '')}"
            )

    print(f"   Checked {files_checked} Rubrics markdown files.")
    return len(errors) == 0, errors


def audit_canonical_rubric_exports():
    """Audits Data/Output/canonical_rubric_exports/*.json for SHA-256 provenance, line-slice parity, and OCR hygiene."""
    print("[INFO] Auditing Canonical Rubric Exports...")
    if not EXPORT_DIR.exists():
        return False, [f"Canonical Rubric export directory not found: {EXPORT_DIR}"]

    manifest_path = EXPORT_DIR / "manifest.json"
    if not manifest_path.is_file():
        return False, [f"Canonical Rubric manifest missing: {manifest_path}"]

    defects = audit_target_path(EXPORT_DIR)
    errors = [f"{d.get('location')}: [{d.get('defect_class')}] {d.get('reason') or d.get('snippet')}" for d in defects]
    export_files = [p for p in sorted(EXPORT_DIR.glob("*.json")) if p.name != "manifest.json"]
    print(f"   Checked {len(export_files)} Canonical Rubric export files.")
    return len(errors) == 0, errors


def find_json_ref_errors(obj, path, file_name, errors, matrix_gen: CitationMatrixGenerator):
    """Recursively checks a JSON object for source_ref keys and resolves them against primary sources."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            current_path = f"{path}.{k}" if path else k
            if k == "source_ref":
                if not isinstance(v, str) or not v.strip():
                    errors.append(f"{file_name} -> {current_path} is empty or not a string")
                elif not JSON_REF_PATTERN.search(v):
                    errors.append(f"{file_name} -> {current_path} has invalid citation source: '{v}'")
                else:
                    slices = matrix_gen.resolve_citation_slice(v)
                    if not slices or not any(s[3] for s in slices):
                        errors.append(
                            f"{file_name} -> {current_path} failed SGC-02 primary-source slice resolution: '{v}'"
                        )
            else:
                find_json_ref_errors(v, current_path, file_name, errors, matrix_gen)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            current_path = f"{path}[{idx}]"
            find_json_ref_errors(item, current_path, file_name, errors, matrix_gen)


def audit_json_files():
    """Scans JSON database files (top-level only) for source_ref fields and validates them against Dolnytsky & Ordo."""
    print("[INFO] Auditing JSON Database structure and logic files...")
    if not JSON_DB_DIR.exists():
        print(f"[ERROR] JSON DB directory not found at: {JSON_DB_DIR}")
        return False, [f"JSON DB directory not found: {JSON_DB_DIR}"]

    matrix_gen = CitationMatrixGenerator(base_dir=ROOT_DIR)
    errors = []
    files_checked = 0

    for file_path in sorted(JSON_DB_DIR.glob("*.json")):
        files_checked += 1
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            find_json_ref_errors(data, "", file_path.name, errors, matrix_gen)
        except Exception as e:
            errors.append(f"Error reading/parsing {file_path.name}: {e}")

    print(f"   Checked {files_checked} JSON files.")
    return len(errors) == 0, errors


def main():
    md_ok, md_errors = audit_markdown_files()
    rub_ok, rub_errors = audit_rubrics_files()
    exp_ok, exp_errors = audit_canonical_rubric_exports()
    json_ok, json_errors = audit_json_files()

    all_errors = md_errors + rub_errors + exp_errors + json_errors

    print("\n" + "=" * 40)
    if not all_errors:
        print("[SUCCESS] All audited files contain valid, source-resolved citations & zero hygiene defects!")
        return 0
    else:
        print(f"[FAILURE] Found {len(all_errors)} citation/hygiene errors:\n")
        for err in all_errors:
            print(f"  - {err}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
