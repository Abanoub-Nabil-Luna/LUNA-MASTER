# -*- coding: utf-8 -*-
"""مصنع الذاكرة الموحد: الافتراضي أو mem0 أو Graphiti — بنفس عقد SemanticMemory.

الاختيار صريح بالكامل عبر LOKY_MEMORY_BACKEND:
- (فارغ/غير مضبوط) أو default أو local → SemanticMemory المحلية (سلوك التطبيق الحالي، صفر تغيير).
- mem0 → Mem0SemanticMemory (mem0ai — Apache-2.0) بإعداد محلي صارم.
- graphiti → GraphitiMemory (graphiti-core — Apache-2.0) بإعداد صريح LOKY_GRAPHITI_*.
- قيمة غير معروفة → ValueError فورًا (fail-closed).
- اختيار صريح لحزمة غير مثبتة → خطأ واضح يُسجّل في audit (memory_plus_init_failed) ولا صمت.

قاعدة التكامل: مصنع واحد فقط، لا نسخة ثانية من الذاكرة، والعقد واحد.
"""
from __future__ import annotations

import os


class MemoryBackendError(RuntimeError):
    """اختيار صريح لذاكرة غير جاهزة (الحزمة غير مثبتة أو الإعداد ناقص)."""


def selected_backend() -> str:
    """القيمة المختارة كما هي (بعد التطبيع)؛ '' تعني الافتراضي."""
    return str(os.environ.get('LOKY_MEMORY_BACKEND', '')).strip().lower()


def build_memory_backend(root):
    """يبني الذاكرة النشطة بعقد SemanticMemory الكامل.

    يرفع MemoryBackendError عند اختيار صريح غير جاهز — والنادي في main.py يسجّله في audit.
    """
    choice = selected_backend()
    if choice in ('', 'default', 'local'):
        from loky_memory_plus import SemanticMemory
        return SemanticMemory(root)
    if choice == 'mem0':
        from loky_memory_mem0 import Mem0SemanticMemory, is_available as mem0_available
        ok, reason = mem0_available()
        if not ok:
            raise MemoryBackendError(f'LOKY_MEMORY_BACKEND=mem0: {reason}')
        return Mem0SemanticMemory(root)
    if choice == 'graphiti':
        from loky_memory_graphiti import GraphitiMemory, is_available as graphiti_available
        ok, reason = graphiti_available()
        if not ok:
            raise MemoryBackendError(f'LOKY_MEMORY_BACKEND=graphiti: {reason}')
        return GraphitiMemory(root)
    raise ValueError(
        f"LOKY_MEMORY_BACKEND غير معروف: '{choice}' (المتاح: default، mem0، graphiti)"
    )


def memory_backend_status() -> dict:
    """تشخيص بدون بناء: مين مختار، وهل جاهز — للعرض في الحالة والإعدادات."""
    choice = selected_backend()
    status: dict = {
        'selected': choice or 'default',
        'backend': None,
        'available': True,
        'reason': '',
    }
    if choice in ('', 'default', 'local'):
        status['backend'] = 'SemanticMemory'
        return status
    if choice == 'mem0':
        from loky_memory_mem0 import is_available as mem0_available
        ok, reason = mem0_available()
        status.update(backend='Mem0SemanticMemory', available=ok, reason=reason)
        return status
    if choice == 'graphiti':
        from loky_memory_graphiti import is_available as graphiti_available
        ok, reason = graphiti_available()
        status.update(backend='GraphitiMemory', available=ok, reason=reason)
        return status
    status.update(backend=None, available=False,
                  reason=f"قيمة غير معروفة: '{choice}' (المتاح: default، mem0، graphiti)")
    return status
