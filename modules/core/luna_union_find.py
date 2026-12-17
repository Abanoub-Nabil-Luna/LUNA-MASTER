"""luna_union_find — بنية الاتحاد والبحث (DSU) بضغط المسار والاتحاد بالحجم.

مكونات متصلة، دورات، وتجميع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class UnionFind:
    "بنية مجموعات منفصلة قابلة للاتحاد."

    def __init__(self, n):
        n = int(n)
        if n < 0:
            raise ValueError("n must be >= 0")
        self.parent = list(range(n))
        self.rank = [0] * n
        self.size = [1] * n
        self._components = n

    def find(self, x):
        "جذر العنصر مع ضغط المسار."
        if not 0 <= x < len(self.parent):
            raise ValueError("element out of range: " + str(x))
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != root:
            self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a, b):
        "يوحّد عنصرين؛ يرجع True لو اختلفت مجموعتهما."
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        self.size[ra] += self.size[rb]
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        self._components -= 1
        return True

    def connected(self, a, b):
        "هل العنصران في نفس المجموعة؟"
        return self.find(a) == self.find(b)

    def component_count(self):
        "عدد المكونات."
        return self._components

    def component_size(self, x):
        "حجم مجموعة عنصر."
        return self.size[self.find(x)]

    def groups(self):
        "قاموس الجذر إلى أعضائه."
        out = {}
        for i in range(len(self.parent)):
            out.setdefault(self.find(i), []).append(i)
        return out

    def all_groups(self):
        "قائمة المجموعات كقوائم."
        return list(self.groups().values())


def has_cycle(edges, n):
    "هل يحتوي الرسم غير الموجه على دورة؟"
    uf = UnionFind(n)
    for a, b in edges:
        for x in (a, b):
            if not 0 <= x < n:
                raise ValueError("vertex out of range: " + str(x))
        if not uf.union(a, b):
            return True
    return False


def connected_components(n, edges):
    "عدد وعضويات المكونات المتصلة."
    uf = UnionFind(n)
    for a, b in edges:
        uf.union(a, b)
    return uf.component_count(), uf.all_groups()


def kruskal_min_spanning_tree(n, weighted_edges):
    "حswick最小... يشيد الحد الأدنى للشجرة الممتدة (كرسقال)."
    uf = UnionFind(n)
    total = 0
    picked = []
    for w, a, b in sorted(weighted_edges):
        if uf.union(a, b):
            total += w
            picked.append((a, b, w))
    return total, picked


def accounts_merge(accounts):
    "يدمج حسابات بريد مشترك (قوائم نصوص)."
    email_to_index = {}
    uf = UnionFind(len(accounts))
    for i, account in enumerate(accounts):
        for email in account[1:]:
            if email in email_to_index:
                uf.union(i, email_to_index[email])
            else:
                email_to_index[email] = i
    merged = {}
    for email, owner in email_to_index.items():
        root = uf.find(owner)
        merged.setdefault(root, set()).add(email)
    out = []
    for root, emails in merged.items():
        out.append([accounts[root][0]] + sorted(emails))
    return out


__all__ = [
    "UnionFind", "has_cycle", "connected_components",
    "kruskal_min_spanning_tree", "accounts_merge",
]
