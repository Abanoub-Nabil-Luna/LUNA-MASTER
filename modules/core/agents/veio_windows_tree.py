# -*- coding: utf-8 -*-
"""Bounded Windows UIA tree snapshots for VEIO.

Adapted from Windows-MCP UIA/tree layering and Microsoft UFO hybrid grounding
concepts. It is VEIO-native Python: no MCP server or Python 3.14 dependency.
"""
from __future__ import annotations

import json
import os
import re
from typing import Any, Callable

from modules.foundation.secrets import TOKEN_PATTERNS

MAX_WINDOWS = 25
MAX_NODES = 500
MAX_DEPTH = 8
MAX_CHILDREN = 50
MAX_OUTPUT_CHARS = 48_000
MAX_LABEL_CHARS = 160
VALUE_CONTROL_TYPES = {"edit", "document", "text", "custom"}
_SENSITIVE = re.compile(
    r"(?:password|passwd|passcode|otp|one[\s_-]?time|token|api[\s_-]?key|secret|"
    r"authorization|bearer|credit[\s_-]?card|card[\s_-]?number|cvv|cvc)",
    re.IGNORECASE,
)
# المصدر الوحيد لأنماط التوكينات هو foundation.secrets (حارس المعمارية).
_SECRET_VALUE = re.compile(
    "|".join(pattern.pattern for _, pattern in TOKEN_PATTERNS),
    re.IGNORECASE,
)

class WindowsTreeError(RuntimeError):
    """Safe, user-facing Windows UIA snapshot error."""

    def __init__(self, message: str, *, matches: list[dict] | None = None) -> None:
        super().__init__(message)
        self.matches = matches

def _safe_attr(owner: Any, name: str, default: Any = "") -> Any:
    try:
        value = getattr(owner, name, default)
        return value() if callable(value) else value
    except Exception:
        return default

def _safe_text(value: Any, *, limit: int = MAX_LABEL_CHARS) -> str:
    text = str(value or "").strip()
    if _SENSITIVE.search(text) or _SECRET_VALUE.search(text):
        return "[نص حساس محجوب]"
    return text[:limit]

def _safe_bounds(node: Any) -> dict | None:
    try:
        rect = node.rectangle()
        left, top = int(rect.left), int(rect.top)
        right, bottom = int(rect.right), int(rect.bottom)
    except Exception:
        return None
    if right <= left or bottom <= top:
        return None
    return {"left": left, "top": top, "right": right, "bottom": bottom,
            "width": right - left, "height": bottom - top}

