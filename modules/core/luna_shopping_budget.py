"""luna_shopping_budget — ميزانية التسوق.

خطة إنفاق على المشتريات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def budget_check(planned, budget):
        "مقارنة الإنفاق المخطط بالميزانية."
        planned = float(planned)
        budget = float(budget)
        if planned < 0 or budget < 0:
                raise ValueError("negative values")
        difference = round(budget - planned, 2)
        return {"within": planned <= budget, "difference": difference}


def prioritize_wishlist(wishes, budget):
        "يختار أعلى أولوية ضمن الميزانية."
        budget = float(budget)
        if budget < 0:
                raise ValueError("negative budget")
        chosen = []
        spent = 0.0
        for name, price in sorted(wishes, key=lambda w: (-w[1], w[0])):
                if spent + price <= budget:
                        chosen.append(name)
                        spent += price
        return chosen, round(spent, 2)


def split_budget(total, shares):
        "يقسم الميزانية بنسب."
        total = float(total)
        total_shares = sum(shares)
        if total < 0 or total_shares <= 0:
                raise ValueError("bad inputs")
        return [round(total * share / total_shares, 2) for share in shares]


def overspend_alert(purchases, budget, tolerance_pct=5):
        "ينبّه عند تجاوز الميزانية بنسبة."
        purchases = float(purchases)
        budget = float(budget)
        tolerance_pct = float(tolerance_pct)
        if purchases < 0 or budget <= 0 or tolerance_pct < 0:
                raise ValueError("bad inputs")
        limit = budget * (1 + tolerance_pct / 100)
        return purchases > limit


def cart_summary(cart):
        "ملخص سلة المشتريات."
        if not cart:
                return {"items": 0, "total": 0.0, "average": 0.0}
        prices = [float(price) for _, price in cart]
        if any(price < 0 for price in prices):
                raise ValueError("negative price")
        total = round(sum(prices), 2)
        return {
                "items": len(cart),
                "total": total,
                "average": round(total / len(cart), 2),
        }


__all__ = [
    "budget_check", "prioritize_wishlist", "split_budget",
    "overspend_alert", "cart_summary",
]
