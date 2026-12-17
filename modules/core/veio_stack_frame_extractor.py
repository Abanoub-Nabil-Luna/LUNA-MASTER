# -*- coding: utf-8 -*-
"""مستخرج أطر التكدس (S-ADJ) — تحليل Traceback نصي إلى أطر.

الأخطاء تصل نصوص traceback؛ هذا المستخرج يفكك الأسطر إلى أطر
(ملف، سطر، دالة) مع سطر الكود وسطر الاستثناء النهائي، ويحصي
الأطر العميقة — حتمي وبلا I/O.

العقد:
- يفهم سطر File "path", line N, in func وسطر الاستثناء الأخير Exc: msg.
- أطر بالمسارات مطلقة أو نسبية — لا يعدّل المسارات.
- نص بلا أطر ولا استثناء ⇒ خطأ صريح (لا تقرير فارغ صامت).
- الأطر بالترتيب من الخارج إلى الداخل كما وردت.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

__all__ = ["TraceError", "StackFrame", "parse_traceback", "MAX_FRAMES"]

MAX_FRAMES = 200

_FRAME_RE = re.compile(r'\s+File "([^"]+)", line (\d+), in (.+)$')
_EXC_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_.]*(?:Error|Exception|Warning|Interrupt))(?::\s*(.*))?$")
_CODE_RE = re.compile(r"^\s{8,}(\S.*)$")


class TraceError(ValueError):
    """Traceback غير قابل للتحليل — رسائل عربية."""


@dataclass(frozen=True)
class StackFrame:
    """إطار تكدس: ملف + سطر + دالة + سطر كود اختياري."""

    file: str
    line: int
    function: str
    code: str

    def to_dict(self) -> "dict":
        return {"file": self.file, "line": self.line,
                "function": self.function, "code": self.code}


def parse_traceback(text: str) -> "dict":
    """يحلل نص traceback كاملًا — أطر + استثناء نهائي."""
    if not isinstance(text, str) or not text.strip():
        raise TraceError("النص مطلوب غير فارغ")
    frames: "list" = []
    exception_type = ""
    exception_message = ""
    pending_code = ""
    for raw in text.split("\n"):
        frame_match = _FRAME_RE.match(raw)
        if frame_match:
            if len(frames) >= MAX_FRAMES:
                raise TraceError(f"عدد الأطر يتجاوز {MAX_FRAMES}")
            frames.append(StackFrame(
                file=frame_match.group(1),
                line=int(frame_match.group(2)),
                function=frame_match.group(3).strip(),
                code="",
            ))
            pending_code = "pending"
            continue
        if pending_code == "pending":
            code_match = _CODE_RE.match(raw)
            if code_match and frames:
                last = frames[-1]
                frames[-1] = StackFrame(file=last.file, line=last.line,
                                        function=last.function, code=code_match.group(1))
            pending_code = "done"
            continue
        exc_match = _EXC_RE.match(raw.strip())
        if exc_match:
            exception_type = exc_match.group(1)
            exception_message = (exc_match.group(2) or "").strip()
    if not frames and not exception_type:
        raise TraceError("النص لا يحوي أطرًا ولا استثناء")
    return {
        "frames": [frame.to_dict() for frame in frames],
        "frame_count": len(frames),
        "exception_type": exception_type,
        "exception_message": exception_message,
        "deepest": frames[-1].to_dict() if frames else None,
    }


def top_functions(frames: "list", limit: int = 3) -> "list":
    """أكثر الدوال تكرارًا في الأطر — حتمي: العدد ثم الاسم."""
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
        raise TraceError(f"الحد غير صالح: {limit!r}")
    counts: "dict" = {}
    for frame in frames:
        if not isinstance(frame, StackFrame):
            raise TraceError("المدخل ليس إطارًا")
        counts[frame.function] = counts.get(frame.function, 0) + 1
    ordered = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))
    return [name for name, _ in ordered[:limit]]
