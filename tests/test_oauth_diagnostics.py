# -*- coding: utf-8 -*-
"""Tests for non-secret OAuth session state and reconnect diagnostics."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from modules.integration.oauth_diagnostics import (
    OAuthDiagnosticsError,
    OAuthFailureCategory,
    OAuthFailureClassifier,
    OAuthReconnectPolicy,
    OAuthRecoveryAction,
    OAuthSessionDoctor,
    OAuthSessionState,
    OAuthTokenMetadata,
    metadata_from_mapping,
)


class _Clock:
    def __init__(self, value=None):
        self.value = value or datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)

    def __call__(self):
        return self.value


def test_missing_metadata_requires_reauthentication():
    doctor = OAuthSessionDoctor(clock=_Clock())
    result = doctor.evaluate("google", "user@example.com", None)
    assert result.state is OAuthSessionState.MISSING
    assert result.action is OAuthRecoveryAction.REAUTHENTICATE
    assert result.reason_code == "session_missing"


def test_long_lived_access_token_is_ready():
    now = datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)
    doctor = OAuthSessionDoctor(clock=_Clock(now))
    metadata = {
        "expires_at": (now + timedelta(hours=2)).isoformat(),
        "refresh_token_present": True,
        "scopes": "mail.read calendar.read",
    }
    result = doctor.evaluate("google", "user@example.com", metadata)
    assert result.state is OAuthSessionState.READY
    assert result.action is OAuthRecoveryAction.NONE
    assert result.scopes == ("mail.read", "calendar.read")
    assert result.refresh_token_present is True


def test_expiring_token_with_refresh_token_recommends_refresh():
    now = datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)
    doctor = OAuthSessionDoctor(clock=_Clock(now), expiring_soon_seconds=900)
    result = doctor.evaluate(
        "google", "user@example.com",
        {
            "expires_at": (now + timedelta(minutes=4)).isoformat(),
            "refresh_token_present": True,
            "scope": "mail.read",
        },
    )
    assert result.state is OAuthSessionState.EXPIRING
    assert result.action is OAuthRecoveryAction.REFRESH


def test_expiring_token_without_refresh_token_recommends_login():
    now = datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)
    doctor = OAuthSessionDoctor(clock=_Clock(now))
    result = doctor.evaluate(
        "github", "owner",
        {
            "expires_at": (now + timedelta(minutes=2)).isoformat(),
            "refresh_token_present": False,
            "scopes": ["read:user"],
        },
    )
    assert result.state is OAuthSessionState.EXPIRING
    assert result.action is OAuthRecoveryAction.REAUTHENTICATE


def test_expired_token_with_refresh_token_is_refreshable():
    now = datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)
    doctor = OAuthSessionDoctor(clock=_Clock(now))
    result = doctor.evaluate(
        "microsoft", "user",
        {
            "expires_at": (now - timedelta(seconds=5)).isoformat(),
            "refresh_token_present": True,
            "scopes": ["Mail.Read"],
        },
    )
    assert result.state is OAuthSessionState.EXPIRED_REFRESHABLE
    assert result.action is OAuthRecoveryAction.REFRESH


def test_expired_token_without_refresh_requires_reauthentication():
    now = datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)
    doctor = OAuthSessionDoctor(clock=_Clock(now))
    result = doctor.evaluate(
        "slack", "team",
        {
            "expires_at": (now - timedelta(days=1)).isoformat(),
            "refresh_token_present": False,
            "scopes": ["channels:read"],
        },
    )
    assert result.state is OAuthSessionState.EXPIRED_REAUTH
    assert result.action is OAuthRecoveryAction.REAUTHENTICATE


def test_unknown_expiry_is_not_claimed_to_be_ready():
    doctor = OAuthSessionDoctor(clock=_Clock())
    result = doctor.evaluate(
        "notion", "workspace",
        {"refresh_token_present": True, "scopes": ["read_content"]},
    )
    assert result.state is OAuthSessionState.UNKNOWN
    assert result.action is OAuthRecoveryAction.CONTACT_PROVIDER


def test_token_metadata_parser_accepts_only_non_secret_fields():
    parsed = metadata_from_mapping({
        "expires_at": "2026-12-16T14:00:00+00:00",
        "issued_at": "2026-12-16T11:00:00+00:00",
        "refresh_token_present": True,
        "scope": "mail.read mail.send",
        "token_type": "Bearer",
    })
    assert isinstance(parsed, OAuthTokenMetadata)
    assert parsed.scopes == ("mail.read", "mail.send")
    assert parsed.refresh_token_present is True


@pytest.mark.parametrize(
    "key",
    [
        "access_token", "refresh_token", "id_token", "client_secret",
        "authorization_code", "code_verifier", "password", "token",
    ],
)
def test_token_metadata_parser_rejects_raw_secret_fields(key):
    with pytest.raises(OAuthDiagnosticsError, match="raw OAuth credentials"):
        metadata_from_mapping({key: "must-not-be-copied"})


@pytest.mark.parametrize(
    "metadata",
    [
        [],
        "expires_at=tomorrow",
        {"expires_at": "tomorrow"},
        {"expires_at": "2026-12-16T13:00:00"},
        {"refresh_token_present": "yes"},
        {"scopes": "bad scope token"},
        {"token_type": "Unknown"},
    ],
)
def test_malformed_oauth_metadata_is_rejected(metadata):
    with pytest.raises(OAuthDiagnosticsError):
        metadata_from_mapping(metadata)


def test_token_metadata_requires_timezone_aware_timestamps():
    with pytest.raises(OAuthDiagnosticsError):
        OAuthTokenMetadata(
            expires_at=datetime(2026, 12, 16, 13, 0),
            issued_at=None,
            refresh_token_present=False,
            scopes=(),
        )


def test_diagnostic_id_is_stable_for_same_safe_metadata():
    now = datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)
    doctor = OAuthSessionDoctor(clock=_Clock(now))
    metadata = {
        "expires_at": (now + timedelta(hours=1)).isoformat(),
        "refresh_token_present": True,
        "scope": "mail.read",
    }
    first = doctor.evaluate("google", "user", metadata)
    second = doctor.evaluate("GOOGLE", "USER", metadata)
    assert first.diagnostic_id == second.diagnostic_id
    assert len(first.diagnostic_id) == 24


def test_diagnostic_contains_no_token_values():
    secret = "ghp_" + "X" * 32
    doctor = OAuthSessionDoctor(clock=_Clock())
    result = doctor.evaluate(
        "github", "owner",
        {
            "expires_at": "2026-12-16T14:00:00+00:00",
            "refresh_token_present": True,
            "scope": "read:user",
        },
    )
    assert secret not in repr(result.to_dict())
    assert "access_token" not in repr(result.to_dict())


def test_doctor_rejects_invalid_identity_and_clock():
    doctor = OAuthSessionDoctor(clock=lambda: "not a datetime")
    with pytest.raises(OAuthDiagnosticsError):
        doctor.evaluate("../provider", "user", None)
    with pytest.raises(OAuthDiagnosticsError, match="clock"):
        doctor.evaluate("google", "user", None)


def test_failure_classifier_maps_standard_oauth_errors():
    classifier = OAuthFailureClassifier()
    cases = [
        ("invalid_grant", OAuthFailureCategory.AUTH_EXPIRED, OAuthRecoveryAction.REAUTHENTICATE, False),
        ("invalid_token", OAuthFailureCategory.AUTH_EXPIRED, OAuthRecoveryAction.REFRESH, False),
        ("insufficient_scope", OAuthFailureCategory.SCOPE_INSUFFICIENT, OAuthRecoveryAction.REVIEW_SCOPES, False),
        ("invalid_client", OAuthFailureCategory.CLIENT_CONFIGURATION, OAuthRecoveryAction.FIX_CLIENT_CONFIGURATION, False),
        ("access_denied", OAuthFailureCategory.USER_DENIED, OAuthRecoveryAction.REAUTHENTICATE, False),
        ("temporarily_unavailable", OAuthFailureCategory.PROVIDER_BUSY, OAuthRecoveryAction.WAIT_AND_RETRY, True),
        ("rate_limited", OAuthFailureCategory.RATE_LIMITED, OAuthRecoveryAction.WAIT_AND_RETRY, True),
        ("timeout", OAuthFailureCategory.NETWORK, OAuthRecoveryAction.CHECK_NETWORK, True),
        ("tls_error", OAuthFailureCategory.TLS, OAuthRecoveryAction.REVIEW_CERTIFICATE, False),
    ]
    for code, category, action, retryable in cases:
        result = classifier.classify(code)
        assert result.category is category
        assert result.action is action
        assert result.retryable is retryable


@pytest.mark.parametrize(
    "exception,expected",
    [
        ("TimeoutError", OAuthFailureCategory.NETWORK),
        ("ConnectionError", OAuthFailureCategory.NETWORK),
        ("SSLError", OAuthFailureCategory.TLS),
    ],
)
def test_failure_classifier_maps_transport_exception_types(exception, expected):
    result = OAuthFailureClassifier().classify(exception_type=exception)
    assert result.category is expected


@pytest.mark.parametrize(
    "status,category",
    [
        (429, OAuthFailureCategory.RATE_LIMITED),
        (503, OAuthFailureCategory.PROVIDER_BUSY),
        (502, OAuthFailureCategory.PROVIDER_BUSY),
        (504, OAuthFailureCategory.PROVIDER_BUSY),
    ],
)
def test_failure_classifier_maps_transient_http_status(status, category):
    result = OAuthFailureClassifier().classify(http_status=status)
    assert result.category is category
    assert result.retryable is True


def test_failure_classifier_bounds_retry_after_and_http_status():
    result = OAuthFailureClassifier().classify(
        "rate_limited",
        http_status=429,
        retry_after_seconds=90000,
    )
    assert result.retry_after_seconds == 86400
    assert result.http_status == 429


def test_failure_classifier_does_not_echo_unknown_error_strings():
    secret = "ghp_" + "Z" * 32
    result = OAuthFailureClassifier().classify(secret)
    assert result.category is OAuthFailureCategory.UNKNOWN
    assert secret not in repr(result.to_dict())
    assert result.reason_code == "unknown_error"


def test_retry_policy_uses_exponential_backoff():
    classifier = OAuthFailureClassifier()
    failure = classifier.classify("temporarily_unavailable")
    policy = OAuthReconnectPolicy(
        max_attempts=4,
        base_delay_seconds=2,
        max_delay_seconds=20,
    )
    assert policy.plan(failure, attempt=1).delay_seconds == 2
    assert policy.plan(failure, attempt=2).delay_seconds == 4
    assert policy.plan(failure, attempt=3).delay_seconds == 8


def test_retry_policy_respects_server_retry_after_header():
    failure = OAuthFailureClassifier().classify(
        "rate_limited", retry_after_seconds=15
    )
    plan = OAuthReconnectPolicy(base_delay_seconds=2).plan(failure, attempt=1)
    assert plan.delay_seconds == 15


def test_retry_policy_never_retries_non_transient_failures():
    failure = OAuthFailureClassifier().classify("invalid_client")
    plan = OAuthReconnectPolicy().plan(failure, attempt=1)
    assert plan.allowed is False
    assert plan.delay_seconds == 0


def test_retry_policy_stops_after_attempt_limit():
    failure = OAuthFailureClassifier().classify("server_error")
    plan = OAuthReconnectPolicy(max_attempts=2).plan(failure, attempt=3)
    assert plan.allowed is False
    assert "limit" in plan.reason.lower()


@pytest.mark.parametrize(
    "kwargs",
    [
        {"max_attempts": 0},
        {"max_attempts": 9},
        {"base_delay_seconds": 0},
        {"max_delay_seconds": 0},
        {"base_delay_seconds": 10, "max_delay_seconds": 2},
        {"base_delay_seconds": float("inf")},
    ],
)
def test_retry_policy_rejects_invalid_configuration(kwargs):
    with pytest.raises(OAuthDiagnosticsError):
        OAuthReconnectPolicy(**kwargs)


def test_retry_policy_rejects_invalid_attempt_numbers():
    failure = OAuthFailureClassifier().classify("server_error")
    with pytest.raises(OAuthDiagnosticsError):
        OAuthReconnectPolicy().plan(failure, attempt=0)
    with pytest.raises(OAuthDiagnosticsError):
        OAuthReconnectPolicy().plan(failure, attempt=True)


def test_non_transient_failure_returns_user_action_not_retry_plan():
    result = OAuthFailureClassifier().classify("insufficient_scope")
    assert result.action is OAuthRecoveryAction.REVIEW_SCOPES
    assert result.retryable is False
