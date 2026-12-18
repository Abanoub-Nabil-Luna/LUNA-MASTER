"""luna_thaw_guide — دليل إذابة التجميد.

أزمنة إذابة الطعام المجمد بالطرق الآمنة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

THAW_HOURS_PER_KG_FRIDGE = {
    "beef": 5.0,
    "chicken": 6.0,
    "fish": 4.0,
    "lamb": 5.5,
}


def fridge_thaw_hours(food, kg):
        "ساعات الإذابة في الثلاجة."
        if food not in THAW_HOURS_PER_KG_FRIDGE:
                raise KeyError("unknown food")
        kg = float(kg)
        if kg <= 0:
                raise ValueError("kg must be positive")
        return round(kg * THAW_HOURS_PER_KG_FRIDGE[food], 1)


def cold_water_thaw_minutes(food, kg):
        "دقائق الإذابة بماء بارد (30 دقيقة لكل نصف كيلو)."
        if food not in THAW_HOURS_PER_KG_FRIDGE:
                raise KeyError("unknown food")
        kg = float(kg)
        if kg <= 0:
                raise ValueError("kg must be positive")
        return int(kg * 2 * 30)


def fastest_safe_method():
        "أسرع طريقة آمنة."
        return "cold_water"


def thaw_plan(food, kg, method="fridge"):
        "خطة إذابة كاملة."
        if method == "fridge":
            return {"method": method, "hours": fridge_thaw_hours(food, kg)}
        if method == "cold_water":
            return {"method": method, "minutes": cold_water_thaw_minutes(food, kg)}
        raise ValueError("unknown method")


def refreeze_allowed(method, started):
        "هل يسمح بإعادة التجميد؟"
        if method not in ("fridge", "cold_water"):
                raise ValueError("unknown method")
        if method == "fridge":
                return bool(started)
        return False


__all__ = [
    "THAW_HOURS_PER_KG_FRIDGE", "fridge_thaw_hours", "cold_water_thaw_minutes",
    "fastest_safe_method", "thaw_plan", "refreeze_allowed",
]
