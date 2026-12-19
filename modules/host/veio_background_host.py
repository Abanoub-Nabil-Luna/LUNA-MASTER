# -*- coding: utf-8 -*-
"""مضيف الخلفية — VEIO Background Host: دورة استباقية مستقلة عن واجهة Qt.

الفجوة (تقرير Proactive Core §P0-1): المحرك الحالي يعيش داخل خيط واجهة Qt؛
إغلاق النافذة يوقف كل شيء. هذا المضيف خدمة خفيفة بلا PySide إطلاقًا:
- يجمع EventIntake + ProactiveJudge + ApprovalInbox + DurableRunner على ناقل
  أحداث واحد، ويتحقق دوريًا من المصادر المحقونة.
- `run_forever()` نقطة تشغيل لخدمة Windows/NSSM مستقبلًا؛ و`start()/stop()`
  للاستخدام داخل التطبيق (خيط daemon).
- مصادر الأحداث تُحقن (`poll_callbacks`) — بلا شبكة افتراضيًا: كل مصدر
  يُسجَّل معه صلاحياته وتقدير دورته، والمضيف لا يعرف بروتوكولات المزودين.
- كل قرار استباقي يمر بالسياسة (ساعات هدوء/ميزانية) — والموافقات عبر
  صندوق الموافقات المرتبط بالبوابة المركزية.
"""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Any, Callable

from modules.foundation.events import EventBus
from modules.foundation.permissions import PermissionManager

from modules.core.veio_approval_inbox import ApprovalInbox
from modules.core.veio_durable_runner import DurableRunner
from modules.foundation.secrets import scrub_text
from modules.foundation.path_safety import has_reparse_component, path_lock
from modules.core.veio_proactive_v2 import ProactiveJudge, build_daily_brief
from modules.integration.veio_event_intake import EventIntake

DEFAULT_POLL_SECONDS = 30.0
MAX_POLL_SECONDS = 3600.0


class BackgroundHostError(RuntimeError):
    pass


