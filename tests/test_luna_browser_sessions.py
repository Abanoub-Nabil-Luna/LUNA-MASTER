from __future__ import annotations

import hashlib
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from agents.luna_browser_sessions import BrowserSessionError, BrowserSessionRegistry  # noqa: E402


class FakeAgent:
    def __init__(self, profile_dir: Path):
        self.profile_dir = profile_dir
        self._thread = None
        self.close_calls = 0

    def close(self):
        self.close_calls += 1


def test_registry_creates_one_agent_per_owner_and_separate_profiles(tmp_path):
    created = []

    def factory(profile):
        agent = FakeAgent(profile)
        created.append(agent)
        return agent

    registry = BrowserSessionRegistry(tmp_path / "profiles", factory)
    first = registry.get("chat-one")
    assert registry.get("chat-one") is first
    second = registry.get("chat-two")

    assert first is not second
    assert len(created) == 2
    assert first.profile_dir != second.profile_dir
    assert first.profile_dir.name == hashlib.sha256(b"chat-one").hexdigest()
    assert first.profile_dir.parent == (tmp_path / "profiles").resolve()


def test_registry_rejects_path_traversal_and_control_characters(tmp_path):
    registry = BrowserSessionRegistry(tmp_path / "profiles", FakeAgent)
    for owner in ("../outside", "a/b", "a\\b", "", "two words", "x\n"):
        with pytest.raises(BrowserSessionError):
            registry.get(owner)


def test_close_owner_closes_and_removes_only_that_profiles_directory(tmp_path):
    registry = BrowserSessionRegistry(tmp_path / "profiles", FakeAgent)
    first = registry.get("chat-one")
    second = registry.get("chat-two")
    first_profile = first.profile_dir
    second_profile = second.profile_dir

    assert registry.close_owner("chat-one") is True
    assert first.close_calls == 1
    assert not first_profile.exists()
    assert second_profile.is_dir()
    assert registry.get("chat-two") is second
    assert registry.close_owner("chat-one") is False


def test_close_all_continues_after_one_close_failure(tmp_path):
    class FailingAgent(FakeAgent):
        def close(self):
            self.close_calls += 1
            if self.profile_dir.name == hashlib.sha256(b"bad").hexdigest():
                raise RuntimeError("close failed")

    registry = BrowserSessionRegistry(tmp_path / "profiles", FailingAgent)
    registry.get("bad")
    good = registry.get("good")

    assert registry.close_all() == 1
    assert good.close_calls == 1
    assert registry.owners() == ("bad",)


def test_close_does_not_delete_profile_while_worker_is_still_alive(tmp_path):
    registry = BrowserSessionRegistry(tmp_path / "profiles", FakeAgent)
    agent = registry.get("busy")
    live = threading.Event()
    blocker = threading.Thread(target=live.wait, daemon=True)
    blocker.start()
    agent._thread = blocker

    profile = agent.profile_dir
    assert registry.close_owner("busy") is True
    assert profile.is_dir()
    live.set()
    blocker.join(timeout=1)


def test_symlinked_profile_root_is_rejected(tmp_path):
    real_root = tmp_path / "real"
    real_root.mkdir()
    alias = tmp_path / "alias"
    try:
        alias.symlink_to(real_root, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Directory symlinks are unavailable on this Windows runner.")
    registry = BrowserSessionRegistry(alias, FakeAgent)

    with pytest.raises(BrowserSessionError):
        registry.get("chat-one")


def test_concurrent_get_returns_one_agent_for_the_same_session(tmp_path):
    created = []

    def factory(profile):
        agent = FakeAgent(profile)
        created.append(agent)
        return agent

    registry = BrowserSessionRegistry(tmp_path / "profiles", factory)
    with ThreadPoolExecutor(max_workers=8) as pool:
        agents = list(pool.map(lambda _index: registry.get("same-session"), range(24)))

    assert len(created) == 1
    assert all(agent is created[0] for agent in agents)



def test_app_shutdown_preserves_session_profile_for_the_next_launch(tmp_path):
    registry = BrowserSessionRegistry(tmp_path / "profiles", FakeAgent)
    agent = registry.get("persistent-chat")
    profile = agent.profile_dir

    assert registry.close_all() == 1
    assert agent.close_calls == 1
    assert profile.is_dir()

    next_launch = BrowserSessionRegistry(tmp_path / "profiles", FakeAgent)
    reopened = next_launch.get("persistent-chat")
    assert reopened.profile_dir == profile
    assert reopened is not agent
    assert next_launch.close_owner("persistent-chat") is True
    assert not profile.exists()
