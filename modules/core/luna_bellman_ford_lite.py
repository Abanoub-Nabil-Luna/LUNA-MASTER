"""luna_bellman_ford_lite — بلمان فورد.

أقصر مسار مع أوزان سالبة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

INF = float("inf")


def bellman_ford(nodes, edges, source):
        "مسافات من المصدر؛ يعيد (مسافات, فيهل دورة سالبة)."
        if source not in nodes:
                raise KeyError("source unknown")
        dist = {node: INF for node in nodes}
        dist[source] = 0
        for _ in range(len(nodes) - 1):
            changed = False
            for a, b, weight in edges:
                if a not in dist or b not in dist:
                        raise KeyError("edge node unknown")
                if dist[a] < INF and dist[a] + weight < dist[b]:
                        dist[b] = dist[a] + weight
                        changed = True
            if not changed:
                break
        for a, b, weight in edges:
                if dist[a] < INF and dist[a] + weight < dist[b]:
                        return dist, True
        return dist, False


def shortest_path_exists(nodes, edges, source, target):
        "هل يوجد مسار من المصدر للهدف؟"
        dist, negative = bellman_ford(nodes, edges, source)
        if negative:
                raise ValueError("negative cycle")
        return dist[target] < INF


def relaxable_after_cycle(nodes, edges, source):
        "العقد المتأثرة بدورة سالبة."
        dist, negative = bellman_ford(nodes, edges, source)
        affected = set()
        if negative:
            for a, b, weight in edges:
                if dist[a] < INF and dist[a] + weight < dist[b]:
                        affected.add(b)
        return sorted(affected)


def edge_weight_sum(edges):
        "مجموع الأوزان."
        return sum(weight for _, _, weight in edges)


__all__ = [
        "bellman_ford", "shortest_path_exists", "relaxable_after_cycle",
        "edge_weight_sum", "INF",
]
