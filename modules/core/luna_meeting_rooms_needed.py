"""luna_meeting_rooms_needed — قاعات الاجتماعات.

أقل عدد قاعات للفترات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
import heapq


def min_meeting_rooms(intervals):
        "أقل عدد قاعات؛ intervals: [(بداية, نهاية), ...]."
        if not intervals:
                return 0
        ordered = sorted(intervals)
        rooms = []
        heapq.heappush(rooms, ordered[0][1])
        for start, end in ordered[1:]:
                if rooms[0] <= start:
                        heapq.heapreplace(rooms, end)
                else:
                        heapq.heappush(rooms, end)
        return len(rooms)


def can_attend_all(intervals):
        "هل تتعارض أي فترتان؟"
        ordered = sorted(intervals)
        for i in range(1, len(ordered)):
                if ordered[i][0] < ordered[i - 1][1]:
                        return False
        return True


def merge_free_slots(intervals, day_start=0, day_end=1440):
        "فترات الشغور بين المواعيد."
        ordered = sorted(intervals)
        free = []
        cursor = day_start
        for start, end in ordered:
                if start > cursor:
                        free.append((cursor, start))
                cursor = max(cursor, end)
        if cursor < day_end:
                free.append((cursor, day_end))
        return free


def max_overlap(intervals):
        "أقصى تداخل لحظي."
        events = []
        for start, end in intervals:
                events.append((start, 1))
                events.append((end, -1))
        events.sort(key=lambda e: (e[0], e[1]))
        current = best = 0
        for _, delta in events:
                current += delta
                best = max(best, current)
        return best


def total_busy_minutes(intervals):
        "إجمالي دقائق الانشغال دون احتساب التداخل مرتين."
        if not intervals:
                return 0
        ordered = sorted(intervals)
        total = 0
        cur_start, cur_end = ordered[0]
        for start, end in ordered[1:]:
                if start <= cur_end:
                        cur_end = max(cur_end, end)
                else:
                        total += cur_end - cur_start
                        cur_start, cur_end = start, end
        total += cur_end - cur_start
        return total


__all__ = [
        "min_meeting_rooms", "can_attend_all", "merge_free_slots",
        "max_overlap", "total_busy_minutes",
]
