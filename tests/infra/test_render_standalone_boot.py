# -*- coding: utf-8 -*-
"""Regression suite for Render standalone deployment boot and SGC-11 genome fallback parity.

Verifies:
1. Monorepo-first precedence (`ECOSYSTEM_GENOME_PATH` -> `../scripts/ecosystem_genome.py` -> standalone fallback).
2. Exact parity across all 14 `__all__` SGC-11 symbols between `Projects/scripts/ecosystem_genome.py`
   and the in-repo standalone fallback in `engine/genome_bridge.py`.
3. Isolated Render standalone boot inside a clean `tmp_path` directory with NO `../scripts`,
   NO `../Shared_Lexicon`, NO `.agents`, and NO untracked `Data/Service Books`:
   - `cantor_dashboard/server.py` imports cleanly via standalone fallback
   - `load_databases()` succeeds
   - `RuthenianEngine` resolves context, rubrics, booklet, digest, and witness-cube fallbacks
   - Live HTTP server responds HTTP 200 to `/healthz`, `/`, and `/api/resolve?date=2026-04-05`.
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from engine import genome_bridge

REPO_ROOT = Path(__file__).resolve().parents[2]
MONOREPO_GENOME_PATH = REPO_ROOT.parent / "scripts" / "ecosystem_genome.py"


def _load_monorepo_genome_directly():
    assert MONOREPO_GENOME_PATH.is_file(), f"Expected monorepo genome at {MONOREPO_GENOME_PATH}"
    mod_name = "_test_monorepo_genome"
    if mod_name in sys.modules:
        return sys.modules[mod_name]
    spec = importlib.util.spec_from_file_location(mod_name, str(MONOREPO_GENOME_PATH))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------------------
# 1. Resolution Precedence Tests
# ---------------------------------------------------------------------------

def test_monorepo_first_resolution_active_in_workspace(monkeypatch):
    monkeypatch.delenv("ECOSYSTEM_GENOME_PATH", raising=False)
    resolved = genome_bridge._resolve_genome_path()
    assert resolved == MONOREPO_GENOME_PATH
    assert genome_bridge._GENOME_SOURCE == "monorepo"


def test_env_override_takes_precedence_over_monorepo(tmp_path, monkeypatch):
    custom_genome = tmp_path / "custom_ecosystem_genome.py"
    custom_genome.write_text(MONOREPO_GENOME_PATH.read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setenv("ECOSYSTEM_GENOME_PATH", str(custom_genome))
    resolved = genome_bridge._resolve_genome_path()
    assert resolved == custom_genome


def test_standalone_fallback_activates_when_monorepo_and_env_absent(tmp_path, monkeypatch):
    missing_path = tmp_path / "nonexistent_scripts" / "ecosystem_genome.py"
    monkeypatch.delenv("ECOSYSTEM_GENOME_PATH", raising=False)
    monkeypatch.setattr(genome_bridge, "_GENOME_PATH", missing_path)
    assert genome_bridge._resolve_genome_path() is None
    mod, source = genome_bridge._load_genome_module()
    assert source == "standalone_fallback"
    for sym in genome_bridge.__all__:
        assert hasattr(mod, sym), f"Standalone fallback missing exported symbol: {sym}"


# ---------------------------------------------------------------------------
# 2. Exact SGC-11 Parity Tests (All 14 `__all__` Symbols)
# ---------------------------------------------------------------------------

def test_standalone_fallback_exports_exact_14_symbols_and_constants():
    mono = _load_monorepo_genome_directly()
    fb = genome_bridge._load_standalone_fallback()

    assert len(genome_bridge.__all__) == 14
    for sym in genome_bridge.__all__:
        assert hasattr(mono, sym), f"Monorepo genome missing {sym}"
        assert hasattr(fb, sym), f"Standalone fallback missing {sym}"

    assert fb.ALL_VALID_DOT_BOOKS == mono.ALL_VALID_DOT_BOOKS
    assert fb.CANONICAL_SERVICE_BOOKS == mono.CANONICAL_SERVICE_BOOKS
    assert fb.CURATED_EXTENSION_NAMESPACES == mono.CURATED_EXTENSION_NAMESPACES
    assert fb.TAINTED_PROCESS_EPOCH_MARKERS == mono.TAINTED_PROCESS_EPOCH_MARKERS

    for attr in (
        "QUARANTINED_FALSE_JOIN",
        "SCHEMA_VALID",
        "SUBSLOT_CONGRUENT",
        "JOIN_VERIFIED",
        "HUMAN_VERIFIED",
        "ALL",
    ):
        assert getattr(fb.VerificationTier, attr) == getattr(mono.VerificationTier, attr)


def test_standalone_parity_organism_packet_and_verify_packet_untainted():
    mono = _load_monorepo_genome_directly()
    fb = genome_bridge._load_standalone_fallback()

    raw = {
        "schema_version": "11.0",
        "source_spoke": "Typikon Coded",
        "process_epoch": "v11-neon-high",
        "verification_tier": "join_verified",
        "sha256": "abc123",
        "payload": {"dot": "oct.tone1.sat_vespers.stichera_lord_i_call.1"},
    }
    p_mono = mono.OrganismPacket.from_dict(raw)
    p_fb = fb.OrganismPacket.from_dict(raw)
    assert p_fb.to_dict() == p_mono.to_dict()

    # Frozen dataclass check
    with pytest.raises(Exception):
        p_fb.source_spoke = "mutated"  # type: ignore[misc]

    backbone = {"oct.tone1.sat_vespers.stichera_lord_i_call.1"}
    cases = [
        (p_mono, p_fb, {"backbone_dots": backbone}),
        (p_mono, p_fb, {"backbone_dots": backbone, "allow_human_verified_only": True}),
        ({"process_epoch": "gemini-4-flash"}, {"process_epoch": "gemini-4-flash"}, {}),
        ({"process_epoch": ""}, {"process_epoch": ""}, {}),
        (
            {"process_epoch": "v11-neon-high", "verification_tier": "bogus"},
            {"process_epoch": "v11-neon-high", "verification_tier": "bogus"},
            {},
        ),
        (
            {
                "process_epoch": "v11-neon-high",
                "dot": [
                    "oct.tone1.sat_vespers.stichera_lord_i_call.1",
                    "men.09_01.vespers.stichera_lord_i_call.1",
                ],
            },
            {
                "process_epoch": "v11-neon-high",
                "dot": [
                    "oct.tone1.sat_vespers.stichera_lord_i_call.1",
                    "men.09_01.vespers.stichera_lord_i_call.1",
                ],
            },
            {},
        ),
        (
            {"process_epoch": "v11-neon-high", "dot": "men.jan01.vespers.stichera.1"},
            {"process_epoch": "v11-neon-high", "dot": "men.jan01.vespers.stichera.1"},
            {},
        ),
    ]
    for pkt_m, pkt_f, kwargs in cases:
        assert fb.verify_packet_untainted(pkt_f, **kwargs) == mono.verify_packet_untainted(
            pkt_m, **kwargs
        )


def test_standalone_parity_all_functions(tmp_path):
    mono = _load_monorepo_genome_directly()
    fb = genome_bridge._load_standalone_fallback()

    # is_process_epoch_tainted
    for epoch in [
        None,
        "",
        "   ",
        "pre-sme03-legacy",
        "GEMINI-4-FLASH",
        "claude-opus",
        "v11-neon-high",
        "sme03-hydrogen-medium",
    ]:
        assert fb.is_process_epoch_tainted(epoch) == mono.is_process_epoch_tainted(epoch)

    # is_valid_v11_dot
    backbone = {"oct.tone1.sat_vespers.stichera_lord_i_call.1", "paralit.akathist.moleben.kontakion.1"}
    dot_samples = [
        "",
        "not.enough.segs",
        "OCT.tone1.sat_vespers.stichera_lord_i_call.1",
        "bogus.tone1.sat_vespers.stichera_lord_i_call.1",
        "men.jan01.vespers.stichera_lord_i_call.1",
        "men.hist_ext.vespers.stichera_lord_i_call.1",
        "men.09_01.general_office.stichera.1",
        "men.09_01.vespers.stichera.x_fol_12r",
        "oct.tone1.liturgy.canon_ode_1.1",
        "oct.tone1.vespers.canon_ode_3.1",
        "oct.tone1.sat_vespers.stichera_lord_i_call.1",
        "paralit.akathist.moleben.kontakion.1",
        "pedag.tone1.matins.irmos.1",
    ]
    for d in dot_samples:
        assert fb.is_valid_v11_dot(d) == mono.is_valid_v11_dot(d)
        assert fb.is_valid_v11_dot(d, backbone_dots=backbone) == mono.is_valid_v11_dot(
            d, backbone_dots=backbone
        )

    # compute_bytes_sha256
    for blob in [b"", b"typikon", "Господи помилуй".encode("utf-8")]:
        assert fb.compute_bytes_sha256(blob) == mono.compute_bytes_sha256(blob)

    # load_json_bom_safe (UTF-8 and UTF-8-BOM)
    utf8_file = tmp_path / "plain.json"
    bom_file = tmp_path / "bom.json"
    sample_obj = {"key": "Слава во вышних Богу", "count": 42}
    utf8_file.write_text(json.dumps(sample_obj, ensure_ascii=False), encoding="utf-8")
    bom_file.write_text(json.dumps(sample_obj, ensure_ascii=False), encoding="utf-8-sig")
    assert fb.load_json_bom_safe(utf8_file) == mono.load_json_bom_safe(utf8_file) == sample_obj
    assert fb.load_json_bom_safe(bom_file) == mono.load_json_bom_safe(bom_file) == sample_obj

    # normalize_slavonic_stem
    slavonic_samples = [
        "",
        "Гд\u0483ь Бг\u0483ъ нашъ [и Спсъ]",
        "Бце Дво радуйся ѿ ѯ ѱ оу ꙋ Ꙗ ꙗ ѣ є ѥ і ї ѵ ѡ ѽ ѧ ѫ ѳ ѕ ґ",
        "Сл\u2de0во \u2df5 члвколюбче",
        "Исусъ Хсъ",
    ]
    for txt in slavonic_samples:
        assert fb.normalize_slavonic_stem(txt) == mono.normalize_slavonic_stem(txt)
        assert fb.normalize_slavonic_stem(
            txt, strip_editorial_brackets=True
        ) == mono.normalize_slavonic_stem(txt, strip_editorial_brackets=True)

    # extract_hieratic_pronouns
    for eng in [
        "",
        "O Lord, Thou hast mercy on us; to Thee be glory, Thy kingdom, Thine is the power, Thyself, Ye people.",
        "Standard modern text without archaic pronouns.",
    ]:
        assert fb.extract_hieratic_pronouns(eng) == mono.extract_hieratic_pronouns(eng)

    # resolve_portable_media_uri
    existing_scan = tmp_path / "scan 01.png"
    existing_scan.write_bytes(b"\x89PNG")
    media_cases = [
        ("", None, None),
        ("scan 01.png", tmp_path, None),
        ("missing.png", tmp_path, None),
        ("$LITURGICAL_LIBRARY_ROOT/scan 01.png", None, tmp_path),
        ("LITURGICAL_LIBRARY_ROOT/missing.png", None, tmp_path),
        ("/opt/render/project/src/scan 01.png", None, None),
    ]
    for raw_p, b_dir, lib_r in media_cases:
        assert fb.resolve_portable_media_uri(
            raw_p, base_dir=b_dir, library_root=lib_r
        ) == mono.resolve_portable_media_uri(raw_p, base_dir=b_dir, library_root=lib_r)


# ---------------------------------------------------------------------------
# 3. Isolated Render Standalone Boot Test (No ../scripts, No ../Shared_Lexicon)
# ---------------------------------------------------------------------------

def _link_or_copy_dir(src: Path, dst: Path) -> None:
    """Link a read-only data directory on Windows (junction) or POSIX (symlink), falling back to copy."""
    if os.name == "nt":
        res = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(dst), str(src)],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0 and dst.exists():
            return
    else:
        try:
            os.symlink(src, dst, target_is_directory=True)
            return
        except OSError:
            pass
    shutil.copytree(src, dst)


def test_isolated_render_standalone_boot_and_http_endpoints(tmp_path):
    """Boot cantor_dashboard/server.py + RuthenianEngine in an isolated directory with NO ../scripts or ../Shared_Lexicon."""
    parent_dir = tmp_path / "render_project"
    isolated_repo = parent_dir / "src"
    isolated_repo.mkdir(parents=True)

    # Copy Python source trees as real files so Path(__file__).resolve() stays inside isolated_repo
    # and CANNOT resolve back to the real monorepo's ../scripts/ecosystem_genome.py.
    for rel_dir in ("engine", "digest", "cantor_dashboard", "Data/prototypes/cantor_dashboard"):
        shutil.copytree(
            REPO_ROOT / rel_dir,
            isolated_repo / rel_dir,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
    shutil.copy2(
        REPO_ROOT / "typikon_digest_generator.py",
        isolated_repo / "typikon_digest_generator.py",
    )

    # Link tracked data directories (json_db, Rubrics, Data/databases/repertoires) without .agents,
    # without ../scripts, without ../Shared_Lexicon, and without untracked Data/Service Books.
    _link_or_copy_dir(REPO_ROOT / "json_db", isolated_repo / "json_db")
    if (REPO_ROOT / "Rubrics").exists():
        _link_or_copy_dir(REPO_ROOT / "Rubrics", isolated_repo / "Rubrics")
    repertoires_src = REPO_ROOT / "Data" / "databases" / "repertoires"
    if repertoires_src.exists():
        (isolated_repo / "Data" / "databases").mkdir(parents=True, exist_ok=True)
        _link_or_copy_dir(repertoires_src, isolated_repo / "Data" / "databases" / "repertoires")

    assert not (parent_dir / "scripts").exists()
    assert not (parent_dir / "Shared_Lexicon").exists()
    assert not (isolated_repo / ".agents").exists()

    probe_script = r"""
