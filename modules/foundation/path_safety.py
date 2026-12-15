# -*- coding: utf-8 -*-
"""Shared local-path guards and re-entrant cross-process file locks.

Reject symbolic links and Windows reparse points anywhere in a store path.
The lock itself lives in a per-user temporary lock directory and uses the
operating system's advisory file-lock primitive (Windows msvcrt / POSIX flock),
in addition to a process-local RLock for thread ordering and re-entrancy.

This protects cooperating VEIO processes. It is not a security boundary against
a hostile same-user process that can race path replacement between checks and
filesystem syscalls.
"""
from __future__ import annotations

import errno
import hashlib
import os
import stat
import tempfile
import threading
import time
from pathlib import Path

_REPARSE_POINT_ATTRIBUTE = 0x0400
_LOCKS: dict[str, "SharedPathLock"] = {}
_LOCKS_GUARD = threading.Lock()
_LOCK_TIMEOUT_SECONDS = 30.0
_LOCK_RETRY_SECONDS = 0.05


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


class SharedPathLock:
    """Re-entrant thread lock combined with one OS-level lock per normalized path."""

    def __init__(self, key: str) -> None:
        self.key = key
        self._thread_lock = threading.RLock()
        self._local = threading.local()
        digest = hashlib.sha256(key.encode("utf-8", errors="strict")).hexdigest()
        user_suffix = str(getattr(os, "getuid", lambda: os.environ.get("USERNAME", "default"))())
        self._lock_dir = Path(tempfile.gettempdir()) / f"veio-path-locks-{user_suffix}"
        self._lock_file = self._lock_dir / f"{digest}.lck"

    def _open_lock_file(self) -> int:
        self._lock_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        if has_reparse_component(self._lock_dir):
            raise OSError("Refusing redirected VEIO lock directory.")
        directory_info = self._lock_dir.stat()
        if not stat.S_ISDIR(directory_info.st_mode):
            raise OSError("VEIO path lock container is not a directory.")
        if hasattr(os, "getuid"):
            if directory_info.st_uid != os.getuid():
                raise OSError("VEIO path lock directory is not owned by this user.")
            if stat.S_IMODE(directory_info.st_mode) & 0o077:
                os.chmod(self._lock_dir, 0o700)
                directory_info = self._lock_dir.stat()
                if stat.S_IMODE(directory_info.st_mode) & 0o077:
                    raise OSError("VEIO path lock directory permissions are too broad.")
        if has_reparse_component(self._lock_file):
            raise OSError("Refusing redirected VEIO lock file.")

        flags = os.O_RDWR | os.O_CREAT
        flags |= getattr(os, "O_BINARY", 0)
        flags |= getattr(os, "O_CLOEXEC", 0)
        flags |= getattr(os, "O_NOFOLLOW", 0)
        fd = os.open(self._lock_file, flags, 0o600)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode):
                raise OSError("VEIO path lock must be a regular file.")
            if has_reparse_component(self._lock_file):
                raise OSError("Refusing redirected VEIO lock file.")
            # msvcrt.locking locks a byte range; make byte zero exist before
            # taking the OS lock. Concurrent initializers may both write NUL
            # to byte zero, which is harmless.
            if info.st_size == 0:
                os.lseek(fd, 0, os.SEEK_SET)
                os.write(fd, b"\0")
                os.fsync(fd)
            return fd
        except Exception:
            os.close(fd)
            raise

    @staticmethod
    def _acquire_os_lock(fd: int) -> None:
        deadline = time.monotonic() + _LOCK_TIMEOUT_SECONDS
        os.lseek(fd, 0, os.SEEK_SET)
        if os.name == "nt":
            import msvcrt

            while True:
                try:
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                    return
                except OSError as exc:
                    retryable = (
                        exc.errno in {errno.EACCES, errno.EAGAIN, errno.EDEADLK}
                        or getattr(exc, "winerror", None) in {33, 36}
                    )
                    if not retryable:
                        raise
                    if time.monotonic() >= deadline:
                        raise TimeoutError("Timed out waiting for VEIO path lock.") from exc
                    time.sleep(_LOCK_RETRY_SECONDS)
        elif os.name == "posix":
            import fcntl

            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    return
                except BlockingIOError as exc:
                    if time.monotonic() >= deadline:
                        raise TimeoutError("Timed out waiting for VEIO path lock.") from exc
                    time.sleep(_LOCK_RETRY_SECONDS)
        else:
            raise OSError(f"Unsupported operating system for path locking: {os.name!r}")

    @staticmethod
    def _release_os_lock(fd: int) -> None:
        os.lseek(fd, 0, os.SEEK_SET)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        elif os.name == "posix":
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_UN)

    def __enter__(self) -> "SharedPathLock":
        self._thread_lock.acquire()
        depth = getattr(self._local, "depth", 0)
        try:
            if depth == 0:
                fd = self._open_lock_file()
                try:
                    self._acquire_os_lock(fd)
                except Exception:
                    os.close(fd)
                    raise
                self._local.fd = fd
            self._local.depth = depth + 1
            return self
        except Exception:
            self._thread_lock.release()
            raise

    def __exit__(self, exc_type, exc, tb) -> bool:
        depth = getattr(self._local, "depth", 0)
        if depth <= 0:
            self._thread_lock.release()
            raise RuntimeError("VEIO path lock released without acquisition")
        depth -= 1
        release_error = None
        try:
            if depth == 0:
                fd = self._local.fd
                try:
                    self._release_os_lock(fd)
                except Exception as error:
                    release_error = error
                finally:
                    try:
                        os.close(fd)
                    except OSError:
                        pass
                    del self._local.fd
                del self._local.depth
            else:
                self._local.depth = depth
        finally:
            self._thread_lock.release()
        if release_error is not None and exc_type is None:
            raise OSError("Failed to release VEIO path lock.") from release_error
        return False


def path_lock(path: str | Path) -> SharedPathLock:
    """Return a re-entrant thread + cross-process lock shared for one file path."""
    key = os.path.normcase(os.path.abspath(os.fspath(path)))
    with _LOCKS_GUARD:
        lock = _LOCKS.get(key)
        if lock is None:
            lock = SharedPathLock(key)
            _LOCKS[key] = lock
        return lock


def ensure_safe_sqlite_path(path: str | Path) -> Path:
    """Reject redirected SQLite database files and their journal sidecars."""
    target = Path(path).expanduser()
    for candidate in (
        target,
        Path(f"{target}-wal"),
        Path(f"{target}-shm"),
        Path(f"{target}-journal"),
    ):
        if has_reparse_component(candidate):
            raise OSError("Refusing redirected SQLite storage path.")
    return target


__all__ = [
    "has_reparse_component", "is_reparse_point", "path_lock", "SharedPathLock",
    "ensure_safe_sqlite_path",
]
