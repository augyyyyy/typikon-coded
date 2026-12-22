# -*- coding: utf-8 -*-
"""Local import bridge to `Projects/scripts/ecosystem_genome.py` (SGC-11).

Resolves `Projects/scripts/ecosystem_genome.py` dynamically relative to the
workspace root (or `ECOSYSTEM_GENOME_PATH` env var) without hardcoding drive
letters or violating §7 write boundaries.

When deployed standalone (e.g., Render Web Service where parent monorepo
`../scripts/ecosystem_genome.py` is absent), falls back cleanly to an in-repo
stdlib-only SGC-11 implementation with exact parity across all 14 exported
symbols.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

import hashlib
import importlib.util
import json
import os
import re
import sys
import types
import urllib.parse
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parent.parent
_GENOME_PATH = _REPO_ROOT.parent / "scripts" / "ecosystem_genome.py"


# ---------------------------------------------------------------------------
# In-repo standalone SGC-11 fallback (exact parity with ecosystem_genome.py)
# ---------------------------------------------------------------------------

class _StandaloneVerificationTier:
    """Explicit epistemic ceiling separating machine plumbing from human judgment (GD-v11-5 & Spine v2 D-I5)."""

    QUARANTINED_FALSE_JOIN = "quarantined_false_join"
    SCHEMA_VALID = "schema_valid"
    SUBSLOT_CONGRUENT = "subslot_congruent"
    JOIN_VERIFIED = "join_verified"
    HUMAN_VERIFIED = "human_verified"
    ALL = frozenset(
        {
            QUARANTINED_FALSE_JOIN,
            SCHEMA_VALID,
            SUBSLOT_CONGRUENT,
            JOIN_VERIFIED,
            HUMAN_VERIFIED,
        }
    )


_STANDALONE_TAINTED_PROCESS_EPOCH_MARKERS: tuple[str, ...] = (
    "pre-sme03",
    "bookend-flash",
    "3epoch-flash",
    "gemini-3.8-flash",
    "gemini-3-8-flash",
    "gemini-4-flash",
    "flash-lite",
    "flash-medium",
    "flash-high",
    "queued_for_argon",
    "deepseek",
    "qwen",
    "openrouter",
    "gpt-oss",
    "claude",
    "anthropic",
    "openai",
)

_STANDALONE_CANONICAL_SERVICE_BOOKS: frozenset[str] = frozenset(
    {"men", "oct", "pen", "typ", "tri", "gmen", "irm", "lit", "hor", "trb", "psa", "aka", "syn", "lex"}
)
_STANDALONE_CURATED_EXTENSION_NAMESPACES: frozenset[str] = frozenset({"paralit", "pedag"})
_STANDALONE_ALL_VALID_DOT_BOOKS: frozenset[str] = (
    _STANDALONE_CANONICAL_SERVICE_BOOKS | _STANDALONE_CURATED_EXTENSION_NAMESPACES
)

_STANDALONE_SUPERSCRIPT_CYRILLIC_MAP: dict[str, str] = {
    "\u2de0": "б",
    "\u2de1": "в",
    "\u2de2": "г",
    "\u2de3": "д",
    "\u2de4": "ж",
    "\u2de5": "з",
    "\u2de6": "к",
    "\u2de7": "л",
    "\u2de8": "м",
    "\u2de9": "н",
    "\u2dea": "о",
    "\u2deb": "п",
    "\u2dec": "р",
    "\u2ded": "с",
    "\u2dee": "т",
    "\u2def": "х",
    "\u2df0": "ц",
    "\u2df1": "ч",
    "\u2df2": "ш",
    "\u2df3": "щ",
    "\u2df4": "ѳ",
    "\u2df5": "ст",
    "\u2df6": "а",
    "\u2df7": "е",
    "\u2df8": "д",
    "\u2df9": "у",
    "\u2dfa": "ѣ",
    "\u2dfb": "ю",
    "\u2dfc": "ꙗ",
    "\u2dfd": "ѥ",
    "\u2dfe": "ѧ",
    "\u2dff": "ѫ",
}

_STANDALONE_COMBINING_NON_LETTER_MARKS_RE = re.compile(r"[\u0300-\u036f\u0483-\u0489\ufe20-\ufe2f]")
_STANDALONE_SLAVONIC_ORTHO_CHAR_MAP = str.maketrans(
    {
        "ѣ": "е",
        "є": "е",
        "ѥ": "е",
        "і": "и",
        "ї": "и",
        "ѵ": "и",
        "ѡ": "о",
        "ѽ": "о",
        "ѧ": "я",
        "ꙗ": "я",
        "ѫ": "у",
        "ѳ": "ф",
        "ѕ": "з",
        "ґ": "г",
        "ʼ": "",
        "'": "",
        "’": "",
    }
)
_STANDALONE_NOMINA_SACRA_WORD_MAP: dict[str, str] = {
    "гдь": "господь",
    "гсдь": "господь",
    "гди": "господи",
    "гсди": "господи",
    "гда": "господа",
    "гсда": "господа",
    "гдеви": "господеви",
    "гсдеви": "господеви",
    "бгъ": "бог",
    "бже": "боже",
    "бга": "бога",
    "бгу": "богу",
    "бце": "богородице",
    "бца": "богородица",
    "бцы": "богородици",
    "бци": "богородици",
    "бцꙋ": "богородицу",
    "бцу": "богородицу",
    "исъ": "исус",
    "хсъ": "христос",
    "хта": "христа",
    "хту": "христу",
    "хте": "христе",
    "свт": "свят",
    "стг": "свят",
    "стыи": "святии",
    "стꙋю": "святую",
    "дше": "душе",
    "дха": "духа",
    "дху": "духу",
    "спсе": "спасе",
    "спса": "спаса",
    "црю": "царю",
    "цря": "царя",
    "члвколюбче": "человеколюбче",
}

_STANDALONE_HIERATIC_PRONOUN_TOKEN_RE = re.compile(
    r"\b(thou|thee|thy|thine|thyself|ye)\b", re.IGNORECASE
)
_STANDALONE_DOT_5SEG_RE = re.compile(
    r"^([a-z0-9_]+)\.([a-z0-9_]+)\.([a-z0-9_]+)\.([a-z0-9_]+)\.([a-z0-9_]+)$"
)
_STANDALONE_SYNTHETIC_ENG_MONTH_LOCUS_RE = re.compile(
    r"^(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)\d{1,2}$"
)
_STANDALONE_SYNTHETIC_GARBAGE_SEG_RE = re.compile(
    r"(?:^general_office$|^general_section$|^seg_\d+_|^and_here_are_|_fol_\d+[rv]?$)"
)
_STANDALONE_ILLEGAL_OFFICE_SECTION_PAIRS: tuple[tuple[str, str], ...] = (
    ("liturgy", "canon_ode"),
    ("liturgy", "stichera_lord_i_call"),
    ("liturgy", "stichera_aposticha"),
    ("liturgy", "stichera_praises"),
    ("vespers", "canon_ode"),
)
_STANDALONE_DEFAULT_DRIVE_E_LIBRARY_ROOT = Path("E:/Google Drive/Liturgical Library")


def _standalone_is_process_epoch_tainted(epoch: str | None) -> bool:
    """Return True if `epoch` indicates a disqualified legacy or Flash-hybrid extraction pass."""
    if not epoch or not str(epoch).strip():
        return True
    low = str(epoch).strip().lower()
    return any(marker in low for marker in _STANDALONE_TAINTED_PROCESS_EPOCH_MARKERS)


def _standalone_is_valid_v11_dot(
    dot: str, backbone_dots: set[str] | frozenset[str] | None = None
) -> tuple[bool, str]:
    """Validate a 5-segment dot coordinate against SGC-11 & 3-tier Backbone 00 rules."""
    if not dot or not isinstance(dot, str):
        return False, "EMPTY_DOT"
    m = _STANDALONE_DOT_5SEG_RE.match(dot)
    if not m:
        return False, "NOT_LOWERCASE_5SEG"
    book, locus, office, section, slot = m.groups()
    if book not in _STANDALONE_ALL_VALID_DOT_BOOKS:
        return False, f"UNKNOWN_BOOK:{book}"
    if book == "men" and _STANDALONE_SYNTHETIC_ENG_MONTH_LOCUS_RE.match(locus):
        return False, f"SYNTHETIC_MONTH_LOCUS:{locus}"
    if locus in ("hist_ext", "hist_extension"):
        return False, f"UNCURATED_HIST_EXT:{locus}"
    for seg in (locus, office, section, slot):
        if _STANDALONE_SYNTHETIC_GARBAGE_SEG_RE.search(seg):
            return False, f"SYNTHETIC_FALLBACK_SEGMENT:{seg}"
    for bad_off, bad_sec_pfx in _STANDALONE_ILLEGAL_OFFICE_SECTION_PAIRS:
        if office == bad_off and section.startswith(bad_sec_pfx):
            return False, f"LITURGICAL_OXYMORON:{office}.{section}"
    if backbone_dots is not None and dot not in backbone_dots:
        return False, "FOREIGN_KEY_MISS_BACKBONE00"
    return True, "OK"


@dataclass(frozen=True)
class _StandaloneOrganismPacket:
    """Standard homologous handoff envelope across all 14 organs."""

    schema_version: str
    source_spoke: str
    process_epoch: str
    verification_tier: str
    sha256: str
    payload: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "source_spoke": self.source_spoke,
            "process_epoch": self.process_epoch,
            "verification_tier": self.verification_tier,
            "sha256": self.sha256,
            "payload": self.payload,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> _StandaloneOrganismPacket:
        return cls(
            schema_version=str(raw.get("schema_version") or ""),
            source_spoke=str(raw.get("source_spoke") or ""),
            process_epoch=str(raw.get("process_epoch") or ""),
            verification_tier=str(
                raw.get("verification_tier") or _StandaloneVerificationTier.SCHEMA_VALID
            ),
            sha256=str(raw.get("sha256") or ""),
            payload=dict(raw.get("payload") or {}),
        )


def _standalone_verify_packet_untainted(
    packet: dict[str, Any] | _StandaloneOrganismPacket,
    *,
    backbone_dots: set[str] | frozenset[str] | None = None,
    allow_human_verified_only: bool = False,
) -> tuple[bool, str]:
    """Cell-membrane ingress validator rejecting tainted process epochs or invalid foreign keys."""
    obj = packet.to_dict() if isinstance(packet, _StandaloneOrganismPacket) else dict(packet)
    epoch = str(obj.get("process_epoch") or obj.get("epoch") or "")
    if _standalone_is_process_epoch_tainted(epoch):
        return False, f"CELL_MEMBRANE_QUARANTINE: tainted or missing process_epoch='{epoch}'"
    v_tier = str(obj.get("verification_tier") or _StandaloneVerificationTier.SCHEMA_VALID)
    if v_tier not in _StandaloneVerificationTier.ALL:
        return False, f"CELL_MEMBRANE_QUARANTINE: invalid verification_tier='{v_tier}'"
    if allow_human_verified_only and v_tier != _StandaloneVerificationTier.HUMAN_VERIFIED:
        return False, f"CELL_MEMBRANE_QUARANTINE: requires human_verified, got '{v_tier}'"

    dots_raw = obj.get("dot") or (obj.get("payload") or {}).get("dot") or []
    if isinstance(dots_raw, str):
        dots_raw = [dots_raw]
    if isinstance(dots_raw, (list, tuple)) and dots_raw:
        books_seen = {str(d).split(".", 1)[0] for d in dots_raw if "." in str(d)}
        if len(books_seen) > 1:
            return False, f"CELL_MEMBRANE_QUARANTINE: multi-book spray detected {sorted(books_seen)}"
        for d_item in dots_raw:
            ok_d, reason_d = _standalone_is_valid_v11_dot(str(d_item), backbone_dots=backbone_dots)
            if not ok_d:
                return False, f"CELL_MEMBRANE_QUARANTINE: dot '{d_item}' failed ({reason_d})"
    return True, "UNTATINTED_OK"


def _standalone_load_json_bom_safe(path: str | Path) -> Any:
    """Decode JSON safely across both standard UTF-8 and legacy UTF-8-SIG (BOM) files."""
    p = Path(path)
    return json.loads(p.read_bytes().decode("utf-8-sig"))


def _standalone_compute_bytes_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _standalone_normalize_slavonic_stem(
    text: str, *, strip_editorial_brackets: bool = False
) -> str:
    """Canonical organism-wide Slavonic/Ukrainian text stemmer (SGC-11)."""
    if not text or not isinstance(text, str):
        return ""
    s = text
    if strip_editorial_brackets:
        s = re.sub(r"\[[^\]]*\]", " ", s)
    else:
        s = s.replace("[", "").replace("]", "")

    if any("\u2de0" <= ch <= "\u2dff" for ch in s):
        s = "".join(_STANDALONE_SUPERSCRIPT_CYRILLIC_MAP.get(ch, ch) for ch in s)

    s = _STANDALONE_COMBINING_NON_LETTER_MARKS_RE.sub("", s).lower()

    s = (
        s.replace("ѿ", "от")
        .replace("ѯ", "кс")
        .replace("ѱ", "пс")
        .replace("оу", "у")
        .replace("ꙋ", "у")
        .replace("Ꙗ", "я")
        .replace("ꙗ", "я")
    )
    s = s.translate(_STANDALONE_SLAVONIC_ORTHO_CHAR_MAP)

    raw_words = re.findall(r"[а-яіїєґa-z0-9]+", s)
    norm_words: list[str] = []
    for w in raw_words:
        mapped = _STANDALONE_NOMINA_SACRA_WORD_MAP.get(w)
        if mapped is not None:
            norm_words.append(mapped)
            continue
        w_trimmed = w.rstrip("ъ")
        mapped_trimmed = _STANDALONE_NOMINA_SACRA_WORD_MAP.get(w_trimmed)
        norm_words.append(mapped_trimmed if mapped_trimmed is not None else (w_trimmed or w))
    return " ".join(norm_words)


def _standalone_extract_hieratic_pronouns(text: str) -> list[str]:
    """Case-insensitive extractor for English hieratic pronouns (`Thou/Thee/Thy/Thine/Thyself/Ye`)."""
    if not text or not isinstance(text, str):
        return []
    return [m.group(1).lower() for m in _STANDALONE_HIERATIC_PRONOUN_TOKEN_RE.finditer(text)]


def _standalone_resolve_portable_media_uri(
    raw_path: str,
    *,
    base_dir: Path | None = None,
    library_root: Path | None = None,
) -> tuple[str | None, bool]:
    """Resolve portable `$LITURGICAL_LIBRARY_ROOT` or relative scan path to `(file_uri, exists_on_disk)`."""
    if not raw_path or not str(raw_path).strip():
        return None, False
    cleaned = str(raw_path).strip().replace("\\", "/")
    eff_lib = library_root or Path(
        os.environ.get("LITURGICAL_LIBRARY_ROOT") or _STANDALONE_DEFAULT_DRIVE_E_LIBRARY_ROOT
    )
    for token in ("$LITURGICAL_LIBRARY_ROOT/", "LITURGICAL_LIBRARY_ROOT/"):
        if cleaned.startswith(token):
            cleaned = (eff_lib / cleaned[len(token) :]).as_posix()
            break
    cand = Path(cleaned)
    if not cand.is_absolute() and base_dir is not None:
        cand = base_dir / cand
    exists = False
    try:
        exists = cand.is_file()
    except OSError:
        exists = False
    posix_str = cand.as_posix()
    if re.match(r"^[A-Za-z]:/", posix_str):
        drive = posix_str[:2]
        encoded_rest = urllib.parse.quote(posix_str[2:], safe="/")
        uri = f"file:///{drive}{encoded_rest}"
    else:
        encoded = urllib.parse.quote(posix_str, safe="/")
        uri = f"file://{encoded}" if encoded.startswith("/") else f"file:///{encoded}"
    return uri, exists


def _load_standalone_fallback() -> types.SimpleNamespace:
    """Return an in-repo standalone SGC-11 namespace exporting all 14 genome symbols."""
    return types.SimpleNamespace(
        ALL_VALID_DOT_BOOKS=_STANDALONE_ALL_VALID_DOT_BOOKS,
        CANONICAL_SERVICE_BOOKS=_STANDALONE_CANONICAL_SERVICE_BOOKS,
        CURATED_EXTENSION_NAMESPACES=_STANDALONE_CURATED_EXTENSION_NAMESPACES,
        OrganismPacket=_StandaloneOrganismPacket,
        TAINTED_PROCESS_EPOCH_MARKERS=_STANDALONE_TAINTED_PROCESS_EPOCH_MARKERS,
        VerificationTier=_StandaloneVerificationTier,
        compute_bytes_sha256=_standalone_compute_bytes_sha256,
        extract_hieratic_pronouns=_standalone_extract_hieratic_pronouns,
        is_process_epoch_tainted=_standalone_is_process_epoch_tainted,
        is_valid_v11_dot=_standalone_is_valid_v11_dot,
        load_json_bom_safe=_standalone_load_json_bom_safe,
        normalize_slavonic_stem=_standalone_normalize_slavonic_stem,
        resolve_portable_media_uri=_standalone_resolve_portable_media_uri,
        verify_packet_untainted=_standalone_verify_packet_untainted,
    )


def _resolve_genome_path() -> Path | None:
    """Resolve `ecosystem_genome.py` via `ECOSYSTEM_GENOME_PATH` or parent monorepo layout."""
    env_override = os.environ.get("ECOSYSTEM_GENOME_PATH", "").strip()
    if env_override:
        env_path = Path(env_override)
        if env_path.is_file():
            return env_path
    if _GENOME_PATH.is_file():
        return _GENOME_PATH
    return None


def _load_genome_module(genome_path: Path | None = None):
    resolved = genome_path if genome_path is not None else _resolve_genome_path()
    if resolved is None or not resolved.is_file():
        return _load_standalone_fallback(), "standalone_fallback"
    mod_name = "_projects_ecosystem_genome"
    cached = sys.modules.get(mod_name)
    if cached is not None:
        cached_file = getattr(cached, "__file__", None)
        try:
            if cached_file and Path(cached_file).resolve() == resolved.resolve():
                return cached, "monorepo"
        except OSError as exc:
            logger.debug("Cached genome path resolution probe skipped for %r: %s", cached_file, exc)
    spec = importlib.util.spec_from_file_location(mod_name, str(resolved))
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load spec for {resolved}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod, "monorepo"


_genome, _GENOME_SOURCE = _load_genome_module()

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
