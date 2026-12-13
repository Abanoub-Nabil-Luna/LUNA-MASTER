# -*- coding: utf-8 -*-
"""مشغّل المهام الدائم — Durable Task Runner: نقاط حفظ لكل خطوة واستئناف بعد العطل.

الفجوة التي يسدها (تقرير Proactive Core §6.3): المهام عند إعادة التشغيل تصبح
interrupted ولا تُستأنف؛ لا يوجد checkpoint لكل خطوة ولا backoff موحد ولا
dead-letter. يبني هذا المشغّل فوق مفردات `foundation.tasks` (نفس الحالات
والانتقالات عبر legal_orchestrator_transition) ولا يخترع قاموسًا موازيًا.

المبادئ:
- كل خطوة تُحفظ على القرص قبل تنفيذها وبعدها — حفظ ذري (ملف مؤقت + replace)،
  وفشل التخزين يوقف الخطوة بخطأ ظاهر لا يُبتلع.
- مفتاح idempotency لكل خطوة: يُوثّق ويُمرر للـexecutor، ويمنع إعادة الخطوات
  المكتملة. الخطوة التي كانت `running` وقت الانهيار لا تُعاد تلقائيًا أبدًا:
  بروتوكول مصالحة صريح — `run_task` يرفض حتى يصرّح الـexecutor بضمان
  التكرار الآمن (`allow_rerun_running=True`).
- retry/backoff للأخطاء المؤقتة فقط؛ نهائية (ValueError/KeyError/TypeError)
  تفشل فورًا. تجاوز الحد الأقصى = dead-letter.
- pause/resume/cancel؛ الاستئناف من القرص بإعادة بناء الحالة.
- الأحداث عبر EventBus ('durable.task_updated') — لا لمس لـQt أبدًا.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from modules.foundation.events import EventBus

# مفردات الحالة مشتقة من العقد المركزي — لا تعريف مواز.
from modules.foundation.tasks import (ORCH_CANCELLED, ORCH_COMPLETED,
                                      ORCH_FAILED, ORCH_PENDING,
                                      ORCH_RUNNING,
                                      legal_orchestrator_transition)

FINAL_ERROR_TYPES = (ValueError, KeyError, TypeError)
TEMPORARY_ERROR_TYPES = (RuntimeError, ConnectionError, TimeoutError, OSError)
MAX_ATTEMPTS_CAP = 10
MAX_STEPS_CAP = 200

# معرّف المهمة الصالح: أحرف/أرقام/نقطة/شرطة سفلية/شرطة — بلا فواصل مسارات.
TASK_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$')


class DurableRunnerError(ValueError):
    pass


def _valid_task_id(task_id: Any) -> str:
    """يحصر شكل معرّف المهمة قبل أي وصول للقرص — يرفض ../ والقيم غير الصالحة."""
    tid = str(task_id or '').strip()
    if not TASK_ID_RE.match(tid) or '..' in tid:
        raise DurableRunnerError(f'invalid task id: {task_id!r}')
    return tid


@dataclass
class DurableStep:
    """خطوة واحدة — تُحفظ كما هي على القرص (JSON-safe)."""
    id: str
    name: str
    payload: Any = None
    idempotency_key: str = ''
    status: str = ORCH_PENDING        # pending | running | completed | failed | cancelled
    attempts: int = 0
    result: str = ''
    error: str = ''
    completed_at: str = ''

    def to_dict(self) -> dict:
        return {
            'id': self.id, 'name': self.name,
            'payload': self.payload if isinstance(self.payload, (dict, list, str, int, float, bool)) else str(self.payload),
            'idempotency_key': self.idempotency_key, 'status': self.status,
            'attempts': self.attempts, 'result': self.result[:4000],
            'error': self.error[:1000], 'completed_at': self.completed_at,
        }

    @staticmethod
    def from_dict(raw: dict) -> 'DurableStep':
        return DurableStep(
            id=str(raw.get('id', ''))[:80], name=str(raw.get('name', ''))[:200],
            payload=raw.get('payload'),
            idempotency_key=str(raw.get('idempotency_key', ''))[:200],
            status=str(raw.get('status', ORCH_PENDING)),
            attempts=max(0, int(raw.get('attempts', 0) or 0)),
            result=str(raw.get('result', ''))[:4000],
            error=str(raw.get('error', ''))[:1000],
            completed_at=str(raw.get('completed_at', ''))[:80])


@dataclass
class DurableTask:
    """مهمة دائمة: خطوات + حالة + نقاط حفظ."""
    goal: str
    id: str = field(default_factory=lambda: f'durable-{uuid.uuid4().hex[:12]}')
    state: str = ORCH_PENDING
    steps: list[DurableStep] = field(default_factory=list)
    current_step: int = 0
    created_at: str = field(default_factory=lambda: time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime()))
    updated_at: str = ''
    dead_letter: bool = False
    cancel_requested: bool = False
    pause_requested: bool = False
    reconciliation_required: list[str] = field(default_factory=list)
    log: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            'id': self.id, 'goal': self.goal[:500], 'state': self.state,
            'current_step': self.current_step,
            'steps': [s.to_dict() for s in self.steps],
            'created_at': self.created_at, 'updated_at': self.updated_at,
            'dead_letter': self.dead_letter,
            'cancel_requested': self.cancel_requested,
            'pause_requested': self.pause_requested,
            'reconciliation_required': list(self.reconciliation_required)[:MAX_STEPS_CAP],
            'log': self.log[-50:],
        }


class DurableRunner:
    """منفذ خطوات دائم — نقطة حفظ لكل خطوة، retry مؤقت، dead-letter نهائي."""

    def __init__(self, bus: EventBus, store_dir: str | Path,
                 *, max_attempts: int = 3, base_backoff: float = 0.2,
                 sleep: Callable[[float], None] = time.sleep):
        if bus is None:
            raise DurableRunnerError('EventBus is required')
        self._bus = bus
        self._store_dir = Path(store_dir).expanduser()
        self._max_attempts = max(1, min(int(max_attempts), MAX_ATTEMPTS_CAP))
        self._base_backoff = max(0.01, float(base_backoff))
        self._sleep = sleep
        self._lock = threading.RLock()
        self._tasks: dict[str, DurableTask] = {}
        self._store_dir.mkdir(parents=True, exist_ok=True)

    # --- التخزين ---------------------------------------------------------------
    def _task_path(self, task_id: str) -> Path:
        tid = _valid_task_id(task_id)
        path = self._store_dir / f'{tid}.json'
        if path.resolve().parent != self._store_dir.resolve():
            raise DurableRunnerError(f'task path escapes store dir: {task_id!r}')
        return path

    def _persist(self, task: DurableTask) -> None:
        """حفظ ذري: ملف مؤقت في نفس المجلد ثم replace — فشل التخزين يُرفع
        (مانع لاستمرار الخطوة) ويُوثّق في سجل المهمة، لا يُبتلع."""
        task.updated_at = time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime())
        path = self._task_path(task.id)
        tmp = path.with_name(f'.{path.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp')
        try:
            tmp.write_text(
                json.dumps(task.to_dict(), ensure_ascii=False), encoding='utf-8')
            os.replace(tmp, path)
        except OSError as exc:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass
            task.log.append('checkpoint write failed (disk)')
            raise DurableRunnerError(
                f'checkpoint failed for task {task.id!r}: {exc}') from exc

    # --- الإنشاء والاستئناف ------------------------------------------------------
    def create_task(self, goal: str, steps: list[dict]) -> DurableTask:
        """ينشئ مهمة من خطوات [{name, payload?, idempotency_key?}] — يحفظ فورًا."""
        goal_text = str(goal or '').strip()[:500]
        if not goal_text:
            raise DurableRunnerError('goal is required')
        if not isinstance(steps, list) or not steps:
            raise DurableRunnerError('at least one step is required')
        if len(steps) > MAX_STEPS_CAP:
            raise DurableRunnerError(f'too many steps (max {MAX_STEPS_CAP})')
        task = DurableTask(goal=goal_text)
        for i, raw in enumerate(steps):
            if not isinstance(raw, dict) or not str(raw.get('name', '')).strip():
                raise DurableRunnerError(f'step {i}: name is required')
            task.steps.append(DurableStep(
                id=str(raw.get('id') or f'{task.id}-step-{i + 1}')[:80],
                name=str(raw.get('name', '')).strip()[:200],
                payload=raw.get('payload'),
                idempotency_key=str(raw.get('idempotency_key', ''))[:200]))
        with self._lock:
            self._tasks[task.id] = task
            self._persist(task)
        self._emit(task)
        return task

    def resume_task(self, task_id: str) -> DurableTask:
        """يستأنف مهمة محفوظة من القرص — الخطوات المكتملة لا تُعاد.

        الخطوات التي كانت `running` وقت الانهيار تُعلَّم «تحتاج مصالحة»:
        لا يُعاد تنفيذها تلقائيًا — `run_task` يرفض حتى يصرّح الـexecutor
        بضمان التكرار الآمن (`allow_rerun_running=True`)."""
        tid = _valid_task_id(task_id)
        path = self._task_path(tid)
        try:
            raw = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError, TypeError) as exc:
            raise DurableRunnerError(f'cannot resume {tid!r}: {exc}') from exc
        task = DurableTask(
            goal=str(raw.get('goal', ''))[:500], id=str(raw.get('id', ''))[:80],
            state=str(raw.get('state', ORCH_PENDING)),
            current_step=max(0, int(raw.get('current_step', 0) or 0)),
            created_at=str(raw.get('created_at', ''))[:80],
            dead_letter=bool(raw.get('dead_letter', False)),
            cancel_requested=bool(raw.get('cancel_requested', False)),
            pause_requested=bool(raw.get('pause_requested', False)),
            reconciliation_required=[
                str(item)[:80] for item in raw.get('reconciliation_required', [])
                if str(item).strip()][:MAX_STEPS_CAP],
            log=list(raw.get('log', []))[-50:])
        for step_raw in raw.get('steps', []):
            if isinstance(step_raw, dict):
                task.steps.append(DurableStep.from_dict(step_raw))
        if not task.steps:
            raise DurableRunnerError(f'resumed task {tid!r} has no steps')
        stale_running = [s.id for s in task.steps if s.status == ORCH_RUNNING]
        if stale_running:
            task.reconciliation_required = sorted(
                set(task.reconciliation_required) | set(stale_running))[:MAX_STEPS_CAP]
            task.log.append(
                'steps left running at crash need reconciliation: '
                + ', '.join(task.reconciliation_required))
        with self._lock:
            self._tasks[task.id] = task
        task.log.append('resumed from disk (completed steps preserved)')
        self._persist(task)
        self._emit(task)
        return task

    # --- التنفيذ -----------------------------------------------------------------
    def run_task(self, task_id: str, executor: Callable[[DurableStep], str],
                 *, allow_rerun_running: bool = False) -> DurableTask:
        """ينفذ الخطوات المتبقية بالترتيب — يتوقف عند pause/cancel ويحفظ كل حالة.

        executor: دالة تنفيذ خطوة واحدة ترجع نص النتيجة — تُحقن من الطبقة
        الأعلى (هي التي تطلب الموافقات للأفعال الحساسة عبر صندوق الموافقات).
        allow_rerun_running: تصريح صريح من الـexecutor بأن أفعاله مضمونة
        التكرار (idempotent عبر idempotency_key) — بدون هذا التصريح، الخطوات
        التي كانت running وقت الانهيار تمنع التشغيل (بروتوكول مصالحة صريح).
        """
        with self._lock:
            task = self._tasks.get(str(task_id))
        if task is None:
            raise DurableRunnerError(f'unknown task: {task_id!r}')
        if task.state == ORCH_COMPLETED:
            return task
        if task.dead_letter:
            task.log.append('refusing to run: task is in dead-letter queue')
            return task
        if task.reconciliation_required:
            if not allow_rerun_running:
                raise DurableRunnerError(
                    f'task {task.id!r} has steps that were running at crash and '
                    f'need reconciliation: {", ".join(task.reconciliation_required)} — '
                    f'pass allow_rerun_running=True only if the executor '
                    f'guarantees idempotency for them')
        if not legal_orchestrator_transition(task.state, ORCH_RUNNING, scope='task') \
                and task.state != ORCH_RUNNING:
            raise DurableRunnerError(f'cannot run task in state {task.state!r}')
        task.state = ORCH_RUNNING
        self._persist(task)
        self._emit(task)

        for index in range(task.current_step, len(task.steps)):
            if task.cancel_requested:
                task.state = ORCH_CANCELLED
                task.log.append('cancelled before step %d' % (index + 1))
                self._persist(task)
                self._emit(task)
                return task
            if task.pause_requested:
                task.state = ORCH_PENDING
                task.pause_requested = False
                task.log.append('paused before step %d' % (index + 1))
                self._persist(task)
                self._emit(task)
                return task

            step = task.steps[index]
            if step.status == ORCH_COMPLETED:
                task.current_step = index + 1
                continue
            if step.id in task.reconciliation_required:
                task.log.append(
                    f're-running step {step.id!r} left running at crash '
                    '(executor-declared idempotency)')
                task.reconciliation_required.remove(step.id)
            self._run_step(task, step, executor)

            if task.state == ORCH_CANCELLED:
                return task
            if step.status == ORCH_FAILED:
                task.state = ORCH_FAILED
                task.log.append(f'step {step.id!r} failed permanently: {step.error[:120]}')
                self._persist(task)
                self._emit(task)
                self._emit_failure(task, step)
                return task

        task.state = ORCH_COMPLETED
        self._persist(task)
        self._emit(task)
        return task

    def _run_step(self, task: DurableTask, step: DurableStep,
                  executor: Callable[[DurableStep], str]) -> None:
        delay = self._base_backoff
        while True:
            if task.cancel_requested:
                step.status = 'cancelled'
                task.state = ORCH_CANCELLED
                task.log.append(f'step {step.id!r} cancelled mid-run')
                return
            step.attempts += 1
            step.status = ORCH_RUNNING
            self._persist(task)
            try:
                result = executor(step)
            except FINAL_ERROR_TYPES as exc:
                step.status = ORCH_FAILED
                step.error = f'final failure: {exc}'
                self._persist(task)
                return
            except TEMPORARY_ERROR_TYPES as exc:
                step.error = f'temporary failure (attempt {step.attempts}): {exc}'
                if step.attempts >= self._max_attempts:
                    step.status = ORCH_FAILED
                    task.dead_letter = True
                    task.log.append(
                        f'step {step.id!r} moved to dead-letter after {step.attempts} attempts')
                    self._persist(task)
                    return
                self._persist(task)
                self._sleep(delay)
                delay *= 2
                continue
            except Exception as exc:  # خطأ غير مصنف — يُعامل مؤقتًا مع سقف المحاولات
                step.error = f'unclassified failure (attempt {step.attempts}): {exc}'
                if step.attempts >= self._max_attempts:
                    step.status = ORCH_FAILED
                    task.dead_letter = True
                    self._persist(task)
                    return
                self._persist(task)
                self._sleep(delay)
                delay *= 2
                continue
            step.status = ORCH_COMPLETED
            step.result = str(result)[:4000]
            step.error = ''
            step.completed_at = time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime())
            task.current_step = max(task.current_step, task.steps.index(step) + 1)
            self._persist(task)
            return

    # --- التحكم ------------------------------------------------------------------
    def pause(self, task_id: str) -> bool:
        with self._lock:
            task = self._tasks.get(str(task_id))
            if task is None or task.state not in (ORCH_PENDING, ORCH_RUNNING):
                return False
            task.pause_requested = True
            self._persist(task)
            return True

    def cancel(self, task_id: str, reason: str = '') -> bool:
        with self._lock:
            task = self._tasks.get(str(task_id))
            if task is None or task.state in (ORCH_COMPLETED, ORCH_CANCELLED):
                return False
            task.cancel_requested = True
            task.log.append(f'cancel requested: {str(reason)[:120]}')
            if task.state == ORCH_PENDING:
                task.state = ORCH_CANCELLED
            self._persist(task)
            self._emit(task)
            return True

    def get(self, task_id: str) -> dict | None:
        with self._lock:
            task = self._tasks.get(str(task_id))
            return task.to_dict() if task else None

    def list_tasks(self) -> list[dict]:
        with self._lock:
            return [t.to_dict() for t in self._tasks.values()]

    def _emit(self, task: DurableTask) -> None:
        try:
            self._bus.publish('durable.task_updated',
                              {'task_id': task.id, 'state': task.state},
                              source='durable_runner')
        except Exception:
            pass  # تعطّل الناقل لا يفسد حالة المهمة المحفوظة

    def _emit_failure(self, task: DurableTask, step: DurableStep) -> None:
        """إشعار فشل صريح للمستويات الأعلى (Brief/واجهة) — بلا ابتلاع صامت للفشل."""
        try:
            self._bus.publish(
                'durable.task_failed',
                {'task_id': task.id, 'step_id': step.id,
                 'goal': task.goal[:200], 'error': step.error[:300],
                 'dead_letter': bool(task.dead_letter)},
                source='durable_runner')
        except Exception:
            pass
