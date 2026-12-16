# -*- coding: utf-8 -*-
"""Security and lifecycle tests for OAuth state, redirect and PKCE validation."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlsplit, urlunsplit

import pytest

from modules.integration.oauth_flow_guard import (
    OAuthAttemptState,
    OAuthCallbackStatus,
    OAuthFlowError,
    OAuthFlowGuard,
)


class _Clock:
    def __init__(self):
        self.value = datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += timedelta(seconds=seconds)


PROVIDER = "google"
FINGERPRINT = "a" * 32
CLIENT_ID = "desktop-client-id"
AUTH_ENDPOINT = "https://accounts.example.com/oauth/authorize"
REDIRECT_URI = "http://127.0.0.1:8765/oauth/callback"
SCOPES = ("mail.read", "mail.search")


def _begin(guard, **overrides):
    values = {
        "provider": PROVIDER,
        "account_fingerprint": FINGERPRINT,
        "client_id": CLIENT_ID,
        "authorization_endpoint": AUTH_ENDPOINT,
        "redirect_uri": REDIRECT_URI,
        "scopes": SCOPES,
    }
    values.update(overrides)
    return guard.begin(**values)


def _callback(url, *, code="authorization-code", state=None, error=None):
    parsed = urlsplit(url)
    query = parse_qs(parsed.query)
    current_state = state if state is not None else query["state"][0]
    parts = [f"state={current_state}"]
    if code is not None:
        parts.append(f"code={code}")
    if error is not None:
        parts.append(f"error={error}")
    return REDIRECT_URI + "?" + "&".join(parts)


def test_begin_builds_authorization_url_with_pkce_s256():
    guard = OAuthFlowGuard()
    attempt, url = _begin(guard)
    params = parse_qs(urlsplit(url).query)
    assert params["response_type"] == ["code"]
    assert params["client_id"] == [CLIENT_ID]
    assert params["redirect_uri"] == [REDIRECT_URI]
    assert params["scope"] == ["mail.read mail.search"]
    assert params["code_challenge_method"] == ["S256"]
    assert len(params["code_challenge"][0]) == 43
    assert "code_verifier" not in url
    assert attempt.status is OAuthAttemptState.PENDING
    assert len(attempt.state_digest) == 64


def test_pkce_challenge_is_derived_from_the_hidden_verifier():
    guard = OAuthFlowGuard()
    attempt, url = _begin(guard)
    private_attempt = guard._attempts[attempt.attempt_id]
    import base64
    import hashlib

    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(private_attempt.code_verifier.encode("ascii")).digest()
    ).rstrip(b"=").decode("ascii")
    assert challenge == parse_qs(urlsplit(url).query)["code_challenge"][0]
    assert challenge == attempt.code_challenge


def test_valid_callback_returns_ephemeral_grant_and_consumes_state():
    guard = OAuthFlowGuard()
    attempt, url = _begin(guard)
    callback = _callback(url, code="code-123")
    result = guard.validate_callback(attempt.attempt_id, callback)
    assert result.status is OAuthCallbackStatus.ACCEPTED
    assert result.reason_code == "callback_accepted"
    assert result.grant is not None
    assert result.grant.authorization_code == "code-123"
    assert result.grant.code_verifier
    assert result.attempt.status is OAuthAttemptState.AUTHORIZED
    assert result.grant.safe_summary()["authorization_code_present"] is True
    assert "code-123" not in repr(result.grant)
    assert "code_verifier" not in repr(result.to_dict())


def test_valid_callback_cannot_be_replayed():
    guard = OAuthFlowGuard()
    attempt, url = _begin(guard)
    callback = _callback(url)
    first = guard.validate_callback(attempt.attempt_id, callback)
    second = guard.validate_callback(attempt.attempt_id, callback)
    assert first.status is OAuthCallbackStatus.ACCEPTED
    assert second.status is OAuthCallbackStatus.REJECTED
    assert second.reason_code == "callback_replayed"
    assert second.grant is None


def test_state_mismatch_rejects_callback_without_consuming_attempt():
    guard = OAuthFlowGuard()
    attempt, url = _begin(guard)
    result = guard.validate_callback(
        attempt.attempt_id,
        _callback(url, state="attacker-controlled-state"),
    )
    assert result.status is OAuthCallbackStatus.REJECTED
    assert result.reason_code == "state_mismatch"
    assert guard.inspect(attempt.attempt_id).status is OAuthAttemptState.PENDING


def test_missing_state_rejects_callback():
    guard = OAuthFlowGuard()
    attempt, url = _begin(guard)
    callback = REDIRECT_URI + "?code=authorization-code"
    result = guard.validate_callback(attempt.attempt_id, callback)
    assert result.reason_code == "state_missing"
    assert result.status is OAuthCallbackStatus.REJECTED


def test_duplicate_state_parameters_are_rejected():
    guard = OAuthFlowGuard()
    attempt, url = _begin(guard)
    state = parse_qs(urlsplit(url).query)["state"][0]
    callback = REDIRECT_URI + f"?state={state}&state={state}&code=code"
    result = guard.validate_callback(attempt.attempt_id, callback)
    assert result.reason_code == "state_missing"
    assert result.status is OAuthCallbackStatus.REJECTED


def test_wrong_redirect_origin_is_rejected():
    guard = OAuthFlowGuard()
    attempt, url = _begin(guard)
    callback = "http://127.0.0.1:9999/oauth/callback?" + urlsplit(_callback(url)).query
    result = guard.validate_callback(attempt.attempt_id, callback)
    assert result.reason_code == "redirect_mismatch"


def test_wrong_redirect_path_is_rejected():
    guard = OAuthFlowGuard()
    attempt, url = _begin(guard)
    callback = "http://127.0.0.1:8765/other?" + urlsplit(_callback(url)).query
    result = guard.validate_callback(attempt.attempt_id, callback)
    assert result.reason_code == "redirect_mismatch"


def test_provider_error_with_valid_state_consumes_the_attempt():
    guard = OAuthFlowGuard()
    attempt, url = _begin(guard)
    callback = _callback(url, code=None, error="access_denied")
    result = guard.validate_callback(attempt.attempt_id, callback)
    assert result.status is OAuthCallbackStatus.DENIED
    assert result.reason_code == "access_denied"
    assert result.grant is None
    assert guard.inspect(attempt.attempt_id).status is OAuthAttemptState.DENIED
    replay = guard.validate_callback(attempt.attempt_id, callback)
    assert replay.reason_code == "callback_replayed"


def test_valid_callback_without_code_is_rejected():
    guard = OAuthFlowGuard()
    attempt, url = _begin(guard)
    result = guard.validate_callback(
        attempt.attempt_id,
        _callback(url, code=None),
    )
    assert result.reason_code == "authorization_code_invalid"
    assert guard.inspect(attempt.attempt_id).status is OAuthAttemptState.PENDING


def test_duplicate_authorization_codes_are_rejected():
    guard = OAuthFlowGuard()
    attempt, url = _begin(guard)
    state = parse_qs(urlsplit(url).query)["state"][0]
    callback = REDIRECT_URI + f"?state={state}&code=one&code=two"
    result = guard.validate_callback(attempt.attempt_id, callback)
    assert result.reason_code == "authorization_code_invalid"


def test_expired_attempt_is_marked_and_cannot_be_consumed():
    clock = _Clock()
    guard = OAuthFlowGuard(clock=clock, attempt_ttl_seconds=60)
    attempt, url = _begin(guard)
    clock.advance(61)
    result = guard.validate_callback(attempt.attempt_id, _callback(url))
    assert result.status is OAuthCallbackStatus.EXPIRED
    assert guard.inspect(attempt.attempt_id).status is OAuthAttemptState.EXPIRED


def test_cancelled_attempt_cannot_accept_a_late_callback():
    guard = OAuthFlowGuard()
    attempt, url = _begin(guard)
    assert guard.cancel(attempt.attempt_id) is True
    assert guard.inspect(attempt.attempt_id).status is OAuthAttemptState.CANCELLED
    result = guard.validate_callback(attempt.attempt_id, _callback(url))
    assert result.status is OAuthCallbackStatus.REJECTED
    assert result.reason_code == "callback_replayed"


def test_cancel_is_idempotent_and_does_not_reveal_reason_text():
    audit = []
    guard = OAuthFlowGuard(audit=lambda event, payload: audit.append((event, payload)))
    attempt, _url = _begin(guard)
    assert guard.cancel(attempt.attempt_id, reason="manual_user_cancel") is True
    assert guard.cancel(attempt.attempt_id) is False
    assert "manual_user_cancel" not in repr(audit)
    assert all("account" not in repr(payload) for _, payload in audit)


def test_expired_attempt_cleanup_removes_verifier_material():
    clock = _Clock()
    guard = OAuthFlowGuard(clock=clock, attempt_ttl_seconds=60)
    attempt, _url = _begin(guard)
    clock.advance(61)
    guard.inspect(attempt.attempt_id)
    private = guard._attempts[attempt.attempt_id]
    assert private.attempt.status is OAuthAttemptState.EXPIRED
    assert private.code_verifier == ""
    assert private.consumed is True


def test_pending_attempt_capacity_is_enforced():
    guard = OAuthFlowGuard(max_pending=1)
    _begin(guard)
    with pytest.raises(OAuthFlowError, match="too many"):
        _begin(guard)


def test_terminal_attempts_can_be_pruned_after_retention():
    clock = _Clock()
    guard = OAuthFlowGuard(clock=clock, attempt_ttl_seconds=60)
    attempt, _url = _begin(guard)
    guard.cancel(attempt.attempt_id)
    clock.advance(301)
    assert guard.prune(retain_terminal_seconds=300) == 1
    assert guard.inspect(attempt.attempt_id) is None


def test_authorization_endpoint_rejects_plain_http():
    guard = OAuthFlowGuard()
    with pytest.raises(OAuthFlowError, match="HTTPS"):
        _begin(guard, authorization_endpoint="http://accounts.example.com/authorize")


@pytest.mark.parametrize(
    "endpoint",
    [
        "https://localhost/oauth/authorize",
        "https://127.0.0.1/oauth/authorize",
        "https://192.168.1.5/oauth/authorize",
        "https://service.local/oauth/authorize",
        "https://service.internal/oauth/authorize",
        "https://user:password@accounts.example.com/oauth/authorize",
        "https://accounts.example.com/oauth/authorize#fragment",
        "https://accounts.example.com:9443/oauth/authorize",
    ],
)
def test_unsafe_authorization_endpoints_are_rejected(endpoint):
    guard = OAuthFlowGuard()
    with pytest.raises(OAuthFlowError):
        _begin(guard, authorization_endpoint=endpoint)


@pytest.mark.parametrize(
    "redirect",
    [
        "http://evil.example.com/callback",
        "http://192.168.1.10/callback",
        "http://127.0.0.1/callback?extra=1",
        "http://127.0.0.1/callback#fragment",
        "https://user:password@example.com/callback",
    ],
)
def test_unsafe_redirect_uris_are_rejected(redirect):
    guard = OAuthFlowGuard()
    with pytest.raises(OAuthFlowError):
        _begin(guard, redirect_uri=redirect)


def test_extra_parameters_cannot_override_security_fields():
    guard = OAuthFlowGuard()
    with pytest.raises(OAuthFlowError, match="override"):
        _begin(guard, extra_parameters={"state": "forged"})


def test_extra_parameters_must_be_bounded_strings():
    guard = OAuthFlowGuard()
    with pytest.raises(OAuthFlowError):
        _begin(guard, extra_parameters={"prompt": 123})
    with pytest.raises(OAuthFlowError):
        _begin(guard, extra_parameters={"x" * 61: "value"})


def test_scope_input_is_canonicalized_and_limited():
    guard = OAuthFlowGuard()
    attempt, _url = _begin(guard, scopes=("mail.search", "mail.read", "mail.read"))
    assert attempt.scopes == ("mail.read", "mail.search")
    with pytest.raises(OAuthFlowError):
        _begin(guard, scopes=())


def test_provider_and_account_fingerprint_validation():
    guard = OAuthFlowGuard()
    for values in (
        {"provider": "../bad"},
        {"account_fingerprint": "raw-account-name"},
        {"account_fingerprint": "a" * 12},
    ):
        args = {
            "provider": PROVIDER,
            "account_fingerprint": FINGERPRINT,
            "client_id": CLIENT_ID,
            "authorization_endpoint": AUTH_ENDPOINT,
            "redirect_uri": REDIRECT_URI,
            "scopes": SCOPES,
        }
        args.update(values)
        with pytest.raises(OAuthFlowError):
            guard.begin(**args)


def test_attempt_and_grant_summaries_never_expose_state_or_pkce_verifier():
    guard = OAuthFlowGuard()
    attempt, url = _begin(guard)
    params = parse_qs(urlsplit(url).query)
    state = params["state"][0]
    private = guard._attempts[attempt.attempt_id]
    assert state not in repr(attempt.to_dict())
    assert private.code_verifier not in repr(attempt.to_dict())
    result = guard.validate_callback(attempt.attempt_id, _callback(url))
    assert private.code_verifier not in repr(result.to_dict())
    assert result.grant.authorization_code not in repr(result.to_dict())


def test_audit_events_do_not_include_account_or_authorization_code():
    audit = []
    guard = OAuthFlowGuard(audit=lambda event, payload: audit.append((event, payload)))
    attempt, url = _begin(guard)
    guard.validate_callback(attempt.attempt_id, _callback(url, code="unique-auth-code"))
    text = repr(audit)
    assert "user@example.test" not in text
    assert "unique-auth-code" not in text
    assert "code_verifier" not in text


def test_attempt_callback_accepts_exact_query_order_independently():
    guard = OAuthFlowGuard()
    attempt, url = _begin(guard)
    state = parse_qs(urlsplit(url).query)["state"][0]
    callback = REDIRECT_URI + f"?code=code-123&state={state}"
    assert guard.validate_callback(attempt.attempt_id, callback).status is OAuthCallbackStatus.ACCEPTED


def test_invalid_callback_does_not_consume_correct_state():
    guard = OAuthFlowGuard()
    attempt, url = _begin(guard)
    bad = REDIRECT_URI + "?state=bad&code=bad"
    assert guard.validate_callback(attempt.attempt_id, bad).status is OAuthCallbackStatus.REJECTED
    good = _callback(url, code="good-code")
    assert guard.validate_callback(attempt.attempt_id, good).status is OAuthCallbackStatus.ACCEPTED


def test_invalid_constructor_limits_are_rejected():
    with pytest.raises(OAuthFlowError):
        OAuthFlowGuard(attempt_ttl_seconds=1)
    with pytest.raises(OAuthFlowError):
        OAuthFlowGuard(max_pending=0)
    with pytest.raises(OAuthFlowError):
        OAuthFlowGuard(clock="not callable")
