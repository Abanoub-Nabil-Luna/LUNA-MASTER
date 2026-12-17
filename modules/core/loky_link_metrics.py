# -*- coding: utf-8 -*-
"""مقاييس استخدام الرفيق (companion metrics).

تجمع عدادات يومية مجهولة الهوية: كم رسالة/صوت/مرفق/إشعار كل يوم،
وحجم البايتات المرسلة. بلا محتوى رسائل أبدًا — مفاتيح مغلقة فقط.

التخزين: JSONL سطر لكل يوم/جهاز، كتابة ذرية (‎.part ثم os.replace)،
دوران بالأيام.
"""

from __future__ import annotations

import json
import os
import tempfile
import time
from typing import Any, Dict, List, Optional

MAX_DAYS_KEPT = 90

# مفاتيح العدادات المغلقة — ما عداها يرفض عند التسجيل.
COUNTER_KEYS = (
    "messages", "voice_notes", "attachments", "notifications", "bytes_sent", "errors",
)


def _day_key(ts: float) -> str:
    return time.strftime("%Y-%m-%d", time.localtime(ts))


class CompanionMetrics:
    """سجل مقاييس يومي. الاسم الأقصى للجهاز 64 خانة (معرف تقني، لا نص مستخدم)."""

    def __init__(self, path: str, now=time.time):
        self.path = path
        self._now = now

    # ---------- الكتابة ----------

    def record(self, device_id: str, counter: str, amount: int = 1) -> Dict[str, Any]:
        """يسجل مبلغًا على عداد لجهاز اليوم. يعيد السطر المحدّث."""
        if not isinstance(device_id, str) or not device_id.strip():
            return {"ok": False, "error": "معرف جهاز غير صالح"}
        if len(device_id) > 64:
            return {"ok": False, "error": "معرف جهاز أطول من الحد"}
        if counter not in COUNTER_KEYS:
            return {"ok": False, "error": "عداد غير معروف: مفاتيح مغلقة فقط"}
        try:
            amount = int(amount)
        except (TypeError, ValueError):
            return {"ok": False, "error": "المبلغ يجب أن يكون عددًا"}
        if amount <= 0:
            return {"ok": False, "error": "المبلغ يجب أن يكون موجبًا"}

        day = _day_key(self._now())
        entry = self._load_day(device_id, day)
        if entry is None:
            entry = {"day": day, "device_id": device_id,
                     "counters": {k: 0 for k in COUNTER_KEYS}}
        entry["counters"][counter] += amount
        self._rewrite(device_id, entry)
        return {"ok": True, "day": day, "counters": entry["counters"]}

    # ---------- القراءة ----------

    def summary(self, device_id: Optional[str] = None, days: int = 7) -> Dict[str, Any]:
        """ملخص آخر أيام — اختياريًا لجهاز واحد. بلا محتوى، عدادات فقط."""
        if days < 1:
            days = 1
        if days > MAX_DAYS_KEPT:
            days = MAX_DAYS_KEPT
        rows = self._read_all()
        if device_id is not None:
            rows = [r for r in rows if r.get("device_id") == device_id]
        rows.sort(key=lambda r: r.get("day", ""), reverse=True)
        rows = rows[:days]
        return {"ok": True, "days": len(rows), "rows": rows}

    def totals(self, device_id: Optional[str] = None) -> Dict[str, int]:
        """مجاميع كل الأيام المتاحة."""
        rows = self._read_all()
        if device_id is not None:
            rows = [r for r in rows if r.get("device_id") == device_id]
        totals = {k: 0 for k in COUNTER_KEYS}
        for r in rows:
            for k in COUNTER_KEYS:
                totals[k] += int(r.get("counters", {}).get(k, 0) or 0)
        return totals

    # ---------- الصيانة ----------

    def prune(self, keep_days: int = MAX_DAYS_KEPT) -> int:
        """يحذف أيامًا أقدم من keep_days. يعيد عدد الأسطر المحذوفة."""
        rows = self._read_all()
        if not rows:
            return 0
        rows.sort(key=lambda r: r.get("day", ""), reverse=True)
        keep = rows[:max(1, keep_days)]
        dropped = len(rows) - len(keep)
        if dropped > 0:
            self._write_all(keep)
        return dropped

    # ---------- الداخلية ----------

    def _read_all(self) -> List[Dict[str, Any]]:
        if not os.path.isfile(self.path):
            return []
        out: List[Dict[str, Any]] = []
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        item = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(item, dict) and "day" in item:
                        out.append(item)
        except OSError:
            return []
        return out

    def _write_all(self, rows: List[Dict[str, Any]]) -> None:
        d = os.path.dirname(self.path)
        if d:
            os.makedirs(d, exist_ok=True)
        tmp = self.path + ".part"
        with open(tmp, "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
        os.replace(tmp, self.path)

    def _load_day(self, device_id: str, day: str) -> Optional[Dict[str, Any]]:
        for r in self._read_all():
            if r.get("day") == day and r.get("device_id") == device_id:
                return r
        return None

    def _rewrite(self, device_id: str, entry: Dict[str, Any]) -> None:
        rows = [r for r in self._read_all()
                if not (r.get("day") == entry["day"] and r.get("device_id") == device_id)]
        rows.append(entry)
        rows.sort(key=lambda r: (r.get("day", ""), r.get("device_id", "")))
        self._write_all(rows)


def default_metrics_path(root_dir: str) -> str:
    return os.path.join(root_dir, "data", "link", "companion_metrics.jsonl")
