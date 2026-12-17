# -*- coding: utf-8 -*-
"""مرشح منتقي الوسائط (جانب الخادم المحلي): تصفية عناصر
معرض/ملفات حسب النوع والحجم المطابق لسياسة الرفع المحلية،
ترتيب الأحدث أولًا، وسقف عرض، وسبب استبعاد لكل عنصر —
محلي 127.0.0.1 فقط، لا وصول فعلي للمعرض ولا شبكة. نظام #21.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional


@dataclass(frozen=True)
class MediaItem:
    item_id: str
    mime: str
    size_bytes: int
    taken_at: int   # ميلي ثانية


class PickerFilter:
    """مرشح عناصر الوسائط قبل العرض/الرفع."""

    def __init__(self, max_image_bytes: int = 10 * 1024 * 1024,
                 max_video_bytes: int = 50 * 1024 * 1024,
                 display_cap: int = 60):
        if max_image_bytes <= 0 or max_video_bytes < max_image_bytes:
            raise ValueError("سقوف غير منطقية")
        if not (10 <= display_cap <= 500):
            raise ValueError("سقف عرض معقول")
        self._img = max_image_bytes
        self._vid = max_video_bytes
        self._cap = display_cap

    def acceptable(self, item: MediaItem) -> bool:
        """نوع معروف وحجم ضمن سقفه وغير فارغ."""
        m = item.mime.lower()
        if m.startswith("image/"):
            return 0 < item.size_bytes <= self._img
        if m.startswith("video/"):
            return 0 < item.size_bytes <= self._vid
        return False

    def filter_items(self, items: List[MediaItem]) -> List[MediaItem]:
        """المقبول فقط، الأحدث أولًا، بسقف عرض."""
        ok = [i for i in items if self.acceptable(i)]
        ok.sort(key=lambda i: (-i.taken_at, i.item_id))
        return ok[: self._cap]

    def exclusion_reason(self, item: MediaItem) -> Optional[str]:
        """سبب الاستبعاد لعرض تلميح، أو None إن كان مقبولًا."""
        m = item.mime.lower()
        if m.startswith("image/"):
            if item.size_bytes <= 0:
                return "ملف فارغ"
            if item.size_bytes > self._img:
                return "صورة أكبر من الحد"
            return None
        if m.startswith("video/"):
            if item.size_bytes <= 0:
                return "ملف فارغ"
            if item.size_bytes > self._vid:
                return "فيديو أكبر من الحد"
            return None
        return "نوع غير مدعوم"

    def stats(self, items: List[MediaItem]) -> dict:
        """(مقبول، مستبعد) لحالة الواجهة."""
        acc = sum(1 for i in items if self.acceptable(i))
        return {"accepted": acc, "excluded": len(items) - acc}
