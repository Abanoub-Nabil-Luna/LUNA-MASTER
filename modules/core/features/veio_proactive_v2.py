# -*- coding: utf-8 -*-
"""الطبقة الاستباقية v2 — قرار وسياسة فوق ProactiveEngine (لا استبدال له).

الفجوة التي تسدّها هذه الوحدة (تقرير Proactive Core):
- ProactiveEngine الحالي تذكيرات زمنية فقط؛ لا يوجد تقييم لأحداث واقعية.
- لا توجد ساعات هدوء ولا حدود إشعارات ولا مستويات استقلالية لكل فئة.
- لا يوجد Brief يومي مجمع من الأحداث والتذكيرات معًا.

المبدأ الحاسم: الاستباقية ليست إرسال رسائل كثيرة — هي معرفة متى لا تقاطعك.
القاضي لا ينفذ شيئًا بنفسه: يرجع قرارًا {'ignore','digest','notify','suggest','task'}
والتنفيذ يمر حصريًا عبر صندوق الموافقات والصلاحيات المركزية.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

DECISIONS = ('ignore', 'digest', 'notify', 'suggest', 'task')

# مستويات الاستقلالية لكل فئة مصدر — لا فعل خارجي بلا موافقة في كل الحالات.
AUTONOMY_LEVELS = ('notify_only', 'suggest', 'act_with_approval')


class PolicyError(ValueError):
    pass


def _now_local() -> datetime:
    return datetime.now().astimezone()


@dataclass
class QuietHours:
    """ساعات الهدوء — لا مقاطعة إشعارات فورية إلا للطوارئ المعلَم هكذا."""
    start_hour: int = 23
    end_hour: int = 7
    enabled: bool = True

    def is_quiet(self, now: datetime | None = None) -> bool:
        if not self.enabled:
            return False
        hour = (now or _now_local()).hour
        if self.start_hour == self.end_hour:
            return False
        if self.start_hour < self.end_hour:
            return self.start_hour <= hour < self.end_hour
        return hour >= self.start_hour or hour < self.end_hour


@dataclass
class NotificationBudget:
    """حد إشعارات في نافذة زمنية متزحلقة — حماية من إغراق المستخدم."""
    max_per_hour: int = 20

    def __post_init__(self):
        if not 1 <= int(self.max_per_hour) <= 500:
            raise PolicyError('max_per_hour must be within [1, 500]')
        self._timestamps: list[float] = []
        self._lock = threading.Lock()

    def allow(self, now: datetime | None = None) -> bool:
        moment = (now or datetime.now(timezone.utc)).timestamp()
        with self._lock:
            self._timestamps = [t for t in self._timestamps if moment - t < 3600.0]
            if len(self._timestamps) >= int(self.max_per_hour):
                return False
            self._timestamps.append(moment)
            return True

    def used_last_hour(self, now: datetime | None = None) -> int:
        moment = (now or datetime.now(timezone.utc)).timestamp()
        with self._lock:
            self._timestamps = [t for t in self._timestamps if moment - t < 3600.0]
            return len(self._timestamps)


@dataclass
class ProactivePolicy:
    """سياسة الاستباقية المركزية — تُضبط من الإعدادات لا من الكود."""
    quiet_hours: QuietHours = field(default_factory=QuietHours)
    budget: NotificationBudget = field(default_factory=NotificationBudget)
    allowed_sources: frozenset = frozenset()      # فارغ = كل المصادر مسموحة
    autonomy: dict = field(default_factory=lambda: {'*': 'suggest'})
    max_pending_digest: int = 50

    def autonomy_for(self, source: str) -> str:
        level = self.autonomy.get(str(source or '').strip().lower())
        if level is None:
            level = self.autonomy.get('*', 'suggest')
        if level not in AUTONOMY_LEVELS:
            level = 'suggest'
        return level

    def source_allowed(self, source: str) -> bool:
        if not self.allowed_sources:
            return True
        return str(source or '').strip().lower() in self.allowed_sources


class ProactiveJudge:
    """يقيّم حدثًا مطبَّعًا ويرجع قرارًا مسبَّبًا — بلا تنفيذ وبلا شبكة وبلا موديل.

    التقييم حتمي وقابل للاختبار: أهمية (كلمات مفتاحية) + استعجال (عمر الحدث)
    + سياسة المصدر وساعات الهدوء والميزانية.
    """

    HIGH_IMPORTANCE_WORDS = ('urgent', 'عاجل', 'هام', 'مهم', 'deadline', 'موعد نهائي',
                             'approvals', 'موافقة', 'invoice', 'فاتورة', 'error', 'فشل',
                             'failed', 'security', 'أمن', 'meeting', 'اجتماع')
    MEDIUM_IMPORTANCE_WORDS = ('reply', 'رد', 'mention', 'إشارة', 'review', 'مراجعة',
                               'comment', 'تعليق', 'reminder', 'تذكير')

    def __init__(self, policy: ProactivePolicy | None = None):
        self.policy = policy or ProactivePolicy()
        self.pending_digest: list[dict] = []
        self._digest_lock = threading.Lock()

    def _importance(self, event: dict) -> str:
        text = f"{event.get('kind', '')} {event.get('payload_text', '')}".casefold()
        if any(w.casefold() in text for w in self.HIGH_IMPORTANCE_WORDS):
            return 'high'
        if any(w.casefold() in text for w in self.MEDIUM_IMPORTANCE_WORDS):
            return 'medium'
        return 'low'

    def evaluate(self, event: dict, *, now: datetime | None = None,
                 force_notify: bool = False) -> dict:
        """يرجع {'decision', 'reasons', 'event_key', 'importance'} — قرار مُسبَّب فقط."""
        if not isinstance(event, dict) or not event.get('event_key'):
            raise PolicyError('evaluate expects a normalized event dict')
        now = now or _now_local()
        reasons: list[str] = []
        source = str(event.get('source', ''))
        if not self.policy.source_allowed(source):
            reasons.append(f"source '{source}' not allowed by policy")
            return {'decision': 'ignore', 'reasons': reasons,
                    'event_key': event['event_key'], 'importance': 'low'}

        importance = self._importance(event)
        reasons.append(f'importance={importance}')
        autonomy = self.policy.autonomy_for(source)
        reasons.append(f'autonomy={autonomy}')

        decision = 'digest'
        if importance == 'high':
            decision = 'notify'
        elif importance == 'medium':
            decision = 'suggest' if autonomy in ('suggest', 'act_with_approval') else 'digest'

        if decision == 'notify' and self.policy.quiet_hours.is_quiet(now) and not force_notify:
            decision = 'digest'
            reasons.append('quiet hours: notification deferred to digest')
        if decision == 'notify' and not self.policy.budget.allow(now if now.tzinfo else now.replace(tzinfo=timezone.utc)):
            decision = 'digest'
            reasons.append('notification budget exhausted')

        if decision == 'digest':
            self.pending_digest.append({'event_key': event['event_key'],
                                        'source': source, 'kind': event.get('kind', ''),
                                        'importance': importance,
                                        'queued_at': event.get('received_at', '')})
            del self.pending_digest[:-self.policy.max_pending_digest]

        return {'decision': decision, 'reasons': reasons,
                'event_key': event['event_key'], 'importance': importance}

    def take_digest(self) -> list[dict]:
        """يسحب ويفرغ قائمة الـDigest المعلقة — إرسالها مسؤولية الطبقة الأعلى."""
        with self._digest_lock:
            items, self.pending_digest = self.pending_digest, []
        return items


def build_daily_brief(*, due_reminders: list | None = None,
                      pending_digest: list | None = None,
                      open_approvals: list | None = None,
                      attention: list | None = None,
                      brief_id: str = 'brief',
                      now: datetime | None = None) -> dict:
    """Brief بداية اليوم — يجمع المصدات المحقونة فقط، بلا موديل وبلا اختراع بيانات.

    يبني فوق loky_briefing.build_briefing (نفس مبدأ الصدق: الغائب «غير متاح»).
    `attention`: مهام دائمة متعثرة (فشل نهائي أو dead-letter) — أسطر حقيقية فقط.
    """
    from modules.core.loky_briefing import build_briefing as _core_briefing

    reminders = format_digest_lines(due_reminders, 'تذكيرات مستحقة')
    digest = format_digest_lines(pending_digest, 'أحداث مجمّعة')
    approvals = format_digest_lines(open_approvals, 'موافقات بانتظارك')
    attention_lines = format_digest_lines(attention, 'مهمة متعثرة')
    notes = digest
    if attention_lines:
        notes = list(digest or []) + list(attention_lines)
    core = _core_briefing(tasks=reminders, events=approvals, notes=notes, now=now)
    core['brief_id'] = str(brief_id)[:80]
    return core


def format_digest_lines(items: list | None, label: str) -> list | None:
    """أسطر عرض آمنة من أحداث/موافقات — نصوص مقصوصة بلا أسرار ممكنة التصدير."""
    from modules.foundation.secrets import scrub_text

    if not isinstance(items, list):
        return None
    lines: list[str] = []
    for item in items[:12]:
        if isinstance(item, dict):
            key = str(item.get('event_key') or item.get('id') or item.get('action') or '')[:80]
            kind = str(item.get('kind') or item.get('permission') or '')[:60]
            text = scrub_text(f'{label}: {kind} {key}'.strip(), max_chars=160)
        else:
            text = scrub_text(str(item), max_chars=160)
        if text.strip():
            lines.append(text)
    return lines or None
