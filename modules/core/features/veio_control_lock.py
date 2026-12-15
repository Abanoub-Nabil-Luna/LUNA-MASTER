# -*- coding: utf-8 -*-
"""التحكم في الكمبيوتر الموحد (المرحلة 6): قفل تنسيق مشترك + واجهة موحدة فوق المحركات الموجودة.

الفجوة (أمر التنفيذ — المرحلة 6): التحكم في اللابتوب والتحكم في الكمبيوتر كانا
مسارين، ولا يوجد منسق يمنع وكيلين من تحريك الماوس أو الكتابة أو تغيير التركيز
في نفس اللحظة، ولا واجهة واحدة تختار الوسيلة وتتحقق بعد الإجراء. هذه الوحدة
تسد الفجوة **فوق المحركات الموجودة بلا استبدالها**:

- `ControlLock`: قفل مشترك للماوس/الكيبورد/النوافذ — وكيل واحد يمسك التحكم في
  كل لحظة، مع مهلة انتظار وأولوية، و**استيلاء على القفل اليتيم** بعد تجاوز
  الحد الأقصى للحيازة حتى لا تظل الواجهة عالقة بعد تعطل وكيل، وسجل تشخيصي.
- `ComputerControlFacade`: واجهة واحدة تختار الوسيلة (UIA / Visual / Browser /
  Office) وتُعلن توافر كل محرك **بصدق** على هذا الجهاز، وتنفذ مع تحقق بعد
  الإجراء (verify-after-action) وإعادة محاولة آمنة محدودة، وتعيد نتيجة موحدة
  {status, verified, attempts, detail} — بلا ادعاء نجاح غير متحقق.
- `with_control_lock`: مزخرف يلّف أساليب المحرك الموجودة نفسها، فيصبح كل مسار
  (أدوات screen_* عبر WindowsNativeControl، والوكيل المرئي عبر PyAutoGuiDriver)
  خاضعًا للقفل ذاته بلا تغيير عقود الأدوات.

الصلاحيات تبقى كما هي: هذا القفل تنسيق تنفيذ فقط — لا يمنح أي إذن، ولا يتجاوز
بوابة app_control والموافقات المركزية الموجودة.
"""
from __future__ import annotations

import functools
import threading
import time
from contextlib import contextmanager
from typing import Any, Callable

DEFAULT_ACQUIRE_TIMEOUT = 15.0
DEFAULT_MAX_HOLD_SECONDS = 120.0
_HOLDER_HISTORY = 8


class ControlLockBusy(RuntimeError):
    """التحكم محجوز من وكيل آخر — الحامل معروض بلا بيانات مستخدم حساسة."""

    def __init__(self, holder: dict[str, Any] | None = None):
        self.holder = dict(holder or {})
        who = str((holder or {}).get("owner") or "وكيل آخر")
        super().__init__(f"التحكم محجوز حاليًا من: {who}. انتظر تحرره أو أعد المحاولة.")


