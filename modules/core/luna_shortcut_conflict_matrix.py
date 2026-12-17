# -*- coding: utf-8 -*-
"""مصفوفة تعارض الاختصارات (S-ADJ) — كشف تعارضات لوحة المفاتيح.

الاختصارات الكثيفة تتعارض؛ هذه المصفوفة تسجل ربط (مفاتيح، سياق)
بأمر، وتكشف التعارض داخل نفس السياق أو عبر عام/خاص — بلا ساعة
ولا I/O.

العقد:
- الربط: مفاتيح (مطبّعة: مسافات⇒+، ترتيب mod أولًا)، سياق (عام افتراضيًا)، أمر.
- تعارض داخل نفس السياق ⇒ رفض صريح.
- خاص يغطي عام في نفس السياق الأب ⇒ مسموح لكن يُبلَّغ.
- غير مفهوم ⇒ خطأ.
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["ShortcutConflictMatrix", "Binding", "ShortcutError", "MODIFIERS", "normalize_combo"]

MODIFIERS = ("ctrl", "alt", "shift", "meta")


class ShortcutError(ValueError):
    """اختصار غير صالح — رسائل عربية."""


def normalize_combo(keys: object) -> str:
    """يطبّع تركيبة مفاتيح: mod بترتيب ثابت، المفتاح الأخير، +فاصل."""
    if isinstance(keys, str):
        parts = [part.strip().lower() for part in keys.split("+")]
    elif isinstance(keys, (list, tuple)):
        parts = [str(part).strip().lower() for part in keys]
    else:
        raise ShortcutError(f"تركيبة غير مفهومة: {keys!r}")
    parts = [part for part in parts if part]
    if not parts:
        raise ShortcutError("تركيبة فارغة")
    mods = [mod for mod in MODIFIERS if mod in parts]
    rest = [part for part in parts if part not in MODIFIERS]
    if len(rest) != 1:
        raise ShortcutError(f"مفتاح رئيسي واحد مطلوب، وجد {len(rest)}")
    return "+".join(mods + rest)


@dataclass(frozen=True)
class Binding:
    """ربط مفتاح بأمر: مُطبَّع، سياق، عام/خاص."""

    combo: str
    context: str
    command: str
    is_global: bool

    def to_dict(self) -> "dict":
        return {"combo": self.combo, "context": self.context,
                "command": self.command, "global": self.is_global}


class ShortcutConflictMatrix:
    """مصفوفة اختصارات: تسجيل وكشف تعارض — حتمية."""

    def __init__(self) -> None:
        self._bindings: "list" = []
        self._index: "dict" = {}

    def register(self, keys: object, command: object, context: object = "global") -> Binding:
        """يسجل ربطًا — التعارض الحرفي يرفض."""
        if not isinstance(command, str) or not command.strip():
            raise ShortcutError("اسم الأمر مطلوب")
        context_text = str(context).strip() if isinstance(context, str) else ""
        if not context_text:
            raise ShortcutError("السياق مطلوب")
        combo = normalize_combo(keys)
        is_global = context_text == "global"
        existing = self._index.get((context_text, combo))
        if existing is not None:
            raise ShortcutError(
                f"تعارض: {combo} في «{context_text}» محجوز لـ {existing.command}")
        binding = Binding(combo, context_text, command.strip(), is_global)
        self._bindings.append(binding)
        self._index[(context_text, combo)] = binding
        return binding

    def lookup(self, keys: object, context: object = "global") -> "dict":
        """يجد الأمر: سياق محدد أولًا ثم العام — غائب⇒None."""
        context_text = str(context).strip() if isinstance(context, str) else ""
        combo = normalize_combo(keys)
        specific = self._index.get((context_text, combo))
        if specific is not None:
            return specific.to_dict()
        if context_text != "global":
            general = self._index.get(("global", combo))
            if general is not None:
                result = general.to_dict()
                result["inherited_from"] = "global"
                return result
        return None

    def conflicts(self) -> "list":
        """أزواج تعارض دلالي: نفس المفاتيح عبر سياقات مختلفة."""
        by_combo: "dict" = {}
        for binding in self._bindings:
            by_combo.setdefault(binding.combo, []).append(binding)
        pairs = []
        for combo, group in sorted(by_combo.items()):
            if len(group) < 2:
                continue
            for i in range(len(group)):
                for j in range(i + 1, len(group)):
                    pairs.append({"combo": combo,
                                  "a": group[i].to_dict(),
                                  "b": group[j].to_dict()})
        return pairs

    def bindings(self) -> "list":
        return [binding.to_dict() for binding in self._bindings]
