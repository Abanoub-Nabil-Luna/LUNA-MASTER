from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))

import pytest  # noqa: E402

from luna_avatar_gaze import (  # noqa: E402
    GAZE_SOURCES,
    GazePolicy,
    element_center,
    semantic_offset,
)


def test_element_center_computes_rect_midpoint():
    assert element_center((100, 200, 300, 400)) == (200.0, 300.0)


def test_element_center_rejects_degenerate_rects():
    with pytest.raises(ValueError):
        element_center((10, 10, 10, 500))
    with pytest.raises(ValueError):
        element_center((0, 0, 100,))  # type: ignore[arg-type]


def test_semantic_offsets_are_stable_and_validated():
    up_x, up_y = semantic_offset("up_thinking")
    down_x, down_y = semantic_offset("down_hesitant")
    assert up_y < 0 < down_y  # up is negative on screen coordinates
    assert up_x == 0.0 and down_x == 0.0
    with pytest.raises(ValueError):
        semantic_offset("sideways_glance")


def test_priority_task_beats_element_cursor_and_semantic():
    policy = GazePolicy()
    policy.set_cursor(500, 400, now_ms=0)
    policy.set_semantic("up_thinking", now_ms=10)
    policy.set_element((100, 100, 200, 200), now_ms=20)
    policy.set_task_point(900, 300, now_ms=30)

    decision = policy.resolve(now_ms=40)
    assert decision.source == "task_point"
    assert decision.target == (900.0, 300.0)


def test_element_wins_over_cursor_and_semantic():
    policy = GazePolicy()
    policy.set_cursor(500, 400, now_ms=0)
    policy.set_semantic("up_thinking", now_ms=10)
    policy.set_element((100, 100, 200, 200), now_ms=20)

    decision = policy.resolve(now_ms=30)
    assert decision.source == "element"
    assert decision.target == element_center((100, 100, 200, 200))


def test_semantic_glance_used_when_no_screen_target_is_active():
    policy = GazePolicy()
    policy.set_cursor(10, 10, now_ms=0)
    policy.set_semantic("down_hesitant", now_ms=100)

    decision = policy.resolve(now_ms=1400)  # cursor hold expired (1200ms)
    assert decision.source == "semantic"
    assert decision.semantic == "down_hesitant"
    assert decision.target is None


def test_cursor_only_tracks_while_fresh():
    policy = GazePolicy(cursor_hold_ms=500)
    policy.set_cursor(42, 24, now_ms=0)
    assert policy.resolve(now_ms=300).source == "cursor"
    assert policy.resolve(now_ms=800).source == "neutral"


def test_expired_holds_return_to_neutral_with_settle():
    policy = GazePolicy()
    policy.set_task_point(1, 2, now_ms=0)
    assert policy.resolve(now_ms=100).source == "task_point"
    decision = policy.resolve(now_ms=10_000)
    assert decision.source == "neutral"
    assert decision.target is None
    # The stale task point must not resurrect itself.
    assert policy.resolve(now_ms=10_100).source == "neutral"


def test_clear_drops_only_requested_source():
    policy = GazePolicy()
    policy.set_task_point(1, 2, now_ms=0)
    policy.set_cursor(3, 4, now_ms=0)
    assert policy.clear("task_point") is True
    assert policy.resolve(now_ms=1).source == "cursor"
    with pytest.raises(ValueError):
        policy.clear("neutral")
    with pytest.raises(ValueError):
        policy.clear("not-a-source")


def test_clear_all_and_sources_contract():
    policy = GazePolicy()
    policy.set_task_point(1, 2, now_ms=0)
    policy.clear_all()
    assert policy.resolve(now_ms=0).source == "neutral"
    assert GAZE_SOURCES == ("task_point", "element", "semantic", "cursor", "neutral")

def test_request_specific_hold_duration_overrides_default_and_expires():
    policy = GazePolicy(task_hold_ms=2600)
    policy.set_task_point(10, 20, now_ms=100, hold_ms=400)

    active = policy.resolve(now_ms=450)
    assert active.source == "task_point"
    assert active.hold_remaining_ms == 50

    assert policy.resolve(now_ms=501).source == "neutral"


def test_request_specific_hold_duration_is_bounded():
    policy = GazePolicy()
    policy.set_semantic("up_thinking", now_ms=0, hold_ms=1)
    decision = policy.resolve(now_ms=100)
    assert decision.source == "semantic"
    assert decision.hold_remaining_ms == 150
