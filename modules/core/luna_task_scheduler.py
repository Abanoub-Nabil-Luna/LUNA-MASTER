"""luna_task_scheduler — مجدول المهام.

أقل زمن مع فاصل تبريد. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import Counter


def least_interval(tasks, cooldown):
        "أقل فترات زمنية لإكمال المهام."
        tasks = list(tasks)
        cooldown = int(cooldown)
        if cooldown < 0:
                raise ValueError("cooldown must be >= 0")
        if not tasks:
                return 0
        counts = Counter(tasks)
        max_count = max(counts.values())
        max_tasks = sum(1 for count in counts.values() if count == max_count)
        return max(len(tasks), (max_count - 1) * (cooldown + 1) + max_tasks)


def round_robin_schedule(tasks, quantum):
        "ترتيب تنفيذ تناوب مبسط."
        quantum = int(quantum)
        if quantum <= 0:
                raise ValueError("quantum must be positive")
        queue = list(tasks)
        order = []
        while queue:
                task = queue.pop(0)
                order.append(task)
                rest = task[1:] if isinstance(task, (list, tuple)) else None
                if rest:
                        queue.append(rest)
        return order


def completion_times(durations, workers):
        "أزمنة إكمال بالعاملين (توزيع جشع)."
        durations = list(durations)
        workers = int(workers)
        if workers <= 0:
                raise ValueError("workers must be positive")
        loads = [0] * workers
        for duration in sorted(durations, reverse=True):
                index = loads.index(min(loads))
                loads[index] += duration
        return max(loads)


def is_schedule_valid(schedule, dependencies):
        "هل جدول يحترم الاعتماديات؟"
        positions = {task: index for index, task in enumerate(schedule)}
        if len(positions) != len(schedule):
                return False
        for before, after in dependencies:
                if before not in positions or after not in positions:
                        return False
                if positions[before] >= positions[after]:
                        return False
        return True


__all__ = [
        "least_interval", "round_robin_schedule", "completion_times",
        "is_schedule_valid",
]
