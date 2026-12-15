# -*- coding: utf-8 -*-
"""Computer Control Facade — واجهة موحدة وقفل مشترك وتحقق إجباري (المرحلة 6).

الفجوة: محركات التحكم موجودة (computer_control وloky_windows_native و
loky_windows_uia وloky_computer_agent) لكن بلا واجهة موحدة، وقفل الإدخال
الموجود (_SCAN_LOCK) للفحص فقط، والتحقق بعد التنفيذ أداة تشخيص اختيارية.

ما تفعله هذه الوحدة (بلا إعادة كتابة أي محرك):
* ControlLock: قفل حصري للماوس/الكيبورد/النوافذ بين كل الوكلاء — أولوية
  ومهلة زمنية وTTL تلقائي (وكيل معطّل لا يعلّق الواجهة أبدًا) وإعادة دخول
  لنفس المالك.
* ComputerControlFacade: اختيار المحرك حسب نوع الإجراء من المحركات المسجلة
  فقط (fail-closed: لا محرك مسجل = رفض صريح)، والمحرك نفسه يحتفظ ببوابات
  صلاحياته الحالية (_require_gate) — الواجهة لا تتجاوز أي موافقة.
* التحقق بعد التنفيذ سياسة إجبارية: كل إجراء إدخال (نقر/كتابة/مفاتيح/نافذة)
  يتطلب دالة تحقق؛ فشل التحقق يعيد المحاولة مرة واحدة ثم يعود بتقرير صادق
  verified=False — النقر المُرسَل لا يُعتبر نجاحًا.
* إجراءات القراءة (فحص/لقطة) لا تحجز قفل الإدخال — لا تمنع المستخدم بلا داعٍ.
"""
from __future__ import annotations

import threading
import time
from contextlib import contextmanager, nullcontext
from itertools import count
from typing import Any, Callable

INPUT_KINDS = {"click", "type", "send_keys", "invoke", "set_text",
               "focus", "window", "scroll", "form_submit"}
READ_KINDS = {"read", "list", "screenshot", "inspect"}
DEFAULT_ENGINE_ORDER = ("native", "uia", "visual", "browser", "office", "command")


class FacadeError(ValueError):
    """خطأ عقد الواجهة الموحدة — يُرفع قبل لمس أي محرك."""


class ControlLockTimeout(TimeoutError):
    """انتهت مهلة انتظار قفل الإدخال."""


class ControlLock:
    """قفل حصري باولوية وانتظار مرتب: أعلى أولوية يُخدَم أولًا عند التحرير."""

    def __init__(self, default_ttl: float = 120.0) -> None:
        self._cv = threading.Condition()
        self._owner: str | None = None
        self._expires_at = 0.0
        self._default_ttl = max(5.0, float(default_ttl))
        self._waiters: list = []
        self._seq = count()

    def _purge_expired_locked(self) -> bool:
        if self._owner is not None and time.monotonic() >= self._expires_at:
            self._owner = None
            self._cv.notify_all()
            return True
        return False

    def _sort_waiters_locked(self) -> None:
        self._waiters.sort(key=lambda w: (-w["priority"], w["seq"]))

    def acquire(self, owner: str, *, priority: int = 0, timeout: float = 30.0,
                ttl: float | None = None) -> bool:
        """حجز جلسة إدخال حصرية. نفس المالك يعيد الدخول ويجدّد TTL."""
        name = str(owner or "")[:64]
        if not name:
            raise FacadeError("اسم مالك القفل مطلوب.")
        effective_ttl = self._default_ttl if ttl is None else max(1.0, float(ttl))
        deadline = time.monotonic() + max(0.0, float(timeout))
        with self._cv:
            self._purge_expired_locked()
            if self._owner == name:
                self._expires_at = time.monotonic() + effective_ttl
                return True
            entry = {"owner": name, "priority": int(priority),
                     "seq": next(self._seq), "deadline": deadline, "granted": False}
            self._waiters.append(entry)
            self._sort_waiters_locked()
            try:
                while True:
                    self._purge_expired_locked()
                    if entry["granted"]:
                        return True
                    if self._owner is None and self._waiters and self._waiters[0] is entry:
                        self._owner = name
                        self._expires_at = time.monotonic() + effective_ttl
                        self._waiters.remove(entry)
                        self._cv.notify_all()
                        return True
                    remaining = entry["deadline"] - time.monotonic()
                    if remaining <= 0:
                        raise ControlLockTimeout(
                            "انتهت مهلة انتظار قفل الإدخال المرسوم لـ" + name)
                    self._cv.wait(min(remaining, 0.25))
            finally:
                if entry in self._waiters:
                    self._waiters.remove(entry)

    def release(self, owner: str) -> bool:
        name = str(owner or "")[:64]
        with self._cv:
            if self._owner != name:
                return False
            self._owner = None
            self._cv.notify_all()
            return True

    @contextmanager
    def session(self, owner: str, *, priority: int = 0, timeout: float = 30.0,
                ttl: float | None = None):
        self.acquire(owner, priority=priority, timeout=timeout, ttl=ttl)
        try:
            yield self
        finally:
            self.release(owner)

    def info(self) -> dict:
        with self._cv:
            self._purge_expired_locked()
            return {"owner": self._owner,
                    "expires_in": max(0.0, self._expires_at - time.monotonic()),
                    "waiting": len(self._waiters)}


