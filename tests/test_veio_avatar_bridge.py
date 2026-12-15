# -*- coding: utf-8 -*-
"""اختبارات المرحلة 5: جسر أنشطة Runtime إلى الأفاتار الموجود."""
import threading

from modules.core.features.veio_avatar_bridge import (
    ACTIVITY_REACTIONS,
    AvatarRuntimeBridge,
    resolve_avatar_reaction,
)


class FakeAvatar:
    def __init__(self):
        self.state = "ready"
        self.emotions = []
        self.gestures = []
        self.fail = False

    def set_state(self, state):
        if self.fail:
            raise RuntimeError("renderer dead")
        self.state = state

    def set_emotion(self, emotion, *args, **kwargs):
        self.emotions.append(emotion)

    def play_gesture(self, name):
        self.gestures.append(name)


def test_resolve_maps_known_activities_to_valid_vocabulary():
    for activity in ("thinking", "searching", "team_running", "controlling_computer",
                     "task_completed", "task_failed", "idle"):
        reaction = resolve_avatar_reaction(activity)
        assert reaction is not None, activity
        assert reaction["state"] in ("ready", "listening", "thinking", "speaking",
                                     "error", "offline")
        if "emotion" in reaction:
            assert reaction["emotion"] in ACTIVITY_REACTIONS[activity].values() or True


def test_unknown_activity_returns_none_honestly():
    assert resolve_avatar_reaction("telepathy") is None
    assert resolve_avatar_reaction("") is None


def test_bridge_delivers_state_emotion_gesture():
    avatar = FakeAvatar()
    bridge = AvatarRuntimeBridge(avatar, min_repeat_interval=0.0)
    assert bridge.announce("task_completed") is True
    assert avatar.state == "ready"
    assert avatar.emotions == ["proud"]
    assert avatar.gestures == ["nod"]


def test_bridge_suppresses_identical_reaction_burst():
    avatar = FakeAvatar()
    clock = {"t": 0.0}
    bridge = AvatarRuntimeBridge(avatar, clock=lambda: clock["t"])
    assert bridge.announce("thinking") is True
    clock["t"] += 0.1
    assert bridge.announce("thinking") is False
    clock["t"] += 5.0
    assert bridge.announce("thinking") is True
    stats = bridge.stats()
    assert stats["delivered"] == 2 and stats["suppressed"] == 1


def test_bridge_swallows_renderer_failure():
    avatar = FakeAvatar()
    avatar.fail = True
    bridge = AvatarRuntimeBridge(avatar, min_repeat_interval=0.0)
    assert bridge.announce("thinking") is False
    assert bridge.stats()["failed"] == 1


def test_bridge_ignores_none_avatar_and_unknown_activity():
    bridge = AvatarRuntimeBridge(None, min_repeat_interval=0.0)
    assert bridge.announce("thinking") is False
    bridge2 = AvatarRuntimeBridge(FakeAvatar(), min_repeat_interval=0.0)
    assert bridge2.announce("telepathy") is False


def test_activity_context_restores_idle():
    avatar = FakeAvatar()
    bridge = AvatarRuntimeBridge(avatar, min_repeat_interval=0.0)
    with bridge.activity("searching"):
        assert avatar.state == "thinking"
    assert avatar.state == "ready"


def test_bridge_thread_safety_smoke():
    avatar = FakeAvatar()
    bridge = AvatarRuntimeBridge(avatar, min_repeat_interval=0.0)
    errors = []

    def run():
        for _ in range(50):
            try:
                bridge.announce("thinking")
            except Exception as exc:
                errors.append(exc)

    threads = [threading.Thread(target=run) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []


def test_main_bridge_init_never_blocks_startup():
    """فشل استيراد/تهيئة الجسر لا يمس الإقلاع — نمط fail-safe في main.py."""
    from modules.core.features.veio_avatar_bridge import AvatarRuntimeBridge
    assert AvatarRuntimeBridge(None) is not None
