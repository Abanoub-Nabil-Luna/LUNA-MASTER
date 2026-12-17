"""luna_n_queens — مسألة الملكات.

حلول رقعة n×n بأثر رجعي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def solve_n_queens(n, limit=10):
        "حلول مسألة الملكات كقوائم مواضع صف→عمود."
        n = int(n)
        if n < 0:
                raise ValueError("n must be non-negative")
        solutions = []
        columns = []
        diag1 = set()
        diag2 = set()

        def place(row):
                if len(solutions) >= limit:
                        return
                if row == n:
                        solutions.append(list(columns))
                        return
                for col in range(n):
                        if col in columns or (row - col) in diag1 or (row + col) in diag2:
                                continue
                        columns.append(col)
                        diag1.add(row - col)
                        diag2.add(row + col)
                        place(row + 1)
                        columns.pop()
                        diag1.remove(row - col)
                        diag2.remove(row + col)

        place(0)
        return solutions


def count_n_queens(n):
        "عدد الحلول فقط."
        n = int(n)
        if n < 0:
                raise ValueError("n must be non-negative")
        columns = set()
        diag1 = set()
        diag2 = set()

        def place(row):
                if row == n:
                        return 1
                total = 0
                for col in range(n):
                        if col in columns or (row - col) in diag1 or (row + col) in diag2:
                                continue
                        columns.add(col)
                        diag1.add(row - col)
                        diag2.add(row + col)
                        total += place(row + 1)
                        columns.remove(col)
                        diag1.remove(row - col)
                        diag2.remove(row + col)
                return total

        return place(0)


def is_valid_placement(queens):
        "هل ترتيب مواضع صحيح (قائمة أعمدة لكل صف)؟"
        queens = [int(q) for q in queens]
        n = len(queens)
        for i in range(n):
                for j in range(i + 1, n):
                        if queens[i] == queens[j]:
                                return False
                        if abs(queens[i] - queens[j]) == j - i:
                                return False
        return True


def first_solution_or_none(n):
        "أول حل أو None."
        solutions = solve_n_queens(n, limit=1)
        return solutions[0] if solutions else None


__all__ = [
        "solve_n_queens", "count_n_queens",
        "is_valid_placement", "first_solution_or_none",
]
