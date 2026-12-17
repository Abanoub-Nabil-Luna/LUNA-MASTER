"""luna_directed_graph — رسم موجه: عقد، حواف، دورات، وترتيب.

بناء مجاورات وعمليات بنيوية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class DirectedGraph:
    "رسم موجه بقاموس مجاورات."

    def __init__(self):
        self.adj = {}

    def add_node(self, node):
        "يضيف عقدة."
        self.adj.setdefault(node, [])
        return self

    def add_edge(self, a, b):
        "يضيف حافة موجهة مع العقدتين."
        self.adj.setdefault(a, [])
        self.adj.setdefault(b, [])
        if b not in self.adj[a]:
            self.adj[a].append(b)
        return self

    def remove_edge(self, a, b):
        "يحذف حافة؛ True لو حُذفت."
        if a in self.adj and b in self.adj[a]:
            self.adj[a].remove(b)
            return True
        return False

    def remove_node(self, node):
        "يحذف عقدة وكل حوافها."
        if node not in self.adj:
            return False
        del self.adj[node]
        for neighbors in self.adj.values():
            if node in neighbors:
                neighbors.remove(node)
        return True

    def nodes(self):
        "كل العقد."
        return list(self.adj.keys())

    def edges(self):
        "كل الحواف كأزواج."
        return [(a, b) for a, ns in self.adj.items() for b in ns]

    def neighbors(self, node):
        "أبناء عقدة."
        return list(self.adj.get(node, []))

    def has_edge(self, a, b):
        "هل توجد حافة؟"
        return b in self.adj.get(a, [])

    def order(self):
        "عدد العقد."
        return len(self.adj)

    def size(self):
        "عدد الحواف."
        return sum(len(ns) for ns in self.adj.values())

    def in_degree(self, node):
        "عدد الحواف الداخلة."
        return sum(1 for ns in self.adj.values() if node in ns)

    def out_degree(self, node):
        "عدد الحواف الخارجة."
        return len(self.adj.get(node, []))

    def successors_reachable(self, start):
        "كل العقد الممكنة الوصول من عقدة."
        visited = set()
        stack = [start]
        while stack:
            node = stack.pop()
            for neighbor in self.adj.get(node, []):
                if neighbor not in visited:
                    visited.add(neighbor)
                    stack.append(neighbor)
        return visited

    def has_cycle(self):
        "هل يحتوي الرسم على دورة؟ (ثلاث ألوان)"
        WHITE, GRAY, BLACK = 0, 1, 2
        color = {node: WHITE for node in self.adj}

        def dfs(node):
            color[node] = GRAY
            for neighbor in self.adj.get(node, []):
                if color.get(neighbor, WHITE) == GRAY:
                    return True
                if color.get(neighbor, WHITE) == WHITE and dfs(neighbor):
                    return True
            color[node] = BLACK
            return False

        for node in self.adj:
            if color[node] == WHITE:
                if dfs(node):
                    return True
        return False

    def cycle_path(self):
        "يرجع مسار دورة أو None."
        WHITE, GRAY, BLACK = 0, 1, 2
        color = {node: WHITE for node in self.adj}
        parent = {}

        def dfs(node):
            color[node] = GRAY
            for neighbor in self.adj.get(node, []):
                if color.get(neighbor, WHITE) == GRAY:
                    path = [neighbor, node]
                    current = node
                    while parent.get(current) not in (None, neighbor):
                        current = parent[current]
                        path.append(current)
                    path.reverse()
                    path.append(neighbor)
                    return path
                if color.get(neighbor, WHITE) == WHITE:
                    parent[neighbor] = node
                    result = dfs(neighbor)
                    if result:
                        return result
            color[node] = BLACK
            return None

        for node in self.adj:
            if color[node] == WHITE:
                path = dfs(node)
                if path:
                    return path
        return None

    def reverse(self):
        "يرجع رسمًا معكوس الاتجاهات."
        reversed_graph = DirectedGraph()
        for node in self.adj:
            reversed_graph.add_node(node)
        for a, b in self.edges():
            reversed_graph.add_edge(b, a)
        return reversed_graph

    def sources(self):
        "عقد بلا حواف داخلة."
        return [n for n in self.adj if self.in_degree(n) == 0]

    def sinks(self):
        "عقد بلا حواف خارجة."
        return [n for n in self.adj if self.out_degree(n) == 0]

    def to_dot(self):
        "تصدير DOT موجّه."
        lines = ["digraph g {"]
        for a, b in self.edges():
            lines.append('  "' + str(a) + '" -> "' + str(b) + '";')
        lines.append("}")
        return "\n".join(lines)


def topological_order(graph):
    "ترتيب طوبولوجي أو None عند وجود دورة."
    if graph.has_cycle():
        return None
    in_deg = {node: graph.in_degree(node) for node in graph.nodes()}
    queue = sorted([n for n in in_deg if in_deg[n] == 0])
    out = []
    while queue:
        node = queue.pop(0)
        out.append(node)
        for neighbor in sorted(graph.neighbors(node)):
            in_deg[neighbor] -= 1
            if in_deg[neighbor] == 0:
                queue.append(neighbor)
        queue.sort()
    return out


def build_from_edges(edges):
    "يبني رسمًا من قائمة حواف."
    graph = DirectedGraph()
    for a, b in edges:
        graph.add_edge(a, b)
    return graph


__all__ = [
    "DirectedGraph", "topological_order", "build_from_edges",
]
