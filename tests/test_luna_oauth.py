from __future__ import annotations

import asyncio
import http.client
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

import luna_oauth as oauth  # noqa: E402


def _sdk_models():
    from mcp.shared.auth import OAuthClientInformationFull, OAuthToken

    return OAuthClientInformationFull, OAuthToken


def test_token_store_roundtrips_tokens_and_static_client_information(tmp_path):
    OAuthClientInformationFull, OAuthToken = _sdk_models()
    store = oauth.MCPTokenStorage(
        "slack",
        "https://mcp.slack.com/mcp",
        root=tmp_path,
    )
    client_info = OAuthClientInformationFull(
        client_id="veio-test-client",
        client_secret="client-secret-never-log",
        token_endpoint_auth_method="client_secret_post",
        redirect_uris=["http://127.0.0.1:18765/oauth/callback"],
        response_types=["code"],
        grant_types=["authorization_code", "refresh_token"],
        scope="channels:read channels:history",
        application_type="native",
    )
    tokens = OAuthToken(
        access_token="access-token-never-log",
        refresh_token="refresh-token-never-log",
        expires_in=3600,
        scope="channels:read channels:history",
    )

    asyncio.run(store.set_client_info(client_info))
    asyncio.run(store.set_tokens(tokens))

    reloaded = oauth.MCPTokenStorage(
        "slack",
        "https://mcp.slack.com/mcp",
        root=tmp_path,
    )
    saved_info = asyncio.run(reloaded.get_client_info())
    saved_tokens = asyncio.run(reloaded.get_tokens())
    assert saved_info is not None
    assert saved_info.client_id == "veio-test-client"
    assert saved_info.client_secret == "client-secret-never-log"
    assert saved_tokens is not None
    assert saved_tokens.access_token == "access-token-never-log"
    assert saved_tokens.refresh_token == "refresh-token-never-log"
    assert reloaded.has_saved_session()

    payload = reloaded.path.read_bytes()
    if os.name == "nt":
        assert payload.startswith(oauth._DPAPI_MAGIC)
        assert b"access-token-never-log" not in payload
        assert b"client-secret-never-log" not in payload
    else:
        assert payload.startswith(oauth._PLAIN_MAGIC)
        assert reloaded.path.stat().st_mode & 0o077 == 0


def test_token_store_is_bound_to_one_server_and_rejects_moved_blob(tmp_path):
    first = oauth.MCPTokenStorage(
        "slack",
        "https://mcp.slack.com/mcp",
        root=tmp_path,
    )
    second = oauth.MCPTokenStorage(
        "notion",
        "https://mcp.notion.com/mcp",
        root=tmp_path,
    )
    first.path.parent.mkdir(parents=True, exist_ok=True)
    first.path.write_bytes(first._encode(
        b'{"version":1,"server_name":"slack","server_url":"https://mcp.slack.com/mcp",'
        b'"tokens":null,"client_info":null}'
    ))
    second.path.parent.mkdir(parents=True, exist_ok=True)
    second.path.write_bytes(first.path.read_bytes())

    with pytest.raises(oauth.OAuthMCPError, match="لا يطابق"):
        second._read_document()


def test_token_store_rejects_unknown_or_tampered_blob(tmp_path):
    store = oauth.MCPTokenStorage(
        "slack",
        "https://mcp.slack.com/mcp",
        root=tmp_path,
    )
    store.path.parent.mkdir(parents=True, exist_ok=True)
    store.path.write_bytes(b"not-a-veio-oauth-store")
    with pytest.raises(oauth.OAuthMCPError, match="غير معروفة"):
        store._read_document()


def test_oauth_requires_https_and_valid_server_identity(tmp_path):
    with pytest.raises(oauth.OAuthMCPError, match="HTTPS"):
        oauth.MCPTokenStorage("slack", "http://mcp.slack.com/mcp", root=tmp_path)
    with pytest.raises(oauth.OAuthMCPError, match="اسم خادم"):
        oauth.MCPTokenStorage("../slack", "https://mcp.slack.com/mcp", root=tmp_path)


def test_loopback_callback_uses_exact_local_redirect_and_returns_code_and_state():
    callback = oauth._LoopbackCallback(port=0, timeout=3)
    callback._start()
    try:
        assert callback.redirect_uri == (
            f"http://127.0.0.1:{callback.port}/oauth/callback"
        )
        connection = http.client.HTTPConnection("127.0.0.1", callback.port, timeout=3)
        connection.request(
            "GET",
            "/oauth/callback?code=one-time-code&state=csrf-state&iss=https%3A%2F%2Fauth.example",
        )
        response = connection.getresponse()
        assert response.status == 200
        response.read()
        connection.close()

        result = asyncio.run(callback.callback())
        assert result.code == "one-time-code"
        assert result.state == "csrf-state"
        assert result.iss == "https://auth.example"
    finally:
        callback.close()


