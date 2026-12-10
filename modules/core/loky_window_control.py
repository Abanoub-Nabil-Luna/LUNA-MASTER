"""Catalog features: LOKY-069 (التحكم المكاني بالنوافذ) + LOKY-066 (التفاعل
مع عناصر الشاشة) + LOKY-068 (تسجيل جلسات التحكم ومراجعتها وإعادة تشغيلها).

تحكم بنوافذ Windows وعناصرها مع تسجيل جلسات وإعادة تشغيل آمنة، باعتمادية
اختيارية (pywinauto — BSD-3-Clause) وتحميل مؤجل، وحقن كامل للـ backend
في الاختبارات. يعمل منطق الهندسة والتسجيل والإعادة بدون تثبيت pywinauto.

قواعد الصدق والأمان في هذا المحرك:
- بلا backend حقيقي: كل الطرق تعيد حالات unavailable_needs_setup صادقة.
- إعادة التشغيل dry_run افتراضيًا؛ التنفيذ الفعلي يتطلب confirm=True صريحًا.
- الحماية من الأسرار: أي معامل يبدو كلمة سر أو مفتاح API يُرفض تسجيله.
- نطاق مقيد: قوائم نوافذ، تركيز، نقل/تحجيم، قراءة عناصر — لا كتابة مدخلات
  ولا عمليات نظام أوسع؛ التوسع قرار مالك موثق.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

FEATURE_ID = "LOKY-066"
FEATURE_IDS = ["LOKY-066", "LOKY-068", "LOKY-069"]
FEATURE_NAME = "التحكم المكاني بالنوافذ وتسجيل الجلسات"

SESSION_SCHEMA_VERSION = 1

# أنماط أسرار تُرفض من التسجيل (نفس فلسفة حاجز heuristic في المشروع).
SECRET_PATTERNS = (
    re.compile(r"(?i)password\s*="),
    re.compile(r"(?i)passwd\s*="),
    re.compile(r"(?i)api[_-]?key\s*="),
    re.compile(r"(?i)token\s*="),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
)

SETUP_GUIDE = [
    "1) python -m pip install -r requirements-optional.txt (قسم تحكم النوافذ: pywinauto).",
    "2) التنفيذ الفعلي للجلسات يتطلب confirm=True صريحًا في كل استدعاء إعادة تشغيل.",
    "3) اختياري: LOKY_SESSION_DIR لمجلد حفظ الجلسات (افتراضي بجانب بيانات المستخدم).",
]


def contains_secret(text: str) -> bool:
    """كشف heuristic لأنماط الأسرار — حاجز مساعد لا نظام DLP كامل (بأمانة)."""
    return any(p.search(text or "") for p in SECRET_PATTERNS)


def clamp_rect(x, y, w, h, screen) -> dict:
    """إبقاء النافذة داخل الشاشة — منطق خالص قابل للاختبار.

    screen = {"width": int, "height": int}. الحد الأدنى للحجم 120×80،
    والنافذة تظل ملتصقة بحدود الشاشة (على الأقل 40 بكسل مرئية أفقيًا).
    """
    sw = int(screen["width"])
    sh = int(screen["height"])
    w = max(120, min(int(w), sw))
    h = max(80, min(int(h), sh))
    x = max(-(w - 40), min(int(x), sw - 40))
    y = max(0, min(int(y), sh - 40))
    return {"x": x, "y": y, "width": w, "height": h}


class WindowController:
    """تحكم بالنوافذ عبر backend قابل للحقن (pywinauto في الإنتاج)."""

    def __init__(self, backend=None, screen_size=None):
        self.backend = backend
        self.screen_size = screen_size
        self.recorder = None

    def _require_backend(self):
        if self.backend is None:
            return {
                "status": "unavailable_needs_setup",
                "feature": FEATURE_ID,
                "setup": SETUP_GUIDE,
            }
        return None

    def list_windows(self) -> dict:
        blocked = self._require_backend()
        if blocked:
            return blocked
        try:
            windows = self.backend.list_windows()
        except Exception as exc:  # noqa: BLE001
            return {"status": "error_backend_failed", "error": str(exc), "windows": []}
        return {"status": "ok", "windows": windows}

    def _find_one(self, title) -> dict | None:
        windows = self.backend.list_windows()
        matches = [w for w in windows if title.lower() in str(w.get("title", "")).lower()]
        if not matches:
            return {"error": "window_not_found", "candidates": windows}
        if len(matches) > 1:
            return {"error": "ambiguous_title", "matches": matches}
        return {"window": matches[0]}

    def focus_by_title(self, title) -> dict:
        blocked = self._require_backend()
        if blocked:
            return blocked
        found = self._find_one(title)
        if "error" in found:
            return {"status": "error_" + found["error"], **found}
        window = found["window"]
        try:
            self.backend.focus(window["handle"])
        except Exception as exc:  # noqa: BLE001
            return {"status": "error_backend_failed", "error": str(exc)}
        self._record("focus", {"title": title})
        return {"status": "ok", "window": window}

    def move_resize(self, title, x, y, w, h) -> dict:
        blocked = self._require_backend()
        if blocked:
            return blocked
        found = self._find_one(title)
        if "error" in found:
            return {"status": "error_" + found["error"], **found}
        window = found["window"]
        if self.screen_size:
            rect = clamp_rect(x, y, w, h, self.screen_size)
        else:
            rect = {"x": int(x), "y": int(y), "width": int(w), "height": int(h)}
        try:
            self.backend.set_window_rect(window["handle"], rect)
        except Exception as exc:  # noqa: BLE001
            return {"status": "error_backend_failed", "error": str(exc)}
        self._record("move_resize", {"title": title, **rect})
        return {"status": "ok", "window": window, "applied": rect}

    def read_elements(self, title) -> dict:
        blocked = self._require_backend()
        if blocked:
            return blocked
        found = self._find_one(title)
        if "error" in found:
            return {"status": "error_" + found["error"], **found}
        window = found["window"]
        try:
            elements = self.backend.read_elements(window["handle"])
        except Exception as exc:  # noqa: BLE001
            return {"status": "error_backend_failed", "error": str(exc)}
        return {"status": "ok", "window": window, "elements": elements}

    def _record(self, action, params):
        if self.recorder is not None:
            self.recorder.record(action, params)


class SessionRecorder:
    """تسجيل أحداث التحكم في جلسة JSON — مع رفض الأسرار قبل التخزين."""

    def __init__(self):
        self.events: list = []
        self.rejected: list = []
        self.started_at = datetime.now(timezone.utc).isoformat()

    def record(self, action, params) -> dict:
        payload = json.dumps(params, ensure_ascii=False)
        if contains_secret(payload) or contains_secret(str(action)):
            self.rejected.append({"action": action, "reason": "secret_pattern_blocked"})
            return {"status": "rejected_secret_pattern"}
        self.events.append(
            {
                "seq": len(self.events) + 1,
                "action": action,
                "params": params,
                "at": datetime.now(timezone.utc).isoformat(),
            }
        )
        return {"status": "recorded", "seq": len(self.events)}

    def save(self, path) -> dict:
        data = {
            "schema_version": SESSION_SCHEMA_VERSION,
            "started_at": self.started_at,
            "events": self.events,
            "rejected_count": len(self.rejected),
        }
        Path(path).write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return {"status": "ok", "path": str(path), "events": len(self.events)}


def load_session(path) -> dict:
    """تحميل جلسة مع تحقق من المخطط — لا تنفيذ، قراءة ومراجعة فقط."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {"status": "error_invalid_session", "error": str(exc)}
    if data.get("schema_version") != SESSION_SCHEMA_VERSION or not isinstance(
        data.get("events"), list
    ):
        return {"status": "error_invalid_session", "error": "schema mismatch"}
    return {"status": "ok", **data}


