# -*- coding: utf-8 -*-
"""انطباق النوافذ على الحواف (S-ADJ) — مغناطيس حواف حتمي.

ترتيب النوافذ اليدوي متعب؛ هذا النموذج يقترح انطباقًا على حواف
الشاشة أو نصف الشاشة أو أرباعها عندما يقترب المستوى من حد،
مع عتبة مغناطيس معلنة — بلا ساعة ولا I/O.

العقد:
- الشاشة: عرض/ارتفاع موجبان؛ النافذة: س/ص/عرض/ارتفاع موجبة.
- المناطق: none/left/right/top/bottom/ثلاثية الزوايا (بالاسم العربي).
- العتبة: بُعد المسافة القصوى للانطباق (1-100).
- إدخال تالف ⇒ خطأ صريح.
"""
from __future__ import annotations

__all__ = ["WindowSnapping", "SnapError", "DEFAULT_THRESHOLD", "REGIONS",
           "HALF_QUARTER_MIN_SIZE"]


DEFAULT_THRESHOLD = 16
HALF_QUARTER_MIN_SIZE = 40

REGIONS = {
    "left": "النصف الأيسر",
    "right": "النصف الأيمن",
    "top": "النصف العلوي",
    "bottom": "النصف السفلي",
    "top_left": "الربع العلوي الأيسر",
    "top_right": "الربع العلوي الأيمن",
    "bottom_left": "الربع السفلي الأيسر",
    "bottom_right": "الربع السفلي الأيمن",
    "none": "بلا انطباق",
}


class SnapError(ValueError):
    """انطباق تالف — رسائل عربية."""


class WindowSnapping:
    """مغناطيس حواف: اقتراح منطقة انطباق — حتمي."""

    def __init__(self, screen_width: object, screen_height: object,
                 threshold: object = DEFAULT_THRESHOLD) -> None:
        if not isinstance(screen_width, int) or isinstance(screen_width, bool) or screen_width <= 0:
            raise SnapError(f"عرض الشاشة موجب: {screen_width!r}")
        if not isinstance(screen_height, int) or isinstance(screen_height, bool) or screen_height <= 0:
            raise SnapError(f"ارتفاع الشاشة موجب: {screen_height!r}")
        if not isinstance(threshold, int) or isinstance(threshold, bool) or not (1 <= threshold <= 100):
            raise SnapError(f"العتبة بين 1 و100: {threshold!r}")
        self._width = screen_width
        self._height = screen_height
        self._threshold = threshold

    @property
    def threshold(self) -> int:
        return self._threshold

    def suggest(self, x: object, y: object, width: object, height: object) -> "dict":
        """يقترح منطقة من موضع النافذة — أدق منطقة أقرب أولًا."""
        for name, value in (("س", x), ("ص", y), ("عرض", width), ("ارتفاع", height)):
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise SnapError(f"{name} عدد غير سالب: {value!r}")
        if width == 0 or height == 0:
            raise SnapError("أبعاد النافذة موجبة")
        right_edge = x + width
        bottom_edge = y + height
        near_left = x <= self._threshold
        near_right = abs(right_edge - self._width) <= self._threshold
        near_top = y <= self._threshold
        near_bottom = abs(bottom_edge - self._height) <= self._threshold
        small_width = width < self._width // 2
        small_height = height < self._height // 2
        candidates = self._rank_candidates(near_left, near_right, near_top, near_bottom,
                                           small_width, small_height, width, height)
        if not candidates:
            return {"region": "none", "label": REGIONS["none"], "rect": None}
        best = candidates[0]
        return {"region": best["region"], "label": REGIONS[best["region"]],
                "rect": best["rect"], "alternatives": candidates[1:3]}

    def _rank_candidates(self, near_left: bool, near_right: bool, near_top: bool,
                         near_bottom: bool, small_width: bool, small_height: bool,
                         width: int, height: int) -> "list":
        """ترتيب مناطق مرشحة: الزوايا ثم الأنصاف ثم الحواف."""
        candidates = []
        half_w, half_h = self._width // 2, self._height // 2
        if width >= HALF_QUARTER_MIN_SIZE and height >= HALF_QUARTER_MIN_SIZE:
            if near_top and near_left and small_width and small_height:
                candidates.append({"region": "top_left",
                                   "rect": [0, 0, half_w, half_h], "priority": 0})
            if near_top and near_right and small_width and small_height:
                candidates.append({"region": "top_right",
                                   "rect": [half_w, 0, half_w, half_h], "priority": 0})
            if near_bottom and near_left and small_width and small_height:
                candidates.append({"region": "bottom_left",
                                   "rect": [0, half_h, half_w, half_h], "priority": 0})
            if near_bottom and near_right and small_width and small_height:
                candidates.append({"region": "bottom_right",
                                   "rect": [half_w, half_h, half_w, half_h], "priority": 0})
        if near_left:
            candidates.append({"region": "left", "rect": [0, 0, half_w, self._height],
                               "priority": 1})
        if near_right:
            candidates.append({"region": "right", "rect": [half_w, 0, self._width - half_w, self._height],
                               "priority": 1})
        if near_top:
            candidates.append({"region": "top", "rect": [0, 0, self._width, half_h],
                               "priority": 1})
        if near_bottom:
            candidates.append({"region": "bottom", "rect": [0, half_h, self._width, self._height - half_h],
                               "priority": 1})
        return sorted(candidates, key=lambda item: (item["priority"], item["region"]))

    def snap_rect(self, region: object) -> "list":
        """المستطيل الهدف لمنطقة معلنة — خارج القائمة ⇒ خطأ."""
        region_text = str(region).strip() if isinstance(region, str) else ""
        if region_text not in REGIONS:
            raise SnapError(f"منطقة غير معروفة: {region!r}")
        if region_text == "none":
            return None
        rects = {
            "left": [0, 0, self._width // 2, self._height],
            "right": [self._width // 2, 0, self._width - self._width // 2, self._height],
            "top": [0, 0, self._width, self._height // 2],
            "bottom": [0, self._height // 2, self._width, self._height - self._height // 2],
            "top_left": [0, 0, self._width // 2, self._height // 2],
            "top_right": [self._width // 2, 0, self._width - self._width // 2, self._height // 2],
            "bottom_left": [0, self._height // 2, self._width // 2, self._height - self._height // 2],
            "bottom_right": [self._width // 2, self._height // 2,
                             self._width - self._width // 2, self._height - self._height // 2],
        }
        return rects[region_text]