def test_static_oauth_client_is_saved_before_any_network_request(tmp_path):
    client = oauth.OAuthMCPClient(
        "slack",
        "https://mcp.slack.com/mcp",
        env={
            "VEIO_SLACK_OAUTH_CLIENT_ID": "client-id",
            "VEIO_SLACK_OAUTH_CLIENT_SECRET": "client-secret",
        },
        scope="channels:read channels:history",
        client_id_env="VEIO_SLACK_OAUTH_CLIENT_ID",
        client_secret_env="VEIO_SLACK_OAUTH_CLIENT_SECRET",
        token_endpoint_auth_method="client_secret_post",
        storage_root=tmp_path,
        authorize=lambda _operation: None,
        callback_port=18765,
    )
    callback = None
    try:
        _, provider, callback = asyncio.run(client._prepare_provider())
        assert provider is not None
        saved = asyncio.run(client.storage.get_client_info())
        assert saved is not None
        assert saved.client_id == "client-id"
        assert saved.client_secret == "client-secret"
        assert saved.token_endpoint_auth_method == "client_secret_post"
        assert saved.redirect_uris[0].path == "/oauth/callback"
        assert saved.redirect_uris[0].host == "127.0.0.1"
        assert client.storage.has_saved_session() is False
    finally:
        if callback is not None:
            callback.close()



def test_oauth_missing_client_id_fails_before_opening_callback(tmp_path, monkeypatch):
    client = oauth.OAuthMCPClient(
        "slack",
        "https://mcp.slack.com/mcp",
        env={},
        client_id_env="VEIO_SLACK_OAUTH_CLIENT_ID",
        storage_root=tmp_path,
        authorize=lambda _operation: None,
    )
    started = {"value": False}

    class Callback:
        def __init__(self, *_args, **_kwargs):
            pass

        def _start(self):
            started["value"] = True

        def close(self):
            pass

    monkeypatch.setattr(oauth, "_LoopbackCallback", Callback)
    with pytest.raises(oauth.OAuthMCPError, match="Client ID"):
        asyncio.run(client._prepare_provider())
    assert started["value"] is False


def test_oauth_provider_setup_failure_closes_loopback_listener(tmp_path, monkeypatch):
    client = oauth.OAuthMCPClient(
        "slack",
        "https://mcp.slack.com/mcp",
        env={
            "VEIO_SLACK_OAUTH_CLIENT_ID": "client-id",
            "VEIO_SLACK_OAUTH_CLIENT_SECRET": "client-secret",
        },
        client_id_env="VEIO_SLACK_OAUTH_CLIENT_ID",
        client_secret_env="VEIO_SLACK_OAUTH_CLIENT_SECRET",
        token_endpoint_auth_method="client_secret_post",
        storage_root=tmp_path,
        authorize=lambda _operation: None,
        callback_port=0,
    )
    callback_instances = []
    original = oauth._LoopbackCallback

    class TrackedCallback(original):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            callback_instances.append(self)

    async def fail_set_client_info(_info):
        raise OSError("simulated storage failure")

    monkeypatch.setattr(oauth, "_LoopbackCallback", TrackedCallback)
    monkeypatch.setattr(client.storage, "set_client_info", fail_set_client_info)
    with pytest.raises(OSError, match="simulated storage failure"):
        asyncio.run(client._prepare_provider())
    assert len(callback_instances) == 1
    assert callback_instances[0]._server is None
    assert callback_instances[0]._thread is None



def test_disconnect_removes_saved_oauth_credentials_synchronously(tmp_path):
    OAuthClientInformationFull, OAuthToken = _sdk_models()
    client = oauth.OAuthMCPClient(
        "slack",
        "https://mcp.slack.com/mcp",
        env={},
        storage_root=tmp_path,
        authorize=lambda _operation: None,
    )
    client_info = OAuthClientInformationFull(
        client_id="veio-test-client",
        redirect_uris=["http://127.0.0.1:18765/oauth/callback"],
        response_types=["code"],
        grant_types=["authorization_code", "refresh_token"],
        token_endpoint_auth_method="none",
        application_type="native",
    )
    tokens = OAuthToken(
        access_token="access-token-for-disconnect-test",
        refresh_token="refresh-token-for-disconnect-test",
        expires_in=3600,
    )
    asyncio.run(client.storage.set_client_info(client_info))
    asyncio.run(client.storage.set_tokens(tokens))
    store_path = client.storage.path
    assert client.has_saved_session() is True
    assert store_path.is_file()

    client.clear_credentials()

    assert store_path.exists() is False
    assert client.has_saved_session() is False


