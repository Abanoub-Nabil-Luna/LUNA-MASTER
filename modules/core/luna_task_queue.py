"""luna_task_queue — طابور مهام بأولويات ومحاولات إعادة.

داخل الذاكرة، بلا خيوط. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class TaskQueue:
    "طابور أولوية: رقم أصغر = أولوية أعلى."

    def __init__(self):
        self._tasks = []
        self._next_id = 1

    def add(self, payload, priority=5, max_attempts=3):
        "يضيف مهمة ويرجع معرفها."
        priority = int(priority)
        max_attempts = int(max_attempts)
        if max_attempts < 1:
            raise ValueError("max_attempts must be >= 1")
        task = {
            "id": self._next_id,
            "payload": payload,
            "priority": priority,
            "attempts": 0,
            "max_attempts": max_attempts,
            "status": "pending",
        }
        self._next_id += 1
        self._tasks.append(task)
        return task["id"]

    def take(self):
        "يسحب أعلى مهمة أولوية ويجعلها قيد التنفيذ."
        candidates = [t for t in self._tasks if t["status"] == "pending"]
        if not candidates:
            return None
        best = min(candidates, key=lambda t: (t["priority"], t["id"]))
        best["status"] = "running"
        best["attempts"] += 1
        return dict(best)

    def complete(self, task_id):
        "يُنجز مهمة."
        return self._set_status(task_id, "done")

    def fail(self, task_id):
        "يفشل مهمة؛ يعيدها للطابور أو يهجرها."
        task = self._find(task_id)
        if task is None:
            raise ValueError("unknown task: " + str(task_id))
        if task["attempts"] >= task["max_attempts"]:
            task["status"] = "dead"
            return "dead"
        task["status"] = "pending"
        return "requeued"

    def _set_status(self, task_id, status):
        task = self._find(task_id)
        if task is None:
            raise ValueError("unknown task: " + str(task_id))
        task["status"] = status
        return True

    def _find(self, task_id):
        for task in self._tasks:
            if task["id"] == task_id:
                return task
        return None

    def peek(self, status=None):
        "ينظر دون سحب."
        for task in self._tasks:
            if status is None or task["status"] == status:
                return dict(task)
        return None

    def count(self, status=None):
        "عدد المهام (حسب حالة اختيارية)."
        if status is None:
            return len(self._tasks)
        return sum(1 for t in self._tasks if t["status"] == status)

    def pending_ids(self):
        "معرفات المعلقة بترتيب الأولوية."
        pendings = [t for t in self._tasks if t["status"] == "pending"]
        pendings.sort(key=lambda t: (t["priority"], t["id"]))
        return [t["id"] for t in pendings]

    def dead_tasks(self):
        "المه المهجورة."
        return [dict(t) for t in self._tasks if t["status"] == "dead"]

    def clear_done(self):
        "يحذف المنجزة."
        self._tasks = [t for t in self._tasks if t["status"] != "done"]

    def stats(self):
        "ملخص عددي بالحالات."
        out = {}
        for task in self._tasks:
            out[task["status"]] = out.get(task["status"], 0) + 1
        return out


__all__ = ["TaskQueue"]
