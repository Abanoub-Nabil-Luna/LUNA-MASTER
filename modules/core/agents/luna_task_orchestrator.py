# -*- coding: utf-8 -*-
"""منسّق مهام الوكلاء — Agent Task Orchestrator: الطابور ← الموافقات ← التنفيذ ← التحقق.

يطوّر الأنظمة الموجودة ولا يكررها (بنود 52–65 من قائمة الإغلاق):
- `agent_priority_queue.AgentPriorityQueue` (نظام #3 agent_orchestrator): طابور
  أولويات + إلغاء تعاوني — كان غير موصول بأي مسار تنفيذ؛ هذا المنسّق هو مستهلكه.
- `features.veio_durable_runner.DurableRunner`: checkpoints لكل خطوة + استئناف
  بعد العطل + مصالحة الخطوات التي كانت running وقت الانهيار.
- `agents.agent_task_lifecycle.AgentTaskLifecycle`: سجل أحداث hash-chained
  يبنيه المستوى العلوي؛ المنسّق يربط كل مهمة durable بسجلها عبر journal_id.
- `safety.veio_approval_inbox.ApprovalInbox`: بوابة الموافقات المركزية — لا
  خطوة خارجية تُنفَّذ بلا صلاحية وموافقة محددة تُستهلك قبل التنفيذ.
- `agents.luna_effect_ledger.EffectLedger`: سجل المآثر الخارجية — لا أثر خارجي
  يُطبَّق مرتين حتى لو انهار التطبيق بين الأثر والـcheckpoint.

العقد:
- `submit()` ينشئ المهمة الدائمة أولاً (persist) ثم يدخلها الطابور — فشل
  الطابور لا يفقد المهمة: تبقى على القرص ويعيد `recover()` ربطها.
- `run_pending()` يدفع طابورًا واحدًا في كل استدعاء: بوابة الموافقات أولاً —
  أي خطوة خارجية بلا موافقة معلّقة تُرجع المهمة للحالة waiting_approval
  (عبر حدث task.needs_approval) بلا تنفيذ؛ الأثر غير المحسوم في سجل المآثر
  يوقف المهمة حتى مصالحة صريحة؛ ثم التنفيذ عبر DurableRunner؛ ثم التحقق من
  المخرجات قبل إعلان الإكمال — بلا تحقق ناجح لا يُنشر task.completed.
- `cancel()` إلغاء تعاوني متدرج: الطابور ثم المشغّل الدائم ثم سجل الحياة.
- `recover()` يعيد بناء الحالة فقط بعد إعادة التشغيل ولا ينفّذ خطوات —
  إعادة ربط الطابور + إبلاغ الأثر غير المحسوم للفحص.
- كل الأحداث عبر EventBus المركزي؛ لا Qt ولا شبكة.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable

from modules.foundation.events import EventBus
from modules.foundation.path_safety import has_reparse_component, path_lock
from modules.foundation.secrets import scrub_text

from modules.core.agents.agent_priority_queue import (AgentPriorityQueue,
                                                     MAX_PRIORITY,
                                                     MIN_PRIORITY,
                                                     PriorityQueueError)
from modules.core.agents.luna_effect_ledger import (STATE_ATTEMPTED,
                                                    STATE_COMMITTED,
                                                    EffectLedger,
                                                    EffectLedgerError)
from modules.core.features.veio_durable_runner import (DurableRunner,
                                                       DurableRunnerError)
from modules.core.safety.veio_approval_inbox import (ApprovalInbox,
                                                     ApprovalInboxError)
from modules.foundation.permissions import (PERMISSION_LEVELS,
                                            PermissionDenied)

# مفردات حالة المهمة من العقد المركزي — لا تعريف مواز.
from modules.foundation.tasks import (ORCH_CANCELLED, ORCH_COMPLETED,
                                      ORCH_FAILED, ORCH_PENDING,
                                      ORCH_RUNNING)

META_SCHEMA_VERSION = 1
MAX_META_FILE_BYTES = 256 * 1024
DEFAULT_PRIORITY = 5
SOURCE_PREFIX = 'task:'
EVENT_SOURCE = 'task_orchestrator'
STATE_WAITING_APPROVAL = 'waiting_approval'
STATE_NEEDS_RECONCILIATION = 'needs_reconciliation'

# المهام الفرعية (بند 56): أب مجمّع لا ينفذ بنفسه — كل فرعية مهمة دائمة كاملة
# المواصفات (طابور/موافقات/سجل مآثر/سجل حياة/تحقق)، والأب لا يُعلن إكماله
# إلا بعد تحقق كل الفرقية. الحد يوافق حد مهام الفريق الواحد في luna_agent_teams.
MAX_SUBTASKS = 12
PARENT_PREFIX = 'parent-'
_AGENT_ROLE_RE = re.compile(r'[a-z][a-z0-9_]{0,40}\Z')


class TaskOrchestratorError(RuntimeError):
    """خطأ تشغيلي في المنسّق — يُرفع ولا يُبتلع."""


class ReconciliationRequired(ValueError):
    """أثر خارجي غير محسوم — تنفيذ بلا مصالحة مرفوض (خطأ نهائي fail-closed)."""


class TaskExecutionInterrupted(BaseException):
    """A host shutdown interrupted an external task; keep it reconciliation-gated."""


def _valid_permission(value: Any) -> str:
    level = str(value or '').strip()
    if level not in PERMISSION_LEVELS or level == 'none':
        raise TaskOrchestratorError(
            f'external step requires a concrete permission level, got {level!r}')
    return level


def _now_iso() -> str:
    return time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime())


class AgentTaskOrchestrator:
    """طابور ← بوابة موافقات ← مشغّل دائم ← سجل حياة ← تحقق قبل الإعلان."""

    def __init__(self, *, bus: EventBus, runner: DurableRunner,
                 lifecycle: Any, approvals: ApprovalInbox, ledger: EffectLedger,
                 store_dir: str | Path, queue: AgentPriorityQueue | None = None,
                 verifier: Callable[[dict, dict], tuple[bool, str]] | None = None):
        if bus is None or runner is None or approvals is None or ledger is None:
            raise TaskOrchestratorError('bus, runner, approvals and ledger are required')
        if lifecycle is None:
            raise TaskOrchestratorError('task lifecycle journal is required')
        self._bus = bus
        self._runner = runner
        self._lifecycle = lifecycle
        self._approvals = approvals
        self._ledger = ledger
        self._queue = queue
        self._verifier = verifier
        self._default_executor: Callable[[Any], str] | None = None
        self._agent_executors: dict[str, Callable[[Any], str]] = {}
        self._store_dir = Path(store_dir).expanduser()
        self._lock = threading.RLock()
        self._exec_lock = threading.Lock()
        try:
            with path_lock(self._store_dir):
                if has_reparse_component(self._store_dir):
                    raise TaskOrchestratorError('orchestrator store dir contains a redirected path')
                self._store_dir.mkdir(parents=True, exist_ok=True)
                if has_reparse_component(self._store_dir) or not self._store_dir.is_dir():
                    raise TaskOrchestratorError('orchestrator store dir is not a safe directory')
        except TaskOrchestratorError:
            raise
        except OSError:
            raise TaskOrchestratorError('orchestrator store dir could not be created') from None

    @property
    def bus(self):
        """Shared EventBus owner injected by BackgroundHost."""
        return self._bus

    @property
    def runner(self):
        """Shared DurableRunner owner injected by BackgroundHost."""
        return self._runner

    @property
    def lifecycle(self):
        """Shared privacy-preserving AgentTaskLifecycle journal."""
        return self._lifecycle

    @property
    def approvals(self):
        """Shared ApprovalInbox owner injected by BackgroundHost."""
        return self._approvals

    # --- البيانات الوصفية لكل مهمة (تبقى بعد إعادة التشغيل) -----------------------
    def _meta_path(self, task_id: str) -> Path:
        tid = str(task_id or '').strip()
        if not tid or '/' in tid or '\\' in tid or '..' in tid or len(tid) > 80:
            raise TaskOrchestratorError('invalid task id for metadata')
        path = self._store_dir / 'meta' / f'{tid}.json'
        if has_reparse_component(path):
            raise TaskOrchestratorError('metadata path contains a redirected component')
        return path

    def _write_meta(self, task_id: str, meta: dict) -> None:
        path = self._meta_path(task_id)
        meta = {**meta, 'schema_version': META_SCHEMA_VERSION, 'updated_at': _now_iso()}
        try:
            encoded = json.dumps(meta, ensure_ascii=False, allow_nan=False,
                                 separators=(',', ':')).encode('utf-8')
        except (TypeError, ValueError, RecursionError, OverflowError):
            raise TaskOrchestratorError('task metadata is not serializable') from None
        if len(encoded) > MAX_META_FILE_BYTES:
            raise TaskOrchestratorError('task metadata exceeds its size limit')
        temporary = None
        try:
            with path_lock(path):
                path.parent.mkdir(parents=True, exist_ok=True)
                if has_reparse_component(path):
                    raise TaskOrchestratorError('metadata path changed during write')
                fd, temp_name = tempfile.mkstemp(
                    prefix=f'.{path.name}.', suffix='.tmp', dir=str(path.parent))
                temporary = Path(temp_name)
                with os.fdopen(fd, 'wb') as stream:
                    stream.write(encoded)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary, path)
                temporary = None
        except OSError as exc:
            raise TaskOrchestratorError('task metadata could not be written') from exc
        finally:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass

    def load_meta(self, task_id: str) -> dict | None:
        try:
            path = self._meta_path(task_id)
        except TaskOrchestratorError:
            return None
        try:
            if not path.is_file() or path.stat().st_size > MAX_META_FILE_BYTES:
                return None
            with path.open('rb') as stream:
                raw = json.loads(stream.read(MAX_META_FILE_BYTES + 1).decode('utf-8'))
        except (OSError, UnicodeError, ValueError, TypeError, RecursionError):
            return None
        return raw if type(raw) is dict and raw.get('schema_version') == META_SCHEMA_VERSION else None

    # --- الإدخال -------------------------------------------------------------------
    def submit(self, goal: str, steps: list[dict], *, priority: int = DEFAULT_PRIORITY,
               mode: str = 'other',
               verifier: Callable[[dict, dict], tuple[bool, str]] | None = None,
               agent_role: str | None = None,
               parent_task_id: str | None = None) -> dict:
        """ينشئ مهمة دائمة من خطوات ويدخلها طابور الأولويات.

        كل خطوة قاموس: {name, payload?, idempotency_key?, external?, permission?, target?}.
        الخطوة الخارجية (external=True) تحتاج permission من PERMISSION_LEVELS —
        ولها مفتاح idempotency تلقائي إن لم يقدَّم؛ وتُنفَّذ فقط بعد موافقة مُستهلكة.
        agent_role يربط المهمة بدور وكيل (توزيع على الوكلاء — بند 56)؛
        parent_task_id يربطها بمهمة أب تجمع نتائج الفرقية.
        """
        goal_text = str(goal or '').strip()
        if not goal_text or len(goal_text) > 500:
            raise TaskOrchestratorError('goal is required (max 500 chars)')
        if type(steps) is not list or not steps:
            raise TaskOrchestratorError('at least one step is required')
        try:
            level = int(priority)
        except (TypeError, ValueError):
            raise TaskOrchestratorError('priority must be an integer') from None
        if not MIN_PRIORITY <= level <= MAX_PRIORITY:
            raise TaskOrchestratorError(f'priority must be within [{MIN_PRIORITY}, {MAX_PRIORITY}]')
        role = str(agent_role or '').strip()
        if role and not _AGENT_ROLE_RE.fullmatch(role):
            raise TaskOrchestratorError(
                'agent role must match [a-z][a-z0-9_]{0,40}') from None
        parent_id = None
        if parent_task_id is not None:
            parent_id = str(parent_task_id).strip() or None
            if parent_id is not None and (
                    not parent_id.startswith(PARENT_PREFIX) or '/' in parent_id
                    or '\\' in parent_id or '..' in parent_id or len(parent_id) > 80):
                raise TaskOrchestratorError('parent task id is not a parent container id')

        runner_steps: list[dict] = []
        specs: list[dict | None] = []
        for index, raw in enumerate(steps):
            if type(raw) is not dict:
                raise TaskOrchestratorError(f'step {index}: must be an object')
            name = raw.get('name')
            if type(name) is not str or not name.strip() or len(name.strip()) > 200:
                raise TaskOrchestratorError(f'step {index}: name must contain 1-200 characters')
            is_external = bool(raw.get('external'))
            entry: dict = {'name': name.strip()}
            if raw.get('id') is not None:
                entry['id'] = raw.get('id')
            if raw.get('payload') is not None:
                entry['payload'] = raw.get('payload')
            spec: dict | None = None
            if is_external:
                permission = _valid_permission(raw.get('permission'))
                key = raw.get('idempotency_key')
                if key is not None and (type(key) is not str or not key.strip()):
                    raise TaskOrchestratorError(f'step {index}: idempotency key must be a non-empty string')
                if not key:
                    key = f'ext-{uuid.uuid4().hex[:16]}'
                target = str(raw.get('target') or '')[:300]
                spec = {'external': True, 'permission': permission,
                        'target': scrub_text(target, max_chars=300), 'key': key}
                entry['idempotency_key'] = key
            specs.append(spec)
            runner_steps.append(entry)

        try:
            task = self._runner.create_task(goal_text, runner_steps)
        except DurableRunnerError as exc:
            raise TaskOrchestratorError(f'durable task rejected: {exc}') from exc

        meta = {
            'task_id': task.id, 'mode': str(mode or 'other')[:16],
            'priority': level, 'goal': goal_text[:500],
            'steps': {step.id: (spec or {'external': False})
                      for step, spec in zip(task.steps, specs)},
            'created_at': _now_iso(),
        }
        if role:
            meta['agent_role'] = role
        if parent_id:
            meta['parent_task_id'] = parent_id
        journal_id = None
        try:
            journal_id = int(self._lifecycle.begin(meta['mode']))
        except Exception as exc:
            try:
                self._runner.cancel(task.id, reason='lifecycle journal unavailable')
            except Exception:
                pass
            raise TaskOrchestratorError('task lifecycle journal rejected the task') from exc
        meta['journal_id'] = journal_id
        self._write_meta(task.id, meta)

        if self._queue is not None:
            try:
                self._queue.enqueue(task.id, level)
            except PriorityQueueError as exc:
                # المهمة محفوظة على القرص — recover() يعيد ربطها بالطابور لاحقًا.
                raise TaskOrchestratorError(
                    f'priority queue rejected the task (recoverable): {exc}') from exc
        self._publish('task.created', {
            'task_id': task.id, 'goal': scrub_text(goal_text, max_chars=200),
            'priority': level, 'journal_id': journal_id, 'steps': len(task.steps),
        })
        if parent_id:
            self._publish('task.subtask', {
                'task_id': task.id, 'parent_id': parent_id, 'agent_role': role})
        return {'task_id': task.id, 'journal_id': journal_id,
                'priority': level, 'steps': len(task.steps)}

    # --- المهام الفرعية والتوزيع على الوكلاء (بند 56) --------------------------------
    def submit_parent(self, goal: str, subtasks: list[dict], *,
                      priority: int = DEFAULT_PRIORITY, mode: str = 'other') -> dict:
        """ينشئ أبًا مجمّعًا وفرعية حقيقية موزعة على أدوار وكلاء.

        كل فرعية مهمة دائمة مستقلة بكل مسار الأمان (موافقات لكل خطوة خارجية،
        سجل مآثر لكل أثر، سجل حياة، تحقق قبل إعلان إكمالها). الأب لا ينفذ شيئًا:
        حالته مشتقة من الفرقية ولا يُنشر completed له إلا بعد تحقق كل فرعية.
        كل عنصر في subtasks: {goal, steps, agent_role?, priority?}.
        """
        goal_text = str(goal or '').strip()
        if not goal_text or len(goal_text) > 500:
            raise TaskOrchestratorError('goal is required (max 500 chars)')
        if type(subtasks) is not list or not 1 <= len(subtasks) <= MAX_SUBTASKS:
            raise TaskOrchestratorError(
                f'subtasks must be a list of 1..{MAX_SUBTASKS} items')
        try:
            level = int(priority)
        except (TypeError, ValueError):
            raise TaskOrchestratorError('priority must be an integer') from None
        if not MIN_PRIORITY <= level <= MAX_PRIORITY:
            raise TaskOrchestratorError(f'priority must be within [{MIN_PRIORITY}, {MAX_PRIORITY}]')

        normalized: list[tuple[str, list[dict], str, int]] = []
        for index, raw in enumerate(subtasks):
            if type(raw) is not dict:
                raise TaskOrchestratorError(f'subtask {index}: must be an object')
            sub_goal = str(raw.get('goal') or '').strip()
            if not sub_goal or len(sub_goal) > 500:
                raise TaskOrchestratorError(
                    f'subtask {index}: goal is required (max 500 chars)')
            sub_steps = raw.get('steps')
            if type(sub_steps) is not list or not sub_steps:
                raise TaskOrchestratorError(f'subtask {index}: at least one step is required')
            sub_role = str(raw.get('agent_role') or '').strip()
            if sub_role and not _AGENT_ROLE_RE.fullmatch(sub_role):
                raise TaskOrchestratorError(
                    f'subtask {index}: agent role must match [a-z][a-z0-9_]{{0,40}}')
            try:
                sub_level = int(raw.get('priority', level))
            except (TypeError, ValueError):
                raise TaskOrchestratorError(
                    f'subtask {index}: priority must be an integer') from None
            if not MIN_PRIORITY <= sub_level <= MAX_PRIORITY:
                raise TaskOrchestratorError(
                    f'subtask {index}: priority must be within [{MIN_PRIORITY}, {MAX_PRIORITY}]')
            normalized.append((sub_goal, sub_steps, sub_role, sub_level))

        parent_id = f'{PARENT_PREFIX}{uuid.uuid4().hex[:16]}'
        journal_id = None
        created: list[dict] = []
        try:
            journal_id = int(self._lifecycle.begin(str(mode or 'other')[:16]))
            for sub_goal, sub_steps, sub_role, sub_level in normalized:
                created.append(self.submit(
                    sub_goal, sub_steps, priority=sub_level, mode=mode,
                    agent_role=sub_role or None, parent_task_id=parent_id))
        except BaseException:
            # تراجع ذري: لا يُترك أب نصف مُنشأ — تُلغى الفرقية المنشأة وسجل الأب،
            # ويرتفع الخطأ الأصلي كما هو.
            for row in created:
                try:
                    self.cancel(str(row['task_id']))
                except Exception:
                    pass
            if journal_id:
                try:
                    self._lifecycle.cancel_if_active(journal_id)
                except Exception:
                    pass
            raise

        roles = {row['task_id']: sub_role
                 for row, (_, _, sub_role, _) in zip(created, normalized)}
        meta = {
            'kind': 'parent', 'task_id': parent_id, 'goal': goal_text[:500],
            'subtask_ids': [row['task_id'] for row in created],
            'agent_roles': roles, 'priority': level,
            'mode': str(mode or 'other')[:16], 'journal_id': journal_id,
            'created_at': _now_iso(), 'derived_state': 'running',
        }
        self._write_meta(parent_id, meta)
        self._publish('task.created', {
            'task_id': parent_id, 'goal': scrub_text(goal_text, max_chars=200),
            'priority': level, 'journal_id': journal_id, 'steps': len(created),
        })
        return {'task_id': parent_id, 'journal_id': journal_id,
                'subtask_ids': [row['task_id'] for row in created]}

    def bind_agent(self, role: str, executor: Callable[[Any], str]) -> None:
        """يربط منفّذًا بدور وكيل — مهام ذلك الدور تُنفَّذ به دون منفّذ عام."""
        role_text = str(role or '').strip()
        if not _AGENT_ROLE_RE.fullmatch(role_text):
            raise TaskOrchestratorError('agent role must match [a-z][a-z0-9_]{0,40}')
        if not callable(executor):
            raise TaskOrchestratorError('executor must be callable')
        self._agent_executors[role_text] = executor

    def _parent_children(self, meta: dict) -> list[dict]:
        rows: list[dict] = []
        for cid in meta.get('subtask_ids') or []:
            child_meta = self.load_meta(str(cid)) or {}
            outcome = child_meta.get('last_outcome')
            outcome = outcome if type(outcome) is dict else {}
            try:
                durable = self._runner.get(str(cid)) if hasattr(self._runner, 'get') else None
            except Exception:
                durable = None
            durable_state = durable.get('state') if isinstance(durable, dict) else None
            rows.append({
                'task_id': str(cid),
                'agent_role': str(child_meta.get('agent_role') or ''),
                'state': str(outcome.get('state') or durable_state or 'pending'),
                'durable_state': durable_state,
                'verified': bool(outcome.get('verified')),
                'error': str(outcome.get('reason') or ''),
            })
        return rows

    @staticmethod
    def _derive_parent_state(rows: list[dict]) -> tuple[str, bool, str]:
        """حالة الأب مشتقة حصرًا من نتائج الفرقية الموثقة — لا إعلان قبل تحققها."""
        if not rows:
            return 'failed', False, 'parent has no subtasks'
        failed_states = ('failed', 'verification_failed', 'denied', 'error')
        terminal_states = ('completed', 'failed', 'verification_failed',
                           'denied', 'error', 'cancelled')
        for row in rows:
            if row['state'] in failed_states:
                return 'failed', False, (row['error']
                                         or f"subtask {row['task_id']} is {row['state']}")
        if all(row['state'] == 'completed' and row['verified'] for row in rows):
            return 'completed', True, ''
        if all(row['state'] in terminal_states for row in rows):
            return 'cancelled', False, ''
        return 'running', False, ''

    def _refresh_parent(self, parent_id: str) -> str:
        """يعيد اشتقاق حالة الأب ويحسم سجل حياته عند الانتقال لحالة نهائية."""
        with self._lock:
            meta = self.load_meta(parent_id)
            if meta is None or meta.get('kind') != 'parent':
                return 'unknown'
            rows = self._parent_children(meta)
            state, all_verified, first_error = self._derive_parent_state(rows)
            previous = str(meta.get('derived_state') or '')
            if state == previous:
                return state
            meta['derived_state'] = state
            if state == 'failed':
                meta['parent_error'] = scrub_text(first_error, max_chars=300)
            self._write_meta(parent_id, meta)
        journal_id = int(meta.get('journal_id') or 0)
        try:
            if state == 'completed' and journal_id:
                self._lifecycle.complete(journal_id, verified=all_verified)
            elif state == 'failed' and journal_id:
                self._lifecycle.fail(journal_id, 'SubtaskFailed')
            elif state == 'cancelled' and journal_id:
                self._lifecycle.cancel_if_active(journal_id)
        except Exception as exc:
            # العرض يُعلن من الفرقية مهما كان؛ عطل السجل يُوثق في الmeta ليظهر في parent_status.
            try:
                current = self.load_meta(parent_id) or {}
                current['journal_error'] = scrub_text(repr(exc), max_chars=120)
                self._write_meta(parent_id, current)
            except TaskOrchestratorError:
                pass
        if state == 'completed':
            self._publish('task.completed', {
                'task_id': parent_id, 'verified': all_verified})
        elif state == 'failed':
            self._publish('task.failed', {
                'task_id': parent_id,
                'error': scrub_text(first_error, max_chars=300)})
        elif state == 'cancelled':
            self._publish('task.cancelled', {
                'task_id': parent_id, 'reason': 'all subtasks cancelled'})
        return state

    def parent_status(self, parent_id: str) -> dict:
        """حالة الأب: الفرقية لكل وكيل، وتقدم كل دور ونتائجه وأخطاؤه."""
        pid = str(parent_id or '').strip()
        meta = self.load_meta(pid)
        if meta is None or meta.get('kind') != 'parent':
            raise TaskOrchestratorError(f'unknown parent task: {pid!r}')
        rows = self._parent_children(meta)
        agents: dict[str, dict] = {}
        for row in rows:
            role = row['agent_role'] or 'unassigned'
            bucket = agents.setdefault(
                role, {'total': 0, 'completed': 0, 'failed': 0, 'active': 0})
            bucket['total'] += 1
            if row['state'] == 'completed' and row['verified']:
                bucket['completed'] += 1
            elif row['state'] in ('failed', 'verification_failed', 'denied', 'error'):
                bucket['failed'] += 1
            else:
                bucket['active'] += 1
        state, all_verified, first_error = self._derive_parent_state(rows)
        return {
            'parent_id': pid, 'goal': str(meta.get('goal') or ''),
            'state': state, 'recorded_state': str(meta.get('derived_state') or ''),
            'verified': all_verified, 'subtasks': rows, 'agents': agents,
            'journal_id': int(meta.get('journal_id') or 0),
            'first_error': first_error,
            'journal_error': str(meta.get('journal_error') or ''),
        }

    def list_parents(self) -> list[dict]:
        """كل الأبوات المحفوظة على القرص — تظل ظاهرة بعد إعادة التشغيل."""
        try:
            paths = sorted((self._store_dir / 'meta').glob(f'{PARENT_PREFIX}*.json'))
        except OSError:
            return []
        rows: list[dict] = []
        for path in paths:
            meta = self.load_meta(path.stem)
            if meta is not None and meta.get('kind') == 'parent':
                rows.append({
                    'parent_id': path.stem,
                    'goal': str(meta.get('goal') or ''),
                    'subtask_ids': [str(x) for x in meta.get('subtask_ids') or []],
                    'derived_state': str(meta.get('derived_state') or ''),
                })
        return rows

    # --- بوابة الأمان قبل التنفيذ ----------------------------------------------------
    def _step_source(self, task_id: str, step_id: str) -> str:
        return f'{SOURCE_PREFIX}{task_id}:{step_id}'

    def _requests_for_task(self, task_id: str) -> list[dict]:
        prefix = f'{SOURCE_PREFIX}{task_id}:'
        return [row for row in self._approvals.list()
                if str(row.get('source', '')).startswith(prefix)]

    def _gate_task(self, task_id: str, meta: dict, task: dict) -> dict:
        """بوابة الموافقات وسجل المآثر — تعيد قرار عدم التنفيذ إن لزم."""
        waiting: list[dict] = []
        unresolved: list[dict] = []
        journal_id = int(meta.get('journal_id') or 0)
        for step in task.get('steps', []):
            spec = meta.get('steps', {}).get(step.get('id'), {})
            if not spec.get('external') or step.get('status') in ('completed', 'cancelled'):
                continue
            key = str(spec.get('key') or '')
            row = self._ledger.outcome(key)
            if row is not None and row.get('state') == STATE_COMMITTED:
                continue  # الأثر مطبق سابقًا — الخطوة ستُخطى بلا تنفيذ
            if row is not None and row.get('state') == STATE_ATTEMPTED:
                unresolved.append({'step_id': step.get('id'), 'key': key})
                continue
            source = self._step_source(task_id, str(step.get('id')))
            existing = [r for r in self._requests_for_task(task_id)
                        if r.get('source') == source]
            latest = existing[0] if existing else None
            status = str(latest.get('status', '')) if latest else ''
            if status == 'denied':
                continue  # يُحسم أدناه كمهمة مرفوضة
            if status == 'approved':
                try:
                    self._approvals.authorize(str(latest['id']))
                except (PermissionDenied, ApprovalInboxError):
                    waiting.append({'step_id': step.get('id'), 'request_id': latest['id'],
                                    'status': 'expired'})
                    continue
                self._publish('task.permission', {
                    'task_id': task_id, 'step_id': step.get('id'),
                    'request_id': latest['id'], 'decision': 'consumed'})
                continue
            if status == 'pending':
                waiting.append({'step_id': step.get('id'),
                                'request_id': latest['id'], 'status': 'pending'})
                continue
            # لا طلب ساري: طلب موافقة جديد — كل محاولة تنفيذ تحتاج موافقة حية.
            target = str(spec.get('target') or '')
            action = f'{step.get("name", "")}' + (f' — {target}' if target else '')
            try:
                req = self._approvals.submit(
                    action=action, permission=str(spec.get('permission')),
                    target=target, data_summary=scrub_text(str(task.get('goal', '')), max_chars=300),
                    source=source)
            except ApprovalInboxError as exc:
                raise TaskOrchestratorError(f'approval request rejected: {exc}') from exc
            if journal_id:
                self._lifecycle.request_approval(journal_id)
            self._publish('task.permission', {
                'task_id': task_id, 'step_id': step.get('id'),
                'request_id': req.id, 'decision': 'requested'})
            waiting.append({'step_id': step.get('id'), 'request_id': req.id,
                            'status': 'pending'})
        denied = [r for r in self._requests_for_task(task_id) if r.get('status') == 'denied']
        return {'waiting': waiting, 'unresolved': unresolved, 'denied': denied}

    # --- المنفّذ المحكوم --------------------------------------------------------------
    def _gated_executor(self, task_id: str, meta: dict,
                        user_executor: Callable[[Any], str]) -> Callable[[Any], str]:
        journal_id = int(meta.get('journal_id') or 0)

        def executor(step) -> str:
            spec = meta.get('steps', {}).get(getattr(step, 'id', ''), {})
            if not spec.get('external'):
                result = str(user_executor(step) or '')
                if journal_id:
                    self._lifecycle.record_progress(journal_id)
                return result
            key = str(spec.get('key') or '')
            row = self._ledger.outcome(key)
            if row is not None and row.get('state') == STATE_COMMITTED:
                # الأثر طُبّق سابقًا (حتى لو فُقد checkpoint الاكتمال) — لا تنفيذ مزدوج.
                return str(row.get('result_head') or 'already-applied')
            if row is not None and row.get('state') == STATE_ATTEMPTED:
                raise ReconciliationRequired(
                    f'effect {key} has an unresolved attempt — reconciliation required')
            self._ledger.record_attempt(key, task_id=task_id, step_id=str(getattr(step, 'id', '')))
            result = str(user_executor(step) or '')
            self._ledger.record_commit(key, result_text=result)
            if journal_id:
                self._lifecycle.record_progress(journal_id)
            return result

        return executor

    def _default_verifier(self, task: dict, meta: dict) -> tuple[bool, str]:
        steps = task.get('steps', [])
        if not steps:
            return False, 'task has no steps'
        for step in steps:
            if step.get('status') != ORCH_COMPLETED:
                return False, f"step {step.get('id')} is {step.get('status')}"
            spec = meta.get('steps', {}).get(step.get('id'), {})
            if spec.get('external'):
                row = self._ledger.outcome(str(spec.get('key') or ''))
                if row is None or row.get('state') != STATE_COMMITTED:
                    return False, f"external effect {spec.get('key')} is not committed"
            elif not str(step.get('result', '')).strip():
                return False, f"step {step.get('id')} produced an empty result"
        return True, 'all steps completed with verified effects'

    def _record_outcome(self, task_id: str, meta: dict, result: dict) -> None:
        """يثبت نتيجة الإنهاء في الmeta — الأب واللوحة يقرآن هذا التوثيق."""
        fresh = self.load_meta(task_id)
        record = dict(fresh) if fresh is not None else dict(meta)
        record['last_outcome'] = {
            'state': str(result.get('state') or ''),
            'verified': bool(result.get('verified')),
            'reason': scrub_text(str(result.get('reason') or ''), max_chars=200),
        }
        self._write_meta(task_id, record)
        role = str(record.get('agent_role') or '')
        if role:
            payload: dict = {'task_id': task_id, 'agent_role': role,
                             'state': str(result.get('state') or 'unknown')}
            if result.get('state') in ('failed', 'verification_failed', 'error') \
                    and result.get('reason'):
                payload['error'] = scrub_text(str(result['reason']), max_chars=200)
            self._publish('subagent.state', payload)
        if record.get('parent_task_id'):
            self._refresh_parent(str(record['parent_task_id']))

    def _finalize(self, task_id: str, task: dict, meta: dict) -> dict:
        """التحقق من المخرجات قبل إعلان الإكمال — بلا تحقق ناجح لا يُنشر completed."""
        result = self._finalize_checked(task_id, task, meta)
        self._record_outcome(task_id, meta, result)
        return result

    def _finalize_checked(self, task_id: str, task: dict, meta: dict) -> dict:
        journal_id = int(meta.get('journal_id') or 0)
        state = str(task.get('state'))
        if state == ORCH_COMPLETED:
            verifier = self._verifier or self._default_verifier
            try:
                passed, reason = verifier(task, meta)
            except Exception as exc:
                passed, reason = False, f'verifier error: {type(exc).__name__}'
            passed = bool(passed)
            self._publish('task.verification', {
                'task_id': task_id, 'passed': passed,
                'reason': scrub_text(str(reason or ''), max_chars=200)})
            if journal_id:
                self._lifecycle.begin_verification(journal_id)
            if passed:
                if journal_id:
                    self._lifecycle.complete(journal_id, verified=True)
                self._publish('task.completed', {'task_id': task_id, 'verified': True})
                return {'task_id': task_id, 'ran': True, 'state': 'completed',
                        'verified': True, 'reason': scrub_text(str(reason or ''), max_chars=200)}
            if journal_id:
                self._lifecycle.fail(journal_id, 'VerificationFailed')
            self._publish('task.failed', {
                'task_id': task_id,
                'error': scrub_text(f'VerificationFailed: {reason}', max_chars=300)})
            return {'task_id': task_id, 'ran': True, 'state': 'verification_failed',
                    'verified': False, 'reason': scrub_text(str(reason or ''), max_chars=200)}
        if state == ORCH_FAILED:
            failed_steps = [s for s in task.get('steps', []) if s.get('status') == ORCH_FAILED]
            error = str(failed_steps[0].get('error', ''))[:200] if failed_steps else 'step failed'
            if journal_id:
                self._lifecycle.fail(journal_id, 'StepFailed')
            self._publish('task.failed', {'task_id': task_id, 'error': scrub_text(error, max_chars=300)})
            return {'task_id': task_id, 'ran': True, 'state': 'failed', 'verified': False,
                    'reason': scrub_text(error, max_chars=200)}
        if state == ORCH_CANCELLED:
            if journal_id:
                self._lifecycle.cancel_if_active(journal_id)
            self._publish('task.cancelled', {'task_id': task_id, 'reason': 'cancelled during run'})
            return {'task_id': task_id, 'ran': True, 'state': 'cancelled', 'verified': False,
                    'reason': 'cancelled'}
        if journal_id:
            self._lifecycle.record_progress(journal_id)
        return {'task_id': task_id, 'ran': True, 'state': state, 'verified': False,
                'reason': f'task left in state {state}'}

    # --- الدفع والتشغيل -------------------------------------------------------------
    def _park(self, task_id: str, meta: dict) -> None:
        """يعيد إدراج مهمة موقوفة (بانتظار موافقة/مصالحة) في الطابور لتُزار
        في الدورة التالية — التوقف لا يعني السقوط من جدول المتابعة."""
        if self._queue is None:
            return
        try:
            if not self._queue.contains(task_id):
                self._queue.enqueue(task_id, int(meta.get('priority') or DEFAULT_PRIORITY))
        except Exception:
            pass  # طابور ممتلئ: المهمة تبقى على القرص وrecover() يعيد ربطها

    def execute_task(self, task_id: str, executor: Callable[[Any], str] | None = None) -> dict:
        """ينفّذ مهمة واحدة بالمعرف مباشرة (بعد اجتياز البوابة) — نفس مسار الطابور."""
        tid = str(task_id or '').strip()
        meta = self.load_meta(tid)
        if meta is None:
            raise TaskOrchestratorError(f'unknown orchestrated task: {tid!r}')
        task = self._runner.get(tid)
        if task is None:
            raise TaskOrchestratorError(f'task {tid!r} is not loaded in the durable runner')
        gate = self._gate_task(tid, meta, task)
        if gate['denied']:
            reason = 'approval denied by user'
            self._runner.cancel(tid, reason=reason)
            journal_id = int(meta.get('journal_id') or 0)
            if journal_id:
                self._lifecycle.block(journal_id)
            self._publish('task.cancelled', {'task_id': tid, 'reason': 'ApprovalDenied'})
            return {'task_id': tid, 'ran': False, 'state': 'denied', 'verified': False,
                    'reason': reason}
        if gate['unresolved']:
            for unresolved in gate['unresolved']:
                self._publish('task.needs_reconciliation', {
                    'task_id': tid, 'step_id': str(unresolved['step_id']),
                    'key': str(unresolved['key'])})
            self._park(tid, meta)
            return {'task_id': tid, 'ran': False, 'state': STATE_NEEDS_RECONCILIATION,
                    'verified': False,
                    'reason': 'unresolved external effects require explicit reconciliation'}
        if gate['waiting']:
            self._publish('task.needs_approval', {
                'task_id': tid,
                'action': scrub_text('; '.join(
                    str(w.get('request_id', '')) for w in gate['waiting']), max_chars=300)})
            self._park(tid, meta)
            return {'task_id': tid, 'ran': False, 'state': STATE_WAITING_APPROVAL,
                    'verified': False, 'reason': 'external steps await explicit approval'}
        with self._exec_lock:
            journal_id = int(meta.get('journal_id') or 0)
            if journal_id:
                self._lifecycle.answer_approval(journal_id, True)
            role = str(meta.get('agent_role') or '')
            role_executor = self._agent_executors.get(role) if role else None
            user_executor = executor if executor is not None else (
                role_executor or self._default_executor)
            if user_executor is None:
                raise TaskOrchestratorError(
                    'no executor is bound — pass an executor or call bind_executor() first')
            if role:
                self._publish('subagent.state', {
                    'task_id': tid, 'state': 'running', 'agent_role': role})
            try:
                # قرار المصالحة الصريح (resolve_effect) وحده يفوّض إعادة خطوات
                # كانت running وقت الانهيار — بلا قرار تبقى fail-closed محجوبة.
                ran = self._runner.run_task(
                    tid, self._gated_executor(tid, meta, user_executor),
                    allow_rerun_running=bool(meta.get('reconciliation_decided')))
                # run_task يعيد كائن DurableTask — نوحّده إلى قاموس الحالة.
                task = ran.to_dict() if hasattr(ran, 'to_dict') else ran
            except DurableRunnerError as exc:
                if journal_id:
                    self._lifecycle.fail(journal_id, 'DurableRunnerError')
                self._publish('task.failed', {
                    'task_id': tid, 'error': scrub_text(str(exc), max_chars=300)})
                return {'task_id': tid, 'ran': False, 'state': 'failed', 'verified': False,
                        'reason': scrub_text(str(exc), max_chars=200)}
            except TaskExecutionInterrupted:
                # DurableRunner has already persisted the active step as requiring
                # reconciliation. A user-cancelled task must stay cancelled and
                # must not be silently re-enqueued after a restart.
                interrupted = self._runner.get(tid) or {}
                user_cancelled = bool(
                    meta.get('cancel_requested') or interrupted.get('cancel_requested')
                )
                for step_id in list(interrupted.get('reconciliation_required') or []):
                    spec = meta.get('steps', {}).get(str(step_id), {})
                    if spec.get('external'):
                        self._publish('task.needs_reconciliation', {
                            'task_id': tid,
                            'step_id': str(step_id),
                            'key': str(spec.get('key') or ''),
                        })
                if user_cancelled:
                    outcome = {
                        'task_id': tid, 'ran': False,
                        'state': 'cancelled_needs_reconciliation',
                        'verified': False,
                        'reason': 'task was cancelled; uncertain external effect requires reconciliation',
                    }
                    self._record_outcome(tid, meta, outcome)
                    self._publish('task.cancelled', {
                        'task_id': tid,
                        'reason': str(meta.get('cancel_reason') or 'cancelled by user')[:120],
                    })
                    return outcome
                self._park(tid, meta)
                return {
                    'task_id': tid, 'ran': False,
                    'state': STATE_NEEDS_RECONCILIATION,
                    'verified': False,
                    'reason': 'host shutdown interrupted an external effect; reconciliation is required',
                }
        return self._finalize(tid, task, meta)

    def run_pending(self, limit: int = 1) -> list[dict]:
        """يدفع حتى limit مهمة من الطابور عبر المسار الكامل — يعيد نتيجة كل مهمة."""
        if self._queue is None:
            raise TaskOrchestratorError('no priority queue is attached to this orchestrator')
        try:
            count = max(1, min(int(limit), 50))
        except (TypeError, ValueError):
            raise TaskOrchestratorError('limit must be an integer') from None
        results: list[dict] = []
        visited: set[str] = set()
        for _ in range(count):
            item = self._queue.dequeue()
            if item is None:
                break
            request_id = str(item[0])
            if request_id in visited:
                # أُعيد إدراجها موقوفة أثناء نفس الاستدعاء — لا تُسقط من الطابور:
                # تُعاد الآن لتُزار في دورة لاحقة (سحبها أعلاه أخرجها فعليًا).
                self._park(request_id, self.load_meta(request_id) or {})
                continue
            visited.add(request_id)
            try:
                results.append(self.execute_task(request_id))
            except TaskOrchestratorError as exc:
                results.append({'task_id': request_id, 'ran': False, 'state': 'error',
                                'verified': False, 'reason': scrub_text(str(exc), max_chars=200)})
        return results

    def _missing_executor(self, step) -> str:
        raise TaskOrchestratorError(
            f'no executor is bound for this task — step {getattr(step, "id", "?")!r} '
            'requires an explicit executor')

    # --- الإلغاء التعاوني -------------------------------------------------------------
    def cancel(self, task_id: str, reason: str = '') -> dict:
        """إلغاء تعاوني متدرج: الطابور ← المشغّل الدائم ← سجل الحياة.

        لمهمة أب: يُمدد الإلغاء لكل فرعية غير منتهية (كل واحدة عبر نفس
        المسار المتدرج)، ثم يُحسم سجل الأب — الفرقية المنتهية لا تُمس.
        """
        tid = str(task_id or '').strip()
        safe_reason = scrub_text(str(reason or ''), max_chars=120)
        parent_meta = self.load_meta(tid)
        if parent_meta is not None and parent_meta.get('kind') == 'parent':
            subtasks = [str(x) for x in parent_meta.get('subtask_ids') or []]
            subtask_results = []
            for cid in subtasks:
                try:
                    subtask_results.append(self.cancel(cid, reason=safe_reason))
                except TaskOrchestratorError as exc:
                    subtask_results.append({'task_id': cid, 'error': scrub_text(
                        str(exc), max_chars=160)})
            journal_id = int(parent_meta.get('journal_id') or 0)
            lifecycle_cancelled = False
            if journal_id:
                try:
                    lifecycle_cancelled = bool(self._lifecycle.cancel_if_active(journal_id))
                except Exception:
                    lifecycle_cancelled = False
            parent_meta['derived_state'] = 'cancelled'
            self._write_meta(tid, parent_meta)
            self._publish('task.cancelled', {
                'task_id': tid, 'reason': safe_reason or 'parent cancelled'})
            return {'task_id': tid, 'parent_cancelled': True,
                    'subtasks': subtask_results,
                    'lifecycle_cancelled': lifecycle_cancelled}
        queued = False
        if self._queue is not None:
            try:
                queued = bool(self._queue.cancel(tid))
            except Exception:
                queued = False
        runner_cancelled = False
        try:
            runner_cancelled = bool(self._runner.cancel(tid, reason=safe_reason))
        except Exception:
            runner_cancelled = False
        runner_snapshot = self._runner.get(tid) or {}
        running_in_flight = (
            str(runner_snapshot.get('state') or '') == ORCH_RUNNING
            and bool(runner_snapshot.get('cancel_requested'))
        )
        meta = self.load_meta(tid)
        journal_id = int(meta.get('journal_id') or 0) if meta else 0
        lifecycle_cancelled = False
        if journal_id:
            try:
                lifecycle_cancelled = bool(self._lifecycle.cancel_if_active(journal_id))
            except Exception:
                lifecycle_cancelled = False
        if runner_cancelled or queued:
            fresh_meta = self.load_meta(tid)
            if fresh_meta is not None:
                fresh_meta['cancel_requested'] = True
                fresh_meta['cancel_reason'] = safe_reason or 'cancelled by user'
                self._write_meta(tid, fresh_meta)
                meta = fresh_meta
            if not running_in_flight:
                self._publish('task.cancelled', {
                    'task_id': tid, 'reason': safe_reason or 'cancelled by user'})
        return {'task_id': tid, 'queue_cancelled': queued,
                'runner_cancelled': runner_cancelled,
                'lifecycle_cancelled': lifecycle_cancelled}

    # --- المصالحة -------------------------------------------------------------------
    def resolve_effect(self, key: str, applied: bool, *, result_text: str = '',
                       note: str = '') -> dict:
        """مصالحة أثر غير محسوم — قرار صريح باتجاهين، لا إعادة تنفيذ صامتة."""
        row = (self._ledger.resolve_applied(key, result_text=result_text, note=note)
               if applied else self._ledger.resolve_unapplied(key, note=note))
        self._publish('task.effect_resolved', {
            'key': str(key)[:200], 'decision': 'applied' if applied else 'not_applied'})
        # القرار الموثق في سجل المآثر يفوّض الجدولة التالية: الخطوات التي كانت
        # running وقت الانهيار تُعاد مرة واحدة مضبوطة (reruns في السجل يحدّ العدد)،
        # والبوابة تبقى تمنع أي أثر ATTEMPTED غير محسوم قبل هذا القرار.
        task_id = str(row.get('task_id') or '')
        if task_id:
            meta = self.load_meta(task_id)
            if meta is not None:
                meta['reconciliation_decided'] = True
                self._write_meta(task_id, meta)
        # مسح علامة المصالحة في الذاكرة للعرض الفوري — القرص يبقى مصدر الحقيقة
        # (قراءة المهمة تعيد اشتقاق العلامة من الخطوات running حتى يُعاد تشغيلها).
        cleared = False
        step_id = str(row.get('step_id') or '')
        if task_id and step_id:
            try:
                cleared = bool(self._runner.clear_reconciliation(task_id, step_id))
            except DurableRunnerError:
                cleared = False  # الخطوة تبقى محجوبة على القرص — العرض التالي يفشل صريحًا
        return {**dict(row), 'reconciliation_cleared': cleared}

    # --- الاستعادة بعد إعادة التشغيل ----------------------------------------------------
    def recover(self) -> dict:
        """يعيد بناء الحالة بعد إعادة تشغيل التطبيق — بلا تنفيذ خطوات.

        - يستأنف المهام الدائمة غير المنتهية من القرص (الخطوات المكتملة تبقى).
        - يعيد ربط المهام المعلقة بطابور الأولويات.
        - يبلّغ الأثر غير المحسوم في سجل المآثر (مرشح مصالحة صريح).
        """
        summary: dict = {
            'resumed': [], 'reenqueued': [], 'enqueue_failed': [],
            'finalized': [], 'finalization_failed': [],
            'cancelled_pending_reconciliation': [],
            'unresolved_effects': [], 'skipped': 0, 'unreadable': 0,
        }
        store = self._runner._store_dir
        try:
            with path_lock(store):
                if has_reparse_component(store):
                    raise TaskOrchestratorError('durable recovery dir contains a redirected path')
                if not store.is_dir():
                    return summary
                paths = sorted(store.glob('*.json'))
        except (OSError, TaskOrchestratorError):
            summary['unreadable'] = 1
            return summary
        for path in paths:
            task_id = path.stem
            try:
                saved = self._runner._read_task_from_disk(task_id)
                state = saved.state
            except Exception:
                summary['unreadable'] += 1
                continue
            meta = self.load_meta(task_id) or {}

            if state == ORCH_CANCELLED:
                summary['skipped'] += 1
                continue

            durable_snapshot = saved.to_dict()
            user_cancelled = bool(
                meta.get('cancel_requested') or durable_snapshot.get('cancel_requested')
            )
            if user_cancelled:
                loaded = self._runner.get(task_id)
                if loaded is None:
                    try:
                        loaded_task = self._runner.resume_task(task_id)
                        durable_snapshot = loaded_task.to_dict()
                    except DurableRunnerError:
                        summary['unreadable'] += 1
                        continue
                else:
                    durable_snapshot = loaded

                previous_journal = int(meta.get('journal_id') or 0)
                if not meta.get('cancel_requested'):
                    meta['cancel_requested'] = True
                    meta.setdefault('cancel_reason', 'cancelled before restart')
                    if meta:
                        self._write_meta(task_id, meta)
                if previous_journal:
                    try:
                        self._lifecycle.cancel_if_active(previous_journal)
                    except Exception:
                        pass
                unresolved_steps = list(durable_snapshot.get('reconciliation_required') or [])
                for step_id in unresolved_steps:
                    spec = meta.get('steps', {}).get(str(step_id), {})
                    if spec.get('external'):
                        self._publish('task.needs_reconciliation', {
                            'task_id': task_id,
                            'step_id': str(step_id),
                            'key': str(spec.get('key') or ''),
                        })
                self._publish('task.cancelled', {
                    'task_id': task_id,
                    'reason': str(meta.get('cancel_reason') or 'cancelled by user')[:120],
                })
                summary['cancelled_pending_reconciliation'].append({
                    'task_id': task_id,
                    'reconciliation_required': unresolved_steps[:10],
                })
                summary['skipped'] += 1
                continue

            if state == ORCH_COMPLETED:
                # DurableRunner persists the final step before the orchestrator
                # publishes task.verification/task.completed. A crash in that
                # narrow window must resume verification only — never re-run the
                # external executor or mark the task complete from its checkpoint.
                last_outcome = meta.get('last_outcome')
                outcome_state = (
                    str(last_outcome.get('state') or '')
                    if type(last_outcome) is dict else ''
                )
                if outcome_state in {
                    'completed', 'verification_failed', 'failed', 'cancelled', 'error',
                }:
                    summary['skipped'] += 1
                    continue
                if not meta:
                    summary['skipped'] += 1
                    continue
                previous_journal = int(meta.get('journal_id') or 0)
                try:
                    new_journal = int(
                        self._lifecycle.begin(str(meta.get('mode') or 'other'))
                    )
                    if new_journal <= 0:
                        raise TaskOrchestratorError(
                            'lifecycle journal refused recovered verification'
                        )
                    meta['journal_id'] = new_journal
                    meta['previous_journal_id'] = previous_journal
                    self._write_meta(task_id, meta)
                    self._publish('task.created', {
                        'task_id': task_id,
                        'goal': scrub_text(str(meta.get('goal') or ''), max_chars=200),
                        'priority': int(meta.get('priority') or DEFAULT_PRIORITY),
                        'journal_id': new_journal,
                        'steps': len(saved.steps),
                        'recovered': True,
                    })
                    # Hydrate the completed checkpoint into the live runner before
                    # publishing task.completed. The UI reads the final step result
                    # through runner.status(); finalizing only the disk snapshot
                    # would emit completion while leaving no live result to relay.
                    live_snapshot = self._runner.get(task_id)
                    if live_snapshot is None:
                        live_task = self._runner.resume_task(task_id)
                        live_snapshot = live_task.to_dict()
                    self._publish('task.recovered', {
                        'task_id': task_id, 'state': state,
                        'dead_letter': bool(saved.dead_letter),
                    })
                    finalized = self._finalize(task_id, live_snapshot, meta)
                    summary['finalized'].append({
                        'task_id': task_id,
                        'state': str(finalized.get('state') or ''),
                        'verified': bool(finalized.get('verified')),
                    })
                except Exception as exc:
                    summary['finalization_failed'].append({
                        'task_id': task_id,
                        'error': scrub_text(repr(exc), max_chars=200),
                    })
                continue

            try:
                task = self._runner.resume_task(task_id)
            except DurableRunnerError:
                summary['unreadable'] += 1
                continue
            # سجل حياة المهمة القديم صار 'interrupted' بعد الانهيار (نهاية أمينة
            # لتلك المحاولة) — يُفتح سجل حياة جديد نشط مرتبط بنفس المهمة الدائمة،
            # فتظهر الاستعادة في الواجهة كمهمة حية تُكمل حتى الإتمام بلا اختلاق.
            previous_journal = int(meta.get('journal_id') or 0)
            if meta:
                try:
                    new_journal = int(self._lifecycle.begin(str(meta.get('mode') or 'other')))
                    meta['journal_id'] = new_journal
                    meta['previous_journal_id'] = previous_journal
                    self._write_meta(task.id, meta)
                    self._publish('task.created', {
                        'task_id': task.id,
                        'goal': scrub_text(str(meta.get('goal') or ''), max_chars=200),
                        'priority': int(meta.get('priority') or DEFAULT_PRIORITY),
                        'journal_id': new_journal, 'steps': len(task.steps),
                        'recovered': True,
                    })
                except Exception:
                    meta['journal_id'] = previous_journal
            summary['resumed'].append({
                'task_id': task.id, 'state': task.state,
                'journal_id': int(meta.get('journal_id') or 0),
                'previous_journal_id': previous_journal,
                'reconciliation_required': list(task.reconciliation_required)[:10],
                'dead_letter': bool(task.dead_letter)})
            self._publish('task.recovered', {
                'task_id': task.id, 'state': task.state,
                'dead_letter': bool(task.dead_letter)})
            # ORCH_RUNNING هنا حالة ما بعد الانهيار (الcheckpoint الأخير كان
            # 'running') — تعود للطابور والبوابة تقرر: مصالحة أو موافقة أو تنفيذ.
            if self._queue is not None and task.state in (ORCH_PENDING, ORCH_RUNNING) \
                    and not task.dead_letter:
                try:
                    if not self._queue.contains(task.id):
                        self._queue.enqueue(task.id, int(meta.get('priority') or DEFAULT_PRIORITY))
                        summary['reenqueued'].append(task.id)
                except Exception as exc:
                    summary['enqueue_failed'].append(
                        {'task_id': task.id, 'reason': scrub_text(repr(exc), max_chars=120)})
        summary['unresolved_effects'] = [
            {'key': row.get('key', ''), 'task_id': row.get('task_id', ''),
             'step_id': row.get('step_id', '')} for row in self._ledger.unresolved()]
        # أبوات المهام الفرعية: حالتها مشتقة من الفرقية (على القرص) — الاستعادة
        # تعيد الاشتقاق وتحسم أي أب بلغ نهايته أثناء توقف التطبيق، بلا تنفيذ.
        parents: list[dict] = []
        try:
            parent_paths = sorted(
                (self._store_dir / 'meta').glob(f'{PARENT_PREFIX}*.json'))
        except OSError:
            parent_paths = []
        for path in parent_paths:
            try:
                parents.append({'parent_id': path.stem,
                                'state': self._refresh_parent(path.stem)})
            except Exception as exc:
                parents.append({'parent_id': path.stem,
                                'error': scrub_text(repr(exc), max_chars=120)})
        summary['parents'] = parents
        return summary

    # --- الحالة الموحدة ----------------------------------------------------------------
    def status(self, task_id: str) -> dict:
        """حالة موحدة: المهمة الدائمة + سجل الحياة + الطابور + سجل المآثر."""
        tid = str(task_id or '').strip()
        meta = self.load_meta(tid) or {}
        journal_id = int(meta.get('journal_id') or 0)
        queue_state: dict = {}
        if self._queue is not None:
            queue_state = {'queued': bool(self._queue.contains(tid)),
                           'cancel_flagged': bool(self._queue.is_cancelled(tid))}
        ledger_rows = []
        for sid, spec in (meta.get('steps') or {}).items():
            if spec.get('external'):
                row = self._ledger.outcome(str(spec.get('key') or ''))
                if row is not None:
                    ledger_rows.append({'step_id': sid, **row})
        return {
            'task_id': tid,
            'durable': self._runner.get(tid),
            'meta': meta,
            'journal_id': journal_id,
            'journal_events': (self._lifecycle.events(journal_id, limit=50)
                               if journal_id else []),
            'queue': queue_state,
            'effects': ledger_rows,
            'approval_requests': self._requests_for_task(tid),
        }

    def overview(self) -> dict:
        with self._lock:
            queue_stats = self._queue.stats() if self._queue is not None else {}
            unresolved = len(self._ledger.unresolved())
            return {'queue': queue_stats, 'unresolved_effects': unresolved,
                    'tasks': self._runner.list_tasks()}

    # --- أدوات -------------------------------------------------------------------
    def _publish(self, name: str, payload: dict) -> None:
        try:
            self._bus.publish(name, payload, source=EVENT_SOURCE)
        except Exception:
            pass  # تعطل الناقل لا يفسد حالة المهمة المحفوظة

    def bind_executor(self, executor: Callable[[Any], str]) -> None:
        """يربط منفّذًا افتراضيًا للمهام التي تُدفع من الطابور بلا منفّذ صريح."""
        if not callable(executor):
            raise TaskOrchestratorError('executor must be callable')
        self._default_executor = executor


__all__ = [
    'AgentTaskOrchestrator',
    'TaskOrchestratorError',
    'ReconciliationRequired',
    'TaskExecutionInterrupted',
    'DEFAULT_PRIORITY',
    'STATE_WAITING_APPROVAL',
    'STATE_NEEDS_RECONCILIATION',
]
