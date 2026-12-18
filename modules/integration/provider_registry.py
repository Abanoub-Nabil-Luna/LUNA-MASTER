# -*- coding: utf-8 -*-
"""Typed, immutable-by-snapshot registry for VEIO integration providers.

The registry describes providers and endpoints only. It never creates a
network client, launches OAuth, resolves DNS, or invokes remote actions.
Remote actions stay behind the existing IntegrationHub and central approval
gate. HTTP is accepted only for explicitly local endpoints.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import re
import threading
from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable, Mapping
from urllib.parse import urlsplit, urlunsplit

from modules.integration.connection_policy import normalize_scopes
from modules.foundation.outbound_guard import find_outbound_secrets


MAX_PROVIDERS = 500
MAX_ENDPOINTS_PER_PROVIDER = 30
MAX_ALIASES_PER_PROVIDER = 20
MAX_ACTIONS_PER_PROVIDER = 200
MAX_CATALOG_TEXT = 4000
MAX_DOCUMENT_BYTES = 2 * 1024 * 1024
MAX_PROVIDER_ID_LENGTH = 48
MAX_ENDPOINT_LABEL = 80
_SENSITIVE_METADATA_MARKERS = ("token", "secret", "password", "credential", "authorization", "api_key")

# token_type مفتاح OAuth قياسي غير سري (قيمته نوع الرمز مثل "Bearer")؛ يُسمح به صراحة
# بينما يظل أي مفتاح آخر يحتوي كلمات الاعتماد محظورًا (fail-closed).
_SAFE_METADATA_KEYS = frozenset({"token_type"})

_PROVIDER_ID = re.compile(r"^[a-z][a-z0-9_.-]{0,47}$")
_CAPABILITY_ID = re.compile(r"^[a-z][a-z0-9_.:-]{0,79}$")
_LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


class ProviderRegistryError(ValueError):
    """Invalid or conflicting provider metadata."""


class ProviderAuthMode(str, Enum):
    NONE = "none"
    API_KEY = "api_key"
    OAUTH = "oauth"
    OAUTH_PKCE = "oauth_pkce"
    DEVICE_CODE = "device_code"
    MCP_OAUTH = "mcp_oauth"
    CUSTOM = "custom"


class ProviderTrust(str, Enum):
    REVIEWED = "reviewed"
    COMMUNITY = "community"
    USER_DEFINED = "user_defined"
    RESTRICTED = "restricted"
    UNKNOWN = "unknown"


class ProviderRisk(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


class EndpointKind(str, Enum):
    API = "api"
    OAUTH_AUTHORIZE = "oauth_authorize"
    OAUTH_TOKEN = "oauth_token"
    MCP = "mcp"
    WEBHOOK = "webhook"
    DOCUMENTATION = "documentation"
    HEALTH = "health"
    LOCAL_BRIDGE = "local_bridge"


class ProviderFeature(str, Enum):
    READ = "read"
    WRITE = "write"
    SEARCH = "search"
    STREAM = "stream"
    WEBHOOKS = "webhooks"
    OAUTH = "oauth"
    FILES = "files"
    MESSAGING = "messaging"
    PROJECTS = "projects"
    CALENDAR = "calendar"
    BROWSER = "browser"
    MCP = "mcp"
    LOCAL_ONLY = "local_only"


def normalize_provider_id(value: object) -> str:
    if type(value) is not str:
        raise ProviderRegistryError("provider id must be a string")
    result = value.strip().lower()
    if not _PROVIDER_ID.fullmatch(result):
        raise ProviderRegistryError("provider id is invalid")
    return result


def normalize_endpoint_url(value: object, *, allow_local_http: bool = False) -> str:
    """Validate and canonicalize a provider URL without resolving its host."""
    if type(value) is not str or not value.strip() or len(value) > 2048:
        raise ProviderRegistryError("endpoint URL must contain 1-2048 characters")
    candidate = value.strip()
    if any(ord(ch) < 33 for ch in candidate):
        raise ProviderRegistryError("endpoint URL contains whitespace or control characters")
    try:
        parsed = urlsplit(candidate)
        port = parsed.port
    except ValueError:
        raise ProviderRegistryError("endpoint URL is malformed") from None
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower().rstrip(".")
    if not host or parsed.username is not None or parsed.password is not None:
        raise ProviderRegistryError("endpoint URL requires a host and forbids embedded credentials")
    if parsed.fragment:
        raise ProviderRegistryError("endpoint URL fragments are not accepted")
    if parsed.query:
        raise ProviderRegistryError("endpoint URL query strings are not accepted in provider manifests")
    is_local = host in _LOCAL_HOSTS
    try:
        ip = ipaddress.ip_address(host.strip("[]"))
        is_local = ip.is_loopback
    except ValueError:
        pass
    if scheme != "https" and not (scheme == "http" and allow_local_http and is_local):
        raise ProviderRegistryError("remote provider endpoints must use HTTPS")
    if scheme == "http" and not is_local:
        raise ProviderRegistryError("plain HTTP is restricted to loopback endpoints")
    if port is not None and not 1 <= port <= 65535:
        raise ProviderRegistryError("endpoint port is invalid")
    host_for_url = f"[{host}]" if ":" in host and not host.startswith("[") else host
    netloc = host_for_url if port is None else f"{host_for_url}:{port}"
    path = parsed.path or "/"
    return urlunsplit((scheme, netloc, path, "", ""))


@dataclass(frozen=True, slots=True)
class ProviderEndpoint:
    key: str
    url: str
    kind: EndpointKind
    label: str = ""
    allow_local_http: bool = False
    timeout_seconds: float = 20.0

    def __post_init__(self) -> None:
        if type(self.key) is not str or not re.fullmatch(r"[a-z][a-z0-9_]{0,39}", self.key):
            raise ProviderRegistryError("endpoint key is invalid")
        if not isinstance(self.kind, EndpointKind):
            raise ProviderRegistryError("endpoint kind must be an EndpointKind")
        if type(self.allow_local_http) is not bool:
            raise ProviderRegistryError("allow_local_http must be boolean")
        if type(self.timeout_seconds) not in (float, int) or not 0.1 <= self.timeout_seconds <= 120:
            raise ProviderRegistryError("endpoint timeout must be within [0.1, 120]")
        canonical = normalize_endpoint_url(self.url, allow_local_http=self.allow_local_http)
        if canonical != self.url:
            object.__setattr__(self, "url", canonical)
        if type(self.label) is not str or len(self.label) > MAX_ENDPOINT_LABEL:
            raise ProviderRegistryError("endpoint label exceeds its limit")

    def to_dict(self) -> dict:
        return {
            "key": self.key,
            "url": self.url,
            "kind": self.kind.value,
            "label": self.label,
            "allow_local_http": self.allow_local_http,
            "timeout_seconds": float(self.timeout_seconds),
        }


@dataclass(frozen=True, slots=True)
class ProviderAction:
    name: str
    description: str
    capability: str
    permission: str
    destructive: bool = False
    risk: ProviderRisk = ProviderRisk.MEDIUM
    required_scopes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if type(self.name) is not str or not re.fullmatch(r"[a-z][a-z0-9_.-]{0,79}", self.name):
            raise ProviderRegistryError("provider action name is invalid")
        if type(self.description) is not str or len(self.description) > 500:
            raise ProviderRegistryError("provider action description exceeds its limit")
        if type(self.capability) is not str or not _CAPABILITY_ID.fullmatch(self.capability):
            raise ProviderRegistryError("provider action capability is invalid")
        if type(self.permission) is not str or not re.fullmatch(r"[a-z][a-z0-9_]{0,39}", self.permission):
            raise ProviderRegistryError("provider action permission is invalid")
        if type(self.destructive) is not bool:
            raise ProviderRegistryError("provider action destructive flag must be boolean")
        if not isinstance(self.risk, ProviderRisk):
            raise ProviderRegistryError("provider action risk must be a ProviderRisk")
        if type(self.required_scopes) is not tuple:
            raise ProviderRegistryError("required_scopes must be a tuple")
        if normalize_scopes(self.required_scopes) != self.required_scopes:
            raise ProviderRegistryError("required scopes must be canonical and unique")

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "capability": self.capability,
            "permission": self.permission,
            "destructive": self.destructive,
            "risk": self.risk.value,
            "required_scopes": list(self.required_scopes),
        }


@dataclass(frozen=True, slots=True)
class ProviderManifest:
    provider_id: str
    display_name: str
    category: str
    auth_mode: ProviderAuthMode
    trust: ProviderTrust
    risk: ProviderRisk
    endpoints: tuple[ProviderEndpoint, ...]
    aliases: tuple[str, ...] = ()
    features: tuple[ProviderFeature, ...] = ()
    scopes: tuple[str, ...] = ()
    actions: tuple[ProviderAction, ...] = ()
    description: str = ""
    documentation_url: str = ""
    homepage_url: str = ""
    enabled: bool = True
    requires_explicit_consent: bool = True
    version: int = 1
    metadata: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        provider_id = normalize_provider_id(self.provider_id)
        if provider_id != self.provider_id:
            raise ProviderRegistryError("provider id must be canonical")
        if type(self.display_name) is not str or not self.display_name.strip() or len(self.display_name) > 100:
            raise ProviderRegistryError("provider display name must contain 1-100 characters")
        if type(self.category) is not str or not re.fullmatch(r"[a-z][a-z0-9_-]{0,39}", self.category):
            raise ProviderRegistryError("provider category is invalid")
        if not isinstance(self.auth_mode, ProviderAuthMode):
            raise ProviderRegistryError("provider auth mode is invalid")
        if not isinstance(self.trust, ProviderTrust) or not isinstance(self.risk, ProviderRisk):
            raise ProviderRegistryError("provider trust or risk level is invalid")
        if type(self.enabled) is not bool or type(self.requires_explicit_consent) is not bool:
            raise ProviderRegistryError("provider flags must be boolean")
        if type(self.version) is not int or self.version < 1:
            raise ProviderRegistryError("provider manifest version must be a positive integer")
        if type(self.endpoints) is not tuple or len(self.endpoints) > MAX_ENDPOINTS_PER_PROVIDER:
            raise ProviderRegistryError("provider endpoint list exceeds its limit")
        if any(not isinstance(item, ProviderEndpoint) for item in self.endpoints):
            raise ProviderRegistryError("provider endpoints must be ProviderEndpoint instances")
        keys = [item.key for item in self.endpoints]
        if len(keys) != len(set(keys)):
            raise ProviderRegistryError("provider endpoint keys must be unique")
        if type(self.aliases) is not tuple or len(self.aliases) > MAX_ALIASES_PER_PROVIDER:
            raise ProviderRegistryError("provider aliases exceed their limit")
        normalized_aliases = tuple(alias.strip().lower() for alias in self.aliases)
        if any(
            type(alias) is not str or not re.fullmatch(r"[a-z][a-z0-9_.-]{0,47}", alias)
            for alias in normalized_aliases
        ):
            raise ProviderRegistryError("provider alias is invalid")
        if len(set(normalized_aliases)) != len(normalized_aliases):
            raise ProviderRegistryError("provider aliases must be unique")
        object.__setattr__(self, "aliases", normalized_aliases)
        if type(self.features) is not tuple or any(not isinstance(item, ProviderFeature) for item in self.features):
            raise ProviderRegistryError("provider features are invalid")
        if len(set(self.features)) != len(self.features):
            raise ProviderRegistryError("provider features must be unique")
        if type(self.scopes) is not tuple or normalize_scopes(self.scopes) != self.scopes:
            raise ProviderRegistryError("provider scopes must be canonical and unique")
        if type(self.actions) is not tuple or len(self.actions) > MAX_ACTIONS_PER_PROVIDER:
            raise ProviderRegistryError("provider action list exceeds its limit")
        if any(not isinstance(item, ProviderAction) for item in self.actions):
            raise ProviderRegistryError("provider actions are invalid")
        action_names = [item.name for item in self.actions]
        if len(action_names) != len(set(action_names)):
            raise ProviderRegistryError("provider action names must be unique")
        declared_scopes = set(self.scopes)
        for action in self.actions:
            if set(action.required_scopes) - declared_scopes:
                raise ProviderRegistryError(
                    f"action {action.name} requires scopes absent from the provider manifest"
                )
        for field_name, value in (
            ("description", self.description),
            ("documentation_url", self.documentation_url),
            ("homepage_url", self.homepage_url),
        ):
            if type(value) is not str or len(value) > MAX_CATALOG_TEXT:
                raise ProviderRegistryError(f"provider {field_name} exceeds its limit")
        if self.documentation_url:
            normalized = normalize_endpoint_url(self.documentation_url)
            if normalized != self.documentation_url:
                object.__setattr__(self, "documentation_url", normalized)
        if self.homepage_url:
            normalized = normalize_endpoint_url(self.homepage_url)
            if normalized != self.homepage_url:
                object.__setattr__(self, "homepage_url", normalized)
        if type(self.metadata) is not tuple or len(self.metadata) > 100:
            raise ProviderRegistryError("provider metadata exceeds its limit")
        metadata_keys = [key for key, _ in self.metadata]
        if len(metadata_keys) != len(set(metadata_keys)):
            raise ProviderRegistryError("provider metadata keys must be unique")
        for key, value in self.metadata:
            if type(key) is not str or not re.fullmatch(r"[a-z][a-z0-9_.-]{0,79}", key):
                raise ProviderRegistryError("provider metadata key is invalid")
            if key.casefold() not in _SAFE_METADATA_KEYS and any(
                marker in key.casefold() for marker in _SENSITIVE_METADATA_MARKERS
            ):
                raise ProviderRegistryError("provider metadata keys must not contain credential fields")
            if type(value) is not str or len(value) > 500:
                raise ProviderRegistryError("provider metadata value exceeds its limit")
            if find_outbound_secrets(value):
                raise ProviderRegistryError("provider metadata contains credential-like data")

    def endpoint(self, key: str) -> ProviderEndpoint | None:
        return next((row for row in self.endpoints if row.key == key), None)

    def action(self, name: str) -> ProviderAction | None:
        return next((row for row in self.actions if row.name == name), None)

    def to_dict(self) -> dict:
        return {
            "provider_id": self.provider_id,
            "display_name": self.display_name,
            "category": self.category,
            "auth_mode": self.auth_mode.value,
            "trust": self.trust.value,
            "risk": self.risk.value,
            "endpoints": [item.to_dict() for item in self.endpoints],
            "aliases": list(self.aliases),
            "features": [item.value for item in self.features],
            "scopes": list(self.scopes),
            "actions": [item.to_dict() for item in self.actions],
            "description": self.description,
            "documentation_url": self.documentation_url,
            "homepage_url": self.homepage_url,
            "enabled": self.enabled,
            "requires_explicit_consent": self.requires_explicit_consent,
            "version": self.version,
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class ProviderRegistrySnapshot:
    version: int
    providers: tuple[ProviderManifest, ...]
    digest: str

    def to_dict(self) -> dict:
        return {
            "version": self.version,
            "providers": [item.to_dict() for item in self.providers],
            "digest": self.digest,
        }


def _canonical_manifest_document(providers: Iterable[ProviderManifest]) -> str:
    rows = [item.to_dict() for item in providers]
    return json.dumps(rows, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def _manifest_digest(providers: Iterable[ProviderManifest]) -> str:
    raw = _canonical_manifest_document(providers)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class ProviderRegistry:
    """Thread-safe provider registry with aliases and immutable snapshots."""

    def __init__(self, manifests: Iterable[ProviderManifest] = ()):
        self._lock = threading.RLock()
        self._providers: dict[str, ProviderManifest] = {}
        self._aliases: dict[str, str] = {}
        self._generation = 0
        rows = list(manifests)
        if len(rows) > MAX_PROVIDERS:
            raise ProviderRegistryError("provider registry exceeds its capacity")
        for manifest in rows:
            self.register(manifest)

    def register(self, manifest: ProviderManifest, *, replace: bool = False) -> int:
        if not isinstance(manifest, ProviderManifest):
            raise ProviderRegistryError("only ProviderManifest instances can be registered")
        with self._lock:
            provider_id = manifest.provider_id
            current_alias_target = self._aliases.get(provider_id)
            if current_alias_target is not None and current_alias_target != provider_id:
                raise ProviderRegistryError("provider id conflicts with an existing alias")
            if provider_id in self._providers and not replace:
                raise ProviderRegistryError("provider id is already registered")
            if provider_id not in self._providers and len(self._providers) >= MAX_PROVIDERS:
                raise ProviderRegistryError("provider registry capacity reached")
            for alias in manifest.aliases:
                target = self._aliases.get(alias)
                if target is not None and target != provider_id:
                    raise ProviderRegistryError("provider alias is already assigned")
                if alias in self._providers and alias != provider_id:
                    raise ProviderRegistryError("provider alias conflicts with an existing provider id")
            if replace:
                old = self._providers.get(provider_id)
                if old is not None:
                    for alias in old.aliases:
                        if self._aliases.get(alias) == provider_id:
                            self._aliases.pop(alias, None)
            self._providers[provider_id] = manifest
            for alias in manifest.aliases:
                self._aliases[alias] = provider_id
            self._generation += 1
            return self._generation

    def remove(self, provider_id: str) -> bool:
        key = normalize_provider_id(provider_id)
        with self._lock:
            manifest = self._providers.pop(key, None)
            if manifest is None:
                return False
            for alias in manifest.aliases:
                if self._aliases.get(alias) == key:
                    self._aliases.pop(alias, None)
            self._generation += 1
            return True

    def resolve(self, provider_id_or_alias: str) -> ProviderManifest | None:
        key = normalize_provider_id(provider_id_or_alias)
        with self._lock:
            target = self._aliases.get(key, key)
            return self._providers.get(target)

    def list(
        self,
        *,
        category: str = "",
        enabled_only: bool = False,
        trust: ProviderTrust | None = None,
        feature: ProviderFeature | None = None,
    ) -> tuple[ProviderManifest, ...]:
        if trust is not None and not isinstance(trust, ProviderTrust):
            raise ProviderRegistryError("trust filter is invalid")
        if feature is not None and not isinstance(feature, ProviderFeature):
            raise ProviderRegistryError("feature filter is invalid")
        selected_category = category.strip().lower()
        if selected_category and not re.fullmatch(r"[a-z][a-z0-9_-]{0,39}", selected_category):
            raise ProviderRegistryError("provider category filter is invalid")
        with self._lock:
            rows = tuple(self._providers.values())
        rows = tuple(
            item for item in rows
            if (not selected_category or item.category == selected_category)
            and (not enabled_only or item.enabled)
            and (trust is None or item.trust is trust)
            and (feature is None or feature in item.features)
        )
        return tuple(sorted(rows, key=lambda item: (item.category, item.display_name.casefold(), item.provider_id)))

    def search(self, query: str, *, limit: int = 30) -> tuple[ProviderManifest, ...]:
        if type(query) is not str or len(query) > 120:
            raise ProviderRegistryError("provider search query is invalid")
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ProviderRegistryError("provider search limit must be within [1, 100]")
        needle = query.strip().casefold()
        rows = self.list()
        if not needle:
            return rows[:limit]
        selected = []
        for item in rows:
            haystack = " ".join((
                item.provider_id,
                item.display_name,
                item.category,
                item.description,
                *item.aliases,
                *(feature.value for feature in item.features),
            )).casefold()
            if needle in haystack:
                selected.append(item)
            if len(selected) >= limit:
                break
        return tuple(selected)

    def snapshot(self) -> ProviderRegistrySnapshot:
        with self._lock:
            rows = tuple(sorted(self._providers.values(), key=lambda item: item.provider_id))
            generation = self._generation
        return ProviderRegistrySnapshot(
            version=generation,
            providers=rows,
            digest=_manifest_digest(rows),
        )

    def export_document(self) -> dict:
        """Export public registry metadata; never includes account secrets."""
        snapshot = self.snapshot()
        document = snapshot.to_dict()
        raw = json.dumps(document, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
        if len(raw.encode("utf-8")) > MAX_DOCUMENT_BYTES:
            raise ProviderRegistryError("provider registry export exceeds its size limit")
        return document

    @classmethod
    def from_document(cls, value: object) -> "ProviderRegistry":
        if type(value) is not dict or set(value) != {"version", "providers", "digest"}:
            raise ProviderRegistryError("provider registry document shape is invalid")
        if type(value.get("version")) is not int or value["version"] < 0:
            raise ProviderRegistryError("provider registry document version is invalid")
        rows = value.get("providers")
        if type(rows) is not list or len(rows) > MAX_PROVIDERS:
            raise ProviderRegistryError("provider registry document exceeds its capacity")
        manifests = tuple(_manifest_from_dict(item) for item in rows)
        registry = cls(manifests)
        expected = _manifest_digest(registry.snapshot().providers)
        if value.get("digest") != expected:
            raise ProviderRegistryError("provider registry digest mismatch")
        with registry._lock:
            registry._generation = value["version"]
        return registry


def _manifest_from_dict(row: object) -> ProviderManifest:
    if type(row) is not dict:
        raise ProviderRegistryError("provider manifest entry must be an object")
    expected_fields = {
        "provider_id", "display_name", "category", "auth_mode", "trust", "risk",
        "endpoints", "aliases", "features", "scopes", "actions", "description",
        "documentation_url", "homepage_url", "enabled", "requires_explicit_consent",
        "version", "metadata",
    }
    if set(row) != expected_fields:
        raise ProviderRegistryError("provider manifest contains unknown or missing fields")
    endpoints_raw = row["endpoints"]
    actions_raw = row["actions"]
    if type(endpoints_raw) is not list or type(actions_raw) is not list:
        raise ProviderRegistryError("provider endpoints and actions must be arrays")
    endpoints = tuple(
        ProviderEndpoint(
            key=item["key"],
            url=item["url"],
            kind=EndpointKind(item["kind"]),
            label=item.get("label", ""),
            allow_local_http=item.get("allow_local_http", False),
            timeout_seconds=item.get("timeout_seconds", 20.0),
        )
        for item in endpoints_raw if type(item) is dict
    )
    actions = tuple(
        ProviderAction(
            name=item["name"],
            description=item["description"],
            capability=item["capability"],
            permission=item["permission"],
            destructive=item.get("destructive", False),
            risk=ProviderRisk(item["risk"]),
            required_scopes=tuple(normalize_scopes(item.get("required_scopes", []))),
        )
        for item in actions_raw if type(item) is dict
    )
    if len(endpoints) != len(endpoints_raw) or len(actions) != len(actions_raw):
        raise ProviderRegistryError("provider manifest contains malformed entries")
    metadata = row["metadata"]
    if type(metadata) is not dict:
        raise ProviderRegistryError("provider metadata must be an object")
    return ProviderManifest(
        provider_id=row["provider_id"],
        display_name=row["display_name"],
        category=row["category"],
        auth_mode=ProviderAuthMode(row["auth_mode"]),
        trust=ProviderTrust(row["trust"]),
        risk=ProviderRisk(row["risk"]),
        endpoints=endpoints,
        aliases=tuple(row["aliases"]),
        features=tuple(ProviderFeature(item) for item in row["features"]),
        scopes=tuple(normalize_scopes(row["scopes"])),
        actions=actions,
        description=row["description"],
        documentation_url=row["documentation_url"],
        homepage_url=row["homepage_url"],
        enabled=row["enabled"],
        requires_explicit_consent=row["requires_explicit_consent"],
        version=row["version"],
        metadata=tuple(sorted(metadata.items())),
    )


__all__ = [
    "EndpointKind",
    "ProviderAction",
    "ProviderAuthMode",
    "ProviderEndpoint",
    "ProviderFeature",
    "ProviderManifest",
    "ProviderRegistry",
    "ProviderRegistryError",
    "ProviderRegistrySnapshot",
    "ProviderRisk",
    "ProviderTrust",
    "normalize_endpoint_url",
    "normalize_provider_id",
]
