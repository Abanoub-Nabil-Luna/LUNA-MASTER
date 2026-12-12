# -*- coding: utf-8 -*-
"""ملخص يومي بدون موديل — يجمع مصادر محلية حقيقية في نص عربي جاهز للقراءة.

المبدأ: صفر تكلفة وصفر شبكة افتراضيًا؛ المصادر تُحقن من المستدعي، والغائب
يظهر كـ«غير متاح» — لا أرقام مخترعة أبدًا (سياسة الصدق).
"""
from __future__ import annotations

from datetime import datetime


def _fmt_list(items: list | None, label: str, empty_label: str) -> list[str]:
    lines: list[str] = []
    if items is None:
        lines.append(f'• {label}: غير متاح الآن.')
        return lines
    items = [str(i).strip() for i in items if str(i or '').strip()]
    if not items:
        lines.append(f'• {label}: {empty_label}')
        return lines
    lines.append(f'• {label}:')
    for i in items[:5]:
        lines.append(f'   - {i}')
    return lines


def build_briefing(*, weather: str | None = None, tasks: list | None = None,
                   events: list | None = None, notes: list | None = None,
                   now: datetime | None = None) -> dict:
    """يبني ملخص الصباح من مصادر محقونة فقط — بلا موديل وبلا شبكة افتراضيًا."""
    now = now or datetime.now()
    greeting = 'صباح الخير' if now.hour < 12 else ('مساء الخير' if now.hour >= 17 else 'نهارك سعيد')
    lines: list[str] = [f'{greeting} 👋', '']
    if weather is None or not str(weather).strip():
        lines.append('• الطقس: غير متاح الآن (اضبط تكامل الطقس أو اطلبه لاحقًا).')
    else:
        lines.append(f'• الطقس: {str(weather).strip()}')
    lines.extend(_fmt_list(tasks, 'مهام اليوم', 'مفيش مهام مسجلة 🎉'))
    lines.extend(_fmt_list(events, 'مواعيد النهاردة', 'مفيش مواعيد مسجلة'))
    lines.extend(_fmt_list(notes, 'ملاحظات من ذاكرتك', 'مفيش ملاحظات جديدة'))
    lines.append('')
    lines.append('دي خلاصة من مصادرك المحلية مباشرة — بدون أي توليد من نموذج.')
    text = '\n'.join(lines)
    return {
        'text': text,
        'items': {
            'weather': weather,
            'tasks': list(tasks or []),
            'events': list(events or []),
            'notes': list(notes or []),
        },
        'model_calls': 0,
    }


def format_reminder_tasks(items: list | None, limit: int = 12) -> list[str] | None:
    """يحوّل تذكيرات ProactiveEngine إلى أسطر مهام للبريفينج — بلا اختراع بيانات.

    القواعد: مدخلات غير متوقعة ترجع None (تظهر «غير متاح»)؛ التذكير بلا محتوى
    يُتجاهل؛ التاريخ يظهر بين قوسين فقط إن وُجد فعلًا.
    """
    if not isinstance(items, list):
        return None
    shown: list[str] = []
    for item in items[:max(1, int(limit))]:
        if not isinstance(item, dict):
            continue
        content = str(item.get('content', '') or '').strip()
        if not content:
            continue
        due = str(item.get('due', '') or '').strip()
        shown.append(f'[{due}] {content}' if due and due != 'None' else content)
    return shown
