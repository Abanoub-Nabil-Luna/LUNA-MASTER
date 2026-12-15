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
import math
import os
import re
import tempfile
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from modules.foundation.events import EventBus
from modules.foundation.path_safety import has_reparse_component, path_lock
from modules.foundation.secrets import scrub_text

# مفردات الحالة مشتقة من العقد المركزي — لا تعريف مواز.
from modules.foundation.tasks import (ORCH_CANCELLED, ORCH_COMPLETED,
                                      ORCH_FAILED, ORCH_PENDING,
                                      ORCH_RUNNING,
                                      legal_orchestrator_transition)

FINAL_ERROR_TYPES = (ValueError, KeyError, TypeError)
TEMPORARY_ERROR_TYPES = (RuntimeError, ConnectionError, TimeoutError, OSError)
MAX_ATTEMPTS_CAP = 10
MAX_STEPS_CAP = 200
MAX_TASK_FILE_BYTES = 2 * 1024 * 1024
MAX_STEP_PAYLOAD_BYTES = 64 * 1024
MAX_JSON_NODES = 20_000
MAX_JSON_DEPTH = 32

# معرّف المهمة والخطوة: لا فواصل مسارات ولا أجزاء نقطية متكررة.
TASK_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,79}

class DurableRunnerError(ValueError):
    pass


def _valid_task_id(task_id: Any) -> str:
    """يحصر شكل معرّف المهمة قبل أي وصول للقرص — يرفض ../ والقيم غير الصالحة."""
    tid = str(task_id or '').strip()
    if not TASK_ID_RE.fullmatch(tid) or '..' in tid:
        raise DurableRunnerError("invalid task id")
    return tid


