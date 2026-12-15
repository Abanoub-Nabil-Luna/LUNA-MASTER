# -*- coding: utf-8 -*-
"""اختبارات LOKY-158 — جسر MCP (تحقق أمني بلا SDK ولا اتصال حقيقي)."""
from __future__ import annotations

import sys
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
INTEGRATION = REPO / "modules" / "integration"
for p in (str(REPO), str(INTEGRATION)):
    if p not in sys.path:
        sys.path.insert(0, p)

import loky_mcp_client as lmc  # noqa: E402


def test_feature_identity():
    assert "LOKY-158" in (lmc.__doc__ or "")


def test_stdio_allowlist_enforced():
    ok = lmc.validate_server_config({"name": "fs", "transport": "stdio", "command": ["python", "-m", "mcp_server"]})
    assert ok["status"] == "ok"
    bad = lmc.validate_server_config({"name": "fs", "transport": "stdio", "command": ["cmd", "/c", "x"]})
    assert bad["status"] == "rejected" and bad["reason"] == "executable_not_allowed"


def test_http_loopback_only():
    ok = lmc.validate_server_config({"name": "local", "transport": "http", "url": "http://127.0.0.1:8765/v1"})
    assert ok["status"] == "ok"
    bad = lmc.validate_server_config({"name": "remote", "transport": "http", "url": "https://example.com/v1"})
    assert bad["status"] == "rejected" and bad["reason"] == "non_loopback_url_blocked"


def test_unknown_transport_rejected():
    out = lmc.validate_server_config({"name": "x", "transport": "websocket", "url": "ws://127.0.0.1:1"})
    assert out["status"] == "rejected" and out["reason"] == "transport_not_allowed"


def test_secret_patterns_rejected():
    out = lmc.validate_server_config({"name": "x", "transport": "stdio", "command": ["python"], "env": {"K": "password=123"}})
    assert out["status"] == "rejected" and out["reason"] == "secret_pattern_blocked"


def test_invalid_names_rejected():
    assert lmc.validate_server_config({"name": "", "transport": "stdio", "command": ["python"]})["status"] == "rejected"
    assert lmc.validate_server_config({"name": "has space", "transport": "stdio", "command": ["python"]})["status"] == "rejected"
    assert lmc.validate_server_config("not a dict")["status"] == "rejected"


def test_plan_connections_aggregates():
    plan = lmc.plan_connections([
        {"name": "a", "transport": "stdio", "command": ["python"]},
        {"name": "b", "transport": "http", "url": "https://evil.com"},
    ])
    assert plan["accepted"] == 1 and plan["rejected"] == 1
    assert plan["servers"][1]["reason"] == "non_loopback_url_blocked"


def test_bridge_without_sdk_is_honest():
    out = lmc.McpBridge(mcp_module=None).list_tools()
    assert out["status"] == "unavailable_needs_setup"


def test_bridge_with_injected_session():
    class FakeSession:
        def list_tools(self):
            return ["search", "files"]

    out = lmc.McpBridge(mcp_module=object()).list_tools(session=FakeSession())
    assert out["status"] == "ok" and out["tools"] == ["search", "files"]


def test_bridge_session_error_reported():
    class Broken:
        def list_tools(self):
            raise RuntimeError("انقطع الاتصال")

    out = lmc.McpBridge(mcp_module=object()).list_tools(session=Broken())
    assert out["status"] == "error_bridge_failed" and out["tools"] == []



def test_secret_detection_uses_canonical_patterns_for_google_aws_slack_and_bearer():
    samples = [
        "AIza" + "A" * 32,
        "AKIA" + "B" * 16,
        "xoxb-" + "c" * 24,
        "Bearer " + "d" * 28,
    ]
    for secret in samples:
        result = lmc.validate_server_config({
            "name": "local", "transport": "stdio", "command": ["python"],
            "env": {"TOKEN": secret},
        })
        assert result["status"] == "rejected"
        assert result["reason"] == "secret_pattern_blocked"
