# -*- coding: utf-8 -*-
"""تصدير إحصائيات استخدام محلية — النظام #21 (محلي فقط).

يجمع عدّادات (رسائل، مرفقات، أخطاء) ويصيغ CSV أو ملخصًا
عربيًا. لا يقرأ القرص ولا الشبكة — إدخال ممرر فقط.
"""

from __future__ import annotations

import csv
import io
from typing import Any, Dict, List


def aggregate_daily(events: List[Dict[str, Any]]) -> Dict[str, Dict[str, int]]:
    """تجميع أحداث باليوم: {"YYYY-MM-DD": {"messages": n, "attachments": n, "errors": n}}.

    الأحداث ذات التاريخ غير الصالح تُهمَل.
    """
    out: Dict[str, Dict[str, int]] = {}
    for ev in events:
        day = ev.get("day")
        if not isinstance(day, str) or len(day) != 10 or day[4] != "-" or day[7] != "-":
            continue
        kind = ev.get("kind")
        if kind not in ("messages", "attachments", "errors"):
            continue
        row = out.setdefault(day, {"messages": 0, "attachments": 0, "errors": 0})
        row[kind] += 1
    return dict(sorted(out.items()))


def to_csv(daily: Dict[str, Dict[str, int]]) -> str:
    """صياغة CSV بعنوان أعمدة عربي-إنجليزي ثابت."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["day", "messages", "attachments", "errors"])
    for day in sorted(daily):
        row = daily[day]
        writer.writerow([day, row.get("messages", 0), row.get("attachments", 0),
                         row.get("errors", 0)])
    return buf.getvalue()


def arabic_summary(daily: Dict[str, Dict[str, int]]) -> str:
    """ملخص عربي قصير: أفضل يوم وأجماليات."""
    total_m = sum(r.get("messages", 0) for r in daily.values())
    total_a = sum(r.get("attachments", 0) for r in daily.values())
    total_e = sum(r.get("errors", 0) for r in daily.values())
    best_day, best_v = "لا يوجد", 0
    for day, row in daily.items():
        v = row.get("messages", 0)
        if v > best_v:
            best_day, best_v = day, v
    lines = [
        "أجمالي الرسائل: " + str(total_m),
        "أجمالي المرفقات: " + str(total_a),
        "أجمالي الأخطاء: " + str(total_e),
        "أكثر يوم نشاطًا: " + best_day,
    ]
    return "\n".join(lines)


def merge_daily(target: Dict[str, Dict[str, int]],
                other: Dict[str, Dict[str, int]]) -> Dict[str, Dict[str, int]]:
    """دمج يومين من مجموعات مختلفة جمعًا، دون تعديل الأصل الكامل."""
    merged = {d: dict(r) for d, r in target.items()}
    for day, row in other.items():
        dst = merged.setdefault(day, {"messages": 0, "attachments": 0, "errors": 0})
        for k, v in row.items():
            dst[k] = dst.get(k, 0) + v
    return merged
