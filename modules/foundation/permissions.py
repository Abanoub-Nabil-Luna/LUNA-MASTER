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
import threading
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from .contracts import PERMISSION_LEVELS
from .logging_setup import redact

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
    normalized = str(action or '').strip().casefold()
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
    bind_description: bool = False     # مربوطة بوصف الفعل حرفيًا (بصمة مدخلات) — لا تطابق إلا المطابقة التامة

    def is_valid(self, now: datetime | None = None) -> bool:
        if self.revoked:
            return False
        if self.uses_remaining is not None and self.uses_remaining <= 0:
            return False
        if self.expires_at is not None:
            now = now or datetime.now(timezone.utc)
            try:
                exp = datetime.fromisoformat(self.expires_at)
            except (ValueError, TypeError):
                # Unparseable expiry: fail closed - never authorize.
                return False
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if exp <= now:
                return False
        return True


class ApprovalManager:
    """يمنح/يبطل/يسجل الموافقات — سجل تدقيق للقراءة فقط من الخارج."""

    def __init__(self):
        self._lock = threading.RLock()
        self._approvals: dict = {}
        self._audit: list = []

    def grant(self, permission: str, description: str, scope: str = 'session',
              ttl_minutes: int | None = None, bind_description: bool = False,
              ttl_seconds: float | None = None) -> Approval:
        if permission not in PERMISSION_LEVELS:
            raise ValueError(f'unknown permission: {permission!r}')
        if scope not in ('session', 'once'):
            raise ValueError(f'unknown scope: {scope!r}')
        if ttl_minutes is not None and ttl_seconds is not None:
            raise ValueError('specify ttl_minutes or ttl_seconds, not both')
        if ttl_minutes is not None:
            if isinstance(ttl_minutes, bool) or not isinstance(ttl_minutes, (int, float)) or ttl_minutes <= 0:
                raise ValueError(f'ttl_minutes must be a positive number, got {ttl_minutes!r}')
        if ttl_seconds is not None:
            if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, (int, float)) or ttl_seconds <= 0:
                raise ValueError(f'ttl_seconds must be a positive number, got {ttl_seconds!r}')
        if not isinstance(bind_description, bool):
            raise ValueError('bind_description must be a boolean')
        now = datetime.now(timezone.utc)
        approval = Approval(
            id=f'appr-{uuid.uuid4().hex[:10]}',
            permission=permission,
            description=description,
            scope=scope,
            granted_at=now.isoformat(),
            expires_at=(
                now + (timedelta(minutes=ttl_minutes) if ttl_minutes is not None
                       else timedelta(seconds=ttl_seconds))
            ).isoformat() if ttl_minutes is not None or ttl_seconds is not None else None,
            uses_remaining=1 if scope == 'once' else None,
            bind_description=bind_description,
        )
        with self._lock:
            self._approvals[approval.id] = approval
            self._audit.append((now.isoformat(), 'granted', permission, redact(str(description))[:300]))
        return copy.deepcopy(approval)

    def revoke(self, approval_id: str, reason: str = '') -> bool:
        with self._lock:
            approval = self._approvals.get(approval_id)
            if approval is None or approval.revoked:
                return False
            approval.revoked = True
            approval.revoked_reason = reason
            self._audit.append((datetime.now(timezone.utc).isoformat(),
                                'revoked', approval.permission, redact(str(reason))[:300]))
            return True

    def revoke_all(self, reason: str = 'user requested') -> int:
        with self._lock:
            count = 0
            for approval in self._approvals.values():
                if not approval.revoked:
                    approval.revoked = True
                    approval.revoked_reason = reason
                    count += 1
            if count:
                self._audit.append((datetime.now(timezone.utc).isoformat(),
                                    'revoked_all', '*', redact(str(reason))[:300]))
            return count

    def has_valid_approval(self, permission: str) -> bool:
        with self._lock:
            return any(a.permission == permission and a.is_valid()
                       for a in self._approvals.values())

    def consume(self, permission: str, description: str | None = None) -> bool:
        """يستهلك موافقة once إن وُجدت صالحة — يرجع True إن بقي حق التنفيذ.

        مع description: الموافقات المربوطة بوصفها (bind_description) تطابق الوصف
        المطلوب حرفيًا فقط — أي تعديل للمدخلات بعد الموافقة يغيّر البصمة فيُرفض
        الفعل (fail-closed، ولا تسريب إلى موافقات غير مربوطة في نفس الصلاحية).
        """
        with self._lock:
            candidates = [a for a in self._approvals.values()
                          if a.permission == permission and a.is_valid()]
            bound = [a for a in candidates if a.bind_description]
            if bound:
                if description is None:
                    # A bound grant must never authorize an operation whose
                    # identity was omitted by the caller.
                    candidates = [a for a in candidates if not a.bind_description]
                else:
                    for approval in bound:
                        if approval.description == description:
                            if approval.uses_remaining is not None:
                                approval.uses_remaining -= 1
                            return True
                    return False  # مربوطة حية لكن بلا مطابقة تامة — رفض بلا تسريب
            for approval in candidates:
                if approval.uses_remaining is not None:
                    approval.uses_remaining -= 1
                return True
            return False

    def session_permissions(self) -> tuple:
        """الصلاحيات التي لديها موافقة جلسة حية (غير منتهية وغير مُبطلة) الآن."""
        with self._lock:
            return tuple(sorted({a.permission for a in self._approvals.values()
                                 if a.scope == 'session' and a.is_valid()}))

    def revoke_permission(self, permission: str, reason: str = '') -> int:
        """يبطل كل موافقات صلاحية محددة — يعود بعدد ما أُبطل فعلًا."""
        with self._lock:
            count = 0
            for approval in self._approvals.values():
                if approval.permission == permission and not approval.revoked:
                    approval.revoked = True
                    approval.revoked_reason = reason
                    count += 1
            if count:
                self._audit.append((datetime.now(timezone.utc).isoformat(),
                                    'revoked', permission, redact(str(reason))[:300]))
            return count

    def audit_log(self) -> tuple:
        with self._lock:
            return tuple(self._audit)


class PermissionManager:
    """نقطة القرار الوحيدة: هل يُسمح بفعل بهذه الصلاحية الآن؟"""

    def __init__(self, approvals: ApprovalManager | None = None):
        self.approvals = approvals or ApprovalManager()
        # ملاحظة معمارية: الحالة الوحيدة للجلسة = سجل الموافقات الحي في ApprovalManager.
        # لا توجد مجموعة متوازية يمكن أن تنحرف عن سجل الحقيقة.

    def risk_of(self, permission: str) -> str:
        return RISK_LEVELS.get(permission, 'unknown')

    def is_allowed(self, permission: str, description: str | None = None) -> bool:
        if permission not in PERMISSION_LEVELS:
            raise ValueError(f'unknown permission: {permission!r}')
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
        if permission not in PERMISSION_LEVELS:
            raise ValueError(f'unknown permission: {permission!r}')
        return self.approvals.revoke_permission(permission, reason)

    def reset_session(self) -> None:
        """إبطال كل الموافقات (زر إيقاف طوارئ / إعادة تشغيل)."""
        self.approvals.revoke_all(reason='session reset')