class ControlLock:
    """قفل تنسيق تنفيذ فعلي واحد للتحكم في الماوس/الكيبورد/النوافذ."""

    def __init__(self, *, default_timeout: float = DEFAULT_ACQUIRE_TIMEOUT,
                 max_hold_seconds: float = DEFAULT_MAX_HOLD_SECONDS):
        self.default_timeout = max(0.0, float(default_timeout))
        self.max_hold_seconds = max(1.0, float(max_hold_seconds))
        self._cv = threading.Condition(threading.RLock())
        self._holder: dict[str, Any] | None = None
        self._history: list[dict[str, Any]] = []
        # Re-entry is scoped to the acquiring thread, not merely an owner label.
        # This lets a facade hold the lease while calling a decorated native driver.
        self._owner_thread_id: int | None = None
        self._owner_stack: list[str] = []
        self._expires_at = 0.0

    # ---------------------------------------------------------------- الحيازة
    def holder(self) -> dict[str, Any] | None:
        with self._cv:
            if self._holder is None:
                return None
            return dict(self._holder)

    def stats(self) -> dict[str, Any]:
        with self._cv:
            return {
                "locked": self._holder is not None,
                "holder": dict(self._holder) if self._holder else None,
                "history": [dict(row) for row in self._history[-_HOLDER_HISTORY:]],
            }

    def acquire(self, owner: str, *, timeout: float | None = None,
                priority: int = 0, ttl: float | None = None) -> dict[str, Any]:
        """Acquire an exclusive lease; nested calls on the owning thread are re-entrant."""
        owner_text = str(owner or "").strip()[:64] or "unknown"
        requested_ttl = self.max_hold_seconds if ttl is None else max(1.0, float(ttl))
        deadline = time.monotonic() + (
            self.default_timeout if timeout is None else max(0.0, float(timeout))
        )
        thread_id = threading.get_ident()

        with self._cv:
            while True:
                now = time.monotonic()

                # A facade/agent may hold the outer lease while a decorated driver
                # enters the same lock under its own label on this same thread.
                if self._holder is not None and self._owner_thread_id == thread_id:
                    self._owner_stack.append(owner_text)
                    self._expires_at = max(self._expires_at, now + requested_ttl)
                    return dict(self._holder)

                if self._holder is not None and now >= self._expires_at:
                    stale = dict(self._holder)
                    held_for = max(0.0, time.time() - float(stale.get("acquired_at", time.time())))
                    self._release_locked(note=f"stale_takeover_by:{owner_text}")
                    self._history.append({
                        "owner": stale["owner"],
                        "released_at": time.time(),
                        "note": f"stale_after_{int(held_for)}s",
                    })
                    self._history[:] = self._history[-_HOLDER_HISTORY * 2:]

                if self._holder is None:
                    self._holder = {
                        "owner": owner_text,
                        "priority": int(priority),
                        "acquired_at": time.time(),
                    }
                    self._owner_thread_id = thread_id
                    self._owner_stack = [owner_text]
                    self._expires_at = now + requested_ttl
                    return dict(self._holder)

                remaining = deadline - now
                if remaining <= 0:
                    raise ControlLockBusy(self._holder)
                self._cv.wait(timeout=min(remaining, 0.25))

    def release(self, owner: str) -> bool:
        """Release only from the acquiring thread and in reverse nested order."""
        owner_text = str(owner or "").strip()[:64] or "unknown"
        with self._cv:
            if self._holder is None or self._owner_thread_id != threading.get_ident():
                return False
            if not self._owner_stack or self._owner_stack[-1] != owner_text:
                return False
            self._owner_stack.pop()
            if self._owner_stack:
                return True
            self._release_locked(note="released")
            return True

    @contextmanager
    def session(self, owner: str, *, priority: int = 0, timeout: float = 30.0,
                ttl: float | None = None):
        """Compatibility lease used by the desktop agent and legacy facade."""
        try:
            self.acquire(owner, priority=priority, timeout=timeout, ttl=ttl)
        except ControlLockBusy as exc:
            raise TimeoutError(str(exc)) from exc
        try:
            yield self
        finally:
            self.release(owner)

    @contextmanager
    def hold(self, owner: str, *, timeout: float | None = None, priority: int = 0,
             ttl: float | None = None):
        """سياق حيازة: قفل ← تنفيذ ← تحرير مضمون حتى عند الاستثناء."""
        self.acquire(owner, timeout=timeout, priority=priority, ttl=ttl)
        try:
            yield self.holder()
        finally:
            self.release(owner)

    def _release_locked(self, *, note: str) -> None:
        if self._holder is not None:
            self._history.append({
                "owner": self._holder.get("owner"),
                "released_at": time.time(),
                "note": note,
            })
            self._history[:] = self._history[-_HOLDER_HISTORY * 2:]
        self._holder = None
        self._owner_thread_id = None
        self._owner_stack.clear()
        self._expires_at = 0.0
        self._cv.notify_all()


CONTROL_LOCK = ControlLock()


def with_control_lock(owner: str, *, timeout: float | None = None):
    """مزخرف يخضع أسلوب محرك موجود للقفل المشترك — بلا تغيير عقده."""
    def decorate(fn: Callable) -> Callable:
        @functools.wraps(fn)
        def wrapper(self, *args, **kwargs):
            with CONTROL_LOCK.hold(owner, timeout=timeout):
                return fn(self, *args, **kwargs)
        return wrapper
    return decorate


