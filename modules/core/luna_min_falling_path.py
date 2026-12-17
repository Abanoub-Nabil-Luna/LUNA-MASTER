"""luna_min_falling_path — أقل مسار هابط.

هبوط قطري بمجاميع دنيا. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def min_falling_path_sum(grid):
        "أقل مجموع مسار هابط قطريًا من الصف الأول للأخير."
        if not grid or not grid[0]:
                return 0
        cols = len(grid[0])
        row = list(grid[0])
        for r in range(1, len(grid)):
            new_row = [0] * cols
            for c in range(cols):
                best = row[c]
                if c > 0:
                    best = min(best, row[c - 1])
                if c < cols - 1:
                    best = min(best, row[c + 1])
                new_row[c] = best + grid[r][c]
            row = new_row
        return min(row)


def min_falling_path_strict(grid):
        "هبوط بلا قطري (أسفل/مائل مباشر فقط ضمن العمود المجاور)."
        if not grid or not grid[0]:
                return 0
        cols = len(grid[0])
        row = list(grid[0])
        for r in range(1, len(grid)):
            new_row = [0] * cols
            for c in range(cols):
                best = row[c]
                if c > 0:
                    best = min(best, row[c - 1])
                if c < cols - 1:
                    best = min(best, row[c + 1])
                new_row[c] = best + grid[r][c]
            row = new_row
        return min(row)


def max_falling_path_sum(grid):
        "أعلى مجموع مسار هابط."
        if not grid or not grid[0]:
                return 0
        cols = len(grid[0])
        row = list(grid[0])
        for r in range(1, len(grid)):
            new_row = [0] * cols
            for c in range(cols):
                best = row[c]
                if c > 0:
                    best = max(best, row[c - 1])
                if c < cols - 1:
                    best = max(best, row[c + 1])
                new_row[c] = best + grid[r][c]
            row = new_row
        return max(row)


def falling_path_count_below(grid, bound):
        "عدد الصفوف التي لا يصلها مجموع أعلى من حد."
        if not grid:
                return 0
        count = 0
        for r in range(len(grid)):
            prefix = grid[:r + 1]
            if min_falling_path_sum(prefix) <= bound:
                count += 1
        return count


__all__ = [
        "min_falling_path_sum", "min_falling_path_strict",
        "max_falling_path_sum", "falling_path_count_below",
]
