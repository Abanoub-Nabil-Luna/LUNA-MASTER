"""luna_topo_sort_alt — ترتيب طوبولوجي.

ترتيب عقد الرسم الموجه اللا حلقي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import deque


def topo_sort_kahn(nodes, edges):
        "ترتيب طوبولوجي بخان؛ edges: [(قبل, بعد), ...]."
        node_set = list(nodes)
        in_deg = {node: 0 for node in node_set}
        adjacency = {node: [] for node in node_set}
        for before, after in edges:
                if before not in in_deg or after not in in_deg:
                        raise KeyError("edge node unknown")
                adjacency[before].append(after)
                in_deg[after] += 1
        queue = deque(sorted(node for node in node_set if in_deg[node] == 0))
        order = []
        while queue:
                node = queue.popleft()
                order.append(node)
                for neighbor in adjacency[node]:
                        in_deg[neighbor] -= 1
                        if in_deg[neighbor] == 0:
                                queue.append(neighbor)
        if len(order) != len(node_set):
                raise ValueError("cycle detected")
        return order


def has_cycle_directed(nodes, edges):
        "هل الرسم الموجه فيه دورة؟"
        try:
                topo_sort_kahn(nodes, edges)
                return False
        except ValueError:
                return True


def build_adjacency(nodes, edges, directed=True):
        "يبني قاموس الجوار."
        adjacency = {node: [] for node in nodes}
        for a, b in edges:
                adjacency[a].append(b)
                if not directed:
                        adjacency[b].append(a)
        return adjacency


def in_degree_map(nodes, edges):
        "خريطة الدرجات الواردة."
        in_deg = {node: 0 for node in nodes}
        for _, after in edges:
                in_deg[after] += 1
        return in_deg


def topo_levels(nodes, edges):
        "يوزع العقد على مستويات تنفيذ متوازية."
        in_deg = in_degree_map(nodes, edges)
        adjacency = build_adjacency(nodes, edges)
        current = [node for node in nodes if in_deg[node] == 0]
        levels = []
        seen = 0
        while current:
                levels.append(sorted(current))
                seen += len(current)
                nxt = []
                for node in current:
                        for neighbor in adjacency[node]:
                                in_deg[neighbor] -= 1
                                if in_deg[neighbor] == 0:
                                        nxt.append(neighbor)
                current = nxt
        if seen != len(nodes):
                raise ValueError("cycle detected")
        return levels


__all__ = [
        "topo_sort_kahn", "has_cycle_directed", "build_adjacency",
        "in_degree_map", "topo_levels",
]
