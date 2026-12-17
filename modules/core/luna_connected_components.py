"""luna_connected_components — المكونات المتصلة.

عزل مكونات الرسم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import deque


def connected_components(nodes, edges):
        "قائمة المكونات، كل مكوّن قائمة مرتبة."
        adjacency = {node: set() for node in nodes}
        for a, b in edges:
                adjacency[a].add(b)
                adjacency[b].add(a)
        seen = set()
        components = []
        for start in nodes:
                if start in seen:
                        continue
                component = []
                queue = deque([start])
                seen.add(start)
                while queue:
                        node = queue.popleft()
                        component.append(node)
                        for neighbor in adjacency[node]:
                                if neighbor not in seen:
                                        seen.add(neighbor)
                                        queue.append(neighbor)
                components.append(sorted(component))
        return components


def component_count(nodes, edges):
        "عدد المكونات."
        return len(connected_components(nodes, edges))


def is_connected(nodes, edges):
        "هل الرسم متصل ككل؟"
        if not nodes:
                return True
        return component_count(nodes, edges) == 1


def component_of(nodes, edges, target):
        "المكوّن الذي يحتوي العقدة."
        for component in connected_components(nodes, edges):
                if target in component:
                        return component
        raise KeyError("node unknown")


def component_sizes(nodes, edges):
        "أحجام المكونات تنازليًا."
        sizes = [len(component) for component in connected_components(nodes, edges)]
        return sorted(sizes, reverse=True)


__all__ = [
        "connected_components", "component_count", "is_connected",
        "component_of", "component_sizes",
]
