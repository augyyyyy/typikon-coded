"""
Ruthenian Engine - ImmutableCorpusStore (DO-11 / Locked Decision G3).

Provides hybrid-depth immutability and process-singleton sharing of corpus and
calendar data across multi-config cached RuthenianEngine instances:
- STANDALONE_GIT_TRACKED corpus/calendar/logic dicts are recursively deep-frozen
  via ``freeze_nested()`` (dict -> MappingProxyType, list -> tuple, set -> frozenset)
  and shared by identity across engines with the same base_dir/regime/version.
- Opt-in ``atomic_corpus_db`` / ``atomic_corpus_aliases`` (83k+ entries when
  ``load_atomic_corpus=True``) are frozen at top-level ``MappingProxyType`` via
  ``freeze_top_level()`` to prevent post-__init__ top-level mutation without
  incurring multi-second deep-freeze startup latency.
"""

from __future__ import annotations

from collections.abc import Mapping
import copy
import threading
from types import MappingProxyType
from typing import Any, Callable


def _deepcopy_mappingproxy(obj: MappingProxyType, memo: dict[int, Any]) -> dict[Any, Any]:
    """Allow stdlib copy.deepcopy() on MappingProxyType by returning a fresh plain dict copy."""
    result: dict[Any, Any] = {}
    memo[id(obj)] = result
    for k, v in obj.items():
        dk = copy.deepcopy(k, memo)
        dv = copy.deepcopy(v, memo)
        if isinstance(dv, tuple):
            dv = list(dv)
        result[dk] = dv
    return result


copy._deepcopy_dispatch[MappingProxyType] = _deepcopy_mappingproxy


EMPTY_MAPPING: MappingProxyType = MappingProxyType({})


def freeze_nested(obj: Any) -> Any:
    """Recursively freeze mutable Python containers into read-only equivalents."""
    if isinstance(obj, MappingProxyType):
        return obj
    if isinstance(obj, dict):
        if not obj:
            return EMPTY_MAPPING
        return MappingProxyType({k: freeze_nested(v) for k, v in obj.items()})
    if isinstance(obj, list):
        return tuple(freeze_nested(item) for item in obj)
    if isinstance(obj, tuple):
        return tuple(freeze_nested(item) for item in obj)
    if isinstance(obj, set):
        return frozenset(freeze_nested(item) for item in obj)
    return obj


def freeze_top_level(obj: Any) -> Any:
    """Wrap a mapping in a top-level MappingProxyType without recursing into values."""
    if isinstance(obj, MappingProxyType):
        return obj
    if isinstance(obj, Mapping):
        if not obj:
            return EMPTY_MAPPING
        return MappingProxyType(dict(obj))
    return obj


def thaw_to_plain(obj: Any) -> Any:
    """Convert frozen MappingProxyType / tuple / frozenset structures back to plain JSON-safe containers."""
    if isinstance(obj, MappingProxyType):
        return {k: thaw_to_plain(v) for k, v in obj.items()}
    if isinstance(obj, dict):
        return {k: thaw_to_plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [thaw_to_plain(item) for item in obj]
    if isinstance(obj, (set, frozenset)):
        return [thaw_to_plain(item) for item in obj]
    return obj


class ImmutableCorpusStore:
    """
    Process-singleton cache storing frozen liturgical corpora and calendars so
    multi-config RuthenianEngine instances share read-only memory safely.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._standalone_bundles: dict[tuple[str, str], MappingProxyType] = {}
        self._calendar_fixed: dict[tuple[str, str], MappingProxyType] = {}
        self._menaion_logic: dict[tuple[str, str], MappingProxyType] = {}
        self._atomic_corpus: dict[tuple[str, float], tuple[MappingProxyType, MappingProxyType]] = {}

    def get_or_load_standalone_bundle(
        self,
        abs_base_dir: str,
        content_folder: str,
        loader: Callable[[], dict[str, Any]],
    ) -> MappingProxyType:
        """Return a shared, recursively deep-frozen standalone corpus & logic bundle."""
        key = (abs_base_dir, content_folder)
        with self._lock:
            cached = self._standalone_bundles.get(key)
            if cached is not None:
                return cached
            raw_bundle = loader()
            frozen_bundle = freeze_nested(raw_bundle)
            self._standalone_bundles[key] = frozen_bundle
            return frozen_bundle

    def get_or_load_calendar_fixed(
        self,
        abs_base_dir: str,
        calendar_regime: str,
        loader: Callable[[], dict[str, Any]],
    ) -> MappingProxyType:
        """Return a shared, recursively deep-frozen fixed calendar for a calendar_regime."""
        key = (abs_base_dir, calendar_regime)
        with self._lock:
            cached = self._calendar_fixed.get(key)
            if cached is not None:
                return cached
            frozen_cal = freeze_nested(loader() or {})
            self._calendar_fixed[key] = frozen_cal
            return frozen_cal

    def get_or_load_menaion_logic(
        self,
        abs_base_dir: str,
        version_id: str,
        loader: Callable[[], dict[str, Any]],
    ) -> MappingProxyType:
        """Return a shared, recursively deep-frozen menaion logic mapping for version_id."""
        key = (abs_base_dir, version_id)
        with self._lock:
            cached = self._menaion_logic.get(key)
            if cached is not None:
                return cached
            frozen_menaion = freeze_nested(loader() or {})
            self._menaion_logic[key] = frozen_menaion
            return frozen_menaion

    def get_or_load_atomic_corpus(
        self,
        corpus_path: str,
        mtime: float,
        loader: Callable[[], tuple[dict[str, Any], dict[str, Any]]],
    ) -> tuple[MappingProxyType, MappingProxyType]:
        """Return top-level MappingProxyType frozen (atomic_corpus_db, atomic_corpus_aliases)."""
        key = (corpus_path, mtime)
        with self._lock:
            cached = self._atomic_corpus.get(key)
            if cached is not None:
                return cached
            raw_db, raw_aliases = loader()
            frozen_pair = (freeze_top_level(raw_db), freeze_top_level(raw_aliases))
            self._atomic_corpus[key] = frozen_pair
            return frozen_pair

    def clear(self) -> None:
        """Clear cached frozen stores (intended for isolated unit tests)."""
        with self._lock:
            self._standalone_bundles.clear()
            self._calendar_fixed.clear()
            self._menaion_logic.clear()
            self._atomic_corpus.clear()

    def stats(self) -> dict[str, int]:
        """Return counts of cached frozen buckets."""
        with self._lock:
            return {
                "standalone_bundles": len(self._standalone_bundles),
                "calendar_fixed": len(self._calendar_fixed),
                "menaion_logic": len(self._menaion_logic),
                "atomic_corpus": len(self._atomic_corpus),
            }


_SINGLETON_LOCK = threading.Lock()
_SINGLETON_STORE: ImmutableCorpusStore | None = None


def get_corpus_store() -> ImmutableCorpusStore:
    """Return the process-singleton ImmutableCorpusStore instance."""
    global _SINGLETON_STORE
    if _SINGLETON_STORE is None:
        with _SINGLETON_LOCK:
            if _SINGLETON_STORE is None:
                _SINGLETON_STORE = ImmutableCorpusStore()
    return _SINGLETON_STORE
