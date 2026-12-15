# -*- coding: utf-8 -*-
"""بوابة التنفيذ المركزية — ExecutionGate: قرار «هل يُسمح بهذا الفعل؟» قبل أي تنفيذ حقيقي.

مبادئ صارمة (fail-closed):
- صلاحية غير معروفة → مرفوضة.
- أي استثناء أثناء التحقق → مرفوض (لا صمت أمني).
- أصل الوكيل (origin='agent'): كل مستوى يحتاج موافقة = يتطلب موافقة مركزية حية —
  **تسمية AI لخطر لا تصدر إذنًا**.
- أصل المستخدم المباشر (origin='user'): يتبع السياسة الموثقة — المستويات المنخفضة
  مسموحة افتراضيًا، والمستويات التي تحتاج موافقة تبقى تحتاج موافقة مركزية.
- أصل المستخدم عن بُعد (origin='remote_user'): أوامر الجهاز المقترن عبر PcRemote —
  قرارها من موافقة البوابة المركزية نفسها؛ التسمية توثيق لأصل الأمر لا إذنًا بذاته.
- إيقاف الطوارئ يمنع كل شيء فورًا.
"""
from __future__ import annotations

import threading

from modules.foundation.logging_setup import redact
from modules.foundation.permissions import (
    APPROVAL_REQUIRED, PERMISSION_LEVELS, PermissionDenied, PermissionManager,
)


class ExecutionGate:
    """نقطة تحقق واحدة قبل أي عملية حساسة — تُستدعى مباشرة قبل التنفيذ الحقيقي."""

    def __init__(self, permissions=None, audit=None):
        if permissions is not None and not isinstance(permissions, PermissionManager):
            raise TypeError("permissions must be a PermissionManager")
        self.permissions = permissions if permissions is not None else PermissionManager()
        self._audit = audit  # callable(action: str, details: str) — اختيارية
        self._emergency_stopped = False
        self._state_lock = threading.RLock()

    # --- حالة الطوارئ ---------------------------------------------------------
    def set_emergency_stop(self, stopped: bool) -> None:
        if not isinstance(stopped, bool):
            raise TypeError("emergency stop state must be a boolean")
        with self._state_lock:
            self._emergency_stopped = stopped

    # --- القرار ----------------------------------------------------------------
    def check(self, permission: str, description: str = '', origin: str = 'agent') -> bool:
        """True فقط إن كان التنفيذ مسموحًا الآن — بلا استثناءات تسريبًا."""
        try:
            if not isinstance(permission, str) or permission not in PERMISSION_LEVELS:
                return False
            if not isinstance(description, str):
                return False
            if type(origin) is not str or origin not in ("agent", "user", "remote_user"):
                return False
            with self._state_lock:
                if self._emergency_stopped:
                    return False
            if permission in APPROVAL_REQUIRED:
                # المصدر الوحيد: موافقة مركزية حية (تستهلك once وتحترم الإبطال/الانتهاء).
                # مع وصف الفعل: الموافقات المربوطة ببصمة المدخلات تطابق حرفيًا فقط.
                return self.permissions.is_allowed(permission, description or None)
            # المستويات منخفضة المخاطر مسموحة افتراضيًا وفق السياسة الموثقة.
            return True
        except Exception:
            return False  # fail-closed: أي خلل في التحقق = رفض

    def require(self, permission: str, description: str = '', origin: str = 'agent') -> None:
        """يرفع PermissionDenied قبل التنفيذ — تُستدعى **قبل** الـsubprocess/الملف/الشبكة."""
        if not self.check(permission, description, origin):
            self._audit_safely(permission, description)
            safe_permission = redact(str(permission))[:80]
            safe_origin = redact(str(origin))[:40]
            raise PermissionDenied(
                f'{safe_permission} denied by central gate (origin={safe_origin})'
                + (f': {redact(str(description))[:200]}' if isinstance(description, str) and description else ''))

    def _audit_safely(self, permission: str, description: str) -> None:
        if self._audit is None:
            return
        try:
            # إخفاء الأسرار قبل التدقيق — بعمق دفاعي حتى لو وصل سر في وصف الفعل.
            safe_permission = redact(str(permission))[:80]
            self._audit(safe_permission, redact(str(description))[:300])
        except Exception:
            pass  # فشل التدقيق لا يغيّر قرار الرفض
