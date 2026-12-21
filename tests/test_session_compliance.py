import hashlib
import json
import re
from pathlib import Path
import pytest

# Constants
BRAIN_DIR = Path.home() / ".gemini" / "antigravity" / "brain"
WORKSPACE_EXCLUDE_PARTS = {'.gemini', '.agent', '.git', '.venv', 'scratch', 'tmp', 'temp'}

BANNED_PHRASES = [
    (re.compile(r'\beverything\s+is\s+working\b', re.IGNORECASE), "Everything is working"),
    (re.compile(r"\b(i've|i\s+have)\s+successfully\b", re.IGNORECASE), "I have successfully"),
    (re.compile(r'\bthe\s+output\s+correctly\s+reflects\b', re.IGNORECASE), "The output correctly reflects"),
    (re.compile(r'\bthis\s+has\s+been\s+fixed\b', re.IGNORECASE), "This has been fixed"),
    (re.compile(r'\bthe\s+changes\s+are\s+complete\b', re.IGNORECASE), "The changes are complete"),
    (re.compile(r'\bas\s+expected\b', re.IGNORECASE), "As expected"),
    (re.compile(r"\b(i've|i\s+have)\s+verified\b", re.IGNORECASE), "I have verified"),
]

VERIFICATION_CMD_PATTERNS = [
    re.compile(r'\bpytest\b', re.IGNORECASE),
    re.compile(r'git\s+(--no-pager\s+)?diff\b', re.IGNORECASE),
    re.compile(r'git\s+(--no-pager\s+)?status\b', re.IGNORECASE),
    re.compile(r'verify_ecosystem_integrity\.py', re.IGNORECASE),
]

PAGER_BYPASS_PATTERNS = [
    re.compile(r'--no-pager', re.IGNORECASE),
    re.compile(r'\$env:PAGER\s*=', re.IGNORECASE),
    re.compile(r'GIT_PAGER\s*=', re.IGNORECASE),
    re.compile(r'\|\s*cat\b', re.IGNORECASE),
    re.compile(r'>\s*NUL\b', re.IGNORECASE),
    re.compile(r'-c\s+core\.pager\s*=', re.IGNORECASE),
]

CORE_CHECKLIST_FILES = ('agents.md', 'project_facts.md', 'anti_patterns.md')
EDIT_TOOL_NAMES = (
    'write_file',
    'edit_file',
    'write_to_file',
    'replace_file_content',
    'multi_replace_file_content',
)


def get_workspace_root():
    return Path(__file__).resolve().parent.parent


WORKSPACE_ROOT = get_workspace_root()


def is_workspace_file(filepath_str):
    """Check whether filepath belongs to Typikon Coded workspace logic/tests/configs."""
    if not filepath_str:
        return False
    filepath_str = filepath_str.strip().strip('"').strip("'")
    try:
        p = Path(filepath_str)
        if not p.is_absolute():
            p = WORKSPACE_ROOT / p
        p = p.resolve()
        try:
            rel = p.relative_to(WORKSPACE_ROOT.resolve())
        except ValueError:
            return False
        parts = rel.parts
        if any(part in WORKSPACE_EXCLUDE_PARTS for part in parts):
            return False
        return True
    except Exception:
        return False


def is_logic_file_requiring_learnings(filepath_str: str) -> bool:
    """Returns True when an edited workspace file sits inside engine/, digest/, or json_db/."""
    if not filepath_str:
        return False
    filepath_str = filepath_str.strip().strip('"').strip("'")
    try:
        p = Path(filepath_str)
        if not p.is_absolute():
            p = WORKSPACE_ROOT / p
        rel = p.resolve().relative_to(WORKSPACE_ROOT.resolve())
        if not rel.parts:
            return False
        top = rel.parts[0].lower()
        if top in {"engine", "digest", "json_db"}:
            return True
        if rel.as_posix().lower().startswith("data/databases/json_db/"):
            return True
        return False
    except Exception:
        return False


def _prefer_full_transcript(log_dir: Path) -> Path | None:
    """Prefers transcript_full.jsonl per SGC-08a when present, falling back to transcript.jsonl."""
    full_file = log_dir / "transcript_full.jsonl"
    if full_file.exists():
        return full_file
    std_file = log_dir / "transcript.jsonl"
    if std_file.exists():
        return std_file
    return None


