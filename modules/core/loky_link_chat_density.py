# -*- coding: utf-8 -*-
"""تفضيلات كثافة العرض (جانب الخادم المحلي): أوضاع مضغوط/
مريح/واسع بقيم فراغات ومصغرات محصورة، دورة تبديل، وتطبيق
على مقاسات الفقاعات — محلي 127.0.0.1 فقط، لا شبكة ولا
أسرار. نظام #21.
"""
from __future__ import annotations

from typing import Dict


MODES = ("compact", "comfort", "roomy")


class ChatDensityPrefs:
    """تفضيلات كثافة عرض المحادثة."""

    def __init__(self):
        self._mode = "comfort"
        # قيم محصورة لكل وضع: (فجوة فقاعات، أقصى مصغرة، إخفاء طوابع)
        self._table: Dict[str, Dict[str, object]] = {
            "compact": {"gap": 2, "thumb": 96, "hide_ts": True},
            "comfort": {"gap": 6, "thumb": 140, "hide_ts": False},
            "roomy": {"gap": 12, "thumb": 180, "hide_ts": False},
        }

    @property
    def mode(self) -> str:
        return self._mode

    def set_mode(self, mode: str) -> None:
        if mode not in MODES:
            raise ValueError("وضع غير معروف: " + str(mode))
        self._mode = mode

    def cycle(self) -> str:
        """مضغوط → مريح → واسع → مضغوط."""
        i = MODES.index(self._mode)
        self._mode = MODES[(i + 1) % len(MODES)]
        return self._mode

    def bubble_gap_dp(self) -> int:
        return int(self._table[self._mode]["gap"])

    def thumbnail_max_dp(self) -> int:
        return int(self._table[self._mode]["thumb"])

    def hide_inline_timestamps(self) -> bool:
        return bool(self._table[self._mode]["hide_ts"])

    def label_ar(self) -> str:
        return {"compact": "مضغوط", "comfort": "مريح", "roomy": "واسع"}[self._mode]

    def bubble_metrics(self, text_len: int) -> Dict[str, int]:
        """مقاسات فقاعة لنص بطوله معين: عرض أقصى ونسبة padding."""
        if text_len < 0:
            raise ValueError("طول غير سالب")
        max_w = int(self._table[self._mode]["thumb"]) * 2 + 20
        pad = {"compact": 6, "comfort": 10, "roomy": 14}[self._mode]
        return {"max_width_dp": max_w, "padding_dp": pad}
