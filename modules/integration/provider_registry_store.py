# -*- coding: utf-8 -*-
"""Atomic per-user persistence for VEIO's public provider manifest registry.

Provider manifests are public endpoint and capability metadata only. They may
not contain OAuth tokens, client secrets or account identifiers. Corrupt or
unsupported files fail closed and are never silently reset.
"""
from __future__ import annotations

import json
import os
import tempfile
import threading
from pathlib import Path
from typing import Callable

from modules.foundation.path_safety import has_reparse_component, path_lock
from modules.integration.provider_registry import (
    MAX_DOCUMENT_BYTES,
    ProviderRegistry,
    ProviderRegistryError,
)


MAX_STORE_BYTES = MAX_DOCUMENT_BYTES
STORE_FORMAT = "veio.provider-registry-store"


class ProviderRegistryStoreError(RuntimeError):
    """Safe failure while reading or committing provider manifests."""


class ProviderRegistryStore:
    """Serialize registry writes and protect the file from unsafe path traversal."""

    def __init__(
        self,
        path: str | Path,
        *,
        registry_factory: Callable[[], ProviderRegistry] | None = None,
    ):
        if path is None:
            raise ProviderRegistryStoreError("provider registry path is required")
        self.path = Path(path).expanduser()
        if self.path.name in ("", ".", ".."):
            raise ProviderRegistryStoreError("provider registry filename is invalid")
        self._lock = threading.RLock()
        self._file_lock = path_lock(self.path)
        self._factory = registry_factory
        if registry_factory is not None and not callable(registry_factory):
            raise ProviderRegistryStoreError("registry_factory must be callable")

    def _assert_safe(self) -> None:
        if has_reparse_component(self.path):
            raise ProviderRegistryStoreError(
                "provider registry path contains a symbolic link or reparse point"
            )

    @staticmethod
    def _encode(registry: ProviderRegistry) -> bytes:
        if not isinstance(registry, ProviderRegistry):
            raise ProviderRegistryStoreError("a ProviderRegistry is required")
        try:
            document = registry.export_document()
            payload = {
                "format": STORE_FORMAT,
                "registry": document,
            }
            encoded = json.dumps(
                payload,
                ensure_ascii=True,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            ).encode("utf-8")
        except (ProviderRegistryError, TypeError, ValueError, RecursionError):
            raise ProviderRegistryStoreError("provider registry cannot be serialized safely") from None
        if len(encoded) > MAX_STORE_BYTES:
            raise ProviderRegistryStoreError("provider registry exceeds the store size limit")
        return encoded

    @staticmethod
    def _decode(raw: bytes) -> ProviderRegistry:
        if type(raw) is not bytes or len(raw) > MAX_STORE_BYTES:
            raise ProviderRegistryStoreError("provider registry file exceeds its size limit")
        try:
            document = json.loads(raw.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError):
            raise ProviderRegistryStoreError("provider registry file is not valid UTF-8 JSON") from None
        if type(document) is not dict or set(document) != {"format", "registry"}:
            raise ProviderRegistryStoreError("provider registry file shape is invalid")
        if document.get("format") != STORE_FORMAT:
            raise ProviderRegistryStoreError("provider registry file format is unsupported")
        try:
            return ProviderRegistry.from_document(document["registry"])
        except ProviderRegistryError:
            raise ProviderRegistryStoreError("provider registry manifest validation failed") from None

    def _read_unlocked(self) -> ProviderRegistry | None:
        self._assert_safe()
        if not self.path.exists():
            return None
        try:
            if self.path.stat().st_size > MAX_STORE_BYTES:
                raise ProviderRegistryStoreError("provider registry file exceeds its size limit")
            raw = self.path.read_bytes()
        except ProviderRegistryStoreError:
            raise
        except OSError:
            raise ProviderRegistryStoreError("provider registry file could not be read safely") from None
        self._assert_safe()
        return self._decode(raw)

    def load(self) -> ProviderRegistry:
        """Load current state. Missing files return a fresh empty registry."""
        with self._lock:
            with self._file_lock:
                registry = self._read_unlocked()
                return registry if registry is not None else ProviderRegistry()

    def _write_unlocked(self, registry: ProviderRegistry) -> str:
        self._assert_safe()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._assert_safe()
        encoded = self._encode(registry)
        descriptor, temporary = tempfile.mkstemp(
            prefix=".veio-provider-registry-",
            suffix=".tmp",
            dir=str(self.path.parent),
        )
        try:
            with os.fdopen(descriptor, "wb") as handle:
                try:
                    os.fchmod(handle.fileno(), 0o600)
                except (AttributeError, OSError):
                    pass
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
            self._assert_safe()
            os.replace(temporary, self.path)
            try:
                directory_fd = os.open(self.path.parent, os.O_RDONLY)
                try:
                    os.fsync(directory_fd)
                finally:
                    os.close(directory_fd)
            except OSError:
                pass
        except Exception:
            try:
                os.unlink(temporary)
            except OSError:
                pass
            raise
        return registry.snapshot().digest

    def save(
        self,
        registry: ProviderRegistry,
        *,
        expected_digest: str | None = None,
    ) -> str:
        """Save with an optional compare-and-swap check against current state."""
        with self._lock:
            with self._file_lock:
                existing = self._read_unlocked()
                if expected_digest is not None:
                    actual = existing.snapshot().digest if existing is not None else ""
                    if actual != expected_digest:
                        raise ProviderRegistryStoreError(
                            "provider registry changed since it was read"
                        )
                try:
                    return self._write_unlocked(registry)
                except ProviderRegistryStoreError:
                    raise
                except Exception as exc:
                    raise ProviderRegistryStoreError(
                        f"provider registry could not be committed ({type(exc).__name__})"
                    ) from None

    def load_or_create(self, default_registry: ProviderRegistry | None = None) -> ProviderRegistry:
        """Load an existing file or atomically seed it once from a supplied registry."""
        if default_registry is not None and not isinstance(default_registry, ProviderRegistry):
            raise ProviderRegistryStoreError("default_registry must be a ProviderRegistry")
        with self._lock:
            with self._file_lock:
                current = self._read_unlocked()
                if current is not None:
                    return current
                candidate = default_registry
                if candidate is None and self._factory is not None:
                    candidate = self._factory()
                if candidate is None:
                    candidate = ProviderRegistry()
                if not isinstance(candidate, ProviderRegistry):
                    raise ProviderRegistryStoreError("registry factory returned an invalid value")
                try:
                    self._write_unlocked(candidate)
                except Exception as exc:
                    raise ProviderRegistryStoreError(
                        f"provider registry initialization failed ({type(exc).__name__})"
                    ) from None
                return ProviderRegistry.from_document(candidate.export_document())

    def update(
        self,
        mutator: Callable[[ProviderRegistry], object],
    ) -> tuple[ProviderRegistry, object]:
        """Apply a bounded registry mutation under the cross-process file lock."""
        if not callable(mutator):
            raise ProviderRegistryStoreError("registry mutator must be callable")
        with self._lock:
            with self._file_lock:
                current = self._read_unlocked()
                if current is None:
                    current = self._factory() if self._factory else ProviderRegistry()
                if not isinstance(current, ProviderRegistry):
                    raise ProviderRegistryStoreError("registry factory returned an invalid value")
                # Work on a detached document so a failed mutation cannot leak
                # partial in-memory changes through the caller's registry object.
                candidate = ProviderRegistry.from_document(current.export_document())
                try:
                    result = mutator(candidate)
                except Exception:
                    raise
                self._write_unlocked(candidate)
                return candidate, result


__all__ = [
    "ProviderRegistryStore",
    "ProviderRegistryStoreError",
    "STORE_FORMAT",
]