def get_active_transcript_path():
    """Detect the active conversation transcript based on .active_session_id or mtime fallback."""
    session_id_file = WORKSPACE_ROOT / ".active_session_id"
    if session_id_file.exists():
        try:
            conv_id = session_id_file.read_text(encoding="utf-8").strip()
            chosen = _prefer_full_transcript(BRAIN_DIR / conv_id / ".system_generated" / "logs")
            if chosen is not None:
                return chosen
        except Exception:
            pass

    if not BRAIN_DIR.exists():
        return None

    active_path = None
    max_mtime = 0
    for p in BRAIN_DIR.iterdir():
        if p.is_dir():
            chosen = _prefer_full_transcript(p / ".system_generated" / "logs")
            if chosen is not None:
                try:
                    head_txt = chosen.read_text(encoding="utf-8", errors="ignore")[:25000]
                    if "Typikon Coded" not in head_txt:
                        continue
                except Exception:
                    pass
                mtime = chosen.stat().st_mtime
                if mtime > max_mtime:
                    max_mtime = mtime
                    active_path = chosen
    return active_path


def get_text_from_step(step):
    content = step.get('content')
    if content is None:
        return ''
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        texts = []
        for item in content:
            if isinstance(item, dict) and 'text' in item:
                texts.append(item['text'])
        return '\n'.join(texts)
    return str(content)


def get_tool_calls(step):
    calls = []
    if step.get('tool_calls'):
        for tc in step['tool_calls']:
            if isinstance(tc, dict):
                calls.append({
                    'name': tc.get('name', ''),
                    'args': tc.get('args', {}) or {},
                })
    return calls


def contains_checklist(text):
    """
    Progressive-disclosure Pre-Flight check (Decision Q6):
    Requires lean core governance (AGENTS.md + project_facts.md + anti_patterns.md + [STATE.md or learnings.md]),
    while remaining backward-compatible with historical transcripts that cited the 4 legacy files.
    """
    text_lower = text.lower()
    has_core = all(f in text_lower for f in CORE_CHECKLIST_FILES) and (
        'state.md' in text_lower or 'learnings.md' in text_lower
    )
    rule_citation = bool(re.search(r'\b[Rr]ule\s+\d+\b', text)) or 'sgc-' in text_lower
    checklist_kw = "pre-flight" in text_lower or "preflight" in text_lower or "checklist" in text_lower
    return has_core and (rule_citation or checklist_kw)


def contains_verification_tool_call(step):
    for tc in get_tool_calls(step):
        if tc['name'] == 'run_command':
            cmd_args = tc.get('args', {})
            cmd = str(cmd_args.get('CommandLine', '')).strip().strip('"')
            for pattern in VERIFICATION_CMD_PATTERNS:
                if pattern.search(cmd):
                    return True
    return False


def has_verification_nearby(steps, model_step_index):
    for i in range(model_step_index, -1, -1):
        step = steps[i]
        if step.get('source') == 'USER_EXPLICIT' or step.get('type') == 'USER_INPUT':
            break
        if contains_verification_tool_call(step):
            return True
    return False


def check_pager_bypass(command_str):
    for pattern in PAGER_BYPASS_PATTERNS:
        if pattern.search(command_str):
            return True
    return False


