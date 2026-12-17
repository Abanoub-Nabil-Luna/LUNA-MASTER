"""اختبارات luna_kanban_columns — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_kanban_columns import KanbanBoard


def test_add_move():
    board = KanbanBoard(["todo", "doing", "done"])
    board.add("todo", "task1")
    board.add("todo", "task2")
    assert board.count("todo") == 2
    board.move("task1", "todo", "doing")
    assert board.count("todo") == 1
    assert board.count("doing") == 1
    assert board.total_cards() == 2


def test_unknown_column():
    board = KanbanBoard(["todo"])
    try:
        board.add("nope", "x")
        assert False
    except KeyError:
        pass
    try:
        board.count("nope")
        assert False
    except KeyError:
        pass


def test_move_errors():
    board = KanbanBoard(["todo", "doing"])
    try:
        board.move("ghost", "todo", "doing")
        assert False
    except ValueError:
        pass


def test_wip():
    board = KanbanBoard(["todo", "doing"])
    board.add("doing", "a")
    board.add("doing", "b")
    board.add("doing", "c")
    violations = board.wip_violations({"doing": 2})
    assert violations == {"doing": 1}
    assert board.wip_violations({}) == {}
