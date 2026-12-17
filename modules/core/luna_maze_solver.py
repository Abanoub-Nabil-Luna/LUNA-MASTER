"""luna_maze_solver — حلّ المتاهة.

مسارات المتاهة بأثر رجعي وبحث عرضي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import deque


def solve_bfs(grid, start, end):
        "أقصر مسار في متاهة (0 ممر، 1 جدار)."
        if not grid or not grid[0]:
                return None
        rows = len(grid)
        cols = len(grid[0])
        sr, sc = start
        er, ec = end
        if not (0 <= sr < rows and 0 <= sc < cols and 0 <= er < rows and 0 <= ec < cols):
                raise IndexError("bad endpoints")
        if grid[sr][sc] == 1 or grid[er][ec] == 1:
                return None
        previous = {(sr, sc): None}
        queue = deque([(sr, sc)])
        while queue:
                r, c = queue.popleft()
                if (r, c) == (er, ec):
                        path = []
                        node = (r, c)
                        while node is not None:
                                path.append(node)
                                node = previous[node]
                        path.reverse()
                        return path
                for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nr, nc = r + dr, c + dc
                        if (0 <= nr < rows and 0 <= nc < cols
                                and grid[nr][nc] == 0 and (nr, nc) not in previous):
                                previous[(nr, nc)] = (r, c)
                                queue.append((nr, nc))
        return None


def count_paths_dfs(grid, start, end):
        "عدد كل المسارات بلا مرور بنفس الخلية (أثر رجعي)."
        if not grid or not grid[0]:
                return 0
        rows = len(grid)
        cols = len(grid[0])
        sr, sc = start
        er, ec = end
        if not (0 <= sr < rows and 0 <= sc < cols and 0 <= er < rows and 0 <= ec < cols):
                raise IndexError("bad endpoints")
        if grid[sr][sc] == 1 or grid[er][ec] == 1:
                return 0
        visited = set()

        def walk(r, c):
                if (r, c) == (er, ec):
                        return 1
                visited.add((r, c))
                total = 0
                for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nr, nc = r + dr, c + dc
                        if (0 <= nr < rows and 0 <= nc < cols
                                and grid[nr][nc] == 0 and (nr, nc) not in visited):
                                total += walk(nr, nc)
                visited.remove((r, c))
                return total

        return walk(sr, sc)


def maze_shortest_length(grid, start, end):
        "طول أقصر مسار أو -1."
        path = solve_bfs(grid, start, end)
        return len(path) if path else -1


def maze_dead_ends(grid):
        "عدد الخلايا الميتة (ممر بجار ممر واحد)."
        if not grid or not grid[0]:
                return 0
        rows = len(grid)
        cols = len(grid[0])
        dead = 0
        for r in range(rows):
                for c in range(cols):
                        if grid[r][c] != 0:
                                continue
                        neighbors = 0
                        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                                nr, nc = r + dr, c + dc
                                if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == 0:
                                        neighbors += 1
                        if neighbors <= 1:
                                dead += 1
        return dead


__all__ = [
        "solve_bfs", "count_paths_dfs",
        "maze_shortest_length", "maze_dead_ends",
]
