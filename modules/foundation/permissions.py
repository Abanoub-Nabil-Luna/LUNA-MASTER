# -*- coding: utf-8 -*-
"""الصلاحيات والموافقات — حدود مركزية يجب أن تستخدمها كل الأنظمة المستقلة القادمة.

هذه **واجهة مركزية قابلة للاختبار** لقرار «هل يُسمح بهذا الفعل؟»:
- تصنيف مخاطر (RISK_LEVELS) لكل مستوى صلاحية.
- ApprovalManager يمنح موافقات جلسة قابلة للإبطال والانتهاء مع سجل تدقيق.
- PermissionManager يجمع المبدأ الأساسي: الفعل الحرِم يُرفض ما لم توجد موافقة.

لا يوجد هنا أي تنفيذ نظام ملفات/شبكة — الفحص الفعلي يجري في طبقة التنفيذ
التي تستدعي هذه الواجهة قبل أي فعل. لا وحدة قادمة يجوز لها إنشاء تجاوز خاص.
"""
from __future__ import annotations

import copy
import hashlib
import hmac
import math
import threading
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from .contracts import PERMISSION_LEVELS
from .logging_setup import redact

_MAX_APPROVAL_RECORDS = 5_000
_MAX_AUDIT_RECORDS = 2_000
_MAX_APPROVAL_DESCRIPTION_CHARS = 2_000
_MAX_APPROVAL_TTL_SECONDS = 30 * 24 * 60 * 60

NONE = 'none'
FS_READ = 'fs_read'
FS_WRITE = 'fs_write'
APP_CONTROL = 'app_control'
BROWSER = 'browser'
SHELL = 'shell'
NETWORK = 'network'
MEMORY_WRITE = 'memory_write'
PRIVACY_READ = 'privacy_read'
PLUGIN_EXECUTE = 'plugin_execute'
COMPUTER_FILES = 'computer_files'
COMPUTER_INPUT = 'computer_input'
COMPUTER_POWER = 'computer_power'
COMPUTER_SCREEN = 'computer_screen'

# تصنيف مخاطر افتراضي — يحدد إن كان الفعل يحتاج موافقة صريحة.
RISK_LEVELS: dict = {
    NONE: 'info',
    FS_READ: 'low',
    MEMORY_WRITE: 'medium',
    FS_WRITE: 'medium',
    APP_CONTROL: 'high',
    BROWSER: 'high',
    SHELL: 'critical',
    NETWORK: 'high',
    PRIVACY_READ: 'medium',
    PLUGIN_EXECUTE: 'critical',
    COMPUTER_FILES: 'medium',
    COMPUTER_INPUT: 'high',
    COMPUTER_POWER: 'critical',
    COMPUTER_SCREEN: 'medium',
}

# المستويات التي تتطلب موافقة مستخدم صريحة قبل أول استخدام في الجلسة —
# كل مستوى خطر متوسط فأعلى (كتابة ملفات/ذاكرة/تطبيقات/متصفح/شبكة/أوامر).
APPROVAL_REQUIRED = {'fs_write', 'memory_write', 'shell', 'app_control', 'browser', 'network', 'privacy_read', 'plugin_execute', 'computer_files', 'computer_input', 'computer_power', 'computer_screen'}

# تقسيم صلاحيات الكمبيوتر إلى فئات محددة بدل صلاحية واحدة عامة —
# أقل صلاحية لازمة لكل نوع فعل، والرجوع لـapp_control عند عدم اليقين.
COMPUTER_CONTROL_CATEGORIES = {
    'computer_files': ('copy_file', 'move_file', 'delete_file', 'create_folder', 'rename', 'open_file'),
    'computer_input': ('click', 'double_click', 'right_click', 'move', 'drag', 'type', 'set_text',
                       'send_keys', 'hotkey', 'key', 'scroll', 'focus_element', 'invoke'),
    'computer_power': ('shutdown', 'restart', 'sleep', 'hibernate', 'logoff', 'lock'),
    'computer_screen': ('screenshot', 'capture_screen', 'read_screen', 'read_selection'),
}


