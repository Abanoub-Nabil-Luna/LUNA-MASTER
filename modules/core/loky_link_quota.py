# -*- coding: utf-8 -*-
"""حصص الاستخدام اليومية للرفيق (companion quota).

تحمي الخادم والجهاز من القصف: حد رسائل/صوت/مرفقات/إشعارات لكل جهاز
في اليوم. الفشل مغلق: تجاوز الحد يرفض قبل أي كتابة للقرص.

الحصة تستند إلى سجل المقاييس (loky_link_metrics) إن وُجد، أو عدّ
داخلي خاص بها. بلا شبكة وبلا أسرار.
"""

from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, Optional

# الحصص الافتراضية اليومية لكل جهاز — مطابقة فلسفة حدود النظام.
DEFAULT_DAILY_QUOTA = {
    "messages": 500,
    "voice_notes": 100,
    "attachments": 200,
    "notifications": 1000,
    "bytes_sent": 200 * 1024 * 1024,  # 200MB يوميًا
}

_QUOTA_KEYS = tuple(DEFAULT_DAILY_QUOTA.keys())


class CompanionQuota:
    """حصص يومية لكل جهاز. التخزين JSONL سطر لكل يوم/جهاز."""

    def __init__(self, path: str, quotas: Optional[Dict[str, int]] = None, now=time.time):
        self.path = path
        self.quotas = dict(DEFAULT_DAILY_QUOTA)
        if quotas:
            for k, v in quotas.items():
                if k in _QUOTA_KEYS and isinstance(v, int) and v > 0:
                    self.quotas[k] = v
        self._now = now

    # ---------- القرار ----------

    def check(self, device_id: str, counter: str, amount: int = 1) -> Dict[str, Any]:
        """قرار: هل يسمح بسحب amount من عداد counter لجهاز اليوم؟

        يعيد {"allowed": bool, "reason": str, "remaining": int}.
        لا يكتب شيئًا — القرار منفصل عن السحب.
        """
        problem = self._validate(device_id, counter, amount)
        if problem:
            return {"allowed": False, "reason": problem, "remaining": 0}
        used = self._used_today(device_id, counter)
        limit = self.quotas[counter]
        remaining = max(0, limit - used)
        if used + amount > limit:
            return {
                "allowed": False,
                "reason": "تجاوزت الحصة اليومية لـ" + counter + " (الحد: " + str(limit) + ")",
                "remaining": remaining,
            }
        return {"allowed": True, "reason": "داخل الحصة", "remaining": remaining - amount}

    def consume(self, device_id: str, counter: str, amount: int = 1) -> Dict[str, Any]:
        """يحجز المبلغ إن سمح القرار. ذري: قراءة ثم كتابة بملف مؤقت."""
        decision = self.check(device_id, counter, amount)
        if not decision["allowed"]:
            return decision
        day = self._day()
        entry = self._load_entry(device_id, day) or {
            "day": day, "device_id": device_id, "used": {k: 0 for k in _QUOTA_KEYS}
        }
        entry["used"][counter] += amount
        self._write_entry(entry)
        remaining = max(0, self.quotas[counter] - entry["used"][counter])
        return {"allowed": True, "reason": "محجوز", "remaining": remaining}

    def status(self, device_id: str) -> Dict[str, Any]:
        """حالة كل الحصص لجهاز اليوم — للعرض في التشخيص."""
        day = self._day()
        entry = self._load_entry(device_id, day)
        used = entry["used"] if entry else {k: 0 for k in _QUOTA_KEYS}
        out = {}
        for k in _QUOTA_KEYS:
            out[k] = {
                "used": used.get(k, 0),
                "limit": self.quotas[k],
                "remaining": max(0, self.quotas[k] - used.get(k, 0)),
            }
        return {"day": day, "quotas": out}

    def reset_day(self, device_id: str) -> bool:
        """يصفّر استخدام جهاز اليوم (أداة تشخيص للمالك)."""
        day = self._day()
        entry = self._load_entry(device_id, day)
        if entry is None:
            return False
        entry["used"] = {k: 0 for k in _QUOTA_KEYS}
        self._write_entry(entry)
        return True

    # ---------- الداخلية ----------

    def _validate(self, device_id: str, counter: str, amount: int) -> Optional[str]:
        if not isinstance(device_id, str) or not device_id.strip():
            return "معرف جهاز غير صالح"
        if len(device_id) > 64:
            return "معرف جهاز أطول من الحد"
        if counter not in _QUOTA_KEYS:
            return "عداد غير معروف — مفاتيح مغلقة فقط"
        if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
            return "المبلغ يجب أن يكون عددًا موجبًا"
        return None

    def _day(self) -> str:
        return time.strftime("%Y-%m-%d", time.localtime(self._now()))

    def _read_all(self) -> list:
        if not os.path.isfile(self.path):
            return []
        out = []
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

    def _load_entry(self, device_id: str, day: str) -> Optional[Dict[str, Any]]:
        for r in self._read_all():
            if r.get("day") == day and r.get("device_id") == device_id:
                return r
        return None

    def _write_entry(self, entry: Dict[str, Any]) -> None:
        rows = [r for r in self._read_all()
                if not (r.get("day") == entry["day"] and r.get("device_id") == entry["device_id"])]
        rows.append(entry)
        rows.sort(key=lambda r: (r.get("day", ""), r.get("device_id", "")))
        d = os.path.dirname(self.path)
        if d:
            os.makedirs(d, exist_ok=True)
        tmp = self.path + ".part"
        with open(tmp, "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
        os.replace(tmp, self.path)

    def _used_today(self, device_id: str, counter: str) -> int:
        entry = self._load_entry(device_id, self._day())
        if not entry:
            return 0
        try:
            return int(entry.get("used", {}).get(counter, 0))
        except (TypeError, ValueError):
            return 0


def default_quota_path(root_dir: str) -> str:
    return os.path.join(root_dir, "data", "link", "companion_quota.jsonl")
