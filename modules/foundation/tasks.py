# -*- coding: utf-8 -*-
"""دورة حياة المهمة الموحّدة — أساس واحد تشترك فيه كل الوكلاء القادمين.

هذه **عقود وحالة مهمة** (Task + TaskRunner مصغّر) — وليست وكيل مهام فعّالاً.
لا يوجد هنا تخطيط أو تنفيذ ذكاء اصطناعي؛ الوكلاء المستقبليون يبنون فوق هذه
الحالة المشتركة بدلاً من اختراع أنظمة حالة متضاربة.

الحالات القياسية والانتقالات المسموحة معرّفة في TASK_STATES / TASK_TRANSITIONS.
"""
from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

CREATED = 'CREATED'
PLANNING = 'PLANNING'
READY = 'READY'
RUNNING = 'RUNNING'
WAITING_FOR_APPROVAL = 'WAITING_FOR_APPROVAL'
VERIFYING = 'VERIFYING'
COMPLETED = 'COMPLETED'
FAILED = 'FAILED'
CANCELLED = 'CANCELLED'

TASK_STATES = (CREATED, PLANNING, READY, RUNNING, WAITING_FOR_APPROVAL,
               VERIFYING, COMPLETED, FAILED, CANCELLED)

# الانتقالات القانونية — أي شيء آخر يُرفض (خطأ برمجي وليس صمتًا).
TASK_TRANSITIONS: dict = {
    CREATED: {PLANNING, READY, CANCELLED},
    PLANNING: {READY, FAILED, CANCELLED},
    READY: {RUNNING, CANCELLED},
    RUNNING: {WAITING_FOR_APPROVAL, VERIFYING, FAILED, CANCELLED},
    WAITING_FOR_APPROVAL: {RUNNING, CANCELLED},  # موافقة → استئناف، رفض → إلغاء
    VERIFYING: {COMPLETED, FAILED, RUNNING},     # فشل التحقق قد يعيد التنفيذ
    COMPLETED: set(),
    FAILED: set(),          # إعادة المحاولة = مهمة جديدة تربط أصلاً بـretry_of
    CANCELLED: set(),
}

# الحالات النهائية (لا انتقال منها).
TERMINAL_STATES = (COMPLETED, FAILED, CANCELLED)


class IllegalTransition(RuntimeError):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Task:
    """حالة المهمة — البيانات الموحدة التي يتفق عليها كل وكيل مستقبلي."""
    goal: str
    id: str = field(default_factory=lambda: f'task-{uuid.uuid4().hex[:12]}')
    state: str = CREATED
    plan: list = field(default_factory=list)          # خطوات نصية/مهام فرعية
    current_step: int = 0
    required_capabilities: tuple = ()
    permissions: tuple = ()
    progress: float = 0.0                              # 0.0 → 1.0
    events: list = field(default_factory=list)         # أسماء أحداث أُطلقت
    results: dict = field(default_factory=dict)
    errors: list = field(default_factory=list)
    execution_log: list = field(default_factory=list)  # أسطر تتبع زمنية
    verification: dict = field(default_factory=dict)
    retry_of: str = ''
    cancellation_requested: bool = False
    approval: dict = field(default_factory=dict)       # قرار الموافقة الأخير
    created_at: str = field(default_factory=_now)
    updated_at: str = field(default_factory=_now)

    def log(self, message: str) -> None:
        self.execution_log.append(f'{_now()} {message}')
        self.updated_at = _now()

    def is_terminal(self) -> bool:
        return self.state in TERMINAL_STATES


