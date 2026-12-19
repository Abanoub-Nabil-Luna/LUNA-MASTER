# -*- coding: utf-8 -*-
"""صندوق الموافقات الموحد — Approval Inbox: موافقة محددة للعملية لا إذنًا مفتوحًا.

يربط تقرير Proactive Core بالبنية الموجودة:
- `foundation.permissions` هو **مصدر الحقيقة الوحيد** — هذا الصندوق لا يخزن
  إذنًا موازيًا: الموافقة هنا تُمنح داخل PermissionManager نفسه بموافقة
  مرة-واحدة مربوطة بوصف الفعل حرفيًا (bind_description) — فأي تعديل للمدخلات
  بعد الموافقة يُرفض fail-closed.
- كل طلب موافقة يعرض: الفعل الدقيق، الهدف/الحساب، البيانات التي ستُرسل،
  الصلاحية المطلوبة، والمصدر (حدث/مهمة) — لا موافقة عمومية.
- الأحداث تُنشر عبر EventBus ('approval.requested' / 'approval.resolved').

هذا الصندوق واجهة قرار لا محرك تنفيذ: من ينفذ الفعل يستدعي
`authorize(request_id)` قبل التنفيذ — وهو المسار الوحيد المقبول.
"""
from __future__ import annotations

import copy
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from modules.foundation.events import EventBus
from modules.foundation.permissions import PERMISSION_LEVELS, PermissionDenied, PermissionManager
from modules.foundation.secrets import scrub_text

STATUSES = ('pending', 'approved', 'consumed', 'denied', 'expired', 'cancelled')
MAX_REQUESTS_HARD_LIMIT = 1_000


def _safe_text(value: object, *, limit: int) -> str:
    try:
        return scrub_text(str(value or ''), max_chars=limit)
    except Exception:
        return '[REDACTION_UNAVAILABLE]'

DEFAULT_TTL_MINUTES = 60
MAX_REQUESTS = 200


class ApprovalInboxError(ValueError):
    pass


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class ApprovalRequest:
    """طلب موافقة واحد محدد — كل حقل يظهر للمستخدم كما هو."""
    action: str                       # الفعل الدقيق الذي سيحدث
    permission: str                   # مستوى الصلاحية من PERMISSION_LEVELS
    target: str = ''                  # الحساب/الجهة/الملف المستهدف
    data_summary: str = ''            # ما الذي سيُرسل/يتأثر — ملخص نظيف
    source: str = ''                  # 'event:<key>' أو 'task:<id>' أو 'user'
    id: str = field(default_factory=lambda: f'appr-req-{uuid.uuid4().hex[:10]}')
    status: str = 'pending'
    created_at: str = field(default_factory=lambda: _now_utc().isoformat())
    expires_at: str = ''
    resolved_at: str = ''
    decision_reason: str = ''
    approval_id: str = ''             # معرف الموافقة داخل PermissionManager بعد الحسم

    def to_dict(self) -> dict:
        return {
            'id': self.id, 'action': self.action, 'permission': self.permission,
            'target': self.target, 'data_summary': self.data_summary,
            'source': self.source, 'status': self.status,
            'created_at': self.created_at, 'expires_at': self.expires_at,
            'resolved_at': self.resolved_at, 'decision_reason': self.decision_reason,
            'approval_id': self.approval_id,
        }


