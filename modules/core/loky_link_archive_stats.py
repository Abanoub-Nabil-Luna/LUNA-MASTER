# -*- coding: utf-8 -*-
"""إحصاءات الأرشيف المحلي: أحجام مرفقات حسب الشهر، أكبر
المحادثات مساحة، توصيات تنظيف بحدود واضحة — قراءة حسابية
محلية بحتة 127.0.0.1، لا شبكة ولا حذف فعلي من هنا. نظام #21.
"""
from __future__ import annotations

from typing import Dict, List, Tuple


class ArchiveStats:
    """حاسبة إحصاءات أرشيف المرفقات."""

    def __init__(self, cleanup_candidate_mb: float = 50.0,
                 max_list: int = 5):
        if cleanup_candidate_mb <= 0 or max_list < 1:
            raise ValueError("حدود غير منطقية")
        self._cand = cleanup_candidate_mb
        self._max_list = max_list

    # ——— التجميع ———

    def by_month(self, records: List[Tuple[str, int]]) -> Dict[str, int]:
        """(مفتاح شهر YYYY-MM، بايت) → مجموع لكل شهر مرتب."""
        out: Dict[str, int] = {}
        for month, size in records:
            self._validate_record(month, size)
            out[month] = out.get(month, 0) + size
        return dict(sorted(out.items()))

    def top_conversations(self, records: List[Tuple[str, int]]) -> List[Tuple[str, int]]:
        """(محادثة، بايت) أكبر N محادثات مساحة."""
        agg: Dict[str, int] = {}
        for cid, size in records:
            self._validate_record(cid, size)
            agg[cid] = agg.get(cid, 0) + size
        ranked = sorted(agg.items(), key=lambda kv: (-kv[1], kv[0]))
        return ranked[: self._max_list]

    def total_bytes(self, records: List[Tuple[str, int]]) -> int:
        return sum(s for _, s in records)

    # ——— التوصيات ———

    def cleanup_candidates(self, records: List[Tuple[str, int]],
                           exclude: List[str] = []) -> List[Tuple[str, int]]:
        """محادثات تجاوزت عتبة التنظيف (ميغابايت) واستثناؤها."""
        skip = set(exclude)
        return [(cid, size) for cid, size in self.top_conversations(
            [(c, s) for c, s in records if c not in skip])
            if size >= int(self._cand * 1024 * 1024)]

    def summary_line(self, records: List[Tuple[str, int]]) -> str:
        """سطر ملخص عربي: إجمالي بالميغابايت وعدد الشهور."""
        months = self.by_month(records)
        mb = self.total_bytes(records) / (1024 * 1024)
        return "الأرشيف: " + ("%.1f" % mb) + " ميجابايت عبر " + str(len(months)) + " شهر"

    @staticmethod
    def _validate_record(key: str, size: int) -> None:
        if not key or not key.strip():
            raise ValueError("مفتاح التسجيل مطلوب")
        if size < 0:
            raise ValueError("حجم غير سالب")
