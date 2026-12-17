"""luna_daily_temperatures — درجات يومية.

أيام الانتظار للدفء بكومة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def daily_temperatures(temps):
        "عدد أيام الانتظار حتى درجة أعلى."
        temps = list(temps)
        size = len(temps)
        result = [0] * size
        stack = []
        for index in range(size):
                while stack and temps[stack[-1]] < temps[index]:
                        previous = stack.pop()
                        result[previous] = index - previous
                stack.append(index)
        return result


def warmer_days_count(temps, index):
        "كم يومًا حتى أول درجة أعلى من يوم معين."
        temps = list(temps)
        index = int(index)
        if not (0 <= index < len(temps)):
                raise IndexError("bad index")
        base = temps[index]
        for offset in range(index + 1, len(temps)):
                if temps[offset] > base:
                        return offset - index
        return 0


def coldest_so_far(temps):
        "أبرد قيمة حتى كل يوم."
        out = []
        current = None
        for value in temps:
                current = value if current is None else min(current, value)
                out.append(current)
        return out


def temperature_trend(temps):
        "اتجاه كل يوم: صاعد/هابط/مستقر."
        temps = list(temps)
        out = []
        for index in range(1, len(temps)):
                if temps[index] > temps[index - 1]:
                        out.append("up")
                elif temps[index] < temps[index - 1]:
                        out.append("down")
                else:
                        out.append("flat")
        return out


def longest_warm_streak(temps, threshold):
        "أطول متتالية أيام فوق حد معين."
        temps = list(temps)
        threshold = float(threshold)
        best = current = 0
        for value in temps:
                if value > threshold:
                        current += 1
                        best = max(best, current)
                else:
                        current = 0
        return best


__all__ = [
        "daily_temperatures", "warmer_days_count", "coldest_so_far",
        "temperature_trend", "longest_warm_streak",
]
