# -*- coding: utf-8 -*-
"""تقارير بطارية الرفيق وسياسة الخفض (نظام #21) — بلا شبكة.

الجهاز يرسل حالة بطاريته مع كل مزامنة (نسبة، شاحن، وضع توفير). الخادم
يحفظ لقطة أخيرة لكل جهاز ويحسب "مستوى حرية" المزامنة الذي يعلنه للجهاز
في رد المزامنة — فيبقى القرار متسقًا من الطرفين ولا يزاحم الخادم جهازًا
متعبًا.

القواعد (نفس عتبات العميل في SyncScheduler/BatteryAwareThrottle):
- شاحن موصول → حرية كاملة.
- وضع توفير → خنق قوي (فترة ×4).
- بطارية ≤ 25% بلا شاحن → خنق (فترة ×3) وتقليل حجم الدفعة.
- بطارية < 10% بلا شاحن → صمت كامل (لا مزامنة خلفية).

الصدق: مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
التشغيل: python -m pytest tests/test_loky_link_battery.py -q
"""
from __future__ import annotations

import datetime
import json
import os
from pathlib import Path
import re
import threading

MAX_DEVICES = 64

_INTERVAL_BY_LEVEL = {
    "full": 5 * 60,
    "throttled": 15 * 60,
    "heavy": 20 * 60,
    "silence": 0,
}
_CHUNK_BY_LEVEL = {
    "full": 512 * 1024,
    "throttled": 128 * 1024,
    "heavy": 64 * 1024,
    "silence": 0,
}


class BatteryReportError(Exception):
    """رفض تقرير بطارية بأسباب عربية واضحة."""


def classify(percent: int, charging: bool, power_saver: bool) -> str:
    """مستوى حرية المزامنة من حالة البطارية (دالة نقية)."""
    percent = _validate_percent(percent)
    if charging:
        return "full"
    if power_saver:
        return "heavy"
    if percent < 10:
        return "silence"
    if percent <= 25:
        return "throttled"
    return "full"


def interval_seconds(level: str) -> int:
    """الفترة المقترحة للمزامنة التالية بالمستوى."""
    if level not in _INTERVAL_BY_LEVEL:
        raise BatteryReportError("مستوى غير معروف: " + str(level)[:20])
    return _INTERVAL_BY_LEVEL[level]


def chunk_bytes(level: str) -> int:
    """حجم الدفعة المسموح بها بالمستوى."""
    if level not in _CHUNK_BY_LEVEL:
        raise BatteryReportError("مستوى غير معروف: " + str(level)[:20])
    return _CHUNK_BY_LEVEL[level]


class CompanionBatteryRegistry:
    """آخر لقطة بطارية لكل جهاز (الذاكرة + ملف JSON صغير)."""

    def __init__(self, base_dir, max_devices: int = MAX_DEVICES) -> None:
        if not 1 <= int(max_devices) <= 256:
            raise ValueError("سعة الأجهزة بين 1 و 256.")
        self.base = Path(base_dir)
        self.file = self.base / "companion-battery.json"
        self.max_devices = int(max_devices)
        self._lock = threading.Lock()
        self.base.mkdir(parents=True, exist_ok=True)

    def update(self, device_id: str, percent: int, charging: bool, power_saver: bool) -> dict:
        """تسجيل لقطة بطارية لجهاز — يعيد مستوى الحرية المحسوب."""
        safe_id = str(device_id or "").strip()
        if not re.fullmatch(r"[0-9A-Za-z_-]{1,64}", safe_id):
            raise BatteryReportError("معرّف جهاز غير صالح.")
        level = classify(percent, bool(charging), bool(power_saver))
        row = {
            "device_id": safe_id,
            "percent": _validate_percent(percent),
            "charging": bool(charging),
            "power_saver": bool(power_saver),
            "level": level,
            "at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
        with self._lock:
            data = self._read_locked()
            data[safe_id] = row
            while len(data) > self.max_devices:
                oldest_key = min(data, key=lambda key: data[key].get("at", ""))
                data.pop(oldest_key)
            self._write_locked(data)
        return dict(row)

    def get(self, device_id: str) -> dict | None:
        safe_id = str(device_id or "").strip()
        return self._read_locked().get(safe_id)

    def policy_for(self, device_id: str) -> dict:
        """قرار مزامنة جاهز للجهاز (مستوى + فترة + دفعة)."""
        row = self.get(device_id)
        if row is None:
            return {"level": "full", "interval_seconds": interval_seconds("full"),
                    "chunk_bytes": chunk_bytes("full"), "known": False}
        level = row["level"]
        return {"level": level, "interval_seconds": interval_seconds(level),
                "chunk_bytes": chunk_bytes(level), "known": True}

    def size(self) -> int:
        return len(self._read_locked())

    # ---------- الداخلية ----------

    def _read_locked(self) -> dict:
        if not self.file.exists():
            return {}
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (ValueError, OSError):
            return {}

    def _write_locked(self, data: dict) -> None:
        staging = self.file.with_name(self.file.name + ".part")
        with open(staging, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, sort_keys=True)
        os.replace(staging, self.file)


def _validate_percent(percent) -> int:
    try:
        value = int(percent)
    except (TypeError, ValueError):
        raise BatteryReportError("نسبة البطارية رقم صحيح.")
    if not 0 <= value <= 100:
        raise BatteryReportError("نسبة البطارية بين 0 و 100.")
    return value
