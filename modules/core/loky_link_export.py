# -*- coding: utf-8 -*-
"""تصدير بيانات الرفيق من الخادم المحلي.

تصدير نصي قابل للقراءة (CSV خفيف بترميز آمن) لسجل مزامنة
وإحصاءات، مع تمرير اختياري للحقول الحساسة (يُحجب افتراضيًا).
المستخدم يأخذ الملف بنفسه — لا رفع تلقائي.
"""

from __future__ import annotations

from dataclasses import dataclass

ALLOWED_REDACT_FIELDS = frozenset({"title", "body", "sender"})


@dataclass(frozen=True)
class ExportRow:
    """سطر تصدير: معرف، تاريخ، حدث، حقول اختيارية."""

    item_id: str
    date: str
    event: str
    fields: dict[str, str]

    def to_csv_line(self, redact: frozenset[str] = frozenset(ALLOWED_REDACT_FIELDS)) -> str:
        """سطر CSV بسيط: id,date,event,k1=v1;k2=v2 مع حجب الحساس."""
        safe_fields = {}
        for k, v in sorted(self.fields.items()):
            if k in redact:
                v = "***"
            safe_fields[k] = v.replace(";", ",").replace("\n", " ")
        ftext = ";".join("%s=%s" % (k, v) for k, v in safe_fields.items())
        return "%s,%s,%s,%s" % (
            _safe(self.item_id), _safe(self.date), _safe(self.event), ftext
        )


def _safe(s: str) -> str:
    """تنظيف قيمة CSV: بلا فواصل أسطر ولا فواصل علوية."""
    return s.replace(",", "،").replace("\n", " ").replace("\r", "")


class ExportBuilder:
    """يبني ملف تصدير كاملًا من صفوف، مع سطر رأس وعدّاد."""

    def __init__(self, redact_sensitive: bool = True) -> None:
        self._redact = redact_sensitive

    def build(self, rows: list[ExportRow]) -> str:
        if len(rows) > 50_000:
            raise ValueError("تصدير يتجاوز الحد الأقصى للصفوف")
        lines = ["id,date,event,fields"]
        for r in rows:
            if self._redact:
                lines.append(r.to_csv_line())
            else:
                lines.append(r.to_csv_line(frozenset()))
        return "\n".join(lines)

    @staticmethod
    def stats(rows: list[ExportRow]) -> dict[str, int]:
        """عدّ الأحداث حسب النوع."""
        out: dict[str, int] = {}
        for r in rows:
            out[r.event] = out.get(r.event, 0) + 1
        return dict(sorted(out.items()))
