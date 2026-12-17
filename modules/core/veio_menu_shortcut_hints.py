# -*- coding: utf-8 -*-
"""تلميحات اختصارات القوائم (S-ADJ) — ملصق + مسافة جدولة.

القوائم تعرض الاختصار بجانب العنصر؛ هذه الوحدة تُلحق تلميحًا
مطبَّعًا (Ctrl+O) بملصق عبر فاصل جدولة، تمنع التكرار، وتدعم
الإخفاء — حتمية بلا I/O.

العقد:
- التلميح: تركيبة مفاتيح مطبّعة (معدلات بترتيب ثابت) أو None.
- التنسيق: {label}\t{hint}؛ بلا تلميح ⇒ الملصق وحده.
- التكرار: نفس التلميح لعنصرين ⇒ خطأ صريح (الاختصار وحيد).
- المخفي hidden لا يُعرض ولا يُحسب ضمن الظاهر.
"""
from __future__ import annotations

__all__ = ["MenuShortcutHints", "HintsError", "MODIFIERS", "normalize_combo"]


MODIFIERS = ("ctrl", "alt", "shift", "meta")


class HintsError(ValueError):
    """تلميح قائمة تالف — رسائل عربية."""


def normalize_combo(keys: object) -> str:
    """يطبّع تركيبة: معدلات بترتيب ثابت + مفتاح رئيسي واحد."""
    if isinstance(keys, str):
        parts = [part.strip().lower() for part in keys.split("+")]
    elif isinstance(keys, (list, tuple)):
        parts = [str(part).strip().lower() for part in keys]
    else:
        raise HintsError(f"تركيبة غير مفهومة: {keys!r}")
    parts = [part for part in parts if part]
    if not parts:
        raise HintsError("تركيبة فارغة")
    mods = [mod for mod in MODIFIERS if mod in parts]
    rest = [part for part in parts if part not in MODIFIERS]
    if len(rest) != 1:
        raise HintsError(f"مفتاح رئيسي واحد مطلوب: {rest!r}")
    return "+".join(mods + rest)


class MenuShortcutHints:
    """ملصقات قوائم مع تلميحات اختصار — حتمية."""

    def __init__(self) -> None:
        self._entries: "list" = []
        self._hints_used: "dict" = {}

    def add(self, label: object, shortcut: object = None,
            hidden: object = False) -> "None":
        """يضيف عنصر قائمة — تلميح مكرر يرفض."""
        if not isinstance(label, str) or not label.strip():
            raise HintsError(f"ملصق العنصر مطلوب: {label!r}")
        if "\t" in label:
            raise HintsError("الملصق لا يحمل فاصل جدولة مسبقًا")
        if len(label) > 60:
            raise HintsError(f"الملصق أطول من 60: {len(label)}")
        if not isinstance(hidden, bool):
            raise HintsError(f"hidden منطقي: {hidden!r}")
        hint = None
        if shortcut is not None:
            hint = normalize_combo(shortcut)
            owner = self._hints_used.get(hint)
            if owner is not None:
                raise HintsError(f"التلميح {hint} مستخدم مسبقًا في «{owner}»")
            self._hints_used[hint] = label.strip()
        self._entries.append({"label": label.strip(), "hint": hint, "hidden": hidden})

    def render(self, tab: object = "\t") -> "list":
        """يصيّر العناصر الظاهرة: ملصق + فاصل جدولة + تلميح."""
        if not isinstance(tab, str) or not tab or len(tab) > 4:
            raise HintsError(f"فاصل غير صالح: {tab!r}")
        rendered = []
        for entry in self._entries:
            if entry["hidden"]:
                continue
            text = entry["label"]
            if entry["hint"]:
                text = f"{text}{tab}{entry['hint']}"
            rendered.append(text)
        return rendered

    def shortcuts(self) -> "dict":
        """خريطة التلميحات الموزعة: تلميح ⇒ ملصق."""
        return dict(self._hints_used)

    def count(self, visible_only: object = False) -> int:
        if not isinstance(visible_only, bool):
            raise HintsError("visible_only منطقي")
        if visible_only:
            return sum(1 for entry in self._entries if not entry["hidden"])
        return len(self._entries)
