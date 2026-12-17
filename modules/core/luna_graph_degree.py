"""luna_graph_degree — درجات الرسم.

حساب درجات العقد. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def degree_map(nodes, edges):
        "درجة كل عقدة في رسم غير موجه."
        degrees = {node: 0 for node in nodes}
        for a, b in edges:
                degrees[a] += 1
                degrees[b] += 1
        return degrees


def in_out_degrees(nodes, edges):
        "درجات الوارد والصادر في رسم موجه."
        in_deg = {node: 0 for node in nodes}
        out_deg = {node: 0 for node in nodes}
        for a, b in edges:
                out_deg[a] += 1
                in_deg[b] += 1
        return in_deg, out_deg


def max_degree(nodes, edges):
        "أعلى درجة."
        degrees = degree_map(nodes, edges)
        return max(degrees.values()) if degrees else 0


def min_degree(nodes, edges):
        "أدنى درجة."
        degrees = degree_map(nodes, edges)
        return min(degrees.values()) if degrees else 0


def degree_sequence(nodes, edges):
        "متتالية الدرجات تنازليًا."
        return sorted(degree_map(nodes, edges).values(), reverse=True)


def all_even_degrees(nodes, edges):
        "هل كل الدرجات زوجية (شرط أويلر)؟"
        return all(deg % 2 == 0 for deg in degree_map(nodes, edges).values())


def degree_histogram(nodes, edges):
        "عدد العقد لكل درجة."
        histogram = {}
        for degree in degree_map(nodes, edges).values():
                histogram[degree] = histogram.get(degree, 0) + 1
        return histogram


__all__ = [
        "degree_map", "in_out_degrees", "max_degree", "min_degree",
        "degree_sequence", "all_even_degrees", "degree_histogram",
]
