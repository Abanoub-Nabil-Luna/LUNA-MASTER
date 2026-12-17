"""luna_flood_fill_grid — تعبئة الشبكة.

تعبئة منطقة في شبكة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import deque

DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def flood_fill(grid, start_row, start_col, new_value):
        "يملأ المنطقة المتصلة بنفس القيمة في مكانه."
        grid = [list(row) for row in grid]
        if not grid or not grid[0]:
                raise ValueError("empty grid")
        rows, cols = len(grid), len(grid[0])
        start_row = int(start_row)
        start_col = int(start_col)
        if not (0 <= start_row < rows and 0 <= start_col < cols):
                raise IndexError("start out of grid")
        target = grid[start_row][start_col]
        if target == new_value:
                return grid
        queue = deque([(start_row, start_col)])
        grid[start_row][start_col] = new_value
        while queue:
                row, col = queue.popleft()
                for d_row, d_col in DIRECTIONS:
                        n_row, n_col = row + d_row, col + d_col
                        if 0 <= n_row < rows and 0 <= n_col < cols and grid[n_row][n_col] == target:
                                grid[n_row][n_col] = new_value
                                queue.append((n_row, n_col))
        return grid


def count_islands(grid):
        "عدد الجزر (مجموعات 1 متصلة)."
        if not grid or not grid[0]:
                return 0
        rows, cols = len(grid), len(grid[0])
        visited = [[False] * cols for _ in range(rows)]
        count = 0
        for r in range(rows):
                for c in range(cols):
                        if grid[r][c] == 1 and not visited[r][c]:
                                count += 1
                                queue = deque([(r, c)])
                                visited[r][c] = True
                                while queue:
                                        row, col = queue.popleft()
                                        for d_row, d_col in DIRECTIONS:
                                                n_row, n_col = row + d_row, col + d_col
                                                if (0 <= n_row < rows and 0 <= n_col < cols
                                                        and grid[n_row][n_col] == 1 and not visited[n_row][n_col]):
                                                        visited[n_row][n_col] = True
                                                        queue.append((n_row, n_col))
        return count


def region_size(grid, start_row, start_col):
        "حجم المنطقة المتصلة بنقطة البداية."
        filled = flood_fill(grid, start_row, start_col, "#")
        original = grid[start_row][start_col]
        return sum(1 for row in filled for cell in row if cell == "#") if original != "#" else 0


__all__ = [
        "flood_fill", "count_islands", "region_size", "DIRECTIONS",
]
