# -*- coding: utf-8 -*-
"""OAuth scope policy and least-privilege analysis for VEIO integrations.

This module is deliberately deterministic and network-free. It analyses the
scopes a provider asks a user to grant, compares them with a task's requirements,
and produces an explicit decision before a connector is allowed to use them.

Unknown scopes are never silently treated as read-only. Provider-specific scope
catalogues are advisory metadata; a provider's actual consent screen and token
claims remain the source of truth.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable, Mapping, Sequence


MAX_SCOPE_COUNT = 120
MAX_SCOPE_LENGTH = 700
MAX_SCOPE_TEXT_LENGTH = 24_000
MAX_PROVIDER_LENGTH = 48
MAX_CAPABILITIES_PER_SCOPE = 32
MAX_POLICY_RULES = 500

_SCOPE_TOKEN = re.compile(r"^[^\x00-\x20\x7f]+$")
_PROVIDER_NAME = re.compile(r"^[a-z][a-z0-9_.-]{0,47}$")


class ScopePolicyError(ValueError):
    """Invalid scope request or policy configuration."""


class ScopeRisk(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


class ScopeAccess(str, Enum):
    READ = "read"
    WRITE = "write"
    ADMIN = "admin"
    UNKNOWN = "unknown"


class ScopeDecision(str, Enum):
    ALLOW = "allow"
    REVIEW = "review"
    DENY = "deny"


@dataclass(frozen=True, slots=True)
class ScopeDescriptor:
    """A reviewed description for one exact provider scope."""

    provider: str
    scope: str
    label: str
    resource: str
    access: ScopeAccess
    risk: ScopeRisk
    capabilities: tuple[str, ...] = ()
    description: str = ""
    least_privilege_alternative: str = ""
    requires_explicit_consent: bool = False

    def __post_init__(self) -> None:
        provider = normalize_provider(self.provider)
        scope = normalize_scope(self.scope)
        if provider != self.provider or scope != self.scope:
            raise ScopePolicyError("scope descriptor identifiers must be canonical")
        if not self.label.strip() or len(self.label) > 120:
            raise ScopePolicyError("scope descriptor label must contain 1-120 characters")
        if not self.resource.strip() or len(self.resource) > 80:
            raise ScopePolicyError("scope descriptor resource must contain 1-80 characters")
        if len(self.capabilities) > MAX_CAPABILITIES_PER_SCOPE:
            raise ScopePolicyError("scope descriptor has too many capabilities")
        if any(not _valid_capability(item) for item in self.capabilities):
            raise ScopePolicyError("scope descriptor contains an invalid capability")
        if len(self.description) > 500 or len(self.least_privilege_alternative) > MAX_SCOPE_LENGTH:
            raise ScopePolicyError("scope descriptor text exceeds its limit")

    def to_dict(self) -> dict:
        return {
            "provider": self.provider,
            "scope": self.scope,
            "label": self.label,
            "resource": self.resource,
            "access": self.access.value,
            "risk": self.risk.value,
            "capabilities": list(self.capabilities),
            "description": self.description,
            "least_privilege_alternative": self.least_privilege_alternative,
            "requires_explicit_consent": self.requires_explicit_consent,
        }


@dataclass(frozen=True, slots=True)
class ScopeFinding:
    """One scope-level policy finding."""

    scope: str
    access: str
    risk: str
    decision: str
    reason: str
    capabilities: tuple[str, ...] = ()
    suggested_alternative: str = ""

    def to_dict(self) -> dict:
        return {
            "scope": self.scope,
            "access": self.access,
            "risk": self.risk,
            "decision": self.decision,
            "reason": self.reason,
            "capabilities": list(self.capabilities),
            "suggested_alternative": self.suggested_alternative,
        }


@dataclass(frozen=True, slots=True)
class ScopeAssessment:
    """Decision for a complete provider scope grant."""

    provider: str
    decision: ScopeDecision
    risk: ScopeRisk
    requested: tuple[str, ...]
    accepted: tuple[str, ...]
    denied: tuple[str, ...]
    review: tuple[str, ...]
    findings: tuple[ScopeFinding, ...]
    reasons: tuple[str, ...]
    policy_digest: str

    @property
    def allowed(self) -> bool:
        return self.decision is ScopeDecision.ALLOW

    @property
    def requires_review(self) -> bool:
        return self.decision is ScopeDecision.REVIEW

    def to_dict(self) -> dict:
        return {
            "provider": self.provider,
            "decision": self.decision.value,
            "risk": self.risk.value,
            "requested": list(self.requested),
            "accepted": list(self.accepted),
            "denied": list(self.denied),
            "review": list(self.review),
            "findings": [item.to_dict() for item in self.findings],
            "reasons": list(self.reasons),
            "policy_digest": self.policy_digest,
        }


@dataclass(frozen=True, slots=True)
class ScopeDiff:
    """Difference between a currently granted scope set and a proposed set."""

    added: tuple[str, ...]
    removed: tuple[str, ...]
    retained: tuple[str, ...]
    privilege_escalation: tuple[str, ...]
    requires_reconsent: bool

    def to_dict(self) -> dict:
        return {
            "added": list(self.added),
            "removed": list(self.removed),
            "retained": list(self.retained),
            "privilege_escalation": list(self.privilege_escalation),
            "requires_reconsent": self.requires_reconsent,
        }


@dataclass(frozen=True, slots=True)
class ScopeRequirement:
    """Capabilities a VEIO action requires from a provider connection."""

    provider: str
    all_of: tuple[str, ...] = ()
    any_of: tuple[str, ...] = ()
    minimum_access: ScopeAccess = ScopeAccess.READ
    description: str = ""

    def __post_init__(self) -> None:
        if normalize_provider(self.provider) != self.provider:
            raise ScopePolicyError("requirement provider must be canonical")
        if not isinstance(self.minimum_access, ScopeAccess):
            raise ScopePolicyError("minimum_access must be a ScopeAccess value")
        for item in self.all_of + self.any_of:
            if not _valid_capability(item):
                raise ScopePolicyError("requirement contains an invalid capability")
        if len(self.all_of) + len(self.any_of) > 64:
            raise ScopePolicyError("requirement contains too many capabilities")
        if len(self.description) > 300:
            raise ScopePolicyError("requirement description exceeds its limit")


@dataclass(frozen=True, slots=True)
class ScopeRequirementResult:
    allowed: bool
    missing_all: tuple[str, ...]
    missing_any: tuple[str, ...]
    access_satisfied: bool
    missing_access: str
    supporting_scopes: tuple[str, ...]
    requires_approval: bool
    reason: str

    def to_dict(self) -> dict:
        return {
            "allowed": self.allowed,
            "missing_all": list(self.missing_all),
            "missing_any": list(self.missing_any),
            "access_satisfied": self.access_satisfied,
            "missing_access": self.missing_access,
            "supporting_scopes": list(self.supporting_scopes),
            "requires_approval": self.requires_approval,
            "reason": self.reason,
        }


def normalize_provider(provider: object) -> str:
    """Normalize a provider identifier without accepting path-like names."""
    if type(provider) is not str:
        raise ScopePolicyError("provider must be a string")
    value = provider.strip().lower()
    if not _PROVIDER_NAME.fullmatch(value):
        raise ScopePolicyError("provider identifier is invalid")
    return value


def normalize_scope(scope: object) -> str:
    """Normalize one opaque OAuth scope token; do not decode or rewrite its URL."""
    if type(scope) is not str:
        raise ScopePolicyError("scope must be a string")
    value = scope.strip()
    if not value or len(value) > MAX_SCOPE_LENGTH or not _SCOPE_TOKEN.fullmatch(value):
        raise ScopePolicyError("scope token is empty, too long, or contains control characters")
    if value.startswith("*") or value.endswith("*"):
        raise ScopePolicyError("wildcard scopes are not accepted")
    if value != value.lower():
        # OAuth scopes are case-sensitive in some providers. Preserve their
        # original spelling; only whitespace is normalized.
        return value
    return value


def normalize_scopes(scopes: object) -> tuple[str, ...]:
    """Parse a scope string or sequence into unique, ordered, exact tokens."""
    if isinstance(scopes, str):
        if len(scopes) > MAX_SCOPE_TEXT_LENGTH:
            raise ScopePolicyError("scope list exceeds the text limit")
        raw = scopes.split()
    elif isinstance(scopes, (list, tuple, set, frozenset)):
        raw = list(scopes)
    else:
        raise ScopePolicyError("scopes must be a string or a sequence of strings")
    if len(raw) > MAX_SCOPE_COUNT:
        raise ScopePolicyError(f"too many scopes (maximum {MAX_SCOPE_COUNT})")
    result: list[str] = []
    seen: set[str] = set()
    for item in raw:
        token = normalize_scope(item)
        if token not in seen:
            result.append(token)
            seen.add(token)
    return tuple(result)


def _valid_capability(value: object) -> bool:
    return (
        type(value) is str
        and bool(value.strip())
        and len(value) <= 80
        and bool(re.fullmatch(r"[a-z][a-z0-9_.:-]*", value.strip()))
    )


def _digest(provider: str, scopes: Sequence[str], options: Mapping[str, object]) -> str:
    payload = {
        "provider": provider,
        "scopes": list(scopes),
        "options": dict(sorted((str(k), str(v)) for k, v in options.items())),
    }
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _scope_risk_from_name(scope: str) -> tuple[ScopeAccess, ScopeRisk]:
    """Conservative fallback for unknown scopes; this never grants them."""
    value = scope.casefold()
    critical = ("full_access", "fullaccess", "root", "superuser", "owner", "admin")
    destructive = ("delete", "destroy", "purge", "manage", "write", "modify", "send")
    read_hints = ("read", "readonly", "view", "list", "search")
    if any(marker in value for marker in critical):
        return ScopeAccess.ADMIN, ScopeRisk.CRITICAL
    if any(marker in value for marker in destructive):
        return ScopeAccess.WRITE, ScopeRisk.HIGH
    if any(marker in value for marker in read_hints):
        return ScopeAccess.UNKNOWN, ScopeRisk.UNKNOWN
    return ScopeAccess.UNKNOWN, ScopeRisk.UNKNOWN


def _descriptor(
    provider: str,
    scope: str,
    label: str,
    resource: str,
    access: ScopeAccess,
    risk: ScopeRisk,
    capabilities: Sequence[str],
    description: str,
    alternative: str = "",
    consent: bool = False,
) -> ScopeDescriptor:
    return ScopeDescriptor(
        provider=provider,
        scope=scope,
        label=label,
        resource=resource,
        access=access,
        risk=risk,
        capabilities=tuple(capabilities),
        description=description,
        least_privilege_alternative=alternative,
        requires_explicit_consent=consent,
    )


def _default_descriptors() -> tuple[ScopeDescriptor, ...]:
    """Reviewed baseline scope definitions for common VEIO OAuth providers."""
    rows = [
        # Google Workspace: read-only scopes are kept separate per product.
        _descriptor("google", "https://www.googleapis.com/auth/gmail.readonly",
            "Gmail read", "gmail", ScopeAccess.READ, ScopeRisk.LOW,
            ("mail.read", "mail.search"), "Read Gmail messages without sending or changing them."),
        _descriptor("google", "https://www.googleapis.com/auth/gmail.send",
            "Gmail send", "gmail", ScopeAccess.WRITE, ScopeRisk.HIGH,
            ("mail.send",), "Send mail as the connected account.",
            "https://www.googleapis.com/auth/gmail.compose", True),
        _descriptor("google", "https://www.googleapis.com/auth/gmail.compose",
            "Gmail compose", "gmail", ScopeAccess.WRITE, ScopeRisk.MEDIUM,
            ("mail.draft",), "Create and manage drafts without sending messages.", consent=True),
        _descriptor("google", "https://www.googleapis.com/auth/drive.readonly",
            "Drive read", "drive", ScopeAccess.READ, ScopeRisk.LOW,
            ("drive.read", "drive.search"), "Read files and metadata in Drive."),
        _descriptor("google", "https://www.googleapis.com/auth/drive.file",
            "Drive app files", "drive", ScopeAccess.WRITE, ScopeRisk.MEDIUM,
            ("drive.read", "drive.write.app_files"), "Access files created or opened by this app.", consent=True),
        _descriptor("google", "https://www.googleapis.com/auth/drive",
            "Drive full", "drive", ScopeAccess.ADMIN, ScopeRisk.CRITICAL,
            ("drive.read", "drive.write", "drive.delete"), "Manage all Drive files.", "https://www.googleapis.com/auth/drive.file", True),
        _descriptor("google", "https://www.googleapis.com/auth/calendar.readonly",
            "Calendar read", "calendar", ScopeAccess.READ, ScopeRisk.LOW,
            ("calendar.read", "calendar.search"), "Read calendar events."),
        _descriptor("google", "https://www.googleapis.com/auth/calendar.events",
            "Calendar events", "calendar", ScopeAccess.WRITE, ScopeRisk.HIGH,
            ("calendar.read", "calendar.write", "calendar.delete"), "Create, edit and delete calendar events.", consent=True),
        _descriptor("google", "https://www.googleapis.com/auth/documents.readonly",
            "Docs read", "docs", ScopeAccess.READ, ScopeRisk.LOW,
            ("docs.read", "docs.search"), "Read Google documents."),
        _descriptor("google", "https://www.googleapis.com/auth/documents",
            "Docs edit", "docs", ScopeAccess.WRITE, ScopeRisk.HIGH,
            ("docs.read", "docs.write"), "Read and edit Google documents.", consent=True),
        _descriptor("google", "https://www.googleapis.com/auth/spreadsheets.readonly",
            "Sheets read", "sheets", ScopeAccess.READ, ScopeRisk.LOW,
            ("sheets.read", "sheets.search"), "Read spreadsheets."),
        _descriptor("google", "https://www.googleapis.com/auth/spreadsheets",
            "Sheets edit", "sheets", ScopeAccess.WRITE, ScopeRisk.HIGH,
            ("sheets.read", "sheets.write"), "Read and edit spreadsheets.", consent=True),
        _descriptor("google", "https://www.googleapis.com/auth/tasks.readonly",
            "Tasks read", "tasks", ScopeAccess.READ, ScopeRisk.LOW,
            ("tasks.read",), "Read Google Tasks."),
        _descriptor("google", "https://www.googleapis.com/auth/tasks",
            "Tasks edit", "tasks", ScopeAccess.WRITE, ScopeRisk.HIGH,
            ("tasks.read", "tasks.write"), "Manage Google Tasks.", consent=True),
        _descriptor("google", "https://www.googleapis.com/auth/presentations.readonly",
            "Slides read", "slides", ScopeAccess.READ, ScopeRisk.LOW,
            ("slides.read", "slides.search"), "Read Google Slides presentations."),
        _descriptor("google", "https://www.googleapis.com/auth/chat.spaces.readonly",
            "Chat spaces read", "chat", ScopeAccess.READ, ScopeRisk.MEDIUM,
            ("chat.spaces.read",), "Read Google Chat spaces."),
        _descriptor("google", "https://www.googleapis.com/auth/chat.memberships.readonly",
            "Chat memberships read", "chat", ScopeAccess.READ, ScopeRisk.MEDIUM,
            ("chat.memberships.read",), "Read Google Chat memberships."),
        _descriptor("google", "https://www.googleapis.com/auth/chat.messages.readonly",
            "Chat messages read", "chat", ScopeAccess.READ, ScopeRisk.MEDIUM,
            ("chat.messages.read",), "Read Google Chat messages."),
        _descriptor("google", "https://www.googleapis.com/auth/directory.readonly",
            "Directory read", "directory", ScopeAccess.READ, ScopeRisk.HIGH,
            ("directory.read",), "Read organization directory data.", consent=True),
        _descriptor("google", "https://www.googleapis.com/auth/userinfo.profile",
            "Profile read", "identity", ScopeAccess.READ, ScopeRisk.LOW,
            ("identity.profile",), "Read basic Google profile information."),
        _descriptor("google", "https://www.googleapis.com/auth/contacts.readonly",
            "Contacts read", "contacts", ScopeAccess.READ, ScopeRisk.MEDIUM,
            ("contacts.read", "contacts.search"), "Read contacts and basic profile information."),
        _descriptor("google", "https://www.googleapis.com/auth/userinfo.email",
            "Email identity", "identity", ScopeAccess.READ, ScopeRisk.LOW,
            ("identity.email",), "Read the account email address."),
        # Microsoft Graph.
        _descriptor("microsoft", "User.Read",
            "Basic profile", "identity", ScopeAccess.READ, ScopeRisk.LOW,
            ("identity.profile",), "Read basic profile information."),
        _descriptor("microsoft", "Mail.Read",
            "Mail read", "mail", ScopeAccess.READ, ScopeRisk.MEDIUM,
            ("mail.read", "mail.search"), "Read mailbox messages."),
        _descriptor("microsoft", "Mail.ReadWrite",
            "Mail edit", "mail", ScopeAccess.WRITE, ScopeRisk.HIGH,
            ("mail.read", "mail.write", "mail.delete"), "Read and change mailbox messages.", "Mail.Read", True),
        _descriptor("microsoft", "Mail.Send",
            "Mail send", "mail", ScopeAccess.WRITE, ScopeRisk.HIGH,
            ("mail.send",), "Send messages as the user.", consent=True),
        _descriptor("microsoft", "Calendars.Read",
            "Calendar read", "calendar", ScopeAccess.READ, ScopeRisk.LOW,
            ("calendar.read",), "Read calendar events."),
        _descriptor("microsoft", "Calendars.ReadWrite",
            "Calendar edit", "calendar", ScopeAccess.WRITE, ScopeRisk.HIGH,
            ("calendar.read", "calendar.write", "calendar.delete"), "Change calendar events.", "Calendars.Read", True),
        _descriptor("microsoft", "Files.Read",
            "Files read", "files", ScopeAccess.READ, ScopeRisk.LOW,
            ("files.read",), "Read files accessible to the user."),
        _descriptor("microsoft", "Files.ReadWrite",
            "Files edit", "files", ScopeAccess.WRITE, ScopeRisk.HIGH,
            ("files.read", "files.write"), "Change files accessible to the user.", "Files.Read", True),
        _descriptor("microsoft", "Files.Read.All",
            "All files read", "files", ScopeAccess.READ, ScopeRisk.HIGH,
            ("files.read",), "Read all files across the organization.", consent=True),
        _descriptor("microsoft", "Directory.Read.All",
            "Directory read", "directory", ScopeAccess.READ, ScopeRisk.HIGH,
            ("directory.read",), "Read organization directory data.", consent=True),
        _descriptor("microsoft", "Directory.ReadWrite.All",
            "Directory administration", "directory", ScopeAccess.ADMIN, ScopeRisk.CRITICAL,
            ("directory.read", "directory.write", "directory.delete"), "Manage directory objects.", consent=True),
        # GitHub.
        _descriptor("github", "read:user",
            "Profile read", "identity", ScopeAccess.READ, ScopeRisk.LOW,
            ("identity.profile",), "Read the public profile."),
        _descriptor("github", "user:email",
            "Email read", "identity", ScopeAccess.READ, ScopeRisk.MEDIUM,
            ("identity.email",), "Read account email addresses."),
        _descriptor("github", "repo:status",
            "Repository status", "repositories", ScopeAccess.READ, ScopeRisk.LOW,
            ("repo.status.read",), "Read commit status for public and private repositories."),
        _descriptor("github", "public_repo",
            "Public repositories", "repositories", ScopeAccess.WRITE, ScopeRisk.MEDIUM,
            ("repo.public.read", "repo.public.write"), "Read and write public repositories.", consent=True),
        _descriptor("github", "repo",
            "All repositories", "repositories", ScopeAccess.WRITE, ScopeRisk.HIGH,
            ("repo.read", "repo.write", "repo.webhook"), "Read and write private and public repositories.", "public_repo", True),
        _descriptor("github", "delete_repo",
            "Delete repositories", "repositories", ScopeAccess.ADMIN, ScopeRisk.CRITICAL,
            ("repo.delete",), "Delete repositories owned by the user.", consent=True),
        _descriptor("github", "admin:org",
            "Organization administration", "organizations", ScopeAccess.ADMIN, ScopeRisk.CRITICAL,
            ("org.read", "org.write", "org.admin"), "Manage organization resources.", consent=True),
        # Slack.
        _descriptor("slack", "users:read",
            "User directory read", "identity", ScopeAccess.READ, ScopeRisk.MEDIUM,
            ("identity.profile", "users.read"), "Read workspace user profiles."),
        _descriptor("slack", "channels:history",
            "Channel history", "channels", ScopeAccess.READ, ScopeRisk.MEDIUM,
            ("channels.read", "messages.read"), "Read messages in channels the app can access."),
        _descriptor("slack", "channels:read",
            "Channel metadata", "channels", ScopeAccess.READ, ScopeRisk.LOW,
            ("channels.list", "channels.read"), "Read channel metadata."),
        _descriptor("slack", "chat:write",
            "Send messages", "messages", ScopeAccess.WRITE, ScopeRisk.HIGH,
            ("messages.send",), "Send messages to Slack conversations.", consent=True),
        _descriptor("slack", "files:read",
            "Files read", "files", ScopeAccess.READ, ScopeRisk.MEDIUM,
            ("files.read",), "Read files shared in the workspace."),
        _descriptor("slack", "files:write",
            "Files write", "files", ScopeAccess.WRITE, ScopeRisk.HIGH,
            ("files.write", "files.delete"), "Upload and manage workspace files.", consent=True),
        _descriptor("slack", "admin",
            "Workspace admin", "workspace", ScopeAccess.ADMIN, ScopeRisk.CRITICAL,
            ("workspace.admin",), "Administrative access to the workspace.", consent=True),
        # Notion.
        _descriptor("notion", "read_content",
            "Read content", "workspace", ScopeAccess.READ, ScopeRisk.MEDIUM,
            ("notion.read", "notion.search"), "Read pages and databases shared with the integration."),
        _descriptor("notion", "update_content",
            "Update content", "workspace", ScopeAccess.WRITE, ScopeRisk.HIGH,
            ("notion.read", "notion.write"), "Update pages and databases.", consent=True),
        _descriptor("notion", "insert_content",
            "Insert content", "workspace", ScopeAccess.WRITE, ScopeRisk.MEDIUM,
            ("notion.create",), "Create pages and database entries.", consent=True),
        _descriptor("notion", "delete_content",
            "Delete content", "workspace", ScopeAccess.ADMIN, ScopeRisk.CRITICAL,
            ("notion.delete",), "Delete shared pages and content.", consent=True),
        # Linear and Atlassian.
        _descriptor("linear", "read",
            "Read issues", "issues", ScopeAccess.READ, ScopeRisk.LOW,
            ("issues.read", "projects.read"), "Read issues, projects and teams."),
        _descriptor("linear", "write",
            "Write issues", "issues", ScopeAccess.WRITE, ScopeRisk.HIGH,
            ("issues.read", "issues.write"), "Create and update issues.", "read", True),
        _descriptor("atlassian", "read:jira-work",
            "Jira read", "jira", ScopeAccess.READ, ScopeRisk.MEDIUM,
            ("jira.read",), "Read Jira issues and projects."),
        _descriptor("atlassian", "write:jira-work",
            "Jira write", "jira", ScopeAccess.WRITE, ScopeRisk.HIGH,
            ("jira.read", "jira.write"), "Create and update Jira work items.", "read:jira-work", True),
        _descriptor("atlassian", "manage:jira-project",
            "Jira project admin", "jira", ScopeAccess.ADMIN, ScopeRisk.CRITICAL,
            ("jira.admin",), "Manage Jira project configuration.", consent=True),
        # Generic OAuth and OpenID.
        _descriptor("openid", "openid",
            "OpenID identity", "identity", ScopeAccess.READ, ScopeRisk.LOW,
            ("identity.subject",), "Read the authenticated subject identifier."),
        _descriptor("openid", "profile",
            "Profile identity", "identity", ScopeAccess.READ, ScopeRisk.LOW,
            ("identity.profile",), "Read basic profile claims."),
        _descriptor("openid", "email",
            "Email identity", "identity", ScopeAccess.READ, ScopeRisk.LOW,
            ("identity.email",), "Read the email identity claim."),
        _descriptor("openid", "offline_access",
            "Refresh session", "session", ScopeAccess.WRITE, ScopeRisk.MEDIUM,
            ("session.refresh",), "Allow the provider to issue refresh tokens.", consent=True),
    ]
    return tuple(rows)


class ScopeCatalog:
    """Exact-match scope catalogue; provider aliases never broaden a grant."""

    def __init__(self, descriptors: Iterable[ScopeDescriptor] | None = None):
        self._rows: dict[tuple[str, str], ScopeDescriptor] = {}
        for item in descriptors if descriptors is not None else _default_descriptors():
            self.register(item)

    def register(self, descriptor: ScopeDescriptor, *, replace: bool = False) -> None:
        if not isinstance(descriptor, ScopeDescriptor):
            raise ScopePolicyError("catalog entries must be ScopeDescriptor instances")
        key = (descriptor.provider, descriptor.scope)
        if key in self._rows and not replace:
            raise ScopePolicyError("duplicate scope descriptor")
        if len(self._rows) >= MAX_POLICY_RULES and key not in self._rows:
            raise ScopePolicyError("scope catalogue capacity reached")
        self._rows[key] = descriptor

    def get(self, provider: str, scope: str) -> ScopeDescriptor | None:
        return self._rows.get((normalize_provider(provider), normalize_scope(scope)))

    def list(self, provider: str = "") -> tuple[ScopeDescriptor, ...]:
        selected = normalize_provider(provider) if provider else ""
        rows = [
            row for (vendor, _), row in self._rows.items()
            if not selected or vendor == selected
        ]
        return tuple(sorted(rows, key=lambda row: (row.provider, row.resource, row.scope)))

    def providers(self) -> tuple[str, ...]:
        return tuple(sorted({provider for provider, _ in self._rows}))

    def capabilities(self, provider: str, scopes: Sequence[str]) -> frozenset[str]:
        result: set[str] = set()
        for scope in normalize_scopes(scopes):
            descriptor = self.get(provider, scope)
            if descriptor is not None:
                result.update(descriptor.capabilities)
        return frozenset(result)

    def fingerprint(self) -> str:
        data = [item.to_dict() for item in self.list()]
        raw = json.dumps(data, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class ConnectionScopePolicy:
    """Least-privilege evaluator for user-consented OAuth scope sets."""

    def __init__(
        self,
        catalog: ScopeCatalog | None = None,
        *,
        allow_write_by_default: bool = False,
        allow_admin_by_default: bool = False,
        unknown_scope_decision: ScopeDecision = ScopeDecision.REVIEW,
        max_risk: ScopeRisk = ScopeRisk.MEDIUM,
    ):
        if not isinstance(unknown_scope_decision, ScopeDecision):
            raise ScopePolicyError("unknown_scope_decision must be a ScopeDecision")
        if not isinstance(max_risk, ScopeRisk):
            raise ScopePolicyError("max_risk must be a ScopeRisk")
        self.catalog = catalog or ScopeCatalog()
        self.allow_write_by_default = bool(allow_write_by_default)
        self.allow_admin_by_default = bool(allow_admin_by_default)
        self.unknown_scope_decision = unknown_scope_decision
        self.max_risk = max_risk

    def _descriptor_or_unknown(self, provider: str, scope: str) -> ScopeDescriptor:
        descriptor = self.catalog.get(provider, scope)
        if descriptor is not None:
            return descriptor
        access, risk = _scope_risk_from_name(scope)
        return ScopeDescriptor(
            provider=provider,
            scope=scope,
            label="Uncatalogued provider scope",
            resource="unknown",
            access=access,
            risk=risk,
            capabilities=(),
            description="This exact scope is not present in VEIO's reviewed catalogue.",
            requires_explicit_consent=True,
        )

    @staticmethod
    def _risk_rank(risk: ScopeRisk) -> int:
        return {
            ScopeRisk.LOW: 0,
            ScopeRisk.MEDIUM: 1,
            ScopeRisk.HIGH: 2,
            ScopeRisk.CRITICAL: 3,
            ScopeRisk.UNKNOWN: 4,
        }[risk]

    def assess(
        self,
        provider: str,
        scopes: object,
        *,
        allow_write: bool | None = None,
        allow_admin: bool | None = None,
        privacy_mode: bool = False,
        provider_is_trusted: bool = True,
        max_risk: ScopeRisk | None = None,
    ) -> ScopeAssessment:
        """Assess the exact consent request without contacting the provider."""
        vendor = normalize_provider(provider)
        requested = normalize_scopes(scopes)
        write_ok = self.allow_write_by_default if allow_write is None else bool(allow_write)
        admin_ok = self.allow_admin_by_default if allow_admin is None else bool(allow_admin)
        risk_limit = max_risk or self.max_risk
        if not isinstance(risk_limit, ScopeRisk):
            raise ScopePolicyError("max_risk must be a ScopeRisk")
        options = {
            "write": write_ok,
            "admin": admin_ok,
            "privacy": bool(privacy_mode),
            "trusted": bool(provider_is_trusted),
            "risk_limit": risk_limit.value,
            "unknown_policy": self.unknown_scope_decision.value,
            "catalog": self.catalog.fingerprint(),
        }
        findings: list[ScopeFinding] = []
        accepted: list[str] = []
        denied: list[str] = []
        review: list[str] = []
        reasons: list[str] = []
        max_observed = ScopeRisk.LOW

        if privacy_mode:
            reasons.append("Privacy mode blocks cloud OAuth connections.")
        if not provider_is_trusted:
            reasons.append("The provider has not been reviewed as trusted.")

        for scope in requested:
            descriptor = self._descriptor_or_unknown(vendor, scope)
            if self._risk_rank(descriptor.risk) > self._risk_rank(max_observed):
                max_observed = descriptor.risk
            decision = ScopeDecision.ALLOW
            reason = "Reviewed scope within the configured risk limit."

            if privacy_mode:
                decision = ScopeDecision.DENY
                reason = "Cloud access is disabled while privacy mode is active."
            elif not provider_is_trusted:
                decision = ScopeDecision.DENY
                reason = "Provider trust has not been established."
            elif descriptor.access is ScopeAccess.ADMIN and not admin_ok:
                decision = ScopeDecision.DENY
                reason = "Administrative scopes are disabled by policy."
            elif descriptor.risk is ScopeRisk.UNKNOWN:
                decision = self.unknown_scope_decision
                reason = "Unknown scopes require manual review."
            elif self._risk_rank(descriptor.risk) > self._risk_rank(risk_limit):
                decision = ScopeDecision.REVIEW
                reason = "Scope risk exceeds the configured automatic-approval limit."
            elif descriptor.access is ScopeAccess.WRITE and not write_ok:
                decision = ScopeDecision.REVIEW
                reason = "Write access requires a separate user decision."
            elif descriptor.requires_explicit_consent:
                decision = ScopeDecision.REVIEW
                reason = "This scope requires explicit consent even when otherwise allowed."

            if decision is ScopeDecision.ALLOW:
                accepted.append(scope)
            elif decision is ScopeDecision.DENY:
                denied.append(scope)
                reasons.append(f"{scope}: {reason}")
            else:
                review.append(scope)
                reasons.append(f"{scope}: {reason}")

            findings.append(ScopeFinding(
                scope=scope,
                access=descriptor.access.value,
                risk=descriptor.risk.value,
                decision=decision.value,
                reason=reason,
                capabilities=descriptor.capabilities,
                suggested_alternative=descriptor.least_privilege_alternative,
            ))

        if denied:
            overall = ScopeDecision.DENY
        elif review:
            overall = ScopeDecision.REVIEW
        else:
            overall = ScopeDecision.ALLOW

        # An empty scope grant is not a connection authorization.
        if not requested:
            overall = ScopeDecision.DENY
            reasons.append("No OAuth scopes were supplied.")

        return ScopeAssessment(
            provider=vendor,
            decision=overall,
            risk=max_observed,
            requested=requested,
            accepted=tuple(accepted),
            denied=tuple(denied),
            review=tuple(review),
            findings=tuple(findings),
            reasons=tuple(reasons),
            policy_digest=_digest(vendor, requested, options),
        )

    def compare(
        self,
        provider: str,
        granted: object,
        proposed: object,
    ) -> ScopeDiff:
        """Detect added/removed scopes and any privilege escalation."""
        vendor = normalize_provider(provider)
        old = normalize_scopes(granted)
        new = normalize_scopes(proposed)
        old_set = set(old)
        new_set = set(new)
        added = tuple(scope for scope in new if scope not in old_set)
        removed = tuple(scope for scope in old if scope not in new_set)
        retained = tuple(scope for scope in old if scope in new_set)
        escalation: list[str] = []
        for scope in added:
            new_descriptor = self._descriptor_or_unknown(vendor, scope)
            if new_descriptor.access in (ScopeAccess.WRITE, ScopeAccess.ADMIN, ScopeAccess.UNKNOWN):
                escalation.append(scope)
        return ScopeDiff(
            added=added,
            removed=removed,
            retained=retained,
            privilege_escalation=tuple(escalation),
            requires_reconsent=bool(added),
        )

    def check_requirement(
        self,
        provider: str,
        granted_scopes: object,
        requirement: ScopeRequirement,
        *,
        approval_available: bool = False,
    ) -> ScopeRequirementResult:
        """Check whether an existing grant can support a requested action."""
        vendor = normalize_provider(provider)
        if requirement.provider != vendor:
            raise ScopePolicyError("requirement provider does not match connection provider")
        granted = normalize_scopes(granted_scopes)
        capabilities = self.catalog.capabilities(vendor, granted)
        missing_all = tuple(item for item in requirement.all_of if item not in capabilities)
        missing_any = tuple(
            item for item in requirement.any_of
            if not any(cap.endswith(item) or cap == item for cap in capabilities)
        )
        supporting = tuple(
            scope for scope in granted
            if (
                descriptor := self.catalog.get(vendor, scope)
            ) is not None
            and any(
                cap in requirement.all_of or cap in requirement.any_of
                for cap in descriptor.capabilities
            )
        )
        access_rank = {
            ScopeAccess.UNKNOWN: -1,
            ScopeAccess.READ: 0,
            ScopeAccess.WRITE: 1,
            ScopeAccess.ADMIN: 2,
        }
        granted_rank = max(
            (
                access_rank[descriptor.access]
                for scope in granted
                if (descriptor := self.catalog.get(vendor, scope)) is not None
            ),
            default=-1,
        )
        access_satisfied = granted_rank >= access_rank[requirement.minimum_access]
        missing_access = "" if access_satisfied else requirement.minimum_access.value
        requires_approval = (
            access_satisfied
            and requirement.minimum_access in (ScopeAccess.WRITE, ScopeAccess.ADMIN)
            and not approval_available
        )
        allowed = (
            not missing_all
            and (not requirement.any_of or len(missing_any) < len(requirement.any_of))
            and access_satisfied
        )
        if not access_satisfied:
            reason = f"The connection does not provide {requirement.minimum_access.value} access."
        elif not allowed:
            reason = "The connection does not hold all required capabilities."
        elif requires_approval:
            reason = "The granted scopes support the action, but a separate approval is still required."
        else:
            reason = "The current connection grant supports the action."
        return ScopeRequirementResult(
            allowed=allowed,
            missing_all=missing_all,
            missing_any=missing_any,
            access_satisfied=access_satisfied,
            missing_access=missing_access,
            supporting_scopes=supporting,
            requires_approval=requires_approval,
            reason=reason,
        )

    def least_privilege_plan(
        self,
        provider: str,
        requested: object,
        required_capabilities: Iterable[str],
    ) -> dict:
        """Recommend the smallest reviewed scope set that covers the requirements."""
        vendor = normalize_provider(provider)
        scopes = normalize_scopes(requested)
        required = tuple(dict.fromkeys(required_capabilities))
        if len(required) > 128 or any(not _valid_capability(item) for item in required):
            raise ScopePolicyError("required capabilities are invalid or exceed the limit")
        covering: dict[str, list[str]] = {capability: [] for capability in required}
        descriptors = [
            descriptor for descriptor in self.catalog.list(vendor)
            if descriptor.access in (ScopeAccess.READ, ScopeAccess.WRITE)
        ]
        for capability in required:
            for descriptor in descriptors:
                if capability in descriptor.capabilities:
                    covering[capability].append(descriptor.scope)
        missing = tuple(capability for capability, rows in covering.items() if not rows)
        # Deterministic greedy cover: choose the scope that satisfies the most
        # still-uncovered capabilities, then lexical order for repeatability.
        uncovered = set(required) - set(missing)
        selected: list[str] = []
        while uncovered:
            candidates = [
                (sum(1 for cap in descriptor.capabilities if cap in uncovered), descriptor.scope)
                for descriptor in descriptors
            ]
            candidates = [row for row in candidates if row[0] > 0]
            if not candidates:
                break
            candidates.sort(key=lambda row: (-row[0], row[1]))
            chosen = candidates[0][1]
            selected.append(chosen)
            descriptor = self.catalog.get(vendor, chosen)
            uncovered.difference_update(descriptor.capabilities if descriptor else ())
        excess = tuple(scope for scope in scopes if scope not in set(selected))
        return {
            "provider": vendor,
            "required_capabilities": list(required),
            "recommended_scopes": selected,
            "missing_capabilities": list(missing),
            "additional_unmapped_capabilities": sorted(uncovered),
            "excess_requested_scopes": list(excess),
            "requires_user_choice": bool(missing or excess),
        }

    def explain(self, provider: str, scopes: object) -> dict:
        """Return a compact, UI-ready explanation of an OAuth scope set."""
        assessment = self.assess(provider, scopes)
        grouped: dict[str, list[str]] = {}
        for finding in assessment.findings:
            grouped.setdefault(finding.access, []).append(finding.scope)
        return {
            **assessment.to_dict(),
            "by_access": grouped,
            "summary": (
                "Approved automatically" if assessment.decision is ScopeDecision.ALLOW
                else "User review required" if assessment.decision is ScopeDecision.REVIEW
                else "Blocked by policy"
            ),
        }


__all__ = [
    "ConnectionScopePolicy",
    "ScopeAccess",
    "ScopeAssessment",
    "ScopeCatalog",
    "ScopeDecision",
    "ScopeDescriptor",
    "ScopeDiff",
    "ScopeFinding",
    "ScopePolicyError",
    "ScopeRequirement",
    "ScopeRequirementResult",
    "ScopeRisk",
    "normalize_provider",
    "normalize_scope",
    "normalize_scopes",
]
