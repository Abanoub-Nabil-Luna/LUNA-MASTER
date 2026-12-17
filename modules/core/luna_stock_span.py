"""luna_stock_span — امتداد السهم.

عدد الأيام المتتالية الأقل أو المساوي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def stock_span(prices):
        "امتداد كل سعر بخوارزمية الكومة الرتيبة."
        spans = []
        stack = []
        for index, price in enumerate(prices):
                while stack and prices[stack[-1]] <= price:
                        stack.pop()
                spans.append(index - stack[-1] if stack else index + 1)
                stack.append(index)
        return spans


def max_profit_one(prices):
        "أفضل ربح بمعاملة واحدة."
        if not prices:
                return 0
        best = 0
        low = prices[0]
        for price in prices[1:]:
                best = max(best, price - low)
                low = min(low, price)
        return best


def max_profit_many(prices):
        "أفضل ربح بمعاملات غير محدودة."
        profit = 0
        for i in range(1, len(prices)):
                if prices[i] > prices[i - 1]:
                        profit += prices[i] - prices[i - 1]
        return profit


def days_to_recover(prices):
        "عدد الأيام حتى يتعافى السعر لكل يوم."
        result = []
        for i, price in enumerate(prices):
                days = 0
                for j in range(i + 1, len(prices)):
                        days += 1
                        if prices[j] >= price:
                                break
                else:
                        days = 0 if i == len(prices) - 1 else days
                result.append(days if any(p >= price for p in prices[i + 1:]) else 0)
        return result


def daily_change(prices):
        "التغير اليومي بين الأسعار المتتالية."
        return [prices[i] - prices[i - 1] for i in range(1, len(prices))]


__all__ = [
        "stock_span", "max_profit_one", "max_profit_many",
        "days_to_recover", "daily_change",
]
