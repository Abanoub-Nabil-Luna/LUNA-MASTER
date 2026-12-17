"""luna_bipartite_check — فحص الثنائية.

تلوين برسمين وفصل الفريقين. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import deque


def is_bipartite(graph):
        "هل الرسم قابل للتلوين بلونين؟"
        if not isinstance(graph, dict):
                raise ValueError("graph must be a dict")
        color = {}
        for start in graph:
                if start in color:
                        continue
                color[start] = 0
                queue = deque([start])
                while queue:
                        node = queue.popleft()
                        for other in graph[node]:
                                if other not in color:
                                        color[other] = 1 - color[node]
                                        queue.append(other)
                                elif color[other] == color[node]:
                                        return False
        return True


def two_coloring(graph):
        "تلوين فعلي قاموس عقدة→لون، أو None."
        if not isinstance(graph, dict):
                raise ValueError("graph must be a dict")
        color = {}
        for start in graph:
                if start in color:
                        continue
                color[start] = 0
                queue = deque([start])
                while queue:
                        node = queue.popleft()
                        for other in graph[node]:
                                if other not in color:
                                        color[other] = 1 - color[node]
                                        queue.append(other)
        for node in graph:
                for other in graph[node]:
                        if color[node] == color.get(other, color[node]):
                                return None
        return color


def connected_components(graph):
        "عدد المكونات المترابطة."
        if not isinstance(graph, dict):
                raise ValueError("graph must be a dict")
        seen = set()
        components = 0
        for start in graph:
                if start in seen:
                        continue
                components += 1
                queue = deque([start])
                seen.add(start)
                while queue:
                        node = queue.popleft()
                        for other in graph[node]:
                                if other not in seen:
                                        seen.add(other)
                                        queue.append(other)
        return components


def component_sizes(graph):
        "أحجام المكونات مرتبة تنازليًا."
        if not isinstance(graph, dict):
                raise ValueError("graph must be a dict")
        seen = set()
        sizes = []
        for start in graph:
                if start in seen:
                        continue
                size = 0
                queue = deque([start])
                seen.add(start)
                while queue:
                        node = queue.popleft()
                        size += 1
                        for other in graph[node]:
                                if other not in seen:
                                        seen.add(other)
                                        queue.append(other)
                sizes.append(size)
        return sorted(sizes, reverse=True)


__all__ = [
        "is_bipartite", "two_coloring",
        "connected_components", "component_sizes",
]
