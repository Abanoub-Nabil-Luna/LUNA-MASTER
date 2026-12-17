"""luna_number_of_islands — عدّ الجزر.

جزر ثنائية بمسح متصل. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import deque


def count_islands(grid):
        "عدد جزر الآحاد."
        if not grid or not grid[0]:
                return 0
        rows = len(grid)
        cols = len(grid[0])
        visited = [[False] * cols for _ in range(rows)]
        islands = 0
        for r in range(rows):
                for c in range(cols):
                        if grid[r][c] == 1 and not visited[r][c]:
                                islands += 1
                                queue = deque([(r, c)])
                                visited[r][c] = True
                                while queue:
                                    cr, cc = queue.popleft()
                                    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                                        nr, nc = cr + dr, cc + dc
                                        if (0 <= nr < rows and 0 <= nc < cols
                                                and grid[nr][nc] == 1 and not visited[nr][nc]):
                                            visited[nr][nc] = True
                                            queue.append((nr, nc))
        return islands


def island_sizes(grid):
        "أحجام الجزر تنازليًا."
        if not grid or not grid[0]:
                return []
        rows = len(grid)
        cols = len(grid[0])
        visited = [[False] * cols for _ in range(rows)]
        sizes = []
        for r in range(rows):
                for c in range(cols):
                        if grid[r][c] == 1 and not visited[r][c]:
                                size = 0
                                queue = deque([(r, c)])
                                visited[r][c] = True
                                while queue:
                                    cr, cc = queue.popleft()
                                    size += 1
                                    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                                        nr, nc = cr + dr, cc + dc
                                        if (0 <= nr < rows and 0 <= nc < cols
                                                and grid[nr][nc] == 1 and not visited[nr][nc]):
                                            visited[nr][nc] = True
                                            queue.append((nr, nc))
                                sizes.append(size)
        return sorted(sizes, reverse=True)


def max_island_area(grid):
        "مساحة أكبر جزيرة."
        sizes = island_sizes(grid)
        return sizes[0] if sizes else 0


def island_grid_from_cells(cells, rows, cols):
        "يبني شبكة من قائمة خلايا."
        grid = [[0] * int(cols) for _ in range(int(rows))]
        for r, c in cells:
                r = int(r)
                c = int(c)
                if not (0 <= r < len(grid) and 0 <= c < int(cols)):
                        raise IndexError("cell out of bounds")
                grid[r][c] = 1
        return grid


__all__ = [
        "count_islands", "island_sizes", "max_island_area",
        "island_grid_from_cells",
]
