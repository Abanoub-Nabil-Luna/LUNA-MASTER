# -*- coding: utf-8 -*-
"""Least-privilege preflight for connector actions.

This component is intentionally not an execution or approval gate. It checks
whether a saved connection's granted OAuth scopes can support a requested
capability, validates outbound data, and describes the existing central
permission requirement. The caller must still pass the actual operation
through VEIO's existing ExecutionGate / luna_gate / IntegrationHub.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import threading
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Mapping

from modules.foundation.contracts import PERMISSION_LEVELS
from modules.foundation.outbound_guard import find_outbound_secrets
from modules.foundation.secrets import scrub_text
from modules.integration.connection_policy import (
    ConnectionScopePolicy,
    ScopeAccess,
    ScopeRequirement,
    ScopeDecision,
    normalize_provider,
    normalize_scopes,
)


MAX_ACTION_NAME = 100
MAX_DESCRIPTION = 500
MAX_PAYLOAD_BYTES = 128 * 1024
MAX_CAPABILITIES = 64
MAX_DECISION_CACHE = 1000


class ConnectionAccessError(ValueError):
    """Invalid connector action preflight data."""


class AccessDecision(str, Enum):
    ALLOW = "allow"
    NEEDS_APPROVAL = "needs_approval"
    DENY = "deny"


@dataclass(frozen=True, slots=True)
class ConnectionActionRequest:
    provider: str
    account: str
    action: str
    description: str
    permission: str
    minimum_access: ScopeAccess
    all_of: tuple[str, ...] = ()
    any_of: tuple[str, ...] = ()
    destructive: bool = False
    risk: str = "medium"

    def __post_init__(self) -> None:
        if normalize_provider(self.provider) != self.provider:
            raise ConnectionAccessError("provider must be canonical")
        if type(self.account) is not str or not self.account.strip() or len(self.account) > 200:
            raise ConnectionAccessError("account identifier is invalid")
        if type(self.action) is not str or not re.fullmatch(r"[a-z][a-z0-9_.-]{0,99}", self.action):
            raise ConnectionAccessError("action name is invalid")
        if type(self.description) is not str or len(self.description) > MAX_DESCRIPTION:
            raise ConnectionAccessError("action description exceeds its limit")
        if type(self.permission) is not str or self.permission not in PERMISSION_LEVELS:
            raise ConnectionAccessError("permission is unknown to VEIO")
        if not isinstance(self.minimum_access, ScopeAccess):
            raise ConnectionAccessError("minimum_access must be a ScopeAccess")
        if type(self.destructive) is not bool:
            raise ConnectionAccessError("destructive must be a boolean")
        if self.risk not in ("low", "medium", "high", "critical", "unknown"):
            raise ConnectionAccessError("risk level is invalid")
        capabilities = self.all_of + self.any_of
        if len(capabilities) > MAX_CAPABILITIES:
            raise ConnectionAccessError("too many required capabilities")


@dataclass(frozen=True, slots=True)
class ConnectionAccessDecision:
    decision: AccessDecision
    reason_code: str
    provider: str
    action: str
    account_fingerprint: str
    permission: str
    minimum_access: str
    missing_all: tuple[str, ...]
    missing_any: tuple[str, ...]
    supporting_scopes: tuple[str, ...]
    central_approval_required: bool
    request_digest: str
    scope_digest: str
    safe_reason: str

    @property
    def allowed_by_scope(self) -> bool:
        return self.decision in (AccessDecision.ALLOW, AccessDecision.NEEDS_APPROVAL)

    def to_dict(self) -> dict:
        return {
            "decision": self.decision.value,
            "reason_code": self.reason_code,
            "provider": self.provider,
            "action": self.action,
            "account_fingerprint": self.account_fingerprint,
            "permission": self.permission,
            "minimum_access": self.minimum_access,
            "missing_all": list(self.missing_all),
            "missing_any": list(self.missing_any),
            "supporting_scopes": list(self.supporting_scopes),
            "central_approval_required": self.central_approval_required,
            "request_digest": self.request_digest,
            "scope_digest": self.scope_digest,
            "safe_reason": self.safe_reason,
        }


@dataclass(frozen=True, slots=True)
class _ConnectionView:
    provider: str
    account: str
    status: str
    scopes: tuple[str, ...]


def _canonical_payload(payload: object) -> tuple[dict, str]:
    if payload is None:
        value: dict = {}
    elif isinstance(payload, Mapping):
        value = dict(payload)
    else:
        raise ConnectionAccessError("outbound payload must be a mapping")
    try:
        encoded = json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError, RecursionError, OverflowError):
        raise ConnectionAccessError("outbound payload must be finite JSON") from None
    if len(encoded) > MAX_PAYLOAD_BYTES:
        raise ConnectionAccessError("outbound payload exceeds the 128 KiB limit")
    findings = find_outbound_secrets(value)
    if findings:
        raise ConnectionAccessError(
            "outbound payload blocked by credential guard: " + ", ".join(findings)
        )
    digest = hashlib.sha256(encoded).hexdigest()
    try:
        copied = json.loads(encoded.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        raise ConnectionAccessError("outbound payload cannot be copied safely") from None
    if type(copied) is not dict:
        raise ConnectionAccessError("outbound payload root must be an object")
    return copied, digest


class ConnectionScopeGuard:
    """Thread-safe scope preflight in front of the existing central gate."""

    def __init__(
        self,
        connection_manager,
        *,
        policy: ConnectionScopePolicy | None = None,
        privacy_mode: Callable[[], bool] | None = None,
        audit: Callable[[str, dict], None] | None = None,
        trusted_provider: Callable[[str], bool] | None = None,
    ):
        if connection_manager is None:
            raise ConnectionAccessError("ConnectionManager is required")
        for name, callback in (
            ("privacy_mode", privacy_mode),
            ("audit", audit),
            ("trusted_provider", trusted_provider),
        ):
            if callback is not None and not callable(callback):
                raise ConnectionAccessError(f"{name} must be callable")
        self.connection_manager = connection_manager
        self.policy = policy or ConnectionScopePolicy()
        self._privacy_mode = privacy_mode or (lambda: False)
        self._audit = audit
        self._trusted_provider = trusted_provider or (lambda _provider: True)
        self._lock = threading.RLock()
        self._last_decisions: dict[str, ConnectionAccessDecision] = {}

    @staticmethod
    def _connection_view(raw: object) -> _ConnectionView | None:
        if raw is None:
            return None
        if type(raw) is not dict:
            raise ConnectionAccessError("connection metadata is malformed")
        provider = normalize_provider(raw.get("provider"))
        account = raw.get("account")
        status = raw.get("status")
        if type(account) is not str or not account.strip() or len(account) > 200:
            raise ConnectionAccessError("connection account metadata is malformed")
        if status not in ("connected", "revoked") or type(status) is not str:
            raise ConnectionAccessError("connection status is unknown")
        scopes = normalize_scopes(raw.get("scopes", []))
        return _ConnectionView(provider, account, status, scopes)

    @staticmethod
    def _account_fingerprint(provider: str, account: str) -> str:
        return hashlib.sha256((provider + "\n" + account).encode("utf-8")).hexdigest()[:24]

    @staticmethod
    def _scope_digest(provider: str, scopes: tuple[str, ...]) -> str:
        raw = json.dumps(
            {"provider": provider, "scopes": list(scopes)},
            ensure_ascii=True,
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    @staticmethod
    def _request_digest(request: ConnectionActionRequest, payload_digest: str) -> str:
        raw = json.dumps({
            "provider": request.provider,
            "action": request.action,
            "permission": request.permission,
            "minimum_access": request.minimum_access.value,
            "all_of": list(request.all_of),
            "any_of": list(request.any_of),
            "destructive": request.destructive,
            "risk": request.risk,
            "description": scrub_text(request.description, max_chars=MAX_DESCRIPTION),
            "payload_sha256": payload_digest,
        }, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _audit_safely(self, decision: ConnectionAccessDecision) -> None:
        if self._audit is None:
            return
        try:
            self._audit("connection_scope_preflight", {
                "provider": decision.provider,
                "action": decision.action,
                "decision": decision.decision.value,
                "reason_code": decision.reason_code,
                "account_fingerprint": decision.account_fingerprint,
                "request_digest": decision.request_digest,
                "scope_digest": decision.scope_digest,
            })
        except Exception:
            pass

    def _remember(self, decision: ConnectionAccessDecision) -> None:
        with self._lock:
            self._last_decisions[decision.request_digest] = decision
            if len(self._last_decisions) > MAX_DECISION_CACHE:
                for key in list(self._last_decisions)[: len(self._last_decisions) - MAX_DECISION_CACHE]:
                    self._last_decisions.pop(key, None)
        self._audit_safely(decision)

    def evaluate(
        self,
        request: ConnectionActionRequest,
        payload: object = None,
    ) -> ConnectionAccessDecision:
        """Check scopes and payload only; does not authorize or execute the action."""
        if not isinstance(request, ConnectionActionRequest):
            raise ConnectionAccessError("request must be a ConnectionActionRequest")
        _, payload_digest = _canonical_payload(payload)
        request_digest = self._request_digest(request, payload_digest)
        fingerprint = self._account_fingerprint(request.provider, request.account)
        empty_scope_digest = self._scope_digest(request.provider, ())
        try:
            privacy = self._privacy_mode()
        except Exception:
            privacy = True
        try:
            trusted = self._trusted_provider(request.provider)
        except Exception:
            trusted = False

        if type(privacy) is not bool or privacy:
            decision = ConnectionAccessDecision(
                AccessDecision.DENY, "privacy_mode", request.provider,
                request.action, fingerprint, request.permission,
                request.minimum_access.value, (), (), (), False,
                request_digest, empty_scope_digest,
                "Cloud access is disabled by privacy policy.",
            )
            self._remember(decision)
            return decision
        if type(trusted) is not bool or not trusted:
            decision = ConnectionAccessDecision(
                AccessDecision.DENY, "provider_not_trusted", request.provider,
                request.action, fingerprint, request.permission,
                request.minimum_access.value, (), (), (), False,
                request_digest, empty_scope_digest,
                "Provider is not approved by the provider trust policy.",
            )
            self._remember(decision)
            return decision

        try:
            raw = self.connection_manager.get(request.provider, request.account)
            connection = self._connection_view(raw)
        except Exception:
            connection = None
        if connection is None or connection.status != "connected":
            decision = ConnectionAccessDecision(
                AccessDecision.DENY, "connection_missing", request.provider,
                request.action, fingerprint, request.permission,
                request.minimum_access.value, request.all_of, request.any_of, (),
                False, request_digest, empty_scope_digest,
                "No active saved connection is available.",
            )
            self._remember(decision)
            return decision

        assessment = self.policy.assess(
            request.provider,
            connection.scopes,
            provider_is_trusted=True,
            privacy_mode=False,
        )
        requirement = ScopeRequirement(
            provider=request.provider,
            all_of=request.all_of,
            any_of=request.any_of,
            minimum_access=request.minimum_access,
            description=request.description,
        )
        scope_result = self.policy.check_requirement(
            request.provider,
            connection.scopes,
            requirement,
            approval_available=False,
        )
        allowed = scope_result.allowed and assessment.decision is not ScopeDecision.DENY
        policy_review = assessment.decision is ScopeDecision.REVIEW
        central_required = (
            request.permission in {
                "fs_write", "memory_write", "shell", "app_control", "browser",
                "network", "privacy_read", "plugin_execute", "computer_files",
                "computer_input", "computer_power", "computer_screen",
            }
            or request.destructive
            or request.minimum_access in (ScopeAccess.WRITE, ScopeAccess.ADMIN)
            or policy_review
        )
        if assessment.decision is ScopeDecision.DENY:
            status = AccessDecision.DENY
            code = "scope_policy_denied"
            reason = "One or more granted OAuth scopes are blocked by least-privilege policy."
        elif not scope_result.allowed:
            status = AccessDecision.DENY
            code = "required_scope_missing"
            reason = scope_result.reason
        elif central_required:
            status = AccessDecision.NEEDS_APPROVAL
            code = "central_gate_required"
            reason = (
                "Scope coverage is sufficient; continue through VEIO's existing central approval gate."
                if not policy_review else
                "The scope policy requires a user review; continue through VEIO's existing central approval gate."
            )
        else:
            status = AccessDecision.ALLOW
            code = "scope_covered"
            reason = "The saved connection scopes cover this action."
        decision = ConnectionAccessDecision(
            status,
            code,
            request.provider,
            request.action,
            fingerprint,
            request.permission,
            request.minimum_access.value,
            scope_result.missing_all,
            scope_result.missing_any,
            scope_result.supporting_scopes,
            central_required,
            request_digest,
            self._scope_digest(request.provider, connection.scopes),
            scrub_text(reason, max_chars=MAX_DESCRIPTION),
        )
        self._remember(decision)
        return decision

    def require_scopes(
        self,
        request: ConnectionActionRequest,
        payload: object = None,
    ) -> ConnectionAccessDecision:
        """Raise before action dispatch when connection scopes are insufficient.

        A NEEDS_APPROVAL result is not an approval. The caller must continue
        through the existing central gate and must not infer consent from this
        check.
        """
        decision = self.evaluate(request, payload)
        if decision.decision is AccessDecision.DENY:
            raise ConnectionAccessError(
                f"connection scope check denied ({decision.reason_code})"
            )
        return decision

    def last_decision(self, request_digest: str) -> ConnectionAccessDecision | None:
        if type(request_digest) is not str or not re.fullmatch(r"[a-f0-9]{64}", request_digest):
            return None
        with self._lock:
            return self._last_decisions.get(request_digest)


__all__ = [
    "AccessDecision",
    "ConnectionAccessDecision",
    "ConnectionAccessError",
    "ConnectionActionRequest",
    "ConnectionScopeGuard",
]
