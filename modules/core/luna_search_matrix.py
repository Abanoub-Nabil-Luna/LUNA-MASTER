"""luna_search_matrix — بحث في مصفوفة.

مصفوفة مرتبة صفًا وعمودًا. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def search_matrix_flat(matrix, target):
        "بحث في مصفوفة مرتبة كقائمة واحدة (ثنائي)."
        if not matrix or not matrix[0]:
                return False
        rows = len(matrix)
        cols = len(matrix[0])
        lo, hi = 0, rows * cols - 1
        while lo <= hi:
                mid = (lo + hi) // 2
                value = matrix[mid // cols][mid % cols]
                if value == target:
                        return True
                if value < target:
                        lo = mid + 1
                else:
                        hi = mid - 1
        return False


def search_matrix_rows(matrix, target):
        "بحث في مصفوفة مرتبة صفًا وعمودًا (زوايا)."
        if not matrix or not matrix[0]:
                return False
        row = 0
        col = len(matrix[0]) - 1
        while row < len(matrix) and col >= 0:
                value = matrix[row][col]
                if value == target:
                        return True
                if value > target:
                        col -= 1
                else:
                        row += 1
        return False


def matrix_max(matrix):
        "أكبر قيمة في المصفوفة."
        if not matrix or not matrix[0]:
                raise ValueError("empty matrix")
        return max(max(row) for row in matrix)


def matrix_min(matrix):
        "أصغر قيمة في المصفوفة."
        if not matrix or not matrix[0]:
                raise ValueError("empty matrix")
        return min(min(row) for row in matrix)


def count_smaller_than(matrix, bound):
        "عدد العناصر الأصغر من حد (صفوف مرتبة)."
        total = 0
        for row in matrix:
                lo, hi = 0, len(row)
                while lo < hi:
                        mid = (lo + hi) // 2
                        if row[mid] < bound:
                                lo = mid + 1
                        else:
                                hi = mid
                total += lo
        return total


__all__ = [
        "search_matrix_flat", "search_matrix_rows", "matrix_max",
        "matrix_min", "count_smaller_than",
]
