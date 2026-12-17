# -*- coding: utf-8 -*-
"""نموذج تخطيط الطباعة (S-ADJ) — صفحات وهامش وقياسات.

تقارير اللقطة تُطبع؛ هذا النموذج يحسب عدد الصفحات من حجم
المحتوى بإعدادات ورق معلنة (A4/A5/Letter)، مع هوامش
ورأس/تذييل، وتحذيرات تجاوز — بلا ساعة ولا I/O.

العقد:
- الورقة: A4 (210×297mm)، A5 (148×210mm)، Letter (216×279mm) —
  بالمنظر الطولي أو العرضي.
- المحتوى: أسطر بارتفاع معلن؛ السعة = مساحة قابلة للطباعة ÷ ارتفاع السطر.
- التحذيرات: هامش <10mm، سطر > عرض الطباعة، صفحات > حد.
- إدخال تالف ⇒ خطأ صريح.
"""
from __future__ import annotations

__all__ = ["PrintLayoutModel", "PaperSize", "LayoutError", "PAPERS", "MAX_PAGES"]


MAX_PAGES = 500
MIN_MARGIN_MM = 10

PAPERS = {
    "a4": {"width": 210, "height": 297},
    "a5": {"width": 148, "height": 210},
    "letter": {"width": 216, "height": 279},
}


class LayoutError(ValueError):
    """تخطيط طباعة تالف — رسائل عربية."""


class PaperSize:
    """ورقة: نوع ومنظر (portrait/landscape) — أبعاد mm."""

    __slots__ = ("kind", "orientation", "width", "height")

    def __init__(self, kind: str, orientation: str) -> None:
        self.kind = kind
        self.orientation = orientation
        base = PAPERS[kind]
        if orientation == "portrait":
            self.width, self.height = base["width"], base["height"]
        else:
            self.width, self.height = base["height"], base["width"]

    def to_dict(self) -> "dict":
        return {"kind": self.kind, "orientation": self.orientation,
                "width": self.width, "height": self.height}


class PrintLayoutModel:
    """حاسب تخطيط طباعة — حتمي بالكامل."""

    def __init__(self, paper: object = "a4", orientation: object = "portrait",
                 margin_mm: object = 15) -> None:
        kind_text = str(paper).strip().lower() if isinstance(paper, str) else ""
        if kind_text not in PAPERS:
            raise LayoutError(f"ورق غير معروف: {paper!r}")
        orient_text = str(orientation).strip().lower() if isinstance(orientation, str) else ""
        if orient_text not in ("portrait", "landscape"):
            raise LayoutError(f"منظر غير معروف: {orientation!r}")
        if not isinstance(margin_mm, int) or isinstance(margin_mm, bool) or not (0 <= margin_mm <= 50):
            raise LayoutError(f"الهامش بين 0 و50 مم: {margin_mm!r}")
        self._paper = PaperSize(kind_text, orient_text)
        self._margin = margin_mm
        self._warnings: "list" = []
        if margin_mm < MIN_MARGIN_MM:
            self._warn(f"هامش صغير ({margin_mm}mm < {MIN_MARGIN_MM}mm)")

    def _warn(self, message: str) -> None:
        if message not in self._warnings:
            self._warnings.append(message)

    @property
    def paper(self) -> PaperSize:
        return self._paper

    def printable_area(self, header_lines: object = 1, footer_lines: object = 1,
                       line_height_mm: object = 5) -> "dict":
        """المساحة القابلة للطباعة بعد الهوامش والرأس والتذييل."""
        for name, value in (("رأس", header_lines), ("تذييل", footer_lines)):
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise LayoutError(f"أسطر {name} عدد غير سالب: {value!r}")
        if not isinstance(line_height_mm, (int, float)) or isinstance(line_height_mm, bool) \
                or not (2 <= line_height_mm <= 20):
            raise LayoutError(f"ارتفاع السطر بين 2 و20 مم: {line_height_mm!r}")
        width = self._paper.width - 2 * self._margin
        height = self._paper.height - 2 * self._margin \
            - (header_lines + footer_lines) * line_height_mm
        if width <= 0:
            raise LayoutError("الهوامش أكبر من عرض الورقة")
        if height <= 0:
            raise LayoutError("الرأس/التذييل يستهلكان كامل الارتفاع")
        return {"width": width, "height": height}

    def paginate(self, content_lines: object, line_height_mm: object = 5,
                 header_lines: object = 1, footer_lines: object = 1) -> "dict":
        """يوزع الأسطر صفحات — مع تحذيرات وتقرير."""
        if not isinstance(content_lines, int) or isinstance(content_lines, bool) or content_lines < 0:
            raise LayoutError(f"عدد الأسطر غير سالب: {content_lines!r}")
        area = self.printable_area(header_lines, footer_lines, line_height_mm)
        if line_height_mm > area["width"]:
            self._warn("ارتفاع السطر أكبر من عرض الطباعة (تشكيل عمودي؟)")
        per_page = int(area["height"] // line_height_mm)
        if per_page < 1:
            raise LayoutError("السطر أطول من الصفحة")
        pages = (content_lines + per_page - 1) // per_page if content_lines else 0
        if pages > MAX_PAGES:
            self._warn(f"عدد الصفحات كبير ({pages} > {MAX_PAGES})")
        utilization = round(content_lines * line_height_mm /
                            (area["height"] * max(pages, 1)) * 100, 1) if pages else 0.0
        return {"pages": pages, "per_page": per_page,
                "printable": area, "utilization_pct": utilization,
                "warnings": list(self._warnings),
                "paper": self._paper.to_dict()}

    def warnings(self) -> "list":
        return list(self._warnings)

    def clear_warnings(self) -> "None":
        """يصفي تحذيرات الجلسة (الهامش الصغير يعود عند التهيئة فقط)."""
        self._warnings = []
        if self._margin < MIN_MARGIN_MM:
            self._warn(f"هامش صغير ({self._margin}mm < {MIN_MARGIN_MM}mm)")
