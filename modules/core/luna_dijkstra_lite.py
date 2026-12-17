"""luna_dijkstra_lite — ديكسترا مصغر.

أقصر مسار من مصدر بأوزان موجبة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
import heapq


def dijkstra(graph, source):
        "أقصر مسافات من المصدر؛ graph: {عقدة: [(جار, وزن), ...]}."
        if source not in graph:
                raise KeyError("source not in graph")
        distances = {node: float("inf") for node in graph}
        distances[source] = 0
        heap = [(0, source)]
        while heap:
                current, node = heapq.heappop(heap)
                if current > distances[node]:
                        continue
                for neighbor, weight in graph[node]:
                    if weight < 0:
                            raise ValueError("negative weight")
                    candidate = current + weight
                    if candidate < distances[neighbor]:
                            distances[neighbor] = candidate
                            heapq.heappush(heap, (candidate, neighbor))
        return distances


def shortest_path(graph, source, target):
        "المسافة والمسار نفسه."
        if source not in graph or target not in graph:
                raise KeyError("missing node")
        distances = {node: float("inf") for node in graph}
        previous = {node: None for node in graph}
        distances[source] = 0
        heap = [(0, source)]
        while heap:
                current, node = heapq.heappop(heap)
                if current > distances[node]:
                        continue
                for neighbor, weight in graph[node]:
                        candidate = current + weight
                        if candidate < distances[neighbor]:
                                distances[neighbor] = candidate
                                previous[neighbor] = node
                                heapq.heappush(heap, (candidate, neighbor))
        if distances[target] == float("inf"):
                return None, []
        path = []
        node = target
        while node is not None:
                path.append(node)
                node = previous[node]
        path.reverse()
        return distances[target], path


def reachable_nodes(graph, source):
        "العقد الممكنة الوصول لها."
        distances = dijkstra(graph, source)
        return {node for node, dist in distances.items() if dist < float("inf")}


def eccentricity(graph, source):
        "أبعد مسافة من المصدر، أو inf."
        distances = dijkstra(graph, source)
        finite = [dist for dist in distances.values() if dist < float("inf")]
        return max(finite) if finite else float("inf")


__all__ = ["dijkstra", "shortest_path", "reachable_nodes", "eccentricity"]
