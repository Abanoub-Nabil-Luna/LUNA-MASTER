# -*- coding: utf-8 -*-
"""Atomic, integrity-checked persistence for connector policy profiles."""
from __future__ import annotations

import hashlib
import json
import os
import stat
import tempfile
import threading
from pathlib import Path
from typing import Any

from modules.foundation.path_safety import has_reparse_component, path_lock

from modules.integration.integration_policy_profiles import (
    ConnectionPolicyProfileManager,
    PolicyProfileError,
)

STORE_FORMAT = "veio.connection-policy-profiles"
STORE_VERSION = 1
MAX_STORE_BYTES = 2 * 1024 * 1024


class PolicyProfileStoreError(ValueError):
    """Invalid, unsafe, stale, or unreadable policy-profile store."""


class ConnectionPolicyProfileStore:
    """Persist a validated profile catalogue with atomic writes and CAS saves.

    The on-disk format is deliberately small and deterministic:
    {"format": ..., "version": 1, "catalog": manager.export_document()}.
    The catalogue's own digest is checked by ConnectionPolicyProfileManager.
    """

    def __init__(self, path: str | os.PathLike[str]) -> None:
        try:
            self.path = Path(path)
        except (TypeError, ValueError, OSError) as exc:
            raise PolicyProfileStoreError("profile store path is invalid") from exc
        if not str(self.path).strip():
            raise PolicyProfileStoreError("profile store path is empty")
        self._lock = threading.RLock()
        self._file_lock = path_lock(self.path)

    def _reject_reparse_point(self) -> None:
        if has_reparse_component(self.path):
            raise PolicyProfileStoreError(
                "profile store path contains a symbolic link or reparse point"
            )

    @staticmethod
    def _check_manager(manager: object) -> None:
        if not isinstance(manager, ConnectionPolicyProfileManager):
            raise PolicyProfileStoreError("ConnectionPolicyProfileManager is required")

    @staticmethod
    def _file_digest(raw: bytes) -> str:
        return hashlib.sha256(raw).hexdigest()

    def _read_catalog(self) -> tuple[dict[str, Any], bytes]:
        self._reject_reparse_point()
        try:
            info = self.path.stat()
        except FileNotFoundError:
            raise PolicyProfileStoreError("profile store does not exist") from None
        except OSError as exc:
            raise PolicyProfileStoreError("profile store cannot be inspected") from exc
        if not stat.S_ISREG(info.st_mode):
            raise PolicyProfileStoreError("profile store is not a regular file")
        if info.st_size > MAX_STORE_BYTES:
            raise PolicyProfileStoreError("profile store size exceeds the supported limit")
        try:
            raw = self.path.read_bytes()
        except OSError as exc:
            raise PolicyProfileStoreError("profile store cannot be read") from exc
        if len(raw) > MAX_STORE_BYTES:
            raise PolicyProfileStoreError("profile store size exceeds the supported limit")
        try:
            document = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
            raise PolicyProfileStoreError("profile store is corrupt or unreadable") from None
        if type(document) is not dict or set(document) != {"format", "version", "catalog"}:
            raise PolicyProfileStoreError("profile store schema or document shape is invalid")
        if document["format"] != STORE_FORMAT or type(document["version"]) is not int or document["version"] != STORE_VERSION:
            raise PolicyProfileStoreError("profile store schema is unsupported")
        catalog = document["catalog"]
        if type(catalog) is not dict:
            raise PolicyProfileStoreError("profile validation failed: catalogue is not an object")
        # Validate in an isolated manager before returning or mutating the caller.
        validator = ConnectionPolicyProfileManager()
        try:
            validator.import_document(catalog)
        except (PolicyProfileError, TypeError, ValueError, KeyError, RecursionError) as exc:
            raise PolicyProfileStoreError(f"profile validation failed: {exc}") from None
        return catalog, raw

    def _atomic_write(self, manager: ConnectionPolicyProfileManager) -> str:
        document = {
            "format": STORE_FORMAT,
            "version": STORE_VERSION,
            "catalog": manager.export_document(),
        }
        try:
            raw = (json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
        except (TypeError, ValueError, RecursionError) as exc:
            raise PolicyProfileStoreError("profile catalogue cannot be serialized") from exc
        if len(raw) > MAX_STORE_BYTES:
            raise PolicyProfileStoreError("profile store size exceeds the supported limit")
        self._reject_reparse_point()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._reject_reparse_point()
        fd = -1
        temp_name: str | None = None
        try:
            fd, temp_name = tempfile.mkstemp(
                prefix=f".{self.path.name}.",
                suffix=".tmp",
                dir=str(self.path.parent),
            )
            with os.fdopen(fd, "wb") as handle:
                fd = -1
                handle.write(raw)
                handle.flush()
                os.fsync(handle.fileno())
            self._reject_reparse_point()
            os.replace(temp_name, self.path)
            temp_name = None
        except OSError as exc:
            raise PolicyProfileStoreError("profile store could not be written atomically") from exc
        finally:
            if fd >= 0:
                os.close(fd)
            if temp_name is not None:
                try:
                    os.unlink(temp_name)
                except OSError:
                    pass
        return self._file_digest(raw)

    def digest(self) -> str | None:
        """Return the SHA-256 of the exact stored bytes, or None when absent."""
        with self._lock, self._file_lock:
            self._reject_reparse_point()
            try:
                raw = self.path.read_bytes()
            except FileNotFoundError:
                return None
            except OSError as exc:
                raise PolicyProfileStoreError("profile store cannot be read") from exc
            if len(raw) > MAX_STORE_BYTES:
                raise PolicyProfileStoreError("profile store size exceeds the supported limit")
            return self._file_digest(raw)

    def load_or_create(self, manager: ConnectionPolicyProfileManager) -> str:
        """Load a valid catalogue, or seed a missing store from safe built-ins."""
        self._check_manager(manager)
        with self._lock, self._file_lock:
            self._reject_reparse_point()
            if self.path.exists():
                catalog, raw = self._read_catalog()
                try:
                    manager.import_document(catalog)
                except (PolicyProfileError, TypeError, ValueError, KeyError, RecursionError) as exc:
                    raise PolicyProfileStoreError(f"profile validation failed: {exc}") from None
                return self._file_digest(raw)
            return self._atomic_write(manager)

    def load_into(self, manager: ConnectionPolicyProfileManager) -> str:
        """Load and validate the catalogue before changing the supplied manager."""
        self._check_manager(manager)
        with self._lock, self._file_lock:
            catalog, raw = self._read_catalog()
            try:
                manager.import_document(catalog)
            except (PolicyProfileError, TypeError, ValueError, KeyError, RecursionError) as exc:
                raise PolicyProfileStoreError(f"profile validation failed: {exc}") from None
            return self._file_digest(raw)

    def save(
        self,
        manager: ConnectionPolicyProfileManager,
        *,
        expected_digest: str | None = None,
    ) -> str:
        """Atomically save; an expected digest makes the write compare-and-swap."""
        self._check_manager(manager)
        with self._lock, self._file_lock:
            self._reject_reparse_point()
            if expected_digest is not None and self.digest() != expected_digest:
                raise PolicyProfileStoreError("profile store changed since it was loaded")
            return self._atomic_write(manager)

    def verify(self) -> dict[str, Any]:
        """Return integrity diagnostics without overwriting invalid or missing data."""
        with self._lock, self._file_lock:
            exists = self.path.exists() or self.path.is_symlink()
            try:
                catalog, raw = self._read_catalog()
            except PolicyProfileStoreError as exc:
                return {"valid": False, "exists": exists, "reason": str(exc)}
            return {
                "valid": True,
                "exists": True,
                "digest": self._file_digest(raw),
                "profile_count": len(catalog["profiles"]),
                "active_profile_id": catalog["active_profile_id"],
            }

__all__ = [
    "ConnectionPolicyProfileStore",
    "MAX_STORE_BYTES",
    "PolicyProfileStoreError",
    "STORE_FORMAT",
    "STORE_VERSION",
]