def computer_permission_for(action: str) -> str:
    """يربط فعل الكمبيوتر بفئته الدقيقة — غير معروف يبقى app_control العام."""
    if not isinstance(action, str):
        return APP_CONTROL
    normalized = action.strip().casefold()
    for permission, actions in COMPUTER_CONTROL_CATEGORIES.items():
        if normalized in actions:
            return permission
    return APP_CONTROL


class PermissionDenied(PermissionError):
    """فعل مرفوض من حدود الصلاحيات المركزية."""


@dataclass
class Approval:
    """موافقة واحدة قابلة للإبطال والانتهاء."""
    id: str
    permission: str
    description: str
    scope: str = 'session'            # session (قابلة للإبطال) أو once
    granted_at: str = ''
    expires_at: str | None = None     # None = صالحة لبقية الجلسة
    revoked: bool = False
    revoked_reason: str = ''
    uses_remaining: int | None = None  # للموافقات المرة-واحدة
    bind_description: bool = False     # مربوطة ببصمة وصف الفعل — لا تطابق إلا المطابقة التامة
    description_digest: str = ''       # SHA-256 للفعل الخام؛ لا نخزن التوكنات داخل السجل

    def is_valid(self, now: datetime | None = None) -> bool:
        if self.revoked:
            return False
        if self.uses_remaining is not None:
            if isinstance(self.uses_remaining, bool) or not isinstance(self.uses_remaining, int):
                return False
            if self.uses_remaining <= 0:
                return False
        if self.expires_at is not None:
            if now is None:
                now = datetime.now(timezone.utc)
            if not isinstance(now, datetime):
                return False
            if now.tzinfo is None:
                now = now.replace(tzinfo=timezone.utc)
            else:
                now = now.astimezone(timezone.utc)
            try:
                exp = datetime.fromisoformat(self.expires_at)
            except (ValueError, TypeError):
                return False
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            else:
                exp = exp.astimezone(timezone.utc)
            if exp <= now:
                return False
        return True


