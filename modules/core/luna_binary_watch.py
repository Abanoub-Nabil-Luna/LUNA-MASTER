"""luna_binary_watch — ساعة ثنائية.

أوقات ممكنة بعدد ليدات مضاءة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def read_binary_watch(leds):
        "كل أوقات ممكنة بعدد ليدات."
        leds = int(leds)
        if leds < 0 or leds > 10:
                return []
        out = []
        for hour in range(12):
                for minute in range(60):
                        bits = bin(hour).count("1") + bin(minute).count("1")
                        if bits == leds:
                                out.append("{0}:{1:02d}".format(hour, minute))
        return out


def time_bits(time_text):
        "عدد اليدات المضاءة لوقت نصي."
        time_text = str(time_text)
        parts = time_text.split(":")
        if len(parts) != 2:
                raise ValueError("time must be H:MM")
        hour = int(parts[0])
        minute = int(parts[1])
        if not (0 <= hour < 12 and 0 <= minute < 60):
                raise ValueError("time out of range")
        return bin(hour).count("1") + bin(minute).count("1")


def watch_leds_for(hour, minute):
        "تمثيل اليدات الاثنتي عشرة لوقت."
        hour = int(hour)
        minute = int(minute)
        if not (0 <= hour < 12 and 0 <= minute < 60):
                raise ValueError("time out of range")
        leds = [0] * 10
        for index in range(4):
                if hour & (1 << index):
                        leds[index] = 1
        for index in range(6):
                if minute & (1 << index):
                        leds[4 + index] = 1
        return leds


def leds_to_time(leds):
        "يحوّل اليدات إلى نص وقت."
        leds = [int(v) for v in leds]
        if len(leds) != 10 or any(v not in (0, 1) for v in leds):
                raise ValueError("need 10 binary leds")
        hour = 0
        minute = 0
        for index in range(4):
                hour |= leds[index] << index
        for index in range(6):
                minute |= leds[4 + index] << index
        if hour > 11 or minute > 59:
                raise ValueError("leds out of watch range")
        return "{0}:{1:02d}".format(hour, minute)


__all__ = [
        "read_binary_watch", "time_bits", "watch_leds_for", "leds_to_time",
]
