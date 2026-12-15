# -*- coding: utf-8 -*-
"""دورة حياة المهمة الموحّدة — أساس واحد تشترك فيه كل الوكلاء القادمين.

هذه **عقود وحالة مهمة** (Task + TaskRunner مصغّر) — وليست وكيل مهام فعّالاً.
لا يوجد هنا تخطيط أو تنفيذ ذكاء اصطناعي؛ الوكلاء المستقبليون يبنون فوق هذه
الحالة المشتركة بدلاً من اختراع أنظمة حالة متضاربة.

الحالات القياسية والانتقالات المسموحة معرّفة في TASK_STATES / TASK_TRANSITIONS.
"""
from __future__ import annotations

import copy
import math
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from .events import Event
from .secrets import scrub_text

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
    # مهمة لم تبدأ بعد: لا إلغاء منها — الإلغاء يتطلب دخول دورة الحياة أولًا
    # (عقد التحصين: بلا تعديل بيانات الإلغاء لمهمة لم تُشغَّل).
    CREATED: {PLANNING, READY},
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


_MAX_TASK_LOG_ENTRIES = 1_000
_MAX_TASK_TEXT_CHARS = 2_000
_MAX_TASK_EVENTS = 1_000
_MAX_TASK_ERRORS = 1_000


def _safe_task_text(value: object, *, limit: int = _MAX_TASK_TEXT_CHARS) -> str:
    try:
        return scrub_text(str(value or ""), max_chars=limit)
    except Exception:
        return "[REDACTION_UNAVAILABLE]"


def _append_bounded(items: list, value: object, *, limit: int) -> None:
    items.append(value)
    if len(items) > limit:
        del items[:-limit]


def _safe_task_value(value: object) -> object:
    """Copy bounded task evidence while scrubbing every nested string value."""
    nodes = [0]
    active: set[int] = set()

    def visit(item: object, depth: int = 0) -> object:
        nodes[0] += 1
        if nodes[0] > 1_000:
            return "[TRUNCATED]"
        if depth > 8:
            return "[MAX_DEPTH]"
        if isinstance(item, str):
            return _safe_task_text(item)
        if item is None or isinstance(item, (bool, int)):
            return item
        if isinstance(item, float):
            return item if math.isfinite(item) else "[NON_FINITE_NUMBER]"
        if isinstance(item, dict):
            identity = id(item)
            if identity in active:
                return "[CYCLE]"
            active.add(identity)
            result = {}
            for index, (key, nested) in enumerate(item.items()):
                if index >= 200:
                    result["[TRUNCATED]"] = True
                    break
                safe_key = _safe_task_text(key, limit=120)
                result[safe_key] = visit(nested, depth + 1)
            active.remove(identity)
            return result
        if isinstance(item, (list, tuple)):
            identity = id(item)
            if identity in active:
                return ["[CYCLE]"]
            active.add(identity)
            result = [visit(nested, depth + 1) for nested in item[:200]]
            if len(item) > 200:
                result.append("[TRUNCATED]")
            active.remove(identity)
            return result
        return _safe_task_text(item)

    return visit(value)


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
        safe_message = _safe_task_text(message)
        _append_bounded(
            self.execution_log,
            f'{_now()} {safe_message}',
            limit=_MAX_TASK_LOG_ENTRIES,
        )
        self.updated_at = _now()

    def is_terminal(self) -> bool:
        return self.state in TERMINAL_STATES


