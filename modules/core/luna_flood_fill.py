"""luna_flood_fill — ملء المنطقة.

تلوين متصل بمصفوفات ثنائية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import deque


def flood_fill(grid, row, col, new_value):
        "ملء المنطقة المتصلة بقيمة جديدة (يعيد نسخة)."
        if not grid or not grid[0]:
                return []
        grid = [list(r) for r in grid]
        rows = len(grid)
        cols = len(grid[0])
        row = int(row)
        col = int(col)
        if not (0 <= row < rows and 0 <= col < cols):
                raise IndexError("bad start cell")
        old = grid[row][col]
        if old == new_value:
                return grid
        stack = [(row, col)]
        grid[row][col] = new_value
        while stack:
            r, c = stack.pop()
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == old:
                    grid[nr][nc] = new_value
                    stack.append((nr, nc))
        return grid


def count_regions(grid, target=1):
        "عدد المناطق المتصلة من القيمة المستهدفة."
        if not grid or not grid[0]:
                return 0
        rows = len(grid)
        cols = len(grid[0])
        visited = [[False] * cols for _ in range(rows)]
        regions = 0
        for r in range(rows):
                for c in range(cols):
                        if grid[r][c] == target and not visited[r][c]:
                                regions += 1
                                queue = deque([(r, c)])
                                visited[r][c] = True
                                while queue:
                                    cr, cc = queue.popleft()
                                    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                                        nr, nc = cr + dr, cc + dc
                                        if (0 <= nr < rows and 0 <= nc < cols
                                                and grid[nr][nc] == target and not visited[nr][nc]):
                                            visited[nr][nc] = True
                                            queue.append((nr, nc))
        return regions


def largest_region(grid, target=1):
        "حجم أكبر منطقة متصلة."
        if not grid or not grid[0]:
                return 0
        rows = len(grid)
        cols = len(grid[0])
        visited = [[False] * cols for _ in range(rows)]
        best = 0
        for r in range(rows):
                for c in range(cols):
                        if grid[r][c] == target and not visited[r][c]:
                                size = 0
                                queue = deque([(r, c)])
                                visited[r][c] = True
                                while queue:
                                    cr, cc = queue.popleft()
                                    size += 1
                                    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                                        nr, nc = cr + dr, cc + dc
                                        if (0 <= nr < rows and 0 <= nc < cols
                                                and grid[nr][nc] == target and not visited[nr][nc]):
                                            visited[nr][nc] = True
                                            queue.append((nr, nc))
                                best = max(best, size)
        return best


def island_perimeter(grid):
        "محيط جزيرة من الآحاد."
        if not grid or not grid[0]:
                return 0
        rows = len(grid)
        cols = len(grid[0])
        perimeter = 0
        for r in range(rows):
                for c in range(cols):
                        if grid[r][c] == 1:
                            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                                nr, nc = r + dr, c + dc
                                if not (0 <= nr < rows and 0 <= nc < cols) or grid[nr][nc] == 0:
                                    perimeter += 1
        return perimeter


__all__ = [
        "flood_fill", "count_regions",
        "largest_region", "island_perimeter",
]