class BackgroundHost:
    """خدمة خلفية خفيفة — بلا Qt، بلا شبكة افتراضيًا، قرارها موثق بالكامل."""

    def __init__(self, *, store_dir, poll_seconds: float = DEFAULT_POLL_SECONDS,
                 bus: EventBus | None = None,
                 permissions: PermissionManager | None = None,
                 logger: Callable[[str, dict], None] | None = None):
        poll = float(poll_seconds)
        if not 1.0 <= poll <= MAX_POLL_SECONDS:
            raise BackgroundHostError('poll_seconds must be within [1, 3600]')
        store_dir = Path(store_dir).expanduser()
        try:
            with path_lock(store_dir):
                if has_reparse_component(store_dir):
                    raise BackgroundHostError("background host store directory contains a redirected path")
                store_dir.mkdir(parents=True, exist_ok=True)
                if has_reparse_component(store_dir) or not store_dir.is_dir():
                    raise BackgroundHostError("background host store directory is not a safe directory")
        except BackgroundHostError:
            raise
        except OSError:
            raise BackgroundHostError("background host store directory could not be created safely") from None
        # الناقل محقون عند التشغيل داخل التطبيق (ناقل APP_FOUNDATION المركزي
        # الواحد) — ويُنشأ خاصًا فقط في وضع الخدمة المستقلة بلا تطبيق.
        self._bus = bus if bus is not None else EventBus()
        self._permissions = permissions or PermissionManager()
        self.intake = EventIntake(self._bus, store_path=store_dir / 'intake_seen.json')
        self.judge = ProactiveJudge()
        self.approvals = ApprovalInbox(self._bus, self._permissions)
        self.durable = DurableRunner(self._bus, store_dir / 'durable')
        self.poll_seconds = poll
        self._poll_callbacks: list[tuple[str, Callable[[], list[dict]]]] = []
        self._stop = threading.Event()
        self._wake_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._lock = threading.RLock()
        self._logger = logger
        self.briefs_issued: list[str] = []
        self.decisions_log: list[dict] = []
        self.last_poll_stats: dict = {}
        self._recovery_done = False
        # منسّق مهام الوكلاء اختياري — يُعلّق عبر attach_orchestrator() ليُدفع
        # طابوره في كل دورة (بلا تنفيذ عندما لا يوجد).
        self._orchestrator: Any = None
        self._unsubscribe = self._bus.subscribe('proactive.decision', self._record_decision)

    # --- الناقل والصلاحيات المشتركة ------------------------------------------------
    @property
    def bus(self) -> EventBus:
        """الناقل الفعلي للمضيف — نفس ناقل التطبيق المركزي عند الحقن."""
        return self._bus

    @property
    def permissions(self) -> PermissionManager:
        """مدير الصلاحيات الفعلي — مدير التطبيق المركزي عند الحقن."""
        return self._permissions

    @property
    def orchestrator(self):
        """The exact orchestrator attached to this host, if one exists."""
        with self._lock:
            return self._orchestrator

    # --- تسجيل المصادر -------------------------------------------------------------
    def register_poll_source(self, name: str, callback: Callable[[], list[dict]]) -> None:
        """يسجل مصدر أحداث: callback يرجع قائمة أحداث خام {source, kind, payload,...}.

        المضيف يستدعيه في دورته — أي شبكة/مصادقة مسؤولية الـcallback نفسه.
        """
        if not str(name or '').strip() or not callable(callback):
            raise BackgroundHostError('poll source requires name and callable')
        with self._lock:
            self._poll_callbacks.append((str(name)[:80], callback))

    def unregister_poll_source(self, name: str) -> bool:
        """يوقف مراقبة مصدر بالاسم — حق المستخدم في إيقاف أي مراقبة."""
        target = str(name or '').strip()[:80]
        with self._lock:
            before = len(self._poll_callbacks)
            self._poll_callbacks = [
                (registered, callback) for registered, callback in self._poll_callbacks
                if registered != target]
            return len(self._poll_callbacks) < before

    def poll_sources(self) -> int:
        with self._lock:
            return len(self._poll_callbacks)

    # --- منسّق مهام الوكلاء (اختياري) ------------------------------------------------
    def attach_orchestrator(self, orchestrator) -> None:
        """يعلّق منسّق مهام الوكلاء: يُدفع طابوره في كل دورة ويُستعاد مع الاسترداد.

        المنسّق يبني فوق المكونات المشتركة نفسها (ناقل/صلاحيات/مخزن دائم) —
        الإلغاء بتمرير None يوقف الدفع فقط ولا يفقد أي حالة على القرص.
        """
        if orchestrator is not None and not hasattr(orchestrator, 'run_pending'):
            raise BackgroundHostError('orchestrator must expose run_pending()')
        with self._lock:
            self._orchestrator = orchestrator

    def orchestrator_attached(self) -> bool:
        with self._lock:
            return self._orchestrator is not None

    def wake(self) -> None:
        """Wake the host immediately after a task or approval state changes."""
        self._wake_event.set()

    def stop_requested(self) -> bool:
        """Read-only stop signal for cooperative agent executors."""
        return self._stop.is_set()

    # --- دورة الحياة ---------------------------------------------------------------
    def recover_interrupted_tasks(self) -> dict:
        """استئناف ما تبقّى من المهام الدائمة بعد إعادة تشغيل الكمبيوتر.

        يقرأ مخزن `durable/` من القرص ويستأنف كل مهمة غير مكتملة/ملغاة —
        الخطوات المكتملة تبقى محفوظة، والخطوات التي كانت running تحتاج
        مصالحة صريحة من المنفّذ (بروتوكول DurableRunner نفسه). الاسترداد
        يعيد بناء الحالة فقط ولا ينفّذ خطوات (التنفيذ قرار طبقة الموافقات).
        """
        # A composed orchestrator owns recovery for the shared DurableRunner.
        # Running both recovery paths would resume the same records twice.
        with self._lock:
            orchestrator = self._orchestrator
        if orchestrator is not None:
            try:
                orchestration = orchestrator.recover()
                resumed = list(orchestration.get('resumed') or [])
                summary = {
                    'resumed': resumed,
                    'skipped': int(orchestration.get('skipped', 0) or 0),
                    'unreadable': int(orchestration.get('unreadable', 0) or 0),
                    'failed_to_resume': list(orchestration.get('failed_to_resume') or []),
                    'orchestrator': orchestration,
                }
            except Exception as exc:
                summary = {
                    'resumed': [], 'skipped': 0, 'unreadable': 0,
                    'failed_to_resume': [{'error': scrub_text(repr(exc), max_chars=200)}],
                    'orchestrator': {'error': scrub_text(repr(exc), max_chars=200)},
                }
            try:
                self._bus.publish('durable.recovered', {
                    'resumed': len(summary['resumed']),
                    'skipped': summary['skipped'],
                    'unreadable': summary['unreadable'],
                }, source='background_host')
            except Exception:
                pass
            self._log('durable_recovery', {
                'resumed': len(summary['resumed']),
                'skipped': summary['skipped'],
                'unreadable': summary['unreadable'],
                'failed_to_resume': len(summary['failed_to_resume']),
            })
            return summary
        durable_dir = self.durable._store_dir
        summary: dict = {'resumed': [], 'skipped': 0, 'unreadable': 0,
                         'failed_to_resume': []}
        try:
            with path_lock(durable_dir):
                if has_reparse_component(durable_dir):
                    raise BackgroundHostError("durable recovery directory contains a redirected path")
                if not durable_dir.is_dir():
                    return summary
                paths = sorted(durable_dir.glob("*.json"))
                if has_reparse_component(durable_dir):
                    raise BackgroundHostError("durable recovery directory changed while scanning")
        except (OSError, BackgroundHostError):
            summary["unreadable"] = 1
            self._log("durable_recovery_directory_unsafe", {"unreadable": 1})
            return summary
        for path in paths:
            task_id = path.stem
            try:
                saved = self.durable._read_task_from_disk(task_id)
                state = saved.state
            except Exception:
                summary["unreadable"] += 1
                continue
            if state in {"completed", "cancelled"}:
                summary["skipped"] += 1
                continue
            try:
                task = self.durable.resume_task(task_id)
            except Exception as exc:
                summary["failed_to_resume"].append(
                    {"task_id": task_id[:80], "error": scrub_text(repr(exc), max_chars=200)})
                continue
            summary['resumed'].append({
                'task_id': task.id,
                'state': task.state,
                'reconciliation_required': list(task.reconciliation_required)[:10],
                'dead_letter': bool(task.dead_letter),
            })
        try:
            self._bus.publish('durable.recovered', {
                'resumed': len(summary['resumed']),
                'skipped': summary['skipped'],
                'unreadable': summary['unreadable'],
            }, source='background_host')
        except Exception:
            pass
        # استرداد المنسّق المعلّق: إعادة ربط الطابور + إبلاغ الأثر غير المحسوم.
        with self._lock:
            orchestrator = self._orchestrator
        if orchestrator is not None:
            try:
                summary['orchestrator'] = orchestrator.recover()
            except Exception as exc:
                summary['orchestrator'] = {'error': scrub_text(repr(exc), max_chars=200)}
        self._log('durable_recovery', {
            'resumed': len(summary['resumed']),
            'skipped': summary['skipped'],
            'unreadable': summary['unreadable'],
            'failed_to_resume': len(summary['failed_to_resume'])})
        return summary

    def poll_once(self) -> dict:
        """دورة واحدة: استقبال أحداث المصادر ثم تقييمها — يرجع إحصاءات موثقة."""
        accepted = 0
        duplicates = 0
        decisions: dict[str, int] = {}
        with self._lock:
            callbacks = list(self._poll_callbacks)
        for name, callback in callbacks:
            try:
                raw_events = callback() or []
            except Exception as exc:
                self._log('poll_source_error', {'source': name, 'error': repr(exc)[:200]})
                continue
            if not isinstance(raw_events, list):
                continue
            for raw in raw_events:
                if not isinstance(raw, dict):
                    continue
                try:
                    event = self.intake.submit(
                        source=str(raw.get('source', name)),
                        kind=str(raw.get('kind', 'unknown')),
                        payload=raw.get('payload'),
                        external_id=str(raw.get('external_id', '') or ''),
                        occurred_at=raw.get('occurred_at'))
                except Exception as exc:
                    self._log('intake_error', {'source': name, 'error': repr(exc)[:200]})
                    continue
                if event is None:
                    duplicates += 1
                    continue
                accepted += 1
                try:
                    verdict = self.judge.evaluate(event)
                except Exception as exc:
                    self._log('judge_error', {'event_key': event['event_key'][:120],
                                              'error': repr(exc)[:200]})
                    continue
                decisions[verdict['decision']] = decisions.get(verdict['decision'], 0) + 1
                self._bus.publish('proactive.decision',
                                  {'event_key': event['event_key'],
                                   'decision': verdict['decision']},
                                  source='background_host')
        stats = {'accepted': accepted, 'duplicates': duplicates, 'decisions': decisions}
        with self._lock:
            self.last_poll_stats = stats
        self._log('poll_once', stats)
        return stats

    def issue_daily_brief(self, *, brief_id: str = '') -> dict:
        """Brief من المصادر المحقونة فقط — تذكيرات مستحقة + digest + موافقات مفتوحة."""
        due_reminders = []
        for callback_name, callback in self._poll_callbacks:
            if 'reminders' in callback_name:
                try:
                    due_reminders = callback() or []
                except Exception:
                    due_reminders = []
                break
        brief = build_daily_brief(
            due_reminders=due_reminders,
            pending_digest=self.judge.pending_digest[:12],
            open_approvals=self.approvals.list(status='pending'),
            attention=self._attention_tasks(),
            brief_id=brief_id or f"brief-{time.strftime('%Y%m%d-%H%M', time.gmtime())}")
        self.briefs_issued.append(brief['brief_id'])
        del self.briefs_issued[:-50]
        self._bus.publish('proactive.brief_ready',
                          {'brief_id': brief['brief_id']}, source='background_host')
        return brief

    def start(self) -> None:
        """يشغل دورة الخلفية في خيط daemon — آمن للاستدعاء المتكرر."""
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._stop.clear()
            self._wake_event.set()
            self._thread = threading.Thread(
                target=self.run_forever, name='veio-background-host', daemon=True)
            self._thread.start()

    def stop(self, timeout: float = 5.0) -> bool:
        """يوقف الدورة بأمان — يرجع True إن توقف الخيط فعلاً في المهلة."""
        self._stop.set()
        self._wake_event.set()
        thread = self._thread
        if thread is None or not thread.is_alive():
            return True
        thread.join(timeout=max(0.1, float(timeout)))
        return not thread.is_alive()

    def run_forever(self) -> None:
        """نقطة تشغيل الخدمة الدائمة (Windows service / وحدة تحكم)."""
        if not self._recovery_done:
            self._recovery_done = True
            try:
                self.recover_interrupted_tasks()
            except Exception as exc:
                self._log('durable_recovery_error', {'error': repr(exc)[:200]})
        while not self._stop.is_set():
            # Clear before doing work: a concurrent wake during this cycle must
            # remain set and bypass the normal source-poll interval.
            self._wake_event.clear()
            started = time.monotonic()
            try:
                self.poll_once()
            except Exception as exc:
                self._log('poll_cycle_error', {'error': repr(exc)[:200]})
            if self._stop.is_set():
                break
            with self._lock:
                orchestrator = self._orchestrator
            if orchestrator is not None:
                try:
                    orchestrator.run_pending(limit=1)
                except Exception as exc:
                    self._log('orchestrator_cycle_error', {'error': repr(exc)[:200]})
            elapsed = time.monotonic() - started
            wait = max(0.5, self.poll_seconds - elapsed)
            self._wake_event.wait(wait)
            if self._stop.is_set():
                break

    def _attention_tasks(self) -> list[dict]:
        """مهام دائمة فشلت نهائيًا أو في dead-letter — أسطر Brief الحقيقية."""
        rows = []
        for task in self.durable.list_tasks():
            if task.get('state') == 'failed' or task.get('dead_letter'):
                rows.append({
                    'id': str(task.get('id', ''))[:80],
                    'kind': 'dead_letter' if task.get('dead_letter') else 'failed',
                })
        return rows[:12]

    def _record_decision(self, event) -> None:
        with self._lock:
            self.decisions_log.append({
                'event_key': str(event.payload.get('event_key', ''))[:200],
                'decision': str(event.payload.get('decision', ''))[:20],
                'at': event.timestamp,
            })
            del self.decisions_log[:-300]

    def _log(self, name: str, data: dict) -> None:
        if self._logger is not None:
            try:
                self._logger(name, data)
            except Exception:
                pass


def main() -> int:
    """تشغيل مباشر: `python -m modules.host.veio_background_host` — خدمة بلا واجهة."""
    from pathlib import Path

    store_dir = Path('lok_data') / 'background_host'
    host = BackgroundHost(
        store_dir=store_dir,
        logger=lambda name, data: print(f'[veio-host] {name} {data}', flush=True))
    host.register_poll_source('reminders', list)
    print('VEIO Background Host: بدأ التشغيل (Ctrl+C للإيقاف)', flush=True)
    try:
        host.run_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stopped = host.stop(timeout=3.0)
        print(f'[veio-host] stopped={stopped}', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