class TaskRunner:
    """آلة حالة مهمة واحدة — انتقالات ذرّية وبيانات تشخيصية منقحة."""

    def __init__(self, task: Task, event_bus=None):
        if not isinstance(task, Task):
            raise TypeError("task must be a Task instance")
        self._task = task
        self._bus = event_bus
        self._lock = threading.RLock()
        self._publish_event("task.created", {"task_id": task.id})

    @property
    def task(self) -> Task:
        """Return a defensive snapshot; callers cannot mutate the live state machine."""
        with self._lock:
            return copy.deepcopy(self._task)

    def _ensure_transition_locked(self, new_state: str) -> None:
        if new_state not in TASK_STATES:
            raise IllegalTransition(f"unknown state: {new_state!r}")
        current = self._task.state
        if current not in TASK_TRANSITIONS or new_state not in TASK_TRANSITIONS[current]:
            raise IllegalTransition(
                f"{self._task.id}: {current} -> {new_state} is not allowed"
            )

    def _transition_locked(self, new_state: str, note: str = "") -> None:
        self._ensure_transition_locked(new_state)
        self._task.state = new_state
        self._task.updated_at = _now()
        safe_note = _safe_task_text(note, limit=500) if note else ""
        self._task.log(
            f"transition -> {new_state}" + (f" ({safe_note})" if safe_note else "")
        )

    def _publish_event(self, name: str, payload: dict) -> None:
        if self._bus is None:
            return
        try:
            self._bus.publish(name, payload, source="task_runner")
        except Exception:
            return
        with self._lock:
            _append_bounded(self._task.events, name, limit=_MAX_TASK_EVENTS)

    def _emit_state_event(self, new_state: str) -> None:
        name = {
            PLANNING: None,
            READY: None,
            RUNNING: None,
            WAITING_FOR_APPROVAL: None,
            VERIFYING: None,
            COMPLETED: "task.completed",
            FAILED: "task.failed",
            CANCELLED: "task.cancelled",
        }.get(new_state)
        if name is None:
            return
        with self._lock:
            payload = {"task_id": self._task.id}
            if new_state == FAILED:
                payload["error"] = (
                    self._task.errors[-1] if self._task.errors else "unknown"
                )
        self._publish_event(name, payload)

    # --- عمليات موحدة --------------------------------------------------------
    def transition(self, new_state: str, note: str = "") -> None:
        with self._lock:
            self._transition_locked(new_state, note=note)
        self._emit_state_event(new_state)

    def start_planning(self) -> None:
        self.transition(PLANNING)

    def mark_ready(self, plan: list | None = None) -> None:
        if plan is not None and not isinstance(plan, list):
            raise TypeError("plan must be a list")
        try:
            safe_plan = _safe_task_value(copy.deepcopy(plan)) if plan is not None else None
        except Exception as exc:
            raise TypeError("plan could not be copied safely") from exc
        with self._lock:
            self._ensure_transition_locked(READY)
            if safe_plan is not None:
                self._task.plan = safe_plan
            self._transition_locked(READY)

    def start(self) -> None:
        with self._lock:
            self._ensure_transition_locked(RUNNING)
            if not self._task.plan and self._task.state == READY:
                # مهمة بلا خطة = خطة بخطوة واحدة (الهدف نفسه) — موثقة لا مخفية
                self._task.plan = [self._task.goal]
            self._transition_locked(RUNNING)

    def report_progress(self, progress: float, note: str = "") -> None:
        if isinstance(progress, bool) or not isinstance(progress, (int, float)):
            raise ValueError("progress must be a finite number within [0, 1]")
        try:
            value = float(progress)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("progress must be a finite number within [0, 1]") from exc
        if not math.isfinite(value) or not 0.0 <= value <= 1.0:
            raise ValueError("progress must be a finite number within [0, 1]")
        safe_note = _safe_task_text(note, limit=500) if note else ""
        with self._lock:
            self._task.progress = value
            if safe_note:
                self._task.log(f"progress {value:.0%}: {safe_note}")
            self._task.current_step = max(
                self._task.current_step,
                min(
                    int(value * max(len(self._task.plan), 1)),
                    len(self._task.plan),
                ),
            )
            task_id = self._task.id
        self._publish_event(
            "task.progress",
            {"task_id": task_id, "progress": round(value, 4)},
        )

    def request_approval(self, action: str) -> None:
        """يطلب موافقة — لا تُنشأ ميتاداتا انتظار قبل قبول الانتقال."""
        safe_action = _safe_task_text(action, limit=1_000)
        with self._lock:
            self._ensure_transition_locked(WAITING_FOR_APPROVAL)
            self._transition_locked(WAITING_FOR_APPROVAL, note=safe_action)
            self._task.approval = {"action": safe_action, "decision": "pending"}
            task_id = self._task.id
        self._publish_event(
            "task.needs_approval",
            {"task_id": task_id, "action": safe_action},
        )

    def resolve_approval(self, approved: bool, reason: str = "") -> None:
        """يحسم الموافقة ذريًا: موافقة → استئناف؛ رفض → إلغاء."""
        if not isinstance(approved, bool):
            raise TypeError("approved must be bool")
        safe_reason = _safe_task_text(reason, limit=1_000) if reason else ""
        new_state = RUNNING if approved else CANCELLED
        with self._lock:
            self._ensure_transition_locked(new_state)
            action = self._task.approval.get("action", "")
            self._transition_locked(
                new_state,
                note="approval granted" if approved else "approval denied",
            )
            self._task.approval = {
                "action": action,
                "decision": "approved" if approved else "denied",
                "reason": safe_reason,
            }
            self._task.log(
                f"approval {'approved' if approved else 'denied'}: {safe_reason}"
            )
        self._emit_state_event(new_state)

    def verify(self, verification: dict) -> None:
        """النجاح يتطلب bool صريحًا؛ الحالة والميتاداتا تُحدّثان ذريًا."""
        if not isinstance(verification, dict):
            raise TypeError("verification must be a dict with explicit evidence")
        try:
            safe_verification = _safe_task_value(copy.deepcopy(verification))
        except Exception as exc:
            raise TypeError("verification could not be copied safely") from exc
        passed = safe_verification.get("passed")
        failure: str | None = None
        if passed is False:
            failure = _safe_task_text(
                safe_verification.get("error", "verification failed")
            )
        elif passed is not True:
            failure = _safe_task_text(
                f"verification not explicitly passed: {passed!r}"
            )
        if failure is not None:
            safe_verification["error"] = failure

        final_state = COMPLETED if passed is True else FAILED
        with self._lock:
            # تحقق الانتقالين قبل تغيير أي ميتاداتا؛ رفض الانتقال لا يترك حالة وسطية.
            self._ensure_transition_locked(VERIFYING)
            if final_state != VERIFYING:
                if final_state not in TASK_TRANSITIONS[VERIFYING]:
                    raise IllegalTransition(
                        f"{self._task.id}: VERIFYING -> {final_state} is not allowed"
                    )
            self._transition_locked(VERIFYING)
            self._task.verification = safe_verification
            if passed is True:
                self._transition_locked(COMPLETED)
                self._task.progress = 1.0
                self._task.current_step = len(self._task.plan)
            else:
                _append_bounded(
                    self._task.errors,
                    failure or "verification failed",
                    limit=_MAX_TASK_ERRORS,
                )
                self._transition_locked(
                    FAILED,
                    note="verification failed" if passed is False
                    else "verification evidence invalid",
                )
        self._emit_state_event(final_state)

    def fail(self, error: str) -> None:
        safe_error = _safe_task_text(error)
        with self._lock:
            self._ensure_transition_locked(FAILED)
            _append_bounded(self._task.errors, safe_error, limit=_MAX_TASK_ERRORS)
            self._transition_locked(FAILED, note=safe_error)
        self._emit_state_event(FAILED)

    def cancel(self, reason: str = "") -> None:
        safe_reason = _safe_task_text(reason, limit=1_000) if reason else ""
        with self._lock:
            self._ensure_transition_locked(CANCELLED)
            self._task.cancellation_requested = True
            self._transition_locked(CANCELLED, note=safe_reason or "user requested")
        self._emit_state_event(CANCELLED)