def plan_replay(events) -> list:
    """خطة إعادة تشغيل قابلة للمراجعة — لا تنفيذ هنا، مراجعة قبل الفعل."""
    plan = []
    for event in events:
        action = event.get("action", "")
        params = event.get("params", {})
        entry = {"seq": event.get("seq"), "action": action, "params": params}
        if contains_secret(json.dumps(params, ensure_ascii=False)):
            entry["status"] = "skipped_secret_pattern"
        elif action not in ("focus", "move_resize"):
            entry["status"] = "skipped_unknown_action"
        else:
            entry["status"] = "executable"
        plan.append(entry)
    return plan


class SessionPlayer:
    """إعادة تشغيل جلسة: dry_run افتراضيًا، والتنفيذ يتطلب confirm=True."""

    def __init__(self, backend=None, screen_size=None):
        self.backend = backend
        self.screen_size = screen_size

    def replay(self, events, *, dry_run=True, confirm=False) -> dict:
        plan = plan_replay(events)
        executable = [p for p in plan if p["status"] == "executable"]
        if dry_run:
            return {
                "status": "dry_run",
                "feature": FEATURE_ID,
                "plan": plan,
                "executable_count": len(executable),
                "note": "dry_run افتراضيًا — مراجعة الخطة قبل أي تنفيذ",
            }
        if not confirm:
            return {
                "status": "error_confirmation_required",
                "feature": FEATURE_ID,
                "plan": plan,
                "error": "التنفيذ الفعلي يتطلب confirm=True صريحًا",
            }
        if self.backend is None:
            return {
                "status": "unavailable_needs_setup",
                "feature": FEATURE_ID,
                "setup": SETUP_GUIDE,
            }
        controller = WindowController(self.backend, self.screen_size)
        executed = []
        for step in executable:
            params = step["params"]
            if step["action"] == "focus":
                result = controller.focus_by_title(params.get("title", ""))
            else:
                result = controller.move_resize(
                    params.get("title", ""),
                    params.get("x", 0),
                    params.get("y", 0),
                    params.get("width", 400),
                    params.get("height", 300),
                )
            executed.append({"seq": step["seq"], "result": result["status"]})
        return {
            "status": "ok",
            "feature": FEATURE_ID,
            "executed": executed,
            "skipped": [p for p in plan if p["status"] != "executable"],
        }


