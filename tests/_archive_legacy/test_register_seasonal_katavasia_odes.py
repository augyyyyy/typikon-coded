import ast
import json
import shutil
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROJECTS_ROOT = PROJECT_ROOT.parent
SHARED_LEXICON = PROJECTS_ROOT / "Shared_Lexicon"
if str(SHARED_LEXICON) not in sys.path:
    sys.path.insert(0, str(SHARED_LEXICON))
if str(PROJECT_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

import atomic_corpus_resolver  # noqa: E402
import register_seasonal_katavasia_odes as rsko  # noqa: E402


SCRIPT_PATH = PROJECT_ROOT / "scripts" / "register_seasonal_katavasia_odes.py"


def _init_temp_corpus(tmp_path: Path) -> Path:
    corpus_dir = tmp_path / "atomic_corpus"
    corpus_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(
        SHARED_LEXICON / "atomic_corpus" / "atomic_corpus.schema.json",
        corpus_dir / "atomic_corpus.schema.json",
    )
    for division, shard_name in atomic_corpus_resolver.SHARD_MAP.items():
        (corpus_dir / shard_name).write_text(
            json.dumps(
                {
                    "schema_version": "1.0.0",
                    "corpus_division": division,
                    "entries": {},
                },
                indent=2,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
    atomic_corpus_resolver.compile_master_corpus(corpus_dir=corpus_dir)
    return corpus_dir


def test_uses_register_entries_batch_only_ast():
    tree = ast.parse(SCRIPT_PATH.read_text(encoding="utf-8"))
    imported_names: set[str] = set()
    called_names: set[str] = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "atomic_corpus_resolver":
            for alias in node.names:
                imported_names.add(alias.name)
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                called_names.add(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                called_names.add(node.func.attr)

    assert "register_entries_batch" in imported_names
    assert "register_entry" not in imported_names
    assert "register_entries_batch" in called_names
    assert "register_entry" not in called_names
    assert hasattr(rsko, "register_entries_batch")


def test_batch_registration_and_idempotency(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    corpus_dir = _init_temp_corpus(tmp_path)
    ks_copy = tmp_path / "katavasia_seasons.json"
    shutil.copy2(PROJECT_ROOT / "json_db" / "katavasia_seasons.json", ks_copy)

    lock_acquisitions = 0
    master_compiles = 0

    orig_lock = atomic_corpus_resolver.AtomicCorpusLock
    orig_compile = atomic_corpus_resolver.compile_master_corpus

    class CountingLock:
        def __init__(self, lock_path: Path, *args, **kwargs):
            self._inner = orig_lock(lock_path, *args, **kwargs)

        def __enter__(self):
            nonlocal lock_acquisitions
            lock_acquisitions += 1
            return self._inner.__enter__()

        def __exit__(self, exc_type, exc_val, exc_tb):
            return self._inner.__exit__(exc_type, exc_val, exc_tb)

    def counting_compile(corpus_dir: Path = atomic_corpus_resolver.CORPUS_DIR):
        nonlocal master_compiles
        master_compiles += 1
        return orig_compile(corpus_dir=corpus_dir)

    monkeypatch.setattr(atomic_corpus_resolver, "AtomicCorpusLock", CountingLock)
    monkeypatch.setattr(atomic_corpus_resolver, "compile_master_corpus", counting_compile)

    # First run: registers all 19 cycles x 8 odes = 152 entries in 1 batch
    res1 = rsko.main(
        corpus_dir=corpus_dir,
        base_root=PROJECTS_ROOT,
        kat_seasons_path=ks_copy,
    )
    assert res1["cycles"] == 19
    assert res1["registered"] == 152
    assert lock_acquisitions == 1
    assert master_compiles == 1

    ok, report = atomic_corpus_resolver.verify_all_shards(
        corpus_dir=corpus_dir,
        base_root=PROJECTS_ROOT,
    )
    assert ok, f"verify_all_shards failed: {report}"
    assert report["total_entries_verified"] == 152

    sh3 = json.loads((corpus_dir / "03_irmologion.json").read_text(encoding="utf-8"))
    kat_keys = [k for k in sh3["entries"] if k.startswith("IRM-") and k.endswith("-KATAVASIA")]
    assert len(kat_keys) == 152

    # Idempotent second run: 0 entries registered, 0 additional locks or recompiles
    res2 = rsko.main(
        corpus_dir=corpus_dir,
        base_root=PROJECTS_ROOT,
        kat_seasons_path=ks_copy,
    )
    assert res2["cycles"] == 19
    assert res2["registered"] == 0
    assert res2["kat_seasons_updated"] is False
    assert lock_acquisitions == 1
    assert master_compiles == 1
