# -*- coding: utf-8 -*-
"""بوابة التنفيذ لوحدات core — جسر رقيق نحو الحد المركزي (modules/integration/gates).

الهدف: كل تنفيذ حساس في وحدات core يمر عبر بوابة مركزية واحدة قبل الفعل الحقيقي.
- إذا لم تُهيَّأ بوابة مركزية: أفعال **أصل-وكيل** الحساسة تُرفض (fail-closed) —
  الاستدلال المحلي أو تسمية AI للخطر لا تصدر إذنًا.
- أفعال أصل-المستخدم تبقى تتبع السياسة الحالية (بوابات UI القائمة) — لا تغيير سلوك.
- الإيقاف الطارئ يُحترم دائمًا.

الاستخدام من main.py عند الإقلاع:
    import luna_gate
    luna_gate.configure(gate)  # ExecutionGate المركزية
"""
from __future__ import annotations

import logging

from modules.foundation.permissions import PermissionDenied

_logger = logging.getLogger('luna_gate')
_warned_no_gate_user = False

_gate = None


def configure(gate) -> None:
    """تهيئة البوابة المركزية (تُستدعى مرة من main.py)."""
    global _gate
    _gate = gate


def gate():
    return _gate


def _warn_user_pass_once(permission: str) -> None:
    """D-04 (سلوك انتقالي موثّق): مرور أصل-المستخدم بلا بوابة مركزية يُسجَّل تحذيرًا
    مرة واحدة على الأقل حتى يظهر أي تشغيل بحالة غير مُهيّأة في السجلات."""
    global _warned_no_gate_user
    if not _warned_no_gate_user:
        _warned_no_gate_user = True
        _logger.warning(
            'central gate not configured: user-origin action passed by legacy '
            'policy (transitional D-04 behavior); permission=%s', permission)


def require(permission: str, description: str = '', origin: str = 'agent') -> None:
    """يرفع PermissionDenied إن رُفض الفعل — تُستدعى قبل التنفيذ الحقيقي مباشرة."""
    if _gate is None:
        # Only an explicit, direct user action retains the documented legacy
        # transition. Remote, background, agent, and unknown origins fail closed.
        if type(origin) is str and origin == 'user':
            _warn_user_pass_once(permission)
            return
        raise PermissionDenied(
            f'{permission} denied: central gate not configured (non-user origin)')
    _gate.require(permission, description, origin=origin)


def allow(permission: str, description: str = '', origin: str = 'agent') -> bool:
    """فحص بلا رفع — True فقط عند السماح."""
    if _gate is None:
        return type(origin) is str and origin == 'user'
    return _gate.check(permission, description, origin)


def require_configured(permission: str, description: str = '', origin: str = 'agent') -> None:
    """تحقق مركزي مشروط: يُفعَّل فقط عند تهيئة بوابة مركزية.

    - بلا بوابة مركزية: أصل-المستخدم المباشر (origin='user') يمرّ (البوابات
      القائمة في الواجهة لم تتغير)؛ **أي أصل آخر (وكيل/تحكم-عن-بعد/خلفي) يُرفض** —
      لا يمكن لرمز تأكيد محلي أن يُصدر إذنًا بغياب النظام المركزي (fail-closed).
    - مع بوابة مُهيأة: التحقق المركزي إلزامي — **لا يمكن لرموز التأكيد المحلية
      تجاوزه** (رمز مُبطل/منتهٍ = مرفوض حتى مع رمز محلي صالح).
    """
    if _gate is None:
        if type(origin) is str and origin == 'user':
            _warn_user_pass_once(permission)
            return  # أصل-مستخدم مباشر: قرار الواجهة المحلي كافٍ — سلوك قائم موثق
        raise PermissionDenied(
            f'{permission} denied: central gate not configured (origin={origin})')
    _gate.require(permission, description, origin=origin)
