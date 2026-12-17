"""luna_exp_smoothing — تنعيم أسي مزدوج وثلاثي (Holt و Holt-Winters مبسط).

مستوى، اتجاه، موسمية؛ مع تنبؤ بخطوات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _validate_alpha(alpha):
    if not 0 < alpha <= 1:
        raise ValueError("alpha must be in (0,1]")


def ses(values, alpha, forecast_steps=0):
    "تنعيم أسي بسيط مع خطوة تنبؤ؛ يرجع (المنعم، التنبؤ)."
    _validate_alpha(alpha)
    if not values:
        raise ValueError("empty data")
    level = values[0]
    smoothed = [level]
    for v in values[1:]:
        level = alpha * v + (1 - alpha) * level
        smoothed.append(level)
    forecast = [level] * forecast_steps
    return smoothed, forecast


def holt(values, alpha, beta, forecast_steps=0):
    "تنعيم أسي مزدوج (مستوى + اتجاه)."
    _validate_alpha(alpha)
    if not 0 < beta <= 1:
        raise ValueError("beta must be in (0,1]")
    if len(values) < 2:
        raise ValueError("holt needs at least 2 points")
    level = values[0]
    trend = values[1] - values[0]
    smoothed = [level]
    for v in values[1:]:
        prev_level = level
        level = alpha * v + (1 - alpha) * (level + trend)
        trend = beta * (level - prev_level) + (1 - beta) * trend
        smoothed.append(level)
    forecast = [level + (i + 1) * trend for i in range(forecast_steps)]
    return smoothed, forecast


def holt_winters(values, alpha, beta, gamma, period, forecast_steps=0):
    "تنعيم ثلاثي مضاف مبسط مع موسمية."
    _validate_alpha(alpha)
    if not 0 < beta <= 1:
        raise ValueError("beta must be in (0,1]")
    if not 0 < gamma <= 1:
        raise ValueError("gamma must be in (0,1]")
    if period < 2:
        raise ValueError("period must be >= 2")
    if len(values) < period * 2:
        raise ValueError("holt-winters needs at least 2 full periods")
    seasonals = []
    for i in range(period):
        chunk = values[i::period]
        seasonals.append(sum(chunk) / len(chunk))
    mean_seasonal = sum(seasonals) / period
    seasonals = [s - mean_seasonal for s in seasonals]
    level = values[0]
    trend = (sum(values[period:2 * period]) - sum(values[:period])) / (period * period)
    smoothed = []
    for idx, v in enumerate(values):
        seasonal = seasonals[idx % period]
        prev_level = level
        level = alpha * (v - seasonal) + (1 - alpha) * (level + trend)
        trend = beta * (level - prev_level) + (1 - beta) * trend
        seasonals[idx % period] = gamma * (v - level) + (1 - gamma) * seasonal
        smoothed.append(level)
    forecast = []
    for step in range(forecast_steps):
        forecast.append(level + (step + 1) * trend + seasonals[(len(values) + step) % period])
    return smoothed, forecast


def forecast(values, steps=3, method="ses", alpha=0.5, beta=0.5, gamma=0.3, period=4):
    "واجهة موحدة للتنبؤ بطريقة مسماة."
    if method == "ses":
        _sm, fc = ses(values, alpha, steps)
    elif method == "holt":
        _sm, fc = holt(values, alpha, beta, steps)
    elif method == "holt-winters":
        _sm, fc = holt_winters(values, alpha, beta, gamma, period, steps)
    else:
        raise ValueError("unknown method: " + method)
    return fc


def backtest(values, train_ratio=0.8, alpha=0.5, beta=0.5):
    "خطأ تنبؤ بخطوة على نقطة اختبار أخيرة عبر Holt."
    if not 0 < train_ratio < 1:
        raise ValueError("train_ratio must be in (0,1)")
    cut = max(2, int(len(values) * train_ratio))
    train = values[:cut]
    actual = values[cut:cut + 1]
    if not actual:
        raise ValueError("not enough data for backtest")
    _sm, fc = holt(train, alpha, beta, 1)
    predicted = fc[0]
    error = actual[0] - predicted
    return {"actual": actual[0], "predicted": predicted, "error": error, "abs_error": abs(error)}


__all__ = ["ses", "holt", "holt_winters", "forecast", "backtest"]