def test_session_compliance():
    """Verify that the current conversation complies with all operational guidelines."""
    transcript_path = get_active_transcript_path()
    if not transcript_path:
        pytest.skip("No conversation transcripts found in the brain directory.")

    print(f"\nAuditing active transcript: {transcript_path}")

    steps = []
    with open(transcript_path, 'r', encoding='utf-8') as f:
        for line_no, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                step = json.loads(line)
                step['line_number'] = line_no
                steps.append(step)
            except json.JSONDecodeError:
                pass

    if not steps:
        pytest.skip("Active transcript is empty.")

    # 1. Progressive-Disclosure Pre-Flight Checklist Verification
    modified_files = []
    modified_logic_files = []
    checklist_done = False
    learnings_loaded = False

    for step in steps:
        if step.get('source') == 'MODEL':
            text = get_text_from_step(step)
            if contains_checklist(text):
                checklist_done = True
            if 'learnings.md' in text.lower():
                learnings_loaded = True

        for tc in get_tool_calls(step):
            if tc['name'] in ('read_file', 'view_file'):
                rpath = str(tc['args'].get('Path', tc['args'].get('AbsolutePath', ''))).lower()
                if 'learnings.md' in rpath:
                    learnings_loaded = True
            if tc['name'] in EDIT_TOOL_NAMES:
                args = tc['args']
                target_file = args.get('Path', args.get('TargetFile', ''))
                if not target_file:
                    target_file = args.get('Target_File', args.get('file_path', args.get('path', '')))
                if target_file:
                    target_file_str = str(target_file).strip().strip('"')
                    if is_workspace_file(target_file_str):
                        modified_files.append((target_file_str, step['line_number']))
                        if is_logic_file_requiring_learnings(target_file_str):
                            modified_logic_files.append((target_file_str, step['line_number']))

    if modified_files and not checklist_done:
        first_file, line_no = modified_files[0]
        pytest.fail(
            f"Pre-flight Checklist Failure! Modified workspace file ('{first_file}' at line {line_no}) "
            f"before completing the Progressive-Disclosure Pre-Flight Checklist (AGENTS.md, STATE.md, project_facts.md, anti_patterns.md)."
        )

    if modified_logic_files and not learnings_loaded:
        first_logic, line_no = modified_logic_files[0]
        pytest.fail(
            f"Progressive-Disclosure Rubric Check Failure! Modified logic file ('{first_logic}' at line {line_no}) "
            f"without loading learnings.md via typikon_canonical_auditor."
        )

    # 2. Banned Phrases Verification
    for idx, step in enumerate(steps):
        if step.get('source') == 'MODEL' and step.get('type') in ('PLANNER_RESPONSE', 'message'):
            text = get_text_from_step(step)
            for pattern, phrase_name in BANNED_PHRASES:
                if pattern.search(text):
                    if not has_verification_nearby(steps, idx):
                        snippet = text[:150].replace('\n', ' ').strip()
                        pytest.fail(
                            f"Banned Phrase Violation! Used '{phrase_name}' at line {step['line_number']} "
                            f"without running a verification command in the same turn.\nSnippet: \"{snippet}...\""
                        )

    # 3. Interactive Pager Lock Hazard Verification
    for step in steps:
        for tc in get_tool_calls(step):
            if tc['name'] == 'run_command':
                cmd_args = tc['args']
                cmd_str = str(cmd_args.get('CommandLine', '')).strip().strip('"')
                if not cmd_str:
                    cmd_str = str(cmd_args.get('command', cmd_args.get('cmd', str(cmd_args))))
                if re.search(r'\bgit\s+diff\b', cmd_str, re.IGNORECASE) or re.search(r'\bgit\s+log\b', cmd_str, re.IGNORECASE):
                    if not check_pager_bypass(cmd_str):
                        pytest.fail(
                            f"Interactive Pager Hazard! Command '{cmd_str}' at line {step['line_number']} "
                            f"lacks a pager bypass (--no-pager or $env:PAGER='cat')."
                        )


