# -*- coding: utf-8 -*-
"""Named least-privilege policy profiles for VEIO app connections.

Profiles add a global ceiling above provider OAuth scopes and action contracts.
Their evaluation is an advisory preflight: it can narrow access or require
central approval, while the connection control plane still applies the saved
OAuth scope guard and VEIO's central execution permission gate. This module
never dispatches remote actions.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import re
import threading
import uuid
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Callable, Mapping
from urllib.parse import urlsplit

from modules.integration.connection_policy import (
    ConnectionScopePolicy,
    ScopeAccess,
    ScopeAssessment,
    ScopeDecision,
)
from modules.integration.connection_usage import UsagePolicy
from modules.integration.provider_registry import ProviderManifest, ProviderRisk, ProviderTrust


MAX_PROFILE_COUNT = 100
MIN_PLAN_TTL_SECONDS = 30
MAX_PLAN_TTL_SECONDS = 1800


class PolicyProfileError(ValueError):
    """Invalid connector policy profile or mutation plan."""


class PolicyProfileKind(str, Enum):
    STRICT = "strict"
    BALANCED = "balanced"
    READ_ONLY = "read_only"
    DEVELOPER = "developer"
    CUSTOM = "custom"


class PolicyDecision(str, Enum):
    ALLOW = "allow"
    REVIEW = "review"
    DENY = "deny"


class ProfileMutationKind(str, Enum):
    ACTIVATE = "activate"
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"


def _canonical(value: object) -> str:
    try:
        return json.dumps(
            value, ensure_ascii=True, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        )
    except (TypeError, ValueError, OverflowError, RecursionError):
        raise PolicyProfileError("profile data is not serializable") from None


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _risk_rank(risk: ProviderRisk) -> int:
    return {
        ProviderRisk.LOW: 0,
        ProviderRisk.MEDIUM: 1,
        ProviderRisk.HIGH: 2,
        ProviderRisk.CRITICAL: 3,
        ProviderRisk.UNKNOWN: 4,
    }[risk]


def _domain_match(host: str, rule: str) -> bool:
    return host == rule or host.endswith("." + rule)


@dataclass(frozen=True, slots=True)
class ConnectionPolicyProfile:
    profile_id: str
    display_name: str
    kind: PolicyProfileKind
    allowed_providers: tuple[str, ...]
    denied_providers: tuple[str, ...]
    allowed_domains: tuple[str, ...]
    denied_domains: tuple[str, ...]
    allowed_actions: tuple[str, ...]
    denied_actions: tuple[str, ...]
    max_provider_risk: ProviderRisk
    max_action_risk: ProviderRisk
    max_scope_access: ScopeAccess
    allow_write_actions: bool
    allow_admin_scopes: bool
    allow_unknown_scopes: bool
    allow_unreviewed_providers: bool
    allow_local_loopback: bool
    require_central_approval: bool
    require_approval_for_write: bool
    require_approval_for_destructive: bool
    privacy_mode: bool
    daily_call_limit: int
    minute_call_limit: int
    burst_capacity: int
    refill_per_second: float
    max_pending_reservations: int
    version: int = 1

    def __post_init__(self) -> None:
        if type(self.profile_id) is not str or not re.fullmatch(r"[a-z][a-z0-9_.-]{0,47}", self.profile_id):
            raise PolicyProfileError("profile_id is invalid")
        if type(self.display_name) is not str or not self.display_name.strip() or len(self.display_name) > 100:
            raise PolicyProfileError("profile display name is invalid")
        if not isinstance(self.kind, PolicyProfileKind):
            raise PolicyProfileError("profile kind is invalid")
        builtins = {
            "strict": PolicyProfileKind.STRICT,
            "balanced": PolicyProfileKind.BALANCED,
            "read_only": PolicyProfileKind.READ_ONLY,
            "developer": PolicyProfileKind.DEVELOPER,
        }
        if self.kind is PolicyProfileKind.CUSTOM and self.profile_id in builtins:
            raise PolicyProfileError("built-in profile ID is reserved")
        if self.kind is not PolicyProfileKind.CUSTOM and builtins.get(self.profile_id) is not self.kind:
            raise PolicyProfileError("built-in profile ID and kind must match")
        for name, rows, maximum in (
            ("allowed_providers", self.allowed_providers, 200),
            ("denied_providers", self.denied_providers, 200),
            ("allowed_domains", self.allowed_domains, 200),
            ("denied_domains", self.denied_domains, 200),
            ("allowed_actions", self.allowed_actions, 500),
            ("denied_actions", self.denied_actions, 500),
        ):
            if type(rows) is not tuple or len(rows) > maximum:
                raise PolicyProfileError(f"{name} exceeds its supported limit")
            if any(type(item) is not str or not item.strip() or len(item) > 253 for item in rows):
                raise PolicyProfileError(f"{name} contains invalid values")
            if len(set(rows)) != len(rows):
                raise PolicyProfileError(f"{name} contains duplicates")
        for provider in self.allowed_providers + self.denied_providers:
            if not re.fullmatch(r"[a-z][a-z0-9_.-]{0,47}", provider):
                raise PolicyProfileError("provider allowlist contains an invalid identifier")
        for action in self.allowed_actions + self.denied_actions:
            if not re.fullmatch(r"[a-z][a-z0-9_.-]{0,99}", action):
                raise PolicyProfileError("action allowlist contains an invalid identifier")
        for domain in self.allowed_domains + self.denied_domains:
            if domain != domain.strip().lower().rstrip(".") or not re.fullmatch(r"[a-z0-9.-]{1,253}", domain):
                raise PolicyProfileError("domain rule must be a canonical DNS hostname")
            if domain.startswith(".") or ".." in domain:
                raise PolicyProfileError("domain rules must be exact hostnames or parent domains")
            try:
                address = ipaddress.ip_address(domain)
            except ValueError:
                address = None
            if address is not None or domain in ("localhost", "localhost.localdomain") or domain.endswith((".local", ".internal", ".test", ".invalid")):
                raise PolicyProfileError("domain rules cannot target local, reserved or IP hosts")
        if set(self.allowed_providers) & set(self.denied_providers):
            raise PolicyProfileError("provider allowlist and denylist overlap")
        if set(self.allowed_actions) & set(self.denied_actions):
            raise PolicyProfileError("action allowlist and denylist overlap")
        if set(self.allowed_domains) & set(self.denied_domains):
            raise PolicyProfileError("domain allowlist and denylist overlap")
        if not isinstance(self.max_provider_risk, ProviderRisk) or not isinstance(self.max_action_risk, ProviderRisk):
            raise PolicyProfileError("risk ceilings are invalid")
        if self.max_provider_risk in (ProviderRisk.CRITICAL, ProviderRisk.UNKNOWN):
            raise PolicyProfileError("provider risk ceiling cannot be critical or unknown")
        if self.max_action_risk in (ProviderRisk.CRITICAL, ProviderRisk.UNKNOWN):
            raise PolicyProfileError("action risk ceiling cannot be critical or unknown")
        if not isinstance(self.max_scope_access, ScopeAccess):
            raise PolicyProfileError("scope access ceiling is invalid")
        flags = (
            self.allow_write_actions, self.allow_admin_scopes, self.allow_unknown_scopes,
            self.allow_unreviewed_providers, self.allow_local_loopback,
            self.require_central_approval, self.require_approval_for_write,
            self.require_approval_for_destructive, self.privacy_mode,
        )
        if any(type(flag) is not bool for flag in flags):
            raise PolicyProfileError("profile flags must be booleans")
        if self.allow_admin_scopes or self.max_scope_access is ScopeAccess.ADMIN:
            raise PolicyProfileError("administrative OAuth scopes must remain denied")
        if self.allow_write_actions and self.max_scope_access is ScopeAccess.READ:
            raise PolicyProfileError("write actions require a write-capable scope ceiling")
        if self.privacy_mode and self.allow_unreviewed_providers:
            raise PolicyProfileError("privacy mode cannot allow unreviewed providers")
        for name, value, low, high in (
            ("daily_call_limit", self.daily_call_limit, 1, 1_000_000),
            ("minute_call_limit", self.minute_call_limit, 1, 100_000),
            ("burst_capacity", self.burst_capacity, 1, 100_000),
            ("max_pending_reservations", self.max_pending_reservations, 1, 1000),
        ):
            if type(value) is not int or not low <= value <= high:
                raise PolicyProfileError(f"{name} is outside its supported range")
        if type(self.refill_per_second) not in (int, float) or isinstance(self.refill_per_second, bool) or not 0 < self.refill_per_second <= 100_000:
            raise PolicyProfileError("refill_per_second is invalid")
        if type(self.version) is not int or self.version < 1:
            raise PolicyProfileError("version must be a positive integer")

    def usage_policy(self) -> UsagePolicy:
        return UsagePolicy(
            daily_call_limit=self.daily_call_limit,
            minute_call_limit=self.minute_call_limit,
            burst_capacity=self.burst_capacity,
            refill_per_second=float(self.refill_per_second),
            max_pending_reservations=self.max_pending_reservations,
            enabled=True,
        )

    def to_dict(self) -> dict:
        return {
            "profile_id": self.profile_id, "display_name": self.display_name,
            "kind": self.kind.value,
            "allowed_providers": list(self.allowed_providers),
            "denied_providers": list(self.denied_providers),
            "allowed_domains": list(self.allowed_domains),
            "denied_domains": list(self.denied_domains),
            "allowed_actions": list(self.allowed_actions),
            "denied_actions": list(self.denied_actions),
            "max_provider_risk": self.max_provider_risk.value,
            "max_action_risk": self.max_action_risk.value,
            "max_scope_access": self.max_scope_access.value,
            "allow_write_actions": self.allow_write_actions,
            "allow_admin_scopes": self.allow_admin_scopes,
            "allow_unknown_scopes": self.allow_unknown_scopes,
            "allow_unreviewed_providers": self.allow_unreviewed_providers,
            "allow_local_loopback": self.allow_local_loopback,
            "require_central_approval": self.require_central_approval,
            "require_approval_for_write": self.require_approval_for_write,
            "require_approval_for_destructive": self.require_approval_for_destructive,
            "privacy_mode": self.privacy_mode,
            "daily_call_limit": self.daily_call_limit,
            "minute_call_limit": self.minute_call_limit,
            "burst_capacity": self.burst_capacity,
            "refill_per_second": float(self.refill_per_second),
            "max_pending_reservations": self.max_pending_reservations,
            "version": self.version,
        }

    @classmethod
    def from_dict(cls, value: Mapping[str, object]) -> "ConnectionPolicyProfile":
        expected = {
            "profile_id", "display_name", "kind", "allowed_providers", "denied_providers",
            "allowed_domains", "denied_domains", "allowed_actions", "denied_actions",
            "max_provider_risk", "max_action_risk", "max_scope_access", "allow_write_actions",
            "allow_admin_scopes", "allow_unknown_scopes", "allow_unreviewed_providers",
            "allow_local_loopback", "require_central_approval", "require_approval_for_write",
            "require_approval_for_destructive", "privacy_mode", "daily_call_limit",
            "minute_call_limit", "burst_capacity", "refill_per_second",
            "max_pending_reservations", "version",
        }
        if not isinstance(value, Mapping) or set(value) != expected:
            raise PolicyProfileError("profile document shape is invalid")
        try:
            return cls(
                profile_id=value["profile_id"], display_name=value["display_name"],
                kind=PolicyProfileKind(value["kind"]),
                allowed_providers=tuple(value["allowed_providers"]),
                denied_providers=tuple(value["denied_providers"]),
                allowed_domains=tuple(value["allowed_domains"]),
                denied_domains=tuple(value["denied_domains"]),
                allowed_actions=tuple(value["allowed_actions"]),
                denied_actions=tuple(value["denied_actions"]),
                max_provider_risk=ProviderRisk(value["max_provider_risk"]),
                max_action_risk=ProviderRisk(value["max_action_risk"]),
                max_scope_access=ScopeAccess(value["max_scope_access"]),
                allow_write_actions=value["allow_write_actions"],
                allow_admin_scopes=value["allow_admin_scopes"],
                allow_unknown_scopes=value["allow_unknown_scopes"],
                allow_unreviewed_providers=value["allow_unreviewed_providers"],
                allow_local_loopback=value["allow_local_loopback"],
                require_central_approval=value["require_central_approval"],
                require_approval_for_write=value["require_approval_for_write"],
                require_approval_for_destructive=value["require_approval_for_destructive"],
                privacy_mode=value["privacy_mode"], daily_call_limit=value["daily_call_limit"],
                minute_call_limit=value["minute_call_limit"], burst_capacity=value["burst_capacity"],
                refill_per_second=value["refill_per_second"],
                max_pending_reservations=value["max_pending_reservations"], version=value["version"],
            )
        except (TypeError, ValueError, KeyError):
            raise PolicyProfileError("profile document contains invalid values") from None


@dataclass(frozen=True, slots=True)
class PolicyEvaluation:
    decision: PolicyDecision
    profile_id: str
    provider: str
    action: str
    reason_codes: tuple[str, ...]
    central_approval_required: bool
    scope_assessment: ScopeAssessment | None
    profile_digest: str

    def to_dict(self) -> dict:
        return {
            "decision": self.decision.value, "profile_id": self.profile_id,
            "provider": self.provider, "action": self.action,
            "reason_codes": list(self.reason_codes),
            "central_approval_required": self.central_approval_required,
            "scope_assessment": self.scope_assessment.to_dict() if self.scope_assessment else None,
            "profile_digest": self.profile_digest,
        }


@dataclass(frozen=True, slots=True)
class ProfileMutationPlan:
    plan_id: str
    kind: ProfileMutationKind
    profile_id: str
    base_catalog_digest: str
    candidate: ConnectionPolicyProfile | None
    candidate_digest: str
    created_at: str
    expires_at: str
    plan_digest: str


@dataclass(frozen=True, slots=True)
class ProfileMutationResult:
    plan_id: str
    kind: ProfileMutationKind
    profile_id: str
    active_profile_id: str
    catalog_digest: str
    applied: bool


def _make_profile(
    profile_id: str, name: str, kind: PolicyProfileKind,
    *, provider_risk: ProviderRisk, action_risk: ProviderRisk,
    scope_access: ScopeAccess, writes: bool, unknown: bool,
    daily: int, minute: int, burst: int, refill: float, pending: int,
    approval_write: bool = True, approval_destructive: bool = True,
) -> ConnectionPolicyProfile:
    return ConnectionPolicyProfile(
        profile_id=profile_id, display_name=name, kind=kind,
        allowed_providers=(), denied_providers=(), allowed_domains=(), denied_domains=(),
        allowed_actions=(), denied_actions=(),
        max_provider_risk=provider_risk, max_action_risk=action_risk,
        max_scope_access=scope_access, allow_write_actions=writes,
        allow_admin_scopes=False, allow_unknown_scopes=unknown,
        allow_unreviewed_providers=False, allow_local_loopback=False,
        require_central_approval=True, require_approval_for_write=approval_write,
        require_approval_for_destructive=approval_destructive, privacy_mode=False,
        daily_call_limit=daily, minute_call_limit=minute, burst_capacity=burst,
        refill_per_second=refill, max_pending_reservations=pending,
    )


def builtin_policy_profiles() -> tuple[ConnectionPolicyProfile, ...]:
    return (
        _make_profile("strict", "Strict protection", PolicyProfileKind.STRICT,
            provider_risk=ProviderRisk.LOW, action_risk=ProviderRisk.LOW,
            scope_access=ScopeAccess.READ, writes=False, unknown=False,
            daily=150, minute=20, burst=3, refill=0.25, pending=10),
        _make_profile("balanced", "Balanced", PolicyProfileKind.BALANCED,
            provider_risk=ProviderRisk.HIGH, action_risk=ProviderRisk.MEDIUM,
            scope_access=ScopeAccess.READ, writes=False, unknown=False,
            daily=1000, minute=60, burst=10, refill=1.0, pending=100),
        _make_profile("read_only", "Read only", PolicyProfileKind.READ_ONLY,
            provider_risk=ProviderRisk.HIGH, action_risk=ProviderRisk.MEDIUM,
            scope_access=ScopeAccess.READ, writes=False, unknown=False,
            daily=2000, minute=100, burst=20, refill=2.0, pending=150),
        _make_profile("developer", "Reviewed developer tools", PolicyProfileKind.DEVELOPER,
            provider_risk=ProviderRisk.HIGH, action_risk=ProviderRisk.HIGH,
            scope_access=ScopeAccess.WRITE, writes=True, unknown=True,
            daily=5000, minute=180, burst=30, refill=3.0, pending=200),
    )


class ConnectionPolicyProfileManager:
    """Evaluate and manage a bounded catalogue of connector policy profiles."""

    def __init__(self, *, scope_policy: ConnectionScopePolicy | None = None,
                 clock: Callable[[], datetime] | None = None, plan_ttl_seconds: int = 600,
                 audit: Callable[[str, dict], None] | None = None):
        if type(plan_ttl_seconds) is not int or not MIN_PLAN_TTL_SECONDS <= plan_ttl_seconds <= MAX_PLAN_TTL_SECONDS:
            raise PolicyProfileError("profile plan TTL is invalid")
        if clock is not None and not callable(clock):
            raise PolicyProfileError("clock must be callable")
        if audit is not None and not callable(audit):
            raise PolicyProfileError("audit must be callable")
        self.scope_policy = scope_policy or ConnectionScopePolicy()
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self.plan_ttl_seconds = plan_ttl_seconds
        self._audit = audit
        self._lock = threading.RLock()
        self._profiles = {item.profile_id: item for item in builtin_policy_profiles()}
        self._active_profile_id = "balanced"
        self._plans: dict[str, ProfileMutationPlan] = {}

    def _now(self) -> datetime:
        value = self._clock()
        if not isinstance(value, datetime) or value.tzinfo is None:
            raise PolicyProfileError("clock must return timezone-aware datetime")
        return value.astimezone(timezone.utc)

    def _catalog(self) -> dict:
        return {
            "active_profile_id": self._active_profile_id,
            "profiles": [item.to_dict() for item in sorted(self._profiles.values(), key=lambda x: x.profile_id)],
        }

    def _audit_safely(self, event: str, payload: dict) -> None:
        if self._audit:
            try:
                self._audit(event, payload)
            except Exception:
                pass

    @property
    def active_profile_id(self) -> str:
        with self._lock:
            return self._active_profile_id

    @property
    def active_profile(self) -> ConnectionPolicyProfile:
        with self._lock:
            return self._profiles[self._active_profile_id]

    def list_profiles(self) -> tuple[ConnectionPolicyProfile, ...]:
        with self._lock:
            return tuple(sorted(self._profiles.values(), key=lambda x: (x.kind is PolicyProfileKind.CUSTOM, x.profile_id)))

    def get_profile(self, profile_id: str) -> ConnectionPolicyProfile | None:
        with self._lock:
            return self._profiles.get(profile_id)

    def catalog_digest(self) -> str:
        with self._lock:
            return _digest(self._catalog())

    def validate_profile(self, profile: ConnectionPolicyProfile) -> tuple[str, ...]:
        if not isinstance(profile, ConnectionPolicyProfile):
            raise PolicyProfileError("ConnectionPolicyProfile is required")
        issues = []
        if profile.allow_admin_scopes or profile.max_scope_access is ScopeAccess.ADMIN:
            issues.append("administrative OAuth scopes must remain denied")
        if profile.allow_write_actions and profile.max_scope_access is ScopeAccess.READ:
            issues.append("write actions need a write-capable scope ceiling")
        if profile.privacy_mode and profile.allow_unreviewed_providers:
            issues.append("privacy mode cannot permit unreviewed providers")
        return tuple(issues)

    def usage_policy(self, profile_id: str | None = None) -> UsagePolicy:
        profile = self.get_profile(profile_id or self.active_profile_id)
        if profile is None:
            raise PolicyProfileError("profile does not exist")
        return profile.usage_policy()

    def _provider_decision(self, profile: ConnectionPolicyProfile, manifest: ProviderManifest) -> tuple[PolicyDecision, list[str]]:
        reasons: list[str] = []
        if manifest.provider_id in profile.denied_providers:
            return PolicyDecision.DENY, ["provider_denied_by_profile"]
        if profile.allowed_providers and manifest.provider_id not in profile.allowed_providers:
            return PolicyDecision.DENY, ["provider_not_in_allowlist"]
        if profile.privacy_mode:
            return PolicyDecision.DENY, ["privacy_mode_enabled"]
        if not manifest.enabled:
            return PolicyDecision.DENY, ["provider_disabled"]
        if manifest.trust is not ProviderTrust.REVIEWED:
            if not profile.allow_unreviewed_providers:
                return PolicyDecision.DENY, ["provider_not_reviewed"]
            reasons.append("provider_not_reviewed")
        if _risk_rank(manifest.risk) > _risk_rank(profile.max_provider_risk):
            return PolicyDecision.DENY, ["provider_risk_exceeds_profile"]
        for endpoint in manifest.endpoints:
            host = (urlsplit(endpoint.url).hostname or "").lower().rstrip(".")
            if any(_domain_match(host, rule) for rule in profile.denied_domains):
                return PolicyDecision.DENY, ["provider_domain_denied"]
            if profile.allowed_domains and not any(_domain_match(host, rule) for rule in profile.allowed_domains):
                return PolicyDecision.DENY, ["provider_domain_not_allowlisted"]
            if endpoint.allow_local_http and not profile.allow_local_loopback:
                return PolicyDecision.DENY, ["local_endpoint_denied"]
        return (PolicyDecision.REVIEW, reasons) if reasons else (PolicyDecision.ALLOW, reasons)

    def evaluate_provider(self, manifest: ProviderManifest, *, profile_id: str | None = None) -> PolicyEvaluation:
        if not isinstance(manifest, ProviderManifest):
            raise PolicyProfileError("ProviderManifest is required")
        profile = self.get_profile(profile_id or self.active_profile_id)
        if profile is None:
            raise PolicyProfileError("profile does not exist")
        decision, reasons = self._provider_decision(profile, manifest)
        return PolicyEvaluation(decision, profile.profile_id, manifest.provider_id, "",
            tuple(reasons), profile.require_central_approval, None, _digest(profile.to_dict()))

    def evaluate_action(self, request, manifest: ProviderManifest, *, profile_id: str | None = None) -> PolicyEvaluation:
        from modules.integration.connection_access import ConnectionActionRequest
        if not isinstance(request, ConnectionActionRequest) or not isinstance(manifest, ProviderManifest):
            raise PolicyProfileError("ConnectionActionRequest and ProviderManifest are required")
        if request.provider != manifest.provider_id:
            raise PolicyProfileError("action provider does not match manifest")
        profile = self.get_profile(profile_id or self.active_profile_id)
        if profile is None:
            raise PolicyProfileError("profile does not exist")
        decision, reasons = self._provider_decision(profile, manifest)
        codes = list(reasons)
        if request.action in profile.denied_actions:
            decision = PolicyDecision.DENY
            codes.append("action_denied_by_profile")
        elif profile.allowed_actions and request.action not in profile.allowed_actions:
            decision = PolicyDecision.DENY
            codes.append("action_not_in_allowlist")
        if request.minimum_access is ScopeAccess.WRITE and not profile.allow_write_actions:
            decision = PolicyDecision.DENY
            codes.append("write_action_disabled")
        if request.minimum_access is ScopeAccess.ADMIN and not profile.allow_admin_scopes:
            decision = PolicyDecision.DENY
            codes.append("admin_action_disabled")
        action = manifest.action(request.action)
        if action and _risk_rank(action.risk) > _risk_rank(profile.max_action_risk):
            decision = PolicyDecision.DENY
            codes.append("action_risk_exceeds_profile")
        approval = profile.require_central_approval
        if (request.minimum_access is ScopeAccess.WRITE and profile.require_approval_for_write):
            codes.append("write_action_requires_central_approval")
            approval = True
            if decision is PolicyDecision.ALLOW:
                decision = PolicyDecision.REVIEW
        if (request.destructive or (action and action.destructive)) and profile.require_approval_for_destructive:
            codes.append("destructive_action_requires_central_approval")
            approval = True
            if decision is PolicyDecision.ALLOW:
                decision = PolicyDecision.REVIEW
        return PolicyEvaluation(decision, profile.profile_id, manifest.provider_id, request.action,
            tuple(dict.fromkeys(codes)), approval, None, _digest(profile.to_dict()))

    def evaluate_oauth_scopes(self, provider: str, scopes: object, *, provider_is_trusted: bool,
                              profile_id: str | None = None) -> PolicyEvaluation:
        profile = self.get_profile(profile_id or self.active_profile_id)
        if profile is None:
            raise PolicyProfileError("profile does not exist")
        if profile.privacy_mode:
            return PolicyEvaluation(PolicyDecision.DENY, profile.profile_id, provider, "oauth.consent",
                ("privacy_mode_enabled",), True, None, _digest(profile.to_dict()))
        if provider in profile.denied_providers or (profile.allowed_providers and provider not in profile.allowed_providers):
            return PolicyEvaluation(PolicyDecision.DENY, profile.profile_id, provider, "oauth.consent",
                ("provider_not_allowed",), True, None, _digest(profile.to_dict()))
        assessment = self.scope_policy.assess(
            provider, scopes,
            allow_write=profile.allow_write_actions,
            allow_admin=False,
            privacy_mode=profile.privacy_mode,
            provider_is_trusted=provider_is_trusted,
        )
        decision = {
            ScopeDecision.ALLOW: PolicyDecision.ALLOW,
            ScopeDecision.REVIEW: PolicyDecision.REVIEW if profile.allow_unknown_scopes else PolicyDecision.DENY,
            ScopeDecision.DENY: PolicyDecision.DENY,
        }[assessment.decision]
        reasons = []
        if assessment.decision is ScopeDecision.REVIEW:
            reasons.append("oauth_scope_requires_review" if profile.allow_unknown_scopes else "unknown_scope_denied")
        if assessment.decision is ScopeDecision.DENY:
            reasons.append("oauth_scope_denied")
        if not provider_is_trusted and not profile.allow_unreviewed_providers:
            decision = PolicyDecision.DENY
            reasons.append("provider_not_reviewed")
        if any(
            (item.access.value if isinstance(item.access, ScopeAccess) else str(item.access)) == ScopeAccess.ADMIN.value
            for item in assessment.findings
        ):
            decision = PolicyDecision.DENY
            reasons.append("admin_scope_denied")
        if any(
            (item.access.value if isinstance(item.access, ScopeAccess) else str(item.access)) == ScopeAccess.WRITE.value
            for item in assessment.findings
        ) and not profile.allow_write_actions:
            decision = PolicyDecision.DENY
            reasons.append("write_scope_denied")
        return PolicyEvaluation(decision, profile.profile_id, provider, "oauth.consent",
            tuple(dict.fromkeys(reasons)), profile.require_central_approval or decision is PolicyDecision.REVIEW,
            assessment, _digest(profile.to_dict()))

    def _make_plan(self, kind: ProfileMutationKind, profile_id: str, candidate: ConnectionPolicyProfile | None) -> ProfileMutationPlan:
        now = self._now()
        expires = now + timedelta(seconds=self.plan_ttl_seconds)
        plan_id = uuid.uuid4().hex
        base = _digest(self._catalog())
        candidate_digest = _digest(candidate.to_dict()) if candidate else ""
        payload = {
            "plan_id": plan_id, "kind": kind.value, "profile_id": profile_id,
            "base_catalog_digest": base, "candidate_digest": candidate_digest,
            "created_at": now.isoformat(timespec="seconds"),
            "expires_at": expires.isoformat(timespec="seconds"),
        }
        plan = ProfileMutationPlan(
            plan_id, kind, profile_id, base, candidate, candidate_digest,
            payload["created_at"], payload["expires_at"], _digest(payload),
        )
        self._plans[plan_id] = plan
        return plan

    def prepare_activate(self, profile_id: str) -> ProfileMutationPlan:
        profile = self.get_profile(profile_id)
        if profile is None:
            raise PolicyProfileError("profile does not exist")
        with self._lock:
            return self._make_plan(ProfileMutationKind.ACTIVATE, profile_id, profile)

    def prepare_create(self, profile: ConnectionPolicyProfile) -> ProfileMutationPlan:
        if not isinstance(profile, ConnectionPolicyProfile) or profile.kind is not PolicyProfileKind.CUSTOM:
            raise PolicyProfileError("custom ConnectionPolicyProfile is required")
        if profile.profile_id in self._profiles or len(self._profiles) >= MAX_PROFILE_COUNT:
            raise PolicyProfileError("profile ID exists or catalogue capacity reached")
        issues = self.validate_profile(profile)
        if issues:
            raise PolicyProfileError("; ".join(issues))
        with self._lock:
            return self._make_plan(ProfileMutationKind.CREATE, profile.profile_id, profile)

    def prepare_update(self, profile: ConnectionPolicyProfile) -> ProfileMutationPlan:
        if not isinstance(profile, ConnectionPolicyProfile):
            raise PolicyProfileError("ConnectionPolicyProfile is required")
        current = self.get_profile(profile.profile_id)
        if current is None or current.kind is not PolicyProfileKind.CUSTOM:
            raise PolicyProfileError("built-in or missing profiles cannot be modified")
        candidate = replace(profile, version=current.version + 1)
        issues = self.validate_profile(candidate)
        if issues:
            raise PolicyProfileError("; ".join(issues))
        with self._lock:
            return self._make_plan(ProfileMutationKind.UPDATE, candidate.profile_id, candidate)

    def prepare_delete(self, profile_id: str) -> ProfileMutationPlan:
        profile = self.get_profile(profile_id)
        if profile is None or profile.kind is not PolicyProfileKind.CUSTOM:
            raise PolicyProfileError("built-in or missing profiles cannot be deleted")
        if self.active_profile_id == profile_id:
            raise PolicyProfileError("active profile must be changed before deletion")
        with self._lock:
            return self._make_plan(ProfileMutationKind.DELETE, profile_id, None)

    def _validate_plan(self, plan: ProfileMutationPlan, confirm_digest: str) -> None:
        if not isinstance(plan, ProfileMutationPlan) or type(confirm_digest) is not str or confirm_digest != plan.plan_digest:
            raise PolicyProfileError("explicit profile plan digest confirmation is required")
        if self._plans.get(plan.plan_id) != plan:
            raise PolicyProfileError("profile plan is missing or modified")
        try:
            created = datetime.fromisoformat(plan.created_at)
            expires = datetime.fromisoformat(plan.expires_at)
        except ValueError:
            raise PolicyProfileError("profile plan timestamp is invalid") from None
        now = self._now()
        if created.tzinfo is None or expires.tzinfo is None or now < created - timedelta(seconds=5) or now > expires:
            raise PolicyProfileError("profile mutation plan expired")
        if _digest(self._catalog()) != plan.base_catalog_digest:
            raise PolicyProfileError("policy profile catalog changed after plan creation")
        if plan.candidate is not None and _digest(plan.candidate.to_dict()) != plan.candidate_digest:
            raise PolicyProfileError("profile candidate digest mismatch")

    def apply(self, plan: ProfileMutationPlan, *, confirm_digest: str) -> ProfileMutationResult:
        with self._lock:
            self._validate_plan(plan, confirm_digest)
            if plan.kind is ProfileMutationKind.ACTIVATE:
                self._active_profile_id = plan.profile_id
            elif plan.kind in (ProfileMutationKind.CREATE, ProfileMutationKind.UPDATE):
                self._profiles[plan.profile_id] = plan.candidate
            elif plan.kind is ProfileMutationKind.DELETE:
                if self._active_profile_id == plan.profile_id:
                    raise PolicyProfileError("active profile cannot be deleted")
                self._profiles.pop(plan.profile_id, None)
            else:
                raise PolicyProfileError("unsupported profile mutation")
            self._plans.pop(plan.plan_id, None)
            result = ProfileMutationResult(
                plan.plan_id, plan.kind, plan.profile_id, self._active_profile_id,
                _digest(self._catalog()), True,
            )
        self._audit_safely("integration_policy_profile_changed", {
            "action": plan.kind.value, "status": "applied",
            "reason_code": "confirmed_profile_plan",
        })
        return result

    def cancel(self, plan_id: str) -> bool:
        with self._lock:
            return self._plans.pop(str(plan_id), None) is not None

    def _audit_safely(self, event: str, payload: dict) -> None:
        if self._audit:
            try:
                self._audit(event, payload)
            except Exception:
                pass

    def pending_plans(self) -> tuple[ProfileMutationPlan, ...]:
        now = self._now()
        with self._lock:
            for key, plan in list(self._plans.items()):
                if now > datetime.fromisoformat(plan.expires_at):
                    self._plans.pop(key, None)
            return tuple(sorted(self._plans.values(), key=lambda x: (x.created_at, x.plan_id)))

    def export_document(self) -> dict:
        with self._lock:
            payload = {
                "schema_version": 1,
                "active_profile_id": self._active_profile_id,
                "profiles": [item.to_dict() for item in sorted(self._profiles.values(), key=lambda x: x.profile_id)],
            }
        return {**payload, "digest": _digest(payload)}

    def import_document(self, document: object) -> None:
        if type(document) is not dict or set(document) != {"schema_version", "active_profile_id", "profiles", "digest"}:
            raise PolicyProfileError("profile catalogue document shape is invalid")
        if document["schema_version"] != 1 or type(document["profiles"]) is not list or len(document["profiles"]) > MAX_PROFILE_COUNT:
            raise PolicyProfileError("profile catalogue schema or size is invalid")
        profiles = tuple(ConnectionPolicyProfile.from_dict(row) for row in document["profiles"])
        if len({item.profile_id for item in profiles}) != len(profiles):
            raise PolicyProfileError("duplicate profile IDs")
        expected_builtins = {item.profile_id: item.to_dict() for item in builtin_policy_profiles()}
        for profile in profiles:
            if profile.profile_id in expected_builtins and profile.to_dict() != expected_builtins[profile.profile_id]:
                raise PolicyProfileError("imported catalogue cannot modify built-in profiles")
            issues = self.validate_profile(profile)
            if issues:
                raise PolicyProfileError("imported profile failed validation: " + "; ".join(issues))
        active = document["active_profile_id"]
        if active not in {item.profile_id for item in profiles} or "balanced" not in {item.profile_id for item in profiles}:
            raise PolicyProfileError("active or fallback profile is missing")
        payload = {
            "schema_version": 1,
            "active_profile_id": active,
            "profiles": [item.to_dict() for item in profiles],
        }
        if document["digest"] != _digest(payload):
            raise PolicyProfileError("profile catalogue digest mismatch")
        with self._lock:
            self._profiles = {item.profile_id: item for item in profiles}
            self._active_profile_id = active
            self._plans.clear()


__all__ = [
    "ConnectionPolicyProfile", "ConnectionPolicyProfileManager", "PolicyDecision",
    "PolicyEvaluation", "PolicyProfileError", "PolicyProfileKind",
    "ProfileMutationKind", "ProfileMutationPlan", "ProfileMutationResult",
    "builtin_policy_profiles",
]
