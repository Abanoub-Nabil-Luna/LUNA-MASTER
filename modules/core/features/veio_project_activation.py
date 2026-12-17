# -*- coding: utf-8 -*-
"""تفعيل المشروع وربطه بالعقل المركزي (المرحلة 8) — منطق خالص بلا واجهة.

الفجوة (أمر التنفيذ — المرحلة 8): مخزن المشاريع وأدوات الوكلاء موجودة، لكن لا
توجد صفحة مشاريع في الواجهة، ولا تُضاف تعليمات المشروع المفتوح إلى رسالة
النظام تلقائيًا، والذاكرة تبقى عامة واحدة (لا عزل بمساحة ذاكرة لكل مشروع).

هذه الوحدة:
- `set_active_project` / `active_project_id`: حالة تفعيل واحدة في
  PARTIAL_FEATURES.state — مشروع واحد مفتوح في كل لحظة، وفكّ التفعيل لا يحذف
  أي بيانات.
- `project_prompt_block`: كتلة تعليمات المشروع المفتوح لرسالة النظام — من
  مخزن المشاريع الموجود مباشرة، وترجع نصًا فارغًا عند أي فشل (لا تعطل مسار
  الرسالة أبدًا)، وتذكر أن الذاكرة العامة تظل مشتركة.
- `project_summary_lines`: أسطر عرض لصفحة المشاريع (الاسم، الحالة، آخر نشاط،
  عدد المحادثات والمرفقات والروابط).
"""
from __future__ import annotations

from typing import Any

ACTIVE_PROJECT_KEY = "active_project_id"


def active_project_id(state: dict[str, Any] | None) -> str:
    try:
        return str((state or {}).get(ACTIVE_PROJECT_KEY, "") or "").strip()
    except Exception:
        return ""


def set_active_project(state: dict[str, Any], project_id: str | None,
                       *, save=None) -> str:
    """فعّل مشروعًا أو ألغِ التفعيل (None/'') — لا حذف ولا عزل ذاكرة."""
    value = str(project_id or "").strip()
    try:
        if value:
            state[ACTIVE_PROJECT_KEY] = value
        else:
            state.pop(ACTIVE_PROJECT_KEY, None)
        if save is not None:
            save()
    except Exception:
        return ""
    return value


def project_prompt_block(store: Any, project_id: str) -> str:
    """كتلة رسالة النظام للمشروع المفتوح — نص فارغ عند أي عائق، بلا استثناء."""
    pid = str(project_id or "").strip()
    if not pid or store is None:
        return ""
    try:
        data = store.get_project(pid)
    except Exception:
        return ""
    if not data or data.get("status") == "archived":
        return ""
    lines = [f"المشروع المفتوح حاليًا: {data.get('name', pid)} ({pid})"]
    description = str(data.get("description", "") or "").strip()
    if description:
        lines.append(f"وصفه: {description}")
    instructions = str(data.get("instructions", "") or "").strip()
    if instructions:
        lines.append(f"تعليمات المشروع (تلزمك داخل أعماله):\n{instructions}")
    conversations = list(data.get("conversation_ids", []) or [])
    if conversations:
        lines.append(f"محادثات مرتبطة به: {len(conversations)} (معرفاتها: {', '.join(conversations[:8])})")
    links = list(data.get("links", []) or [])
    if links:
        shown = "، ".join(str(row.get("url", "")) for row in links[:5])
        lines.append(f"مراجع المشروع: {shown}")
    lines.append("الذاكرة تظل عامة ومشتركة — استفد من معلومات أخرى ذات صلة وفق صلتها؛ ومحادثات هذا المشروع السابقة لها ذاكرة خاصة بمساحة المشروع عبر الجسر الموحد، والذاكرة العامة تبقى مشتركة بين كل المحادثات.")
    return "\n".join(lines)


def project_summary_lines(rows: list[dict], active_pid: str = "") -> list[str]:
    """أسطر عرض صادقة لصفحة المشاريع — بلا أقسام وهمية."""
    lines = []
    for row in rows:
        marker = "▸" if row.get("id") == active_pid else "•"
        status = "نشط" if row.get("status") == "active" else "مؤرشف"
        lines.append(
            f"{marker} {row.get('name', row.get('id', ''))} [{status}] — "
            f"محادثات: {len(row.get('conversation_ids', []) or [])}، "
            f"مرفقات: {len(row.get('attachments', []) or [])}، "
            f"روابط: {len(row.get('links', []) or [])}، "
            f"آخر فتح: {str(row.get('last_opened_at', '') or 'لم يُفتح بعد')}"
        )
    return lines


__all__ = [
    "ACTIVE_PROJECT_KEY", "active_project_id", "set_active_project",
    "project_prompt_block", "project_summary_lines",
]