class ApprovalInbox:
    """صندوق موافقات خيط-الآمن — قرار واحد محدد لكل فعل حساس."""

    def __init__(self, bus: EventBus, permissions: PermissionManager,
                 default_ttl_minutes: int = DEFAULT_TTL_MINUTES,
                 max_requests: int = MAX_REQUESTS):
        if bus is None or permissions is None:
            raise ApprovalInboxError('EventBus and PermissionManager are required')
        if (
            isinstance(default_ttl_minutes, bool)
            or not isinstance(default_ttl_minutes, int)
            or not 1 <= default_ttl_minutes <= 24 * 60
        ):
            raise ApprovalInboxError('default_ttl_minutes must be an integer within [1, 1440]')
        if (
            isinstance(max_requests, bool)
            or not isinstance(max_requests, int)
            or not 10 <= max_requests <= MAX_REQUESTS_HARD_LIMIT
        ):
            raise ApprovalInboxError(
                f'max_requests must be an integer within [10, {MAX_REQUESTS_HARD_LIMIT}]'
            )
        self._bus = bus
        self._permissions = permissions
        self._ttl = default_ttl_minutes
        self._max = max_requests
        self._lock = threading.RLock()
        self._requests: dict[str, ApprovalRequest] = {}

    @property
    def bus(self) -> EventBus:
        """The shared application EventBus used for approval lifecycle events."""
        return self._bus

    @property
    def permissions(self) -> PermissionManager:
        """The one PermissionManager that owns the underlying approval grants."""
        return self._permissions

    def submit(self, *, action: str, permission: str, target: str = '',
               data_summary: str = '', source: str = '',
               ttl_minutes: int | None = None) -> ApprovalRequest:
        if not isinstance(action, str):
            raise ApprovalInboxError('action description must be a string')
        action_text = _safe_text(action, limit=500).strip()
        if not action_text:
            raise ApprovalInboxError('action description is required — no vague approvals')
        ttl = self._ttl if ttl_minutes is None else ttl_minutes
        if isinstance(ttl, bool) or not isinstance(ttl, int) or not 1 <= ttl <= 24 * 60:
            raise ApprovalInboxError('ttl_minutes must be an integer within [1, 1440]')
        permission_text = _safe_text(permission, limit=100).strip()
        if permission_text not in PERMISSION_LEVELS:
            raise ApprovalInboxError('unknown permission')
        req = ApprovalRequest(
            action=action_text, permission=permission_text,
            target=_safe_text(target, limit=300),
            data_summary=_safe_text(data_summary, limit=1000),
            source=_safe_text(source, limit=200),
            expires_at=(_now_utc() + timedelta(minutes=ttl)).isoformat())
        with self._lock:
            self._expire_stale()
            if len(self._requests) >= self._max:
                for key in list(self._requests):
                    old = self._requests[key]
                    # Never evict an approved-but-unused grant: that would
                    # orphan a live central permission outside its request record.
                    if old.status in ('consumed', 'denied', 'expired', 'cancelled'):
                        del self._requests[key]
                    if len(self._requests) < self._max:
                        break
            if len(self._requests) >= self._max:
                raise ApprovalInboxError(
                    'approval inbox is full; resolve, consume, or expire existing requests first'
                )
            self._requests[req.id] = req
        self._bus.publish('approval.requested',
                          {'request_id': req.id, 'action': req.action[:300]},
                          source='approval_inbox')
        return copy.deepcopy(req)

    def _expire_stale(self) -> int:
        now = _now_utc()
        count = 0
        for req in self._requests.values():
            if req.status in ('pending', 'approved') and req.expires_at:
                try:
                    exp = datetime.fromisoformat(req.expires_at)
                    if exp.tzinfo is None:
                        exp = exp.replace(tzinfo=timezone.utc)
                except (ValueError, TypeError):
                    exp = now
                if exp <= now:
                    # A request may be approved but left unused. Its central
                    # one-shot grant must not outlive the request's visible TTL.
                    if req.approval_id:
                        # Do not hide revocation failures: fail closed before execution.
                        self._permissions.approvals.revoke(
                            req.approval_id, reason='approval request expired')
                    req.status = 'expired'
                    req.resolved_at = now.isoformat()
                    req.decision_reason = 'expired without execution'
                    count += 1
        return count

    def list(self, status: str | None = None) -> list[dict]:
        with self._lock:
            self._expire_stale()
            rows = [r.to_dict() for r in self._requests.values()
                    if status is None or r.status == status]
        rows.sort(key=lambda d: d['created_at'], reverse=True)
        return rows

    def get(self, request_id: str) -> dict | None:
        with self._lock:
            self._expire_stale()
            req = self._requests.get(str(request_id))
            return req.to_dict() if req else None

    def resolve(self, request_id: str, approved: bool, reason: str = '') -> dict:
        """يحسم طلبًا: موافقة تُمنح داخل PermissionManager (once + bind) — لا مكان آخر."""
        if not isinstance(approved, bool):
            raise ApprovalInboxError('approved must be a boolean')
        safe_reason = _safe_text(reason, limit=300) if reason else ''
        with self._lock:
            self._expire_stale()
            req = self._requests.get(str(request_id))
            if req is None:
                raise ApprovalInboxError(
                    f'unknown request: {_safe_text(request_id, limit=80)}'
                )
            if req.status != 'pending':
                raise ApprovalInboxError(f'request {req.id} already {req.status}')
            now = _now_utc().isoformat()
            if approved:
                # منح داخل مصدر الحقيقة الوحيد: مرة-واحدة، مربوط بوصف الفعل حرفيًا.
                expiry = datetime.fromisoformat(req.expires_at)
                if expiry.tzinfo is None:
                    expiry = expiry.replace(tzinfo=timezone.utc)
                remaining_seconds = (expiry - _now_utc()).total_seconds()
                if remaining_seconds <= 0:
                    req.status = 'expired'
                    req.resolved_at = now
                    req.decision_reason = 'expired before approval'
                    raise ApprovalInboxError(f'approval request {req.id} expired')
                approval = self._permissions.approvals.grant(
                    req.permission, req.action, scope='once', bind_description=True,
                    ttl_seconds=remaining_seconds)
                req.approval_id = approval.id
                req.status = 'approved'
            else:
                req.status = 'denied'
            req.resolved_at = now
            req.decision_reason = safe_reason or ('approved' if approved else 'denied')
        self._bus.publish('approval.resolved',
                          {'request_id': req.id,
                           'decision': 'approved' if approved else 'denied'},
                          source='approval_inbox')
        return req.to_dict()

    def cancel(self, request_id: str, reason: str = '') -> dict:
        safe_reason = _safe_text(reason, limit=300) if reason else 'cancelled'
        with self._lock:
            self._expire_stale()
            req = self._requests.get(str(request_id))
            if req is None:
                raise ApprovalInboxError(
                    f'unknown request: {_safe_text(request_id, limit=80)}'
                )
            if req.status not in {'pending', 'approved'}:
                raise ApprovalInboxError(f'request {req.id} already {req.status}')
            if req.status == 'approved' and req.approval_id:
                # An approved but unconsumed one-shot grant must not outlive
                # cancellation of its owning task.
                self._permissions.approvals.revoke(
                    req.approval_id, reason='approval request cancelled')
            req.status = 'cancelled'
            req.resolved_at = _now_utc().isoformat()
            req.decision_reason = safe_reason
            result = req.to_dict()
        self._bus.publish(
            'approval.resolved',
            {'request_id': req.id, 'decision': 'cancelled'},
            source='approval_inbox',
        )
        return result

    def authorize(self, request_id: str, *, action: str | None = None) -> ApprovalRequest:
        """البوابة الوحيدة قبل تنفيذ الفعل: تتحقق من الطلب ثم تستهلك الموافقة المركزية.

        - الطلب يجب أن يكون approved وغير منتهٍ.
        - action المعطى (إن وُجد) يجب أن يطابق وصف الفعل حرفيًا — تمرير مدخلات
          مختلفة عن الموافق عليها يُرفض (نفس مبدأ bind_description).
        - الاستهلاك الفعلي يمر عبر PermissionManager.is_allowed → consume —
          أي أن الإبطال المركزي (طوارئ/جلسة) يمنع فورًا حتى بعد الموافقة هنا.
        """
        with self._lock:
            self._expire_stale()
            req = self._requests.get(str(request_id))
            if req is None:
                raise PermissionDenied(
                    f'unknown approval request: {_safe_text(request_id, limit=80)}'
                )
            if req.status == 'expired':
                raise PermissionDenied(f'approval request {req.id} expired')
            if req.status != 'approved':
                raise PermissionDenied(f'approval request {req.id} is {req.status}, not approved')
            if action is not None and not isinstance(action, str):
                raise PermissionDenied('approved action must be a string')
            check_action = req.action if action is None else action
            if check_action != req.action:
                raise PermissionDenied(
                    f'inputs differ from the approved action — re-approval required')
            if not self._permissions.is_allowed(req.permission, req.action):
                raise PermissionDenied(
                    f'central permission {req.permission!r} revoked or consumed')
            req.status = 'consumed'
            req.resolved_at = _now_utc().isoformat()
            req.decision_reason = 'approved and consumed'
            return copy.deepcopy(req)
