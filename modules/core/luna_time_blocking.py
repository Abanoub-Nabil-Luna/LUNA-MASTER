"""luna_time_blocking — تقسيم الوقت.

جدولة كتل زمنية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class TimeBlock:
        "كتلة زمنية مسماة."
        __slots__ = ("name", "start", "end")

        def __init__(self, name, start, end):
                if end <= start:
                        raise ValueError("end must be after start")
                self.name = str(name)
                self.start = int(start)
                self.end = int(end)

        def duration(self):
                "المدة بالدقائق."
                return self.end - self.start

        def overlaps(self, other):
                "هل تتداخل مع كتلة أخرى؟"
                return self.start < other.end and other.start < self.end


def schedule_blocks(blocks):
        "يرتب الكتل ويرفض التعارض."
        ordered = sorted(blocks, key=lambda block: block.start)
        accepted = []
        for block in ordered:
                if any(block.overfits if False else block.overlaps(existing) for existing in accepted):
                        continue
                accepted.append(block)
        return accepted


def free_time_blocks(blocks, day_start=480, day_end=1080):
        "فجوات حرة بين الكتل."
        ordered = sorted(blocks, key=lambda block: block.start)
        free = []
        cursor = day_start
        for block in ordered:
                if block.start > cursor:
                        free.append((cursor, block.start))
                cursor = max(cursor, block.end)
        if cursor < day_end:
                free.append((cursor, day_end))
        return free


def total_scheduled(blocks):
        "إجمالي الوقت المجدول."
        return sum(block.duration() for block in blocks)


def category_minutes(blocks):
        "دقائق لكل فئة (اسم الكتلة)."
        minutes = {}
        for block in blocks:
                minutes[block.name] = minutes.get(block.name, 0) + block.duration()
        return minutes


__all__ = [
        "TimeBlock", "schedule_blocks", "free_time_blocks",
        "total_scheduled", "category_minutes",
]
