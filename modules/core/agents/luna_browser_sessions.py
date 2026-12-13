"""Session-owned browser lifecycle management for VEIO.

Each chat session gets a dedicated, hashed Chromium profile and browser agent.
Agents are created lazily, isolated from other chat sessions, and closed when
their owning chat is deleted or the application shuts down.
"""
from __future__ import annotations

import hashlib
import re
import shutil
import threading
from pathlib import Path
from typing import Any, Callable

import luna_gate
from modules.foundation.permissions import PermissionDenied


_OWNER_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")


class BrowserSessionError(ValueError):
    """A browser session owner or profile location is invalid or unsafe."""


class BrowserSessionRegistry:
    """Own one lazy browser agent and isolated profile per chat session."""

    def __init__(
        self,
        profile_root: str | Path,
        agent_factory: Callable[[Path], Any],
    ) -> None:
        if not callable(agent_factory):
            raise ValueError("A browser agent factory is required.")
        self.profile_root = Path(profile_root).expanduser().absolute()
        self._agent_factory = agent_factory
        self._lock = threading.RLock()
        self._agents: dict[str, Any] = {}

    @staticmethod
    def validate_owner(owner_session_id: Any) -> str:
        owner = str(owner_session_id or "")
        if not _OWNER_RE.fullmatch(owner) or owner in {".", ".."}:
            raise BrowserSessionError("معرّف جلسة المتصفح غير صالح.")
        return owner

    def _resolved_root(self) -> Path:
        root = self.profile_root
        if root.is_symlink():
            raise BrowserSessionError("مجلد ملفات المتصفح لا يمكن أن يكون رابطًا رمزيًا.")
        try:
            root.mkdir(parents=True, exist_ok=True)
            resolved = root.resolve(strict=True)
        except (OSError, RuntimeError):
            raise BrowserSessionError("تعذر تجهيز مجلد ملفات المتصفح بأمان.") from None
        if not resolved.is_dir():
            raise BrowserSessionError("مسار ملفات المتصفح ليس مجلدًا.")
        return resolved

    def _profile_path(self, owner: str) -> Path:
        root = self._resolved_root()
        # Do not expose internal chat/session identifiers in filesystem paths.
        name = hashlib.sha256(owner.encode("utf-8")).hexdigest()
        profile = root / name
        if profile.is_symlink():
            raise BrowserSessionError("ملف جلسة المتصفح يشير إلى مسار غير آمن.")
        try:
            profile.mkdir(exist_ok=True)
            resolved = profile.resolve(strict=True)
        except (OSError, RuntimeError):
            raise BrowserSessionError("تعذر تجهيز ملف جلسة المتصفح.") from None
        if resolved.parent != root or not resolved.is_dir():
            raise BrowserSessionError("ملف جلسة المتصفح خارج مجلد VEIO المخصص.")
        return resolved

    def get(self, owner_session_id: Any) -> Any:
        """Return the owner's stable browser agent, creating it on first use."""
        owner = self.validate_owner(owner_session_id)
        with self._lock:
            current = self._agents.get(owner)
            if current is not None:
                return current
            profile = self._profile_path(owner)
            try:
                agent = self._agent_factory(profile)
            except Exception:
                # Remove only the empty profile created for this failed initialization.
                try:
                    if profile.is_dir() and not any(profile.iterdir()):
                        profile.rmdir()
                except OSError:
                    pass
                raise
            self._agents[owner] = agent
            return agent

    def close_owner(self, owner_session_id: Any, *, remove_profile: bool = True) -> bool:
        """Close one chat's browser; remove its profile only when the chat is deleted."""
        owner = self.validate_owner(owner_session_id)
        with self._lock:
            agent = self._agents.pop(owner, None)
            if agent is None:
                return False
            profile = getattr(agent, "profile_dir", None)
        try:
            close = getattr(agent, "close", None)
            if callable(close):
                close()
        except Exception:
            # Keep a failed-to-close agent registered so shutdown can retry.
            with self._lock:
                self._agents.setdefault(owner, agent)
            raise

        # LUNABrowserAgent uses a bounded join. Never remove a profile while its
        # Playwright worker is still alive; a stale private profile is safer.
        thread = getattr(agent, "_thread", None)
        if remove_profile and profile is not None and (thread is None or not thread.is_alive()):
            self._remove_profile(profile)
        return True

    def close_all(self) -> int:
        """Best-effort shutdown of every session browser; safe for app quit hooks."""
        with self._lock:
            owners = list(self._agents)
        closed = 0
        for owner in owners:
            try:
                closed += int(self.close_owner(owner, remove_profile=False))
            except Exception:
                # Keep going; one browser must not prevent other resources closing.
                continue
        return closed

    def owners(self) -> tuple[str, ...]:
        """Return registered owner IDs for diagnostics without exposing profiles."""
        with self._lock:
            return tuple(self._agents)

    def _remove_profile(self, profile: str | Path) -> None:
        try:
            root = self._resolved_root()
            candidate = Path(profile).expanduser()
            if candidate.is_symlink():
                return
            resolved = candidate.resolve(strict=True)
            if resolved.parent != root or resolved == root:
                return
            luna_gate.require(
                "fs_write",
                f"حذف ملف تعريف المتصفح الخاص بجلسة: {resolved.name}",
                origin="user",
            )
            shutil.rmtree(resolved)
        except (OSError, RuntimeError, BrowserSessionError, PermissionDenied):
            # A stale profile is safer than deleting outside the managed root.
            return


__all__ = ["BrowserSessionError", "BrowserSessionRegistry"]
