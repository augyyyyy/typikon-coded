# -*- coding: utf-8 -*-
"""Local import bridge to `Projects/scripts/ecosystem_genome.py` (SGC-11).

Resolves `Projects/scripts/ecosystem_genome.py` dynamically relative to the
workspace root without hardcoding drive letters or violating §7 write boundaries.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
_GENOME_PATH = _REPO_ROOT.parent / "scripts" / "ecosystem_genome.py"


def _load_genome_module():
    mod_name = "_projects_ecosystem_genome"
    if mod_name in sys.modules:
        return sys.modules[mod_name]
    if not _GENOME_PATH.is_file():
        raise FileNotFoundError(f"Missing shared ecosystem genome at {_GENOME_PATH}")
    spec = importlib.util.spec_from_file_location(mod_name, str(_GENOME_PATH))
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load spec for {_GENOME_PATH}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


_genome = _load_genome_module()

ALL_VALID_DOT_BOOKS = _genome.ALL_VALID_DOT_BOOKS
CANONICAL_SERVICE_BOOKS = _genome.CANONICAL_SERVICE_BOOKS
CURATED_EXTENSION_NAMESPACES = _genome.CURATED_EXTENSION_NAMESPACES
OrganismPacket = _genome.OrganismPacket
TAINTED_PROCESS_EPOCH_MARKERS = _genome.TAINTED_PROCESS_EPOCH_MARKERS
VerificationTier = _genome.VerificationTier
compute_bytes_sha256 = _genome.compute_bytes_sha256
extract_hieratic_pronouns = _genome.extract_hieratic_pronouns
is_process_epoch_tainted = _genome.is_process_epoch_tainted
is_valid_v11_dot = _genome.is_valid_v11_dot
load_json_bom_safe = _genome.load_json_bom_safe
normalize_slavonic_stem = _genome.normalize_slavonic_stem
resolve_portable_media_uri = _genome.resolve_portable_media_uri
verify_packet_untainted = _genome.verify_packet_untainted

__all__ = [
    "ALL_VALID_DOT_BOOKS",
    "CANONICAL_SERVICE_BOOKS",
    "CURATED_EXTENSION_NAMESPACES",
    "OrganismPacket",
    "TAINTED_PROCESS_EPOCH_MARKERS",
    "VerificationTier",
    "compute_bytes_sha256",
    "extract_hieratic_pronouns",
    "is_process_epoch_tainted",
    "is_valid_v11_dot",
    "load_json_bom_safe",
    "normalize_slavonic_stem",
    "resolve_portable_media_uri",
    "verify_packet_untainted",
]
