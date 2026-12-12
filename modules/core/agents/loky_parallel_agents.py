# -*- coding: utf-8 -*-
"""تشغيل متوازٍ محدود لأدوات القراءة فقط — نمط مستوحى من crewAI (MIT).

القواعد:
- اختيار صريح: LOKY_PARALLEL_AGENTS=1 وإلا فكل الاستدعاءات تُرفض.
- القراءة فقط: أي أداة فيها permission أو risk != read أو always_confirm تُرفض
  نهائيًا — لأن التوازي مع موافقات تفاعلية يكسر ضمان البوابة (موافقة لكل عملية).
- كل استدعاء subtask يمر بنفس منطق الأداة الأصلية؛ هذا المشغّل لا يتجاوز أي بوابة.
"""
from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor


class ParallelAgentsError(RuntimeError):
    """خطأ في التشغيل المتوازي."""


def enabled() -> bool:
    return os.getenv('LOKY_PARALLEL_AGENTS', '').strip().lower() in {'1', 'true', 'yes'}


def _is_read_only(tool) -> bool:
    """أداة قراءة بحتة: لا صلاحية خاصة، بلا تأكيد، بلا كتابة."""
    permission = str(getattr(tool, 'permission', '') or '').strip().lower()
    risk = str(getattr(tool, 'risk', 'read') or 'read').strip().lower()
    always_confirm = bool(getattr(tool, 'always_confirm', False))
    return permission in {'', 'read'} and risk == 'read' and not always_confirm


def run_read_tools_parallel(tools: dict, specs: list[dict], max_workers: int = 4) -> list[dict]:
    """تنفيذ عدة نداءات أدوات قراءة فقط بالتوازي مع الحفاظ على الترتيب.

    tools: قاموس {name: Tool} مثل ToolAgent.tools.
    specs: قائمة {'tool': name, 'args': {...}}.
    يعيد قائمة بنفس الترتيب: {'tool', 'ok', 'result'|'error'}.
    """
    if not enabled():
        raise ParallelAgentsError(
            'التشغيل المتوازي ميزة اختيارية: فعّل LOKY_PARALLEL_AGENTS=1 أولًا.')
    specs = list(specs or [])
    if not specs:
        return []
    if len(specs) > 12:
        raise ParallelAgentsError('الحد الأقصى 12 مهمة فرعية في النداء الواحد.')

    prepared: list[tuple[int, object, dict]] = []
    for i, spec in enumerate(specs):
        if not isinstance(spec, dict):
            raise ParallelAgentsError(f'المهمة #{i + 1} يجب أن تكون dict.')
        name = str(spec.get('tool', '')).strip()
        tool = tools.get(name) if isinstance(tools, dict) else None
        if tool is None:
            raise ParallelAgentsError(f'أداة غير معروفة: {name}')
        if not _is_read_only(tool):
            raise ParallelAgentsError(
                f'التوازي مسموح لأدوات القراءة فقط: {name} مرفوضة.')
        args = spec.get('args') if isinstance(spec.get('args'), dict) else {}
        prepared.append((i, tool, args))

    workers = max(1, min(int(max_workers), len(prepared)))

    def _run(item):
        idx, tool, args = item
        try:
            return idx, {'tool': getattr(tool, 'name', str(idx)), 'ok': True,
                         'result': str(tool.fn(args))[:8000]}
        except Exception as exc:  # noqa: BLE001
            return idx, {'tool': getattr(tool, 'name', str(idx)), 'ok': False,
                         'error': f'{type(exc).__name__}: {str(exc)[:200]}'}

    out: dict[int, dict] = {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for idx, res in pool.map(_run, prepared):
            out[idx] = res
    return [out[i] for i in range(len(prepared))]
