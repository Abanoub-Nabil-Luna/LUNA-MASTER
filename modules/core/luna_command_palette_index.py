# -*- coding: utf-8 -*-
"""فهرس لوحة الأوامر (S-ADJ) — بحث أوامر بالبادئة والضباب.

لوحة الأوامر تحتاج بحثًا فوريًا؛ هذا الفهرس يسجل أوامر
(اسم، سياق، إجراء) ويبحث بالبادئة الحرفية أو ضباب بسيط
(مسافة تعديل ≤1) — حتمي بلا I/O.

العقد:
- الأمر: اسم (≥2)، إجراء غير فارغ، سياق اختياري (global).
- البحث: بادئة أولًا ثم ضباب (حرف محذوف/مبدل/مضاف ≤1) —
  نتائج البادئة تسبق الضباب، وكلها بترتيب الاسم.
- العتبة: 0=بادئة فقط، 1=ضباب، غير ذلك ⇒ خطأ.
- تكرار الاسم بنفس السياق ⇒ رفض صريح.
"""
from __future__ import annotations

__all__ = ["CommandPaletteIndex", "CommandEntry", "PaletteError", "MAX_COMMANDS"]


MAX_COMMANDS = 500


class PaletteError(ValueError):
    """فهرس أوامر تالف — رسائل عربية."""


def edit_distance_limited(source: str, target: str, limit: int) -> bool:
    """مسافة تعديل ≤ limit (Levenshtein مبكر التوقف)."""
    if abs(len(source) - len(target)) > limit:
        return False
    previous = list(range(len(target) + 1))
    for i, src_char in enumerate(source, start=1):
        current = [i]
        row_min = i
        for j, tgt_char in enumerate(target, start=1):
            cost = 0 if src_char == tgt_char else 1
            value = min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost)
            current.append(value)
            row_min = min(row_min, value)
        if row_min > limit:
            return False
        previous = current
    return previous[-1] <= limit


class CommandEntry:
    """أمر مسجل: اسم وإجراء وسياق."""

    __slots__ = ("name", "action", "context")

    def __init__(self, name: str, action: str, context: str) -> None:
        self.name = name
        self.action = action
        self.context = context

    def to_dict(self) -> "dict":
        return {"name": self.name, "action": self.action, "context": self.context}


class CommandPaletteIndex:
    """فهرس أوامر: تسجيل وبحث بادئة/ضباب — حتمي."""

    def __init__(self) -> None:
        self._entries: "list" = []
        self._index: "dict" = {}

    def register(self, name: object, action: object, context: object = "global") -> CommandEntry:
        """يسجل أمرًا — المكرر بنفس السياق يرفض."""
        name_text = " ".join(name.strip().split()) if isinstance(name, str) else ""
        if len(name_text) < 2:
            raise PaletteError(f"اسم الأمر قصير: {name!r}")
        if len(name_text) > 80:
            raise PaletteError(f"اسم الأمر طويل: {len(name_text)}")
        action_text = action.strip() if isinstance(action, str) else ""
        if not action_text:
            raise PaletteError(f"إجراء الأمر مطلوب: {action!r}")
        context_text = context.strip() if isinstance(context, str) else ""
        if not context_text:
            raise PaletteError("السياق مطلوب")
        if len(self._entries) >= MAX_COMMANDS:
            raise PaletteError(f"حد الأوامر {MAX_COMMANDS}")
        key = (context_text.lower(), name_text.lower())
        if key in self._index:
            raise PaletteError(f"أمر مكرر في «{context_text}»: {name_text}")
        entry = CommandEntry(name_text, action_text, context_text)
        self._entries.append(entry)
        self._index[key] = entry
        return entry

    def search(self, query: object, fuzzy: object = 1, context: object = None) -> "list":
        """يبحث: بادئة أولًا ثم ضباب ≤ عتبة — حتمي."""
        if not isinstance(query, str):
            raise PaletteError("الاستعلام سلسلة")
        needle = " ".join(query.strip().split()).lower()
        if not needle:
            raise PaletteError("استعلام فارغ")
        if not isinstance(fuzzy, int) or isinstance(fuzzy, bool) or not (0 <= fuzzy <= 2):
            raise PaletteError(f"عتبة الضباب بين 0 و2: {fuzzy!r}")
        pool = self._entries
        if context is not None:
            context_text = str(context).strip().lower()
            pool = [entry for entry in pool if entry.context.lower() == context_text]
        prefix_matches = [entry for entry in pool if entry.name.lower().startswith(needle)]
        if fuzzy == 0:
            return [entry.to_dict() for entry in sorted(prefix_matches, key=lambda e: e.name.lower())]
        prefix_names = {entry.name.lower() for entry in prefix_matches}
        fuzzy_matches = [
            entry for entry in pool
            if entry.name.lower() not in prefix_names
            and edit_distance_limited(needle, entry.name.lower(), fuzzy)
        ]
        result = sorted(prefix_matches, key=lambda e: e.name.lower()) \
            + sorted(fuzzy_matches, key=lambda e: e.name.lower())
        return [entry.to_dict() for entry in result]

    def commands(self) -> "list":
        return [entry.to_dict() for entry in self._entries]

    def count(self) -> int:
        return len(self._entries)
