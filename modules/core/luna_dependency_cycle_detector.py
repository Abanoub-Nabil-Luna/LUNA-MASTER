# -*- coding: utf-8 -*-
"""كاشف حلقات التبعيات (S-ADJ) — DFS ملوّن حتمي.

الوحدات والوظائف تعتمد على بعضها؛ الحلقة تعني جمودًا. هذا الكاشف
يمر على رسم التبعيات بـ DFS ملوّن (أبيض/رمادي/أسود) ويعيد أول حلقة
بمسارها الكامل — ترتيب حتمي بمفاتيح مفروزة، وبلا I/O وبلا استدعاء خارجي.

العقد:
- الرسم: {عقدة: [تبعيات]} — عقدة بلا مفتاح = بلا تبعيات (تُقبل).
- تبعية لعقدة غير معرفة تُعلن في unknown (لا فشل كامل).
- الحلقة تُعاد كسلسلة عقدة → تبعية → ... → عقدة.
- عقد فارغة ⇒ خطأ صريح؛ الأسماء الفارغة مرفوضة.
"""
from __future__ import annotations

from typing import Mapping

__all__ = ["GraphError", "find_cycle", "has_cycle", "reachable_from"]

WHITE, GRAY, BLACK = 0, 1, 2


class GraphError(ValueError):
    """رسم تبعيات غير صالح — رسائل عربية."""


def _validate_graph(graph: Mapping) -> "dict":
    if not isinstance(graph, Mapping):
        raise GraphError("الرسم ليس خريطة")
    cleaned: "dict" = {}
    for node, deps in graph.items():
        name = str(node).strip()
        if not name:
            raise GraphError("عقدة بلا اسم")
        if isinstance(deps, str):
            deps = [deps]
        if not isinstance(deps, (list, tuple)):
            raise GraphError(f"تبعيات {name} ليست قائمة")
        cleaned_deps = tuple(str(d).strip() for d in deps if str(d).strip())
        cleaned[name] = cleaned_deps
    if not cleaned:
        raise GraphError("الرسم فارغ")
    return cleaned


def find_cycle(graph: Mapping) -> "list":
    """يعيد أول حلقة بمسارها أو قائمة فارغة — DFS ملوّن حتمي."""
    cleaned = _validate_graph(graph)
    color: "dict" = {node: WHITE for node in cleaned}
    parent: "dict" = {}
    cycle: "list" = []

    def visit(node: str) -> None:
        if cycle:
            return
        color[node] = GRAY
        for dep in sorted(cleaned.get(node, ())):
            if cycle:
                return
            if dep not in cleaned:
                continue  # تبعية مجهولة تُعلن في reachable_from لا هنا
            if color[dep] == GRAY:
                # حلقة: من dep عائدًا إلى node
                path = [node]
                cursor = node
                while cursor != dep:
                    cursor = parent[cursor]
                    path.append(cursor)
                path.reverse()
                path.append(path[0])
                cycle.extend(path)
                return
            if color[dep] == WHITE:
                parent[dep] = node
                visit(dep)
        color[node] = BLACK

    for node in sorted(cleaned):
        if color[node] == WHITE and not cycle:
            visit(node)
    return cycle


def has_cycle(graph: Mapping) -> bool:
    return bool(find_cycle(graph))


def reachable_from(graph: Mapping, start: str) -> "dict":
    """مجموعة الوصول من عقدة + التبعيات المجهولة — حتمي مفروز."""
    cleaned = _validate_graph(graph)
    if start not in cleaned:
        raise GraphError(f"عقدة البداية غير موجودة: {start!r}")
    visited: "set" = set()
    unknown: "set" = set()
    stack = [start]
    while stack:
        node = stack.pop()
        for dep in sorted(cleaned.get(node, ())):
            if dep not in cleaned:
                unknown.add(dep)
                continue
            if dep not in visited:
                visited.add(dep)
                stack.append(dep)
    return {"reachable": sorted(visited), "unknown": sorted(unknown)}
