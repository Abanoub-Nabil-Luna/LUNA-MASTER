"""luna_cycle_detect — كشف الدورات.

دورات في رسوم موجّهة وغير موجّهة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def has_cycle_directed(graph):
        "هل للرسم الموجّه دورة؟"
        if not isinstance(graph, dict):
                raise ValueError("graph must be a dict")
        WHITE, GRAY, BLACK = 0, 1, 2
        color = {node: WHITE for node in graph}

        def visit(node):
                color[node] = GRAY
                for other in graph[node]:
                        if other not in color:
                                continue
                        if color[other] == GRAY:
                                return True
                        if color[other] == WHITE and visit(other):
                                return True
                color[node] = BLACK
                return False

        return any(color[node] == WHITE and visit(node) for node in graph)


def find_cycle_directed(graph):
        "أول دورة كقائمة عقد أو None."
        if not isinstance(graph, dict):
                raise ValueError("graph must be a dict")
        WHITE, GRAY, BLACK = 0, 1, 2
        color = {node: WHITE for node in graph}
        parent = {}

        def visit(node):
                color[node] = GRAY
                for other in graph[node]:
                        if other not in color:
                                continue
                        if color[other] == GRAY:
                                cycle = [other, node]
                                walker = parent.get(node)
                                while walker is not None and walker != other:
                                        cycle.append(walker)
                                        walker = parent.get(walker)
                                cycle.reverse()
                                return cycle
                        if color[other] == WHITE:
                                parent[other] = node
                                found = visit(other)
                                if found:
                                        return found
                color[node] = BLACK
                return None

        for node in graph:
                if color[node] == WHITE:
                        found = visit(node)
                        if found:
                                return found
        return None


def has_cycle_undirected(graph):
        "هل للرسم غير الموجّه دورة (قاموس جيران)؟"
        if not isinstance(graph, dict):
                raise ValueError("graph must be a dict")
        visited = set()

        for start in graph:
                if start in visited:
                        continue
                stack = [(start, None)]
                while stack:
                        node, came_from = stack.pop()
                        if node in visited:
                                continue
                        visited.add(node)
                        for other in graph[node]:
                                if other == came_from:
                                        continue
                                if other in visited:
                                        return True
                                stack.append((other, node))
        return False


def count_cycles_edges(graph):
        "عدد الحواف الزائدة عن شجرة (للرسم غير الموجّه)."
        if not isinstance(graph, dict):
                raise ValueError("graph must be a dict")
        node_count = len(graph)
        edge_count = sum(len(edges) for edges in graph.values()) // 2
        return edge_count - (node_count - 1) if edge_count >= node_count else 0


__all__ = [
        "has_cycle_directed", "find_cycle_directed",
        "has_cycle_undirected", "count_cycles_edges",
]
