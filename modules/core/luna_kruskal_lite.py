"""luna_kruskal_lite — كروسكال مصغر.

شجرة الامتداد الدنيا بـ DSU. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class DisjointSet:
        "مجموعات متفرقة مع ضغط المسار."

        def __init__(self, items):
                self.parent = {item: item for item in items}
                self.rank = {item: 0 for item in items}

        def find(self, item):
                "جذر المجموعة."
                if item not in self.parent:
                        raise KeyError("unknown item")
                while self.parent[item] != item:
                        self.parent[item] = self.parent[self.parent[item]]
                        item = self.parent[item]
                return item

        def union(self, a, b):
                "يدمج مجموعتين؛ يعيد True إن دُمجا."
                root_a = self.find(a)
                root_b = self.find(b)
                if root_a == root_b:
                        return False
                if self.rank[root_a] < self.rank[root_b]:
                        root_a, root_b = root_b, root_a
                self.parent[root_b] = root_a
                if self.rank[root_a] == self.rank[root_b]:
                        self.rank[root_a] += 1
                return True


def kruskal_mst(nodes, edges):
        "شجرة الامتداد الدنيا؛ edges: [(أ, ب, وزن), ...]."
        dsu = DisjointSet(nodes)
        picked = []
        total = 0
        for a, b, weight in sorted(edges, key=lambda edge: edge[2]):
                if dsu.union(a, b):
                        picked.append((a, b, weight))
                        total += weight
        return picked, total


def mst_is_spanning(nodes, picked):
        "هل تغطي الحواف كل العقد؟"
        if not nodes:
                return True
        return len(picked) == len(nodes) - 1


def total_edge_weight(edges):
        "مجموع أوزان حواف."
        return sum(weight for _, _, weight in edges)


def component_edges_needed(nodes, edges):
        "عدد الحواف في الغابة الدنيا (عقد - مكونات)."
        dsu = DisjointSet(nodes)
        components = len(nodes)
        for a, b, _weight in edges:
                if dsu.union(a, b):
                        components -= 1
        return len(nodes) - components


__all__ = [
        "DisjointSet", "kruskal_mst", "mst_is_spanning",
        "total_edge_weight", "component_edges_needed",
]
