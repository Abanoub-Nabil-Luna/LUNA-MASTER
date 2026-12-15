# -*- coding: utf-8 -*-
"""لوحة المهام الحية — طبقة بيانات بلا Qt (أساس P1-9).

الفجوة (تقرير Proactive Core §8): لا توجد واجهة مركزية موحدة لكل مهام الوكلاء
والموافقات وقرارات الاستباقية. الدفعة 1 بنت أحداث الحالة
(durable.task_updated / approval.requested / proactive.decision) بحيث تستهلكها
الواجهة لاحقًا بلا تغيير الخدمات — هذه هي تلك الطبقة المستهلكة:

- `TaskBoard` تشترك في أحداث الناقل المركزي **فقط** (لا استدعاءات مباشرة
  لأي خدمة) وتبني لقطة موحدة: المهام + الموافقات المعلقة + قرار الاستباقية
  + آخر Brief.
- بلا PySide إطلاقًا: واجهة العرض تستهلك `snapshot()` وتحوّله إلى عرض —
  فصل كامل بين الخدمات واللوحة.
- استمرارية اختيارية على القرص (JSON) — إعادة فتح اللوحة تستعيد الحالة.
- حدود صريحة لكل قائمة — اللوحة مرآة موثقة للحدث لا سجل غير محدود.
- مبدأ الصدق: اللوحة تعرض ما تقوله الأحداث فقط؛ حدث progress لمهمة غير
  معروفة يُتجاهل (إنشاء صف بحالة مخترعة يخالف مبدأ الصدق).
"""
from __future__ import annotations

import json
import math
import os
import tempfile
import threading
import time
from pathlib import Path

from modules.foundation.events import EventBus
from modules.foundation.path_safety import has_reparse_component, path_lock

MAX_TASKS = 300
MAX_TASK_HISTORY = 30
MAX_APPROVALS = 200
MAX_DECISIONS = 200
MAX_TASK_BOARD_FILE_BYTES = 2 * 1024 * 1024

# تسميات عرض مشتقة من مفردات foundation.tasks (orchestrator + task runner)
# — لا قاموس حالة مواز: مجرد تجميع للعرض.
_STATE_BUCKETS: dict = {
    'pending': 'queued', 'CREATED': 'queued', 'PLANNING': 'queued',
    'READY': 'queued',
    'running': 'running', 'RUNNING': 'running', 'VERIFYING': 'running',
    'retrying': 'running',
    'waiting_approval': 'waiting_for_user',
    'WAITING_FOR_APPROVAL': 'waiting_for_user',
    'completed': 'completed', 'COMPLETED': 'completed',
    'failed': 'failed', 'FAILED': 'failed',
    'cancelled': 'cancelled', 'CANCELLED': 'cancelled',
}

TERMINAL_STATES = ('COMPLETED', 'FAILED', 'CANCELLED')


def bucket_of(state: str) -> str:
    """حالة عرض مجمّعة — الحالات غير المعروفة تظهر 'other' لا تختفي."""
    return _STATE_BUCKETS.get(str(state or ''), 'other')


def _now_iso() -> str:
    return time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime())


class TaskBoardError(ValueError):
    pass


