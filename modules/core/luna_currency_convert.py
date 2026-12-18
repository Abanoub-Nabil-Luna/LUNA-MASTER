"""luna_currency_convert — تحويل العملات.

تحويل بين العملات بأسعار ثابتة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

RATES_TO_USD = {
    "USD": 1.0,
    "EUR": 1.1,
    "EGP": 0.032,
    "SAR": 0.267,
}


def convert(amount, source, target):
        "تحويل مبلغ."
        if source not in RATES_TO_USD:
                raise KeyError("unknown source")
        if target not in RATES_TO_USD:
                raise KeyError("unknown target")
        amount = float(amount)
        if amount < 0:
                raise ValueError("negative amount")
        usd = amount * RATES_TO_USD[source]
        return round(usd / RATES_TO_USD[target], 2)


def rate(source, target):
        "سعر الصرف."
        if source not in RATES_TO_USD or target not in RATES_TO_USD:
                raise KeyError("unknown currency")
        return round(RATES_TO_USD[source] / RATES_TO_USD[target], 6)


def supported():
        "العملات المدعومة."
        return sorted(RATES_TO_USD)


def convert_all(amount, source):
        "تحويل لكل العملات."
        if source not in RATES_TO_USD:
                raise KeyError("unknown source")
        return {target: convert(amount, source, target) for target in sorted(RATES_TO_USD)}


__all__ = [
    "RATES_TO_USD", "convert", "rate", "supported", "convert_all",
]
