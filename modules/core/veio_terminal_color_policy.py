# -*- coding: utf-8 -*-
"""سياسة ألوان الطرفية (S-ADJ) — رموز ANSI دلالية حتمية.

رسائل السجل تحتاج تمييزًا لونيًا؛ هذه السياسة تربط الدلالات
(خطأ/تحذير/معلومة/نجاح/تنقيح) برموز ANSI معلنة، تلف النص،
وتنظف الرموز القديمة — حتمية بلا ساعة ولا I/O.

العقد:
- الدلالات: error/warning/info/debug/success — غير معلن ⇒ خطأ.
- التمكين: enabled=False يعيد النص المجرد فقط.
- التنظيف: رموز ANSI قديمة (0x1b[…m) تُزال دائمًا قبل اللف.
- إعادة التعيين: \u001b[0m تلقائيًا بعد النص.
"""
from __future__ import annotations

__all__ = ["TerminalColorPolicy", "ColorError", "LEVELS", "ANSI_CODES", "ANSI_RESET"]


ANSI_RESET = "\u001b[0m"
ANSI_CODES = {
    "error": "\u001b[31m",
    "warning": "\u001b[33m",
    "info": "\u001b[36m",
    "debug": "\u001b[90m",
    "success": "\u001b[32m",
}
LEVELS = tuple(ANSI_CODES)


class ColorError(ValueError):
    """دلالة لون تالفة — رسائل عربية."""


class TerminalColorPolicy:
    """سياسة ألوان طرفية — حتمية."""

    def __init__(self, enabled: object = True) -> None:
        if not isinstance(enabled, bool):
            raise ColorError(f"enabled منطقي: {enabled!r}")
        self._enabled = enabled

    @property
    def enabled(self) -> bool:
        return self._enabled

    def set_enabled(self, enabled: object) -> "None":
        if not isinstance(enabled, bool):
            raise ColorError(f"enabled منطقي: {enabled!r}")
        self._enabled = enabled

    @staticmethod
    def strip_ansi(text: object) -> str:
        """يزيل رموز ANSI القديمة من نص — بلا فرضيات."""
        if not isinstance(text, str):
            raise ColorError(f"النص سلسلة: {text!r}")
        result = []
        index = 0
        length = len(text)
        while index < length:
            char = text[index]
            if char == "\u001b" and index + 1 < length and text[index + 1] == "[":
                end = text.find("m", index + 2)
                if end == -1:
                    break
                index = end + 1
                continue
            result.append(char)
            index += 1
        return "".join(result)

    def wrap(self, level: object, text: object) -> str:
        """يلف نصًا بدلالة لونية — تنظيف ثم لف ثم إعادة تعيين."""
        if not isinstance(level, str) or level.strip().lower() not in LEVELS:
            raise ColorError(f"دلالة غير معروفة: {level!r}")
        if not isinstance(text, str):
            raise ColorError(f"النص سلسلة: {text!r}")
        cleaned = self.strip_ansi(text)
        if not self._enabled:
            return cleaned
        code = ANSI_CODES[level.strip().lower()]
        return f"{code}{cleaned}{ANSI_RESET}"
