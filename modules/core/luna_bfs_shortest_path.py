"""luna_bfs_shortest_path — أقصر مسار في رسوم غير موجهة بالأوزان المتساوية.

BFS مع استرجاع المسار والمسافات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def bfs_distances(adjacency, start):
    "مسافات BFS من عقدة بداية."
    if start not in adjacency:
        raise ValueError("start not in graph: " + str(start))
    distances = {start: 0}
    queue = [start]
    head = 0
    while head < len(queue):
        node = queue[head]
        head += 1
        for neighbor in adjacency.get(node, []):
            if neighbor not in distances:
                distances[neighbor] = distances[node] + 1
                queue.append(neighbor)
    return distances


def shortest_path(adjacency, start, goal):
    "أقصر مسار كقائمة عقد أو None."
    if start not in adjacency:
        raise ValueError("start not in graph: " + str(start))
    if goal not in adjacency:
        raise ValueError("goal not in graph: " + str(goal))
    if start == goal:
        return [start]
    parent = {start: None}
    queue = [start]
    head = 0
    while head < len(queue):
        node = queue[head]
        head += 1
        for neighbor in adjacency.get(node, []):
            if neighbor not in parent:
                parent[neighbor] = node
                if neighbor == goal:
                    path = [goal]
                    while parent[path[-1]] is not None:
                        path.append(parent[path[-1]])
                    path.reverse()
                    return path
                queue.append(neighbor)
    return None


def path_length(adjacency, start, goal):
    "طول أقصر مسار (عدد الحواف) أو None."
    path = shortest_path(adjacency, start, goal)
    if path is None:
        return None
    return len(path) - 1


def connected_components(adjacency):
    "مكونات الرسم غير الموجه."
    adjacency = {k: list(v) for k, v in adjacency.items()}
    for node, neighbors in list(adjacency.items()):
        for neighbor in neighbors:
            adjacency.setdefault(neighbor, [])
            if node not in adjacency[neighbor]:
                adjacency[neighbor].append(node)
        adjacency[node] = list(neighbors)
    visited = set()
    components = []
    for node in sorted(adjacency, key=str):
        if node in visited:
            continue
        component = set([node])
        queue = [node]
        visited.add(node)
        while queue:
            current = queue.pop(0)
            for neighbor in adjacency.get(current, []):
                if neighbor not in visited:
                    visited.add(neighbor)
                    component.add(neighbor)
                    queue.append(neighbor)
        components.append(sorted(component, key=str))
    return components


def is_connected(adjacency):
    "هل الرسم متصل؟"
    if not adjacency:
        return True
    components = connected_components(adjacency)
    return len(components) == 1


def eccentricity(adjacency, node):
    "أبعد مسافة من عقدة."
    distances = bfs_distances(adjacency, node)
    return max(distances.values())


def radius_diameter(adjacency):
    "نصف قطر وقطر الرسم."
    if not adjacency:
        raise ValueError("empty graph")
    eccentricities = [eccentricity(adjacency, node) for node in adjacency]
    return min(eccentricities), max(eccentricities)


def degree_centrality(adjacency):
    "مركزية الدرجة لكل عقدة 0..1."
    n = len(adjacency)
    if n <= 1:
        return {node: 0.0 for node in adjacency}
    out = {}
    for node in adjacency:
        degree = len(set(adjacency[node]))
        out[node] = round(degree / (n - 1), 4)
    return out


def all_pairs_reachable(adjacency):
    "قاموس (بداية) إلى مجموع الممكنة الوصول."
    return {node: len(bfs_distances(adjacency, node)) for node in adjacency}


__all__ = [
    "bfs_distances", "shortest_path", "path_length",
    "connected_components", "is_connected", "eccentricity",
    "radius_diameter", "degree_centrality", "all_pairs_reachable",
]
