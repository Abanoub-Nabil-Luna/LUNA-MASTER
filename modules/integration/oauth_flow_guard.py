# -*- coding: utf-8 -*-
"""In-memory OAuth authorization flow guard with mandatory PKCE and replay defense.

This module constructs authorization URLs and validates redirect callbacks.
It does not perform HTTP requests or token exchange. OAuth state and the PKCE
verifier remain in memory only; persisted diagnostics expose only fingerprints.
Authorization codes are returned in a non-repr grant object for immediate
handoff to the existing secure token-exchange component.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import ipaddress
import uuid
import re
import secrets
import threading
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Callable, Mapping
from urllib.parse import parse_qs, urlencode, urlsplit, urlunsplit

from modules.integration.connection_policy import normalize_scopes


MAX_PENDING_ATTEMPTS = 500
MIN_ATTEMPT_TTL_SECONDS = 60
MAX_ATTEMPT_TTL_SECONDS = 1800
MAX_CLIENT_ID_LENGTH = 256
MAX_AUTHORIZATION_URL_LENGTH = 4096
MAX_CALLBACK_LENGTH = 8192
MAX_AUTH_CODE_LENGTH = 4096
MAX_SCOPE_COUNT = 120


class OAuthFlowError(ValueError):
    """Invalid OAuth authorization flow or redirect callback."""


class OAuthAttemptState(str, Enum):
    PENDING = "pending"
    AUTHORIZED = "authorized"
    DENIED = "denied"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


class OAuthCallbackStatus(str, Enum):
    ACCEPTED = "accepted"
    DENIED = "denied"
    REJECTED = "rejected"
    EXPIRED = "expired"


@dataclass(frozen=True, slots=True)
class OAuthAuthorizationAttempt:
    attempt_id: str
    provider: str
    account_fingerprint: str
    client_id: str
    redirect_uri: str
    authorization_endpoint: str
    scopes: tuple[str, ...]
    state_digest: str
    code_challenge: str
    created_at: str
    expires_at: str
    status: OAuthAttemptState

    def to_dict(self) -> dict:
        return {
            "attempt_id": self.attempt_id,
            "provider": self.provider,
            "account_fingerprint": self.account_fingerprint,
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "authorization_endpoint": self.authorization_endpoint,
            "scopes": list(self.scopes),
            "state_digest": self.state_digest,
            "code_challenge": self.code_challenge,
            "created_at": self.created_at,
            "expires_at": self.expires_at,
            "status": self.status.value,
        }


@dataclass(frozen=True, slots=True)
class OAuthAuthorizationGrant:
    """Ephemeral token-exchange input. Never log or serialize this object."""

    attempt_id: str
    provider: str
    client_id: str
    redirect_uri: str
    authorization_code: str = field(repr=False)
    code_verifier: str = field(repr=False)
    granted_scopes_requested: tuple[str, ...] = ()

    def safe_summary(self) -> dict:
        return {
            "attempt_id": self.attempt_id,
            "provider": self.provider,
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "authorization_code_present": bool(self.authorization_code),
            "pkce_verifier_present": bool(self.code_verifier),
            "requested_scope_count": len(self.granted_scopes_requested),
        }


@dataclass(frozen=True, slots=True)
class OAuthCallbackResult:
    status: OAuthCallbackStatus
    reason_code: str
    attempt: OAuthAuthorizationAttempt | None
    grant: OAuthAuthorizationGrant | None
    safe_message: str

    def to_dict(self) -> dict:
        return {
            "status": self.status.value,
            "reason_code": self.reason_code,
            "attempt": self.attempt.to_dict() if self.attempt else None,
            "grant": self.grant.safe_summary() if self.grant else None,
            "safe_message": self.safe_message,
        }


@dataclass(slots=True)
class _SecretAttempt:
    attempt: OAuthAuthorizationAttempt
    state_digest: str
    code_verifier: str
    consumed: bool = False


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _utc(value: datetime) -> datetime:
    if not isinstance(value, datetime):
        raise OAuthFlowError("clock must return datetime")
    if value.tzinfo is None:
        raise OAuthFlowError("clock must return timezone-aware datetime")
    return value.astimezone(timezone.utc)


def _validate_https_endpoint(value: object, *, allow_loopback: bool = False) -> str:
    if type(value) is not str or not 1 <= len(value) <= 2048:
        raise OAuthFlowError("OAuth URL is invalid")
    parsed = urlsplit(value)
    if parsed.scheme.lower() not in (("https", "http") if allow_loopback else ("https",)):
        raise OAuthFlowError("OAuth endpoint must use HTTPS")
    if not parsed.hostname or parsed.username or parsed.password or parsed.fragment:
        raise OAuthFlowError("OAuth URL authority is invalid")
    host = parsed.hostname.rstrip(".").lower()
    if not allow_loopback and (
        host in ("localhost", "localhost.localdomain")
        or host.endswith((".local", ".internal", ".test", ".invalid"))
    ):
        raise OAuthFlowError("OAuth endpoint cannot target a local or reserved host")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None and (
        (not allow_loopback and not address.is_global)
        or (allow_loopback and parsed.scheme.lower() == "http" and not address.is_loopback)
    ):
        raise OAuthFlowError("OAuth URL IP address is not permitted")
    try:
        port = parsed.port
    except ValueError:
        raise OAuthFlowError("OAuth URL port is invalid") from None
    if parsed.scheme.lower() == "http":
        if not allow_loopback or host not in ("localhost", "127.0.0.1", "::1"):
            raise OAuthFlowError("HTTP is allowed only for native loopback redirects")
    if port not in (None, 80, 443) and not (
        allow_loopback and parsed.scheme.lower() == "http"
        and host in ("localhost", "127.0.0.1", "::1")
    ):
        raise OAuthFlowError("non-standard OAuth URL ports are not allowed")
    return value


def _validate_redirect_uri(value: object) -> str:
    if type(value) is not str or not 1 <= len(value) <= 1024:
        raise OAuthFlowError("redirect URI is invalid")
    _validate_https_endpoint(value, allow_loopback=True)
    parsed = urlsplit(value)
    if parsed.query or parsed.fragment:
        raise OAuthFlowError("redirect URI must not contain a query or fragment")
    return value


class OAuthFlowGuard:
    """Create, inspect, cancel and consume short-lived OAuth authorization attempts."""

    def __init__(
        self,
        *,
        clock: Callable[[], datetime] | None = None,
        attempt_ttl_seconds: int = 600,
        max_pending: int = MAX_PENDING_ATTEMPTS,
        audit: Callable[[str, dict], None] | None = None,
    ):
        if type(attempt_ttl_seconds) is not int or not MIN_ATTEMPT_TTL_SECONDS <= attempt_ttl_seconds <= MAX_ATTEMPT_TTL_SECONDS:
            raise OAuthFlowError("attempt TTL is outside its supported range")
        if type(max_pending) is not int or not 1 <= max_pending <= MAX_PENDING_ATTEMPTS:
            raise OAuthFlowError("pending attempt capacity is invalid")
        if clock is not None and not callable(clock):
            raise OAuthFlowError("clock must be callable")
        if audit is not None and not callable(audit):
            raise OAuthFlowError("audit callback must be callable")
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self.attempt_ttl_seconds = attempt_ttl_seconds
        self.max_pending = max_pending
        self._audit = audit
        self._lock = threading.RLock()
        self._attempts: dict[str, _SecretAttempt] = {}

    def _now(self) -> datetime:
        return _utc(self._clock())

    def _audit_safely(self, event: str, payload: dict) -> None:
        if self._audit is None:
            return
        try:
            self._audit(event, payload)
        except Exception:
            pass

    @staticmethod
    def _identity(provider: object, account_fingerprint: object) -> tuple[str, str]:
        if type(provider) is not str or not re.fullmatch(r"[a-z][a-z0-9_.-]{0,47}", provider.strip().lower()):
            raise OAuthFlowError("provider identifier is invalid")
        if (
            type(account_fingerprint) is not str
            or not re.fullmatch(r"[a-f0-9]{24,64}", account_fingerprint)
        ):
            raise OAuthFlowError("account fingerprint is invalid")
        return provider.strip().lower(), account_fingerprint

    def _expire_locked(self, now: datetime) -> int:
        expired = 0
        for attempt_id, holder in list(self._attempts.items()):
            if holder.attempt.status is not OAuthAttemptState.PENDING:
                continue
            expires = datetime.fromisoformat(holder.attempt.expires_at)
            if now >= expires:
                holder.attempt = replace(
                    holder.attempt,
                    status=OAuthAttemptState.EXPIRED,
                )
                holder.consumed = True
                holder.code_verifier = ""
                expired += 1
        return expired

    @staticmethod
    def _public_attempt(
        *,
        attempt_id: str,
        provider: str,
        account_fingerprint: str,
        client_id: str,
        redirect_uri: str,
        authorization_endpoint: str,
        scopes: tuple[str, ...],
        state_digest: str,
        code_challenge: str,
        created_at: datetime,
        expires_at: datetime,
        status: OAuthAttemptState,
    ) -> OAuthAuthorizationAttempt:
        return OAuthAuthorizationAttempt(
            attempt_id=attempt_id,
            provider=provider,
            account_fingerprint=account_fingerprint,
            client_id=client_id,
            redirect_uri=redirect_uri,
            authorization_endpoint=authorization_endpoint,
            scopes=scopes,
            state_digest=state_digest,
            code_challenge=code_challenge,
            created_at=created_at.isoformat(timespec="seconds"),
            expires_at=expires_at.isoformat(timespec="seconds"),
            status=status,
        )

    def begin(
        self,
        *,
        provider: str,
        account_fingerprint: str,
        client_id: str,
        authorization_endpoint: str,
        redirect_uri: str,
        scopes: object,
        extra_parameters: Mapping[str, str] | None = None,
    ) -> tuple[OAuthAuthorizationAttempt, str]:
        """Create a PKCE S256 authorization URL. No network request is made."""
        vendor, fingerprint = self._identity(provider, account_fingerprint)
        if type(client_id) is not str or not client_id.strip() or len(client_id) > MAX_CLIENT_ID_LENGTH:
            raise OAuthFlowError("OAuth client ID is invalid")
        endpoint = _validate_https_endpoint(authorization_endpoint)
        redirect = _validate_redirect_uri(redirect_uri)
        requested_scopes = normalize_scopes(scopes)
        if not requested_scopes or len(requested_scopes) > MAX_SCOPE_COUNT:
            raise OAuthFlowError("at least one bounded OAuth scope is required")
        params = dict(extra_parameters or {})
        reserved = {
            "response_type", "client_id", "redirect_uri", "scope",
            "state", "code_challenge", "code_challenge_method",
        }
        if any(type(k) is not str or type(v) is not str for k, v in params.items()):
            raise OAuthFlowError("extra OAuth parameters must be strings")
        if reserved.intersection(params):
            raise OAuthFlowError("extra OAuth parameters cannot override security fields")
        if len(params) > 20 or any(len(k) > 60 or len(v) > 500 for k, v in params.items()):
            raise OAuthFlowError("extra OAuth parameters exceed their limits")
        now = self._now()
        expires = now + timedelta(seconds=self.attempt_ttl_seconds)
        attempt_id = uuid.uuid4().hex
        state = secrets.token_urlsafe(32)
        verifier = secrets.token_urlsafe(64)
        challenge = _b64url(hashlib.sha256(verifier.encode("ascii")).digest())
        state_digest = _sha256(state)
        attempt = self._public_attempt(
            attempt_id=attempt_id,
            provider=vendor,
            account_fingerprint=fingerprint,
            client_id=client_id.strip(),
            redirect_uri=redirect,
            authorization_endpoint=endpoint,
            scopes=requested_scopes,
            state_digest=state_digest,
            code_challenge=challenge,
            created_at=now,
            expires_at=expires,
            status=OAuthAttemptState.PENDING,
        )
        query = {
            **params,
            "response_type": "code",
            "client_id": client_id.strip(),
            "redirect_uri": redirect,
            "scope": " ".join(requested_scopes),
            "state": state,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        }
        parsed_endpoint = urlsplit(endpoint)
        existing = dict(parse_qs(parsed_endpoint.query, keep_blank_values=True))
        if reserved.intersection(existing):
            raise OAuthFlowError("authorization endpoint contains reserved query parameters")
        flattened = {key: values[-1] for key, values in existing.items()}
        flattened.update(query)
        authorization_url = urlunsplit((
            parsed_endpoint.scheme,
            parsed_endpoint.netloc,
            parsed_endpoint.path,
            urlencode(flattened),
            "",
        ))
        if len(authorization_url) > MAX_AUTHORIZATION_URL_LENGTH:
            raise OAuthFlowError("authorization URL exceeds its size limit")
        with self._lock:
            self._expire_locked(now)
            active = sum(
                1 for holder in self._attempts.values()
                if holder.attempt.status is OAuthAttemptState.PENDING and not holder.consumed
            )
            if active >= self.max_pending:
                raise OAuthFlowError("too many OAuth authorization attempts are pending")
            self._attempts[attempt_id] = _SecretAttempt(
                attempt=attempt,
                state_digest=state_digest,
                code_verifier=verifier,
            )
        self._audit_safely("oauth_attempt_started", {
            "provider": vendor,
            "attempt_id": attempt_id,
            "scope_count": len(requested_scopes),
        })
        return attempt, authorization_url

    def inspect(self, attempt_id: str) -> OAuthAuthorizationAttempt | None:
        if type(attempt_id) is not str or not re.fullmatch(r"[a-f0-9]{32}", attempt_id):
            return None
        now = self._now()
        with self._lock:
            self._expire_locked(now)
            holder = self._attempts.get(attempt_id)
            return holder.attempt if holder is not None else None

    def list_pending(self, *, provider: str = "") -> tuple[OAuthAuthorizationAttempt, ...]:
        now = self._now()
        with self._lock:
            self._expire_locked(now)
            rows = [
                holder.attempt for holder in self._attempts.values()
                if holder.attempt.status is OAuthAttemptState.PENDING
                and not holder.consumed
                and (not provider or holder.attempt.provider == provider.strip().lower())
            ]
        return tuple(sorted(rows, key=lambda item: (item.created_at, item.attempt_id)))

    def cancel(self, attempt_id: str, *, reason: str = "user_cancelled") -> bool:
        if type(attempt_id) is not str:
            return False
        with self._lock:
            holder = self._attempts.get(attempt_id)
            if holder is None or holder.attempt.status is not OAuthAttemptState.PENDING:
                return False
            holder.attempt = replace(
                holder.attempt,
                status=OAuthAttemptState.CANCELLED,
            )
            holder.consumed = True
            holder.code_verifier = ""
            provider = holder.attempt.provider
        safe_reason = reason if re.fullmatch(r"[a-z][a-z0-9_.-]{0,79}", reason) else "cancelled"
        self._audit_safely("oauth_attempt_cancelled", {
            "provider": provider,
            "attempt_id": attempt_id,
            "reason_code": safe_reason,
        })
        return True

    def validate_callback(
        self,
        attempt_id: str,
        callback_url: str,
    ) -> OAuthCallbackResult:
        """Validate exact redirect, state and code; consume a valid state once."""
        now = self._now()
        with self._lock:
            self._expire_locked(now)
            holder = self._attempts.get(attempt_id) if type(attempt_id) is str else None
            if holder is None:
                return OAuthCallbackResult(
                    OAuthCallbackStatus.REJECTED, "attempt_not_found", None, None,
                    "OAuth authorization attempt was not found.",
                )
            attempt = holder.attempt
            if attempt.status is OAuthAttemptState.EXPIRED:
                return OAuthCallbackResult(
                    OAuthCallbackStatus.EXPIRED, "attempt_expired", attempt, None,
                    "OAuth authorization attempt expired. Start a new sign-in.",
                )
            if holder.consumed or attempt.status is not OAuthAttemptState.PENDING:
                return OAuthCallbackResult(
                    OAuthCallbackStatus.REJECTED, "callback_replayed", attempt, None,
                    "This OAuth callback has already been consumed.",
                )
            if type(callback_url) is not str or len(callback_url) > MAX_CALLBACK_LENGTH:
                return OAuthCallbackResult(
                    OAuthCallbackStatus.REJECTED, "callback_invalid", attempt, None,
                    "OAuth redirect callback is invalid.",
                )
            try:
                parsed = urlsplit(callback_url)
                expected = urlsplit(attempt.redirect_uri)
                if (
                    parsed.scheme.lower() != expected.scheme.lower()
                    or (parsed.hostname or "").lower() != (expected.hostname or "").lower()
                    or parsed.port != expected.port
                    or parsed.path != expected.path
                    or parsed.fragment
                ):
                    return OAuthCallbackResult(
                        OAuthCallbackStatus.REJECTED, "redirect_mismatch", attempt, None,
                        "OAuth callback did not match the registered redirect URI.",
                    )
                params = parse_qs(parsed.query, keep_blank_values=True, strict_parsing=False)
            except ValueError:
                return OAuthCallbackResult(
                    OAuthCallbackStatus.REJECTED, "callback_invalid", attempt, None,
                    "OAuth redirect callback is invalid.",
                )
            states = params.get("state", [])
            if len(states) != 1 or not states[0]:
                return OAuthCallbackResult(
                    OAuthCallbackStatus.REJECTED, "state_missing", attempt, None,
                    "OAuth callback is missing its state value.",
                )
            provided_digest = _sha256(states[0])
            if not hmac.compare_digest(provided_digest, holder.state_digest):
                return OAuthCallbackResult(
                    OAuthCallbackStatus.REJECTED, "state_mismatch", attempt, None,
                    "OAuth callback state did not match this sign-in attempt.",
                )
            errors = params.get("error", [])
            if errors:
                holder.consumed = True
                holder.code_verifier = ""
                holder.attempt = replace(
                    attempt,
                    status=OAuthAttemptState.DENIED,
                )
                reason = errors[0].strip().lower()
                reason_code = reason if re.fullmatch(r"[a-z0-9_.-]{1,80}", reason) else "provider_denied"
                self._audit_safely("oauth_attempt_denied", {
                    "provider": attempt.provider,
                    "attempt_id": attempt_id,
                    "reason_code": reason_code,
                })
                return OAuthCallbackResult(
                    OAuthCallbackStatus.DENIED, reason_code, holder.attempt, None,
                    "The provider denied or cancelled the OAuth authorization.",
                )
            codes = params.get("code", [])
            if len(codes) != 1 or not codes[0] or len(codes[0]) > MAX_AUTH_CODE_LENGTH:
                return OAuthCallbackResult(
                    OAuthCallbackStatus.REJECTED, "authorization_code_invalid", attempt, None,
                    "OAuth callback did not contain one valid authorization code.",
                )
            code = codes[0]
            verifier = holder.code_verifier
            holder.consumed = True
            holder.code_verifier = ""
            holder.attempt = replace(
                attempt,
                status=OAuthAttemptState.AUTHORIZED,
            )
            grant = OAuthAuthorizationGrant(
                attempt_id=attempt_id,
                provider=attempt.provider,
                client_id=attempt.client_id,
                redirect_uri=attempt.redirect_uri,
                authorization_code=code,
                code_verifier=verifier,
                granted_scopes_requested=attempt.scopes,
            )
        self._audit_safely("oauth_attempt_authorized", {
            "provider": attempt.provider,
            "attempt_id": attempt_id,
            "scope_count": len(attempt.scopes),
        })
        return OAuthCallbackResult(
            OAuthCallbackStatus.ACCEPTED,
            "callback_accepted",
            holder.attempt,
            grant,
            "OAuth callback passed state, redirect and PKCE checks.",
        )

    def prune(self, *, retain_terminal_seconds: int = 300) -> int:
        if type(retain_terminal_seconds) is not int or not 0 <= retain_terminal_seconds <= 86400:
            raise OAuthFlowError("terminal retention is invalid")
        now = self._now()
        cutoff = now - timedelta(seconds=retain_terminal_seconds)
        removed = 0
        with self._lock:
            self._expire_locked(now)
            for attempt_id, holder in list(self._attempts.items()):
                created = datetime.fromisoformat(holder.attempt.created_at)
                if holder.attempt.status is not OAuthAttemptState.PENDING and created <= cutoff:
                    self._attempts.pop(attempt_id, None)
                    removed += 1
        return removed

    def pending_count(self) -> int:
        return len(self.list_pending())


__all__ = [
    "OAuthAttemptState",
    "OAuthAuthorizationAttempt",
    "OAuthAuthorizationGrant",
    "OAuthCallbackResult",
    "OAuthCallbackStatus",
    "OAuthFlowError",
    "OAuthFlowGuard",
]
