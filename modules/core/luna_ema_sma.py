"""luna_ema_sma — متوسطات مالية متنقلة.

SMA وEMA وCrossover. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def sma(values, window):
        "المتوسط المتحرك البسيط."
        window = int(window)
        if window <= 0:
                raise ValueError("window must be positive")
        values = list(values)
        if window > len(values):
                return []
        out = []
        running = sum(values[:window])
        out.append(running / window)
        for index in range(window, len(values)):
                running += values[index] - values[index - window]
                out.append(running / window)
        return [round(v, 8) for v in out]


def ema(values, span):
        "المتوسط الأسي بمعامل التنعيم."
        span = int(span)
        if span <= 0:
                raise ValueError("span must be positive")
        values = [float(v) for v in values]
        if not values:
                return []
        alpha = 2.0 / (span + 1.0)
        out = [values[0]]
        current = values[0]
        for value in values[1:]:
                current = alpha * value + (1 - alpha) * current
                out.append(round(current, 8))
        return out


def crossover_points(fast, slow):
        "مواضع تقاطع خطي صعودًا."
        points = []
        for index in range(1, min(len(fast), len(slow))):
                crossed = fast[index - 1] <= slow[index - 1] and fast[index] > slow[index]
                if crossed:
                        points.append(index)
        return points


def wma(values, window):
        "المتوسط المرجح الخطي."
        window = int(window)
        if window <= 0:
                raise ValueError("window must be positive")
        values = list(values)
        if window > len(values):
                return []
        weights = list(range(1, window + 1))
        total_weight = sum(weights)
        out = []
        for end in range(window, len(values) + 1):
                window_values = values[end - window:end]
                out.append(round(sum(w * v for w, v in zip(weights, window_values)) / total_weight, 8))
        return out


def bollinger_bands(values, window, multiplier=2.0):
        "نطاقات بولنجر."
        middle = sma(values, window)
        values = list(values)
        upper = []
        lower = []
        for index in range(window - 1, len(values)):
                window_values = values[index - window + 1:index + 1]
                mean = sum(window_values) / window
                variance = sum((v - mean) ** 2 for v in window_values) / window
                deviation = variance ** 0.5
                upper.append(round(mean + float(multiplier) * deviation, 8))
                lower.append(round(mean - float(multiplier) * deviation, 8))
        return {"middle": middle, "upper": upper, "lower": lower}


__all__ = ["sma", "ema", "crossover_points", "wma", "bollinger_bands"]
