"""luna_price_compare — مقارنة الأسعار.

مقارنة عروض ووحدة سعر. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def unit_price(price, quantity):
        "سعر الوحدة."
        price = float(price)
        quantity = float(quantity)
        if price < 0 or quantity <= 0:
                raise ValueError("bad inputs")
        return round(price / quantity, 4)


def best_offer(offers):
        "أرخص عرض من [(اسم, سعر, كمية), ...]."
        if not offers:
                return None
        return min(offers, key=lambda offer: unit_price(offer[1], offer[2]))


def savings_between(best, worst):
        "نسبة الوفر بين عرضين."
        price_best = unit_price(*best[1:])
        price_worst = unit_price(*worst[1:])
        if price_worst == 0:
                raise ValueError("zero price")
        return round((price_worst - price_best) * 100 / price_worst, 2)


def bulk_threshold(unit_small, unit_bulk, bulk_min):
        "هل الشراء بالجملة أوفر للكمية المحددة؟"
        unit_small = float(unit_small)
        unit_bulk = float(unit_bulk)
        bulk_min = int(bulk_min)
        if unit_small < 0 or unit_bulk < 0 or bulk_min <= 0:
                raise ValueError("bad inputs")
        small_total = unit_small * bulk_min
        return unit_bulk < small_total, round(small_total - unit_bulk, 2)


def price_history_trend(prices):
        "اتجاه سلسلة أسعار."
        if len(prices) < 2:
            return "flat"
        if all(prices[i] < prices[i + 1] for i in range(len(prices) - 1)):
                return "rising"
        if all(prices[i] > prices[i + 1] for i in range(len(prices) - 1)):
                return "falling"
        return "mixed"


__all__ = [
    "unit_price", "best_offer", "savings_between",
    "bulk_threshold", "price_history_trend",
]
