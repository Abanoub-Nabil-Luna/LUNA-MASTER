"""luna_unique_paths — مسارات الشبكات.

عدّاد المسارات برسمين. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def unique_paths(rows, cols):
        "عدد المسارات من الزاوية العلوية للسفلية بحركة يمين/أسفل."
        rows = int(rows)
        cols = int(cols)
        if rows <= 0 or cols <= 0:
                return 0
        row = [1] * cols
        for _ in range(1, rows):
                for col in range(1, cols):
                        row[col] += row[col - 1]
        return row[-1]


def unique_paths_with_obstacles(grid):
        "نفس العد مع تجنّب الخلايا الممنوعة (1)."
        if not grid or not grid[0]:
                return 0
        cols = len(grid[0])
        row = [0] * cols
        row[0] = 1 if grid[0][0] != 1 else 0
        for col in range(1, cols):
                row[col] = row[col - 1] if grid[0][col] != 1 else 0
        for r in range(1, len(grid)):
                row[0] = row[0] if grid[r][0] != 1 else 0
                for col in range(1, cols):
                        if grid[r][col] == 1:
                                row[col] = 0
                        else:
                                row[col] += row[col - 1]
        return row[-1]


def min_path_sum(grid):
        "أقل مجموع مسار من أعلى اليسار لأسفل اليمين."
        if not grid or not grid[0]:
                return 0
        cols = len(grid[0])
        row = [0] * cols
        row[0] = grid[0][0]
        for col in range(1, cols):
                row[col] = row[col - 1] + grid[0][col]
        for r in range(1, len(grid)):
                row[0] += grid[r][0]
                for col in range(1, cols):
                        row[col] = min(row[col], row[col - 1]) + grid[r][col]
        return row[-1]


def paths_with_moves(rows, cols, moves):
        "عدد المسارات بعدد حركات محدد بحركة يمين/أسفل فقط."
        rows = int(rows)
        cols = int(cols)
        moves = int(moves)
        if rows <= 0 or cols <= 0 or moves < 0:
                return 0
        from math import comb
        total = 0
        for rights in range(moves + 1):
                downs = moves - rights
                if rows - 1 + rights == moves or True:
                        end_r = min(rows - 1, downs)
                        if downs <= rows - 1 + cols - 1 and downs >= 0:
                                if rows - 1 >= 0 and downs + rights == moves:
                                        if downs <= rows - 1 and rights <= cols - 1 and downs + rights == moves:
                                                pass
                if downs == moves - rights and downs >= 0:
                        if downs <= rows - 1 and rights <= cols - 1:
                                total += comb(moves, rights)
        return total


__all__ = [
        "unique_paths", "unique_paths_with_obstacles",
        "min_path_sum", "paths_with_moves",
]