import importlib.util
import json
import os
import socketserver
import sys
import threading
import urllib.request
from datetime import date
from pathlib import Path

repo = Path(os.getcwd()).resolve()
sys.path.insert(0, str(repo))

# 1. Import via Render startCommand shim path (`cantor_dashboard/server.py`)
spec = importlib.util.spec_from_file_location("cantor_dashboard_shim", str(repo / "cantor_dashboard" / "server.py"))
shim = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shim)

import engine.genome_bridge as gb
assert gb._GENOME_SOURCE == "standalone_fallback", f"Expected standalone_fallback, got {gb._GENOME_SOURCE}"
assert Path(shim.REPO_DIR).resolve() == repo, f"REPO_DIR mismatch: {shim.REPO_DIR} != {repo}"

# 2. Run load_databases() cleanly with no Data/Service Books
shim.load_databases()

# 3. Direct RuthenianEngine resolution + booklet + digest + witness cube fallback
eng = shim.RuthenianEngine(base_dir=str(repo))
d = date(2026, 4, 5)
ctx = eng.get_liturgical_context(d)
rubrics = eng.resolve_rubrics(ctx)
booklet = eng.generate_full_booklet(ctx, rubrics)
digest = eng.generate_typikon_digest(ctx, rubrics)
cube = eng.get_witness_cube_index()
stack = eng.get_slot_witness_stack("oct.tone1.sat_vespers.stichera_lord_i_call.1")

