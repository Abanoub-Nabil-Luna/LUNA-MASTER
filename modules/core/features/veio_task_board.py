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
from datetime import datetime, timezone
from pathlib import Path

from modules.foundation.events import EventBus
from modules.foundation.path_safety import has_reparse_component, path_lock

MAX_TASKS = 300
MAX_TASK_HISTORY = 30
MAX_APPROVALS = 200
MAX_DECISIONS = 200
MAX_TASK_BOARD_FILE_BYTES = 2 * 1024 * 1024
MAX_RESOLVED_APPROVAL_TOMBSTONES = 1000
# ربط كل مهمة بسجل أذوناتها وأحداثها (بنود دورة حياة المهام): قوائم محدودة
# لكل صف مهمة — أذونات الطلب/الاستهلاك وأحداث التحقق والاستعادة.
MAX_TASK_PERMISSION_LINKS = 20
MAX_TASK_EVENT_LINKS = 30

# تسميات عرض مشتقة من مفردات foundation.tasks (orchestrator + task runner)
# — لا قاموس حالة مواز: مجرد تجميع للعرض.
_STATE_BUCKETS: dict = {
    'pending': 'queued', 'CREATED': 'queued', 'PLANNING': 'queued',
    'READY': 'queued',
    'running': 'running', 'RUNNING': 'running', 'VERIFYING': 'running',
    'retrying': 'running',
    'waiting_approval': 'waiting_for_user',
    'needs_reconciliation': 'waiting_for_user',
    'WAITING_FOR_APPROVAL': 'waiting_for_user',
    'queued': 'queued', 'interrupted': 'other',
    'completed': 'completed', 'COMPLETED': 'completed',
    'failed': 'failed', 'FAILED': 'failed',
    'cancelled': 'cancelled', 'CANCELLED': 'cancelled',
}

TERMINAL_STATES = ('COMPLETED', 'FAILED', 'CANCELLED')


