# -*- coding: utf-8 -*-
"""Safe OAuth session diagnostics and bounded reconnect planning for VEIO.

This module consumes token metadata only. Raw access tokens, refresh tokens,
client secrets and authorization codes are explicitly rejected. It provides
state classification and retry advice; it does not refresh tokens or launch
browser login itself.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Mapping, Sequence

from modules.integration.connection_policy import normalize_scopes


MAX_METADATA_BYTES = 32 * 1024
MAX_SCOPE_COUNT = 120
MAX_PROVIDER_ID = 48
MAX_ACCOUNT_ID = 200
MAX_ERROR_CODE = 100
MAX_RETRY_ATTEMPTS = 8
SENSITIVE_KEYS = frozenset({
    "access_token", "refresh_token", "id_token", "client_secret",
    "authorization_code", "code_verifier", "password", "token",
})


class OAuthDiagnosticsError(ValueError):
    """Malformed or unsafe OAuth diagnostic input."""


class OAuthSessionState(str, Enum):
    MISSING = "missing"
    READY = "ready"
    EXPIRING = "expiring"
    EXPIRED_REFRESHABLE = "expired_refreshable"
    EXPIRED_REAUTH = "expired_reauth"
    MALFORMED = "malformed"
    UNKNOWN = "unknown"


class OAuthFailureCategory(str, Enum):
    AUTH_EXPIRED = "auth_expired"
    SCOPE_INSUFFICIENT = "scope_insufficient"
    CLIENT_CONFIGURATION = "client_configuration"
    USER_DENIED = "user_denied"
    RATE_LIMITED = "rate_limited"
    PROVIDER_BUSY = "provider_busy"
    NETWORK = "network"
    TLS = "tls"
    INVALID_RESPONSE = "invalid_response"
    UNKNOWN = "unknown"


class OAuthRecoveryAction(str, Enum):
    NONE = "none"
    REFRESH = "refresh"
    REAUTHENTICATE = "reauthenticate"
    REVIEW_SCOPES = "review_scopes"
    FIX_CLIENT_CONFIGURATION = "fix_client_configuration"
    WAIT_AND_RETRY = "wait_and_retry"
    CHECK_NETWORK = "check_network"
    REVIEW_CERTIFICATE = "review_certificate"
    CONTACT_PROVIDER = "contact_provider"


@dataclass(frozen=True, slots=True)
class OAuthTokenMetadata:
    """Non-secret subset of token metadata returned by an OAuth SDK."""

    expires_at: datetime | None
    issued_at: datetime | None
    refresh_token_present: bool
    scopes: tuple[str, ...]
    token_type: str = "Bearer"

    def __post_init__(self) -> None:
        if type(self.refresh_token_present) is not bool:
            raise OAuthDiagnosticsError("refresh_token_present must be boolean")
        if type(self.token_type) is not str or len(self.token_type) > 40:
            raise OAuthDiagnosticsError("token_type is invalid")
        if self.token_type and self.token_type.casefold() not in ("bearer", "mac", "dpop"):
            raise OAuthDiagnosticsError("unsupported token type metadata")
        if type(self.scopes) is not tuple or len(self.scopes) > MAX_SCOPE_COUNT:
            raise OAuthDiagnosticsError("token scopes are invalid")
        if normalize_scopes(self.scopes) != self.scopes:
            raise OAuthDiagnosticsError("token scopes must be canonical and unique")
        for moment in (self.expires_at, self.issued_at):
            if moment is not None and (
                not isinstance(moment, datetime) or moment.tzinfo is None
            ):
                raise OAuthDiagnosticsError("token timestamps must be timezone-aware")


@dataclass(frozen=True, slots=True)
class OAuthDiagnostic:
    provider: str
    account: str
    state: OAuthSessionState
    action: OAuthRecoveryAction
    expires_at: str
    seconds_until_expiry: float | None
    refresh_token_present: bool
    scopes: tuple[str, ...]
    reason_code: str
    diagnostic_id: str

    def to_dict(self) -> dict:
        return {
            "provider": self.provider,
            "account": self.account,
            "state": self.state.value,
            "action": self.action.value,
            "expires_at": self.expires_at,
            "seconds_until_expiry": self.seconds_until_expiry,
            "refresh_token_present": self.refresh_token_present,
            "scopes": list(self.scopes),
            "reason_code": self.reason_code,
            "diagnostic_id": self.diagnostic_id,
        }


@dataclass(frozen=True, slots=True)
class OAuthFailure:
    category: OAuthFailureCategory
    action: OAuthRecoveryAction
    retryable: bool
    reason_code: str
    http_status: int | None
    retry_after_seconds: float

    def to_dict(self) -> dict:
        return {
            "category": self.category.value,
            "action": self.action.value,
            "retryable": self.retryable,
            "reason_code": self.reason_code,
            "http_status": self.http_status,
            "retry_after_seconds": self.retry_after_seconds,
        }


@dataclass(frozen=True, slots=True)
class OAuthRetryPlan:
    allowed: bool
    attempt: int
    delay_seconds: float
    reason: str
    max_attempts: int

    def to_dict(self) -> dict:
        return {
            "allowed": self.allowed,
            "attempt": self.attempt,
            "delay_seconds": self.delay_seconds,
            "reason": self.reason,
            "max_attempts": self.max_attempts,
        }


def _parse_datetime(value: object, *, field: str) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            raise OAuthDiagnosticsError(f"{field} must include a timezone")
        return value.astimezone(timezone.utc)
    if type(value) is not str or len(value) > 80:
        raise OAuthDiagnosticsError(f"{field} has an invalid format")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise OAuthDiagnosticsError(f"{field} has an invalid format") from None
    if parsed.tzinfo is None:
        raise OAuthDiagnosticsError(f"{field} must include a timezone")
    return parsed.astimezone(timezone.utc)


def metadata_from_mapping(value: object) -> OAuthTokenMetadata | None:
    """Read only safe, non-secret metadata. Presence of raw token keys is rejected."""
    if value is None:
        return None
    if not isinstance(value, Mapping):
        raise OAuthDiagnosticsError("OAuth token metadata must be a mapping")
    sensitive = {str(key).strip().lower() for key in value} & SENSITIVE_KEYS
    if sensitive:
        raise OAuthDiagnosticsError("raw OAuth credentials are not accepted by diagnostics")
    try:
        encoded = json.dumps(dict(value), ensure_ascii=False, default=str).encode("utf-8")
    except (TypeError, ValueError, RecursionError):
        raise OAuthDiagnosticsError("OAuth metadata cannot be serialized safely") from None
    if len(encoded) > MAX_METADATA_BYTES:
        raise OAuthDiagnosticsError("OAuth metadata exceeds the size limit")
    raw_scopes = value.get("scope", value.get("scopes", ()))
    if isinstance(raw_scopes, str):
        scopes = normalize_scopes(raw_scopes)
    else:
        scopes = normalize_scopes(raw_scopes)
    expires = _parse_datetime(
        value.get("expires_at", value.get("expiry")),
        field="expires_at",
    )
    issued = _parse_datetime(
        value.get("issued_at", value.get("created_at")),
        field="issued_at",
    )
    refresh_present = value.get("refresh_token_present", value.get("has_refresh_token", False))
    if type(refresh_present) is not bool:
        raise OAuthDiagnosticsError("refresh token presence must be a boolean")
    token_type = str(value.get("token_type", "Bearer") or "Bearer")
    return OAuthTokenMetadata(
        expires_at=expires,
        issued_at=issued,
        refresh_token_present=refresh_present,
        scopes=scopes,
        token_type=token_type,
    )


class OAuthSessionDoctor:
    """Classify local OAuth session health from non-secret expiry metadata."""

    def __init__(
        self,
        *,
        expiring_soon_seconds: int = 900,
        clock=None,
    ):
        if type(expiring_soon_seconds) is not int or not 60 <= expiring_soon_seconds <= 86400:
            raise OAuthDiagnosticsError("expiring_soon_seconds must be within [60, 86400]")
        self.expiring_soon_seconds = expiring_soon_seconds
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    @staticmethod
    def _identity(provider: object, account: object) -> tuple[str, str]:
        if type(provider) is not str or not provider.strip() or len(provider) > MAX_PROVIDER_ID:
            raise OAuthDiagnosticsError("provider identifier is invalid")
        if type(account) is not str or not account.strip() or len(account) > MAX_ACCOUNT_ID:
            raise OAuthDiagnosticsError("account identifier is invalid")
        return provider.strip().lower(), account.strip().lower()

    def evaluate(
        self,
        provider: str,
        account: str,
        metadata: OAuthTokenMetadata | Mapping[str, object] | None,
    ) -> OAuthDiagnostic:
        vendor, user = self._identity(provider, account)
        token = metadata if isinstance(metadata, OAuthTokenMetadata) else metadata_from_mapping(metadata)
        now = self._clock()
        if not isinstance(now, datetime) or now.tzinfo is None:
            raise OAuthDiagnosticsError("clock must return a timezone-aware datetime")
        now = now.astimezone(timezone.utc)
        if token is None:
            state = OAuthSessionState.MISSING
            action = OAuthRecoveryAction.REAUTHENTICATE
            reason = "session_missing"
            expires_at = ""
            seconds = None
            refresh_present = False
            scopes: tuple[str, ...] = ()
        elif token.expires_at is None:
            state = OAuthSessionState.UNKNOWN
            action = OAuthRecoveryAction.CONTACT_PROVIDER
            reason = "expiry_unknown"
            expires_at = ""
            seconds = None
            refresh_present = token.refresh_token_present
            scopes = token.scopes
        else:
            delta = (token.expires_at - now).total_seconds()
            expires_at = token.expires_at.isoformat(timespec="seconds")
            seconds = round(delta, 2)
            refresh_present = token.refresh_token_present
            scopes = token.scopes
            if delta <= 0 and refresh_present:
                state = OAuthSessionState.EXPIRED_REFRESHABLE
                action = OAuthRecoveryAction.REFRESH
                reason = "access_token_expired_refresh_available"
            elif delta <= 0:
                state = OAuthSessionState.EXPIRED_REAUTH
                action = OAuthRecoveryAction.REAUTHENTICATE
                reason = "access_token_expired_no_refresh"
            elif delta <= self.expiring_soon_seconds:
                state = OAuthSessionState.EXPIRING
                action = (
                    OAuthRecoveryAction.REFRESH
                    if refresh_present else OAuthRecoveryAction.REAUTHENTICATE
                )
                reason = "access_token_expiring_soon"
            else:
                state = OAuthSessionState.READY
                action = OAuthRecoveryAction.NONE
                reason = "session_not_expiring"
        identity_hash = hashlib.sha256(
            (vendor + "\n" + user + "\n" + reason + "\n" + expires_at).encode("utf-8")
        ).hexdigest()[:24]
        return OAuthDiagnostic(
            provider=vendor,
            account=user,
            state=state,
            action=action,
            expires_at=expires_at,
            seconds_until_expiry=seconds,
            refresh_token_present=refresh_present,
            scopes=scopes,
            reason_code=reason,
            diagnostic_id=identity_hash,
        )


class OAuthFailureClassifier:
    """Map standard OAuth errors and transport outcomes to safe recovery advice."""

    _MAP = {
        "invalid_grant": (OAuthFailureCategory.AUTH_EXPIRED, OAuthRecoveryAction.REAUTHENTICATE, False),
        "invalid_token": (OAuthFailureCategory.AUTH_EXPIRED, OAuthRecoveryAction.REFRESH, False),
        "token_expired": (OAuthFailureCategory.AUTH_EXPIRED, OAuthRecoveryAction.REFRESH, False),
        "insufficient_scope": (OAuthFailureCategory.SCOPE_INSUFFICIENT, OAuthRecoveryAction.REVIEW_SCOPES, False),
        "invalid_scope": (OAuthFailureCategory.SCOPE_INSUFFICIENT, OAuthRecoveryAction.REVIEW_SCOPES, False),
        "invalid_client": (OAuthFailureCategory.CLIENT_CONFIGURATION, OAuthRecoveryAction.FIX_CLIENT_CONFIGURATION, False),
        "unauthorized_client": (OAuthFailureCategory.CLIENT_CONFIGURATION, OAuthRecoveryAction.FIX_CLIENT_CONFIGURATION, False),
        "access_denied": (OAuthFailureCategory.USER_DENIED, OAuthRecoveryAction.REAUTHENTICATE, False),
        "temporarily_unavailable": (OAuthFailureCategory.PROVIDER_BUSY, OAuthRecoveryAction.WAIT_AND_RETRY, True),
        "server_error": (OAuthFailureCategory.PROVIDER_BUSY, OAuthRecoveryAction.WAIT_AND_RETRY, True),
        "rate_limited": (OAuthFailureCategory.RATE_LIMITED, OAuthRecoveryAction.WAIT_AND_RETRY, True),
        "timeout": (OAuthFailureCategory.NETWORK, OAuthRecoveryAction.CHECK_NETWORK, True),
        "connection_error": (OAuthFailureCategory.NETWORK, OAuthRecoveryAction.CHECK_NETWORK, True),
        "tls_error": (OAuthFailureCategory.TLS, OAuthRecoveryAction.REVIEW_CERTIFICATE, False),
        "invalid_response": (OAuthFailureCategory.INVALID_RESPONSE, OAuthRecoveryAction.CONTACT_PROVIDER, False),
    }

    def classify(
        self,
        error_code: object = "",
        *,
        http_status: int | None = None,
        exception_type: str = "",
        retry_after_seconds: float = 0.0,
    ) -> OAuthFailure:
        code = str(error_code or "").strip().lower()
        if len(code) > MAX_ERROR_CODE or not re.fullmatch(r"[a-z0-9_.-]*", code):
            code = ""
        exception = str(exception_type or "").strip().lower()
        if not code and exception in ("timeouterror", "connectionerror", "sslerror"):
            code = {
                "timeouterror": "timeout",
                "connectionerror": "connection_error",
                "sslerror": "tls_error",
            }[exception]
        entry = self._MAP.get(code)
        if entry is None and http_status in (429, 503, 502, 504):
            code = "rate_limited" if http_status == 429 else "temporarily_unavailable"
            entry = self._MAP[code]
        if entry is None:
            category, action, retryable = (
                OAuthFailureCategory.UNKNOWN,
                OAuthRecoveryAction.CONTACT_PROVIDER,
                False,
            )
        else:
            category, action, retryable = entry
        delay = retry_after_seconds
        if type(delay) not in (int, float) or not math.isfinite(delay):
            delay = 0.0
        delay = max(0.0, min(float(delay), 86400.0))
        status = http_status if type(http_status) is int and 100 <= http_status <= 599 else None
        return OAuthFailure(
            category=category,
            action=action,
            retryable=retryable,
            reason_code=code or "unknown_error",
            http_status=status,
            retry_after_seconds=delay,
        )


class OAuthReconnectPolicy:
    """Deterministic exponential retry plan for transient OAuth/network failures."""

    def __init__(
        self,
        *,
        max_attempts: int = 5,
        base_delay_seconds: float = 2.0,
        max_delay_seconds: float = 300.0,
    ):
        if type(max_attempts) is not int or not 1 <= max_attempts <= MAX_RETRY_ATTEMPTS:
            raise OAuthDiagnosticsError("max_attempts is outside its supported range")
        values = (base_delay_seconds, max_delay_seconds)
        if any(type(value) not in (int, float) or not math.isfinite(value) for value in values):
            raise OAuthDiagnosticsError("retry delay settings must be finite numbers")
        if not 0.1 <= base_delay_seconds <= 60:
            raise OAuthDiagnosticsError("base delay must be within [0.1, 60]")
        if not base_delay_seconds <= max_delay_seconds <= 3600:
            raise OAuthDiagnosticsError("max delay must be within [base delay, 3600]")
        self.max_attempts = max_attempts
        self.base_delay_seconds = float(base_delay_seconds)
        self.max_delay_seconds = float(max_delay_seconds)

    def plan(
        self,
        failure: OAuthFailure,
        *,
        attempt: int,
    ) -> OAuthRetryPlan:
        if not isinstance(failure, OAuthFailure):
            raise OAuthDiagnosticsError("failure must be an OAuthFailure")
        if type(attempt) is not int or attempt < 1:
            raise OAuthDiagnosticsError("attempt must be a positive integer")
        if not failure.retryable:
            return OAuthRetryPlan(
                allowed=False, attempt=attempt, delay_seconds=0.0,
                reason="This failure requires user or administrator action.",
                max_attempts=self.max_attempts,
            )
        if attempt > self.max_attempts:
            return OAuthRetryPlan(
                allowed=False, attempt=attempt, delay_seconds=0.0,
                reason="Retry attempt limit reached.",
                max_attempts=self.max_attempts,
            )
        exponential = min(
            self.max_delay_seconds,
            self.base_delay_seconds * (2 ** (attempt - 1)),
        )
        delay = max(exponential, failure.retry_after_seconds)
        delay = min(delay, self.max_delay_seconds)
        return OAuthRetryPlan(
            allowed=True,
            attempt=attempt,
            delay_seconds=round(delay, 2),
            reason="Transient failure may be retried within the configured limit.",
            max_attempts=self.max_attempts,
        )


__all__ = [
    "OAuthDiagnostic",
    "OAuthDiagnosticsError",
    "OAuthFailure",
    "OAuthFailureCategory",
    "OAuthFailureClassifier",
    "OAuthReconnectPolicy",
    "OAuthRecoveryAction",
    "OAuthRetryPlan",
    "OAuthSessionDoctor",
    "OAuthSessionState",
    "OAuthTokenMetadata",
    "metadata_from_mapping",
]
