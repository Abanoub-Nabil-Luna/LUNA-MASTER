"""luna_prim_lite — بريم مصغر.

شجرة الامتداد الدنيا بكومة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
import heapq


def build_weighted(nodes, edges):
        "قاموس جوار موزون غير موجه."
        adjacency = {node: [] for node in nodes}
        for a, b, weight in edges:
                adjacency[a].append((b, weight))
                adjacency[b].append((a, weight))
        return adjacency


def prim_mst(nodes, edges, start=None):
        "شجرة الامتداد الدنيا من عقدة بداية."
        if not nodes:
                return [], 0
        adjacency = build_weighted(nodes, edges)
        start = start if start is not None else sorted(nodes)[0]
        if start not in adjacency:
                raise KeyError("start unknown")
        visited = {start}
        heap = []
        for neighbor, weight in adjacency[start]:
                heapq.heappush(heap, (weight, start, neighbor))
        picked = []
        total = 0
        while heap and len(visited) < len(nodes):
                weight, a, b = heapq.heappop(heap)
                if b in visited:
                        continue
                visited.add(b)
                picked.append((a, b, weight))
                total += weight
                for neighbor, w in adjacency[b]:
                        if neighbor not in visited:
                                heapq.heappush(heap, (w, b, neighbor))
        return picked, total


def mst_total_weight(nodes, edges):
        "مجموع وزن الشجرة الدنيا."
        return prim_mst(nodes, edges)[1]


def is_forest_complete(nodes, picked):
        "هل الشجرة تغطي كل العقد؟"
        return len(picked) == max(len(nodes) - 1, 0)


def cheapest_edge(edges):
        "أرخص حافة."
        if not edges:
                return None
        return min(edges, key=lambda edge: edge[2])


__all__ = [
        "build_weighted", "prim_mst", "mst_total_weight",
        "is_forest_complete", "cheapest_edge",
]