class ApprovalManager:
    """يمنح/يبطل/يسجل الموافقات — سجل تدقيق محدود للقراءة فقط من الخارج."""

    def __init__(self):
        self._lock = threading.RLock()
        self._approvals: dict[str, Approval] = {}
        self._audit: list[tuple] = []

    @staticmethod
    def _validate_permission(permission: object) -> str:
        if not isinstance(permission, str) or permission not in PERMISSION_LEVELS:
            raise ValueError("unknown permission")
        return permission

    @staticmethod
    def _safe_reason(reason: object) -> str:
        if not isinstance(reason, str):
            raise ValueError("approval reason must be a string")
        return redact(reason, max_chars=300)

    def _append_audit_locked(self, entry: tuple) -> None:
        self._audit.append(entry)
        if len(self._audit) > _MAX_AUDIT_RECORDS:
            del self._audit[:-_MAX_AUDIT_RECORDS]

    def _prune_locked(self, now: datetime | None = None) -> int:
        current = now or datetime.now(timezone.utc)
        expired = [
            approval_id
            for approval_id, approval in self._approvals.items()
            if not approval.is_valid(current)
        ]
        for approval_id in expired:
            self._approvals.pop(approval_id, None)
        return len(expired)

    def grant(self, permission: str, description: str, scope: str = 'session',
              ttl_minutes: int | float | None = None, bind_description: bool = False,
              ttl_seconds: int | float | None = None) -> Approval:
        permission_text = self._validate_permission(permission)
        if not isinstance(scope, str) or scope not in ('session', 'once'):
            raise ValueError("unknown approval scope")
        if not isinstance(description, str):
            raise ValueError("approval description must be a string")
        if len(description) > _MAX_APPROVAL_DESCRIPTION_CHARS:
            raise ValueError("approval description exceeds the size limit")
        if not isinstance(bind_description, bool):
            raise ValueError("bind_description must be a boolean")
        if ttl_minutes is not None and ttl_seconds is not None:
            raise ValueError("specify ttl_minutes or ttl_seconds, not both")

        ttl_value = None
        if ttl_minutes is not None:
            if isinstance(ttl_minutes, bool) or not isinstance(ttl_minutes, (int, float)):
                raise ValueError("ttl_minutes must be a finite positive number")
            if ttl_minutes <= 0 or ttl_minutes > (_MAX_APPROVAL_TTL_SECONDS / 60):
                raise ValueError("ttl_minutes exceeds the supported range")
            try:
                ttl_value = float(ttl_minutes) * 60.0
            except (OverflowError, ValueError):
                raise ValueError("ttl_minutes must be a finite positive number") from None
        elif ttl_seconds is not None:
            if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, (int, float)):
                raise ValueError("ttl_seconds must be a finite positive number")
            if ttl_seconds <= 0 or ttl_seconds > _MAX_APPROVAL_TTL_SECONDS:
                raise ValueError("ttl_seconds exceeds the supported range")
            try:
                ttl_value = float(ttl_seconds)
            except (OverflowError, ValueError):
                raise ValueError("ttl_seconds must be a finite positive number") from None

        if ttl_value is not None and not math.isfinite(ttl_value):
            raise ValueError("approval TTL must be finite")

        now = datetime.now(timezone.utc)
        expires_at = (now + timedelta(seconds=ttl_value)).isoformat() if ttl_value is not None else None
        digest = (
            hashlib.sha256(description.encode("utf-8")).hexdigest()
            if bind_description else ""
        )
        approval = Approval(
            id=f'appr-{uuid.uuid4().hex[:10]}',
            permission=permission_text,
            description=redact(description, max_chars=_MAX_APPROVAL_DESCRIPTION_CHARS),
            scope=scope,
            granted_at=now.isoformat(),
            expires_at=expires_at,
            uses_remaining=1 if scope == 'once' else None,
            bind_description=bind_description,
            description_digest=digest,
        )
        with self._lock:
            self._prune_locked(now)
            if len(self._approvals) >= _MAX_APPROVAL_RECORDS:
                raise RuntimeError("approval capacity reached; revoke active approvals first")
            self._approvals[approval.id] = approval
            self._append_audit_locked((
                now.isoformat(),
                'granted',
                permission_text,
                approval.description,
            ))
        return copy.deepcopy(approval)

    def revoke(self, approval_id: str, reason: str = '') -> bool:
        if not isinstance(approval_id, str):
            return False
        safe_reason = self._safe_reason(reason)
        with self._lock:
            approval = self._approvals.get(approval_id)
            if approval is None or approval.revoked:
                return False
            approval.revoked = True
            approval.revoked_reason = safe_reason
            self._append_audit_locked((
                datetime.now(timezone.utc).isoformat(),
                'revoked',
                approval.permission,
                safe_reason,
            ))
            return True

    def revoke_all(self, reason: str = 'user requested') -> int:
        safe_reason = self._safe_reason(reason)
        with self._lock:
            count = 0
            for approval in self._approvals.values():
                if not approval.revoked:
                    approval.revoked = True
                    approval.revoked_reason = safe_reason
                    count += 1
            if count:
                self._append_audit_locked((
                    datetime.now(timezone.utc).isoformat(),
                    'revoked_all',
                    '*',
                    safe_reason,
                ))
            self._prune_locked()
            return count

    def has_valid_approval(self, permission: str) -> bool:
        if not isinstance(permission, str) or permission not in PERMISSION_LEVELS:
            return False
        with self._lock:
            self._prune_locked()
            return any(
                approval.permission == permission and approval.is_valid()
                for approval in self._approvals.values()
            )

    def consume(self, permission: str, description: str | None = None) -> bool:
        """يستهلك موافقة مرة واحدة أو يتحقق من جلسة؛ الأفعال المربوطة تُقارن ببصمة SHA-256."""
        if not isinstance(permission, str) or permission not in PERMISSION_LEVELS:
            return False
        if description is not None and not isinstance(description, str):
            return False
        with self._lock:
            self._prune_locked()
            candidates = [
                approval for approval in self._approvals.values()
                if approval.permission == permission and approval.is_valid()
            ]
            bound = [approval for approval in candidates if approval.bind_description]
            if bound:
                if description is None:
                    candidates = [approval for approval in candidates if not approval.bind_description]
                else:
                    digest = hashlib.sha256(description.encode("utf-8")).hexdigest()
                    for approval in bound:
                        if hmac.compare_digest(approval.description_digest, digest):
                            if approval.uses_remaining is not None:
                                approval.uses_remaining -= 1
                            return True
                    return False
            for approval in candidates:
                if approval.uses_remaining is not None:
                    approval.uses_remaining -= 1
                return True
            return False

    def session_permissions(self) -> tuple:
        with self._lock:
            self._prune_locked()
            return tuple(sorted({
                approval.permission
                for approval in self._approvals.values()
                if approval.scope == 'session' and approval.is_valid()
            }))

    def revoke_permission(self, permission: str, reason: str = '') -> int:
        permission_text = self._validate_permission(permission)
        safe_reason = self._safe_reason(reason)
        with self._lock:
            count = 0
            for approval in self._approvals.values():
                if approval.permission == permission_text and not approval.revoked:
                    approval.revoked = True
                    approval.revoked_reason = safe_reason
                    count += 1
            if count:
                self._append_audit_locked((
                    datetime.now(timezone.utc).isoformat(),
                    'revoked',
                    permission_text,
                    safe_reason,
                ))
            self._prune_locked()
            return count

    def audit_log(self) -> tuple:
        with self._lock:
            return tuple(copy.deepcopy(self._audit))