def test_no_split_brain_dirs_and_brain_byte_budget():
    """Verify v6.0 brain invariants: zero orphan .agents/references/, SKILL.md <= 4,000 B, core brain <= 256,000 B."""
    for forbidden_dir in (".agent", ".ai", ".antigravity", ".agents/brain", ".agents/rules", ".agents/references", "audit_results"):
        target = WORKSPACE_ROOT / forbidden_dir
        assert not target.exists(), f"Forbidden split-brain / orphan directory exists: {target}"

    agents_md = WORKSPACE_ROOT / ".agents" / "AGENTS.md"
    assert agents_md.is_file(), "Missing .agents/AGENTS.md"
    assert agents_md.stat().st_size < 12000, f".agents/AGENTS.md exceeds 12,000 B v8.0 target: {agents_md.stat().st_size} B"
    assert agents_md.stat().st_size <= 16000, f".agents/AGENTS.md exceeds 16,000 B ceiling: {agents_md.stat().st_size} B"
    agents_txt = agents_md.read_text(encoding="utf-8")
    for req_ptr in (
        "SGC-09",
        "query_witness_cube.py",
        "musescore_master_inventory.json",
        "ecosystem_step1_radar.json",
        "typikon_coded.json",
        "GLOBAL_ECOSYSTEM_STATE.md",
    ):
        assert req_ptr in agents_txt, f".agents/AGENTS.md missing required v8.0 pointer '{req_ptr}'"

    hooks_json = WORKSPACE_ROOT / ".agents" / "hooks.json"
    assert hooks_json.is_file(), "Missing .agents/hooks.json"
    hooks_obj = json.loads(hooks_json.read_text(encoding="utf-8"))
    gov_spec = hooks_obj.get("typikon-coded-governance", {})
    sess_start = gov_spec.get("SessionStart", [])
    assert isinstance(sess_start, list) and len(sess_start) >= 1, "Missing SessionStart array in .agents/hooks.json"
    assert any(
        isinstance(h, dict)
        and h.get("type") == "command"
        and "ecosystem_runtime_hook.py" in str(h.get("command", ""))
        and "--mode session-start" in str(h.get("command", ""))
        and '"' not in str(h.get("command", ""))
        for h in sess_start
    ), "SessionStart in .agents/hooks.json must invoke unquoted ecosystem_runtime_hook.py --mode session-start"

    deliv_path = WORKSPACE_ROOT / "_brain" / "deliverables_manifest.json"
    assert deliv_path.is_file(), "Missing _brain/deliverables_manifest.json"
    dm = json.loads(deliv_path.read_text(encoding="utf-8"))
    assert dm.get("schema_version") == "2.0.0"
    canon_paths = [e["path"] for e in dm.get("canonical_deliverables", [])]
    report_entries = dm.get("reports_index", [])
    report_paths = [e["path"] for e in report_entries]
    assert set(canon_paths).isdisjoint(set(report_paths)), (
        "Duplicate paths detected between canonical_deliverables and reports_index"
    )
    for rel_p in canon_paths + report_paths:
        assert (WORKSPACE_ROOT / rel_p).exists(), f"Missing deliverable path on disk: {rel_p}"
    for r_entry in report_entries:
        rp = WORKSPACE_ROOT / r_entry["path"]
        assert rp.stat().st_size == r_entry["size_bytes"], f"Size mismatch on {r_entry['path']}"
        assert hashlib.sha256(rp.read_bytes()).hexdigest() == r_entry["sha256"], f"SHA-256 mismatch on {r_entry['path']}"
    indexed_reports_lower = {p.lower() for p in canon_paths + report_paths}
    for sub_glob in ("reports/*.md", "reports/handoffs/*.md"):
        for rmd in sorted(WORKSPACE_ROOT.glob(sub_glob)):
            if rmd.is_file():
                rel_rmd = rmd.relative_to(WORKSPACE_ROOT).as_posix().lower()
                assert rel_rmd in indexed_reports_lower, f"Unindexed report/handoff .md: {rel_rmd}"

    chronicle_md = WORKSPACE_ROOT / "CHRONICLE.md"
    assert chronicle_md.is_file(), "Missing root CHRONICLE.md"

    for skill_md in (WORKSPACE_ROOT / ".agents" / "skills").rglob("SKILL.md"):
        assert skill_md.stat().st_size <= 4000, f"{skill_md} exceeds 4,000 B router cap: {skill_md.stat().st_size} B"

    core_brain_bytes = 0
    for base_sub in (".agents", "_brain"):
        bdir = WORKSPACE_ROOT / base_sub
        if not bdir.is_dir():
            continue
        for f in bdir.rglob("*"):
            if not f.is_file() or f.name.lower() in {"desktop.ini", ".gitkeep"}:
                continue
            rel_posix = f.relative_to(WORKSPACE_ROOT).as_posix()
            if rel_posix.startswith(".agents/scripts/") or rel_posix.startswith("_brain/config/"):
                continue
            if rel_posix.startswith(".agents/skills/") and "/references/" in rel_posix:
                continue
            core_brain_bytes += f.stat().st_size

    assert core_brain_bytes <= 256_000, f"Core .agents/ + _brain/ exceeds 256,000 B budget: {core_brain_bytes} B"