class TaskBoard:
    """مرآة أحداث المهام والموافقات — بلا قرارات وبلا تنفيذ وبلا Qt."""

    def __init__(self, bus: EventBus, store_path: str | Path | None = None):
        if bus is None:
            raise TaskBoardError(
                'EventBus is required — the board mirrors events only')
        self._bus = bus
        self._lock = threading.RLock()
        self.store_path = Path(store_path).expanduser() if store_path else None
        self._tasks: dict[str, dict] = {}
        self._approvals: dict[str, dict] = {}
        self._decisions: list[dict] = []
        self.last_brief: dict = {}
        self._load()
        self._unsubs = [
            self._bus.subscribe('durable.task_updated', self._on_task_state),
            self._bus.subscribe('task.created', self._on_task_created),
            self._bus.subscribe('task.completed', self._on_task_terminal),
            self._bus.subscribe('task.failed', self._on_task_failed),
            self._bus.subscribe('task.cancelled', self._on_task_terminal),
            self._bus.subscribe('task.progress', self._on_task_progress),
            self._bus.subscribe('task.needs_approval', self._on_needs_approval),
            self._bus.subscribe('approval.requested', self._on_approval_requested),
            self._bus.subscribe('approval.resolved', self._on_approval_resolved),
            self._bus.subscribe('proactive.decision', self._on_decision),
            self._bus.subscribe('proactive.brief_ready', self._on_brief),
        ]

    def close(self) -> None:
        """إلغاء كل الاشتراكات — اللوحة تُصفّى بلا مساس بحالة الخدمات."""
        for unsub in self._unsubs:
            unsub()
        self._unsubs = []

    # --- معالجات الأحداث ------------------------------------------------------------
    def _on_task_state(self, event) -> None:
        task_id = str(event.payload.get('task_id', ''))[:120]
        state = str(event.payload.get('state', ''))[:40]
        if task_id and state:
            self._upsert(task_id, state)
            self._save()

    def _on_task_created(self, event) -> None:
        task_id = str(event.payload.get('task_id', ''))[:120]
        if task_id:
            self._upsert(task_id, 'CREATED')
            self._save()

    def _on_task_terminal(self, event) -> None:
        state = {'task.completed': 'COMPLETED',
                 'task.cancelled': 'CANCELLED'}.get(event.name, 'FAILED')
        task_id = str(event.payload.get('task_id', ''))[:120]
        if task_id:
            self._upsert(task_id, state)
            self._save()

    def _on_task_failed(self, event) -> None:
        task_id = str(event.payload.get('task_id', ''))[:120]
        if task_id:
            self._upsert(task_id, 'FAILED',
                         error=str(event.payload.get('error', ''))[:300])
            self._save()

    def _on_task_progress(self, event) -> None:
        task_id = str(event.payload.get('task_id', ''))[:120]
        progress = event.payload.get('progress')
        with self._lock:
            task = self._tasks.get(task_id)
            if task is not None and isinstance(progress, (int, float)):
                task['progress'] = max(0.0, min(1.0, float(progress)))
                task['updated_at'] = _now_iso()
                self._save()

    def _on_needs_approval(self, event) -> None:
        task_id = str(event.payload.get('task_id', ''))[:120]
        if task_id:
            self._upsert(task_id, 'WAITING_FOR_APPROVAL',
                         error=str(event.payload.get('action', ''))[:300])
            self._save()

    def _on_approval_requested(self, event) -> None:
        request_id = str(event.payload.get('request_id', ''))[:120]
        action = str(event.payload.get('action', ''))[:300]
        if not request_id:
            return
        with self._lock:
            self._approvals[request_id] = {
                'request_id': request_id, 'action': action,
                'requested_at': _now_iso(), 'status': 'pending'}
            self._evict_approvals()
            self._save()

    def _on_approval_resolved(self, event) -> None:
        request_id = str(event.payload.get('request_id', ''))[:120]
        with self._lock:
            self._approvals.pop(request_id, None)
            self._save()

    def _on_decision(self, event) -> None:
        with self._lock:
            self._decisions.append({
                'event_key': str(event.payload.get('event_key', ''))[:200],
                'decision': str(event.payload.get('decision', ''))[:20],
                'at': _now_iso()})
            del self._decisions[:-MAX_DECISIONS]
            self._save()

    def _on_brief(self, event) -> None:
        with self._lock:
            self.last_brief = {
                'brief_id': str(event.payload.get('brief_id', ''))[:120],
                'at': _now_iso()}
            self._save()

    # --- الحالة الداخلية -------------------------------------------------------------
    def _upsert(self, task_id: str, state: str, *, error: str = '') -> None:
        now = _now_iso()
        with self._lock:
            task = self._tasks.get(task_id)
            if task is None:
                task = {'task_id': task_id, 'goal': '', 'state': '',
                        'error': '', 'progress': 0.0,
                        'created_at': now, 'updated_at': now, 'history': []}
                self._tasks[task_id] = task
            if state and task['state'] != state:
                task['history'].append({'state': state, 'at': now})
                del task['history'][:-MAX_TASK_HISTORY]
                task['state'] = state
            task['updated_at'] = now
            if error:
                task['error'] = error
            self._evict_tasks()

    def _evict_tasks(self) -> None:
        # استدعاء داخل القفل: إسقاط المنهي أقدم أولًا ثم الأقدم إدراجًا.
        if len(self._tasks) <= MAX_TASKS:
            return
        ordered = sorted(self._tasks.values(), key=lambda t: t['updated_at'])
        for task in ordered:
            if len(self._tasks) <= MAX_TASKS:
                break
            if task['state'] in TERMINAL_STATES:
                del self._tasks[task['task_id']]
        for task in sorted(self._tasks.values(), key=lambda t: t['updated_at']):
            if len(self._tasks) <= MAX_TASKS:
                break
            del self._tasks[task['task_id']]

    def _evict_approvals(self) -> None:
        # استدعاء داخل القفل: الموافقات المعلقة فقط في اللوحة — المحلولة تختفي
        # عبر approval.resolved؛ الحد يحمي من تسرب صفوف لم تُحل أبدًا.
        if len(self._approvals) <= MAX_APPROVALS:
            return
        ordered = sorted(self._approvals.values(),
                         key=lambda a: a['requested_at'])
        for row in ordered:
            if len(self._approvals) <= MAX_APPROVALS:
                break
            del self._approvals[row['request_id']]

    # --- اللقطة للواجهة --------------------------------------------------------------
    def snapshot(self) -> dict:
        """لقطة موحدة للعرض — المهام + الموافقات المعلقة + القرارات + آخر Brief."""
        with self._lock:
            tasks = sorted(self._tasks.values(),
                           key=lambda t: t['updated_at'], reverse=True)
            counts: dict[str, int] = {}
            for task in tasks:
                bucket = bucket_of(task['state'])
                counts[bucket] = counts.get(bucket, 0) + 1
            return {
                'tasks': [
                    {**task, 'history': [dict(item) for item in task.get('history', [])]}
                    for task in tasks[:MAX_TASKS]
                ],
                'pending_approvals': [
                    dict(row) for row in sorted(
                        self._approvals.values(), key=lambda a: a['requested_at'])
                ],
                'decisions': [
                    dict(row) for row in reversed(self._decisions[-MAX_DECISIONS:])
                ],
                'last_brief': dict(self.last_brief),
                'counts': counts,
            }

    # --- الاستمرارية ---------------------------------------------------------------

    def _save(self) -> None:
        if self.store_path is None:
            return
        temporary = None
        try:
            # Lock order is always board lock -> shared path lock. Event handlers
            # may call _save while already holding the re-entrant board lock.
            with self._lock, path_lock(self.store_path):
                if has_reparse_component(self.store_path):
                    raise TaskBoardError("task board storage path contains a redirected component")
                self.store_path.parent.mkdir(parents=True, exist_ok=True)
                if has_reparse_component(self.store_path) or has_reparse_component(self.store_path.parent):
                    raise TaskBoardError("task board storage parent contains a redirected component")
                payload = {
                    'tasks': list(self._tasks.values()),
                    'approvals': list(self._approvals.values()),
                    'decisions': list(self._decisions),
                    'last_brief': self.last_brief,
                }
                encoded = json.dumps(
                    payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")
                ).encode("utf-8")
                if len(encoded) > MAX_TASK_BOARD_FILE_BYTES:
                    raise TaskBoardError("task board snapshot exceeds the 2 MiB limit")
                fd, temporary_name = tempfile.mkstemp(
                    prefix=f".{self.store_path.name}.", suffix=".tmp",
                    dir=str(self.store_path.parent)
                )
                temporary = Path(temporary_name)
                with os.fdopen(fd, "wb") as stream:
                    stream.write(encoded)
                    stream.flush()
                    os.fsync(stream.fileno())
                if has_reparse_component(temporary) or has_reparse_component(self.store_path):
                    raise TaskBoardError("task board destination changed while saving")
                os.replace(temporary, self.store_path)
                temporary = None
                if os.name == "posix":
                    try:
                        directory_fd = os.open(
                            self.store_path.parent,
                            os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
                        )
                        try:
                            os.fsync(directory_fd)
                        finally:
                            os.close(directory_fd)
                    except OSError:
                        pass
        except (OSError, TypeError, ValueError, OverflowError):
            # A failed mirror write must never stop event processing. Atomic
            # replacement preserves the last complete snapshot on disk.
            pass
        finally:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass

    def _load(self) -> None:
        if self.store_path is None:
            return
        try:
            with path_lock(self.store_path):
                if has_reparse_component(self.store_path):
                    raise TaskBoardError("task board storage path contains a redirected component")
                if not self.store_path.exists():
                    return
                if not self.store_path.is_file():
                    raise TaskBoardError("task board storage path is not a regular file")
                if self.store_path.stat().st_size > MAX_TASK_BOARD_FILE_BYTES:
                    raise TaskBoardError("task board snapshot exceeds the 2 MiB limit")
                with self.store_path.open("rb") as stream:
                    raw = stream.read(MAX_TASK_BOARD_FILE_BYTES + 1)
                if len(raw) > MAX_TASK_BOARD_FILE_BYTES:
                    raise TaskBoardError("task board snapshot exceeds the 2 MiB limit")
                if has_reparse_component(self.store_path):
                    raise TaskBoardError("task board storage path changed while reading")
            data = json.loads(raw.decode("utf-8"))
        except TaskBoardError:
            raise
        except (OSError, UnicodeError, ValueError, TypeError, RecursionError):
            return
        if type(data) is not dict:
            return

        loaded_tasks: dict[str, dict] = {}
        tasks = data.get('tasks')
        if type(tasks) is list:
            for row in tasks[-MAX_TASKS:]:
                if type(row) is not dict:
                    continue
                task_id = row.get('task_id')
                if type(task_id) is not str or not task_id.strip():
                    continue
                progress = row.get('progress', 0.0)
                try:
                    progress_value = float(progress) if type(progress) in (int, float) else 0.0
                except (OverflowError, ValueError):
                    progress_value = 0.0
                if not math.isfinite(progress_value):
                    progress_value = 0.0
                history = row.get('history')
                if type(history) is not list:
                    history = []
                clean_history = []
                for item in history[-MAX_TASK_HISTORY:]:
                    if type(item) is dict and type(item.get('state')) is str and type(item.get('at')) is str:
                        clean_history.append({'state': item['state'][:40], 'at': item['at'][:80]})
                key = task_id.strip()[:120]
                loaded_tasks[key] = {
                    'task_id': key,
                    'goal': row.get('goal', '')[:300] if type(row.get('goal', '')) is str else '',
                    'state': row.get('state', '')[:40] if type(row.get('state', '')) is str else '',
                    'error': row.get('error', '')[:300] if type(row.get('error', '')) is str else '',
                    'progress': max(0.0, min(1.0, progress_value)),
                    'created_at': row.get('created_at', '')[:80] if type(row.get('created_at', '')) is str else '',
                    'updated_at': row.get('updated_at', '')[:80] if type(row.get('updated_at', '')) is str else '',
                    'history': clean_history,
                }

        loaded_approvals: dict[str, dict] = {}
        approvals = data.get('approvals')
        if type(approvals) is list:
            for row in approvals[-MAX_APPROVALS:]:
                if type(row) is not dict:
                    continue
                request_id = row.get('request_id')
                if type(request_id) is not str or not request_id.strip():
                    continue
                key = request_id.strip()[:120]
                action = row.get('action', '')
                requested_at = row.get('requested_at', '')
                loaded_approvals[key] = {
                    'request_id': key,
                    'action': action[:300] if type(action) is str else '',
                    'requested_at': requested_at[:80] if type(requested_at) is str else '',
                    'status': 'pending',
                }

        loaded_decisions = []
        decisions = data.get('decisions')
        if type(decisions) is list:
            for item in decisions[-MAX_DECISIONS:]:
                if type(item) is dict:
                    event_key, decision, at = item.get('event_key'), item.get('decision'), item.get('at')
                    if all(type(value) is str for value in (event_key, decision, at)):
                        loaded_decisions.append({
                            'event_key': event_key[:200], 'decision': decision[:20], 'at': at[:80]
                        })

        brief = data.get('last_brief')
        loaded_brief = {}
        if type(brief) is dict:
            brief_id, at = brief.get('brief_id', ''), brief.get('at', '')
            if type(brief_id) is str and type(at) is str:
                loaded_brief = {'brief_id': brief_id[:120], 'at': at[:80]}

        with self._lock:
            self._tasks = loaded_tasks
            self._approvals = loaded_approvals
            self._decisions = loaded_decisions
            self.last_brief = loaded_brief

