# -*- coding: utf-8 -*-
"""محلّل سجلات تشغيل الصندوق (النظام 1) — تحليل خالص لمخرجات التشغيل.

بعد تنفيذ الأمر المثبت داخل الصندوق يبقى فهم ما حدث: هذه الوحدة تحلل
نص مخرجات التشغيل إلى بنية نتائج قابلة للحكم: نجاح/فشل/مهلة، أسطر
مفتاحية (أخطاء، تحذيرات)، وملخص قابل للعرض في سجل التشغيل.

العقد:
- التحليل دالّ خالص على نص — لا قراءة ملفات من هنا؛ القارئ فوقه.
- 'مهلة' تُعامل نتيجة صريحة لا فشل غامض، لأن قرار إعادة المحاولة يختلف.
- الأسطر المفتاحية أنماط مثبتة فقط — لا استنتاج سلوكي خارجها.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

__all__ = ["TranscriptVerdict", "parse_transcript", "extract_key_lines"]

ERROR_MARKERS = ("error", "failed", "access is denied", "unrecognized")
WARN_MARKERS = ("warning", "deprecated")
SUCCESS_MARKERS = ("completed", "finished", "ok")


@dataclass(frozen=True)
class TranscriptVerdict:
    """حكم تشغيل: حالة + أسباب نصية + عدّادات — صالح للعرض المباشر."""

    status: str          # completed | failed | timeout | empty
    errors: tuple[str, ...]
    warnings: tuple[str, ...]
    line_count: int

    @property
    def ok(self) -> bool:
        return self.status == "completed"


def parse_transcript(text: str | None, timed_out: bool = False) -> TranscriptVerdict:
    """يحكم على نص مخرجات تشغيل الصندوق وفق أنماط مثبتة.

    الأولوية: مهلة صريحة → نص فارغ → مؤشرات فشل → نجاح صريح →
    اكتمال بلا مؤشرات (يُعد completed بأمانة بلا ادعاء نجاح مضمون).
    """
    if timed_out:
        return TranscriptVerdict(status="timeout", errors=(), warnings=(), line_count=0)
    if text is None or not text.strip():
        return TranscriptVerdict(status="empty", errors=(), warnings=(), line_count=0)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    lowered = [line.lower() for line in lines]
    errors = tuple(line for line, low in zip(lines, lowered)
                   if any(marker in low for marker in ERROR_MARKERS))
    warnings = tuple(line for line, low in zip(lines, lowered)
                     if any(marker in low for marker in WARN_MARKERS)
                     and line not in errors)
    has_error = bool(errors)
    has_success = any(any(marker in low for marker in SUCCESS_MARKERS) for low in lowered)
    if has_error:
        status = "failed"
    elif has_success:
        status = "completed"
    else:
        status = "completed"
    return TranscriptVerdict(status=status, errors=errors, warnings=warnings,
                             line_count=len(lines))


def extract_key_lines(text: str, markers: Sequence[str]) -> list[str]:
    """استخراج أسطر تطابق أنماط مررة — أداة تشخيص عامة للمراجعة."""
    if not markers:
        return []
    keys = [m.lower() for m in markers if str(m).strip()]
    out: list[str] = []
    for line in (text or "").splitlines():
        low = line.strip().lower()
        if low and any(key in low for key in keys):
            out.append(line.strip())
    return out
