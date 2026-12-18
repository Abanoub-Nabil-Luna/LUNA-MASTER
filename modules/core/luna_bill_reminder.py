"""luna_bill_reminder — منبه الفواتير.

تتبع الفواتير وتواريخ الاستحقاق. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def days_until(day_of_month, today):
        "أيام حتى الاستحقاق."
        day_of_month = int(day_of_month)
        today = int(today)
        if not (1 <= day_of_month <= 31) or not (1 <= today <= 31):
                raise ValueError("day must be 1..31")
        if day_of_month >= today:
                return day_of_month - today
        return 30 - today + day_of_month


def upcoming(bills, today, within=7):
        "الفواتير القادمة."
        if not isinstance(bills, dict):
                raise ValueError("bills must be dict")
        within = int(within)
        if within < 0:
                raise ValueError("negative within")
        result = []
        for name, day in bills.items():
                days = days_until(day, today)
                if days <= within:
                        result.append((name, days))
        result.sort(key=lambda pair: (pair[1], pair[0]))
        return result


def monthly_total(bills_amounts):
        "إجمالي الفواتير الشهرية."
        if not isinstance(bills_amounts, dict):
                raise ValueError("bills_amounts must be dict")
        return round(sum(bills_amounts.values()), 2)


def late_fee(amount, days_late, rate=0.01):
        "رسوم التأخير."
        amount = float(amount)
        days_late = int(days_late)
        rate = float(rate)
        if amount < 0 or days_late < 0 or rate < 0:
                raise ValueError("bad input")
        return round(amount * rate * days_late, 2)


def bill_status(days_until_due):
        "حالة الفاتورة."
        days = int(days_until_due)
        if days < 0:
                raise ValueError("negative days")
        if days == 0:
            return "due_today"
        if days <= 3:
            return "soon"
        return "ok"


__all__ = [
    "days_until", "upcoming", "monthly_total",
    "late_fee", "bill_status",
]
