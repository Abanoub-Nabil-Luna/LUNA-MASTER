"""luna_dsu_with_rank — مجموعات متفرقة مرتبة.

DSU مع رتبة ومسار مضغوط. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class DSURanked:
        "مجموعات متفرقة مع رتبة."

        def __init__(self, items):
                self.parent = {item: item for item in items}
                self.rank = {item: 0 for item in items}
                self.size = {item: 1 for item in items}
                self.components = len(items)

        def find(self, item):
                "جذر المجموعة مع ضغط المسار."
                if item not in self.parent:
                        raise KeyError("unknown item")
                root = item
                while self.parent[root] != root:
                        root = self.parent[root]
                while self.parent[item] != root:
                        self.parent[item], item = root, self.parent[item]
                return root

        def union(self, a, b):
                "يدمج مجموعتين؛ يعيد True إن دُمجا."
                root_a = self.find(a)
                root_b = self.find(b)
                if root_a == root_b:
                        return False
                if self.rank[root_a] < self.rank[root_b]:
                        root_a, root_b = root_b, root_a
                self.parent[root_b] = root_a
                self.size[root_a] += self.size[root_b]
                if self.rank[root_a] == self.rank[root_b]:
                        self.rank[root_a] += 1
                self.components -= 1
                return True

        def connected(self, a, b):
                "هل العنصران في نفس المجموعة؟"
                return self.find(a) == self.find(b)

        def component_size(self, item):
                "حجم مجموعة العنصر."
                return self.size[self.find(item)]


def accounts_merge(accounts):
        "يدمج حسابات البريد المشترك؛ إدخال: [الاسم, بريد1, بريد2...]."
        parent = {}

        def find(email):
                while parent[email] != email:
                        parent[email] = parent[parent[email]]
                        email = parent[email]
                return email

        def union(a, b):
                root_a, root_b = find(a), find(b)
                if root_a != root_b:
                        parent[root_b] = root_a

        owner_of = {}
        for account in accounts:
                name = account[0]
                emails = account[1:]
                for email in emails:
                        if email not in parent:
                                parent[email] = email
                                owner_of[email] = name
                        union(emails[0], email)

        groups = {}
        for email in parent:
                groups.setdefault(find(email), []).append(email)

        result = []
        for root, emails in groups.items():
                result.append([owner_of[emails[0]]] + sorted(set(emails)))
        return sorted(result, key=lambda account: account[1:])


def regions_by_slashes(grid):
        "عدد مناطق شبكة خطوط مائلة (كل خلية 4 قطاعات)."
        n = len(grid)
        dsu = DSURanked([(r, c, part) for r in range(n) for c in range(n) for part in range(4)])

        def connect(a, b):
                dsu.union(a, b)

        for r in range(n):
                for c in range(n):
                    cell = grid[r][c]
                    if cell == " ":
                            connect((r, c, 0), (r, c, 1))
                            connect((r, c, 1), (r, c, 2))
                            connect((r, c, 2), (r, c, 3))
                    elif cell == "/":
                            connect((r, c, 1), (r, c, 2))
                            connect((r, c, 0), (r, c, 3))
                    elif cell == "\\":
                            connect((r, c, 0), (r, c, 1))
                            connect((r, c, 2), (r, c, 3))
                    if c + 1 < n:
                            connect((r, c, 2), (r, c + 1, 1))
                    if r + 1 < n:
                            connect((r, c, 3), (r + 1, c, 0))
        return dsu.components


__all__ = ["DSURanked", "accounts_merge", "regions_by_slashes"]
