from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
sys.path.insert(0, str(CORE))
sys.path.insert(0, str(CORE / "agents"))

import loky_control_sessions as sessions  # noqa: E402


class FakeDriver:
    def __init__(self):
        self.clicks = []

    def size(self):
        return 1000, 800

    def click(self, x, y, *, button="left", clicks=1):
        self.clicks.append((x, y, button, clicks))

    def move(self, x, y):
        return None

    def scroll(self, x, y, dy):
        return None


def _read_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_replay_finishes_as_completed_unverified_not_success(tmp_path):
    driver = FakeDriver()
    replayer = sessions.SessionReplayer(
        driver,
        [{"action": "click", "x": 500, "y": 500}],
        log_dir=tmp_path,
        step_delay=0,
    )

    summary = replayer.run()
    records = _read_jsonl(replayer.log_path)

    assert len(driver.clicks) == 1
    assert "COMPLETED_UNVERIFIED" in summary
    assert "لم يتم التحقق" in summary
    assert records[-1]["replay_outcome"] == "COMPLETED_UNVERIFIED"
    assert records[-1]["verification"] == "unverified"


def test_replay_preview_hides_query_and_fragment_values():
    preview = sessions.build_replay_preview([{
        "action": "open_url",
        "url": "https://example.com/search?q=private-value#access-fragment",
    }])

    assert "https://example.com/search" in preview
    assert "private-value" not in preview
    assert "access-fragment" not in preview


def test_replay_log_and_approval_description_do_not_contain_url_query_values(
    tmp_path, monkeypatch
):
    raw_url = "https://example.com/search?campaign=private-value#fragment"
    opened = []
    approvals = []
    monkeypatch.setattr(
        sessions, "validate_public_http_url", lambda url: urlsplit(url)
    )
    monkeypatch.setattr(sessions.webbrowser, "open", lambda url: opened.append(url))
    monkeypatch.setattr(
        sessions.luna_gate,
        "require",
        lambda permission, description, origin="agent": approvals.append(
            (permission, description, origin)
        ),
    )

    replayer = sessions.SessionReplayer(
        FakeDriver(),
        [{"action": "open_url", "url": raw_url}],
        log_dir=tmp_path,
        step_delay=0,
    )
    replayer.run()
    log_text = replayer.log_path.read_text(encoding="utf-8")

    assert opened == [raw_url]
    assert approvals and approvals[0][0] == "browser"
    assert "private-value" not in approvals[0][1]
    assert "private-value" not in log_text
    assert "fragment" not in log_text


def test_replay_refuses_private_ip_url_before_approval_or_browser_open(
    monkeypatch,
):
    opened = []
    approvals = []
    monkeypatch.setattr(sessions.webbrowser, "open", lambda url: opened.append(url))
    monkeypatch.setattr(
        sessions.luna_gate,
        "require",
        lambda *args, **kwargs: approvals.append((args, kwargs)),
    )

    replayer = sessions.SessionReplayer(
        FakeDriver(),
        [{"action": "open_url", "url": "http://127.0.0.1:8000/admin"}],
        step_delay=0,
    )
    result = replayer.run()

    assert "غير متحقق" in result
    assert opened == []
    assert approvals == []


def test_stopped_replay_is_not_reported_as_completed(tmp_path):
    replayer = sessions.SessionReplayer(
        FakeDriver(),
        [{"action": "click", "x": 500, "y": 500}],
        log_dir=tmp_path,
        step_delay=0,
        should_stop=lambda: True,
    )

    result = replayer.run()
    records = _read_jsonl(replayer.log_path)

    assert "توقفت" in result
    assert records[-1]["replay_outcome"] == "STOPPED_BY_USER"
    assert records[-1]["verification"] == "unverified"