def bucket_of(state: str) -> str:
    """حالة عرض مجمّعة — الحالات غير المعروفة تظهر 'other' لا تختفي."""
    return _STATE_BUCKETS.get(str(state or ''), 'other')


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='microseconds')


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
        self._resolved_approvals: dict[str, str] = {}
        self._pending_changes: list[dict] = []
        self._persistence_errors: list[str] = []
        self._load()
        self._unsubs = [
            self._bus.subscribe('durable.task_updated', self._on_task_state),
            self._bus.subscribe('task.created', self._on_task_created),
            self._bus.subscribe('task.completed', self._on_task_terminal),
            self._bus.subscribe('task.failed', self._on_task_failed),
            self._bus.subscribe('task.cancelled', self._on_task_terminal),
            self._bus.subscribe('task.progress', self._on_task_progress),
            self._bus.subscribe('task.needs_approval', self._on_needs_approval),
            self._bus.subscribe('task.permission', self._on_task_permission),
            self._bus.subscribe('task.verification', self._on_task_verification),
            self._bus.subscribe('task.needs_reconciliation', self._on_task_needs_reconciliation),
            self._bus.subscribe('task.recovered', self._on_task_recovered),
            self._bus.subscribe('subagent.state', self._on_subagent_state),
            self._bus.subscribe('approval.requested', self._on_approval_requested),
            self._bus.subscribe('approval.resolved', self._on_approval_resolved),
            self._bus.subscribe('proactive.decision', self._on_decision),
            self._bus.subscribe('proactive.brief_ready', self._on_brief),
        ]

    @property
    def bus(self) -> EventBus:
        """ناقل الأحداث الذي تعكسه اللوحة — لا تملك اللوحة ناقلًا خاصًا بها."""
        return self._bus

    def close(self) -> None:
        """Flush pending mirror deltas, then unsubscribe without stopping services."""
        try:
            self._save()
        except TaskBoardError:
            # The pending deltas and the visible persistence error remain available
            # on this instance; closing the view must not stop the host.
            pass
        for unsub in self._unsubs:
            unsub()
        self._unsubs = []

    # --- معالجات الأحداث ------------------------------------------------------------
    def _on_task_state(self, event) -> None:
        task_id = str(event.payload.get('task_id', ''))[:120]
        state = str(event.payload.get('state', ''))[:40]
        if not task_id or not state:
            return

        # DurableRunner completes its step checkpoint before the orchestrator
        # runs the independent output verifier. For orchestrated tasks, expose
        # that intermediate checkpoint as VERIFYING; only task.completed from
        # the orchestrator may move the board to COMPLETED.
        if state.casefold() == 'completed':
            with self._lock:
                current = self._tasks.get(task_id) or {}
                journal_id = current.get('journal_id', 0)
                managed = (
                    isinstance(journal_id, int)
                    and not isinstance(journal_id, bool)
                    and journal_id > 0
                )
            if managed:
                state = 'VERIFYING'

        row = self._upsert(task_id, state)
        self._save({'kind': 'task_upsert', 'row': row})

    def _on_task_created(self, event) -> None:
        task_id = str(event.payload.get('task_id', ''))[:120]
        if task_id:
            row = self._upsert(task_id, 'CREATED')
            journal_id = event.payload.get('journal_id')
            with self._lock:
                task = self._tasks.get(task_id)
                if task is not None and isinstance(journal_id, int) and not isinstance(journal_id, bool):
                    task['journal_id'] = journal_id
            self._save({'kind': 'task_upsert', 'row': self._copy_task(
                self._tasks.get(task_id, row))})

    def _on_task_terminal(self, event) -> None:
        state = {'task.completed': 'COMPLETED',
                 'task.cancelled': 'CANCELLED'}.get(event.name, 'FAILED')
        task_id = str(event.payload.get('task_id', ''))[:120]
        if task_id:
            row = self._upsert(task_id, state)
            self._save({'kind': 'task_upsert', 'row': row})

    def _on_task_failed(self, event) -> None:
        task_id = str(event.payload.get('task_id', ''))[:120]
        if task_id:
            row = self._upsert(
                task_id, 'FAILED', error=str(event.payload.get('error', ''))[:300]
            )
            self._save({'kind': 'task_upsert', 'row': row})

    def _on_task_progress(self, event) -> None:
        task_id = str(event.payload.get('task_id', ''))[:120]
        progress = event.payload.get('progress')
        with self._lock:
            task = self._tasks.get(task_id)
            if task is not None and isinstance(progress, (int, float)):
                task['progress'] = max(0.0, min(1.0, float(progress)))
                task['updated_at'] = _now_iso()
                self._save({
                    'kind': 'task_upsert',
                    'row': self._copy_task(task),
                })

    def _on_needs_approval(self, event) -> None:
        task_id = str(event.payload.get('task_id', ''))[:120]
        if task_id:
            row = self._upsert(
                task_id, 'WAITING_FOR_APPROVAL',
                error=str(event.payload.get('action', ''))[:300]
            )
            self._save({'kind': 'task_upsert', 'row': row})

    # --- روابط الأذونات والأحداث لكل مهمة ------------------------------------------
    def _append_task_link(self, task_id: str, field: str, row: dict, limit: int) -> None:
        """إلحاق رابط أذونات/أحداث بصف مهمة معروفة — مهام غير معروفة لا تُختلق."""
        with self._lock:
            task = self._tasks.get(task_id)
            if task is None:
                return
            links = task.setdefault(field, [])
            links.append(row)
            del links[:-limit]
            task['updated_at'] = _now_iso()
            self._save({
                'kind': 'task_upsert',
                'row': self._copy_task(task),
            })

    def _on_task_permission(self, event) -> None:
        """ربط إذن: طلب موافقة أو استهلاكها لمهمة معروفة (من مسار التنفيذ الحقيقي)."""
        task_id = str(event.payload.get('task_id', ''))[:120]
        if not task_id:
            return
        self._append_task_link(task_id, 'permissions', {
            'request_id': str(event.payload.get('request_id', ''))[:120],
            'step_id': str(event.payload.get('step_id', ''))[:120],
            'decision': str(event.payload.get('decision', ''))[:20],
            'at': _now_iso(),
        }, MAX_TASK_PERMISSION_LINKS)

    def _on_task_needs_reconciliation(self, event) -> None:
        """حالة صريحة لتأثير خارجي غير محسوم — لا تظهر المهمة كأنها تعمل."""
        task_id = str(event.payload.get('task_id', ''))[:120]
        if not task_id:
            return
        row = self._upsert(task_id, 'needs_reconciliation')
        self._save({'kind': 'task_upsert', 'row': row})
        self._append_task_link(task_id, 'events', {
            'kind': 'needs_reconciliation',
            'step_id': str(event.payload.get('step_id', ''))[:120],
            'key': str(event.payload.get('key', ''))[:200],
            'at': _now_iso(),
        }, MAX_TASK_EVENT_LINKS)

    def _on_task_verification(self, event) -> None:
        """ربط تحقق: نتيجة فحص المخرجات — الإكمال لا يُعلن قبل اجتيازه."""
        task_id = str(event.payload.get('task_id', ''))[:120]
        if not task_id:
            return
        passed = event.payload.get('passed')
        self._append_task_link(task_id, 'events', {
            'kind': 'verification',
            'passed': bool(passed) if isinstance(passed, bool) else None,
            'reason': str(event.payload.get('reason', ''))[:200],
            'at': _now_iso(),
        }, MAX_TASK_EVENT_LINKS)

    def _on_task_recovered(self, event) -> None:
        """ربط استعادة: المهمة استؤنفت من القرص بعد إعادة تشغيل التطبيق."""
        task_id = str(event.payload.get('task_id', ''))[:120]
        if not task_id:
            return
        self._append_task_link(task_id, 'events', {
            'kind': 'recovered',
            'state': str(event.payload.get('state', ''))[:40],
            'reason': 'dead_letter' if event.payload.get('dead_letter') else '',
            'at': _now_iso(),
        }, MAX_TASK_EVENT_LINKS)

    def _on_subagent_state(self, event) -> None:
        """حالة وكيل فرعي (من مسار الفرق الحقيقي) — مرآة بلا اختلاق حالات."""
        task_id = str(event.payload.get('task_id', ''))[:120]
        state = str(event.payload.get('state', ''))[:40]
        if not task_id or not state:
            return
        row = self._upsert(task_id, state,
                           error=str(event.payload.get('error', ''))[:300])
        self._save({'kind': 'task_upsert', 'row': row})

    def _on_approval_requested(self, event) -> None:
        request_id = str(event.payload.get('request_id', ''))[:120]
        action = str(event.payload.get('action', ''))[:300]
        if not request_id:
            return
        row = {
            'request_id': request_id,
            'action': action,
            'requested_at': _now_iso(),
            'status': 'pending',
        }
        with self._lock:
            self._approvals[request_id] = row
            self._evict_approvals()
            self._save({'kind': 'approval_upsert', 'row': dict(row)})

    def _on_approval_resolved(self, event) -> None:
        request_id = str(event.payload.get('request_id', ''))[:120]
        if not request_id:
            return
        with self._lock:
            self._approvals.pop(request_id, None)
            self._save({
                'kind': 'approval_remove',
                'request_id': request_id,
                'at': _now_iso(),
            })

    def _on_decision(self, event) -> None:
        row = {
            'event_key': str(event.payload.get('event_key', ''))[:200],
            'decision': str(event.payload.get('decision', ''))[:20],
            'at': _now_iso(),
        }
        with self._lock:
            self._decisions.append(row)
            del self._decisions[:-MAX_DECISIONS]
            self._save({'kind': 'decision_append', 'row': dict(row)})

    def _on_brief(self, event) -> None:
        row = {
            'brief_id': str(event.payload.get('brief_id', ''))[:120],
            'at': _now_iso(),
        }
        with self._lock:
            self.last_brief = row
            self._save({'kind': 'brief_update', 'row': dict(row)})

    # --- الحالة الداخلية -------------------------------------------------------------
    def _upsert(self, task_id: str, state: str, *, error: str = '') -> dict:
        now = _now_iso()
        with self._lock:
            task = self._tasks.get(task_id)
            if task is None:
                task = {'task_id': task_id, 'goal': '', 'state': '',
                        'error': '', 'progress': 0.0, 'journal_id': 0,
                        'permissions': [], 'events': [],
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
            return self._copy_task(task)

    @staticmethod
    def _copy_task(task: dict) -> dict:
        return {
            **task,
            'history': [dict(item) for item in task.get('history', [])],
            'permissions': [dict(item) for item in task.get('permissions', [])],
            'events': [dict(item) for item in task.get('events', [])],
        }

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
                'persistence_error': self._persistence_errors[-1] if self._persistence_errors else '',
                'counts': counts,
            }

    # --- الاستمرارية ---------------------------------------------------------------

    @staticmethod
    def _empty_store() -> dict:
        return {
            'tasks': [],
            'approvals': [],
            'decisions': [],
            'last_brief': {},
            'resolved_approvals': {},
        }

    @staticmethod
    def _normalize_store_data(data: dict) -> dict:
        if type(data) is not dict:
            return TaskBoard._empty_store()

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
                journal_id = row.get('journal_id', 0)
                if type(journal_id) is not int or isinstance(journal_id, bool) or journal_id < 0:
                    journal_id = 0

                def _clean_links(raw_links, limit):
                    if type(raw_links) is not list:
                        return []
                    rows = []
                    for item in raw_links[-limit:]:
                        if type(item) is not dict:
                            continue
                        clean = {}
                        for link_key, value in item.items():
                            if type(link_key) is not str:
                                continue
                            if value is None or type(value) in (str, bool, int):
                                clean[link_key[:40]] = value
                            elif type(value) is float and math.isfinite(value):
                                clean[link_key[:40]] = value
                            else:
                                clean[link_key[:40]] = str(value)[:300]
                        rows.append(clean)
                    return rows

                loaded_tasks[key] = {
                    'task_id': key,
                    'goal': row.get('goal', '')[:300] if type(row.get('goal', '')) is str else '',
                    'state': row.get('state', '')[:40] if type(row.get('state', '')) is str else '',
                    'error': row.get('error', '')[:300] if type(row.get('error', '')) is str else '',
                    'progress': max(0.0, min(1.0, progress_value)),
                    'journal_id': journal_id,
                    'permissions': _clean_links(row.get('permissions'), MAX_TASK_PERMISSION_LINKS),
                    'events': _clean_links(row.get('events'), MAX_TASK_EVENT_LINKS),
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

        resolved = {}
        raw_resolved = data.get('resolved_approvals')
        if type(raw_resolved) is dict:
            for request_id, at in list(raw_resolved.items())[-MAX_RESOLVED_APPROVAL_TOMBSTONES:]:
                if type(request_id) is str and request_id.strip() and type(at) is str:
                    resolved[request_id.strip()[:120]] = at[:80]

        # A resolved approval tombstone wins over a stale pending row.
        for request_id in resolved:
            loaded_approvals.pop(request_id, None)

        return {
            'tasks': list(loaded_tasks.values()),
            'approvals': list(loaded_approvals.values()),
            'decisions': loaded_decisions,
            'last_brief': loaded_brief,
            'resolved_approvals': resolved,
        }

    def _read_store_locked(self) -> dict:
        """Read and normalize the latest snapshot; caller holds the path lock."""
        if self.store_path is None:
            return self._empty_store()
        if has_reparse_component(self.store_path):
            raise TaskBoardError("task board storage path contains a redirected component")
        if not self.store_path.exists():
            return self._empty_store()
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
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeError, ValueError, TypeError, RecursionError):
            # Preserve the established recovery behavior for corrupt JSON:
            # start with an empty mirror, then write only the next valid delta.
            return self._empty_store()
        return self._normalize_store_data(data)

    def _apply_store(self, payload: dict) -> None:
        self._tasks = {
            row['task_id']: self._copy_task(row) for row in payload['tasks']
        }
        self._approvals = {
            row['request_id']: dict(row) for row in payload['approvals']
        }
        self._decisions = [dict(row) for row in payload['decisions']]
        self.last_brief = dict(payload['last_brief'])
        self._resolved_approvals = dict(payload['resolved_approvals'])

    def _record_persistence_error(self, message: str) -> None:
        # Messages are fixed categories; paths, exception strings and payloads
        # are intentionally excluded from the observable status.
        safe = message[:120]
        with self._lock:
            self._persistence_errors.append(safe)
            del self._persistence_errors[:-20]

    def _queue_change(self, change: dict) -> None:
        kind = change.get('kind')
        if kind in ('task_upsert', 'approval_upsert'):
            row = change.get('row') or {}
            key_field = 'task_id' if kind == 'task_upsert' else 'request_id'
            key = row.get(key_field)
            self._pending_changes = [
                item for item in self._pending_changes
                if not (
                    item.get('kind') == kind
                    and (item.get('row') or {}).get(key_field) == key
                )
            ]
        elif kind == 'approval_remove':
            key = change.get('request_id')
            self._pending_changes = [
                item for item in self._pending_changes
                if not (
                    item.get('kind') in ('approval_upsert', 'approval_remove')
                    and (
                        (item.get('row') or {}).get('request_id') == key
                        if item.get('kind') == 'approval_upsert'
                        else item.get('request_id') == key
                    )
                )
            ]
        elif kind == 'decision_append':
            key = (change.get('row') or {}).get('event_key')
            self._pending_changes = [
                item for item in self._pending_changes
                if not (
                    item.get('kind') == kind
                    and (item.get('row') or {}).get('event_key') == key
                )
            ]
        elif kind == 'brief_update':
            self._pending_changes = [
                item for item in self._pending_changes if item.get('kind') != kind
            ]
        self._pending_changes.append(change)

    def _save(self, change: dict | None = None) -> None:
        if self.store_path is None:
            return
        temporary = None
        try:
            with self._lock:
                if change is not None:
                    self._queue_change(change)
                if not self._pending_changes:
                    return
                with path_lock(self.store_path):
                    if has_reparse_component(self.store_path):
                        raise TaskBoardError("task board storage path contains a redirected component")
                    self.store_path.parent.mkdir(parents=True, exist_ok=True)
                    if has_reparse_component(self.store_path) or has_reparse_component(self.store_path.parent):
                        raise TaskBoardError("task board storage parent contains a redirected component")

                    latest = self._read_store_locked()
                    tasks = {row['task_id']: row for row in latest['tasks']}
                    approvals = {row['request_id']: row for row in latest['approvals']}
                    decisions = list(latest['decisions'])
                    resolved = dict(latest['resolved_approvals'])
                    brief = dict(latest['last_brief'])

                    for item in self._pending_changes:
                        kind = item.get('kind')
                        if kind == 'task_upsert':
                            row = item['row']
                            key = row['task_id']
                            previous = tasks.get(key)
                            if previous is None or row.get('updated_at', '') >= previous.get('updated_at', ''):
                                tasks[key] = self._copy_task(row)
                        elif kind == 'approval_upsert':
                            row = item['row']
                            key = row['request_id']
                            if key not in resolved:
                                approvals[key] = dict(row)
                        elif kind == 'approval_remove':
                            key = item['request_id']
                            approvals.pop(key, None)
                            resolved[key] = item.get('at', _now_iso())
                        elif kind == 'decision_append':
                            row = item['row']
                            decisions = [
                                old for old in decisions
                                if not (
                                    old.get('event_key') == row.get('event_key')
                                    and old.get('decision') == row.get('decision')
                                )
                            ]
                            decisions.append(dict(row))
                        elif kind == 'brief_update':
                            row = item['row']
                            if row.get('at', '') >= brief.get('at', ''):
                                brief = dict(row)

                    if len(tasks) > MAX_TASKS:
                        ordered = sorted(tasks.values(), key=lambda row: row.get('updated_at', ''))
                        for row in ordered:
                            if len(tasks) <= MAX_TASKS:
                                break
                            if row.get('state') in TERMINAL_STATES:
                                tasks.pop(row['task_id'], None)
                        for row in sorted(tasks.values(), key=lambda row: row.get('updated_at', '')):
                            if len(tasks) <= MAX_TASKS:
                                break
                            tasks.pop(row['task_id'], None)
                    if len(approvals) > MAX_APPROVALS:
                        ordered = sorted(approvals.values(), key=lambda row: row.get('requested_at', ''))
                        for row in ordered[:len(approvals) - MAX_APPROVALS]:
                            approvals.pop(row['request_id'], None)
                    decisions = decisions[-MAX_DECISIONS:]
                    if len(resolved) > MAX_RESOLVED_APPROVAL_TOMBSTONES:
                        ordered_resolved = sorted(resolved.items(), key=lambda pair: pair[1])
                        resolved = dict(ordered_resolved[-MAX_RESOLVED_APPROVAL_TOMBSTONES:])

                    payload = {
                        'tasks': list(tasks.values()),
                        'approvals': list(approvals.values()),
                        'decisions': decisions,
                        'last_brief': brief,
                        'resolved_approvals': resolved,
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

                    self._apply_store(payload)
                    self._pending_changes.clear()
                    self._persistence_errors.clear()
        except TaskBoardError as exc:
            self._record_persistence_error(str(exc))
            raise
        except (OSError, TypeError, ValueError, OverflowError, RecursionError):
            self._record_persistence_error("task board storage or serialization failed")
            raise TaskBoardError("task board persistence failed") from None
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
                payload = self._read_store_locked()
        except TaskBoardError:
            raise
        except (OSError, TypeError, ValueError, RecursionError):
            return
        with self._lock:
            self._apply_store(payload)
