"""luna_topological — ترتيب طوبولوجي ودورات.

كان وDFS على رسوم موجهة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def in_degrees(graph):
    "درجات الدخول لكل عقدة."
    degrees = {node: 0 for node in graph}
    for edges in graph.values():
        for neighbor in edges:
            degrees[neighbor] = degrees.get(neighbor, 0) + 1
    return degrees


def topological_sort(graph):
    "كان للترتيب الطوبولوجي."
    if not isinstance(graph, dict):
        raise ValueError("graph must be dict")
    degrees = in_degrees(graph)
    ready = sorted([node for node, degree in degrees.items() if degree == 0])
    order = []
    while ready:
        node = ready.pop(0)
        order.append(node)
        for neighbor in sorted(graph.get(node, {})):
            degrees[neighbor] -= 1
            if degrees[neighbor] == 0:
                ready.append(neighbor)
        ready.sort()
    if len(order) != len(degrees):
        raise ValueError("cycle detected")
    return order


def has_cycle(graph):
    "هل يحتوي الرسم دورة؟"
    try:
        topological_sort(graph)
        return False
    except ValueError:
        return True


def dfs_order(graph, start, visited=None):
    "ترتيب عمق أول."
    if visited is None:
        visited = set()
    if start not in graph:
        raise ValueError("unknown node: " + str(start))
    order = []
    stack = [start]
    while stack:
        node = stack.pop()
        if node in visited:
            continue
        visited.add(node)
        order.append(node)
        for neighbor in sorted(graph.get(node, {}), reverse=True):
            if neighbor not in visited:
                stack.append(neighbor)
    return order


def connected_components(graph):
    "مكونات متصلة (لا مباشر)."
    undirected = {}
    for node, edges in graph.items():
        undirected.setdefault(node, set())
        for neighbor in edges:
            undirected.setdefault(neighbor, set())
            undirected[node].add(neighbor)
            undirected[neighbor].add(node)
    seen = set()
    components = []
    for node in sorted(undirected):
        if node in seen:
            continue
        component = dfs_order({k: list(v) for k, v in undirected.items()}, node)
        seen.update(component)
        components.append(sorted(component))
    return components


def dependencies_of(graph, node):
    "كل التبعيات المتعدية."
    if node not in graph:
        raise ValueError("unknown node: " + str(node))
    deps = set()
    stack = list(graph[node])
    while stack:
        current = stack.pop()
        if current in deps:
            continue
        deps.add(current)
        stack.extend(graph.get(current, {}))
    return sorted(deps)


def levels_of(graph):
    "مستويات التنفيذ المتوازي."
    order = topological_sort(graph)
    degrees = in_degrees(graph)
    levels = {}
    for node in order:
        parent_level = 0
        for source, edges in graph.items():
            if node in edges:
                parent_level = max(parent_level, levels.get(source, 0))
        levels[node] = parent_level + (1 if degrees[node] > 0 or parent_level else 0)
        if degrees[node] == 0:
            levels[node] = 0
    return levels


__all__ = [
    "in_degrees", "topological_sort", "has_cycle", "dfs_order",
    "connected_components", "dependencies_of", "levels_of",
]
