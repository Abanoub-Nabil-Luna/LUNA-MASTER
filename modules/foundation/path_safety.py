# -*- coding: utf-8 -*-
"""Shared local-path guards and per-file process locks for sensitive stores.

Reject symbolic links and Windows reparse points anywhere in a store path.
This is a defense-in-depth check; it does not claim to defeat a hostile
same-user process that can race path replacement between checks and syscalls.
"""
from __future__ import annotations

import os
import stat
import threading
from pathlib import Path

_REPARSE_POINT_ATTRIBUTE = 0x0400
_LOCKS: dict[str, threading.RLock] = {}
_LOCKS_GUARD = threading.Lock()


def is_reparse_point(path: str | Path) -> bool:
    """Return True for symlinks, junctions, or other Windows reparse points.

    Missing components are safe to create. Any other lstat failure is treated
    as unsafe so sensitive stores fail closed when path metadata is uncertain.
    """
    candidate = Path(path)
    try:
        info = candidate.lstat()
    except FileNotFoundError:
        return False
    except OSError:
        return True
    if stat.S_ISLNK(info.st_mode):
        return True
    return bool(getattr(info, "st_file_attributes", 0) & _REPARSE_POINT_ATTRIBUTE)


def has_reparse_component(path: str | Path) -> bool:
    """Check the target and every existing ancestor without resolving links."""
    raw = Path(path).expanduser()
    # Do not normalize away a path component before checking it: on Windows
    # a symlink/junction followed by ".." can redirect resolution elsewhere.
    if ".." in raw.parts:
        return True
    candidate = Path(os.path.abspath(os.fspath(raw)))
    return any(is_reparse_point(part) for part in (candidate, *candidate.parents))


def path_lock(path: str | Path) -> threading.RLock:
    """Return one re-entrant lock shared by all in-process users of a file path."""
    key = os.path.normcase(os.path.abspath(os.fspath(path)))
    with _LOCKS_GUARD:
        lock = _LOCKS.get(key)
        if lock is None:
            lock = threading.RLock()
            _LOCKS[key] = lock
        return lock


__all__ = ["has_reparse_component", "is_reparse_point", "path_lock"]
