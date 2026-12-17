"""اختبارات luna_time_blocking — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_time_blocking import (
    TimeBlock,
    category_minutes,
    free_time_blocks,
    schedule_blocks,
    total_scheduled,
)


def test_block():
    block = TimeBlock("work", 480, 600)
    assert block.duration() == 120
    other = TimeBlock("lunch", 590, 640)
    assert block.overlaps(other) is True
    after = TimeBlock("rest", 600, 660)
    assert block.overlaps(after) is False


def test_block_errors():
    try:
        TimeBlock("bad", 600, 600)
        assert False
    except ValueError:
        pass


def test_schedule():
    a = TimeBlock("a", 480, 540)
    b = TimeBlock("b", 540, 600)
    c = TimeBlock("c", 530, 560)
    accepted = schedule_blocks([a, b, c])
    assert accepted == [a, b]


def test_free_time():
    blocks = [TimeBlock("a", 480, 540)]
    free = free_time_blocks(blocks, day_start=480, day_end=660)
    assert free == [(540, 660)]


def test_totals():
    blocks = [TimeBlock("a", 480, 540), TimeBlock("b", 540, 600)]
    assert total_scheduled(blocks) == 120
    assert category_minutes(blocks) == {"a": 60, "b": 60}

