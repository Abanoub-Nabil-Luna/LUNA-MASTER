"""اختبارات luna_maze_solver — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_maze_solver import (
    count_paths_dfs,
    maze_dead_ends,
    maze_shortest_length,
    solve_bfs,
)

MAZE = [
    [0, 0, 1],
    [1, 0, 1],
    [0, 0, 0],
]


def test_bfs():
    path = solve_bfs(MAZE, (0, 0), (2, 2))
    assert path is not None
    assert path[0] == (0, 0)
    assert path[-1] == (2, 2)
    assert len(path) == 5


def test_bfs_blocked():
    blocked = [[0, 1], [1, 0]]
    assert solve_bfs(blocked, (0, 0), (1, 1)) is None


def test_bfs_bad():
    try:
        solve_bfs(MAZE, (9, 9), (0, 0))
        assert False, "expected IndexError"
    except IndexError:
        pass
    try:
        solve_bfs(MAZE, (0, 2), (0, 0))
        assert False, "expected None for wall start"
    except IndexError:
        pass


def test_count_paths():
    open_maze = [[0, 0], [0, 0]]
    assert count_paths_dfs(open_maze, (0, 0), (1, 1)) == 2
    assert count_paths_dfs([[0, 1, 0]], (0, 0), (0, 2)) == 0


def test_length():
    assert maze_shortest_length(MAZE, (0, 0), (2, 2)) == 5
    blocked = [[0, 1], [1, 0]]
    assert maze_shortest_length(blocked, (0, 0), (1, 1)) == -1


def test_dead_ends():
    assert maze_dead_ends(MAZE) >= 1
    assert maze_dead_ends([]) == 0