# ── عقد حالة الطبقة التشغيلية (توحيد D-07) ──────────────────────────────────
# TaskOrchestrator في modules/core/loky_foundation.py (الواجهة الحية عبر main.py)
# يخزّن الحالات بصيغة lowercase داخل lok_data/foundation/tasks.json. هذا القسم
# هو **المصدر الوحيد** لمفردات الطبقة التشغيلية وانتقالاتها: TaskOrchestrator
# يشتق VALID_STATES/TERMINAL_STATES منه ويفرض الانتقالات عبر
# legal_orchestrator_transition — لا تعريفات متوازية بعد اليوم.
# الجسر إلى المفردات الكانونية (Task/TaskRunner أعلاه) موثق في
# ORCHESTRATOR_STATE_ALIASES. الجداول أدناه تصف السلوك الفعلي القائم كما هو —
# التوحيد هنا توثيق وفرض، لا تغيير سلوك.

ORCH_PENDING = 'pending'
ORCH_WAITING_APPROVAL = 'waiting_approval'
ORCH_RUNNING = 'running'
ORCH_COMPLETED = 'completed'
ORCH_FAILED = 'failed'
ORCH_CANCELLED = 'cancelled'

ORCHESTRATOR_STATES = (ORCH_PENDING, ORCH_WAITING_APPROVAL, ORCH_RUNNING,
                       ORCH_COMPLETED, ORCH_FAILED, ORCH_CANCELLED)