def test_no_unaligned_chant_lab_ready_tickets():
    """Verify 0 unaligned chant_lab tickets, §4-safe Data/Inbox/PDFs SHA-256 parity, and 100% SHA-256 parity across >= 40 Translation + >= 25 Chant Indexer corpora."""
    pe_dir = WORKSPACE_ROOT / "Data" / "Inbox" / "pipeline_events"
    chant_lab_tickets = list(pe_dir.glob("chant_lab_*.ready.json"))
    assert len(chant_lab_tickets) == 0, f"Found unaligned chant_lab_*.ready.json tickets: {chant_lab_tickets}"

    inbox_dir = WORKSPACE_ROOT / "Data" / "Inbox"
    pdfs_subdir = inbox_dir / "PDFs"
    if pdfs_subdir.exists():
        sub_entries = sorted(p for p in pdfs_subdir.iterdir() if p.name.lower() != "desktop.ini")
        for sub_pdf in sub_entries:
            assert sub_pdf.is_file() and sub_pdf.suffix.lower() == ".pdf", (
                f"Unexpected non-PDF entry in Data/Inbox/PDFs/: {sub_pdf}"
            )
            canon_pdf = inbox_dir / sub_pdf.name
            assert canon_pdf.is_file(), f"Missing canonical Data/Inbox/{sub_pdf.name} for PDFs/{sub_pdf.name}"
            assert (
                hashlib.sha256(sub_pdf.read_bytes()).hexdigest()
                == hashlib.sha256(canon_pdf.read_bytes()).hexdigest()
            ), f"SHA-256 mismatch between Data/Inbox/PDFs/{sub_pdf.name} and Data/Inbox/{sub_pdf.name}"
    assert not (inbox_dir / "Archive").exists(), "Empty Data/Inbox/Archive directory must remain evicted"
    assert not (inbox_dir / "byzantinoslavica_wing_b_handoff" / "wing_b_ready").exists(), (
        "Promoted Data/Inbox/byzantinoslavica_wing_b_handoff/wing_b_ready directory must remain evicted"
    )

    manifest_ready = json.loads((pe_dir / "translation_corpus_manifest.ready.json").read_text(encoding="utf-8"))
    expected_mon_count = int(manifest_ready["total_monuments_ready"])
    expected_mids = {m["monument_id"] for m in manifest_ready["monuments"]}
    assert expected_mon_count >= 40

    translation_tickets = [
        f for f in sorted(pe_dir.glob("translation_*.ready.json"))
        if f.name != "translation_corpus_manifest.ready.json"
    ]
    assert len(translation_tickets) == expected_mon_count, (
        f"Expected {expected_mon_count} active translation_*.ready.json tickets, found {len(translation_tickets)}"
    )
    mon_map = {
        p.name.replace("_atomic_corpus.json", ""): p.parent
        for p in inbox_dir.rglob("*_atomic_corpus.json")
    }
    assert set(mon_map.keys()).issubset(expected_mids), (
        f"Unexpected monument atomic corpora in Data/Inbox: {sorted(set(mon_map.keys()) - expected_mids)}"
    )
    for ticket_file in translation_tickets:
        data = json.loads(ticket_file.read_text(encoding="utf-8"))
        mid = data.get("monument_id")
        assert mid in expected_mids, f"Unexpected monument_id in {ticket_file.name}"
        ticket_sha = data.get("artifacts", {}).get("atomic_corpus_sha256")
        assert ticket_sha, f"Missing atomic_corpus_sha256 in {ticket_file.name}"
        mdir = mon_map.get(mid)
        if mdir is not None:
            atomic_sha = hashlib.sha256((mdir / f"{mid}_atomic_corpus.json").read_bytes()).hexdigest()
            assert ticket_sha == atomic_sha, (
                f"SHA-256 mismatch in {ticket_file.name} for {mid}_atomic_corpus.json"
            )
        else:
            # Stage A1 / OFFLOAD-01 Step 7B cold-archived this Inbox mirror copy; verify upstream Translation
            # artifact SHA-256 parity (or verified Step 7A Drive E: offload parity + upstream reconciliation lineage).
            up_rel = data.get("artifacts", {}).get("atomic_corpus_path")
            assert up_rel, f"Missing atomic_corpus_path in {ticket_file.name}"
            up_path = WORKSPACE_ROOT.parent / up_rel
            assert up_path.is_file(), f"Missing upstream Translation corpus {up_rel} for {mid}"
            up_sha = hashlib.sha256(up_path.read_bytes()).hexdigest()
            if ticket_sha != up_sha:
                parity_receipt_path = WORKSPACE_ROOT / "reports" / "audit_results" / "offload_01_sha256_parity_receipt.json"
                assert parity_receipt_path.is_file(), (
                    f"Upstream SHA-256 mismatch in {ticket_file.name} for {up_rel} and missing Step 7A parity receipt"
                )
                parity_receipt = json.loads(parity_receipt_path.read_text(encoding="utf-8"))
                suffix = f"/{mid}_atomic_corpus.json"
                offload_rec = next(
                    (
                        rec for rec in parity_receipt.get("eligible_files", [])
                        if rec.get("rel_path", "").endswith(suffix)
                    ),
                    None,
                )
                assert offload_rec is not None and offload_rec.get("parity_verified") is True, (
                    f"Upstream SHA-256 mismatch in {ticket_file.name} for {up_rel} with no verified offload receipt"
                )
                assert offload_rec.get("dest_sha256") == ticket_sha, (
                    f"Offload receipt SHA-256 mismatch in {ticket_file.name} for {mid}_atomic_corpus.json"
                )
                dest_dir = Path(parity_receipt["dest_dir"])
                offload_file = dest_dir / Path(offload_rec["rel_path"])
                assert offload_file.is_file(), f"Missing verified Drive E: offload copy {offload_file}"
                offload_bytes = offload_file.read_bytes()
                assert hashlib.sha256(offload_bytes).hexdigest() == ticket_sha, (
                    f"Live Drive E: SHA-256 mismatch for {offload_file}"
                )
                offload_obj = json.loads(offload_bytes.decode("utf-8"))
                assert offload_obj.get("hub_reconciled_from_upstream_sha256") == up_sha, (
                    f"Upstream SHA-256 mismatch in {ticket_file.name} for {up_rel} "
                    f"(hub_reconciled_from_upstream_sha256 != {up_sha})"
                )

    # Verify all >= 50 Chant Indexer (irm|apo|lit|osm)_*_atomic_chant_corpus.json files match 2x chant_*.ready.json tickets
    assert not pdfs_subdir.exists(), "Residual Data/Inbox/PDFs/ directory must remain evicted (§4)"
    chant_corpora = {
        p.name.replace("_atomic_chant_corpus.json", ""): p
        for p in sorted(inbox_dir.glob("*_atomic_chant_corpus.json"))
        if p.name.startswith(("irm_", "apo_", "lit_", "osm_"))
    }
    assert len(chant_corpora) >= 40, (
        f"Expected >= 40 (irm|apo)_*_atomic_chant_corpus.json in Data/Inbox, found {len(chant_corpora)}"
    )

    chant_tickets = sorted(pe_dir.glob("chant_*.ready.json"))
    assert len(chant_tickets) == 2 * len(chant_corpora), (
        f"Expected {2 * len(chant_corpora)} chant_*.ready.json tickets, found {len(chant_tickets)}"
    )
    for ctk_file in chant_tickets:
        ctk = json.loads(ctk_file.read_text(encoding="utf-8"))
        slug = ctk.get("storage_slug")
        cpath = chant_corpora.get(slug)
        assert cpath is not None, f"Missing Data/Inbox/{slug}_atomic_chant_corpus.json for {ctk_file.name}"
        live_sha = hashlib.sha256(cpath.read_bytes()).hexdigest()
        exp_sha = ctk.get("artifact_sha256") or ctk.get("atomic_corpus_sha256") or ctk.get("sha256")
        assert live_sha == exp_sha, f"SHA-256 mismatch in {ctk_file.name}: {live_sha} != {exp_sha}"


