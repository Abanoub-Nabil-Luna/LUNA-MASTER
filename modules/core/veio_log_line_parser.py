# -*- coding: utf-8 -*-
"""محلل أسطر السجل (S-ADJ) — تحليل أسطر بصيغة موحدة للتصفية.

سجلات الجهاز تصل أسطرًا بصيغة: [مستوى] طابع — رسالة؛ هذا المحلل
يفكك السطور، يصنف المستويات، يتصفية بالحد الأدنى، ويحصي التالف
بدل أن ينهار — حتمي وبلا I/O.

العقد:
- الصيغة المقبولة: LEVEL ts message — المستوى ∈ {DEBUG, INFO, WARN, ERROR}.
- سطر لا يطابق الصيغة ⇒ مصنف تالف مع نصه (لا صمت ولا انهيار).
- التصفية: keep_at_or_above يبقي المستويات من حد معين وأعلى بالترتيب.
- التقرير: أسطر محللة + عدّ لكل مستوى + عدّ التالف — الترتيب محفوظ.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from modules.core.veio_event_query import parse_ts

__all__ = ["LogLine", "LogStats", "parse_log_lines", "filter_by_level", "LEVEL_ORDER"]

LEVEL_ORDER = {"DEBUG": 0, "INFO": 1, "WARN": 2, "ERROR": 3}
_LINE_RE = re.compile(r"^(DEBUG|INFO|WARN|ERROR)\s+(\S+)\s+(.+)$")


class LogLine:
    """سطر محلل: المستوى + الطابع + الرسالة (تالف ممكن)."""

    __slots__ = ("level", "ts", "message", "raw", "valid")

    def __init__(self, level: str, ts: str, message: str, raw: str, valid: bool) -> None:
        self.level = level
        self.ts = ts
        self.message = message
        self.raw = raw
        self.valid = valid

    def to_dict(self) -> "dict":
        return {"level": self.level, "ts": self.ts, "message": self.message,
                "valid": self.valid}


@dataclass(frozen=True)
class LogStats:
    """إحصاء دفعة سجل: عدادات لكل مستوى + تالف."""

    total: int
    parsed: int
    invalid: int
    by_level: "dict"


def parse_log_lines(lines: Iterable) -> "list":
    """يفكك أسطر سجل بالترتيب — التالف يُعلَّم ولا يُرمى."""
    parsed: "list" = []
    for raw in lines:
        text = str(raw).rstrip()
        match = _LINE_RE.match(text)
        if not match:
            parsed.append(LogLine("", "", "", text, False))
            continue
        level, ts, message = match.groups()
        stamp = parse_ts(ts)
        parsed.append(LogLine(level, ts, message.strip(), text, stamp is not None))
    return parsed


def filter_by_level(lines: "list", minimum: str) -> "list":
    """يبقي الأسطر من مستوى حدّي وأعلى — حد غير معروف يرفض مبكرًا."""
    if minimum not in LEVEL_ORDER:
        raise ValueError(f"مستوى حدّي غير معروف: {minimum!r}")
    threshold = LEVEL_ORDER[minimum]
    kept: "list" = []
    for line in lines:
        if not isinstance(line, LogLine):
            raise ValueError("المدخل ليس LogLine")
        if line.valid and LEVEL_ORDER.get(line.level, -1) >= threshold:
            kept.append(line)
    return kept


def summarize(lines: "list") -> LogStats:
    """إحصاء دفعة — حتمي بالترتيب."""
    by_level: "dict" = {level: 0 for level in ("DEBUG", "INFO", "WARN", "ERROR")}
    invalid = 0
    parsed_count = 0
    for line in lines:
        if not isinstance(line, LogLine):
            raise ValueError("المدخل ليس LogLine")
        if line.valid:
            parsed_count += 1
            by_level[line.level] += 1
        else:
            invalid += 1
    return LogStats(total=len(lines), parsed=parsed_count,
                    invalid=invalid, by_level=by_level)
