# -*- coding: utf-8 -*-
"""Curated provider manifests for VEIO's first-party and documented MCP apps.

The catalog describes public endpoints and auth requirements. It never stores
account credentials, OAuth tokens, tenant IDs, or user-created connection URLs.
Only reviewed, official endpoints are seeded automatically; third-party MCP
servers remain user-defined and still require VEIO's central network approval.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from modules.integration.provider_registry import (
    EndpointKind,
    ProviderAuthMode,
    ProviderEndpoint,
    ProviderFeature,
    ProviderManifest,
    ProviderRegistry,
    ProviderRegistryError,
    ProviderRisk,
    ProviderTrust,
)


@dataclass(frozen=True, slots=True)
class ProviderCatalogReport:
    """Public provider-catalog coverage and drift report."""

    builtin_count: int
    registered_count: int
    missing_ids: tuple[str, ...]
    changed_ids: tuple[str, ...]
    additional_ids: tuple[str, ...]
    reviewed_count: int
    user_defined_count: int

    def to_dict(self) -> dict:
        return {
            "builtin_count": self.builtin_count,
            "registered_count": self.registered_count,
            "missing_ids": list(self.missing_ids),
            "changed_ids": list(self.changed_ids),
            "additional_ids": list(self.additional_ids),
            "reviewed_count": self.reviewed_count,
            "user_defined_count": self.user_defined_count,
        }


def _mcp_endpoint(key: str, url: str, label: str) -> ProviderEndpoint:
    return ProviderEndpoint(
        key=key,
        url=url,
        kind=EndpointKind.MCP,
        label=label,
        allow_local_http=False,
        timeout_seconds=20.0,
    )


def _manifest(
    provider_id: str,
    display_name: str,
    category: str,
    auth_mode: ProviderAuthMode,
    risk: ProviderRisk,
    endpoints: tuple[ProviderEndpoint, ...],
    *,
    aliases: tuple[str, ...] = (),
    features: tuple[ProviderFeature, ...] = (),
    scopes: tuple[str, ...] = (),
    docs: str,
    homepage: str,
    description: str,
    metadata: tuple[tuple[str, str], ...] = (),
) -> ProviderManifest:
    return ProviderManifest(
        provider_id=provider_id,
        display_name=display_name,
        category=category,
        auth_mode=auth_mode,
        trust=ProviderTrust.REVIEWED,
        risk=risk,
        endpoints=endpoints,
        aliases=aliases,
        features=features,
        scopes=scopes,
        actions=(),
        description=description,
        documentation_url=docs,
        homepage_url=homepage,
        enabled=True,
        requires_explicit_consent=True,
        version=1,
        metadata=metadata,
    )


def builtin_provider_manifests() -> tuple[ProviderManifest, ...]:
    """Return immutable, source-attributed manifests for known VEIO connectors."""
    read = ProviderFeature.READ
    search = ProviderFeature.SEARCH
    files = ProviderFeature.FILES
    calendar = ProviderFeature.CALENDAR
    messaging = ProviderFeature.MESSAGING
    projects = ProviderFeature.PROJECTS
    oauth = ProviderFeature.OAUTH
    mcp = ProviderFeature.MCP

    google_scopes = (
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/drive.readonly",
        "https://www.googleapis.com/auth/calendar.readonly",
        "https://www.googleapis.com/auth/documents.readonly",
        "https://www.googleapis.com/auth/spreadsheets.readonly",
        "https://www.googleapis.com/auth/tasks.readonly",
        "https://www.googleapis.com/auth/presentations.readonly",
        "https://www.googleapis.com/auth/chat.spaces.readonly",
        "https://www.googleapis.com/auth/chat.memberships.readonly",
        "https://www.googleapis.com/auth/chat.messages.readonly",
        "https://www.googleapis.com/auth/contacts.readonly",
        "https://www.googleapis.com/auth/directory.readonly",
        "https://www.googleapis.com/auth/userinfo.profile",
    )
    google_endpoints = (
        _mcp_endpoint("gmail", "https://gmailmcp.googleapis.com/mcp/v1self", "Gmail MCP"),
        _mcp_endpoint("drive", "https://drivemcp.googleapis.com/mcp/v1self", "Drive MCP"),
        _mcp_endpoint("calendar", "https://calendarmcp.googleapis.com/mcp/v1self", "Calendar MCP"),
        _mcp_endpoint("docs", "https://docsmcp.googleapis.com/mcp/v1self", "Docs MCP"),
        _mcp_endpoint("sheets", "https://sheetsmcp.googleapis.com/mcp/v1self", "Sheets MCP"),
        _mcp_endpoint("tasks", "https://tasksmcp.googleapis.com/mcp/v1self", "Tasks MCP"),
        _mcp_endpoint("slides", "https://slidesmcp.googleapis.com/mcp/v1self", "Slides MCP"),
        _mcp_endpoint("chat", "https://chatmcp.googleapis.com/mcp/v1self", "Chat MCP"),
        _mcp_endpoint("people", "https://people.googleapis.com/mcp/v1", "People MCP"),
    )

    return (
        _manifest(
            "mcp", "Model Context Protocol", "protocol",
            ProviderAuthMode.MCP_OAUTH, ProviderRisk.MEDIUM, (),
            aliases=("model_context_protocol",),
            features=(mcp, oauth),
            docs="https://modelcontextprotocol.io/specification/2025-11-25",
            homepage="https://modelcontextprotocol.io/",
            description=(
                "VEIO's reviewed MCP protocol adapter. This entry describes the "
                "transport protocol only, not the trustworthiness of every remote server."
            ),
            metadata=(
                ("trust_boundary", "protocol_only"),
                ("remote_server_consent", "required"),
            ),
        ),
        _manifest(
            "google", "Google Workspace", "productivity",
            ProviderAuthMode.MCP_OAUTH, ProviderRisk.MEDIUM, google_endpoints,
            aliases=("google_workspace", "gworkspace"),
            features=(read, search, files, calendar, messaging, oauth, mcp),
            scopes=google_scopes,
            docs="https://developers.google.com/workspace/guides/configure-mcp-servers",
            homepage="https://workspace.google.com/",
            description=(
                "Official Google Workspace MCP endpoints for Gmail, Drive, Calendar, "
                "Docs, Sheets, Tasks, Slides, Chat and People. Static OAuth client "
                "configuration is shared across the Google Workspace card family."
            ),
            metadata=(
                ("endpoint_family", "google_workspace_mcp"),
                ("default_access", "read_only"),
                ("client_registration", "static_desktop_oauth"),
            ),
        ),
        _manifest(
            "slack", "Slack", "communication",
            ProviderAuthMode.MCP_OAUTH, ProviderRisk.HIGH,
            (_mcp_endpoint("mcp", "https://mcp.slack.com/mcp", "Slack MCP"),),
            features=(read, search, messaging, oauth, mcp),
            docs="https://docs.slack.dev/ai/slack-mcp-server/",
            homepage="https://slack.com/",
            description=(
                "Official Slack MCP server. VEIO requires a separately registered "
                "Slack app and an explicit workspace consent decision."
            ),
            metadata=(
                ("client_registration", "workspace_app_required"),
                ("workspace_admin_consent", "may_be_required"),
            ),
        ),
        _manifest(
            "notion", "Notion", "productivity",
            ProviderAuthMode.MCP_OAUTH, ProviderRisk.HIGH,
            (_mcp_endpoint("mcp", "https://mcp.notion.com/mcp", "Notion MCP"),),
            features=(read, search, files, projects, oauth, mcp),
            docs="https://developers.notion.com/docs/mcp",
            homepage="https://www.notion.com/",
            description=(
                "Official Notion MCP endpoint. The user chooses which pages and "
                "databases are shared; action-level writes remain gated by VEIO."
            ),
            metadata=(
                ("client_registration", "dynamic"),
                ("content_sharing", "user_selected"),
            ),
        ),
        _manifest(
            "linear", "Linear", "project_management",
            ProviderAuthMode.MCP_OAUTH, ProviderRisk.LOW,
            (_mcp_endpoint("readonly", "https://mcp.linear.app/mcp/readonly", "Linear read-only MCP"),),
            features=(read, search, projects, oauth, mcp),
            docs="https://linear.app/docs/mcp",
            homepage="https://linear.app/",
            description=(
                "Official Linear read-only MCP endpoint. Write operations are not "
                "available through this endpoint."
            ),
            metadata=(
                ("default_access", "read_only"),
                ("client_registration", "dynamic"),
            ),
        ),
        _manifest(
            "atlassian", "Atlassian Rovo", "work",
            ProviderAuthMode.MCP_OAUTH, ProviderRisk.HIGH,
            (_mcp_endpoint("mcp", "https://mcp.atlassian.com/v2/mcp", "Atlassian Rovo MCP"),),
            aliases=("atlassian_rovo", "rovo"),
            features=(read, search, files, projects, oauth, mcp),
            docs="https://developer.atlassian.com/cloud/rovo-mcp/",
            homepage="https://www.atlassian.com/",
            description=(
                "Official Atlassian Rovo MCP endpoint. Available tools depend on "
                "the user's Atlassian account and site permissions."
            ),
            metadata=(
                ("client_registration", "dynamic"),
                ("site_permissions", "provider_enforced"),
            ),
        ),
        _manifest(
            "asana", "Asana", "project_management",
            ProviderAuthMode.MCP_OAUTH, ProviderRisk.HIGH,
            (_mcp_endpoint("mcp", "https://mcp.asana.com/v2/mcp", "Asana MCP V2"),),
            features=(read, search, projects, oauth, mcp),
            docs="https://developers.asana.com/docs/integrating-with-asanas-mcp-server",
            homepage="https://asana.com/",
            description=(
                "Official Asana MCP V2 endpoint. Requires a registered MCP app; "
                "the server advertises resource metadata and does not use DCR."
            ),
            metadata=(
                ("client_registration", "static_app"),
                ("protected_resource_metadata", "supported"),
            ),
        ),
        _manifest(
            "github", "GitHub", "development",
            ProviderAuthMode.API_KEY, ProviderRisk.MEDIUM, (),
            aliases=("gh",),
            features=(read, search, projects),
            docs="https://docs.github.com/en/rest",
            homepage="https://github.com/",
            description=(
                "VEIO's current GitHub integration uses a user-supplied fine-grained "
                "token. The supported configuration is read-only; PR merges and writes "
                "must use a separately approved action path."
            ),
            metadata=(
                ("auth_scheme", "fine_grained_personal_access_token"),
                ("default_access", "read_only"),
            ),
        ),
    )


def build_builtin_provider_registry(
    extra: Iterable[ProviderManifest] = (),
) -> ProviderRegistry:
    """Create a fresh registry seeded with the curated provider manifests."""
    additional = tuple(extra)
    if any(not isinstance(item, ProviderManifest) for item in additional):
        raise ProviderRegistryError("extra catalog entries must be ProviderManifest instances")
    rows = builtin_provider_manifests() + additional
    if len({item.provider_id for item in rows}) != len(rows):
        raise ProviderRegistryError("extra provider entries duplicate a built-in provider id")
    try:
        return ProviderRegistry(rows)
    except ProviderRegistryError:
        raise


def compare_provider_catalog(registry: ProviderRegistry) -> ProviderCatalogReport:
    """Report missing, altered and additional provider IDs without mutation."""
    if not isinstance(registry, ProviderRegistry):
        raise ProviderRegistryError("registry must be a ProviderRegistry")
    builtins = {item.provider_id: item for item in builtin_provider_manifests()}
    current = {item.provider_id: item for item in registry.list()}
    missing = tuple(sorted(set(builtins) - set(current)))
    changed = tuple(sorted(
        key for key in set(builtins) & set(current)
        if builtins[key].to_dict() != current[key].to_dict()
    ))
    additional = tuple(sorted(set(current) - set(builtins)))
    rows = tuple(current.values())
    return ProviderCatalogReport(
        builtin_count=len(builtins),
        registered_count=len(current),
        missing_ids=missing,
        changed_ids=changed,
        additional_ids=additional,
        reviewed_count=sum(item.trust is ProviderTrust.REVIEWED for item in rows),
        user_defined_count=sum(item.trust is ProviderTrust.USER_DEFINED for item in rows),
    )


__all__ = [
    "ProviderCatalogReport",
    "build_builtin_provider_registry",
    "builtin_provider_manifests",
    "compare_provider_catalog",
]
