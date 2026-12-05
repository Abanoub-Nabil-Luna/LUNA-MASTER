from __future__ import annotations

import json
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from luna_google_calendar import (
    CALENDAR_READONLY_SCOPE,
    GoogleCalendarClient,
    GoogleCalendarError,
    _format_event,
    _parse_rfc3339,
)
from luna_integrations import IntegrationHub
from loky_agent_loop import Tool, ToolAgent


class FakeRequest:
    def __init__(self, payload):
        self.payload = payload

    def execute(self):
        return self.payload


class FakeEvents:
    def __init__(self, pages):
        self.pages = list(pages)
        self.calls = []

    def list(self, **kwargs):
        self.calls.append(kwargs)
        page_index = len(self.calls) - 1
        return FakeRequest(self.pages[min(page_index, len(self.pages) - 1)])


class FakeService:
    def __init__(self, pages):
        self.event_api = FakeEvents(pages)

    def events(self):
        return self.event_api


def test_calendar_scope_is_read_only():
    assert CALENDAR_READONLY_SCOPE == "https://www.googleapis.com/auth/calendar.readonly"


def test_datetime_parser_requires_timezone_and_normalizes_to_utc():
    value = _parse_rfc3339("2026-12-05T09:30:00+02:00", "start")
    assert value == datetime(2026, 12, 5, 7, 30, tzinfo=timezone.utc)
    with pytest.raises(GoogleCalendarError, match="المنطقة الزمنية"):
        _parse_rfc3339("2026-12-05T09:30:00", "start")
    with pytest.raises(GoogleCalendarError):
        _parse_rfc3339("not-a-date", "start")


def test_event_formatter_returns_bounded_fields_and_omits_attendees():
    row = _format_event({
        "id": "event-1",
        "summary": "Project meeting",
        "description": "a" * 2000,
        "start": {"dateTime": "2026-12-05T09:00:00+02:00", "timeZone": "Africa/Cairo"},
        "end": {"dateTime": "2026-12-05T10:00:00+02:00"},
        "attendees": [{"email": "private@example.com"}],
        "htmlLink": "https://calendar.google.com/calendar/event?eid=abc",
    })
    assert row["id"] == "event-1"
    assert len(row["description"]) == 1500
    assert "attendees" not in row
    assert row["time_zone"] == "Africa/Cairo"


def test_list_events_uses_scoped_approval_and_read_only_primary_calendar():
    events = [
        {"id": "1", "summary": "First", "start": {"dateTime": "2026-12-05T09:00:00Z"}},
        {"id": "2", "summary": "Second", "start": {"dateTime": "2026-12-05T10:00:00Z"}},
    ]
    service = FakeService([{"items": events}])
    approvals = []
    client = GoogleCalendarClient(
        "unused-client.json",
        "unused-token.json",
        authorize=approvals.append,
    )
    client._build_service = lambda: service

    result = client.list_events(
        "2026-12-05T09:00:00+00:00",
        "2026-12-05T11:00:00+00:00",
        max_results=2,
    )
    assert approvals == ["events.list:primary"]
    assert result["access"] == "read-only"
    assert result["count"] == 2
    assert [item["summary"] for item in result["events"]] == ["First", "Second"]
    params = service.event_api.calls[0]
    assert params["calendarId"] == "primary"
    assert params["singleEvents"] is True
    assert params["orderBy"] == "startTime"
    assert params["timeMin"] == "2026-12-05T09:00:00Z"
    assert params["timeMax"] == "2026-12-05T11:00:00Z"


def test_list_events_rejects_invalid_ranges_before_network():
    calls = []
    client = GoogleCalendarClient("unused", "unused", authorize=calls.append)
    with pytest.raises(GoogleCalendarError, match="بعد بدايتها"):
        client.list_events(
            "2026-12-05T12:00:00Z",
            "2026-12-05T11:00:00Z",
        )
    with pytest.raises(GoogleCalendarError, match="366"):
        client.list_events(
            "2026-01-01T00:00:00Z",
            "2027-02-01T00:00:00Z",
        )
    assert calls == []