def test_token_store_rejects_symlinked_parent_directory(tmp_path):
    _, _ = _sdk_models()
    real_parent = tmp_path / "real-oauth-parent"
    real_parent.mkdir()
    linked_parent = tmp_path / "linked-oauth-parent"
    try:
        linked_parent.symlink_to(real_parent, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Directory symlinks are not available in this test environment.")

    store = oauth.MCPTokenStorage(
        "slack", "https://mcp.slack.com/mcp", root=linked_parent / "oauth"
    )
    with pytest.raises(oauth.OAuthMCPError, match="رابط"):
        asyncio.run(store.get_tokens())


def test_token_and_client_info_updates_are_serialized_across_instances(tmp_path):
    OAuthClientInformationFull, OAuthToken = _sdk_models()
    token_store = oauth.MCPTokenStorage(
        "slack", "https://mcp.slack.com/mcp", root=tmp_path
    )
    client_info = OAuthClientInformationFull(
        client_id="veio-concurrent-client",
        redirect_uris=["http://127.0.0.1:18765/oauth/callback"],
        response_types=["code"],
        grant_types=["authorization_code", "refresh_token"],
        token_endpoint_auth_method="none",
        application_type="native",
    )
    tokens = OAuthToken(
        access_token="concurrent-access-token",
        refresh_token="concurrent-refresh-token",
        expires_in=3600,
    )

    def write_tokens():
        store = oauth.MCPTokenStorage(
            "slack", "https://mcp.slack.com/mcp", root=tmp_path
        )
        asyncio.run(store.set_tokens(tokens))

    def write_client_info():
        store = oauth.MCPTokenStorage(
            "slack", "https://mcp.slack.com/mcp", root=tmp_path
        )
        asyncio.run(store.set_client_info(client_info))

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(write_tokens)
        second = pool.submit(write_client_info)
        first.result()
        second.result()

    reloaded = oauth.MCPTokenStorage(
        "slack", "https://mcp.slack.com/mcp", root=tmp_path
    )
    assert asyncio.run(reloaded.get_tokens()).access_token == "concurrent-access-token"
    assert asyncio.run(reloaded.get_client_info()).client_id == "veio-concurrent-client"

def _stub_oauth_tool_client(authorizations, executions):
    client = oauth.OAuthMCPClient.__new__(oauth.OAuthMCPClient)
    client.server_name = "oauth-test"
    client.usage_log = None
    client.authorize = lambda operation: authorizations.append(operation)
    client._run_sync = lambda factory: executions.append(factory) or "ok"
    return client


def test_oauth_mcp_tool_rejects_credential_payload_before_approval_or_network():
    authorizations = []
    executions = []
    client = _stub_oauth_tool_client(authorizations, executions)
    secret = "ghp_" + "Z" * 28

    with pytest.raises(oauth.OAuthMCPError, match="بيانات اعتماد"):
        client.call_tool("search", {"github_token": secret})

    assert authorizations == []
    assert executions == []


def test_oauth_mcp_tool_rejects_non_json_and_oversized_arguments_before_approval():
    authorizations = []
    executions = []
    client = _stub_oauth_tool_client(authorizations, executions)

    with pytest.raises(oauth.OAuthMCPError, match="JSON"):
        client.call_tool("search", {"invalid": object()})
    with pytest.raises(oauth.OAuthMCPError, match="128 KiB"):
        client.call_tool(
            "search",
            {"query": "x" * (oauth._MAX_TOOL_ARGUMENT_BYTES + 1)},
        )

    assert authorizations == []
    assert executions == []


def test_oauth_mcp_tool_binds_one_use_approval_to_canonical_payload_digest():
    authorizations = []
    executions = []
    client = _stub_oauth_tool_client(authorizations, executions)

    class UsageLog:
        def __init__(self):
            self.rows = []

        def record(self, server, operation, scope, decision, error):
            self.rows.append((server, operation, scope, decision, error))

    log = UsageLog()
    client.usage_log = log

    assert client.call_tool("search", {"b": 2, "a": 1}) == "ok"
    assert client.call_tool("search", {"a": 1, "b": 2}) == "ok"
    client.call_tool("search", {"query": "private query one"})
    client.call_tool("search", {"query": "private query two"})

    assert authorizations[0] == authorizations[1]
    assert authorizations[2] != authorizations[3]
    assert all(":arguments_sha256=" in value for value in authorizations)
    assert all("private query" not in value for value in authorizations)
    assert [row[1] for row in log.rows] == ["tools/call:search"] * 4
    assert all("private query" not in repr(row) for row in log.rows)

