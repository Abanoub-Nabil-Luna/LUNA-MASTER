"""luna_stock_span — تحليل أسعار ومدى اليوم.

مدى وذروة وتراجع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class StockSpanner:
        "يحسب مدى كل سعر متتالٍ."

        def __init__(self):
                self._prices = []
                self._spans = []

        def next(self, price):
                "يضيف سعرًا ويعيد مداه."
                span = 1
                index = len(self._prices) - 1
                while index >= 0 and self._prices[index] <= price:
                        span += self._spans[index]
                        index -= self._spans[index]
                self._prices.append(price)
                self._spans.append(span)
                return span


def max_profit_one_transaction(prices):
        "أفضل ربح بصفقة واحدة."
        prices = [float(p) for p in prices]
        if len(prices) < 2:
                return 0.0
        best = 0.0
        minimum = prices[0]
        for price in prices[1:]:
                best = max(best, price - minimum)
                minimum = min(minimum, price)
        return round(best, 8)


def max_profit_many_transactions(prices):
        "أفضل ربح بصفقات غير محدودة."
        prices = [float(p) for p in prices]
        profit = 0.0
        for index in range(1, len(prices)):
                if prices[index] > prices[index - 1]:
                        profit += prices[index] - prices[index - 1]
        return round(profit, 8)


def max_profit_two_transactions(prices):
        "أفضل ربح بصفقتين على الأكثر."
        prices = [float(p) for p in prices]
        if len(prices) < 2:
                return 0.0
        first_buy = float("-inf")
        first_sell = 0.0
        second_buy = float("-inf")
        second_sell = 0.0
        for price in prices:
                first_buy = max(first_buy, -price)
                first_sell = max(first_sell, first_buy + price)
                second_buy = max(second_buy, first_sell - price)
                second_sell = max(second_sell, second_buy + price)
        return round(second_sell, 8)


def drawdown_max(prices):
        "أقصى تراجع من قمة."
        prices = [float(p) for p in prices]
        peak = float("-inf")
        worst = 0.0
        for price in prices:
                peak = max(peak, price)
                worst = min(worst, price - peak)
        return round(worst, 8)


def days_to_recover(prices, index):
        "عدد أيام حتى يتجاوز السعر سعر يوم معين."
        prices = list(prices)
        index = int(index)
        if not (0 <= index < len(prices)):
                raise IndexError("bad index")
        base = prices[index]
        for offset in range(index + 1, len(prices)):
                if prices[offset] > base:
                        return offset - index
        return None


__all__ = [
        "StockSpanner", "max_profit_one_transaction",
        "max_profit_many_transactions", "max_profit_two_transactions",
        "drawdown_max", "days_to_recover",
]
