"""luna_in_degree_sort — ترتيب الدرجات.

أدوات درجات الرسم الموجه. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import deque


def compute_in_degree(nodes, edges):
        "درجات الوارد."
        in_deg = {node: 0 for node in nodes}
        for _, after in edges:
                if after not in in_deg:
                        raise KeyError("unknown node " + str(after))
                in_deg[after] += 1
        return in_deg


def zero_in_degree_nodes(nodes, edges):
        "العقد بلا وارد."
        in_deg = compute_in_degree(nodes, edges)
        return sorted(node for node, degree in in_deg.items() if degree == 0)


def sources_and_sinks(nodes, edges):
        "المصادر والبالعات."
        in_deg = compute_in_degree(nodes, edges)
        out_deg = {node: 0 for node in nodes}
        for before, _ in edges:
                out_deg[before] += 1
        sources = sorted(node for node in nodes if in_deg[node] == 0)
        sinks = sorted(node for node in nodes if out_deg[node] == 0)
        return sources, sinks


def peel_layers(nodes, edges):
        "يقلّص الطبقات تكرارًا (kahn على مراحل)."
        in_deg = compute_in_degree(nodes, edges)
        adjacency = {node: [] for node in nodes}
        for before, after in edges:
                adjacency[before].append(after)
        layers = []
        queue = deque(sorted(node for node in nodes if in_deg[node] == 0))
        removed = 0
        while queue:
                layer = sorted(queue)
                queue = deque()
                layers.extend(layer)
                removed += len(layer)
                for node in layer:
                        for neighbor in adjacency[node]:
                                in_deg[neighbor] -= 1
                                if in_deg[neighbor] == 0:
                                        queue.append(neighbor)
        if removed != len(nodes):
                raise ValueError("cycle detected")
        return layers


def degree_balance(nodes, edges):
        "الفرق بين الوارد والصادر لكل عقدة."
        in_deg = compute_in_degree(nodes, edges)
        balance = {node: -in_deg[node] for node in nodes}
        for before, _ in edges:
                balance[before] += 1
        return balance


__all__ = [
        "compute_in_degree", "zero_in_degree_nodes", "sources_and_sinks",
        "peel_layers", "degree_balance",
]