class TaskRunner:
    """آلة حالة مهمة واحدة — يفرض الانتقالات القانونية ويطلق أحداثًا على EventBus."""

    def __init__(self, task: Task, event_bus=None):
        self._task = task
        self._bus = event_bus
        self._lock = threading.RLock()
        if self._bus is not None:
            try:
                self._bus.publish('task.created', {'task_id': task.id}, source='task_runner')
                task.events.append('task.created')
            except Exception:
                pass

    @property
    def task(self) -> Task:
        return self._task

    def transition(self, new_state: str, note: str = '') -> None:
        with self._lock:
            t = self._task
            if new_state not in TASK_STATES:
                raise IllegalTransition(f'unknown state: {new_state!r}')
            if new_state not in TASK_TRANSITIONS[t.state]:
                raise IllegalTransition(f'{t.id}: {t.state} -> {new_state} is not allowed')
            t.state = new_state
            t.updated_at = _now()
            t.log(f'transition -> {new_state}' + (f' ({note})' if note else ''))
        self._emit_state_event(new_state)

    def _emit_state_event(self, new_state: str) -> None:
        if self._bus is None:
            return
        name = {
            PLANNING: None,
            READY: None,
            RUNNING: None,
            WAITING_FOR_APPROVAL: None,
            VERIFYING: None,
            COMPLETED: 'task.completed',
            FAILED: 'task.failed',
            CANCELLED: 'task.cancelled',
        }.get(new_state)
        if name is None:
            return
        payload = {'task_id': self._task.id}
        if new_state == FAILED:
            payload['error'] = (self._task.errors[-1] if self._task.errors else 'unknown')
        try:
            self._bus.publish(name, payload, source='task_runner')
            self._task.events.append(name)
        except Exception:
            pass  # تعطّل الناقل لا يفسد حالة المهمة

    # --- عمليات موحدة --------------------------------------------------------
    def start_planning(self) -> None:
        self.transition(PLANNING)

    def mark_ready(self, plan: list | None = None) -> None:
        if plan is not None:
            self._task.plan = list(plan)
        self.transition(READY)

    def start(self) -> None:
        if not self._task.plan and self._task.state == READY:
            # مهمة بلا خطة = خطة بخطوة واحدة (الهدف نفسه) — موثقة لا مخفية
            self._task.plan = [self._task.goal]
        self.transition(RUNNING)

    def report_progress(self, progress: float, note: str = '') -> None:
        if not 0.0 <= progress <= 1.0:
            raise ValueError('progress must be within [0, 1]')
        with self._lock:
            self._task.progress = progress
            if note:
                self._task.log(f'progress {progress:.0%}: {note}')
            self._task.current_step = max(self._task.current_step,
                                          min(int(progress * max(len(self._task.plan), 1)),
                                              len(self._task.plan)))
        if self._bus is not None:
            try:
                self._bus.publish('task.progress',
                                  {'task_id': self._task.id, 'progress': round(progress, 4)},
                                  source='task_runner')
                self._task.events.append('task.progress')
            except Exception:
                pass

    def request_approval(self, action: str) -> None:
        """يطلب موافقة — الحالة تنتقل إلى WAITING_FOR_APPROVAL حتى يُحسم القرار."""
        self.transition(WAITING_FOR_APPROVAL, note=action)
        self._task.approval = {'action': action, 'decision': 'pending'}
        if self._bus is not None:
            try:
                self._bus.publish('task.needs_approval',
                                  {'task_id': self._task.id, 'action': action},
                                  source='task_runner')
                self._task.events.append('task.needs_approval')
            except Exception:
                pass

    def resolve_approval(self, approved: bool, reason: str = '') -> None:
        """يحسم الموافقة: موافقة → استئناف RUNNING؛ رفض → CANCELLED.
        الانتقال أولاً — منع الانتقال لا يترك أي تغيير في الميتاداتا."""
        if approved:
            self.transition(RUNNING, note='approval granted')
        else:
            self.transition(CANCELLED, note='approval denied')
        self._task.approval = {
            'action': self._task.approval.get('action', ''),
            'decision': 'approved' if approved else 'denied',
            'reason': reason,
        }
        self._task.log(f"approval {'approved' if approved else 'denied'}: {reason}")

    def verify(self, verification: dict) -> None:
        """دخول مرحلة التحقق ثم النتيجة تحدد إكمال أو فشل.
        مبدأ صارم: التحقق الناجح يتطلب دليل صريح النوع —
        `بلالعدد` أو نص truthy مثل 'yes' لا يجعل المهمة COMPLETED."""
        if not isinstance(verification, dict):
            raise TypeError('verification must be a dict with explicit evidence')
        passed = verification.get('passed')
        self.transition(VERIFYING)
        self._task.verification = dict(verification)
        if passed is True:
            self.transition(COMPLETED)
            self._task.progress = 1.0
            self._task.current_step = len(self._task.plan)
        elif passed is False:
            # فشل تحقق صريح — رسالة الخطأ المقدَّمة هي الدليل الموثّق.
            self._task.errors.append(
                str(verification.get('error', 'verification failed')))
            self.transition(FAILED, note='verification failed')
        else:
            # أي قيمة عدا bool صريح = دليل غير صالح — لا إكمال بقيمة truthy (fail-closed).
            self._task.errors.append(
                f'verification not explicitly passed: {passed!r}')
            self.transition(FAILED, note='verification evidence invalid')

    def fail(self, error: str) -> None:
        self._task.errors.append(error)
        self.transition(FAILED, note=error)

    def cancel(self, reason: str = '') -> None:
        self._task.cancellation_requested = True
        self.transition(CANCELLED, note=reason or 'user requested')
