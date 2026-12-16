# -*- coding: utf-8 -*-
"""Explicit lifecycle management for VEIO's curated and user-defined providers.

User-defined providers are never auto-promoted to reviewed trust. Installs,
updates, trust reviews, enable/disable operations and removals are prepared as
immutable, short-lived plans bound to the current registry digest. Applying a
plan requires its exact digest and explicit confirmation for destructive
connection revocation. This module never connects to a provider endpoint.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import threading
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from enum import Enum
import uuid
from typing import Callable
from urllib.parse import urlsplit

from modules.integration.connection_policy import (
    ConnectionScopePolicy,
    ScopeDecision,
)
from modules.integration.provider_registry import (
    ProviderEndpoint,
    ProviderManifest,
    ProviderRegistry,
    ProviderRegistryError,
    ProviderRisk,
    ProviderTrust,
)


MAX_PLAN_TTL_SECONDS = 900
MIN_PLAN_TTL_SECONDS = 30
MAX_FINDINGS = 100
MAX_PROVIDER_CONNECTIONS = 500
_RESERVED_PROVIDER_IDS = frozenset({
    "mcp", "google", "slack", "notion", "linear", "atlassian", "asana", "github",
})
_REVIEW_ACKNOWLEDGEMENT = "I reviewed provider endpoints and OAuth scopes"


class ProviderLifecycleError(RuntimeError):
    """Invalid provider lifecycle request or stale mutation plan."""


class ProviderMutationKind(str, Enum):
    INSTALL = "install"
    UPDATE = "update"
    REVIEW = "review"
    ENABLE = "enable"
    DISABLE = "disable"
    REMOVE = "remove"


class ProviderFindingSeverity(str, Enum):
    INFO = "info"
    REVIEW = "review"
    DENY = "deny"


@dataclass(frozen=True, slots=True)
class ProviderFinding:
    code: str
    severity: ProviderFindingSeverity
    field: str
    message: str

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "severity": self.severity.value,
            "field": self.field,
            "message": self.message,
        }


@dataclass(frozen=True, slots=True)
class ProviderValidationReport:
    provider_id: str
    valid: bool
    requires_review: bool
    endpoint_count: int
    action_count: int
    scope_count: int
    risk: str
    trust: str
    findings: tuple[ProviderFinding, ...]

    def to_dict(self) -> dict:
        return {
            "provider_id": self.provider_id,
            "valid": self.valid,
            "requires_review": self.requires_review,
            "endpoint_count": self.endpoint_count,
            "action_count": self.action_count,
            "scope_count": self.scope_count,
            "risk": self.risk,
            "trust": self.trust,
            "findings": [item.to_dict() for item in self.findings],
        }


@dataclass(frozen=True, slots=True)
class ProviderMutationPlan:
    plan_id: str
    kind: ProviderMutationKind
    provider_id: str
    base_registry_digest: str
    candidate_manifest: ProviderManifest | None
    candidate_digest: str
    created_at: str
    expires_at: str
    plan_digest: str
    findings: tuple[ProviderFinding, ...]
    active_connections: int
    requires_explicit_connection_revocation: bool

    def to_dict(self) -> dict:
        return {
            "plan_id": self.plan_id,
            "kind": self.kind.value,
            "provider_id": self.provider_id,
            "base_registry_digest": self.base_registry_digest,
            "candidate_manifest": (
                self.candidate_manifest.to_dict() if self.candidate_manifest else None
            ),
            "candidate_digest": self.candidate_digest,
            "created_at": self.created_at,
            "expires_at": self.expires_at,
            "plan_digest": self.plan_digest,
            "findings": [item.to_dict() for item in self.findings],
            "active_connections": self.active_connections,
            "requires_explicit_connection_revocation": self.requires_explicit_connection_revocation,
        }


@dataclass(frozen=True, slots=True)
class ProviderMutationResult:
    plan_id: str
    provider_id: str
    kind: ProviderMutationKind
    applied: bool
    registry_digest: str
    revoked_connections: int
    skipped_connections: int
    error_code: str

    def to_dict(self) -> dict:
        return {
            "plan_id": self.plan_id,
            "provider_id": self.provider_id,
            "kind": self.kind.value,
            "applied": self.applied,
            "registry_digest": self.registry_digest,
            "revoked_connections": self.revoked_connections,
            "skipped_connections": self.skipped_connections,
            "error_code": self.error_code,
        }


def _canonical(value: object) -> str:
    try:
        return json.dumps(
            value, ensure_ascii=True, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        )
    except (TypeError, ValueError, OverflowError, RecursionError):
        raise ProviderLifecycleError("provider mutation data is not valid JSON") from None


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _safe_provider_endpoint(endpoint: ProviderEndpoint) -> tuple[bool, str]:
    parsed = urlsplit(endpoint.url)
    host = (parsed.hostname or "").rstrip(".").lower()
    if not host or parsed.username or parsed.password or parsed.fragment:
        return False, "endpoint_authority_invalid"
    if parsed.scheme.lower() == "https":
        pass
    elif parsed.scheme.lower() == "http" and endpoint.allow_local_http:
        if host not in ("127.0.0.1", "localhost", "::1"):
            return False, "http_endpoint_must_be_loopback"
    else:
        return False, "endpoint_requires_https"
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None:
        if parsed.scheme.lower() == "https" and not address.is_global:
            return False, "endpoint_private_ip_denied"
        if parsed.scheme.lower() == "http" and not address.is_loopback:
            return False, "endpoint_non_loopback_http_denied"
    elif host in ("localhost", "localhost.localdomain") or host.endswith(
        (".local", ".internal", ".test", ".invalid")
    ):
        if not endpoint.allow_local_http or parsed.scheme.lower() != "http":
            return False, "endpoint_local_or_reserved_host_denied"
    return True, "endpoint_accepted"


class ProviderLifecycleManager:
    """Plan and apply registry mutations with strict trust and endpoint boundaries."""

    def __init__(
        self,
        registry: ProviderRegistry,
        *,
        connection_manager=None,
        scope_policy: ConnectionScopePolicy | None = None,
        clock: Callable[[], datetime] | None = None,
        plan_ttl_seconds: int = 600,
        audit: Callable[[str, dict], None] | None = None,
    ):
        if not isinstance(registry, ProviderRegistry):
            raise ProviderLifecycleError("ProviderRegistry is required")
        if plan_ttl_seconds < MIN_PLAN_TTL_SECONDS or plan_ttl_seconds > MAX_PLAN_TTL_SECONDS:
            raise ProviderLifecycleError("provider plan TTL is outside its supported range")
        if clock is not None and not callable(clock):
            raise ProviderLifecycleError("clock must be callable")
        if audit is not None and not callable(audit):
            raise ProviderLifecycleError("audit callback must be callable")
        self.registry = registry
        self.connection_manager = connection_manager
        self.scope_policy = scope_policy or ConnectionScopePolicy()
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self.plan_ttl_seconds = plan_ttl_seconds
        self._audit = audit
        self._lock = threading.RLock()
        self._plans: dict[str, ProviderMutationPlan] = {}

    def _now(self) -> datetime:
        value = self._clock()
        if not isinstance(value, datetime):
            raise ProviderLifecycleError("clock must return datetime")
        if value.tzinfo is None:
            raise ProviderLifecycleError("clock must return timezone-aware datetime")
        return value.astimezone(timezone.utc)

    def _audit_safely(self, event: str, payload: dict) -> None:
        if self._audit is None:
            return
        try:
            self._audit(event, payload)
        except Exception:
            pass

    def validate_manifest(
        self,
        manifest: ProviderManifest,
        *,
        allow_local_endpoint: bool = False,
    ) -> ProviderValidationReport:
        if not isinstance(manifest, ProviderManifest):
            raise ProviderLifecycleError("ProviderManifest is required")
        if type(allow_local_endpoint) is not bool:
            raise ProviderLifecycleError("allow_local_endpoint must be boolean")
        findings: list[ProviderFinding] = []
        review = False
        for endpoint in manifest.endpoints:
            accepted, reason = _safe_provider_endpoint(endpoint)
            if not accepted:
                findings.append(ProviderFinding(
                    "endpoint_rejected", ProviderFindingSeverity.DENY,
                    f"endpoints.{endpoint.key}", reason,
                ))
            elif endpoint.allow_local_http:
                if not allow_local_endpoint:
                    findings.append(ProviderFinding(
                        "local_endpoint_requires_confirmation",
                        ProviderFindingSeverity.DENY,
                        f"endpoints.{endpoint.key}",
                        "Local HTTP endpoints require a separate explicit local-network confirmation.",
                    ))
                else:
                    review = True
                    findings.append(ProviderFinding(
                        "local_endpoint_review",
                        ProviderFindingSeverity.REVIEW,
                        f"endpoints.{endpoint.key}",
                        "This provider uses a loopback endpoint and must remain user-defined.",
                    ))
        for field_name, value in (
            ("documentation_url", manifest.documentation_url),
            ("homepage_url", manifest.homepage_url),
        ):
            if value:
                parsed = urlsplit(value)
                if parsed.scheme.lower() != "https" or not parsed.hostname:
                    findings.append(ProviderFinding(
                        "metadata_url_requires_https",
                        ProviderFindingSeverity.DENY,
                        field_name,
                        "Provider documentation and homepage links must use HTTPS.",
                    ))
        if manifest.trust is not ProviderTrust.USER_DEFINED:
            findings.append(ProviderFinding(
                "install_trust_must_be_user_defined",
                ProviderFindingSeverity.DENY,
                "trust",
                "A user-installed manifest cannot assign itself reviewed trust.",
            ))
        if manifest.risk in (ProviderRisk.HIGH, ProviderRisk.UNKNOWN):
            review = True
            findings.append(ProviderFinding(
                "provider_risk_review",
                ProviderFindingSeverity.REVIEW,
                "risk",
                "Provider risk requires a separate human review before use.",
            ))
        elif manifest.risk is ProviderRisk.CRITICAL:
            findings.append(ProviderFinding(
                "critical_provider_risk",
                ProviderFindingSeverity.DENY,
                "risk",
                "Critical-risk provider manifests cannot be installed.",
            ))
        if len(manifest.endpoints) == 0:
            findings.append(ProviderFinding(
                "provider_endpoint_missing",
                ProviderFindingSeverity.DENY,
                "endpoints",
                "A user-defined connector must declare at least one endpoint.",
            ))
        try:
            scope_report = self.scope_policy.assess(
                manifest.provider_id,
                manifest.scopes,
                allow_write=False,
                allow_admin=False,
                provider_is_trusted=False,
            )
            if scope_report.decision is ScopeDecision.DENY:
                findings.append(ProviderFinding(
                    "provider_scope_denied",
                    ProviderFindingSeverity.DENY,
                    "scopes",
                    "The manifest requests administrative or disallowed OAuth scopes.",
                ))
            elif scope_report.decision is ScopeDecision.REVIEW:
                review = True
                findings.append(ProviderFinding(
                    "provider_scope_review",
                    ProviderFindingSeverity.REVIEW,
                    "scopes",
                    "Some OAuth scopes are unknown or require explicit consent review.",
                ))
        except Exception:
            findings.append(ProviderFinding(
                "provider_scope_invalid",
                ProviderFindingSeverity.DENY,
                "scopes",
                "The OAuth scope catalogue could not validate this manifest.",
            ))
        for action in manifest.actions:
            if action.risk in (ProviderRisk.CRITICAL, ProviderRisk.UNKNOWN):
                findings.append(ProviderFinding(
                    "provider_action_risk_denied",
                    ProviderFindingSeverity.DENY,
                    f"actions.{action.name}",
                    "Critical or unknown-risk actions cannot be installed.",
                ))
            elif action.destructive or action.risk is ProviderRisk.HIGH:
                review = True
                findings.append(ProviderFinding(
                    "provider_action_review",
                    ProviderFindingSeverity.REVIEW,
                    f"actions.{action.name}",
                    "Destructive or high-risk actions require explicit action-level review.",
                ))
            if action.destructive and not action.required_scopes:
                findings.append(ProviderFinding(
                    "destructive_action_without_scope",
                    ProviderFindingSeverity.DENY,
                    f"actions.{action.name}",
                    "Destructive actions must declare required OAuth scopes.",
                ))
        findings = findings[:MAX_FINDINGS]
        valid = not any(item.severity is ProviderFindingSeverity.DENY for item in findings)
        return ProviderValidationReport(
            provider_id=manifest.provider_id,
            valid=valid,
            requires_review=review or any(
                item.severity is ProviderFindingSeverity.REVIEW for item in findings
            ),
            endpoint_count=len(manifest.endpoints),
            action_count=len(manifest.actions),
            scope_count=len(manifest.scopes),
            risk=manifest.risk.value,
            trust=manifest.trust.value,
            findings=tuple(findings),
        )

    def _make_plan(
        self,
        kind: ProviderMutationKind,
        provider_id: str,
        candidate: ProviderManifest | None,
        findings: tuple[ProviderFinding, ...] = (),
        active_connections: int = 0,
    ) -> ProviderMutationPlan:
        now = self._now()
        expires = now + timedelta(seconds=self.plan_ttl_seconds)
        base_digest = self.registry.snapshot().digest
        candidate_payload = candidate.to_dict() if candidate else None
        candidate_digest = _digest(candidate_payload) if candidate_payload is not None else ""
        plan_id = uuid.uuid4().hex
        payload = {
            "plan_id": plan_id,
            "kind": kind.value,
            "provider_id": provider_id,
            "base_registry_digest": base_digest,
            "candidate_digest": candidate_digest,
            "created_at": now.isoformat(timespec="seconds"),
            "expires_at": expires.isoformat(timespec="seconds"),
            "findings": [item.to_dict() for item in findings],
            "active_connections": active_connections,
        }
        plan = ProviderMutationPlan(
            plan_id=plan_id,
            kind=kind,
            provider_id=provider_id,
            base_registry_digest=base_digest,
            candidate_manifest=candidate,
            candidate_digest=candidate_digest,
            created_at=payload["created_at"],
            expires_at=payload["expires_at"],
            plan_digest=_digest(payload),
            findings=findings,
            active_connections=active_connections,
            requires_explicit_connection_revocation=(
                kind is ProviderMutationKind.REMOVE and active_connections > 0
            ),
        )
        self._plans[plan_id] = plan
        return plan

    def prepare_install(
        self,
        manifest: ProviderManifest,
        *,
        allow_local_endpoint: bool = False,
    ) -> ProviderMutationPlan:
        if not isinstance(manifest, ProviderManifest):
            raise ProviderLifecycleError("ProviderManifest is required")
        if manifest.provider_id in _RESERVED_PROVIDER_IDS:
            raise ProviderLifecycleError("built-in provider identifiers are reserved")
        if self.registry.resolve(manifest.provider_id) is not None:
            raise ProviderLifecycleError("provider identifier is already registered")
        # User-defined manifests may not assign themselves trusted status.
        candidate = replace(manifest, trust=ProviderTrust.USER_DEFINED, enabled=False)
        report = self.validate_manifest(candidate, allow_local_endpoint=allow_local_endpoint)
        if not report.valid:
            raise ProviderLifecycleError("provider manifest failed endpoint, scope or risk validation")
        if report.requires_review:
            pass
        with self._lock:
            plan = self._make_plan(
                ProviderMutationKind.INSTALL,
                candidate.provider_id,
                candidate,
                report.findings,
            )
        return plan

    def prepare_update(
        self,
        manifest: ProviderManifest,
        *,
        allow_local_endpoint: bool = False,
    ) -> ProviderMutationPlan:
        if not isinstance(manifest, ProviderManifest):
            raise ProviderLifecycleError("ProviderManifest is required")
        current = self.registry.resolve(manifest.provider_id)
        if current is None:
            raise ProviderLifecycleError("provider is not registered")
        if current.provider_id in _RESERVED_PROVIDER_IDS or current.trust not in (
            ProviderTrust.USER_DEFINED, ProviderTrust.REVIEWED
        ):
            raise ProviderLifecycleError("curated or restricted providers cannot be replaced by user manifests")
        candidate = replace(
            manifest,
            trust=ProviderTrust.USER_DEFINED,
            enabled=current.enabled,
            version=current.version + 1,
        )
        report = self.validate_manifest(candidate, allow_local_endpoint=allow_local_endpoint)
        if not report.valid:
            raise ProviderLifecycleError("provider update failed endpoint, scope or risk validation")
        with self._lock:
            return self._make_plan(
                ProviderMutationKind.UPDATE,
                candidate.provider_id,
                candidate,
                report.findings,
            )

    def prepare_review(
        self,
        provider_id: str,
        *,
        reviewer_acknowledgement: str,
    ) -> ProviderMutationPlan:
        current = self.registry.resolve(provider_id)
        if current is None:
            raise ProviderLifecycleError("provider is not registered")
        if current.trust is not ProviderTrust.USER_DEFINED:
            raise ProviderLifecycleError("only user-defined providers can enter manual review")
        if reviewer_acknowledgement != _REVIEW_ACKNOWLEDGEMENT:
            raise ProviderLifecycleError("review acknowledgement does not match")
        candidate = replace(current, trust=ProviderTrust.REVIEWED, version=current.version + 1)
        report = self.validate_manifest(replace(candidate, trust=ProviderTrust.USER_DEFINED))
        if not report.valid:
            raise ProviderLifecycleError("provider cannot be reviewed until validation issues are fixed")
        if report.requires_review:
            # The review operation itself is the explicit acknowledgement for
            # findings marked REVIEW; DENY findings remain non-overridable.
            pass
        with self._lock:
            return self._make_plan(
                ProviderMutationKind.REVIEW,
                current.provider_id,
                candidate,
                report.findings,
            )

    def prepare_enable(self, provider_id: str, *, enabled: bool) -> ProviderMutationPlan:
        if type(enabled) is not bool:
            raise ProviderLifecycleError("enabled must be boolean")
        current = self.registry.resolve(provider_id)
        if current is None:
            raise ProviderLifecycleError("provider is not registered")
        if current.trust is ProviderTrust.USER_DEFINED and enabled:
            # An unreviewed provider can be enabled only after its user
            # explicitly accepts every current finding at review time.
            raise ProviderLifecycleError("user-defined provider must complete review before enable")
        candidate = replace(current, enabled=enabled, version=current.version + 1)
        kind = ProviderMutationKind.ENABLE if enabled else ProviderMutationKind.DISABLE
        with self._lock:
            return self._make_plan(kind, current.provider_id, candidate)

    def _active_connection_rows(self, provider_id: str) -> list[dict]:
        if self.connection_manager is None:
            return []
        try:
            rows = self.connection_manager.list(provider_id)
        except Exception as exc:
            raise ProviderLifecycleError(
                f"connection metadata could not be read ({type(exc).__name__})"
            ) from None
        active = [row for row in rows if row.get("status") == "connected"]
        if len(active) > MAX_PROVIDER_CONNECTIONS:
            raise ProviderLifecycleError("provider connection count exceeds its supported limit")
        return active

    def prepare_remove(self, provider_id: str) -> ProviderMutationPlan:
        current = self.registry.resolve(provider_id)
        if current is None:
            raise ProviderLifecycleError("provider is not registered")
        if current.provider_id in _RESERVED_PROVIDER_IDS or current.trust not in (
            ProviderTrust.USER_DEFINED, ProviderTrust.REVIEWED
        ):
            raise ProviderLifecycleError("curated or restricted providers cannot be removed by this flow")
        active = self._active_connection_rows(current.provider_id)
        with self._lock:
            return self._make_plan(
                ProviderMutationKind.REMOVE,
                current.provider_id,
                None,
                active_connections=len(active),
            )

    def _validate_plan(self, plan: ProviderMutationPlan, confirm_digest: str) -> None:
        if not isinstance(plan, ProviderMutationPlan):
            raise ProviderLifecycleError("provider mutation plan is invalid")
        if type(confirm_digest) is not str or confirm_digest != plan.plan_digest:
            raise ProviderLifecycleError("explicit provider plan digest confirmation is required")
        if self._plans.get(plan.plan_id) != plan:
            raise ProviderLifecycleError("provider plan is not registered or was changed")
        try:
            created = datetime.fromisoformat(plan.created_at)
            expires = datetime.fromisoformat(plan.expires_at)
        except ValueError:
            raise ProviderLifecycleError("provider plan timestamp is invalid") from None
        now = self._now()
        if created.tzinfo is None or expires.tzinfo is None:
            raise ProviderLifecycleError("provider plan timestamps require timezone")
        if now < created - timedelta(seconds=5) or now > expires:
            raise ProviderLifecycleError("provider mutation plan expired")
        if self.registry.snapshot().digest != plan.base_registry_digest:
            raise ProviderLifecycleError("provider registry changed after the plan was prepared")
        if plan.candidate_manifest is not None:
            if _digest(plan.candidate_manifest.to_dict()) != plan.candidate_digest:
                raise ProviderLifecycleError("provider manifest changed after the plan was prepared")
        payload = {
            "plan_id": plan.plan_id,
            "kind": plan.kind.value,
            "provider_id": plan.provider_id,
            "base_registry_digest": plan.base_registry_digest,
            "candidate_digest": plan.candidate_digest,
            "created_at": plan.created_at,
            "expires_at": plan.expires_at,
            "findings": [item.to_dict() for item in plan.findings],
            "active_connections": plan.active_connections,
        }
        if _digest(payload) != plan.plan_digest:
            raise ProviderLifecycleError("provider mutation plan digest does not match")

    def apply(
        self,
        plan: ProviderMutationPlan,
        *,
        confirm_digest: str,
        revoke_connections: bool = False,
    ) -> ProviderMutationResult:
        if type(revoke_connections) is not bool:
            raise ProviderLifecycleError("revoke_connections must be boolean")
        with self._lock:
            self._validate_plan(plan, confirm_digest)
            revoked = 0
            skipped = 0
            if plan.kind is ProviderMutationKind.INSTALL:
                self.registry.register(plan.candidate_manifest)
            elif plan.kind in (
                ProviderMutationKind.UPDATE,
                ProviderMutationKind.REVIEW,
                ProviderMutationKind.ENABLE,
                ProviderMutationKind.DISABLE,
            ):
                self.registry.register(plan.candidate_manifest, replace=True)
            elif plan.kind is ProviderMutationKind.REMOVE:
                active = self._active_connection_rows(plan.provider_id)
                if active and not revoke_connections:
                    raise ProviderLifecycleError(
                        "active connections require explicit confirmation before provider removal"
                    )
                for row in active:
                    try:
                        changed = self.connection_manager.revoke(
                            plan.provider_id,
                            row["account"],
                            reason="Provider removed by user-approved lifecycle plan",
                        )
                        if changed:
                            revoked += 1
                        else:
                            skipped += 1
                    except Exception:
                        skipped += 1
                if skipped:
                    raise ProviderLifecycleError(
                        "one or more provider connections could not be revoked; provider was not removed"
                    )
                self.registry.remove(plan.provider_id)
            else:
                raise ProviderLifecycleError("unsupported provider mutation operation")
            self._plans.pop(plan.plan_id, None)
            digest = self.registry.snapshot().digest
            self._audit_safely("provider_lifecycle_applied", {
                "provider": plan.provider_id,
                "action": plan.kind.value,
                "decision": "applied",
                "reason_code": "confirmed_plan",
            })
            return ProviderMutationResult(
                plan_id=plan.plan_id,
                provider_id=plan.provider_id,
                kind=plan.kind,
                applied=True,
                registry_digest=digest,
                revoked_connections=revoked,
                skipped_connections=skipped,
                error_code="",
            )

    def cancel(self, plan_id: str) -> bool:
        with self._lock:
            return self._plans.pop(str(plan_id), None) is not None

    def pending_plans(self) -> tuple[ProviderMutationPlan, ...]:
        now = self._now()
        with self._lock:
            expired = [
                plan_id for plan_id, plan in self._plans.items()
                if now > datetime.fromisoformat(plan.expires_at)
            ]
            for plan_id in expired:
                self._plans.pop(plan_id, None)
            return tuple(sorted(
                self._plans.values(),
                key=lambda item: (item.created_at, item.plan_id),
            ))


__all__ = [
    "ProviderFinding",
    "ProviderFindingSeverity",
    "ProviderLifecycleError",
    "ProviderLifecycleManager",
    "ProviderMutationKind",
    "ProviderMutationPlan",
    "ProviderMutationResult",
    "ProviderValidationReport",
]