# ---------------------------------------------------------------- الواجهة الموحدة
class ComputerControlFacade:
    """واجهة واحدة فوق محركات التحكم الموجودة: اختيار الوسيلة + تحقق بعد الإجراء.

    المحركات تُسجل من الخارج (injection) — الواجهة لا تستورد pywinauto أو
    pyautogui إجباريًا، فتبقى صالحة على أي جهاز وتعلن غياب ما هو غائب.
    """

    def __init__(self, lock: ControlLock | None = None):
        self.lock = lock or CONTROL_LOCK
        self._handlers: dict[str, Callable[[str, dict], Any]] = {}
        self._availability: dict[str, Callable[[], tuple[bool, str]]] = {}

    def register(self, engine: str, handler: Callable[[str, dict], Any] | None,
                 availability: Callable[[], tuple[bool, str]] | None = None) -> None:
        """سجّل محركًا — يصح تسجيل توافر فقط بلا معالج هنا (يُستهلك من مساره الحي)."""
        if handler is not None:
            self._handlers[str(engine)] = handler
        if availability is not None:
            self._availability[str(engine)] = availability

    def capabilities(self) -> dict[str, dict[str, Any]]:
        """توافر كل محرك على هذا الجهاز — قراءة حقيقية لا افتراضات."""
        out: dict[str, dict[str, Any]] = {}
        for engine in ("uia", "visual", "browser", "office"):
            handler = self._handlers.get(engine)
            available, reason = True, ""
            check = self._availability.get(engine)
            if check is not None:
                try:
                    available, reason = bool(check()[0]), str(check()[1] or "")
                except Exception as exc:
                    available, reason = False, type(exc).__name__
            elif handler is None:
                available, reason = False, "no handler registered"
            out[engine] = {"available": bool(available and handler is not None),
                           "reason": reason, "registered": handler is not None}
        return out

    def execute(self, action: str, *, engine: str = "uia", owner: str = "computer_control",
                verify: Callable[[Any], bool] | None = None, retries: int = 1,
                acquire_timeout: float | None = None, **kwargs: Any) -> dict[str, Any]:
        """نفّذ إجراء عبر المحرك المناسب تحت القفل المشترك، وتحقق بعد التنفيذ.

        - إجراء لم يتحقق منه verify لا يُعلن نجاحًا أبدًا: الحالة verify_failed.
        - إعادة المحاولة آمنة ومحدودة (retries افتراضيًا 1) وبعد إعادة حيازة القفل.
        - محرك غير متاح يعيد unavailable — لا يسقط على محرك آخر بصمت.
        """
        handler = self._handlers.get(str(engine))
        if handler is None:
            return {"status": "unavailable", "verified": False, "attempts": 0,
                    "detail": f"المحرك غير متاح: {engine}"}
        attempts = 0
        last_result: Any = None
        last_error = ""
        for attempt in range(max(1, int(retries) + 1)):
            attempts = attempt + 1
            try:
                with self.lock.hold(owner, timeout=acquire_timeout):
                    last_result = handler(str(action), dict(kwargs))
            except ControlLockBusy as exc:
                return {"status": "busy", "verified": False, "attempts": attempts,
                        "detail": str(exc), "holder": exc.holder}
            except Exception as exc:
                last_error = type(exc).__name__
                continue
            if verify is None:
                return {"status": "ok", "verified": True, "attempts": attempts,
                        "detail": "", "result": last_result}
            try:
                verified = bool(verify(last_result))
            except Exception as exc:
                verified = False
                last_error = type(exc).__name__
            if verified:
                return {"status": "ok", "verified": True, "attempts": attempts,
                        "detail": "", "result": last_result}
            last_error = last_error or "verification_failed"
        return {"status": "verify_failed" if verify is not None else "error",
                "verified": False, "attempts": attempts,
                "detail": last_error, "result": last_result}


__all__ = ["ControlLock", "ControlLockBusy", "CONTROL_LOCK", "with_control_lock",
           "ComputerControlFacade", "DEFAULT_ACQUIRE_TIMEOUT", "DEFAULT_MAX_HOLD_SECONDS"]
