"""اختبارات luna_progress_bar — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_progress_bar import (
    ProgressBar,
    format_bytes,
    simple_bar,
    spinner_frame,
)


def test_simple_bar():
    assert simple_bar(0.5, width=10) == "#####-----"
    assert simple_bar(0.0) == "--------------------"
    assert simple_bar(1.0) == "####################"


def test_simple_bar_errors():
    try:
        simple_bar(1.5)
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        simple_bar(0.5, width=0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_progress_start():
    p = ProgressBar(100, start_time=1000.0)
    assert p.value == 0
    assert p.percent() == 0.0
    assert "[" + "-" * 30 + "]" in p.render()


def test_progress_midpoint():
    p = ProgressBar(100, start_time=1000.0)
    p.update(50)
    assert p.percent() == 50.0
    assert p.fraction == 0.5
    assert "#" * 15 in p.render()
    assert "(50/100)" in p.render()


def test_progress_increment_and_clamp():
    p = ProgressBar(10, start_time=0.0)
    p.increment()
    p.increment(4)
    assert p.value == 5
    p.update(999)
    assert p.value == 10


def test_progress_negative_update():
    p = ProgressBar(10, start_time=0.0)
    try:
        p.update(-1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_progress_invalid_total():
    for bad_total in [0, -5]:
        try:
            ProgressBar(bad_total)
            assert False, "expected ValueError"
        except ValueError:
            pass


def test_eta_known_time():
    p = ProgressBar(100, start_time=0.0, show_eta=True)
    p.update(50)
    rendered = p.render(now=10.0)
    assert "ETA: 10s" in rendered
    assert p.eta(now=10.0) == 10.0


def test_eta_before_start():
    p = ProgressBar(100, start_time=0.0, show_eta=True)
    assert p.eta(now=5.0) is None
    assert p.format_eta(now=5.0) == "؟"


def test_elapsed():
    p = ProgressBar(10, start_time=100.0)
    assert p.elapsed(now=105.0) == 5.0


def test_reset():
    p = ProgressBar(10, start_time=0.0)
    p.update(5)
    p.reset(start_time=50.0)
    assert p.value == 0
    assert p.elapsed(now=52.0) == 2.0


def test_spinner_frame_cycles():
    seq = [spinner_frame(i) for i in range(4)]
    assert seq == ["|", "/", "-", "\\"]
    assert spinner_frame(4) == "|"


def test_format_bytes():
    assert format_bytes(500) == "500 B"
    assert format_bytes(2048) == "2.0 KB"
    assert format_bytes(5 * 1024 * 1024) == "5.0 MB"