def _valid_step_id(step_id: Any) -> str:
    value = str(step_id or "").strip()
    if not STEP_ID_RE.fullmatch(value) or ".." in value:
        raise DurableRunnerError("invalid step id")
    return value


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
            'payload': self.payload,
            'idempotency_key': self.idempotency_key, 'status': self.status,
            'attempts': self.attempts, 'result': self.result[:4000],
            'error': self.error[:1000], 'completed_at': self.completed_at,
        }

    @staticmethod
    def from_dict(raw: dict) -> 'DurableStep':
        if type(raw) is not dict:
            raise DurableRunnerError("saved task contains an invalid step record")
        step_id = _valid_step_id(raw.get("id"))
        name = raw.get("name")
        if type(name) is not str or not name.strip() or len(name) > 200:
            raise DurableRunnerError("saved task contains an invalid step name")
        payload = raw.get("payload")
        _validate_json_payload(payload, label="step payload", max_bytes=MAX_STEP_PAYLOAD_BYTES)
        idempotency_key = raw.get("idempotency_key", "")
        status = raw.get("status", ORCH_PENDING)
        attempts = raw.get("attempts", 0)
        result = raw.get("result", "")
        error = raw.get("error", "")
        completed_at = raw.get("completed_at", "")
        if type(idempotency_key) is not str or len(idempotency_key) > 200:
            raise DurableRunnerError("saved task contains an invalid idempotency key")
        if type(status) is not str or status not in _STEP_STATES:
            raise DurableRunnerError("saved task contains an invalid step status")
        if type(attempts) is not int or attempts < 0 or attempts > 1_000_000:
            raise DurableRunnerError("saved task contains an invalid attempt count")
        if any(type(value) is not str for value in (result, error, completed_at)):
            raise DurableRunnerError("saved task contains invalid step text fields")
        return DurableStep(
            id=step_id, name=name.strip(), payload=payload,
            idempotency_key=idempotency_key, status=status, attempts=attempts,
            result=result[:4000], error=error[:1000], completed_at=completed_at[:80])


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
        try:
            backoff = float(base_backoff)
        except (TypeError, ValueError, OverflowError):
            raise DurableRunnerError("base_backoff must be a finite number") from None
        if not math.isfinite(backoff):
            raise DurableRunnerError("base_backoff must be a finite number")
        self._base_backoff = max(0.01, min(backoff, 60.0))
        self._sleep = sleep
        self._lock = threading.RLock()
        self._tasks: dict[str, DurableTask] = {}
        self._running_tasks: set[str] = set()
        with path_lock(self._store_dir):
            if has_reparse_component(self._store_dir):
                raise DurableRunnerError("durable store directory contains a redirected path")
            try:
                self._store_dir.mkdir(parents=True, exist_ok=True)
            except OSError:
                raise DurableRunnerError("durable store directory could not be created") from None
            if has_reparse_component(self._store_dir) or not self._store_dir.is_dir():
                raise DurableRunnerError("durable store directory is not a safe directory")

    # --- التخزين ---------------------------------------------------------------
    def _task_path(self, task_id: str) -> Path:
        tid = _valid_task_id(task_id)
        if has_reparse_component(self._store_dir):
            raise DurableRunnerError("durable store directory contains a redirected path")
        path = self._store_dir / f"{tid}.json"
        if has_reparse_component(path):
            raise DurableRunnerError("durable task path contains a redirected path")
        try:
            if path.resolve(strict=False).parent != self._store_dir.resolve(strict=True):
                raise DurableRunnerError("durable task path escapes store directory")
        except (OSError, RuntimeError, ValueError):
            raise DurableRunnerError("durable task path could not be validated") from None
        return path

    def _persist(self, task: DurableTask) -> None:
        """حفظ ذري ومحدود مع قفل بين العمليات؛ لا تبدأ خطوة قبل ثبات checkpoint."""
        task.updated_at = time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())
        path = self._task_path(task.id)
        try:
            encoded = json.dumps(
                task.to_dict(), ensure_ascii=False, allow_nan=False, separators=(",", ":")
            ).encode("utf-8")
        except (TypeError, ValueError, RecursionError, OverflowError):
            raise DurableRunnerError("task checkpoint contains invalid JSON data") from None
        if len(encoded) > MAX_TASK_FILE_BYTES:
            raise DurableRunnerError("task checkpoint exceeds the 2 MiB storage limit")

        temporary = None
        try:
            with path_lock(path):
                if has_reparse_component(self._store_dir) or has_reparse_component(path):
                    raise DurableRunnerError("durable task path changed to a redirected path")
                fd, temporary_name = tempfile.mkstemp(
                    prefix=f".{task.id}.", suffix=".tmp", dir=str(self._store_dir)
                )
                temporary = Path(temporary_name)
                with os.fdopen(fd, "wb") as stream:
                    stream.write(encoded)
                    stream.flush()
                    os.fsync(stream.fileno())
                if has_reparse_component(temporary) or has_reparse_component(path):
                    raise DurableRunnerError("durable checkpoint destination changed during write")
                os.replace(temporary, path)
                temporary = None
                # Persist the directory entry on POSIX after the atomic replace.
                if os.name == "posix":
                    try:
                        directory_fd = os.open(self._store_dir, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
                        try:
                            os.fsync(directory_fd)
                        finally:
                            os.close(directory_fd)
                    except OSError:
                        pass
        except OSError:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass
            task.log.append("checkpoint write failed (disk)")
            raise DurableRunnerError(
                f"checkpoint failed for task {task.id!r}: storage unavailable"
            ) from None
        except Exception:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass
            raise

    # --- الإنشاء والاستئناف ------------------------------------------------------
    def create_task(self, goal: str, steps: list[dict]) -> DurableTask:
        """ينشئ مهمة من خطوات JSON-safe محدودة ومعرّفات فريدة ثم يحفظها فورًا."""
        goal_text = str(goal or "").strip()
        if not goal_text:
            raise DurableRunnerError("goal is required")
        if len(goal_text) > 500:
            raise DurableRunnerError("goal exceeds the 500-character limit")
        if type(steps) is not list or not steps:
            raise DurableRunnerError("at least one step is required")
        if len(steps) > MAX_STEPS_CAP:
            raise DurableRunnerError(f"too many steps (max {MAX_STEPS_CAP})")
        task = DurableTask(goal=goal_text)
        seen_ids: set[str] = set()
        seen_keys: set[str] = set()
        for index, raw in enumerate(steps):
            if type(raw) is not dict:
                raise DurableRunnerError(f"step {index}: step must be an object")
            name = raw.get("name")
            if type(name) is not str or not name.strip() or len(name.strip()) > 200:
                raise DurableRunnerError(f"step {index}: name must contain 1-200 characters")
            step_id = _valid_step_id(raw.get("id") or f"{task.id}-step-{index + 1}")
            if step_id in seen_ids:
                raise DurableRunnerError("step IDs must be unique within a task")
            seen_ids.add(step_id)
            payload = raw.get("payload")
            _validate_json_payload(payload, label=f"step {step_id} payload",
                                   max_bytes=MAX_STEP_PAYLOAD_BYTES)
            key = raw.get("idempotency_key", "")
            if type(key) is not str or len(key) > 200:
                raise DurableRunnerError("step idempotency key must be a string of at most 200 characters")
            key = " ".join(key.split())
            if key and key in seen_keys:
                raise DurableRunnerError("non-empty step idempotency keys must be unique")
            if key:
                seen_keys.add(key)
            task.steps.append(DurableStep(
                id=step_id, name=name.strip(), payload=payload,
                idempotency_key=key))
        with self._lock:
            self._persist(task)
            self._tasks[task.id] = task
        self._emit(task)
        return task

    def _read_task_from_disk(self, task_id: str) -> DurableTask:
        """Load one task using bounded I/O, strict identity/schema checks and reparse guards."""
        tid = _valid_task_id(task_id)
        path = self._task_path(tid)
        try:
            with path_lock(path):
                if has_reparse_component(self._store_dir) or has_reparse_component(path):
                    raise DurableRunnerError("saved task path contains a redirected component")
                if not path.is_file() or path.stat().st_size > MAX_TASK_FILE_BYTES:
                    raise DurableRunnerError("saved task is missing or exceeds the 2 MiB limit")
                with path.open("rb") as stream:
                    encoded = stream.read(MAX_TASK_FILE_BYTES + 1)
                if len(encoded) > MAX_TASK_FILE_BYTES:
                    raise DurableRunnerError("saved task exceeds the 2 MiB limit")
                if has_reparse_component(path):
                    raise DurableRunnerError("saved task path changed while reading")
        except DurableRunnerError:
            raise
        except OSError:
            raise DurableRunnerError("saved task could not be read safely") from None
        try:
            raw = json.loads(encoded.decode("utf-8"))
        except (UnicodeError, ValueError, TypeError, RecursionError):
            raise DurableRunnerError("saved task contains invalid JSON") from None
        if type(raw) is not dict or raw.get("id") != tid:
            raise DurableRunnerError("saved task identity does not match its filename")

        goal = raw.get("goal")
        state = raw.get("state")
        current_step = raw.get("current_step", 0)
        raw_steps = raw.get("steps")
        created_at = raw.get("created_at", "")
        updated_at = raw.get("updated_at", "")
        dead_letter = raw.get("dead_letter", False)
        cancel_requested = raw.get("cancel_requested", False)
        pause_requested = raw.get("pause_requested", False)
        raw_reconciliation = raw.get("reconciliation_required", [])
        raw_log = raw.get("log", [])
        if type(goal) is not str or not goal.strip() or len(goal) > 500:
            raise DurableRunnerError("saved task contains an invalid goal")
        if type(state) is not str or state not in _TASK_STATES:
            raise DurableRunnerError("saved task contains an invalid state")
        if type(raw_steps) is not list or not 1 <= len(raw_steps) <= MAX_STEPS_CAP:
            raise DurableRunnerError("saved task contains an invalid step list")
        if type(current_step) is not int or not 0 <= current_step <= len(raw_steps):
            raise DurableRunnerError("saved task contains an invalid current step")
        if any(type(value) is not str for value in (created_at, updated_at)):
            raise DurableRunnerError("saved task contains invalid timestamps")
        if any(type(value) is not bool for value in (dead_letter, cancel_requested, pause_requested)):
            raise DurableRunnerError("saved task contains invalid control flags")
        if type(raw_reconciliation) is not list or len(raw_reconciliation) > MAX_STEPS_CAP:
            raise DurableRunnerError("saved task contains invalid reconciliation metadata")
        if type(raw_log) is not list or len(raw_log) > 50 or any(
            type(item) is not str or len(item) > 500 for item in raw_log
        ):
            raise DurableRunnerError("saved task contains invalid log entries")

        steps = [DurableStep.from_dict(item) for item in raw_steps]
        step_ids = [step.id for step in steps]
        if len(step_ids) != len(set(step_ids)):
            raise DurableRunnerError("saved task contains duplicate step IDs")
        idempotency_keys = [step.idempotency_key for step in steps if step.idempotency_key]
        if len(idempotency_keys) != len(set(idempotency_keys)):
            raise DurableRunnerError("saved task contains duplicate idempotency keys")
        reconciliation = []
        for item in raw_reconciliation:
            if type(item) is not str or item not in step_ids or item in reconciliation:
                raise DurableRunnerError("saved task contains invalid reconciliation IDs")
            reconciliation.append(item)

        stale_running = [step.id for step in steps if step.status == ORCH_RUNNING]
        reconciliation = sorted(set(reconciliation) | set(stale_running))[:MAX_STEPS_CAP]
        if state in {ORCH_COMPLETED, ORCH_CANCELLED} and stale_running:
            raise DurableRunnerError("terminal task contains an unfinished running step")
        restored_state = ORCH_PENDING if state == ORCH_RUNNING else state
        if dead_letter:
            restored_state = ORCH_FAILED
        task = DurableTask(
            goal=goal, id=tid, state=restored_state, steps=steps,
            current_step=current_step, created_at=created_at[:80],
            updated_at=updated_at[:80], dead_letter=dead_letter,
            cancel_requested=cancel_requested, pause_requested=pause_requested,
            reconciliation_required=reconciliation, log=list(raw_log))
        if stale_running:
            task.log.append(
                "steps left running at crash need reconciliation: "
                + ", ".join(reconciliation))
        return task

    def resume_task(self, task_id: str) -> DurableTask:
        """يستأنف سجلًا محفوظًا مع التحقق من هويته وحدوده — ولا يعيد تنفيذ أي خطوة."""
        tid = _valid_task_id(task_id)
        task = self._read_task_from_disk(tid)
        with self._lock:
            if tid in self._running_tasks:
                raise DurableRunnerError("task is currently running")
            if tid in self._tasks:
                raise DurableRunnerError("task is already loaded in this runner")
            self._tasks[tid] = task
            task.log.append("resumed from disk (completed steps preserved)")
            self._persist(task)
        self._emit(task)
        return task

    # --- التنفيذ -----------------------------------------------------------------
    def run_task(self, task_id: str, executor: Callable[[DurableStep], str],
                 *, allow_rerun_running: bool = False) -> DurableTask:
        """Run one task at a time; an interrupted running step needs explicit idempotent reconciliation."""
        tid = _valid_task_id(task_id)
        if not callable(executor):
            raise DurableRunnerError("executor must be callable")
        with self._lock:
            task = self._tasks.get(tid)
            if task is None:
                raise DurableRunnerError(f"unknown task: {tid!r}")
            if task.state == ORCH_COMPLETED:
                return task
            if task.dead_letter:
                task.log.append("refusing to run: task is in dead-letter queue")
                return task
            if tid in self._running_tasks:
                raise DurableRunnerError("task is already executing in this runner")
            if task.reconciliation_required and not allow_rerun_running:
                raise DurableRunnerError(
                    f"task {task.id!r} has steps that were running at crash and "
                    f"need reconciliation: {', '.join(task.reconciliation_required)} — "
                    "pass allow_rerun_running=True only if the executor guarantees idempotency")
            self._running_tasks.add(tid)
        try:
            return self._run_task_claimed(task, executor, allow_rerun_running=allow_rerun_running)
        except BaseException:
            # A process-level interruption can leave an external side effect
            # uncertain. Persist reconciliation before releasing the local claim.
            with self._lock:
                stale = [step.id for step in task.steps if step.status == ORCH_RUNNING]
                if task.state == ORCH_RUNNING:
                    task.state = ORCH_PENDING
                if stale:
                    task.reconciliation_required = sorted(
                        set(task.reconciliation_required) | set(stale)
                    )[:MAX_STEPS_CAP]
                task.log.append("runner interrupted; active steps require reconciliation")
                try:
                    self._persist(task)
                except Exception:
                    # The earlier running checkpoint is still conservative on disk.
                    pass
            raise
        finally:
            with self._lock:
                self._running_tasks.discard(tid)

    def _run_task_claimed(self, task: DurableTask,
                          executor: Callable[[DurableStep], str],
                          *, allow_rerun_running: bool) -> DurableTask:
        if not legal_orchestrator_transition(task.state, ORCH_RUNNING, scope="task") \
                and task.state != ORCH_RUNNING:
            raise DurableRunnerError(f"cannot run task in state {task.state!r}")
        with self._lock:
            task.state = ORCH_RUNNING
            self._persist(task)
        self._emit(task)

        for index in range(task.current_step, len(task.steps)):
            with self._lock:
                if task.cancel_requested:
                    task.state = ORCH_CANCELLED
                    task.log.append("cancelled before step %d" % (index + 1))
                    self._persist(task)
                    cancelled = True
                    paused = False
                    step = None
                elif task.pause_requested:
                    task.state = ORCH_PENDING
                    task.pause_requested = False
                    task.log.append("paused before step %d" % (index + 1))
                    self._persist(task)
                    cancelled = False
                    paused = True
                    step = None
                else:
                    cancelled = False
                    paused = False
                    step = task.steps[index]
                    if step.status == ORCH_COMPLETED:
                        task.current_step = index + 1
                        self._persist(task)
                    elif step.id in task.reconciliation_required:
                        if not allow_rerun_running:
                            raise DurableRunnerError("step reconciliation requires explicit idempotency approval")
                        if not step.idempotency_key:
                            raise DurableRunnerError(
                                f"step {step.id!r} cannot be reconciled without an idempotency key")
                        task.log.append(
                            f"re-running step {step.id!r} left running at crash (executor-declared idempotency)")
                        task.reconciliation_required.remove(step.id)
                        self._persist(task)
            if cancelled or paused:
                self._emit(task)
                return task
            if step is None or step.status == ORCH_COMPLETED:
                continue
            self._run_step(task, step, executor)
            with self._lock:
                if task.state == ORCH_CANCELLED:
                    return task
                if step.status == ORCH_FAILED:
                    task.state = ORCH_FAILED
                    task.log.append(f"step {step.id!r} failed permanently: {step.error[:120]}")
                    self._persist(task)
                    failed = True
                else:
                    failed = False
            if failed:
                self._emit(task)
                self._emit_failure(task, step)
                return task

        with self._lock:
            if task.cancel_requested:
                task.state = ORCH_CANCELLED
                task.log.append("cancelled after current step finished")
            elif task.pause_requested:
                task.state = ORCH_PENDING
                task.pause_requested = False
                task.log.append("paused after current step finished")
            else:
                task.state = ORCH_COMPLETED
            self._persist(task)
        self._emit(task)
        return task

    def _run_step(self, task: DurableTask, step: DurableStep,
                  executor: Callable[[DurableStep], str]) -> None:
        delay = self._base_backoff
        while True:
            with self._lock:
                if task.cancel_requested:
                    step.status = ORCH_CANCELLED
                    task.state = ORCH_CANCELLED
                    task.log.append(f"step {step.id!r} cancelled mid-run")
                    self._persist(task)
                    cancelled = True
                else:
                    step.attempts += 1
                    step.status = ORCH_RUNNING
                    self._persist(task)
                    cancelled = False
            if cancelled:
                self._emit(task)
                return
            try:
                result = executor(step)
            except FINAL_ERROR_TYPES as exc:
                with self._lock:
                    step.status = ORCH_FAILED
                    step.error = scrub_text(f"final failure: {exc}", max_chars=1000)
                    self._persist(task)
                return
            except (TEMPORARY_ERROR_TYPES) as exc:
                with self._lock:
                    step.error = scrub_text(
                        f"temporary failure (attempt {step.attempts}): {exc}", max_chars=1000)
                    if not step.idempotency_key:
                        step.status = ORCH_FAILED
                        task.dead_letter = True
                        task.log.append(
                            f"step {step.id!r} moved to dead-letter: retry refused without an idempotency key")
                        self._persist(task)
                        return
                    if step.attempts >= self._max_attempts:
                        step.status = ORCH_FAILED
                        task.dead_letter = True
                        task.log.append(
                            f"step {step.id!r} moved to dead-letter after {step.attempts} attempts")
                        self._persist(task)
                        return
                    self._persist(task)
                self._sleep(delay)
                delay = min(delay * 2, 60.0)
                continue
            except Exception as exc:  # خطأ غير مصنف — إعادة المحاولة تتطلب مفتاحًا ثابتًا
                with self._lock:
                    step.error = scrub_text(
                        f"unclassified failure (attempt {step.attempts}): {exc}", max_chars=1000)
                    if not step.idempotency_key:
                        step.status = ORCH_FAILED
                        task.dead_letter = True
                        task.log.append(
                            f"step {step.id!r} moved to dead-letter: retry refused without an idempotency key")
                        self._persist(task)
                        return
                    if step.attempts >= self._max_attempts:
                        step.status = ORCH_FAILED
                        task.dead_letter = True
                        self._persist(task)
                        return
                    self._persist(task)
                self._sleep(delay)
                delay = min(delay * 2, 60.0)
                continue
            with self._lock:
                step.status = ORCH_COMPLETED
                step.result = scrub_text(str(result or ""), max_chars=4000)
                step.error = ""
                step.completed_at = time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())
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
                 'goal': scrub_text(task.goal[:200], max_chars=200),
                 'error': scrub_text(step.error[:300], max_chars=300),
                 'dead_letter': bool(task.dead_letter)},
                source='durable_runner')
        except Exception:
            pass
)
STEP_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,79}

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
)
_TASK_STATES = {ORCH_PENDING, ORCH_RUNNING, ORCH_COMPLETED, ORCH_FAILED, ORCH_CANCELLED}
_STEP_STATES = _TASK_STATES


