"""luna_kosaraju_lite — كوساراجو مصغر.

مكونات متصلة بقوة في رسم موجه. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def reverse_graph(adjacency):
        "يعكس اتجاه الحواف."
        reversed_adj = {node: [] for node in adjacency}
        for node, neighbors in adjacency.items():
                for neighbor in neighbors:
                        reversed_adj[neighbor].append(node)
        return reversed_adj


def _finish_order(adjacency):
        "ترتيب الإنهاء في DFS."
        visited = set()
        order = []

        def dfs(node):
                stack = [(node, iter(adjacency[node]))]
                visited.add(node)
                while stack:
                        current, neighbors = stack[-1]
                        advanced = False
                        for neighbor in neighbors:
                                if neighbor not in visited:
                                        visited.add(neighbor)
                                        stack.append((neighbor, iter(adjacency[neighbor])))
                                        advanced = True
                                        break
                        if not advanced:
                                stack.pop()
                                order.append(current)

        for node in adjacency:
                if node not in visited:
                        dfs(node)
        return order


def scc_components(adjacency):
        "قائمة المكونات القوية."
        order = _finish_order(adjacency)
        reversed_adj = reverse_graph(adjacency)
        visited = set()
        components = []
        for node in reversed(order):
                if node in visited:
                        continue
                component = []
                stack = [node]
                visited.add(node)
                while stack:
                        current = stack.pop()
                        component.append(current)
                        for neighbor in reversed_adj[current]:
                                if neighbor not in visited:
                                        visited.add(neighbor)
                                        stack.append(neighbor)
                components.append(sorted(component))
        return components


def scc_count(adjacency):
        "عدد المكونات القوية."
        return len(scc_components(adjacency))


def is_strongly_connected(adjacency):
        "هل الرسم متصل بقوة ككل؟"
        if not adjacency:
                return True
        return scc_count(adjacency) == 1


__all__ = [
        "reverse_graph", "scc_components", "scc_count", "is_strongly_connected",
]
