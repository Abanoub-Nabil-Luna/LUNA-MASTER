"""luna_apply_discount — تطبيق الخصم.

حسابات أسعار وخصومات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def apply_discount(price, percent):
        "يخفض السعر بنسبة مئوية."
        price = float(price)
        percent = float(percent)
        if price < 0:
                raise ValueError("negative price")
        if not 0 <= percent <= 100:
                raise ValueError("percent must be 0..100")
        return round(price * (1 - percent / 100), 2)


def bulk_discount(price, quantity, tiers):
        "يخفض السعر حسب شريحة الكمية [(حد, نسبة), ...]."
        price = float(price)
        quantity = int(quantity)
        if quantity < 0 or price < 0:
                raise ValueError("negative input")
        percent = 0.0
        for threshold, pct in sorted(tiers):
                if quantity >= threshold:
                        percent = max(percent, float(pct))
        return apply_discount(price, percent)


def total_after_tax(price, tax_rate):
        "السعر بعد الضريبة."
        price = float(price)
        tax_rate = float(tax_rate)
        if price < 0 or tax_rate < 0:
                raise ValueError("negative input")
        return round(price * (1 + tax_rate / 100), 2)


def split_bill(total, people, tip_percent=0):
        "يقسم الفاتورة بالتساوي."
        total = float(total)
        people = int(people)
        tip_percent = float(tip_percent)
        if people <= 0:
                raise ValueError("people must be positive")
        if total < 0 or tip_percent < 0:
                raise ValueError("negative input")
        with_tip = total * (1 + tip_percent / 100)
        return round(with_tip / people, 2)


def price_ladder(base, steps):
        "سلّم أسعار بنسبة تغير لكل خطوة."
        base = float(base)
        if base < 0:
                raise ValueError("negative price")
        out = []
        current = base
        for change in steps:
                current = round(current * (1 + float(change) / 100), 2)
                out.append(current)
        return out


__all__ = [
        "apply_discount", "bulk_discount", "total_after_tax",
        "split_bill", "price_ladder",
]
