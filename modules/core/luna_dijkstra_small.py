"""luna_dijkstra_small — دايكسترا مبسّط.

أقصر مسار بأوزان غير سالبة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
import heapq


def _check_graph(graph):
        "يتحقق من صحة الشكل والأوزان."
        if not isinstance(graph, dict):
                raise ValueError("graph must be a dict")
        for node, edges in graph.items():
                if not isinstance(edges, dict):
                        raise ValueError("edges must be a dict")
                for other, weight in edges.items():
                        if weight < 0:
                                raise ValueError("negative weights not supported")


def dijkstra_distances(graph, source):
        "أقصر مسافة من المصدر لكل عقدة."
        _check_graph(graph)
        if source not in graph:
                raise KeyError("unknown source")
        distances = {node: float("inf") for node in graph}
        distances[source] = 0
        heap = [(0, source)]
        settled = set()
        while heap:
                distance, node = heapq.heappop(heap)
                if node in settled:
                        continue
                settled.add(node)
                for other, weight in graph[node].items():
                        candidate = distance + weight
                        if candidate < distances.get(other, float("inf")):
                                distances[other] = candidate
                                heapq.heappush(heap, (candidate, other))
        return distances


def dijkstra_path(graph, source, target):
        "أقصر مسار كقائمة عقد أو None."
        _check_graph(graph)
        if source not in graph or target not in graph:
                raise KeyError("unknown node")
        previous = {source: None}
        distances = {source: 0}
        heap = [(0, source)]
        settled = set()
        while heap:
                distance, node = heapq.heappop(heap)
                if node in settled:
                        continue
                settled.add(node)
                if node == target:
                        break
                for other, weight in graph[node].items():
                        candidate = distance + weight
                        if other not in distances or candidate < distances[other]:
                                distances[other] = candidate
                                previous[other] = node
                                heapq.heappush(heap, (candidate, other))
        if target not in distances:
                return None
        path = []
        node = target
        while node is not None:
                path.append(node)
                node = previous[node]
        path.reverse()
        return path


def reachable_nodes(graph, source):
        "العقد القابلة للوصول من المصدر."
        distances = dijkstra_distances(graph, source)
        return sorted(node for node, d in distances.items() if d != float("inf"))


def graph_diameter_small(graph):
        "أكبر مسافة بين زوج متماسك (للرسوم الصغيرة)."
        _check_graph(graph)
        best = 0
        for source in graph:
                distances = dijkstra_distances(graph, source)
                for distance in distances.values():
                        if distance != float("inf"):
                                best = max(best, distance)
        return best


__all__ = [
        "dijkstra_distances", "dijkstra_path",
        "reachable_nodes", "graph_diameter_small",
]
