"""luna_tarjan_scc — ترجان للمكونات.

مكونات متصلة بقوة بتعداد واحد. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def tarjan_scc(nodes, edges):
        "قائمة المكونات القوية بخوارزمية ترجان."
        adjacency = {node: [] for node in nodes}
        for a, b in edges:
            if a not in adjacency or b not in adjacency:
                    raise KeyError("edge node unknown")
            adjacency[a].append(b)

        index_counter = [0]
        index = {}
        lowlink = {}
        on_stack = set()
        stack = []
        components = []

        def strongconnect(node):
                index[node] = index_counter[0]
                lowlink[node] = index_counter[0]
                index_counter[0] += 1
                stack.append(node)
                on_stack.add(node)
                for neighbor in adjacency[node]:
                        if neighbor not in index:
                                strongconnect(neighbor)
                                lowlink[node] = min(lowlink[node], lowlink[neighbor])
                        elif neighbor in on_stack:
                                lowlink[node] = min(lowlink[node], index[neighbor])
                if lowlink[node] == index[node]:
                        component = []
                        while True:
                                member = stack.pop()
                                on_stack.remove(member)
                                component.append(member)
                                if member == node:
                                        break
                        components.append(sorted(component))

        for node in nodes:
                if node not in index:
                        strongconnect(node)
        return sorted(components, key=lambda comp: comp[0])


def condensation_edges(nodes, edges):
        "حواف بين المكونات بعد الانكماش."
        components = tarjan_scc(nodes, edges)
        component_of = {}
        for i, comp in enumerate(components):
                for node in comp:
                        component_of[node] = i
        condensed = set()
        for a, b in edges:
                ca, cb = component_of[a], component_of[b]
                if ca != cb:
                        condensed.add((ca, cb))
        return sorted(condensed), components


def is_scc_trivial(components):
        "هل كل المكونات عقدة مفردة (لا دورات)؟"
        return all(len(comp) == 1 for comp in components)


def largest_scc(nodes, edges):
        "أكبر مكون قوي."
        components = tarjan_scc(nodes, edges)
        if not components:
                return []
        return max(components, key=len)


__all__ = [
        "tarjan_scc", "condensation_edges", "is_scc_trivial", "largest_scc",
]
