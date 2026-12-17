"""luna_bmi_children — مؤشر الكتلة للأطفال.

مقارنة بمتوسطات العمر بدلًا من شرائح الكبار. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

# نقاط مئينية مبسطة لمؤشر الكتلة حسب العمر (تقريبية لغرض التوثيق).
REFERENCE = {
    6: (14.0, 17.0),
    8: (14.5, 18.5),
    10: (15.0, 20.0),
    12: (16.0, 21.5),
    14: (17.0, 23.0),
}


def child_bmi(weight_kg, height_m):
        "مؤشر كتلة الجسم (نفس معادلة الكبار)."
        weight_kg = float(weight_kg)
        height_m = float(height_m)
        if weight_kg <= 0 or height_m <= 0:
                raise ValueError("values must be positive")
        return round(weight_kg / (height_m ** 2), 1)


def nearest_age(age_years):
        "أقرب عمر مرجعي متاح."
        age_years = int(age_years)
        if age_years <= 0:
                raise ValueError("age must be positive")
        ages = sorted(REFERENCE)
        return min(ages, key=lambda age: (abs(age - age_years), age))


def percentile_band(age_years, bmi_value):
        "شريحة تقريبية: below/within/above للمتوسط المرجعي."
        age_years = int(age_years)
        bmi_value = float(bmi_value)
        if age_years <= 0:
                raise ValueError("age must be positive")
        if bmi_value <= 0:
                raise ValueError("bmi must be positive")
        low, high = REFERENCE[nearest_age(age_years)]
        if bmi_value < low:
                return "below"
        if bmi_value <= high:
                return "within"
        return "above"


def growth_gap(age_years, bmi_value):
        "الفارق عن الحد الأعلى المرجعي (سالب = تحت الحد)."
        age_years = int(age_years)
        bmi_value = float(bmi_value)
        if age_years <= 0:
                raise ValueError("age must be positive")
        if bmi_value <= 0:
                raise ValueError("bmi must be positive")
        _low, high = REFERENCE[nearest_age(age_years)]
        return round(bmi_value - high, 1)


__all__ = ["REFERENCE", "child_bmi", "nearest_age", "percentile_band", "growth_gap"]
