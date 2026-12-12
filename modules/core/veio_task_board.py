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
import threading
import time
from pathlib import Path

from modules.foundation.events import EventBus

MAX_TASKS = 300
MAX_TASK_HISTORY = 30
MAX_APPROVALS = 200
MAX_DECISIONS = 200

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
        self._load()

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
                'tasks': [dict(task) for task in tasks[:MAX_TASKS]],
                'pending_approvals': sorted(
                    self._approvals.values(), key=lambda a: a['requested_at']),
                'decisions': list(reversed(self._decisions[-MAX_DECISIONS:])),
                'last_brief': dict(self.last_brief),
                'counts': counts,
            }

    # --- الاستمرارية ---------------------------------------------------------------
    def _save(self) -> None:
        if self.store_path is None:
            return
        try:
            self.store_path.parent.mkdir(parents=True, exist_ok=True)
            with self._lock:
                payload = {'tasks': list(self._tasks.values()),
                           'approvals': list(self._approvals.values()),
                           'decisions': list(self._decisions),
                           'last_brief': self.last_brief}
            self.store_path.write_text(
                json.dumps(payload, ensure_ascii=False), encoding='utf-8')
        except (OSError, TypeError, ValueError):
            pass  # فشل التخزين لا يفسد الحالة في الذاكرة — اللقطة تبقى صادقة

    def _load(self) -> None:
        if self.store_path is None or not self.store_path.is_file():
            return
        try:
            data = json.loads(self.store_path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            return
        if not isinstance(data, dict):
            return
        with self._lock:
            tasks = data.get('tasks')
            if isinstance(tasks, list):
                for row in tasks[:MAX_TASKS]:
                    if not isinstance(row, dict) or not str(row.get('task_id', '')):
                        continue
                    progress = row.get('progress')
                    self._tasks[str(row['task_id'])[:120]] = {
                        'task_id': str(row['task_id'])[:120],
                        'goal': str(row.get('goal', ''))[:300],
                        'state': str(row.get('state', ''))[:40],
                        'error': str(row.get('error', ''))[:300],
                        'progress': progress if isinstance(progress, (int, float)) else 0.0,
                        'created_at': str(row.get('created_at', ''))[:80],
                        'updated_at': str(row.get('updated_at', ''))[:80],
                        'history': [h for h in (row.get('history') or [])
                                    [:MAX_TASK_HISTORY] if isinstance(h, dict)],
                    }
            approvals = data.get('approvals')
            if isinstance(approvals, list):
                for row in approvals[:MAX_APPROVALS]:
                    if not isinstance(row, dict) or not str(row.get('request_id', '')):
                        continue
                    self._approvals[str(row['request_id'])[:120]] = {
                        'request_id': str(row['request_id'])[:120],
                        'action': str(row.get('action', ''))[:300],
                        'requested_at': str(row.get('requested_at', ''))[:80],
                        'status': 'pending'}
            decisions = data.get('decisions')
            if isinstance(decisions, list):
                self._decisions = [d for d in decisions[-MAX_DECISIONS:]
                                   if isinstance(d, dict)]
            brief = data.get('last_brief')
            if isinstance(brief, dict):
                self.last_brief = brief
