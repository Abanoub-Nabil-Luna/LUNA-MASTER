# -*- coding: utf-8 -*-
"""حالة مساحة العمل (S-ADJ) — استعادة جلسة حتمية من لقطة.

مساحة العمل (تبويبات، لوحات، تمييزات) تحتاج حفظ/استعادة؛ هذه
الوحدة تمثل الحالة كخريطة مجمدة، تتحقق من مخططها، وتنتج فروقًا
بين حالتين لإعادة البناء — حتمية بلا I/O.

العقد:
- الحالة: أقسام معروفة فقط (tabs, panels, selection, scroll) — قسم غريب يرفض.
- tabs قائمة معرفات نصية فريدة؛ panels خريطة معرف→وضع معلوم.
- الفرق: tabs_added/removed, panels_changed, scroll_changed — قوائم مفروزة.
- لقطة تالفة (قيم بنوع خاطئ) ⇒ خطأ صريح لا إصلاح صامت.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

__all__ = ["WorkspaceError", "WorkspaceState", "make_workspace_state", "workspace_diff"]

_SECTIONS = ("tabs", "panels", "selection", "scroll")
_PANEL_MODES = ("docked", "floating", "hidden")


class WorkspaceError(ValueError):
    """حالة مساحة عمل غير صالحة — رسائل عربية."""


@dataclass(frozen=True)
class WorkspaceState:
    """حالة مجمدة: أقسام متحقق منها."""

    tabs: tuple
    panels: Mapping
    selection: str
    scroll: Mapping

    def to_dict(self) -> "dict":
        return {"tabs": list(self.tabs), "panels": dict(self.panels),
                "selection": self.selection, "scroll": dict(self.scroll)}


def _validate_sections(raw: Mapping) -> dict:
    if not isinstance(raw, Mapping):
        raise WorkspaceError("الحالة ليست خريطة")
    unknown = sorted(set(map(str, raw.keys())) - set(_SECTIONS))
    if unknown:
        raise WorkspaceError(f"أقسام غير معروفة: {', '.join(unknown)}")
    for section in _SECTIONS:
        if section not in raw:
            raise WorkspaceError(f"قسم مفقود: {section}")
    return dict(raw)


def make_workspace_state(raw: Mapping) -> WorkspaceState:
    """يبني حالة مجمدة متحقق منها — التالف يرفض مبكرًا."""
    sections = _validate_sections(raw)
    tabs_raw = sections["tabs"]
    if not isinstance(tabs_raw, (list, tuple)) or any(not isinstance(t, str) or not t.strip() for t in tabs_raw):
        raise WorkspaceError(f"التبويبات قائمة نصوص: {tabs_raw!r}")
    tabs = tuple(str(t).strip() for t in tabs_raw)
    if len(set(tabs)) != len(tabs):
        raise WorkspaceError("تبويبات مكررة")
    panels_raw = sections["panels"]
    if not isinstance(panels_raw, Mapping):
        raise WorkspaceError(f"اللوحات خريطة: {panels_raw!r}")
    panels: dict = {}
    for panel_id, mode in panels_raw.items():
        panel_text = str(panel_id).strip()
        if not panel_text:
            raise WorkspaceError("معرف لوحة فارغ")
        mode_text = str(mode).strip().lower()
        if mode_text not in _PANEL_MODES:
            raise WorkspaceError(f"وضع لوحة غير معروف: {mode_text!r}")
        panels[panel_text] = mode_text
    selection = str(sections["selection"]).strip()
    scroll_raw = sections["scroll"]
    if not isinstance(scroll_raw, Mapping):
        raise WorkspaceError(f"التمرير خريطة معرف→عدد: {scroll_raw!r}")
    scroll: dict = {}
    for key, value in scroll_raw.items():
        key_text = str(key).strip()
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise WorkspaceError(f"قيمة تمرير غير صالحة لـ {key_text!r}: {value!r}")
        scroll[key_text] = value
    return WorkspaceState(tabs=tabs, panels=panels, selection=selection, scroll=scroll)


def workspace_diff(before: WorkspaceState, after: WorkspaceState) -> dict:
    """فرق حالتين — قوائم مفروزة وحتمية."""
    if not isinstance(before, WorkspaceState) or not isinstance(after, WorkspaceState):
        raise WorkspaceError("المدخلات ليست حالتين")
    before_tabs, after_tabs = set(before.tabs), set(after.tabs)
    panels_changed = sorted(
        panel for panel in set(before.panels) | set(after.panels)
        if before.panels.get(panel) != after.panels.get(panel)
    )
    scroll_changed = sorted(
        key for key in set(before.scroll) | set(after.scroll)
        if before.scroll.get(key) != after.scroll.get(key)
    )
    return {
        "tabs_added": sorted(after_tabs - before_tabs),
        "tabs_removed": sorted(before_tabs - after_tabs),
        "panels_changed": panels_changed,
        "selection_changed": before.selection != after.selection,
        "scroll_changed": scroll_changed,
    }