assert isinstance(ctx, dict) and ctx.get("date") is not None
assert isinstance(rubrics, dict) and len(rubrics) > 0
assert isinstance(booklet, str) and len(booklet) > 0
assert isinstance(digest, str) and len(digest) > 0
assert isinstance(cube, dict)
assert isinstance(stack, dict)

# 4. Boot live HTTP server on ephemeral port and verify /healthz, /, and /api/resolve
socketserver.ThreadingTCPServer.allow_reuse_address = True
httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), shim.CantorDashboardHandler)
port = httpd.server_address[1]
t = threading.Thread(target=httpd.serve_forever, daemon=True)
t.start()
try:
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=15) as r:
        assert r.status == 200
        assert r.read().decode("utf-8").strip() == "OK"

    with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=15) as r:
        assert r.status == 200
        html = r.read().decode("utf-8", errors="replace")
        assert "<html" in html.lower()

    with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/resolve?date=2026-04-05", timeout=30) as r:
        assert r.status == 200
        resolved = json.loads(r.read().decode("utf-8"))
        assert isinstance(resolved, dict) and "error" not in resolved
finally:
    httpd.shutdown()
    httpd.server_close()

print("STANDALONE_RENDER_BOOT_OK")
"""

    env = os.environ.copy()
    env.pop("ECOSYSTEM_GENOME_PATH", None)
    env["PYTHONPATH"] = str(isolated_repo)
    env["PYTHONIOENCODING"] = "utf-8"

    proc = subprocess.run(
        [sys.executable, "-c", probe_script],
        cwd=str(isolated_repo),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=90,
        check=False,
    )
    assert proc.returncode == 0, (
        f"Standalone Render boot failed (rc={proc.returncode}):\n"
        f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    )
    assert "STANDALONE_RENDER_BOOT_OK" in proc.stdout