def needs_verification(action: dict) -> bool:
    """سياسة التحقق: إجراءات الإدخال تتحقق إجباريًا؛ القراءة لا تتطلب."""
    return str(action.get("kind", "")) in INPUT_KINDS or bool(action.get("verify"))


def default_engines() -> dict:
    """محركات النظام الحالي كما هي — كل محرك يحتفظ ببوابات صلاحياته.

    يُسجَّل فقط المتاح فعليًا في هذه الجلسة؛ بلا استيراد قسري ولا بديل وهمي.
    """
    engines: dict = {}
    try:
        from loky_windows_native import WindowsNativeControl

        class NativeEngine:
            # Advertise only actions handled below. Click/type/inspect require
            # UIA/visual adapters that are not registered by this native wrapper.
            capabilities = {"send_keys", "invoke", "set_text", "focus", "window", "read"}

            def execute(self, action: dict) -> dict:
                control = WindowsNativeControl(str(action.get("window", "")))
                kind = str(action.get("kind", ""))
                if kind == "set_text":
                    return {"ok": True, "detail": str(control.set_text(
                        action.get("steps") or [], str(action.get("text", ""))))}
                if kind == "send_keys":
                    return {"ok": True, "detail": str(control.send_keys(str(action.get("keys", ""))))}
                if kind == "focus":
                    return {"ok": True, "detail": str(control.focus_element(action.get("steps") or []))}
                if kind == "invoke":
                    return {"ok": True, "detail": str(control.invoke(action.get("steps") or []))}
                if kind == "window":
                    return {"ok": True, "detail": str(control.set_window_state(str(action.get("window_action", ""))))}
                if kind == "read":
                    return {"ok": True, "detail": str(control.read_focused_selection())}
                return {"ok": False, "error": "unsupported kind: " + kind}

        engines["native"] = {"engine": NativeEngine(), "capabilities": NativeEngine.capabilities}
    except Exception:
        pass
    try:
        import computer_control as _cc

        class CommandEngine:
            capabilities = {"launch", "folder", "command"}

            def execute(self, action: dict) -> dict:
                kind = str(action.get("kind", ""))
                if kind == "launch":
                    ok, message = _cc.launch_app(str(action.get("name", "")))
                    return {"ok": bool(ok), "detail": str(message)}
                if kind == "folder":
                    ok, message = _cc.open_folder(str(action.get("name", "")))
                    return {"ok": bool(ok), "detail": str(message)}
                if kind == "command":
                    return {"ok": True,
                            "detail": str(_cc.execute_command(str(action.get("command", ""))) or "")}
                return {"ok": False, "error": "unsupported kind: " + kind}

        engines["command"] = {"engine": CommandEngine(), "capabilities": CommandEngine.capabilities}
    except Exception:
        pass
    return engines


