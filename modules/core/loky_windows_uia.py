"""Read-only Windows UI Automation inspection for LUNA.

Inspired by pywinauto's UIA backend. This adapter exposes window/control metadata
only; it deliberately does not click, type, invoke, read text/edit values, or run
application code. Every inspection is protected by LUNA's privacy_read permission.
"""
from __future__ import annotations

import json
import os
import re
from typing import Any, Callable

from loky_agent_loop import central_permission_description


class WindowsUIAError(RuntimeError):
    """Safe user-facing UI Automation inspection error."""


MAX_WINDOWS = 25
MAX_CONTROLS = 100
MAX_OUTPUT = 9000
MAX_LABEL = 140
SENSITIVE_NAME = re.compile(
    r"(?:password|passwd|passcode|otp|one[\s_-]?time|token|api[\s_-]?key|secret|"
    r"credit[\s_-]?card|card[\s_-]?number|cvv|cvc|security[\s_-]?code)",
    re.IGNORECASE,
)
VALUE_CONTROL_TYPES = {"Edit", "Document", "Text", "Custom"}


def pywinauto_available() -> bool:
    if os.name != "nt":
        return False
    try:
        import importlib.util
        return importlib.util.find_spec("pywinauto") is not None
    except (ImportError, ValueError):
        return False