ORCHESTRATOR_TERMINAL_STATES = (ORCH_COMPLETED, ORCH_FAILED, ORCH_CANCELLED)

# مستوى الخطوة: انتقالات فعلية في TaskOrchestrator.
# - pending → waiting_approval (خطر high/critical ينتظر موافقة) | running | cancelled
# - waiting_approval → running (بعد الموافقة) | cancelled (رفض/إلغاء)
# - running → completed | failed | pending (استرداد بعد عطل — recover_stale_tasks)
#             | cancelled (إلغاء مهمة أثناء تنفيذ خطوة)
# - completed/failed/cancelled نهائية.
ORCHESTRATOR_STEP_TRANSITIONS: dict = {
    ORCH_PENDING: {ORCH_WAITING_APPROVAL, ORCH_RUNNING, ORCH_CANCELLED},
    ORCH_WAITING_APPROVAL: {ORCH_RUNNING, ORCH_CANCELLED},
    ORCH_RUNNING: {ORCH_COMPLETED, ORCH_FAILED, ORCH_PENDING, ORCH_CANCELLED},
    ORCH_COMPLETED: set(),
    ORCH_FAILED: set(),
    ORCH_CANCELLED: set(),
}

# مستوى المهمة: انتقالات فعلية في TaskOrchestrator.
# - pending → running | cancelled
# - running → completed (اكتمال كل الخطوات) | pending (اكتملت خطوة وبقيت أخرى)
#             | failed (فشل خطوة) | cancelled
# - failed → running | pending: المهمة ليست نهائية عند فشل خطوة؛ إعادة تنفيذ
#            خطوة أخرى جائزة. (لا failed → completed: الخطوة الفاشلة لا تُعاد
#            تنفيذها في السلوك الحالي، فلا تكتمل المهمة بعد فشل — محاكاة أمينة.)
#            TERMINAL_STATES تعني هنا "خارج قوائم الانتظار والإلغاء" — وليست
#            "مستحيلة الانتقال".
# - completed/cancelled نهائيتان فعلًا.
# ملاحظة: waiting_approval حالة خطوة فقط — لا تُسند للحالة على مستوى المهمة.
ORCHESTRATOR_TASK_TRANSITIONS: dict = {
    ORCH_PENDING: {ORCH_RUNNING, ORCH_CANCELLED},
    ORCH_RUNNING: {ORCH_COMPLETED, ORCH_PENDING, ORCH_FAILED, ORCH_CANCELLED},
    ORCH_FAILED: {ORCH_RUNNING, ORCH_PENDING},
    ORCH_COMPLETED: set(),
    ORCH_CANCELLED: set(),
}

_ORCHESTRATOR_SCOPES = {'step': ORCHESTRATOR_STEP_TRANSITIONS,
                        'task': ORCHESTRATOR_TASK_TRANSITIONS}

# جسر المفردات: حالة الطبقة التشغيلية ↔ الحالة الكانونية أعلاه.
ORCHESTRATOR_STATE_ALIASES: dict = {
    ORCH_PENDING: READY,
    ORCH_WAITING_APPROVAL: WAITING_FOR_APPROVAL,
    ORCH_RUNNING: RUNNING,
    ORCH_COMPLETED: COMPLETED,
    ORCH_FAILED: FAILED,
    ORCH_CANCELLED: CANCELLED,
}


def legal_orchestrator_transition(old_state: str, new_state: str, *,
                                  scope: str = 'step') -> bool:
    """هل الانتقال مسموح في عقد الطبقة التشغيلية؟ (حالة غير معروفة = غير مسموح)"""
    table = _ORCHESTRATOR_SCOPES.get(scope)
    if table is None:
        raise ValueError(f'unknown orchestrator scope: {scope!r}')
    return new_state in table.get(old_state, set())
