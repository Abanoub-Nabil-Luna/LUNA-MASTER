# -*- coding: utf-8 -*-
"""حصص رفع المرفقات اليومية للرفيق.

سقف يومي بالعدد وبالحجم (بايت) لكل جهاز، يُخصم محليًا ويُعاد
تعبئته عند تغيّر اليوم. هدفه حماية بطارية الهاتف ومساحة
الخادم المحلي — لا رفع يتجاوز الحصة أبدًا.
"""

from __future__ import annotations

from dataclasses import dataclass, field

DEFAULT_DAILY_FILES = 100
DEFAULT_DAILY_BYTES = 200 * 1024 * 1024  # 200 MB


@dataclass
class DeviceQuota:
    """حصة جهاز: استهلاك اليوم."""

    files_used: int = 0
    bytes_used: int = 0
    day: str = ""

    def remaining_files(self, limit: int) -> int:
        return max(0, limit - self.files_used)

    def remaining_bytes(self, limit: int) -> int:
        return max(0, limit - self.bytes_used)


class AttachmentQuotaGate:
    """بوابة حصص: قرار السماح/الرفض قبل أي رفع فعلي."""

    def __init__(
        self,
        daily_files: int = DEFAULT_DAILY_FILES,
        daily_bytes: int = DEFAULT_DAILY_BYTES,
    ) -> None:
        if daily_files <= 0 or daily_bytes <= 0:
            raise ValueError("حدود الحصة يجب أن تكون موجبة")
        self._files_limit = daily_files
        self._bytes_limit = daily_bytes
        self._quotas: dict[str, DeviceQuota] = {}

    def decide(self, device_id: str, file_size: int, today: str) -> tuple[bool, str]:
        """قرار رفع ملف واحد: (مسموح، سبب). لا تعديل حالة عند الرفض."""
        if not device_id:
            return False, "معرف جهاز فارغ"
        if file_size <= 0:
            return False, "حجم غير صالح"
        if file_size > self._bytes_limit:
            return False, "الملف أكبر من حصة اليوم كاملة"
        q = self._roll(device_id, today)
        if q.files_used >= self._files_limit:
            return False, "حصة عدد الملفات اليومية استُهلكت"
        if q.bytes_used + file_size > self._bytes_limit:
            return False, "حصة الحجم اليومية لا تكفي"
        q.files_used += 1
        q.bytes_used += file_size
        return True, "مسموح"

    def _roll(self, device_id: str, today: str) -> DeviceQuota:
        """إعادة تعبئة الحصة عند تغيّر اليوم."""
        q = self._quotas.get(device_id)
        if q is None:
            q = DeviceQuota(day=today)
            self._quotas[device_id] = q
        if q.day != today:
            q.day = today
            q.files_used = 0
            q.bytes_used = 0
        return q

    def usage(self, device_id: str, today: str) -> tuple[int, int]:
        """الاستهلاك الحالي: (ملفات، بايت)."""
        q = self._roll(device_id, today)
        return (q.files_used, q.bytes_used)

    def limits(self) -> tuple[int, int]:
        return (self._files_limit, self._bytes_limit)

    def reset_device(self, device_id: str) -> bool:
        return self._quotas.pop(device_id, None) is not None