class WindowsAccessibilityTree:
    """Read-only UIA tree capture with injected authorization and desktop access."""

    def __init__(
        self,
        authorize: Callable[[str, str], None],
        desktop_factory: Callable[[], Any] | None = None,
    ) -> None:
        if not callable(authorize):
            raise ValueError("A central privacy authorization callback is required.")
        if desktop_factory is not None and not callable(desktop_factory):
            raise ValueError("desktop_factory must be callable.")
        self._authorize = authorize
        self._desktop_factory = desktop_factory

    def _desktop(self) -> Any:
        if os.name != "nt" and self._desktop_factory is None:
            raise WindowsTreeError("فحص عناصر Windows متاح على Windows فقط.")
        if self._desktop_factory is not None:
            try:
                return self._desktop_factory()
            except Exception as exc:
                raise WindowsTreeError(f"تعذر إنشاء جلسة UIA ({type(exc).__name__}).") from None
        try:
            from pywinauto import Desktop
        except ImportError:
            raise WindowsTreeError(
                "pywinauto غير مثبت؛ ثبّت المتطلب الاختياري قبل فحص شجرة Windows."
            ) from None
        try:
            return Desktop(backend="uia")
        except Exception as exc:
            raise WindowsTreeError(f"تعذر بدء Windows UI Automation ({type(exc).__name__}).") from None

    @staticmethod
    def _windows(desktop: Any) -> list[Any]:
        try:
            rows = desktop.windows(visible_only=True)
        except TypeError:
            rows = desktop.windows()
        except Exception as exc:
            raise WindowsTreeError(f"تعذر تعداد نوافذ Windows ({type(exc).__name__}).") from None
        return list(rows or [])[:MAX_WINDOWS]

    def list_windows(self) -> dict:
        """Return visible top-level window metadata; never capture window contents."""
        self._authorize(
            "windows_ui_list",
            "Read visible top-level Windows window titles and process IDs only.",
        )
        rows = []
        for window in self._windows(self._desktop()):
            info = _safe_attr(window, "element_info", None)
            title = _safe_text(_safe_attr(info, "name", "") or _safe_attr(window, "window_text", ""))
            process_id = _safe_attr(info, "process_id", None)
            try:
                process_id = int(process_id) if process_id is not None else None
            except (TypeError, ValueError):
                process_id = None
            control_type = _safe_text(_safe_attr(info, "control_type", "Window"), limit=40)
            rows.append({"title": title or "(نافذة بلا عنوان)",
                         "process_id": process_id,
                         "control_type": control_type or "Window"})
        return {"count": len(rows), "windows": rows, "truncated": len(rows) >= MAX_WINDOWS}

    @staticmethod
    def _record(node: Any, path: str) -> dict:
        info = _safe_attr(node, "element_info", None)
        control_type = str(_safe_attr(info, "control_type", "") or "Unknown")[:40]
        normalized_type = control_type.casefold()
        is_password = bool(_safe_attr(info, "is_password", False) or
                           _safe_attr(node, "is_password", False))
        if is_password:
            name = "[حقل كلمة مرور محجوب]"
        elif normalized_type in VALUE_CONTROL_TYPES:
            name = ""
        else:
            name = _safe_text(_safe_attr(info, "name", "") or
                              _safe_attr(node, "window_text", ""))
        if name and _SENSITIVE.search(name):
            name = "[تسمية حساسة محجوبة]"
        automation_id = _safe_text(_safe_attr(info, "automation_id", ""), limit=100)
        class_name = _safe_text(_safe_attr(info, "class_name", ""), limit=100)
        if _SENSITIVE.search(automation_id):
            automation_id = "[محجوب]"
        if _SENSITIVE.search(class_name):
            class_name = "[محجوب]"
        process_id = _safe_attr(info, "process_id", None)
        try:
            process_id = int(process_id) if process_id is not None else None
        except (TypeError, ValueError):
            process_id = None
        enabled = _safe_attr(node, "is_enabled", None)
        visible = _safe_attr(node, "is_visible", None)
        return {
            "path": path, "name": name, "control_type": control_type,
            "automation_id": automation_id, "class_name": class_name,
            "process_id": process_id, "is_password": is_password,
            "enabled": bool(enabled) if enabled is not None else None,
            "visible": bool(visible) if visible is not None else None,
            "bounds": _safe_bounds(node),
        }

    @staticmethod
    def _children(node: Any) -> list[Any]:
        try:
            return list(node.children() or [])
        except Exception:
            return []

    def capture_window(
        self,
        title: str,
        *,
        max_depth: int = 5,
        max_nodes: int = 300,
        max_children: int = 30,
    ) -> dict:
        """Capture one exact-title window into a bounded, serializable UIA tree."""
        requested = str(title or "").strip()
        if not requested or len(requested) > 180:
            raise WindowsTreeError("اكتب عنوان النافذة المطلوب فحصها (حتى 180 حرفًا).")
        try:
            depth_limit = max(1, min(MAX_DEPTH, int(max_depth)))
            node_limit = max(1, min(MAX_NODES, int(max_nodes)))
            child_limit = max(1, min(MAX_CHILDREN, int(max_children)))
        except (TypeError, ValueError):
            raise WindowsTreeError("حدود فحص الشجرة يجب أن تكون أرقامًا صحيحة.") from None
        self._authorize(
            "windows_ui_inspect",
            "Read structural UIA metadata for one exact-title visible window; omit editable/document text and perform no actions.",
        )
        desktop = self._desktop()
        matches = []
        for window in self._windows(desktop):
            info = _safe_attr(window, "element_info", None)
            candidate = str(_safe_attr(info, "name", "") or
                            _safe_attr(window, "window_text", "")).strip()
            if candidate.casefold() == requested.casefold():
                matches.append(window)
        if not matches:
            raise WindowsTreeError("لم أجد نافذة ظاهرة بعنوان مطابق.")
        if len(matches) != 1:
            rows = []
            for window in matches:
                info = _safe_attr(window, "element_info", None)
                try:
                    process_id = int(_safe_attr(info, "process_id", None))
                except (TypeError, ValueError):
                    process_id = None
                rows.append({
                    "title": requested,
                    "process_id": process_id,
                    "control_type": str(_safe_attr(info, "control_type", "Window"))[:40] or "Window",
                })
            raise WindowsTreeError(
                "عنوان النافذة غير فريد؛ استخدم عنوانًا أدق.",
                matches=rows,
            )

        budget = {"remaining": node_limit, "captured": 0, "truncated": False}

        def visit(node: Any, depth: int, path: str) -> dict:
            if budget["remaining"] <= 0:
                budget["truncated"] = True
                return {"path": path, "truncated": True}
            budget["remaining"] -= 1
            budget["captured"] += 1
            record = self._record(node, path)
            if depth >= depth_limit:
                return record
            children = self._children(node)
            selected = children[:child_limit]
            if len(children) > len(selected):
                record["children_truncated"] = len(children) - len(selected)
                budget["truncated"] = True
            records = []
            for index, child in enumerate(selected):
                if budget["remaining"] <= 0:
                    budget["truncated"] = True
                    break
                records.append(visit(child, depth + 1, f"{path}/{index}"))
            record["children"] = records
            return record

        tree = visit(matches[0], 0, "0")
        snapshot = {
            "window_title": requested,
            "max_depth": depth_limit,
            "nodes_captured": budget["captured"],
            "truncated": budget["truncated"],
            "tree": tree,
        }
        encoded = json.dumps(snapshot, ensure_ascii=False, separators=(",", ":"))
        while len(encoded) > MAX_OUTPUT_CHARS and snapshot["tree"].get("children"):
            snapshot["tree"]["children"].pop()
            snapshot["truncated"] = True
            encoded = json.dumps(snapshot, ensure_ascii=False, separators=(",", ":"))
        return snapshot

    @staticmethod
    def find_targets(snapshot: dict, query: str, *, limit: int = 20) -> list[dict]:
        """Find nodes using safe names/types/automation IDs only."""
        needle = str(query or "").strip().casefold()
        if not needle or len(needle) > 120 or not isinstance(snapshot, dict):
            return []
        cap = max(1, min(50, int(limit)))
        found: list[dict] = []

        def walk(node: Any) -> None:
            if len(found) >= cap or not isinstance(node, dict):
                return
            haystack = " ".join(str(node.get(key, "")) for key in
                                ("name", "control_type", "automation_id")).casefold()
            if needle in haystack and not node.get("truncated"):
                found.append({
                    "path": str(node.get("path", "")),
                    "name": str(node.get("name", "")),
                    "control_type": str(node.get("control_type", "")),
                    "automation_id": str(node.get("automation_id", "")),
                    "bounds": node.get("bounds"),
                    "enabled": node.get("enabled"),
                    "visible": node.get("visible"),
                })
            children = node.get("children", [])
            for child in children if isinstance(children, list) else []:
                walk(child)

        walk(snapshot.get("tree"))
        return found
