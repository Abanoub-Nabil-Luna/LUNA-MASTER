"""luna_cycle_detect_directed — كشف الدورة الموجهة.

أبيض/رمادي/أسود على رسم موجه. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

WHITE, GRAY, BLACK = 0, 1, 2


def build_directed(nodes, edges):
        "قاموس جوار موجه."
        adjacency = {node: [] for node in nodes}
        for a, b in edges:
                if a not in adjacency or b not in adjacency:
                        raise KeyError("edge node unknown")
                adjacency[a].append(b)
        return adjacency


def find_cycle_directed(nodes, edges):
        "يعيد عقدة في دورة إن وُجدت وإلا None."
        adjacency = build_directed(nodes, edges)
        color = {node: WHITE for node in nodes}

        def dfs(node):
                color[node] = GRAY
                for neighbor in adjacency[node]:
                        if color[neighbor] == GRAY:
                                return neighbor
                        if color[neighbor] == WHITE:
                                found = dfs(neighbor)
                                if found is not None:
                                        return found
                color[node] = BLACK
                return None

        for node in nodes:
                if color[node] == WHITE:
                        found = dfs(node)
                        if found is not None:
                                return found
        return None


def has_cycle(nodes, edges):
        "هل يوجد دورة موجهة؟"
        return find_cycle_directed(nodes, edges) is not None


def is_dag(nodes, edges):
        "هل الرسم لا حلقي موجه؟"
        return not has_cycle(nodes, edges)


def back_edges_count(nodes, edges):
        "عدد الحواف الراجعة (مؤشر دورات)."
        adjacency = build_directed(nodes, edges)
        color = {node: WHITE for node in nodes}
        count = [0]

        def dfs(node):
                color[node] = GRAY
                for neighbor in adjacency[node]:
                        if color[neighbor] == GRAY:
                                count[0] += 1
                        elif color[neighbor] == WHITE:
                                dfs(neighbor)
                color[node] = BLACK

        for node in nodes:
                if color[node] == WHITE:
                        dfs(node)
        return count[0]


__all__ = [
        "find_cycle_directed", "has_cycle", "is_dag",
        "back_edges_count", "build_directed", "WHITE", "GRAY", "BLACK",
]
