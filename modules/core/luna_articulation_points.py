"""luna_articulation_points — نقاط القطع.

عقد إزالتها تُقطع الرسم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def build_adj(nodes, edges):
        "قاموس جوار غير موجه."
        adjacency = {node: [] for node in nodes}
        for a, b in edges:
                adjacency[a].append(b)
                adjacency[b].append(a)
        return adjacency


def articulation_points(nodes, edges):
        "العقد القطعية بخوارزمية ترجان."
        adjacency = build_adj(nodes, edges)
        disc = {}
        low = {}
        parent = {}
        points = set()
        timer = [0]

        def dfs(node):
                disc[node] = low[node] = timer[0]
                timer[0] += 1
                children = 0
                for neighbor in adjacency[node]:
                        if neighbor not in disc:
                                children += 1
                                parent[neighbor] = node
                                dfs(neighbor)
                                low[node] = min(low[node], low[neighbor])
                                if parent.get(node) is None and children > 1:
                                        points.add(node)
                                if parent.get(node) is not None and low[neighbor] >= disc[node]:
                                        points.add(node)
                        elif neighbor != parent.get(node):
                                low[node] = min(low[node], disc[neighbor])

        for node in nodes:
                if node not in disc:
                        parent[node] = None
                        dfs(node)
        return sorted(points)


def bridges(nodes, edges):
        "الحواف الجسرية."
        adjacency = build_adj(nodes, edges)
        disc = {}
        low = {}
        parent = {}
        result = []
        timer = [0]

        def dfs(node):
                disc[node] = low[node] = timer[0]
                timer[0] += 1
                for neighbor in adjacency[node]:
                        if neighbor not in disc:
                                parent[neighbor] = node
                                dfs(neighbor)
                                low[node] = min(low[node], low[neighbor])
                                if low[neighbor] > disc[node]:
                                        result.append(tuple(sorted((node, neighbor))))
                        elif neighbor != parent.get(node):
                                low[node] = min(low[node], disc[neighbor])

        for node in nodes:
                if node not in disc:
                        parent[node] = None
                        dfs(node)
        return sorted(result)


def removal_splits(nodes, edges, node):
        "هل إزالة عقدة تقطع الرسم؟"
        remaining = [n for n in nodes if n != node]
        kept = [e for e in edges if node not in e]
        adjacency = build_adj(remaining, kept)
        if not remaining:
                return False
        seen = set()
        stack = [remaining[0]]
        seen.add(remaining[0])
        while stack:
                current = stack.pop()
                for neighbor in adjacency[current]:
                        if neighbor not in seen:
                                seen.add(neighbor)
                                stack.append(neighbor)
        return len(seen) != len(remaining)


__all__ = [
        "articulation_points", "bridges", "removal_splits", "build_adj",
]
