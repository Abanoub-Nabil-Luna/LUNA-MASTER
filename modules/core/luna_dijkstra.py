"""luna_dijkstra — أقصر مسار في رسم موزون.

ديكسترا ببساطة على قواميس الجوار. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def validate_graph(graph):
    "يتحقق من بنية الرسم."
    if not isinstance(graph, dict):
        raise ValueError("graph must be a dict")
    for node, edges in graph.items():
        if not isinstance(edges, dict):
            raise ValueError("edges must be dict at " + str(node))
        for neighbor, weight in edges.items():
            weight = float(weight)
            if weight < 0:
                raise ValueError("negative weight: " + str(weight))
    return graph


def dijkstra(graph, source, target=None):
    "أقصر مسافات من مصدر (ومسار اختياري)."
    validate_graph(graph)
    if source not in graph:
        raise ValueError("unknown source: " + str(source))
    distances = {node: float("inf") for node in graph}
    previous = {node: None for node in graph}
    distances[source] = 0
    visited = set()
    while True:
        candidates = [(d, n) for n, d in distances.items()
                      if n not in visited and d != float("inf")]
        if not candidates:
            break
        current_distance, current = min(candidates)
        visited.add(current)
        if target is not None and current == target:
            break
        for neighbor, weight in graph[current].items():
            if neighbor not in distances:
                distances[neighbor] = float("inf")
                previous[neighbor] = None
            candidate = current_distance + float(weight)
            if candidate < distances[neighbor]:
                distances[neighbor] = candidate
                previous[neighbor] = current
    return distances, previous


def shortest_path(graph, source, target):
    "يرجع (المسافة، قائمة العقد) أو None."
    distances, previous = dijkstra(graph, source, target)
    if distances.get(target, float("inf")) == float("inf"):
        return None
    path = []
    node = target
    while node is not None:
        path.append(node)
        node = previous[node]
    path.reverse()
    return distances[target], path


def reachable(graph, source):
    "العقد الممكنة الوصول."
    distances, _ = dijkstra(graph, source)
    return sorted(node for node, d in distances.items()
                  if d != float("inf"))


def eccentricity(graph, source):
    "أبعد مسافة من مصدر."
    distances, _ = dijkstra(graph, source)
    finite = [d for d in distances.values() if d != float("inf")]
    if not finite:
        raise ValueError("unreachable graph")
    return max(finite)


def graph_diameter(graph):
    "أقصى اختصار في الرسم المتصل."
    validate_graph(graph)
    best = 0
    for node in graph:
        best = max(best, eccentricity(graph, node))
    return best


def path_cost(graph, path):
    "تكلفة مسار محدد."
    if len(path) < 2:
        return 0
    total = 0
    for a, b in zip(path, path[1:]):
        if a not in graph or b not in graph.get(a, {}):
            raise ValueError("invalid edge: " + str(a) + "->" + str(b))
        total += float(graph[a][b])
    return total


def all_pairs_matrix(graph):
    "مصفوفة مسافات لكل الأزواج."
    validate_graph(graph)
    nodes = sorted(graph)
    matrix = {}
    for source in nodes:
        distances, _ = dijkstra(graph, source)
        matrix[source] = {node: distances[node] for node in nodes}
    return matrix


def bellman_ford(graph, source):
    "بلمان-فورد (يدعم أوزانًا سالبة)."
    if not isinstance(graph, dict):
        raise ValueError("graph must be dict")
    nodes = set(graph)
    for edges in graph.values():
        nodes.update(edges)
    distances = {node: float("inf") for node in nodes}
    previous = {node: None for node in nodes}
    distances[source] = 0
    edges = [(a, b, float(w)) for a, nbrs in graph.items()
             for b, w in nbrs.items()]
    for _ in range(len(nodes) - 1):
        changed = False
        for a, b, w in edges:
            if distances[a] + w < distances[b]:
                distances[b] = distances[a] + w
                previous[b] = a
                changed = True
        if not changed:
            break
    for a, b, w in edges:
        if distances[a] + w < distances[b]:
            raise ValueError("negative cycle detected")
    return distances, previous


__all__ = [
    "validate_graph", "dijkstra", "shortest_path", "reachable",
    "eccentricity", "graph_diameter", "path_cost", "all_pairs_matrix",
    "bellman_ford",
]
