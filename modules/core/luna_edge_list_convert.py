"""luna_edge_list_convert — تحويل قوائم الحواف.

بين تمثيلات الرسم المختلفة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def edge_list_to_adj(nodes, edges, directed=False):
        "حواف إلى قاموس جوار."
        adjacency = {node: [] for node in nodes}
        for a, b in edges:
                if a not in adjacency or b not in adjacency:
                        raise KeyError("edge node unknown")
                adjacency[a].append(b)
                if not directed:
                        adjacency[b].append(a)
        return adjacency


def adj_to_edge_list(adjacency, directed=False):
        "قاموس جوار إلى حواف."
        edges = []
        seen = set()
        for node, neighbors in adjacency.items():
                for neighbor in neighbors:
                        if directed:
                                edges.append((node, neighbor))
                        else:
                                key = tuple(sorted((node, neighbor)))
                                if key not in seen:
                                        seen.add(key)
                                        edges.append(key)
        return sorted(edges)


def adj_to_matrix(adjacency):
        "قاموس جوار إلى مصفوفة 0/1."
        nodes = sorted(adjacency)
        index = {node: i for i, node in enumerate(nodes)}
        size = len(nodes)
        matrix = [[0] * size for _ in range(size)]
        for node in nodes:
                for neighbor in adjacency[node]:
                        matrix[index[node]][index[neighbor]] = 1
        return nodes, matrix


def matrix_to_edges(nodes, matrix):
        "مصفوفة إلى قائمة حواف غير موجهة."
        edges = []
        n = len(nodes)
        for i in range(n):
                for j in range(i + 1, n):
                        if matrix[i][j]:
                                edges.append((nodes[i], nodes[j]))
        return edges


def edge_count(nodes, edges, directed=False):
        "عدد الحواف الفعلي بعد إزالة التكرار."
        if directed:
                return len(set(edges))
        return len({tuple(sorted(edge)) for edge in edges})


__all__ = [
        "edge_list_to_adj", "adj_to_edge_list", "adj_to_matrix",
        "matrix_to_edges", "edge_count",
]
