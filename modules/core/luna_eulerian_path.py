"""luna_eulerian_path — مسار أويلر.

مسار يمر بكل حافة مرة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def degree_map(nodes, edges):
        "درجات الرسم غير الموجه."
        degrees = {node: 0 for node in nodes}
        for a, b in edges:
                degrees[a] += 1
                degrees[b] += 1
        return degrees


def eulerian_type(nodes, edges):
        "نوع المسار: circuit / path / none."
        if not edges:
                return "circuit"
        degrees = degree_map(nodes, edges)
        adjacency = {node: set() for node in nodes}
        for a, b in edges:
                adjacency[a].add(b)
                adjacency[b].add(a)
        start = next(node for node in nodes if degrees[node] > 0)
        seen = set()
        stack = [start]
        while stack:
            node = stack.pop()
            if node in seen:
                continue
            seen.add(node)
            for neighbor in adjacency[node]:
                if neighbor not in seen:
                    stack.append(neighbor)
        if any(deg > 0 and node not in seen for node, deg in degrees.items()):
            return "none"
        odd = [node for node, deg in degrees.items() if deg % 2 == 1]
        if not odd:
                return "circuit"
        if len(odd) == 2:
                return "path"
        return "none"


def hierholzer_path(nodes, edges):
        "مسار أويلر الفعلي أو None."
        kind = eulerian_type(nodes, edges)
        if kind == "none":
                return None
        adjacency = {node: list() for node in nodes}
        for a, b in edges:
                adjacency[a].append(b)
                adjacency[b].append(a)
        degrees = degree_map(nodes, edges)
        if kind == "path":
                start = next(node for node in nodes if degrees[node] % 2 == 1)
        else:
                start = next(node for node in nodes if degrees[node] > 0)
        stack = [start]
        path = []
        used = set()
        while stack:
                node = stack[-1]
                found = False
                for neighbor in adjacency[node]:
                    edge = tuple(sorted((node, neighbor)))
                    if edge not in used:
                        used.add(edge)
                        stack.append(neighbor)
                        found = True
                        break
                if not found:
                    path.append(stack.pop())
        path.reverse()
        return path


def edges_covered(nodes, edges, path):
        "هل المسار يغطي كل الحواف؟"
        if path is None:
                return False
        used = {tuple(sorted((path[i], path[i + 1]))) for i in range(len(path) - 1)}
        original = {tuple(sorted(edge)) for edge in edges}
        return used == original


__all__ = [
        "degree_map", "eulerian_type", "hierholzer_path", "edges_covered",
]
