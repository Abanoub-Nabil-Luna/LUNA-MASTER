"""luna_bipartite_check — فحص الثنائية.

هل الرسم قابل للتلويح بلونين؟ مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import deque


def build_undirected(nodes, edges):
        "يبني قاموس جوار غير موجه."
        adjacency = {node: set() for node in nodes}
        for a, b in edges:
                if a == b:
                        raise ValueError("self loop")
                adjacency[a].add(b)
                adjacency[b].add(a)
        return adjacency


def is_bipartite(nodes, edges):
        "هل الرسم ثنائي التجزئة؟ يعيد (نعم, التقسيم)."
        adjacency = build_undirected(nodes, edges)
        color = {}
        for start in nodes:
                if start in color:
                        continue
                color[start] = 0
                queue = deque([start])
                while queue:
                        node = queue.popleft()
                        for neighbor in adjacency[node]:
                                if neighbor not in color:
                                        color[neighbor] = 1 - color[node]
                                        queue.append(neighbor)
                                elif color[neighbor] == color[node]:
                                        return False, None
        groups = {0: [], 1: []}
        for node in sorted(nodes):
                groups[color[node]].append(node)
        return True, groups


def max_bipartite_matching(nodes, edges):
        "أكبر تطابق ثنائي بالجشع المتكرر (تقريبي بسيط)."
        adjacency = build_undirected(nodes, edges)
        groups_ok, groups = is_bipartite(nodes, edges)
        if not groups_ok:
                return 0
        used = set()
        count = 0
        for left in groups.get(0, []):
                for neighbor in sorted(adjacency[left]):
                        if neighbor not in used:
                                used.add(neighbor)
                                count += 1
                                break
        return count


def odd_cycle_exists(nodes, edges):
        "هل توجد دورة فردية؟"
        ok, _ = is_bipartite(nodes, edges)
        return not ok


__all__ = [
        "build_undirected", "is_bipartite", "max_bipartite_matching",
        "odd_cycle_exists",
]
