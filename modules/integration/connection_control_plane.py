# -*- coding: utf-8 -*-
"""VEIO connection control plane.

Composes existing integration policy services behind one explicit decision
boundary. It never dispatches remote calls, opens browsers, refreshes OAuth
tokens, or bypasses the central execution gate.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Iterable, Mapping

from modules.integration.connection_access import (
    AccessDecision, ConnectionAccessDecision, ConnectionActionRequest,
    ConnectionScopeGuard,
)
from modules.integration.connection_health import (
    ConnectionHealthMonitor, HealthPolicy, HealthSnapshot,
)
from modules.integration.connection_policy import (
    ConnectionScopePolicy, ScopeAssessment, ScopePolicyError,
)
from modules.integration.connection_reconciler import (
    ConnectionReconciler, OAuthObservation, ReconciliationPlan,
    ReconciliationResult,
)
from modules.integration.oauth_diagnostics import (
    OAuthDiagnostic, OAuthFailure, OAuthFailureClassifier,
    OAuthReconnectPolicy, OAuthSessionDoctor,
)
from modules.integration.connection_usage import (
    ConnectionUsageLedger, UsageDecision, UsageLease, UsagePolicy,
)
from modules.integration.persistent_connection_usage import (
    PersistentConnectionUsageLedger,
)
from modules.integration.connection_backup import (
    BackupImportPlan, BackupImportResult, ConnectionBackupManager,
)
from modules.integration.provider_registry import ProviderRegistry, ProviderRegistryError, ProviderTrust
from modules.integration.provider_catalog import build_builtin_provider_registry
from modules.integration.connection_activity import ConnectionActivityLedger
from modules.integration.provider_lifecycle import (
    ProviderLifecycleManager,
    ProviderMutationPlan,
    ProviderMutationResult,
)
from modules.integration.provider_registry_store import ProviderRegistryStore
from modules.integration.integration_policy_profile_store import ConnectionPolicyProfileStore
from modules.integration.connection_diagnostics import (
    ConnectionDiagnostics,
    DiagnosticDelta,
    DiagnosticsReport,
)
from modules.integration.oauth_flow_guard import (
    OAuthAuthorizationAttempt,
    OAuthCallbackResult,
    OAuthFlowGuard,
)
from modules.integration.integration_policy_profiles import (
    ConnectionPolicyProfile,
    ConnectionPolicyProfileManager,
    PolicyEvaluation,
    ProfileMutationPlan,
    ProfileMutationResult,
)


class ControlPlaneError(RuntimeError):
    """Safe top-level integration control-plane error."""


@dataclass(frozen=True, slots=True)
class ActionReservation:
    """Preflight and usage-budget result before a caller dispatches an action."""

    allowed: bool
    decision: AccessDecision
    reason_code: str
    reason: str
    access: ConnectionAccessDecision
    usage: UsageDecision | None
    lease: UsageLease | None
    central_approval_required: bool

    def to_dict(self) -> dict:
        return {
            "allowed": self.allowed,
            "decision": self.decision.value,
            "reason_code": self.reason_code,
            "reason": self.reason,
            "access": self.access.to_dict(),
            "usage": self.usage.to_dict() if self.usage is not None else None,
            "lease_id": self.lease.lease_id if self.lease is not None else "",
            "central_approval_required": self.central_approval_required,
        }


@dataclass(frozen=True, slots=True)
class ControlPlaneSnapshot:
    """Non-secret snapshot of active service health and provider catalog size."""

    connection_store_available: bool
    provider_count: int
    active_health_records: int
    pending_usage_reservations: int
    usage_bucket_count: int
    activity_ledger_available: bool = False
    activity_chain_valid: bool = False
    activity_event_count: int = 0

    def to_dict(self) -> dict:
        return {
            "connection_store_available": self.connection_store_available,
            "provider_count": self.provider_count,
            "active_health_records": self.active_health_records,
            "pending_usage_reservations": self.pending_usage_reservations,
            "usage_bucket_count": self.usage_bucket_count,
            "activity_ledger_available": self.activity_ledger_available,
            "activity_chain_valid": self.activity_chain_valid,
            "activity_event_count": self.activity_event_count,
        }


class ConnectionControlPlane:
    """Coordinates connection scope, usage, health, OAuth and provider policy."""

    def __init__(
        self,
        connection_manager,
        *,
        provider_registry: ProviderRegistry | None = None,
        provider_registry_store: ProviderRegistryStore | None = None,
        require_provider_persistence: bool = False,
        policy_profile_store: ConnectionPolicyProfileStore | None = None,
        require_policy_profile_persistence: bool = False,
        scope_policy: ConnectionScopePolicy | None = None,
        usage_policy: UsagePolicy | None = None,
        usage_store_path: str | None = None,
        health_policy: HealthPolicy | None = None,
        privacy_mode: Callable[[], bool] | None = None,
        trusted_provider: Callable[[str], bool] | None = None,
        audit: Callable[[str, dict], None] | None = None,
        activity_ledger: ConnectionActivityLedger | None = None,
        oauth_metadata_source: Callable[[], Iterable[Mapping[str, object]]] | None = None,
        monotonic: Callable[[], float] | None = None,
        wall_clock: Callable[[], datetime] | None = None,
    ):
        if connection_manager is None:
            raise ControlPlaneError("ConnectionManager is required")
        for name, callback in (
            ("privacy_mode", privacy_mode),
            ("trusted_provider", trusted_provider),
            ("audit", audit),
        ):
            if callback is not None and not callable(callback):
                raise ControlPlaneError(f"{name} must be callable")
        if provider_registry is not None and not isinstance(provider_registry, ProviderRegistry):
            raise ControlPlaneError("provider_registry must be a ProviderRegistry")
        if activity_ledger is not None and not isinstance(activity_ledger, ConnectionActivityLedger):
            raise ControlPlaneError("activity_ledger must be a ConnectionActivityLedger")
        if provider_registry_store is not None and not isinstance(provider_registry_store, ProviderRegistryStore):
            raise ControlPlaneError("provider_registry_store must be a ProviderRegistryStore")
        if type(require_provider_persistence) is not bool:
            raise ControlPlaneError("require_provider_persistence must be boolean")
        if policy_profile_store is not None and not isinstance(policy_profile_store, ConnectionPolicyProfileStore):
            raise ControlPlaneError("policy_profile_store must be a ConnectionPolicyProfileStore")
        if type(require_policy_profile_persistence) is not bool:
            raise ControlPlaneError("require_policy_profile_persistence must be boolean")
        if require_policy_profile_persistence and policy_profile_store is None:
            raise ControlPlaneError("policy_profile_store is required when persistence is mandatory")
        self.provider_registry_store = provider_registry_store
        self.require_provider_persistence = require_provider_persistence
        self.policy_profile_store = policy_profile_store
        self.require_policy_profile_persistence = require_policy_profile_persistence
        self._policy_profile_store_digest: str | None = None
        self.connection_manager = connection_manager
        self.provider_registry = (
            provider_registry if provider_registry is not None
            else build_builtin_provider_registry()
        )
        self.scope_policy = scope_policy or ConnectionScopePolicy()
        self.policy_profiles = ConnectionPolicyProfileManager(
            scope_policy=self.scope_policy,
            clock=wall_clock,
            audit=audit,
        )
        if self.policy_profile_store is not None:
            try:
                self._policy_profile_store_digest = self.policy_profile_store.load_or_create(
                    self.policy_profiles
                )
            except Exception as exc:
                raise ControlPlaneError(
                    f"Policy profile persistence could not be initialized ({type(exc).__name__})."
                ) from None
        self.provider_lifecycle = ProviderLifecycleManager(
            self.provider_registry,
            connection_manager=connection_manager,
            scope_policy=self.scope_policy,
            clock=wall_clock,
            audit=audit,
        )
        clock_options = {}
        if monotonic is not None:
            clock_options["monotonic"] = monotonic
        if wall_clock is not None:
            clock_options["wall_clock"] = wall_clock
        self.usage = (
            PersistentConnectionUsageLedger(
                usage_store_path,
                usage_policy or UsagePolicy(),
                **({"wall_clock": wall_clock} if wall_clock is not None else {}),
            )
            if usage_store_path is not None
            else ConnectionUsageLedger(
                usage_policy or UsagePolicy(),
                **clock_options,
            )
        )
        self.health = ConnectionHealthMonitor(
            connection_manager,
            policy=health_policy,
            audit=audit,
            **clock_options,
        )
        self.reconciler = ConnectionReconciler(
            connection_manager,
            **({"clock": wall_clock} if wall_clock is not None else {}),
        )
        self.backups = ConnectionBackupManager(
            connection_manager,
            **({"clock": wall_clock} if wall_clock is not None else {}),
        )
        self.oauth_doctor = OAuthSessionDoctor(clock=wall_clock)
        self.oauth_flow_guard = OAuthFlowGuard(
            clock=wall_clock,
            audit=audit,
        )
        self.oauth_failures = OAuthFailureClassifier()
        self.oauth_retries = OAuthReconnectPolicy()
        self._privacy_mode = privacy_mode or (lambda: False)
        self._trusted_provider_callback = trusted_provider
        self._audit = audit
        self.activity_ledger = activity_ledger
        if oauth_metadata_source is not None and not callable(oauth_metadata_source):
            raise ControlPlaneError("oauth_metadata_source must be callable")
        self.diagnostics = ConnectionDiagnostics(
            self,
            oauth_metadata_source=oauth_metadata_source,
            clock=wall_clock,
        )
        self._lock = threading.RLock()
        self._reservation_ids: set[str] = set()
        self.scope_guard = ConnectionScopeGuard(
            connection_manager,
            policy=self.scope_policy,
            privacy_mode=self._safe_privacy_mode,
            audit=audit,
            trusted_provider=self._is_trusted,
        )

    def _safe_privacy_mode(self) -> bool:
        try:
            value = self._privacy_mode()
            return value if type(value) is bool else True
        except Exception:
            return True

    def _is_trusted(self, provider: str) -> bool:
        if self._trusted_provider_callback is not None:
            try:
                value = self._trusted_provider_callback(provider)
                return value if type(value) is bool else False
            except Exception:
                return False
        try:
            manifest = self.provider_registry.resolve(provider)
        except ProviderRegistryError:
            return False
        return bool(
            manifest and manifest.enabled
            and manifest.trust is ProviderTrust.REVIEWED
        )

    def _audit_safely(self, action: str, payload: dict) -> None:
        if self._audit is None:
            return
        try:
            self._audit(action, payload)
        except Exception:
            pass

    def _persist_policy_profiles(self) -> None:
        if self.policy_profile_store is None:
            if self.require_policy_profile_persistence:
                raise ControlPlaneError("Policy profile persistence is required but unavailable.")
            return
        try:
            self._policy_profile_store_digest = self.policy_profile_store.save(
                self.policy_profiles,
                expected_digest=self._policy_profile_store_digest,
            )
        except Exception as exc:
            raise ControlPlaneError(
                f"Policy profile persistence failed ({type(exc).__name__})."
            ) from None


    def assess_oauth_scopes(
        self,
        provider: str,
        scopes: object,
        *,
        allow_write: bool | None = None,
        allow_admin: bool | None = None,
        privacy_mode: bool | None = None,
    ) -> ScopeAssessment:
        """Run deterministic least-privilege analysis before sign-in consent."""
        try:
            return self.scope_policy.assess(
                provider,
                scopes,
                allow_write=allow_write,
                allow_admin=allow_admin,
                privacy_mode=self._safe_privacy_mode() if privacy_mode is None else privacy_mode,
                provider_is_trusted=self._is_trusted(provider),
            )
        except ScopePolicyError:
            raise ControlPlaneError("OAuth scope request is invalid.") from None

    def evaluate_action(
        self,
        request: ConnectionActionRequest,
        payload: object = None,
    ) -> ConnectionAccessDecision:
        """Check connection scopes and payload without reserving quota or executing."""
        try:
            return self.scope_guard.evaluate(request, payload)
        except Exception as exc:
            raise ControlPlaneError(
                f"Connection preflight failed ({type(exc).__name__})."
            ) from None

    def begin_profiled_action(
        self,
        request: ConnectionActionRequest,
        *,
        payload: object = None,
        central_approval_confirmed: bool = False,
        units: int = 1,
        profile_id: str | None = None,
    ) -> ActionReservation:
        """Enforce the active profile before the existing scope/approval/quota path.

        Profile policy can narrow access but never replaces the saved OAuth
        scope guard or VEIO's central permission decision. A REVIEW result
        requires the caller to confirm that the central gate has approved it.
        """
        try:
            manifest = self.provider_registry.resolve(request.provider)
        except Exception:
            manifest = None
        access = self.evaluate_action(request, payload)
        if manifest is None:
            return ActionReservation(
                False,
                AccessDecision.DENY,
                "provider_manifest_missing",
                "The provider has no reviewed manifest in the active catalog.",
                access,
                None,
                None,
                False,
            )
        try:
            profile = self.policy_profiles.evaluate_action(
                request,
                manifest,
                profile_id=profile_id,
            )
        except Exception as exc:
            raise ControlPlaneError(
                f"Policy profile preflight failed ({type(exc).__name__})."
            ) from None
        if profile.decision.value == "deny":
            return ActionReservation(
                False,
                AccessDecision.DENY,
                "profile_policy_denied",
                "The active integration policy profile denied this action.",
                access,
                None,
                None,
                False,
            )
        requires_approval = (
            profile.central_approval_required
            or profile.decision.value == "review"
            or access.central_approval_required
        )
        if requires_approval and not central_approval_confirmed:
            return ActionReservation(
                False,
                AccessDecision.NEEDS_APPROVAL,
                "profile_policy_review_required",
                "The active policy profile requires separate approval through VEIO.",
                access,
                None,
                None,
                True,
            )
        return self.begin_action(
            request,
            payload=payload,
            central_approval_confirmed=central_approval_confirmed,
            units=units,
        )

    def begin_action(
        self,
        request: ConnectionActionRequest,
        *,
        payload: object = None,
        central_approval_confirmed: bool = False,
        units: int = 1,
    ) -> ActionReservation:
        """Reserve usage only after scope preflight and, where needed, approval.

        central_approval_confirmed must only be set after the existing
        ExecutionGate/permission flow has returned an approval.
        NEEDS_APPROVAL is not consent by itself.
        """
        if type(central_approval_confirmed) is not bool:
            raise ControlPlaneError("central_approval_confirmed must be boolean")
        access = self.evaluate_action(request, payload)
        if access.decision is AccessDecision.DENY:
            self._audit_safely("connection_action_denied", {
                "provider": access.provider,
                "action": access.action,
                "reason_code": access.reason_code,
            })
            return ActionReservation(
                False, AccessDecision.DENY, access.reason_code,
                access.safe_reason, access, None, None, False,
            )
        if access.central_approval_required and not central_approval_confirmed:
            return ActionReservation(
                False, AccessDecision.NEEDS_APPROVAL, "central_approval_required",
                "The existing VEIO central permission gate must approve this action first.",
                access, None, None, True,
            )
        try:
            usage = self.usage.reserve(
                request.provider, request.account, request.action, units=units
            )
        except Exception as exc:
            raise ControlPlaneError(
                f"Usage reservation failed ({type(exc).__name__})."
            ) from None
        if not usage.allowed or usage.lease is None:
            self._audit_safely("connection_usage_denied", {
                "provider": request.provider,
                "action": request.action,
                "reason": usage.denial.value,
            })
            return ActionReservation(
                False, AccessDecision.DENY, f"usage_{usage.denial.value}",
                usage.reason, access, usage, None, access.central_approval_required,
            )
        with self._lock:
            self._reservation_ids.add(usage.lease.lease_id)
        return ActionReservation(
            True, AccessDecision.ALLOW, "reserved",
            "Connection scope and usage budget checks passed.",
            access, usage, usage.lease, access.central_approval_required,
        )

    def settle_action(
        self,
        lease: UsageLease,
        *,
        success: bool,
        consumed_units: int | None = None,
    ) -> bool:
        """Commit an operation result exactly once."""
        if not isinstance(lease, UsageLease):
            raise ControlPlaneError("UsageLease is required")
        with self._lock:
            locally_reserved = lease.lease_id in self._reservation_ids
            if not locally_reserved:
                owns = getattr(self.usage, "owns_lease", None)
                if not callable(owns) or not owns(lease):
                    return False
            try:
                settled = self.usage.settle(
                    lease, success=success, consumed_units=consumed_units
                )
            except Exception as exc:
                raise ControlPlaneError(
                    f"Usage settlement failed ({type(exc).__name__})."
                ) from None
            if settled:
                self._reservation_ids.discard(lease.lease_id)
            return settled

    def release_action(self, lease: UsageLease) -> bool:
        """Refund a reserved action that never started."""
        if not isinstance(lease, UsageLease):
            raise ControlPlaneError("UsageLease is required")
        with self._lock:
            locally_reserved = lease.lease_id in self._reservation_ids
            if not locally_reserved:
                owns = getattr(self.usage, "owns_lease", None)
                if not callable(owns) or not owns(lease):
                    return False
            try:
                released = self.usage.release(lease)
            except Exception as exc:
                raise ControlPlaneError(
                    f"Usage release failed ({type(exc).__name__})."
                ) from None
            if released:
                self._reservation_ids.discard(lease.lease_id)
            return released

    def pending_usage_leases(self, *, limit: int = 1000) -> tuple[UsageLease, ...]:
        """List outstanding persisted reservations for explicit recovery after restart."""
        list_pending = getattr(self.usage, "list_pending", None)
        if not callable(list_pending):
            return ()
        try:
            return list_pending(limit=limit)
        except Exception as exc:
            raise ControlPlaneError(
                f"Pending usage lease recovery failed ({type(exc).__name__})."
            ) from None

    def health_check(
        self,
        provider: str,
        account: str,
        probe: Callable[[dict, float], object],
        *,
        force: bool = False,
    ) -> HealthSnapshot:
        """Run an explicitly requested probe using the caller's existing client."""
        try:
            return self.health.check(provider, account, probe, force=force)
        except Exception as exc:
            raise ControlPlaneError(
                f"Connection health check failed ({type(exc).__name__})."
            ) from None

    def health_status(self, provider: str = "") -> list[HealthSnapshot]:
        return self.health.list(provider)

    def diagnose_oauth(
        self,
        provider: str,
        account: str,
        token_metadata: Mapping[str, object] | None,
    ) -> OAuthDiagnostic:
        """Classify OAuth expiry using non-secret metadata only."""
        try:
            return self.oauth_doctor.evaluate(provider, account, token_metadata)
        except Exception as exc:
            raise ControlPlaneError(
                f"OAuth diagnosis failed ({type(exc).__name__})."
            ) from None

    def classify_oauth_failure(
        self,
        error_code: str = "",
        *,
        http_status: int | None = None,
        exception_type: str = "",
        retry_after_seconds: float = 0.0,
    ) -> OAuthFailure:
        return self.oauth_failures.classify(
            error_code,
            http_status=http_status,
            exception_type=exception_type,
            retry_after_seconds=retry_after_seconds,
        )

    def begin_oauth_flow(
        self,
        *,
        provider: str,
        account_fingerprint: str,
        client_id: str,
        authorization_endpoint: str,
        redirect_uri: str,
        scopes: object,
        extra_parameters: Mapping[str, str] | None = None,
        profile_review_confirmed: bool = False,
    ) -> tuple[OAuthAuthorizationAttempt, str]:
        """Create a PKCE S256 OAuth request without performing network I/O."""
        if type(profile_review_confirmed) is not bool:
            raise ControlPlaneError("profile_review_confirmed must be boolean")
        assessment = self.assess_oauth_scopes(provider, scopes)
        profile_assessment = self.evaluate_oauth_scopes_with_profile(
            provider,
            scopes,
            provider_is_trusted=self._is_trusted(provider),
        )
        if profile_assessment.decision.value == "deny":
            raise ControlPlaneError("OAuth scope request was denied by the active policy profile.")
        if profile_assessment.decision.value == "review" and not profile_review_confirmed:
            raise ControlPlaneError("OAuth scope request requires separate policy-profile review.")
        if assessment.decision.value == "deny":
            raise ControlPlaneError("OAuth scope request was denied by VEIO policy.")
        if assessment.decision.value == "review":
            raise ControlPlaneError("OAuth scope request requires explicit review before authorization.")
        try:
            return self.oauth_flow_guard.begin(
                provider=provider,
                account_fingerprint=account_fingerprint,
                client_id=client_id,
                authorization_endpoint=authorization_endpoint,
                redirect_uri=redirect_uri,
                scopes=scopes,
                extra_parameters=extra_parameters,
            )
        except Exception as exc:
            raise ControlPlaneError(
                f"OAuth authorization flow could not be started ({type(exc).__name__})."
            ) from None

    def validate_oauth_callback(
        self,
        attempt_id: str,
        callback_url: str,
    ) -> OAuthCallbackResult:
        """Validate and consume one exact state-bound OAuth redirect."""
        try:
            return self.oauth_flow_guard.validate_callback(attempt_id, callback_url)
        except Exception as exc:
            raise ControlPlaneError(
                f"OAuth callback validation failed ({type(exc).__name__})."
            ) from None

    def cancel_oauth_flow(self, attempt_id: str, *, reason: str = "user_cancelled") -> bool:
        return self.oauth_flow_guard.cancel(attempt_id, reason=reason)

    def list_pending_oauth_flows(self, *, provider: str = ()) -> tuple[OAuthAuthorizationAttempt, ...]:
        try:
            return self.oauth_flow_guard.list_pending(provider=provider)
        except Exception as exc:
            raise ControlPlaneError(
                f"Pending OAuth flows could not be listed ({type(exc).__name__})."
            ) from None

    def prepare_provider_install(self, manifest, *, allow_local_endpoint: bool = False) -> ProviderMutationPlan:
        try:
            return self.provider_lifecycle.prepare_install(
                manifest,
                allow_local_endpoint=allow_local_endpoint,
            )
        except Exception as exc:
            raise ControlPlaneError(
                f"Provider installation plan failed ({type(exc).__name__})."
            ) from None

    def plan_reconciliation(
        self,
        observations: Iterable[OAuthObservation | Mapping[str, object]],
    ) -> ReconciliationPlan:
        """Create a dry-run plan; no connection metadata is changed."""
        try:
            return self.reconciler.build_plan(observations)
        except Exception as exc:
            raise ControlPlaneError(
                f"Connection reconciliation plan failed ({type(exc).__name__})."
            ) from None

    def apply_reconciliation(
        self,
        plan: ReconciliationPlan,
        *,
        confirm_digest: str,
    ) -> ReconciliationResult:
        """Apply only a fresh, exactly confirmed metadata reconciliation plan."""
        try:
            return self.reconciler.apply(plan, confirm_digest=confirm_digest)
        except Exception as exc:
            raise ControlPlaneError(
                f"Connection reconciliation failed ({type(exc).__name__})."
            ) from None

    def export_connection_metadata_backup(self) -> dict:
        """Export token-free connection metadata for a user-selected secure destination."""
        try:
            return self.backups.export_document()
        except Exception as exc:
            raise ControlPlaneError(
                f"Connection backup export failed ({type(exc).__name__})."
            ) from None

    def preview_connection_metadata_import(self, document: object) -> BackupImportPlan:
        """Validate a backup and prepare a revoked-only dry-run import."""
        try:
            return self.backups.preview_import(document)
        except Exception as exc:
            raise ControlPlaneError(
                f"Connection backup preview failed ({type(exc).__name__})."
            ) from None

    def apply_connection_metadata_import(
        self,
        plan: BackupImportPlan,
        *,
        confirm_digest: str,
    ) -> BackupImportResult:
        """Apply a confirmed metadata backup; every imported connection stays revoked."""
        try:
            return self.backups.apply_import(plan, confirm_digest=confirm_digest)
        except Exception as exc:
            raise ControlPlaneError(
                f"Connection backup import failed ({type(exc).__name__})."
            ) from None

    def verify_activity_history(self):
        """Verify the local append-only activity chain without modifying it."""
        if self.activity_ledger is None:
            raise ControlPlaneError("Connection activity ledger is not configured.")
        try:
            return self.activity_ledger.verify()
        except Exception as exc:
            raise ControlPlaneError(
                f"Connection activity verification failed ({type(exc).__name__})."
            ) from None

    def query_activity(
        self,
        *,
        provider: str = "",
        event_name: str = "",
        action: str = "",
        after_sequence: int = 0,
        limit: int = 100,
    ):
        """Read a bounded, privacy-filtered page from local connection history."""
        if self.activity_ledger is None:
            raise ControlPlaneError("Connection activity ledger is not configured.")
        try:
            return self.activity_ledger.query(
                provider=provider,
                event_name=event_name,
                action=action,
                after_sequence=after_sequence,
                limit=limit,
            )
        except Exception as exc:
            raise ControlPlaneError(
                f"Connection activity query failed ({type(exc).__name__})."
            ) from None

    def export_activity_history(self) -> dict:
        """Export the verified, secret-free activity chain."""
        if self.activity_ledger is None:
            raise ControlPlaneError("Connection activity ledger is not configured.")
        try:
            return self.activity_ledger.export_document()
        except Exception as exc:
            raise ControlPlaneError(
                f"Connection activity export failed ({type(exc).__name__})."
            ) from None

    def prepare_provider_install(self, manifest, *, allow_local_endpoint: bool = False) -> ProviderMutationPlan:
        try:
            return self.provider_lifecycle.prepare_install(
                manifest,
                allow_local_endpoint=allow_local_endpoint,
            )
        except Exception as exc:
            raise ControlPlaneError(
                f"Provider installation plan failed ({type(exc).__name__})."
            ) from None

    def prepare_provider_update(self, manifest, *, allow_local_endpoint: bool = False) -> ProviderMutationPlan:
        try:
            return self.provider_lifecycle.prepare_update(
                manifest,
                allow_local_endpoint=allow_local_endpoint,
            )
        except Exception as exc:
            raise ControlPlaneError(
                f"Provider update plan failed ({type(exc).__name__})."
            ) from None

    def prepare_provider_review(
        self,
        provider_id: str,
        *,
        reviewer_acknowledgement: str,
    ) -> ProviderMutationPlan:
        try:
            return self.provider_lifecycle.prepare_review(
                provider_id,
                reviewer_acknowledgement=reviewer_acknowledgement,
            )
        except Exception as exc:
            raise ControlPlaneError(
                f"Provider review plan failed ({type(exc).__name__})."
            ) from None

    def prepare_provider_enable(self, provider_id: str, *, enabled: bool) -> ProviderMutationPlan:
        try:
            return self.provider_lifecycle.prepare_enable(provider_id, enabled=enabled)
        except Exception as exc:
            raise ControlPlaneError(
                f"Provider enable plan failed ({type(exc).__name__})."
            ) from None

    def prepare_provider_remove(self, provider_id: str) -> ProviderMutationPlan:
        try:
            return self.provider_lifecycle.prepare_remove(provider_id)
        except Exception as exc:
            raise ControlPlaneError(
                f"Provider removal plan failed ({type(exc).__name__})."
            ) from None

    def cancel_provider_mutation(self, plan_id: str) -> bool:
        return self.provider_lifecycle.cancel(plan_id)

    def pending_provider_mutations(self) -> tuple[ProviderMutationPlan, ...]:
        return self.provider_lifecycle.pending_plans()

    def apply_provider_mutation(
        self,
        plan: ProviderMutationPlan,
        *,
        confirm_digest: str,
        revoke_connections: bool = False,
    ) -> ProviderMutationResult:
        """Apply a confirmed mutation and persist with compare-and-swap."""
        if self.require_provider_persistence and self.provider_registry_store is None:
            raise ControlPlaneError(
                "Provider registry persistence is unavailable; mutation was not applied."
            )
        before = tuple(self.provider_registry.list())
        persisted_digest = None
        if self.provider_registry_store is not None:
            try:
                disk_registry = self.provider_registry_store.load()
                persisted_digest = disk_registry.snapshot().digest
                if persisted_digest != self.provider_registry.snapshot().digest:
                    raise ControlPlaneError(
                        "Persistent provider registry changed outside VEIO; reload before applying."
                    )
            except ControlPlaneError:
                raise
            except Exception as exc:
                raise ControlPlaneError(
                    f"Persistent provider registry could not be checked ({type(exc).__name__})."
                ) from None
        try:
            result = self.provider_lifecycle.apply(
                plan,
                confirm_digest=confirm_digest,
                revoke_connections=revoke_connections,
            )
            if self.provider_registry_store is not None:
                try:
                    self.provider_registry_store.save(
                        self.provider_registry,
                        expected_digest=persisted_digest,
                    )
                except Exception as exc:
                    # Restore the shared registry object if the durable commit fails.
                    current_ids = {item.provider_id for item in self.provider_registry.list()}
                    old_ids = {item.provider_id for item in before}
                    for provider_id in current_ids - old_ids:
                        self.provider_registry.remove(provider_id)
                    for manifest in before:
                        self.provider_registry.register(manifest, replace=True)
                    raise ControlPlaneError(
                        f"Provider registry persistence failed ({type(exc).__name__}); in-memory catalog restored."
                    ) from None
            return result
        except ControlPlaneError:
            raise
        except Exception as exc:
            raise ControlPlaneError(
                f"Provider mutation failed ({type(exc).__name__})."
            ) from None

    def evaluate_action_with_profile(
        self,
        request: ConnectionActionRequest,
        manifest,
        *,
        profile_id: str | None = None,
    ) -> PolicyEvaluation:
        """Evaluate an action against an additional profile ceiling.

        This is advisory preflight. The existing scope guard and VEIO central
        permission gate remain mandatory before the action can execute.
        """
        try:
            return self.policy_profiles.evaluate_action(
                request, manifest, profile_id=profile_id
            )
        except Exception as exc:
            raise ControlPlaneError(
                f"Policy profile action evaluation failed ({type(exc).__name__})."
            ) from None

    def evaluate_oauth_scopes_with_profile(
        self,
        provider: str,
        scopes: object,
        *,
        provider_is_trusted: bool,
        profile_id: str | None = None,
    ) -> PolicyEvaluation:
        try:
            return self.policy_profiles.evaluate_oauth_scopes(
                provider,
                scopes,
                provider_is_trusted=provider_is_trusted,
                profile_id=profile_id,
            )
        except Exception as exc:
            raise ControlPlaneError(
                f"Policy profile scope evaluation failed ({type(exc).__name__})."
            ) from None

    def active_policy_profile(self) -> ConnectionPolicyProfile:
        return self.policy_profiles.active_profile

    def policy_profile_usage(self, profile_id: str | None = None) -> UsagePolicy:
        try:
            return self.policy_profiles.usage_policy(profile_id)
        except Exception as exc:
            raise ControlPlaneError(
                f"Policy profile usage policy failed ({type(exc).__name__})."
            ) from None

    def prepare_policy_profile_activation(self, profile_id: str) -> ProfileMutationPlan:
        try:
            return self.policy_profiles.prepare_activate(profile_id)
        except Exception as exc:
            raise ControlPlaneError(
                f"Policy profile activation plan failed ({type(exc).__name__})."
            ) from None

    def prepare_policy_profile_create(self, profile: ConnectionPolicyProfile) -> ProfileMutationPlan:
        try:
            return self.policy_profiles.prepare_create(profile)
        except Exception as exc:
            raise ControlPlaneError(
                f"Policy profile creation plan failed ({type(exc).__name__})."
            ) from None

    def prepare_policy_profile_update(self, profile: ConnectionPolicyProfile) -> ProfileMutationPlan:
        try:
            return self.policy_profiles.prepare_update(profile)
        except Exception as exc:
            raise ControlPlaneError(
                f"Policy profile update plan failed ({type(exc).__name__})."
            ) from None

    def prepare_policy_profile_delete(self, profile_id: str) -> ProfileMutationPlan:
        try:
            return self.policy_profiles.prepare_delete(profile_id)
        except Exception as exc:
            raise ControlPlaneError(
                f"Policy profile deletion plan failed ({type(exc).__name__})."
            ) from None

    def apply_policy_profile_change(
        self,
        plan: ProfileMutationPlan,
        *,
        confirm_digest: str,
    ) -> ProfileMutationResult:
        with self._lock:
            previous = self.policy_profiles.export_document()
            try:
                result = self.policy_profiles.apply(plan, confirm_digest=confirm_digest)
                self._persist_policy_profiles()
                return result
            except Exception as exc:
                if self.policy_profile_store is not None:
                    try:
                        self.policy_profiles.import_document(previous)
                    except Exception:
                        pass
                raise ControlPlaneError(
                    f"Policy profile mutation failed ({type(exc).__name__})."
                ) from None

    def cancel_policy_profile_change(self, plan_id: str) -> bool:
        return self.policy_profiles.cancel(plan_id)

    def export_policy_profiles(self) -> dict:
        return self.policy_profiles.export_document()

    def import_policy_profiles(self, document: object) -> None:
        with self._lock:
            previous = self.policy_profiles.export_document()
            try:
                self.policy_profiles.import_document(document)
                self._persist_policy_profiles()
            except Exception as exc:
                if self.policy_profile_store is not None:
                    try:
                        self.policy_profiles.import_document(previous)
                    except Exception:
                        pass
                raise ControlPlaneError(
                    f"Policy profile import failed ({type(exc).__name__})."
                ) from None

    def run_diagnostics(
        self,
        *,
        providers: Iterable[str] = (),
        include_oauth: bool = True,
    ) -> DiagnosticsReport:
        """Run a bounded, read-only diagnostic pass over integration services."""
        try:
            return self.diagnostics.run(
                providers=providers,
                include_oauth=include_oauth,
            )
        except Exception as exc:
            raise ControlPlaneError(
                f"Connection diagnostics failed ({type(exc).__name__})."
            ) from None

    def latest_diagnostics(self) -> DiagnosticsReport | None:
        return self.diagnostics.latest()

    def compare_diagnostics(
        self,
        previous: DiagnosticsReport,
        current: DiagnosticsReport,
    ) -> DiagnosticDelta:
        try:
            return self.diagnostics.compare(previous, current)
        except Exception as exc:
            raise ControlPlaneError(
                f"Diagnostics comparison failed ({type(exc).__name__})."
            ) from None

    def export_diagnostics(self, report: DiagnosticsReport | None = None) -> dict:
        try:
            return self.diagnostics.export(report)
        except Exception as exc:
            raise ControlPlaneError(
                f"Diagnostics export failed ({type(exc).__name__})."
            ) from None

    def snapshot(self) -> ControlPlaneSnapshot:
        try:
            provider_count = len(self.provider_registry.list())
            health_count = len(self.health.list())
            pending = self.usage.pending_count()
            usage_keys = self.usage.key_count()
            activity_available = self.activity_ledger is not None
            activity_valid = False
            activity_count = 0
            if self.activity_ledger is not None:
                activity = self.activity_ledger.verify()
                activity_valid = activity.valid
                activity_count = activity.event_count
        except Exception as exc:
            raise ControlPlaneError(
                f"Control plane snapshot failed ({type(exc).__name__})."
            ) from None
        return ControlPlaneSnapshot(
            connection_store_available=True,
            provider_count=provider_count,
            active_health_records=health_count,
            pending_usage_reservations=pending,
            usage_bucket_count=usage_keys,
            activity_ledger_available=activity_available,
            activity_chain_valid=activity_valid,
            activity_event_count=activity_count,
        )


__all__ = [
    "ActionReservation",
    "ConnectionControlPlane",
    "ControlPlaneError",
    "ControlPlaneSnapshot",
]
