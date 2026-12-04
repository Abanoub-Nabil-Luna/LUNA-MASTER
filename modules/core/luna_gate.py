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

from modules.foundation.permissions import PermissionDenied

_gate = None


def configure(gate) -> None:
    """تهيئة البوابة المركزية (تُستدعى مرة من main.py)."""
    global _gate
    _gate = gate


def gate():
    return _gate


def require(permission: str, description: str = '', origin: str = 'agent') -> None:
    """يرفع PermissionDenied إن رُفض الفعل — تُستدعى قبل التنفيذ الحقيقي مباشرة."""
    if _gate is None:
        # fail-closed: بلا بوابة مركزية، أفعال أصل-الوكيل تُرفض؛ أصل-المستخدم يمرر
        # (سلوك البوابات القائم في الواجهة لم يتغير في هذه المرحلة — موثّق).
        if origin == 'agent':
            raise PermissionDenied(
                f'{permission} denied: central gate not configured (agent origin)')
        return
    _gate.require(permission, description, origin=origin)


def allow(permission: str, description: str = '', origin: str = 'agent') -> bool:
    """فحص بلا رفع — True فقط عند السماح."""
    if _gate is None:
        return origin != 'agent'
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
        if origin == 'user':
            return  # أصل-مستخدم مباشر: قرار الواجهة المحلي كافٍ — سلوك قائم موثق
        raise PermissionDenied(
            f'{permission} denied: central gate not configured (origin={origin})')
    _gate.require(permission, description, origin=origin)