def test_main_js_declarative_deny_lint():
    """DO-08 blocking CI deny-lint: Cantor Dashboard main.js must remain a 0-innerHTML declarative AST view shell."""
    main_js = WORKSPACE_ROOT / "Data" / "prototypes" / "cantor_dashboard" / "main.js"
    assert main_js.is_file(), f"Missing Cantor Dashboard frontend: {main_js}"
    src = main_js.read_text(encoding="utf-8")

    forbidden_rules = [
        # Liturgical rule logic
        ("liturgical_rule:All-Night Vigil", re.compile(r"All-Night Vigil")),
        ("liturgical_rule:Polyeleos", re.compile(r"Polyeleos")),
        ("liturgical_rule:hasAppointedKatavasia", re.compile(r"hasAppointedKatavasia")),
        ("liturgical_rule:great_vespers_vigil", re.compile(r"great_vespers_vigil")),
        ("liturgical_rule:[LORD]", re.compile(r'"\[LORD\]"')),
        ("liturgical_rule:[POL]", re.compile(r'"\[POL\]"')),
        # Markdown scraping
        ("markdown_scraping:parseServiceDigest", re.compile(r"parseServiceDigest")),
        ("markdown_scraping:extractMetadata", re.compile(r"extractMetadata")),
        ("markdown_scraping:formatMarkdownHtml", re.compile(r"formatMarkdownHtml")),
        ("markdown_scraping:/^##\\s", re.compile(r"/\^##\\s")),
        ("markdown_scraping:Vestment colou?r:", re.compile(r"Vestment colou\?r:")),
        # Unsafe DOM injection
        ("unsafe_dom:innerHTML_assignment", re.compile(r"\.innerHTML\s*[+]?=")),
    ]

    violations = []
    for label, pattern in forbidden_rules:
        for line_no, line in enumerate(src.splitlines(), 1):
            if pattern.search(line):
                violations.append(f"{label} at line {line_no}: {line.strip()[:120]}")

    assert not violations, (
        "DO-08 Declarative main.js Deny-Lint failed!\n" + "\n".join(violations)
    )