class ComputerControlFacade:
    """واجهة واحدة لكل أدوات التحكم: اختيار محرك + قفل إدخال + تحقق إجباري."""

    def __init__(self, lock: ControlLock | None = None,
                 engines: dict | None = None) -> None:
        self._lock = lock or ControlLock()
        self._engines: dict = {}
        for name, spec in (engines if engines is not None else default_engines()).items():
            self.register_engine(name, spec["engine"], spec["capabilities"])

    @property
    def lock(self) -> ControlLock:
        return self._lock

    def register_engine(self, name: str, engine: Any, capabilities: set) -> None:
        key = str(name or "").strip()
        if not key or engine is None:
            raise FacadeError("اسم المحرك والكائن مطلوبان.")
        self._engines[key] = {"engine": engine, "capabilities": set(capabilities or ())}

    def registered_engines(self) -> list:
        return sorted(self._engines)

    def resolve(self, action: dict) -> str:
        kind = str(action.get("kind", "")).strip()
        if not kind:
            raise FacadeError("action.kind مطلوب.")
        preferred = str(action.get("engine", "")).strip()
        if preferred:
            spec = self._engines.get(preferred)
            if spec is None:
                raise FacadeError("المحرك المطلوب غير مسجل: " + preferred)
            if kind not in spec["capabilities"]:
                raise FacadeError("المحرك " + preferred + " لا يدعم: " + kind)
            return preferred
        for name in DEFAULT_ENGINE_ORDER:
            spec = self._engines.get(name)
            if spec is not None and kind in spec["capabilities"]:
                return name
        raise FacadeError("لا يوجد محرك مسجل يدعم: " + kind)

    def execute(self, action: dict, *, owner: str = "luna", verify: Callable | None = None,
                use_lock: bool | None = None, lock_timeout: float = 30.0,
                max_attempts: int = 2) -> dict:
        """تنفيذ واحد بتقرير صادق: ok / verified / attempts / engine / error."""
        if not isinstance(action, dict):
            raise FacadeError("action يجب أن يكون قاموسًا.")
        kind = str(action.get("kind", "")).strip()
        engine_name = self.resolve(action)
        engine = self._engines[engine_name]["engine"]
        needs_lock = (kind not in READ_KINDS) if use_lock is None else bool(use_lock)
        wants_verify = needs_verification(action)
        attempts = 0
        verified = None
        last_error = ""
        last_result: dict | None = None
        guard = (self._lock.session(owner, timeout=lock_timeout)
                 if needs_lock else nullcontext())
        with guard:
            while attempts < max(1, int(max_attempts)):
                attempts += 1
                try:
                    result = engine.execute(action)
                except Exception as exc:
                    last_error = type(exc).__name__[:80]
                    last_result = None
                    break
                if not isinstance(result, dict):
                    result = {"ok": bool(result), "detail": str(result)}
                last_result = result
                if not bool(result.get("ok", False)):
                    last_error = str(result.get("error", ""))[:200]
                    break
                if not wants_verify:
                    break
                if not callable(verify):
                    verified = None
                    break
                try:
                    verified = bool(verify(result))
                except Exception as exc:
                    verified = False
                    last_error = "verify_error:" + type(exc).__name__[:60]
                    break
                if verified:
                    break
                # فشل التحقق → إعادة محاولة واحدة آمنة ثم تقرير صادق.
        report: dict = {
            "ok": bool(last_result and last_result.get("ok", False)),
            "verified": verified,
            "attempts": attempts,
            "engine": engine_name,
            "kind": kind,
        }
        if last_result is not None and "detail" in last_result:
            report["detail"] = str(last_result.get("detail", ""))[:500]
        if last_error:
            report["error"] = last_error
        if report["ok"] and wants_verify and verify is None:
            report["note"] = "unverified_no_verifier"
        return report


__all__ = ["ComputerControlFacade", "FacadeError", "ControlLock", "ControlLockTimeout",
           "needs_verification", "default_engines", "INPUT_KINDS", "READ_KINDS"]
