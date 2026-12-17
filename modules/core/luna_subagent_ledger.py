# -*- coding: utf-8 -*-
"""سجل تشغيل الوكلاء الفرعيين (النظام 3) — قaida حالات خالص بلا خيوط ولا I/O.

منسق الوكلاء يحتاج مصدر حقيقة واحد لحالة التشغيلات: مَن جاهز للبدء،
مَن ينتظر مَن، وماذا يحدث للتابعين عند إلغاء سلف. هذه الوحدة ذلك السجل:
آليات حالة واعتماديات وأولويات قابلة للاختبار offscreen بالكامل،
والتشغيل الفعلي يبقى مسؤول الطبقة الحية فوقها.

العقد:
- كل تشغيل run_id فريد، وأولويته int (الأصغر يعمل أولًا)، واعتمادياته
  run_ids سبق تسجيلها — فلا يمكن بناء دورة إطلاقًا (الأسبقية الزمنية تحمي).
- آلة الحالة صارمة: pending → running → done|failed|cancelled،
  وأي انتقال مخالف يُرفض بقيمة خطأ لا باستثناء (لعرضه في اللوحة).
- الإلغاء متسلسل: إلغاء سلف يلغي كل تابعاته المعلقة انتقالًا عبر الرسم.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Mapping

__all__ = ["LedgerError", "RunRecord", "SubagentLedger"]

PENDING = "pending"
RUNNING = "running"
DONE = "done"
FAILED = "failed"
CANCELLED = "cancelled"
TERMINAL = (DONE, FAILED, CANCELLED)
ACTIVE_STATES = (PENDING, RUNNING)

_TRANSITIONS = {
    PENDING: {RUNNING, CANCELLED},
    RUNNING: {DONE, FAILED, CANCELLED},
    DONE: set(),
    FAILED: set(),
    CANCELLED: set(),
}


class LedgerError(Exception):
    """خطأ استخدام صريح (تكرار، مجهول، اعتمادية على ذات) — للبرمجة لا للوحة."""


@dataclass(frozen=True)
class RunRecord:
    """سجل تشغيل غير قابل للتعديل؛ السجل نفسه يحمل الحالة الحالية."""

    run_id: str
    role: str
    priority: int
    depends_on: tuple[str, ...] = ()


@dataclass
class _Entry:
    record: RunRecord
    state: str = PENDING
    order: int = 0


class SubagentLedger:
    """سجل حالات تشغيل الوكلاء الفرعيين — مصدر الحقيقة الوحيد للتزامن المنطقي."""

    def __init__(self) -> None:
        self._entries: dict[str, _Entry] = {}
        self._dependents: dict[str, set[str]] = {}
        self._counter = 0

    # -- التسجيل -------------------------------------------------------------
    def register(
        self,
        run_id: str,
        role: str,
        priority: int = 100,
        depends_on: Iterable[str] = (),
    ) -> RunRecord:
        """يسجل تشغيلًا جديدًا pending؛ يعيد سجله الثابت.

        القواعد: run_id غير مكرر، role غير فارغ، وكل اعتمادية مسجلة سابقًا.
        لأن الاعتماديات تسبق التابع زمنيًا فلا دورة ممكنة — يُوثق ذلك بالبناء.
        """
        run_id = str(run_id).strip()
        role = str(role).strip()
        if not run_id:
            raise LedgerError("run_id مطلوب")
        if not role:
            raise LedgerError("role مطلوب")
        if run_id in self._entries:
            raise LedgerError(f"run_id مكرر: {run_id}")
        deps = tuple(dict.fromkeys(str(d).strip() for d in depends_on if str(d).strip()))
        for dep in deps:
            if dep == run_id:
                raise LedgerError("الاعتمادية على الذات مرفوضة")
            if dep not in self._entries:
                raise LedgerError(f"اعتمادية غير مسجلة: {dep}")
        self._counter += 1
        record = RunRecord(run_id=run_id, role=role, priority=int(priority), depends_on=deps)
        self._entries[run_id] = _Entry(record=record, order=self._counter)
        for dep in deps:
            self._dependents.setdefault(dep, set()).add(run_id)
        return record

    # -- القراءة ---------------------------------------------------------------
    def state_of(self, run_id: str) -> str:
        entry = self._entries.get(run_id)
        if entry is None:
            raise LedgerError(f"تشغيل غير مسجل: {run_id}")
        return entry.state

    def record_of(self, run_id: str) -> RunRecord:
        entry = self._entries.get(run_id)
        if entry is None:
            raise LedgerError(f"تشغيل غير مسجل: {run_id}")
        return entry.record

    def ready(self) -> list[RunRecord]:
        """المعلقة التي اكتملت كل اعتمادياتها، بترتيب (أولوية، أسبقية تسجيل)."""
        ready: list[_Entry] = []
        for entry in self._entries.values():
            if entry.state != PENDING:
                continue
            if all(self._entries[dep].state == DONE for dep in entry.record.depends_on):
                ready.append(entry)
        ready.sort(key=lambda e: (e.record.priority, e.order))
        return [e.record for e in ready]

    def blocked(self) -> list[dict]:
        """المعلقة التي تنتظر اعتمادياتها أو عالقة خلف فاشل/ملغى — بشفافية السبب."""
        rows: list[dict] = []
        for entry in self._entries.values():
            if entry.state != PENDING:
                continue
            reasons: list[str] = []
            for dep in entry.record.depends_on:
                dep_state = self._entries[dep].state
                if dep_state == DONE:
                    continue
                if dep_state == PENDING:
                    reasons.append(f"ينتظر {dep}")
                elif dep_state == RUNNING:
                    reasons.append(f"يعتمد على جارٍ: {dep}")
                else:
                    reasons.append(f"عالق خلف {dep_state}: {dep}")
            if reasons:
                rows.append({"run_id": entry.record.run_id, "reasons": reasons})
        rows.sort(key=lambda row: row["run_id"])
        return rows

    # -- الانتقالات -------------------------------------------------------------
    def _transition(self, run_id: str, target: str) -> None:
        entry = self._entries.get(run_id)
        if entry is None:
            raise LedgerError(f"تشغيل غير مسجل: {run_id}")
        if target not in _TRANSITIONS[entry.state]:
            raise LedgerError(f"انتقال مرفوض: {entry.state} → {target} لـ {run_id}")
        entry.state = target

    def start(self, run_id: str) -> None:
        self._transition(run_id, RUNNING)

    def complete(self, run_id: str) -> None:
        self._transition(run_id, DONE)

    def fail(self, run_id: str) -> None:
        self._transition(run_id, FAILED)

    def cancel(self, run_id: str) -> list[str]:
        """إلغاء تشغيل وكل تابعياته المعلقة انتقالًا — يعيد ids ما أُلغي.

        التابعيات الجارية تُشطب أيضًا (إشارة إلغاء للطبقة الحية)، أما
        المنتهية فتبقى بحالتها — الماضي لا يُعاد كتابته في سجل حالات.
        """
        entry = self._entries.get(run_id)
        if entry is None:
            raise LedgerError(f"تشغيل غير مسجل: {run_id}")
        cancelled: list[str] = []
        if entry.state in ACTIVE_STATES:
            self._transition(run_id, CANCELLED)
            cancelled.append(run_id)
        stack = sorted(self._dependents.get(run_id, ()))
        while stack:
            current = stack.pop(0)
            current_entry = self._entries[current]
            if current_entry.state in ACTIVE_STATES:
                self._transition(current, CANCELLED)
                cancelled.append(current)
                stack.extend(sorted(self._dependents.get(current, ())))
            elif current_entry.state == PENDING:
                self._transition(current, CANCELLED)
                cancelled.append(current)
                stack.extend(sorted(self._dependents.get(current, ())))
        return cancelled

    # -- إجماليات -------------------------------------------------------------
    def summary(self) -> dict:
        counts: dict[str, int] = {state: 0 for state in (PENDING, RUNNING, DONE, FAILED, CANCELLED)}
        for entry in self._entries.values():
            counts[entry.state] += 1
        return {"total": len(self._entries), **counts}

    def integrity_check(self) -> list[str]:
        """فحص تناسق داخلي — يُستدعى في الاختبارات وقبل عرض اللوحة."""
        problems: list[str] = []
        for run_id, entry in self._entries.items():
            for dep in entry.record.depends_on:
                if dep not in self._entries:
                    problems.append(f"{run_id}: اعتمادية مفقودة {dep}")
                elif entry.state == DONE and self._entries[dep].state != DONE:
                    problems.append(f"{run_id}: تم والده غير مكتمل {dep}")
        if self._counter < len(self._entries):
            problems.append("عدّاد الترتيب أقل من عدد المدخلات")
        return problems
