# -*- coding: utf-8 -*-
"""مخطط الترتيب الطوبولوجي (S-ADJ) — خطة تنفيذ بلا حلقات.

بعد التأكد من لا-حلقات، نحتاج ترتيب تنفيذ: التبعيات قبل المعتمدة؛
هذا المخطط يعطي Kahn حتميًا (أصغر اسم أولًا)، ومستويات التوازي
للتشغيل المتزامن، ويرفض الرسم الحلقي برسالة تحمل الحلقة نفسها.

العقد:
- الإخراج: ترتيب خطي + مستويات [{level, nodes}] — الأسماء مفروزة.
- الحلقة ⇒ خطأ صريح يذكر أعضاء الحلقة (لا رفض صامت).
- عقدة معرفة تبعياتها لغير المعرّف ⇒ تُعلن unknown ولا تسقط صامتة.
- الرسم الفارغ ⇒ خطأ صريح.
"""
from __future__ import annotations

from typing import Mapping

from modules.core.luna_dependency_cycle_detector import _validate_graph, find_cycle

__all__ = ["TopoError", "topological_order", "parallel_levels"]


class TopoError(ValueError):
    """ترتيب طوبولوجي غير قابل للحساب — رسائل عربية."""


def topological_order(graph: Mapping) -> "list":
    """ترتيب Kahn حتمي: أصغر اسم جاهز أولًا — الحلقة ترفض بالمسار."""
    cleaned = _validate_graph(graph)
    cycle = find_cycle(cleaned)
    if cycle:
        raise TopoError("الرسم يحوي حلقة: " + " → ".join(cycle))
    remaining = {node: set(deps) for node, deps in cleaned.items()}
    order: "list" = []
    while remaining:
        ready = sorted(node for node, deps in remaining.items() if not deps)
        if not ready:
            raise TopoError("تقدم محتمل — حلقة غير مكتشفة")
        for node in ready:
            order.append(node)
            del remaining[node]
        for deps in remaining.values():
            deps.difference_update(ready)
    return order


def parallel_levels(graph: Mapping) -> "list":
    """مستويات التوازي: كل مستوى عقد جاهزة معًا — حتمي."""
    cleaned = _validate_graph(graph)
    cycle = find_cycle(cleaned)
    if cycle:
        raise TopoError("الرسم يحوي حلقة: " + " → ".join(cycle))
    remaining = {node: set(deps) for node, deps in cleaned.items()}
    levels: "list" = []
    while remaining:
        ready = sorted(node for node, deps in remaining.items() if not deps)
        if not ready:
            raise TopoError("تقدم محتمل — حلقة غير مكتشفة")
        levels.append({"level": len(levels), "nodes": ready})
        for node in ready:
            del remaining[node]
        for deps in remaining.values():
            deps.difference_update(ready)
    return levels


def validate_execution(graph: Mapping, proposed: "list") -> "dict":
    """يتحقق من خطة تنفيذ مقترحة: كل تبعية قبل المعتمدة — أخطاء دقيقة."""
    cleaned = _validate_graph(graph)
    order = [str(name).strip() for name in proposed]
    if len(set(order)) != len(order):
        raise TopoError("الخطة تحتوي تكرارًا")
    if set(order) != set(cleaned):
        raise TopoError("الخطة لا تغطي كل العقد")
    position = {node: index for index, node in enumerate(order)}
    violations: "list" = []
    for node, deps in sorted(cleaned.items()):
        for dep in sorted(deps):
            if dep in cleaned and position[dep] > position[node]:
                violations.append(f"{node} قبل تبعيته {dep}")
    return {"valid": not violations, "violations": violations}