def _validate_json_payload(value: Any, *, label: str, max_bytes: int) -> None:
    """Accept bounded JSON values only; reject cycles, custom objects and NaN."""
    stack = [(value, 0)]
    visited = set()
    nodes = 0
    while stack:
        item, depth = stack.pop()
        nodes += 1
        if nodes > MAX_JSON_NODES or depth > MAX_JSON_DEPTH:
            raise DurableRunnerError(f"{label} exceeds structural limits")
        if type(item) is dict:
            identity = id(item)
            if identity in visited:
                raise DurableRunnerError(f"{label} contains a circular reference")
            visited.add(identity)
            for key, child in item.items():
                if type(key) is not str or len(key) > 2_000:
                    raise DurableRunnerError(f"{label} contains an invalid object key")
                stack.append((child, depth + 1))
        elif type(item) is list:
            identity = id(item)
            if identity in visited:
                raise DurableRunnerError(f"{label} contains a circular reference")
            visited.add(identity)
            stack.extend((child, depth + 1) for child in item)
        elif item is None or type(item) in (str, bool, int):
            continue
        elif type(item) is float:
            if not math.isfinite(item):
                raise DurableRunnerError(f"{label} contains a non-finite number")
        else:
            raise DurableRunnerError(f"{label} contains a non-JSON value")
    try:
        encoded = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    except (TypeError, ValueError, RecursionError, OverflowError):
        raise DurableRunnerError(f"{label} is not valid JSON data") from None
    if len(encoded.encode("utf-8")) > max_bytes:
        raise DurableRunnerError(f"{label} exceeds the {max_bytes}-byte limit")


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
