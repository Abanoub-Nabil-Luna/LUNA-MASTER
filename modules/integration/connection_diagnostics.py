# -*- coding: utf-8 -*-
"""Unified, privacy-preserving diagnostics for VEIO's integration control plane.

Diagnostics are read-only. They never execute provider tools, open sockets,
refresh OAuth tokens, revoke connections, edit provider manifests or reset
corrupt stores. All evidence is bounded and account identifiers are reduced to
one-way fingerprints before they enter a report.
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Callable, Iterable, Mapping

from modules.integration.connection_health import HealthStatus
from modules.integration.oauth_diagnostics import (
    OAuthSessionDoctor,
    OAuthSessionState,
)
from modules.integration.provider_catalog import (
    builtin_provider_manifests,
    compare_provider_catalog,
)
from modules.integration.provider_lifecycle import (
    ProviderFindingSeverity,
)
from modules.integration.provider_registry import (
    ProviderTrust,
)


MAX_DIAGNOSTIC_FINDINGS = 2000
MAX_DIAGNOSTIC_HISTORY = 50
MAX_PROVIDER_FILTERS = 200
MAX_CONNECTION_ROWS = 2000
MAX_OAUTH_OBSERVATIONS = 500
MAX_EVIDENCE_FIELDS = 20
MAX_EVIDENCE_TEXT = 240


class DiagnosticSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class DiagnosticArea(str, Enum):
    CONNECTIONS = "connections"
    PROVIDERS = "providers"
    OAUTH = "oauth"
    HEALTH = "health"
    USAGE = "usage"
    ACTIVITY = "activity"
    POLICY = "policy"
    STORAGE = "storage"


class DiagnosticState(str, Enum):
    HEALTHY = "healthy"
    NEEDS_ATTENTION = "needs_attention"
    DEGRADED = "degraded"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class DiagnosticFinding:
    finding_id: str
    code: str
    severity: DiagnosticSeverity
    area: DiagnosticArea
    provider: str
    action: str
    resource_fingerprint: str
    summary: str
    remediation: str
    evidence: tuple[tuple[str, str], ...]
    occurred_at: str

    def to_dict(self) -> dict:
        return {
            "finding_id": self.finding_id,
            "code": self.code,
            "severity": self.severity.value,
            "area": self.area.value,
            "provider": self.provider,
            "action": self.action,
            "resource_fingerprint": self.resource_fingerprint,
            "summary": self.summary,
            "remediation": self.remediation,
            "evidence": {key: value for key, value in self.evidence},
            "occurred_at": self.occurred_at,
        }


@dataclass(frozen=True, slots=True)
class DiagnosticSummary:
    total: int
    critical: int
    errors: int
    warnings: int
    information: int
    providers_checked: int
    connections_checked: int
    health_records_checked: int
    oauth_sessions_checked: int
    pending_usage_leases: int

    def to_dict(self) -> dict:
        return {
            "total": self.total,
            "critical": self.critical,
            "errors": self.errors,
            "warnings": self.warnings,
            "information": self.information,
            "providers_checked": self.providers_checked,
            "connections_checked": self.connections_checked,
            "health_records_checked": self.health_records_checked,
            "oauth_sessions_checked": self.oauth_sessions_checked,
            "pending_usage_leases": self.pending_usage_leases,
        }


@dataclass(frozen=True, slots=True)
class DiagnosticsReport:
    report_id: str
    generated_at: str
    state: DiagnosticState
    summary: DiagnosticSummary
    findings: tuple[DiagnosticFinding, ...]
    digest: str
    source_snapshot_digest: str

    def to_dict(self) -> dict:
        return {
            "report_id": self.report_id,
            "generated_at": self.generated_at,
            "state": self.state.value,
            "summary": self.summary.to_dict(),
            "findings": [item.to_dict() for item in self.findings],
            "digest": self.digest,
            "source_snapshot_digest": self.source_snapshot_digest,
        }


@dataclass(frozen=True, slots=True)
class DiagnosticDelta:
    previous_report_id: str
    current_report_id: str
    resolved_codes: tuple[str, ...]
    new_codes: tuple[str, ...]
    persisting_codes: tuple[str, ...]

    def to_dict(self) -> dict:
        return {
            "previous_report_id": self.previous_report_id,
            "current_report_id": self.current_report_id,
            "resolved_codes": list(self.resolved_codes),
            "new_codes": list(self.new_codes),
            "persisting_codes": list(self.persisting_codes),
        }


def _canonical(value: object) -> str:
    try:
        return json.dumps(
            value,
            ensure_ascii=True,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    except (TypeError, ValueError, OverflowError, RecursionError):
        raise ValueError("diagnostics payload is not serializable") from None


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _fingerprint(value: object) -> str:
    normalized = str(value or "").strip().lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:24]


def _safe_text(value: object, maximum: int = MAX_EVIDENCE_TEXT) -> str:
    if value is None:
        return ""
    if type(value) not in (str, int, float, bool):
        return type(value).__name__
    result = str(value).strip()
    if len(result) > maximum:
        result = result[:maximum]
    result = re.sub(r"[\r\n\t]+", " ", result)
    return result


def _state_for(findings: Iterable[DiagnosticFinding]) -> DiagnosticState:
    severities = {item.severity for item in findings}
    if DiagnosticSeverity.CRITICAL in severities:
        return DiagnosticState.FAILED
    if DiagnosticSeverity.ERROR in severities:
        return DiagnosticState.NEEDS_ATTENTION
    if DiagnosticSeverity.WARNING in severities:
        return DiagnosticState.DEGRADED
    return DiagnosticState.HEALTHY


class ConnectionDiagnostics:
    """Collect bounded non-invasive diagnostics from a configured control plane."""

    def __init__(
        self,
        control_plane,
        *,
        oauth_metadata_source: Callable[[], Iterable[Mapping[str, object]]] | None = None,
        clock: Callable[[], datetime] | None = None,
        max_findings: int = MAX_DIAGNOSTIC_FINDINGS,
        max_history: int = 20,
    ):
        if control_plane is None:
            raise ValueError("ConnectionControlPlane is required")
        if oauth_metadata_source is not None and not callable(oauth_metadata_source):
            raise ValueError("oauth_metadata_source must be callable")
        if clock is not None and not callable(clock):
            raise ValueError("clock must be callable")
        if type(max_findings) is not int or not 10 <= max_findings <= MAX_DIAGNOSTIC_FINDINGS:
            raise ValueError("max_findings is outside its supported range")
        if type(max_history) is not int or not 1 <= max_history <= MAX_DIAGNOSTIC_HISTORY:
            raise ValueError("max_history is outside its supported range")
        self.control_plane = control_plane
        self.oauth_metadata_source = oauth_metadata_source
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self.max_findings = max_findings
        self.max_history = max_history
        self._lock = threading.RLock()
        self._history: list[DiagnosticsReport] = []
        self._oauth_doctor = OAuthSessionDoctor(clock=self._clock)

    def _now(self) -> datetime:
        value = self._clock()
        if not isinstance(value, datetime):
            raise ValueError("diagnostics clock must return datetime")
        if value.tzinfo is None:
            raise ValueError("diagnostics clock must be timezone-aware")
        return value.astimezone(timezone.utc)

    def _finding(
        self,
        *,
        code: str,
        severity: DiagnosticSeverity,
        area: DiagnosticArea,
        provider: str = "",
        action: str = "",
        resource: object = "",
        summary: str,
        remediation: str,
        evidence: Mapping[str, object] | None = None,
    ) -> DiagnosticFinding:
        safe_evidence: list[tuple[str, str]] = []
        allowed = {
            "count", "status", "trust", "risk", "state", "latency_ms",
            "failures", "pending", "schema", "reason_code", "scope_count",
            "endpoint_count", "action_count", "sqlite_status", "chain_valid",
            "enabled", "circuit", "age_seconds", "retry_after_seconds",
            "code", "version", "digest_prefix", "decision", "seconds_until_expiry",
        }
        for key, value in (evidence or {}).items():
            name = str(key).strip().lower()
            if name not in allowed:
                continue
            safe_evidence.append((name, _safe_text(value)))
            if len(safe_evidence) >= MAX_EVIDENCE_FIELDS:
                break
        safe_evidence.sort()
        now = self._now().isoformat(timespec="seconds")
        return DiagnosticFinding(
            finding_id=uuid.uuid4().hex,
            code=code[:100],
            severity=severity,
            area=area,
            provider=provider[:48],
            action=action[:100],
            resource_fingerprint=_fingerprint(resource) if resource else "",
            summary=summary[:500],
            remediation=remediation[:500],
            evidence=tuple(safe_evidence),
            occurred_at=now,
        )

    def _connection_diagnostics(self, findings: list[DiagnosticFinding]) -> tuple[int, str]:
        manager = self.control_plane.connection_manager
        try:
            rows = manager.list()
        except Exception as exc:
            findings.append(self._finding(
                code="connection_store_unreadable",
                severity=DiagnosticSeverity.CRITICAL,
                area=DiagnosticArea.CONNECTIONS,
                summary="The persistent connection metadata store could not be read.",
                remediation="Inspect the connection metadata file and restore it from a verified backup. Do not reset it automatically.",
                evidence={"reason_code": type(exc).__name__},
            ))
            return 0, ""
        if type(rows) is not list or len(rows) > MAX_CONNECTION_ROWS:
            findings.append(self._finding(
                code="connection_store_shape_invalid",
                severity=DiagnosticSeverity.CRITICAL,
                area=DiagnosticArea.CONNECTIONS,
                summary="The connection store returned an invalid or oversized record set.",
                remediation="Inspect the store schema and compare it with the supported ConnectionManager version.",
                evidence={"count": len(rows) if isinstance(rows, list) else "unknown"},
            ))
            return 0, ""
        active = 0
        revoked = 0
        seen: set[tuple[str, str]] = set()
        for row in rows:
            if type(row) is not dict:
                findings.append(self._finding(
                    code="connection_record_malformed",
                    severity=DiagnosticSeverity.ERROR,
                    area=DiagnosticArea.CONNECTIONS,
                    summary="A connection record is malformed.",
                    remediation="Review the record schema and preserve the original file before repair.",
                ))
                continue
            provider = _safe_text(row.get("provider"), 48).lower()
            account = row.get("account", "")
            identity = (provider, _fingerprint(account))
            if identity in seen:
                findings.append(self._finding(
                    code="connection_identity_duplicate",
                    severity=DiagnosticSeverity.ERROR,
                    area=DiagnosticArea.CONNECTIONS,
                    provider=provider,
                    resource=account,
                    summary="More than one connection record resolves to the same provider/account identity.",
                    remediation="Use the reconciliation preview to inspect duplicates before changing state.",
                ))
            seen.add(identity)
            status = row.get("status")
            if status == "connected":
                active += 1
            elif status == "revoked":
                revoked += 1
            else:
                findings.append(self._finding(
                    code="connection_state_unknown",
                    severity=DiagnosticSeverity.ERROR,
                    area=DiagnosticArea.CONNECTIONS,
                    provider=provider,
                    resource=account,
                    summary="A connection has an unsupported status value.",
                    remediation="Do not treat this record as connected. Inspect schema compatibility before migration.",
                    evidence={"status": status},
                ))
            scopes = row.get("scopes", [])
            if type(scopes) is not list or len(scopes) > 120:
                findings.append(self._finding(
                    code="connection_scope_shape_invalid",
                    severity=DiagnosticSeverity.ERROR,
                    area=DiagnosticArea.CONNECTIONS,
                    provider=provider,
                    resource=account,
                    summary="A connection record contains an invalid scope collection.",
                    remediation="Review the saved granted-scope metadata and reauthorize only after correcting it.",
                ))
        snapshot = {
            "count": len(rows),
            "active": active,
            "revoked": revoked,
            "identities": sorted(
                (provider, fingerprint)
                for provider, fingerprint in seen
            ),
        }
        return len(rows), _digest(snapshot)

    def _provider_diagnostics(self, findings: list[DiagnosticFinding]) -> tuple[int, str]:
        registry = self.control_plane.provider_registry
        try:
            manifests = registry.list()
            registry_snapshot = registry.snapshot()
        except Exception as exc:
            findings.append(self._finding(
                code="provider_registry_unreadable",
                severity=DiagnosticSeverity.CRITICAL,
                area=DiagnosticArea.PROVIDERS,
                summary="The provider registry could not be read or verified.",
                remediation="Restore a verified provider catalog; do not overwrite a corrupt registry automatically.",
                evidence={"reason_code": type(exc).__name__},
            ))
            return 0, ""
        if len(manifests) > 500:
            findings.append(self._finding(
                code="provider_registry_capacity_exceeded",
                severity=DiagnosticSeverity.ERROR,
                area=DiagnosticArea.PROVIDERS,
                summary="The provider registry exceeds its supported capacity.",
                remediation="Remove obsolete user-defined manifests after reviewing their active connections.",
                evidence={"count": len(manifests)},
            ))
        builtin_ids = {item.provider_id for item in builtin_provider_manifests()}
        try:
            catalog_report = compare_provider_catalog(registry)
            if catalog_report.missing_ids:
                findings.append(self._finding(
                    code="builtin_provider_manifest_missing",
                    severity=DiagnosticSeverity.ERROR,
                    area=DiagnosticArea.PROVIDERS,
                    summary="One or more curated providers are missing from the active registry.",
                    remediation="Restore the curated catalog from its bundled manifests before changing provider trust.",
                    evidence={"count": len(catalog_report.missing_ids)},
                ))
            if catalog_report.changed_ids:
                findings.append(self._finding(
                    code="builtin_provider_manifest_changed",
                    severity=DiagnosticSeverity.WARNING,
                    area=DiagnosticArea.PROVIDERS,
                    summary="One or more curated provider manifests differ from the bundled catalog.",
                    remediation="Review the manifest changes and restore official endpoints or scopes when necessary.",
                    evidence={"count": len(catalog_report.changed_ids)},
                ))
        except Exception as exc:
            findings.append(self._finding(
                code="builtin_provider_catalog_comparison_failed",
                severity=DiagnosticSeverity.WARNING,
                area=DiagnosticArea.PROVIDERS,
                summary="The active provider registry could not be compared with the bundled catalog.",
                remediation="Inspect the provider registry version and bundled catalog compatibility.",
                evidence={"reason_code": type(exc).__name__},
            ))
        for manifest in manifests:
            provider = manifest.provider_id
            if manifest.enabled and manifest.trust is not ProviderTrust.REVIEWED:
                findings.append(self._finding(
                    code="unreviewed_provider_enabled",
                    severity=DiagnosticSeverity.CRITICAL,
                    area=DiagnosticArea.PROVIDERS,
                    provider=provider,
                    summary="A provider without reviewed trust is enabled.",
                    remediation="Disable it and complete the provider lifecycle review before activation.",
                    evidence={"trust": manifest.trust.value, "enabled": manifest.enabled},
                ))
            if manifest.trust is ProviderTrust.RESTRICTED and manifest.enabled:
                findings.append(self._finding(
                    code="restricted_provider_enabled",
                    severity=DiagnosticSeverity.CRITICAL,
                    area=DiagnosticArea.PROVIDERS,
                    provider=provider,
                    summary="A restricted provider is enabled.",
                    remediation="Disable the provider and inspect the restriction reason.",
                    evidence={"trust": manifest.trust.value},
                ))
            lifecycle = getattr(self.control_plane, "provider_lifecycle", None)
            if lifecycle is not None and provider not in builtin_ids:
                try:
                    report = lifecycle.validate_manifest(
                        manifest if manifest.trust is ProviderTrust.USER_DEFINED
                        else __import__("dataclasses").replace(
                            manifest, trust=ProviderTrust.USER_DEFINED
                        ),
                        allow_local_endpoint=any(
                            endpoint.allow_local_http for endpoint in manifest.endpoints
                        ),
                    )
                    for finding in report.findings:
                        if finding.severity is ProviderFindingSeverity.DENY:
                            severity = DiagnosticSeverity.ERROR
                        elif finding.severity is ProviderFindingSeverity.REVIEW:
                            severity = DiagnosticSeverity.WARNING
                        else:
                            severity = DiagnosticSeverity.INFO
                        findings.append(self._finding(
                            code=finding.code,
                            severity=severity,
                            area=DiagnosticArea.PROVIDERS,
                            provider=provider,
                            summary=finding.message,
                            remediation="Review the provider lifecycle report before enabling or updating this provider.",
                            evidence={
                                "risk": manifest.risk.value,
                                "trust": manifest.trust.value,
                                "enabled": manifest.enabled,
                                "endpoint_count": len(manifest.endpoints),
                                "scope_count": len(manifest.scopes),
                                "action_count": len(manifest.actions),
                            },
                        ))
                except Exception as exc:
                    findings.append(self._finding(
                        code="provider_manifest_validation_error",
                        severity=DiagnosticSeverity.ERROR,
                        area=DiagnosticArea.PROVIDERS,
                        provider=provider,
                        summary="A provider manifest could not be validated.",
                        remediation="Inspect its endpoints, scopes and action declarations.",
                        evidence={"reason_code": type(exc).__name__},
                    ))
        catalog = getattr(self.control_plane, "provider_registry_store", None)
        if catalog is not None:
            try:
                persisted = catalog.load()
                if persisted.snapshot().digest != registry_snapshot.digest:
                    findings.append(self._finding(
                        code="provider_registry_memory_disk_drift",
                        severity=DiagnosticSeverity.CRITICAL,
                        area=DiagnosticArea.STORAGE,
                        summary="The in-memory provider registry differs from its persisted catalog.",
                        remediation="Reload the latest catalog and retry any pending provider mutation.",
                        evidence={
                            "digest_prefix": persisted.snapshot().digest[:12],
                            "version": registry_snapshot.version,
                        },
                    ))
            except Exception as exc:
                findings.append(self._finding(
                    code="provider_registry_store_unavailable",
                    severity=DiagnosticSeverity.CRITICAL,
                    area=DiagnosticArea.STORAGE,
                    summary="The persistent provider registry store could not be read.",
                    remediation="Preserve the store and restore it from a known-good backup before applying changes.",
                    evidence={"reason_code": type(exc).__name__},
                ))
        else:
            findings.append(self._finding(
                code="provider_registry_not_persistent",
                severity=DiagnosticSeverity.WARNING,
                area=DiagnosticArea.STORAGE,
                summary="Provider mutations are not backed by a persistent registry store.",
                remediation="Configure the per-user provider registry file before enabling provider installation.",
            ))
        snapshot = {
            "version": registry_snapshot.version,
            "digest": registry_snapshot.digest,
            "providers": [
                {
                    "id": item.provider_id,
                    "trust": item.trust.value,
                    "risk": item.risk.value,
                    "enabled": item.enabled,
                    "endpoints": [endpoint.to_dict() for endpoint in item.endpoints],
                    "scopes": list(item.scopes),
                }
                for item in manifests
            ],
        }
        return len(manifests), _digest(snapshot)

    def _health_diagnostics(self, findings: list[DiagnosticFinding]) -> tuple[int, str]:
        try:
            rows = self.control_plane.health_status()
        except Exception as exc:
            findings.append(self._finding(
                code="health_monitor_unavailable",
                severity=DiagnosticSeverity.ERROR,
                area=DiagnosticArea.HEALTH,
                summary="Connection health records could not be read.",
                remediation="Inspect the health monitor configuration and retry an explicit provider probe.",
                evidence={"reason_code": type(exc).__name__},
            ))
            return 0, ""
        if len(rows) > 1000:
            findings.append(self._finding(
                code="health_record_capacity_exceeded",
                severity=DiagnosticSeverity.WARNING,
                area=DiagnosticArea.HEALTH,
                summary="The health monitor is at or above its configured record limit.",
                remediation="Prune stale health records after confirming they are no longer needed.",
                evidence={"count": len(rows)},
            ))
        snapshots = []
        for row in rows:
            if row.status in (HealthStatus.UNHEALTHY, HealthStatus.CIRCUIT_OPEN):
                severity = DiagnosticSeverity.ERROR
                code = "connection_circuit_open" if row.status is HealthStatus.CIRCUIT_OPEN else "connection_unhealthy"
                remediation = "Check the provider configuration and credentials, then run one explicit health probe."
            elif row.status in (HealthStatus.DEGRADED, HealthStatus.RATE_LIMITED, HealthStatus.CHECK_ERROR):
                severity = DiagnosticSeverity.WARNING
                code = "connection_degraded"
                remediation = "Review latency and provider rate limits before retrying."
            elif row.status is HealthStatus.DISCONNECTED:
                severity = DiagnosticSeverity.INFO
                code = "connection_disconnected"
                remediation = "Reconnect only when the user intends to use this provider."
            else:
                severity = DiagnosticSeverity.INFO
                code = "connection_health_ok"
                remediation = "No action is required."
            if severity is not DiagnosticSeverity.INFO:
                findings.append(self._finding(
                    code=code,
                    severity=severity,
                    area=DiagnosticArea.HEALTH,
                    provider=row.provider,
                    resource=row.account,
                    summary=(
                        "The connection health monitor reports an open circuit."
                        if row.status is HealthStatus.CIRCUIT_OPEN
                        else "The connection health monitor reports a degraded or failed service."
                    ),
                    remediation=remediation,
                    evidence={
                        "status": row.status.value,
                        "circuit": row.circuit_state.value,
                        "latency_ms": row.latency_ms if row.latency_ms is not None else "",
                        "failures": row.consecutive_failures,
                        "retry_after_seconds": row.retry_after_seconds,
                    },
                ))
            snapshots.append({
                "provider": row.provider,
                "resource": _fingerprint(row.account),
                "status": row.status.value,
                "circuit": row.circuit_state.value,
                "failures": row.consecutive_failures,
                "latency_ms": row.latency_ms,
            })
        return len(rows), _digest(snapshots)

    def _usage_diagnostics(self, findings: list[DiagnosticFinding]) -> tuple[int, str, int]:
        usage = self.control_plane.usage
        pending = 0
        try:
            pending = int(usage.pending_count())
            key_count = int(usage.key_count())
        except Exception as exc:
            findings.append(self._finding(
                code="usage_ledger_unreadable",
                severity=DiagnosticSeverity.CRITICAL,
                area=DiagnosticArea.USAGE,
                summary="The connection usage ledger could not be read.",
                remediation="Inspect the quota database and preserve pending reservations before recovery.",
                evidence={"reason_code": type(exc).__name__},
            ))
            return 0, "", pending
        integrity = getattr(usage, "integrity_check", None)
        snapshot_digest = ""
        if callable(integrity):
            try:
                report = integrity()
                if not report.get("valid", False):
                    findings.append(self._finding(
                        code="usage_database_integrity_failed",
                        severity=DiagnosticSeverity.CRITICAL,
                        area=DiagnosticArea.USAGE,
                        summary="The persistent usage database failed its integrity check.",
                        remediation="Stop quota mutations, preserve the file and recover from a verified backup.",
                        evidence={
                            "sqlite_status": report.get("sqlite_status", "unknown"),
                            "pending": report.get("pending_count", 0),
                            "count": report.get("bucket_count", 0),
                        },
                    ))
                snapshot_digest = _digest(report)
            except Exception as exc:
                findings.append(self._finding(
                    code="usage_integrity_check_unavailable",
                    severity=DiagnosticSeverity.CRITICAL,
                    area=DiagnosticArea.USAGE,
                    summary="The persistent usage database integrity check could not complete.",
                    remediation="Inspect the database before allowing further operations.",
                    evidence={"reason_code": type(exc).__name__},
                ))
        if pending:
            findings.append(self._finding(
                code="usage_reservations_pending",
                severity=DiagnosticSeverity.WARNING,
                area=DiagnosticArea.USAGE,
                summary="One or more usage reservations remain unsettled.",
                remediation="Inspect pending usage leases and explicitly settle or release each confirmed operation.",
                evidence={"pending": pending, "count": key_count},
            ))
        snapshot_digest = snapshot_digest or _digest({
            "pending": pending,
            "keys": key_count,
            "mode": type(usage).__name__,
        })
        return key_count, snapshot_digest, pending

    def _activity_diagnostics(self, findings: list[DiagnosticFinding]) -> str:
        ledger = self.control_plane.activity_ledger
        if ledger is None:
            findings.append(self._finding(
                code="activity_ledger_not_configured",
                severity=DiagnosticSeverity.WARNING,
                area=DiagnosticArea.ACTIVITY,
                summary="The local tamper-evident activity ledger is not configured.",
                remediation="Configure the per-user activity history file to enable chain verification.",
            ))
            return ""
        try:
            verification = ledger.verify()
            if not verification.valid:
                findings.append(self._finding(
                    code="activity_chain_invalid",
                    severity=DiagnosticSeverity.CRITICAL,
                    area=DiagnosticArea.ACTIVITY,
                    summary="The local connection activity chain failed verification.",
                    remediation="Preserve the original file, do not append to it, and investigate possible corruption or tampering.",
                    evidence={"reason_code": verification.error_code},
                ))
            return _digest(verification.to_dict())
        except Exception as exc:
            findings.append(self._finding(
                code="activity_ledger_unreadable",
                severity=DiagnosticSeverity.CRITICAL,
                area=DiagnosticArea.ACTIVITY,
                summary="The activity ledger could not be verified.",
                remediation="Preserve the file and inspect its schema and filesystem permissions.",
                evidence={"reason_code": type(exc).__name__},
            ))
            return ""

    def _oauth_diagnostics(self, findings: list[DiagnosticFinding]) -> int:
        if self.oauth_metadata_source is None:
            return 0
        try:
            raw_rows = list(self.oauth_metadata_source())
        except Exception as exc:
            findings.append(self._finding(
                code="oauth_metadata_source_unavailable",
                severity=DiagnosticSeverity.WARNING,
                area=DiagnosticArea.OAUTH,
                summary="The configured OAuth metadata source could not be read.",
                remediation="Inspect the encrypted session store adapter; do not expose token values in diagnostics.",
                evidence={"reason_code": type(exc).__name__},
            ))
            return 0
        if len(raw_rows) > MAX_OAUTH_OBSERVATIONS:
            findings.append(self._finding(
                code="oauth_metadata_source_oversized",
                severity=DiagnosticSeverity.ERROR,
                area=DiagnosticArea.OAUTH,
                summary="The OAuth metadata source returned more records than the supported limit.",
                remediation="Reduce the adapter result to the active connection set and retry.",
                evidence={"count": len(raw_rows)},
            ))
            return 0
        count = 0
        seen: set[tuple[str, str]] = set()
        for row in raw_rows:
            if not isinstance(row, Mapping):
                findings.append(self._finding(
                    code="oauth_metadata_row_invalid",
                    severity=DiagnosticSeverity.ERROR,
                    area=DiagnosticArea.OAUTH,
                    summary="An OAuth metadata record is malformed.",
                    remediation="Return only provider, account fingerprint and non-secret expiry metadata from the adapter.",
                ))
                continue
            provider = _safe_text(row.get("provider"), 48).lower()
            fingerprint = _safe_text(row.get("account_fingerprint"), 64).lower()
            metadata = row.get("metadata")
            if not re.fullmatch(r"[a-z][a-z0-9_.-]{0,47}", provider) or not re.fullmatch(r"[a-f0-9]{24,64}", fingerprint):
                findings.append(self._finding(
                    code="oauth_metadata_identity_invalid",
                    severity=DiagnosticSeverity.ERROR,
                    area=DiagnosticArea.OAUTH,
                    provider=provider,
                    summary="An OAuth metadata record has an invalid provider or account fingerprint.",
                    remediation="Use a canonical provider ID and a one-way account fingerprint.",
                ))
                continue
            identity = (provider, fingerprint)
            if identity in seen:
                findings.append(self._finding(
                    code="oauth_metadata_duplicate",
                    severity=DiagnosticSeverity.ERROR,
                    area=DiagnosticArea.OAUTH,
                    provider=provider,
                    resource=fingerprint,
                    summary="The OAuth metadata adapter returned duplicate identities.",
                    remediation="Deduplicate the encrypted session index before diagnosing sessions.",
                ))
                continue
            seen.add(identity)
            if not isinstance(metadata, Mapping):
                findings.append(self._finding(
                    code="oauth_metadata_missing",
                    severity=DiagnosticSeverity.WARNING,
                    area=DiagnosticArea.OAUTH,
                    provider=provider,
                    resource=fingerprint,
                    summary="No safe token-expiry metadata was supplied for this OAuth session.",
                    remediation="Provide only expiry, issued-at, scope and refresh-token-presence metadata; never provide token values.",
                ))
                continue
            try:
                diagnostic = self._oauth_doctor.evaluate(provider, fingerprint, metadata)
            except Exception as exc:
                findings.append(self._finding(
                    code="oauth_metadata_rejected",
                    severity=DiagnosticSeverity.ERROR,
                    area=DiagnosticArea.OAUTH,
                    provider=provider,
                    resource=fingerprint,
                    summary="The OAuth diagnostics engine rejected the supplied metadata.",
                    remediation="Remove raw credential fields and validate timestamp and scope formats.",
                    evidence={"reason_code": type(exc).__name__},
                ))
                continue
            count += 1
            if diagnostic.state is OAuthSessionState.EXPIRED_REAUTH:
                severity = DiagnosticSeverity.ERROR
                remediation = "Start a new OAuth sign-in; no refresh token is recorded as available."
            elif diagnostic.state is OAuthSessionState.EXPIRED_REFRESHABLE:
                severity = DiagnosticSeverity.WARNING
                remediation = "Use the existing secure OAuth SDK refresh flow when the user next requests this provider."
            elif diagnostic.state is OAuthSessionState.EXPIRING:
                severity = DiagnosticSeverity.WARNING
                remediation = "Prepare a refresh or new sign-in before the session expires."
            elif diagnostic.state is OAuthSessionState.MISSING:
                severity = DiagnosticSeverity.WARNING
                remediation = "Reauthorize the provider before using it."
            elif diagnostic.state is OAuthSessionState.UNKNOWN:
                severity = DiagnosticSeverity.WARNING
                remediation = "Inspect the provider's safe expiry metadata; do not assume the session is valid."
            elif diagnostic.state is OAuthSessionState.MALFORMED:
                severity = DiagnosticSeverity.ERROR
                remediation = "Repair the session metadata through the provider's secure OAuth storage adapter."
            else:
                severity = DiagnosticSeverity.INFO
                remediation = "No OAuth session action is currently required."
            if severity is not DiagnosticSeverity.INFO:
                findings.append(self._finding(
                    code=f"oauth_{diagnostic.state.value}",
                    severity=severity,
                    area=DiagnosticArea.OAUTH,
                    provider=provider,
                    resource=fingerprint,
                    summary="OAuth session status requires attention.",
                    remediation=remediation,
                    evidence={
                        "state": diagnostic.state.value,
                        "reason_code": diagnostic.reason_code,
                        "seconds_until_expiry": diagnostic.seconds_until_expiry if diagnostic.seconds_until_expiry is not None else "",
                        "scope_count": len(diagnostic.scopes),
                    },
                ))
        return count

    def _profile_diagnostics(self, findings: list[DiagnosticFinding]) -> str:
        manager = getattr(self.control_plane, "policy_profiles", None)
        if manager is None:
            findings.append(self._finding(
                code="policy_profile_manager_missing",
                severity=DiagnosticSeverity.ERROR,
                area=DiagnosticArea.POLICY,
                summary="The named connector policy profile manager is unavailable.",
                remediation="Restore the profile manager wiring before changing integration policy.",
            ))
            return ""
        try:
            active = manager.active_profile
            profiles = manager.list_profiles()
            issues = manager.validate_profile(active)
            if issues:
                findings.append(self._finding(
                    code="active_policy_profile_invalid",
                    severity=DiagnosticSeverity.CRITICAL,
                    area=DiagnosticArea.POLICY,
                    summary="The active connector policy profile violates its own validation rules.",
                    remediation="Switch to a known built-in profile and inspect the custom profile before reactivating it.",
                    evidence={"count": len(issues), "code": "profile_validation"},
                ))
            if active.allow_admin_scopes or active.max_scope_access.value == "admin":
                findings.append(self._finding(
                    code="active_profile_admin_scope_enabled",
                    severity=DiagnosticSeverity.CRITICAL,
                    area=DiagnosticArea.POLICY,
                    summary="The active policy profile allows administrative OAuth access.",
                    remediation="Activate a built-in profile that denies administrative scopes.",
                ))
            if active.privacy_mode and active.allow_unreviewed_providers:
                findings.append(self._finding(
                    code="privacy_profile_allows_unreviewed_provider",
                    severity=DiagnosticSeverity.CRITICAL,
                    area=DiagnosticArea.POLICY,
                    summary="The active privacy profile allows unreviewed providers.",
                    remediation="Disable unreviewed provider access or leave privacy mode only after explicit user review.",
                ))
            pending = len(manager.pending_plans())
            if pending > 50:
                findings.append(self._finding(
                    code="policy_profile_plan_backlog",
                    severity=DiagnosticSeverity.WARNING,
                    area=DiagnosticArea.POLICY,
                    summary="The policy profile manager has an unusually large pending-plan backlog.",
                    remediation="Cancel abandoned or expired policy profile plans.",
                    evidence={"pending": pending},
                ))
            store = getattr(self.control_plane, "policy_profile_store", None)
            expected_digest = getattr(self.control_plane, "_policy_profiles_persisted_digest", "")
            if store is None:
                if getattr(self.control_plane, "require_policy_profile_persistence", False):
                    findings.append(self._finding(
                        code="policy_profile_store_missing",
                        severity=DiagnosticSeverity.CRITICAL,
                        area=DiagnosticArea.STORAGE,
                        summary="The runtime requires persistent policy profiles but no store is attached.",
                        remediation="Attach the per-user profile store before enabling profile changes.",
                    ))
                else:
                    findings.append(self._finding(
                        code="policy_profile_store_not_configured",
                        severity=DiagnosticSeverity.WARNING,
                        area=DiagnosticArea.STORAGE,
                        summary="Policy profile changes are currently kept in memory only.",
                        remediation="Configure the per-user profile store so active security policy survives restarts.",
                    ))
                disk_digest = ""
            else:
                try:
                    disk_digest = store.digest()
                    if disk_digest != expected_digest:
                        findings.append(self._finding(
                            code="policy_profile_memory_disk_drift",
                            severity=DiagnosticSeverity.CRITICAL,
                            area=DiagnosticArea.STORAGE,
                            summary="The persisted policy profile catalog differs from the version loaded by VEIO.",
                            remediation="Reload and review the external profile change before applying any new policy mutation.",
                            evidence={
                                "digest_prefix": disk_digest[:12],
                                "version": active.version,
                            },
                        ))
                except Exception as exc:
                    findings.append(self._finding(
                        code="policy_profile_store_unreadable",
                        severity=DiagnosticSeverity.CRITICAL,
                        area=DiagnosticArea.STORAGE,
                        summary="The persistent policy profile catalog could not be verified.",
                        remediation="Preserve the catalog file and restore a verified copy before applying profile changes.",
                        evidence={"reason_code": type(exc).__name__},
                    ))
                    disk_digest = ""
            return _digest({
                "active_profile": active.to_dict(),
                "profile_ids": [item.profile_id for item in profiles],
                "catalog_digest": manager.catalog_digest(),
                "persisted_digest": disk_digest,
                "pending_plan_count": pending,
            })
        except Exception as exc:
            findings.append(self._finding(
                code="policy_profile_diagnostics_failed",
                severity=DiagnosticSeverity.ERROR,
                area=DiagnosticArea.POLICY,
                summary="The policy profile catalog could not be inspected.",
                remediation="Inspect profile manager state and the persisted profile file.",
                evidence={"reason_code": type(exc).__name__},
            ))
            return ""

    def _policy_diagnostics(self, findings: list[DiagnosticFinding]) -> str:
        policy = self.control_plane.scope_policy
        try:
            known_scope_count = len(policy.catalog.list())
        except Exception:
            known_scope_count = -1
        registry = self.control_plane.provider_registry
        enabled_unreviewed = [
            item.provider_id for item in registry.list()
            if item.enabled and item.trust is not ProviderTrust.REVIEWED
        ]
        if enabled_unreviewed:
            findings.append(self._finding(
                code="provider_trust_invariant_violated",
                severity=DiagnosticSeverity.CRITICAL,
                area=DiagnosticArea.POLICY,
                summary="One or more enabled providers do not have reviewed trust.",
                remediation="Disable these providers and investigate how their trust state changed.",
                evidence={"count": len(enabled_unreviewed)},
            ))
        pending_oauth = getattr(self.control_plane, "list_pending_oauth_flows", None)
        pending_count = 0
        if callable(pending_oauth):
            try:
                pending_count = len(pending_oauth())
            except Exception:
                pending_count = -1
        if pending_count > 20:
            findings.append(self._finding(
                code="many_pending_oauth_flows",
                severity=DiagnosticSeverity.WARNING,
                area=DiagnosticArea.OAUTH,
                summary="The OAuth flow guard contains an unusually high number of pending attempts.",
                remediation="Cancel attempts the user no longer needs and verify the configured flow TTL.",
                evidence={"pending": pending_count},
            ))
        plan_method = getattr(self.control_plane, "pending_provider_mutations", None)
        plan_count = 0
        if callable(plan_method):
            try:
                plan_count = len(plan_method())
            except Exception:
                plan_count = -1
        if plan_count > 50:
            findings.append(self._finding(
                code="provider_mutation_plan_backlog",
                severity=DiagnosticSeverity.WARNING,
                area=DiagnosticArea.PROVIDERS,
                summary="The provider lifecycle manager has an unusually large pending-plan queue.",
                remediation="Cancel expired or abandoned provider mutation plans.",
                evidence={"pending": plan_count},
            ))
        return _digest({
            "scope_catalog_count": known_scope_count,
            "enabled_unreviewed": len(enabled_unreviewed),
            "pending_oauth": pending_count,
            "pending_provider_plans": plan_count,
        })

    def run(
        self,
        *,
        providers: Iterable[str] = (),
        include_oauth: bool = True,
    ) -> DiagnosticsReport:
        """Run all non-network diagnostics and retain a bounded report history."""
        if type(include_oauth) is not bool:
            raise ValueError("include_oauth must be boolean")
        selected = tuple(sorted(set(str(item).strip().lower() for item in providers if str(item).strip())))
        if len(selected) > MAX_PROVIDER_FILTERS:
            raise ValueError("too many provider filters")
        findings: list[DiagnosticFinding] = []
        connections_checked, connection_digest = self._connection_diagnostics(findings)
        providers_checked, provider_digest = self._provider_diagnostics(findings)
        health_checked, health_digest = self._health_diagnostics(findings)
        usage_keys, usage_digest, pending_usage = self._usage_diagnostics(findings)
        activity_digest = self._activity_diagnostics(findings)
        oauth_checked = self._oauth_diagnostics(findings) if include_oauth else 0
        profile_digest = self._profile_diagnostics(findings)
        policy_digest = self._policy_diagnostics(findings)
        if selected:
            findings = [
                item for item in findings
                if not item.provider or item.provider in selected
            ]
        if len(findings) > self.max_findings:
            truncated = len(findings) - self.max_findings
            findings = findings[:self.max_findings]
            findings.append(self._finding(
                code="diagnostic_findings_truncated",
                severity=DiagnosticSeverity.WARNING,
                area=DiagnosticArea.POLICY,
                summary="The diagnostics report exceeded its finding limit.",
                remediation="Run focused diagnostics for the selected provider groups.",
                evidence={"count": truncated},
            ))
        findings.sort(
            key=lambda item: (
                -{
                    DiagnosticSeverity.CRITICAL: 4,
                    DiagnosticSeverity.ERROR: 3,
                    DiagnosticSeverity.WARNING: 2,
                    DiagnosticSeverity.INFO: 1,
                }[item.severity],
                item.area.value,
                item.provider,
                item.code,
            )
        )
        summary = DiagnosticSummary(
            total=len(findings),
            critical=sum(item.severity is DiagnosticSeverity.CRITICAL for item in findings),
            errors=sum(item.severity is DiagnosticSeverity.ERROR for item in findings),
            warnings=sum(item.severity is DiagnosticSeverity.WARNING for item in findings),
            information=sum(item.severity is DiagnosticSeverity.INFO for item in findings),
            providers_checked=providers_checked,
            connections_checked=connections_checked,
            health_records_checked=health_checked,
            oauth_sessions_checked=oauth_checked,
            pending_usage_leases=pending_usage,
        )
        generated = self._now().isoformat(timespec="seconds")
        source_digest = _digest({
            "connections": connection_digest,
            "providers": provider_digest,
            "health": health_digest,
            "usage": usage_digest,
            "activity": activity_digest,
            "policy_profiles": profile_digest,
            "policy": policy_digest,
            "usage_keys": usage_keys,
        })
        report_id = uuid.uuid4().hex
        payload = {
            "report_id": report_id,
            "generated_at": generated,
            "state": _state_for(findings).value,
            "summary": summary.to_dict(),
            "findings": [item.to_dict() for item in findings],
            "source_snapshot_digest": source_digest,
        }
        report = DiagnosticsReport(
            report_id=report_id,
            generated_at=generated,
            state=_state_for(findings),
            summary=summary,
            findings=tuple(findings),
            digest=_digest(payload),
            source_snapshot_digest=source_digest,
        )
        with self._lock:
            self._history.append(report)
            self._history = self._history[-self.max_history:]
        return report

    def latest(self) -> DiagnosticsReport | None:
        with self._lock:
            return self._history[-1] if self._history else None

    def get(self, report_id: str) -> DiagnosticsReport | None:
        if type(report_id) is not str:
            return None
        with self._lock:
            return next((item for item in reversed(self._history) if item.report_id == report_id), None)

    def history(self, *, limit: int = 20) -> tuple[DiagnosticsReport, ...]:
        if type(limit) is not int or not 1 <= limit <= self.max_history:
            raise ValueError("diagnostics history limit is invalid")
        with self._lock:
            return tuple(self._history[-limit:][::-1])

    def verify_report(self, report: DiagnosticsReport) -> bool:
        if not isinstance(report, DiagnosticsReport):
            return False
        payload = {
            "report_id": report.report_id,
            "generated_at": report.generated_at,
            "state": report.state.value,
            "summary": report.summary.to_dict(),
            "findings": [item.to_dict() for item in report.findings],
            "source_snapshot_digest": report.source_snapshot_digest,
        }
        return _digest(payload) == report.digest

    def compare(self, previous: DiagnosticsReport, current: DiagnosticsReport) -> DiagnosticDelta:
        if not self.verify_report(previous) or not self.verify_report(current):
            raise ValueError("both diagnostics reports must verify")
        old_codes = {item.code for item in previous.findings}
        new_codes = {item.code for item in current.findings}
        return DiagnosticDelta(
            previous_report_id=previous.report_id,
            current_report_id=current.report_id,
            resolved_codes=tuple(sorted(old_codes - new_codes)),
            new_codes=tuple(sorted(new_codes - old_codes)),
            persisting_codes=tuple(sorted(old_codes & new_codes)),
        )

    def export(self, report: DiagnosticsReport | None = None) -> dict:
        selected = report or self.latest()
        if selected is None:
            raise ValueError("no diagnostics report is available")
        if not self.verify_report(selected):
            raise ValueError("diagnostics report integrity check failed")
        return selected.to_dict()


__all__ = [
    "ConnectionDiagnostics",
    "DiagnosticArea",
    "DiagnosticDelta",
    "DiagnosticFinding",
    "DiagnosticSeverity",
    "DiagnosticState",
    "DiagnosticSummary",
    "DiagnosticsReport",
    "MAX_DIAGNOSTIC_FINDINGS",
    "MAX_DIAGNOSTIC_HISTORY",
]
