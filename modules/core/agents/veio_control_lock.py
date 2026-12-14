# -*- coding: utf-8 -*-
"""Catalog feature: قفل التحكم الفيزيائي المشترك — Computer Control Lock.

قفل واحد لكل ما يتحكم في الماوس والكيبورد والتركيز والنوافذ: وكيلان لا
يتحكمان في الماوس في نفس الوقت، ولا يكتب أحدهما في نافذة بينما يحاول الآخر
تغيير التركيز. الحيازة قصيرة العمر لكل إجراء، بالمهلة الزمنية (TTL) لضمان
تحرير القفل عند تعطل الحائز، وبأولوية في طابور الانتظار، وإلغاء للمنتظرين.
الفشل fail-closed: من لا يحصل على القفل لا ينفذ الإجراء الفيزيائي.
"""
from __future__ import annotations

import itertools
import threading
import time
from typing import Any


class ControlLockBusy(RuntimeError):
    """القفل محجوز لآخر ولم يُحرَّر ضمن المهلة المطلوبة."""


class ControlSession:
    """مقبض حيازة القفل — التصريح بالتحرير أو التحقق من الصلاحية."""

    def __init__(self, token: int, owner: str, purpose: str) -> None:
        self.token = token
        self.owner = owner
        self.purpose = purpose
        self.released = False

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        state = "released" if self.released else "held"
        return f"<ControlSession {self.owner} {state}>"


_WAITER_SEQ = itertools.count(1)


class _Waiter:
    def __init__(self, owner: str, purpose: str, priority: int) -> None:
        self.owner = owner
        self.purpose = purpose
        self.priority = priority
        self.seq = next(_WAITER_SEQ)
        self.granted: ControlSession | None = None
        self.cancelled = False


class VeioControlLock:
    """قفل حيازة واحد بTTL وطابور أولوية وإلغاء — بلا أي إجراء فيزيائي داخله."""

    def __init__(self, ttl_seconds: float = 120.0) -> None:
        self.ttl_seconds = max(1.0, float(ttl_seconds))
        self._cond = threading.Condition()
        self._session: ControlSession | None = None
        self._last_activity = 0.0
        self._waiters: list[_Waiter] = []
        self._token_seq = itertools.count(1)

    # ---- internal
    def _expired_locked(self, now: float | None = None) -> bool:
        if self._session is None:
            return False
        moment = time.monotonic() if now is None else now
        return (moment - self._last_activity) > self.ttl_seconds

    def _reap_expired_locked(self) -> None:
        if self._session is not None and self._expired_locked():
            self._session.released = True
            self._session = None

    def _grant_locked(self, waiter: _Waiter) -> ControlSession:
        session = ControlSession(next(self._token_seq), waiter.owner, waiter.purpose)
        waiter.granted = session
        self._session = session
        self._last_activity = time.monotonic()
        return session

    # ---- public API
    def acquire(self, owner: str, purpose: str = "", timeout_s: float = 10.0,
                priority: int = 0) -> ControlSession:
        """احجز جلسة تحكم؛ يرفع ControlLockBusy إن لم تُمنح ضمن المهلة."""
        owner = str(owner or "").strip()[:64] or "unknown"
        purpose = str(purpose or "").strip()[:120]
        waiter = _Waiter(owner, purpose, int(priority))
        deadline = time.monotonic() + max(0.0, float(timeout_s))
        with self._cond:
            self._reap_expired_locked()
            if self._session is None:
                return self._grant_locked(waiter)
            self._waiters.append(waiter)
            try:
                while True:
                    if waiter.cancelled:
                        raise ControlLockBusy(f"أُلغي انتظار التحكم ({owner}).")
                    self._reap_expired_locked()
                    if self._session is None and not waiter.cancelled:
                        # أعلى أولوية، ثم الأقدم في الطابور.
                        self._waiters.sort(key=lambda w: (-w.priority, w.seq))
                        if self._waiters and self._waiters[0] is waiter:
                            self._waiters.remove(waiter)
                            return self._grant_locked(waiter)
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        self._waiters.remove(waiter)
                        holder = self._session.owner if self._session else "لا أحد"
                        raise ControlLockBusy(
                            f"التحكم محجوز لـ({holder}) ولم يُحرَّر خلال المهلة.")
                    self._cond.wait(timeout=min(remaining, 0.5))
            finally:
                if waiter in self._waiters:
                    self._waiters.remove(waiter)

    def heartbeat(self, session: ControlSession) -> bool:
        """جدّد حيازة القفل أثناء إجراء طويل — يمنع انتهاء TTL خلال العمل."""
        with self._cond:
            if self._session is session and not session.released:
                self._last_activity = time.monotonic()
                return True
            return False

    def release(self, session: ControlSession) -> bool:
        with self._cond:
            if self._session is not session or session.released:
                return False
            session.released = True
            self._session = None
            self._cond.notify_all()
            return True

    def cancel_wait(self, owner: str) -> int:
        """ألغِ انتظارات مالك معين — لإيقاف مهمة معلقة على القفل."""
        cancelled = 0
        with self._cond:
            for waiter in list(self._waiters):
                if waiter.owner == owner:
                    waiter.cancelled = True
                    cancelled += 1
            self._cond.notify_all()
        return cancelled

    def holder(self) -> dict[str, Any]:
        with self._cond:
            self._reap_expired_locked()
            if self._session is None:
                return {"held": False, "waiting": len(self._waiters)}
            return {
                "held": True,
                "owner": self._session.owner,
                "purpose": self._session.purpose,
                "age_seconds": round(time.monotonic() - self._last_activity, 3),
                "waiting": len(self._waiters),
            }


class control_session:
    """مدير سياق: حيازة قصيرة لكل إجراء فيزيائي — التحرير مضمون في كل المسارات."""

    def __init__(self, lock: VeioControlLock, owner: str, purpose: str = "",
                 timeout_s: float = 10.0, priority: int = 0) -> None:
        self.lock = lock
        self.owner, self.purpose = owner, purpose
        self.timeout_s, self.priority = timeout_s, priority
        self.session: ControlSession | None = None

    def __enter__(self) -> ControlSession:
        self.session = self.lock.acquire(self.owner, self.purpose,
                                         timeout_s=self.timeout_s,
                                         priority=self.priority)
        return self.session

    def __exit__(self, exc_type, exc, tb) -> None:
        if self.session is not None:
            self.lock.release(self.session)
            self.session = None


CONTROL_LOCK = VeioControlLock()

__all__ = ["VeioControlLock", "ControlLockBusy", "ControlSession",
           "control_session", "CONTROL_LOCK"]