def test_upcoming_range_is_bounded_to_90_days(monkeypatch):
    client = GoogleCalendarClient("unused", "unused")
    captured = {}
    client.list_events = lambda start, end, max_results=25: captured.update(
        {"start": start, "end": end, "max_results": max_results}
    ) or {"count": 0, "events": []}
    result = client.list_upcoming(days=30, max_results=7)
    assert result["count"] == 0
    assert captured["end"] - captured["start"] == timedelta(days=30)
    assert captured["max_results"] == 7
    with pytest.raises(GoogleCalendarError):
        client.list_upcoming(days=91)


def test_calendar_tools_are_hidden_until_desktop_oauth_file_is_configured(tmp_path):
    unconfigured = IntegrationHub(env={})
    assert "google_calendar_upcoming" not in {
        item["name"] for item in unconfigured.tool_specs()
    }
    status = {item["name"]: item for item in unconfigured.status()}
    assert status["google_calendar"]["state"] == "needs_setup"

    oauth_file = tmp_path / "oauth-client.json"
    oauth_file.write_text(json.dumps({"installed": {
        "client_id": "test-client-id",
        "client_secret": "test-secret",
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "redirect_uris": ["http://localhost"],
    }}), encoding="utf-8")
    configured = IntegrationHub(env={
        "LUNA_GOOGLE_OAUTH_CLIENT_FILE": str(oauth_file),
        "LUNA_GOOGLE_TOKEN_FILE": str(tmp_path / "private" / "token.json"),
    })
    tools = {item["name"]: item for item in configured.tool_specs()}
    assert {"google_calendar_upcoming", "google_calendar_range"} <= set(tools)
    assert tools["google_calendar_upcoming"]["permission"] == "network"
    assert tools["google_calendar_upcoming"]["always_confirm"] is True
    assert tools["google_calendar_range"]["always_confirm"] is True
    assert {item["name"]: item for item in configured.status()}["google_calendar"]["state"] == "configured"


def test_calendar_agent_approval_is_scoped_to_read_only_primary_events():
    captured = []
    tool = Tool(
        name="google_calendar_upcoming",
        description="Read upcoming Google Calendar events.",
        params={"days": "1-90", "max_results": "1-50"},
        fn=lambda args: "{}",
        risk="costly",
        always_confirm=True,
        permission="network",
    )
    agent = ToolAgent(
        llm=lambda messages, **kwargs: "{}",
        tools=[tool],
        confirm=lambda prompt: True,
        grant_permission=lambda permission, detail: (
            captured.append((permission, detail)) or True
        ),
    )
    allowed, reason = agent._permission(tool, {"days": 7, "max_results": 10})
    assert allowed is True
    assert reason == ""
    assert captured == [("network", "Google Calendar: events.list:primary")]


def test_oauth_token_path_is_not_inside_repo_by_default(monkeypatch):
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    hub = IntegrationHub(env={})
    token_path = hub._google_calendar_token_file()
    assert "luna-master" in str(token_path).lower()
    assert "google_calendar_token.json" in str(token_path)


def test_google_calendar_integration_test_performs_live_read_only_query(tmp_path):
    oauth_file = tmp_path / "oauth-client.json"
    oauth_file.write_text(json.dumps({"installed": {
        "client_id": "test-client-id",
        "client_secret": "test-secret",
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "redirect_uris": ["http://localhost"],
    }}), encoding="utf-8")
    hub = IntegrationHub(
        env={"LUNA_GOOGLE_OAUTH_CLIENT_FILE": str(oauth_file)},
        network_authorizer=lambda name, operation: True,
    )

    class FakeCalendar:
        def list_upcoming(self, days, max_results):
            return {"count": 2, "events": [], "access": "read-only"}

    hub.google_calendar = lambda: FakeCalendar()
    result = hub.test("google_calendar")
    assert "2" in result
    assert "قراءة فقط" in result
