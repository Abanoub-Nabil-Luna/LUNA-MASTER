"""luna_floyd_warshall_lite — فلويد وارشال.

كل الأزواج أقصر مسار. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

INF = float("inf")


def floyd_warshall(nodes, edges):
        "مصفوفة أقصر مسافات؛ edges: [(أ, ب, وزن), ...]."
        index = {node: i for i, node in enumerate(nodes)}
        n = len(nodes)
        dist = [[INF] * n for _ in range(n)]
        for i in range(n):
                dist[i][i] = 0
        for a, b, weight in edges:
                if a not in index or b not in index:
                        raise KeyError("edge node unknown")
                i, j = index[a], index[b]
                if weight < dist[i][j]:
                        dist[i][j] = weight
        for k in range(n):
                for i in range(n):
                        for j in range(n):
                                if dist[i][k] + dist[k][j] < dist[i][j]:
                                        dist[i][j] = dist[i][k] + dist[k][j]
        return nodes, dist


def has_negative_cycle(nodes, edges):
        "هل توجد دورة سالبة؟"
        _, dist = floyd_warshall(nodes, edges)
        return any(dist[i][i] < 0 for i in range(len(nodes)))


def pair_distance(nodes, dist, a, b):
        "مسافة زوج من المصفوفة."
        index = {node: i for i, node in enumerate(nodes)}
        if a not in index or b not in index:
                raise KeyError("unknown node")
        return dist[index[a]][index[b]]


def graph_diameter(nodes, dist):
        "قطر الرسم (أبعد مسافة منتهية)."
        finite = [dist[i][j] for i in range(len(nodes)) for j in range(len(nodes)) if dist[i][j] < INF]
        return max(finite) if finite else 0


def center_node(nodes, dist):
        "العقدة بأصغر أقصى مسافة."
        best_node = None
        best_ecc = INF
        for i, node in enumerate(nodes):
                finite = [dist[i][j] for j in range(len(nodes)) if dist[i][j] < INF]
                ecc = max(finite) if finite else INF
                if ecc < best_ecc:
                        best_ecc = ecc
                        best_node = node
        return best_node


__all__ = [
        "floyd_warshall", "has_negative_cycle", "pair_distance",
        "graph_diameter", "center_node", "INF",
]
