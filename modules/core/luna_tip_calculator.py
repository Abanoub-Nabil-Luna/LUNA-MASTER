"""luna_tip_calculator — حاسبة البقشيش.

حساب البقشيش وتقسيم الفاتورة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def tip_amount(bill, pct):
        "قيمة البقشيش."
        bill = float(bill)
        pct = float(pct)
        if bill < 0 or pct < 0:
                raise ValueError("negative input")
        return round(bill * pct / 100.0, 2)


def total_with_tip(bill, pct):
        "الإجمالي مع البقشيش."
        return round(bill + tip_amount(bill, pct), 2)


def split_bill(total, people):
        "تقسيم الفاتورة."
        total = float(total)
        people = int(people)
        if people <= 0:
                raise ValueError("people must be positive")
        return round(total / people, 2)


def service_rating(pct):
        "تقييم الخدمة من نسبة البقشيش."
        pct = float(pct)
        if pct < 0:
                raise ValueError("negative pct")
        if pct >= 20:
            return "excellent"
        if pct >= 15:
            return "good"
        if pct >= 10:
            return "fair"
        return "poor"


def bill_summary(bill, pct, people):
        "ملخص الفاتورة."
        tip = tip_amount(bill, pct)
        total = total_with_tip(bill, pct)
        return {
            "tip": tip,
            "total": total,
            "each": split_bill(total, people),
        }


__all__ = [
    "tip_amount", "total_with_tip", "split_bill",
    "service_rating", "bill_summary",
]