def _load_pywinauto():
    """تحميل مؤجل لـ pywinauto — يعيد None إذا لم تكن الحزمة مثبتة."""
    try:
        import pywinauto  # type: ignore
        return pywinauto
    except Exception:
        return None


def build_backend(pywinauto_module=None) -> dict:
    """بناء backend حقيقي فوق pywinauto — حالة صادقة إن لم تتوفر الحزمة."""
    pw = pywinauto_module or _load_pywinauto()
    if pw is None:
        return {"status": "unavailable_needs_setup", "setup": SETUP_GUIDE}
    from pywinauto import Desktop  # type: ignore

    desktop = Desktop(backend="uia")

    class PywinautoBackend:
        def list_windows(self):
            windows = []
            for w in desktop.windows():
                try:
                    rect = w.rectangle()
                    windows.append(
                        {
                            "handle": w.handle,
                            "title": w.window_text(),
                            "rect": {
                                "x": rect.left,
                                "y": rect.top,
                                "width": rect.width(),
                                "height": rect.height(),
                            },
                        }
                    )
                except Exception:  # noqa: BLE001 — نافذة تختفي أثناء العد
                    continue
            return windows

        def focus(self, handle):
            desktop.window(handle=handle).set_focus()

        def set_window_rect(self, handle, rect):
            desktop.window(handle=handle).move_window(
                rect["x"], rect["y"], rect["width"], rect["height"]
            )

        def read_elements(self, handle):
            window = desktop.window(handle=handle)
            elements = []
            for ctrl in window.descendants():
                try:
                    elements.append(
                        {
                            "control_type": ctrl.element_info.control_type,
                            "title": ctrl.window_text(),
                        }
                    )
                except Exception:  # noqa: BLE001
                    continue
            return elements

    return {"status": "ok", "backend": PywinautoBackend()}


__all__ = [
    "FEATURE_ID",
    "FEATURE_IDS",
    "FEATURE_NAME",
    "SESSION_SCHEMA_VERSION",
    "SETUP_GUIDE",
    "SessionPlayer",
    "SessionRecorder",
    "WindowController",
    "build_backend",
    "clamp_rect",
    "contains_secret",
    "load_session",
    "plan_replay",
]