class LUNAWindowsUIInspector:
    """Bounded, read-only inspection of visible Windows windows and UIA controls."""

    def __init__(
        self,
        authorize: Callable[[str, str], None],
        desktop_factory: Callable[[], Any] | None = None,
    ) -> None:
        if not callable(authorize):
            raise ValueError("A central privacy authorization callback is required.")
        self._authorize = authorize
        self._desktop_factory = desktop_factory

    def _desktop(self):
        if os.name != "nt" and self._desktop_factory is None:
            raise WindowsUIAError("فحص عناصر Windows متاح على Windows فقط.")
        if self._desktop_factory is not None:
            return self._desktop_factory()
        try:
            from pywinauto import Desktop
        except ImportError:
            raise WindowsUIAError(
                "pywinauto غير مثبت. ثبّته من requirements-optional.txt."
            ) from None
        try:
            return Desktop(backend="uia")
        except Exception as exc:
            raise WindowsUIAError(
                f"تعذر بدء Windows UI Automation ({type(exc).__name__})."
            ) from None

    def _approve(self, tool_name: str, description: str) -> None:
        detail = central_permission_description(tool_name, description)
        self._authorize(tool_name, detail)

    @staticmethod
    def _window_records(desktop) -> list[dict[str, Any]]:
        try:
            windows = desktop.windows(visible_only=True)
        except TypeError:
            windows = desktop.windows()
        except Exception as exc:
            raise WindowsUIAError(
                f"تعذر تعداد النوافذ ({type(exc).__name__})."
            ) from None

        records = []
        for window in list(windows or [])[:MAX_WINDOWS]:
            try:
                info = window.element_info
                title = str(getattr(info, "name", "") or window.window_text() or "").strip()
                if not title:
                    title = "(نافذة بلا عنوان)"
                process_id = getattr(info, "process_id", None)
                control_type = str(getattr(info, "control_type", "Window") or "Window")
                records.append({
                    "title": title[:MAX_LABEL],
                    "process_id": int(process_id) if process_id is not None else None,
                    "control_type": control_type[:40],
                })
            except Exception:
                continue
        return records

    def list_windows(self) -> str:
        description = (
            "Read visible top-level Windows window titles and process IDs only. "
            "No window contents or control values are read."
        )
        self._approve("windows_ui_list", description)
        records = self._window_records(self._desktop())
        if not records:
            return "لم أجد نوافذ Windows ظاهرة."
        return json.dumps(
            {"count": len(records), "windows": records},
            ensure_ascii=False,
            indent=2,
        )[:MAX_OUTPUT]

    @staticmethod
    def _control_record(control, index: int) -> dict[str, Any] | None:
        try:
            info = control.element_info
            control_type = str(getattr(info, "control_type", "") or "Unknown")
            name = str(getattr(info, "name", "") or "").strip()
            # Edit/document/text/custom values can expose message bodies, documents,
            # credentials, or other user content. Keep only structural metadata.
            if control_type in VALUE_CONTROL_TYPES:
                name = ""
            if name and SENSITIVE_NAME.search(name):
                name = "[redacted sensitive label]"
            rect = None
            try:
                box = control.rectangle()
                rect = {
                    "left": int(box.left),
                    "top": int(box.top),
                    "right": int(box.right),
                    "bottom": int(box.bottom),
                }
            except Exception:
                pass
            enabled = None
            try:
                enabled = bool(control.is_enabled())
            except Exception:
                pass
            automation_id = str(getattr(info, "automation_id", "") or "")
            class_name = str(getattr(info, "class_name", "") or "")
            return {
                "id": index,
                "control_type": control_type[:40],
                "name": name[:MAX_LABEL],
                "automation_id": automation_id[:100],
                "class_name": class_name[:100],
                "enabled": enabled,
                "rectangle": rect,
            }
        except Exception:
            return None

    def inspect_window(self, title: str) -> str:
        requested = str(title or "").strip()
        if not requested or len(requested) > 180:
            raise WindowsUIAError("اكتب عنوان النافذة المطلوب فحصها (حتى 180 حرفًا).")
        description = (
            "Read the structure and accessible control metadata of one visible "
            "Windows window with the exact requested title. Text, edit, document, "
            "and custom control values are omitted; no actions are performed."
        )
        self._approve("windows_ui_inspect", description)
        desktop = self._desktop()
        records = self._window_records(desktop)
        matches = [
            row for row in records
            if row["title"].casefold() == requested.casefold()
        ]
        if not matches:
            return "لم أجد نافذة ظاهرة بعنوان مطابق. استخدم windows_ui_list لعرض العناوين."
        if len(matches) > 1:
            return json.dumps(
                {"error": "ambiguous_title", "matches": matches},
                ensure_ascii=False,
                indent=2,
            )[:MAX_OUTPUT]

        try:
            window = desktop.window(title=requested, visible_only=True)
            if hasattr(window, "exists") and not window.exists(timeout=2):
                return "النافذة لم تعد موجودة؛ أعد عرض النوافذ."
            controls = window.descendants()
        except Exception as exc:
            raise WindowsUIAError(
                f"تعذر فحص عناصر النافذة ({type(exc).__name__})."
            ) from None

        items = []
        for idx, control in enumerate(list(controls or [])[:MAX_CONTROLS], start=1):
            record = self._control_record(control, idx)
            if record is not None:
                items.append(record)

        result = {
            "window": matches[0],
            "controls_count": len(items),
            "controls_truncated": len(controls or []) > MAX_CONTROLS,
            "controls": items,
            "notice": (
                "بيانات بنية الواجهة فقط؛ لم تُقرأ قيم حقول النص أو المستندات "
                "ولم يتم النقر أو الكتابة أو تنفيذ أي إجراء."
            ),
        }
        return json.dumps(result, ensure_ascii=False, indent=2)[:MAX_OUTPUT]

    def tool_specs(self) -> list[dict[str, Any]]:
        def guarded(fn):
            def run(args: dict) -> str:
                try:
                    return fn(args)
                except WindowsUIAError as exc:
                    return "تعذر فحص واجهة Windows: " + str(exc)
                except Exception as exc:
                    return "تعذر فحص واجهة Windows (" + type(exc).__name__ + ")."
            return run

        return [
            {
                "name": "windows_ui_list",
                "description": (
                    "List visible Windows application windows by title and process ID. "
                    "Local read-only inspection; no window contents or control values are read."
                ),
                "params": {},
                "risk": "costly",
                "always_confirm": True,
                "permission": "privacy_read",
                "local_only": True,
                "fn": guarded(lambda _args: self.list_windows()),
            },
            {
                "name": "windows_ui_inspect",
                "description": (
                    "Inspect accessible UI Automation metadata for one exact visible window title. "
                    "Returns control types, Automation IDs and screen rectangles; omits text/edit values "
                    "and never clicks or types."
                ),
                "params": {"title": "exact visible window title from windows_ui_list"},
                "risk": "costly",
                "always_confirm": True,
                "permission": "privacy_read",
                "local_only": True,
                "fn": guarded(lambda args: self.inspect_window(str(args.get("title", "")))),
            },
        ]


__all__ = ["LUNAWindowsUIInspector", "WindowsUIAError", "pywinauto_available"]
