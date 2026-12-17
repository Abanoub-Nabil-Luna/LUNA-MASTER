"""luna_hamiltonian_check — مسار هاملتون.

فحص مسار يمر بكل عقدة مرة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def build_adj(nodes, edges):
        "قاموس جوار غير موجه."
        adjacency = {node: set() for node in nodes}
        for a, b in edges:
                adjacency[a].add(b)
                adjacency[b].add(a)
        return adjacency


def has_hamiltonian_path(nodes, edges):
        "هل يوجد مسار هاملتون؟ (بحث شامل)."
        if not nodes:
                return True
        adjacency = build_adj(nodes, edges)

        def backtrack(path, visited):
                if len(path) == len(nodes):
                        return True
                last = path[-1]
                for neighbor in sorted(adjacency[last]):
                        if neighbor not in visited:
                                visited.add(neighbor)
                                path.append(neighbor)
                                if backtrack(path, visited):
                                        return True
                                path.pop()
                                visited.remove(neighbor)
                return False

        for start in sorted(nodes):
                if backtrack([start], {start}):
                        return True
        return False


def find_hamiltonian_path(nodes, edges):
        "يعيد مسارًا هاملتونيًا أو None."
        if not nodes:
                return []
        adjacency = build_adj(nodes, edges)

        def backtrack(path, visited):
                if len(path) == len(nodes):
                        return list(path)
                last = path[-1]
                for neighbor in sorted(adjacency[last]):
                        if neighbor not in visited:
                                visited.add(neighbor)
                                path.append(neighbor)
                                result = backtrack(path, visited)
                                if result is not None:
                                        return result
                                path.pop()
                                visited.remove(neighbor)
                return None

        for start in sorted(nodes):
                result = backtrack([start], {start})
                if result is not None:
                        return result
        return None


def path_is_hamiltonian(nodes, edges, path):
        "هل مسار معين هاملتوني صالح؟"
        if path is None or len(path) != len(nodes) or len(set(path)) != len(nodes):
                return False
        node_set = set(nodes)
        if not set(path) <= node_set:
                return False
        adjacency = build_adj(nodes, edges)
        return all(path[i + 1] in adjacency[path[i]] for i in range(len(path) - 1))


def degree_condition_holds(nodes, edges):
        "شرط الدرجات الضروري (درجة كل عقدة >= 1 عند n>1)."
        if len(nodes) <= 1:
                return True
        degrees = {node: 0 for node in nodes}
        for a, b in edges:
                degrees[a] += 1
                degrees[b] += 1
        return all(deg >= 1 for deg in degrees.values())


__all__ = [
        "build_adj", "has_hamiltonian_path", "find_hamiltonian_path",
        "path_is_hamiltonian", "degree_condition_holds",
]
