"""luna_cholesterol_check — فحص الكوليسترول.

قراءة لوحة الدهون مبسطة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def ldl_category(ldl):
        "تصنيف LDL."
        ldl = float(ldl)
        if ldl < 0:
                raise ValueError("negative ldl")
        if ldl < 100:
                return "optimal"
        if ldl < 130:
                return "near_optimal"
        if ldl < 160:
                return "borderline_high"
        if ldl < 190:
                return "high"
        return "very_high"


def hdl_category(hdl, sex):
        "تصنيف HDL حسب الجنس."
        hdl = float(hdl)
        if hdl < 0:
                raise ValueError("negative hdl")
        if sex not in ("male", "female"):
                raise KeyError("unknown sex")
        floor = 40 if sex == "male" else 50
        if hdl < floor:
                return "low"
        if hdl < 60:
                return "ok"
        return "good"


def ratio(total, hdl):
        "نسبة الكوليسترول الكلي إلى HDL."
        total = float(total)
        hdl = float(hdl)
        if hdl <= 0 or total < 0:
                raise ValueError("invalid values")
        return round(total / hdl, 1)


def ratio_verdict(ratio_value):
        "حكم النسبة."
        ratio_value = float(ratio_value)
        if ratio_value <= 0:
                raise ValueError("ratio must be positive")
        if ratio_value < 3.5:
                return "good"
        if ratio_value < 5:
                return "moderate"
        return "high"


def panel_summary(ldl, hdl, total, trig):
        "عدد إشارات المتابعة (من 3)."
        ldl = float(ldl)
        trig = float(trig)
        if ldl < 0 or trig < 0:
                raise ValueError("negative values")
        flags = 0
        if ldl >= 130:
                flags += 1
        if trig >= 150:
                flags += 1
        if ratio(total, hdl) >= 5:
                flags += 1
        return flags


__all__ = ["ldl_category", "hdl_category", "ratio", "ratio_verdict", "panel_summary"]
