# -*- coding: utf-8 -*-
"""نموذج تخطيط النوافذ (S-ADJ) — توزيع نوافذ واجهة على شاشة حتميًا.

سطح المكتب يرتّب نوافذ أدوات (لوحات) على الشاشة؛ هذا النموذج يحسب
مواضع وأحجامًا من تخطيط مسمّى (شبكي/جانبي/متتالي) وحدود شاشة مرّرت
من الخارج — بلا استقصاء شاشة فعلي وبلا I/O، والحساب بالأعداد الصحيحة.

العقد:
- التخطيطات: grid (أعمدة×صفوف)، side (جانبي ثابت العرض)، stack (متتالي عمودي).
- النتيجة: لكل لوحة {x, y, w, h} داخل الحدود، بلا تداخل، بترتيب الإدخال.
- لوحات أكثر من خانات الشبكة ⇒ رفض صريح (لا قصّ صامت).
- الهوامش والفواصل ثوابت معلنة في كل التخطيطات.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

__all__ = ["LayoutError", "WindowRect", "compute_layout", "MARGIN", "GAP"]

MARGIN = 8
GAP = 4


class LayoutError(ValueError):
    """تخطيط نوافذ غير قابل للحساب — رسائل عربية."""


@dataclass(frozen=True)
class WindowRect:
    """مستطيل نافذة داخل الشاشة."""

    title: str
    x: int
    y: int
    w: int
    h: int

    def to_dict(self) -> dict:
        return {"title": self.title, "x": self.x, "y": self.y, "w": self.w, "h": self.h}


def _validate_screen(width: int, height: int) -> None:
    if not isinstance(width, int) or isinstance(width, bool) or width < 200:
        raise LayoutError(f"عرض شاشة غير منطقي: {width!r}")
    if not isinstance(height, int) or isinstance(height, bool) or height < 200:
        raise LayoutError(f"ارتفاع شاشة غير منطقي: {height!r}")


def _grid(titles: Sequence[str], width: int, height: int, columns: int) -> list:
    rows = (len(titles) + columns - 1) // columns
    cell_w = (width - 2 * MARGIN - (columns - 1) * GAP) // columns
    cell_h = (height - 2 * MARGIN - (rows - 1) * GAP) // rows
    if cell_w < 100 or cell_h < 60:
        raise LayoutError("الشاشة ضيقة على هذه الشبكة")
    rects = []
    for index, title in enumerate(titles):
        col = index % columns
        row = index // columns
        rects.append(WindowRect(
            title=title,
            x=MARGIN + col * (cell_w + GAP),
            y=MARGIN + row * (cell_h + GAP),
            w=cell_w,
            h=cell_h,
        ))
    return rects


def _side(titles: Sequence[str], width: int, height: int, sidebar_width: int) -> list:
    if not (150 <= sidebar_width <= width // 2):
        raise LayoutError(f"عرض الشريط الجانبي غير منطقي: {sidebar_width}")
    if len(titles) < 2:
        raise LayoutError("التخطيط الجانبي يحتاج لوحتين على الأقل")
    main_w = width - sidebar_width - 3 * MARGIN
    main_h = height - 2 * MARGIN
    if main_w < 100:
        raise LayoutError("المساحة الرئيسية ضيقة")
    side_h = (main_h - GAP) // 2
    return [
        WindowRect(title=titles[0], x=MARGIN, y=MARGIN, w=main_w, h=main_h),
        WindowRect(title=titles[1], x=main_w + 2 * MARGIN, y=MARGIN, w=sidebar_width, h=side_h),
        WindowRect(title=titles[2], x=main_w + 2 * MARGIN, y=MARGIN + side_h + GAP,
                   w=sidebar_width, h=main_h - side_h - GAP),
    ]


def _stack(titles: Sequence[str], width: int, height: int) -> list:
    count = len(titles)
    if count < 1:
        raise LayoutError("بلا لوحات لا تخطيط")
    total_h = height - 2 * MARGIN - (count - 1) * GAP
    row_h = total_h // count
    if row_h < 40:
        raise LayoutError("ارتفاع الصف أقل من الحد الأدنى")
    rects = []
    y = MARGIN
    for title in titles:
        rects.append(WindowRect(title=title, x=MARGIN, y=y, w=width - 2 * MARGIN, h=row_h))
        y += row_h + GAP
    return rects


def compute_layout(titles: Iterable, screen_w: int, screen_h: int,
                   layout: str = "grid", columns: int = 2, sidebar_width: int = 280) -> list:
    """يحسب مواضع النوافذ حسب التخطيط — الأسماء الفارغة مرفوضة."""
    title_list = [str(t).strip() for t in titles]
    if not title_list or any(not t for t in title_list):
        raise LayoutError("أسماء اللوحات مطلوبة غير فارغة")
    if len(set(title_list)) != len(title_list):
        raise LayoutError("أسماء لوحات مكررة")
    _validate_screen(screen_w, screen_h)
    if layout == "grid":
        if not isinstance(columns, int) or isinstance(columns, bool) or not (1 <= columns <= 4):
            raise LayoutError(f"عدد الأعمدة بين 1 و4: {columns!r}")
        return _grid(title_list, screen_w, screen_h, columns)
    if layout == "side":
        if len(title_list) != 3:
            raise LayoutError("التخطيط الجانبي يخدم ثلاث لوحات بالضبط")
        return _side(title_list, screen_w, screen_h, sidebar_width)
    if layout == "stack":
        return _stack(title_list, screen_w, screen_h)
    raise LayoutError(f"تخطيط غير معروف: {layout!r}")