class PermissionManager:
    """نقطة القرار الوحيدة: هل يُسمح بفعل بهذه الصلاحية الآن؟"""

    def __init__(self, approvals: ApprovalManager | None = None):
        if approvals is not None and not isinstance(approvals, ApprovalManager):
            raise TypeError("approvals must be an ApprovalManager")
        self.approvals = approvals if approvals is not None else ApprovalManager()
        # ملاحظة معمارية: الحالة الوحيدة للجلسة = سجل الموافقات الحي في ApprovalManager.
        # لا توجد مجموعة متوازية يمكن أن تنحرف عن سجل الحقيقة.

    def risk_of(self, permission: str) -> str:
        if not isinstance(permission, str):
            return 'unknown'
        return RISK_LEVELS.get(permission, 'unknown')

    def is_allowed(self, permission: str, description: str | None = None) -> bool:
        if not isinstance(permission, str) or permission not in PERMISSION_LEVELS:
            raise ValueError("unknown permission")
        if description is not None and not isinstance(description, str):
            raise ValueError("permission description must be a string")
        if permission not in APPROVAL_REQUIRED:
            return True  # مستويات منخفضة المخاطر مسموحة افتراضيًا (قرار موثق)
        # مصدر الحقيقة الوحيد: موافقة حية في السجل — إبطالها يمنع فورًا.
        # consume يستهلك موافقات «مرة-واحدة» ويصادق على جلسات الصلاحية،
        # ومع description يُطبّق التطابق الحرفي للموافقات المربوطة ببصمة المدخلات.
        return self.approvals.consume(permission, description)

    def authorize(self, permission: str, description: str = '') -> None:
        """يرفع PermissionDenied إن كان الفعل غير مسموح — تُستدعى قبل التنفيذ الفعلي."""
        if not self.is_allowed(permission, description or None):
            raise PermissionDenied(
                f'{permission} requires explicit approval'
                + (f': {redact(str(description))[:200]}' if description else ''))

    def grant_session(self, permission: str, description: str) -> Approval:
        """منح موافقة جلسة (قابلة للإبطال) — تُخزَّن في سجل الحقيقة الوحيد."""
        return self.approvals.grant(permission, description, scope='session')

    def active_session_permissions(self) -> tuple:
        """الصلاحيات ذات موافقة جلسة حية الآن — مشتقة من السجل لا من حالة منفصلة."""
        return self.approvals.session_permissions()

    def revoke_session(self, permission: str, reason: str = '') -> bool:
        """يُرجع True فقط إن أُبطلت موافقة حية فعلًا — لا نجاح صامت بلا إبطال."""
        return self.approvals.revoke_permission(
            permission, reason or 'session revoked') > 0

    def revoke_permission(self, permission: str, reason: str = '') -> int:
        """Revoke every live approval for one permission - returns the actual count.

        This is the path used by the UI gates via permissions_bridge: a direct
        user "deny" decision is recorded centrally here (no second permission
        store that could disagree).
        """
        if not isinstance(permission, str) or permission not in PERMISSION_LEVELS:
            raise ValueError("unknown permission")
        return self.approvals.revoke_permission(permission, reason)

    def reset_session(self) -> None:
        """إبطال كل الموافقات (زر إيقاف طوارئ / إعادة تشغيل)."""
        self.approvals.revoke_all(reason='session reset')
