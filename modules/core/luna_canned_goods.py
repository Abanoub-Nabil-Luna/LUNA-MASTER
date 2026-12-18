"""luna_canned_goods — المعلبات.

تتبع مخزون المعلبات وتواريخها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

SHELF_MONTHS = {
    "beans": 24,
    "tuna": 36,
    "corn": 24,
    "tomato_paste": 18,
}


def shelf_life_months(item):
        "مدة صلاحية المعلب."
        if item not in SHELF_MONTHS:
                raise KeyError("unknown item")
        return SHELF_MONTHS[item]


def expires_in(months_since_bought, item):
        "الأشهر المتبقية للانتهاء."
        months_since_bought = float(months_since_bought)
        if months_since_bought < 0:
                raise ValueError("negative months")
        return shelf_life_months(item) - months_since_bought


def is_expired(months_since_bought, item):
        "هل انتهت الصلاحية؟"
        return expires_in(months_since_bought, item) <= 0


def pantry_report(items):
        "تقرير المخزون مع الأشهر المتبقية."
        if not isinstance(items, dict):
                raise ValueError("items must be dict")
        report = []
        for item, months in items.items():
                left = expires_in(months, item)
                if left < 0:
                        status = "expired"
                elif left <= 3:
                        status = "soon"
                else:
                        status = "ok"
                report.append({"item": item, "months_left": left, "status": status})
        report.sort(key=lambda r: r["months_left"])
        return report


def restock_alert(items, threshold=3):
        "تنبيه إعادة التخزين."
        threshold = float(threshold)
        if threshold < 0:
                raise ValueError("negative threshold")
        return [r["item"] for r in pantry_report(items) if r["months_left"] <= threshold]


__all__ = [
    "SHELF_MONTHS", "shelf_life_months", "expires_in",
    "is_expired", "pantry_report", "restock_alert",
]
