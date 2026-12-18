"""luna_deep_work_block — كتل العمل العميق.

تخطيط فترات التركيز العميق. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

BLOCK_MIN = 90
BREAK_MIN = 20


def block_length():
        "طول الكتلة بالدقائق."
        return BLOCK_MIN


def blocks_in(hours):
        "عدد الكتل في ساعات العمل."
        hours = float(hours)
        if hours < 0:
                raise ValueError("negative hours")
        minutes = hours * 60
        full = int(minutes // (BLOCK_MIN + BREAK_MIN))
        remainder = minutes - full * (BLOCK_MIN + BREAK_MIN)
        if remainder >= BLOCK_MIN:
                full += 1
        return full


def day_schedule(start_hour, blocks):
        "جدول كتل اليوم."
        start_hour = float(start_hour)
        blocks = int(blocks)
        if blocks <= 0:
                raise ValueError("blocks must be positive")
        if not 0 <= start_hour < 24:
                raise ValueError("start hour must be 0..24")
        schedule = []
        cursor = start_hour * 60
        for i in range(blocks):
                schedule.append({"block": i + 1, "start": round(cursor / 60 % 24, 2)})
                cursor += BLOCK_MIN + BREAK_MIN
        return schedule


def focus_score(blocks_done, target):
        "درجة التركيز اليومي."
        blocks_done = int(blocks_done)
        target = int(target)
        if blocks_done < 0 or target <= 0:
                raise ValueError("bad input")
        return round(min(blocks_done / target * 100.0, 100.0), 1)


def weekly_deep_hours(blocks_per_day, days):
        "ساعات العمل العميق أسبوعيًا."
        blocks_per_day = int(blocks_per_day)
        days = int(days)
        if blocks_per_day < 0 or days < 0:
                raise ValueError("negative input")
        return round(blocks_per_day * days * BLOCK_MIN / 60.0, 2)


__all__ = [
    "BLOCK_MIN", "BREAK_MIN", "block_length",
    "blocks_in", "day_schedule", "focus_score", "weekly_deep_hours",
]
