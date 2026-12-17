"""luna_calendar_conflicts — تعارض المواعيد.

جدولة مواعيد وكشف التعارض. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def find_conflicts(meetings):
        "أزواج المواعيد المتعارضة (بداية، نهاية، اسم)."
        items = []
        for index, meeting in enumerate(meetings):
                start, end = int(meeting[0]), int(meeting[1])
                name = meeting[2] if len(meeting) > 2 else str(index)
                if start > end:
                        raise ValueError("bad meeting")
                items.append((start, end, name, index))
        conflicts = []
        for i in range(len(items)):
                for j in range(i + 1, len(items)):
                        a, b = items[i], items[j]
                        if a[0] < b[1] and b[0] < a[1]:
                                conflicts.append((a[2], b[2]))
        return conflicts


def can_add(meetings, new_meeting):
        "هل يمكن إضافة موعد دون تعارض؟"
        start, end = int(new_meeting[0]), int(new_meeting[1])
        if start > end:
                raise ValueError("bad meeting")
        for meeting in meetings:
                ms, me = int(meeting[0]), int(meeting[1])
                if start < me and ms < end:
                        return False
        return True


def max_concurrent(meetings):
        "أقصى عدد مواعيد متزامنة."
        events = []
        for start, end in meetings:
                events.append((int(start), 1))
                events.append((int(end), -1))
        events.sort(key=lambda e: (e[0], e[1]))
        current = peak = 0
        for _, delta in events:
                current += delta
                peak = max(peak, current)
        return peak


def free_slots(meetings, day_start, day_end):
        "الفترات الحرة داخل يوم عمل."
        meetings = sorted((int(s), int(e)) for s, e in meetings)
        free = []
        current = int(day_start)
        for start, end in meetings:
                if start > current:
                        free.append((current, min(start, int(day_end)) - 1))
                current = max(current, end + 1)
                if current > int(day_end):
                        break
        if current <= int(day_end):
                free.append((current, int(day_end)))
        return [(s, e) for s, e in free if s <= e]


def total_busy(meetings):
        "إجمالي الدقائق المشغولة بعد دمج التداخل."
        meetings = sorted((int(s), int(e)) for s, e in meetings)
        total = 0
        current_start = current_end = None
        for start, end in meetings:
                if current_start is None:
                        current_start, current_end = start, end
                elif start <= current_end:
                        current_end = max(current_end, end)
                else:
                        total += current_end - current_start
                        current_start, current_end = start, end
        if current_start is not None:
                total += current_end - current_start
        return total


__all__ = [
        "find_conflicts", "can_add", "max_concurrent",
        "free_slots", "total_busy",
]
