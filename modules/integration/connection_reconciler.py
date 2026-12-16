# -*- coding: utf-8 -*-
"""Dry-run-first reconciliation for VEIO's encrypted OAuth sessions and index.

The OAuth token store remains the authentication source of truth. This module
only reconciles non-secret connection metadata. It never reads token bytes,
clears OAuth sessions, removes provider configuration, or contacts a server.
Applying a plan requires its exact digest and a fresh check of the source state.
"""
from __future__ import annotations

import hashlib
import json
import re
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Iterable, Mapping

from modules.foundation.secrets import scrub_text
from modules.integration.connection_policy import normalize_provider, normalize_scopes


MAX_OBSERVATIONS = 500
MAX_ACTIONS = 1000
MAX_ACCOUNT_LENGTH = 200
MAX_PLAN_AGE_SECONDS = 600
_ACCOUNT_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_.@:+-]{0,199}$")
_SENSITIVE_OBSERVATION_KEYS = frozenset({
    "access_token", "refresh_token", "authorization_code", "client_secret",
    "secret", "password", "authorization", "bearer_token",
})


class ReconciliationError(RuntimeError):
    """A safe error while comparing or applying connection metadata."""


class ReconciliationActionKind(str, Enum):
    ADD_CONNECTION = "add_connection"
    UPDATE_SCOPES = "update_scopes"
    REVOKE_STALE = "revoke_stale"
    REVOKE_ORPHAN = "revoke_orphan"


@dataclass(frozen=True, slots=True)
class OAuthObservation:
    """Non-secret observation from an already-read OAuth/configuration index."""

    provider: str
    account: str
    configured: bool
    session_saved: bool
    scopes: tuple[str, ...]

    def __post_init__(self) -> None:
        if normalize_provider(self.provider) != self.provider:
            raise ReconciliationError("observation provider must be canonical")
        if (
            type(self.account) is not str
            or not self.account.strip()
            or len(self.account) > MAX_ACCOUNT_LENGTH
            or self.account != self.account.strip().lower()
            or not _ACCOUNT_PATTERN.fullmatch(self.account)
        ):
            raise ReconciliationError("observation account is invalid")
        if type(self.configured) is not bool or type(self.session_saved) is not bool:
            raise ReconciliationError("observation flags must be booleans")
        if type(self.scopes) is not tuple:
            raise ReconciliationError("observation scopes must be a tuple")
        if normalize_scopes(self.scopes) != self.scopes:
            raise ReconciliationError("observation scopes must be canonical and unique")
        if not self.session_saved and self.scopes:
            raise ReconciliationError("an observation without a saved session cannot carry granted scopes")

    @classmethod
    def from_mapping(cls, row: Mapping[str, object]) -> "OAuthObservation":
        """Accept the safe subset exposed by ExtensionManager.list_mcp_servers."""
        if not isinstance(row, Mapping):
            raise ReconciliationError("OAuth observation must be a mapping")
        sensitive_keys = {
            str(key).strip().lower() for key in row
            if str(key).strip().lower() in _SENSITIVE_OBSERVATION_KEYS
        }
        if sensitive_keys:
            raise ReconciliationError("OAuth observation must not contain credential values")
        provider = row.get("provider", "mcp")
        account = row.get("account", row.get("name", ""))
        session_saved = row.get("session_saved", row.get("oauth_session_saved", False))
        configured = row.get("configured", True)
        # Configured scopes are not evidence of a grant. Only copy them when
        # the encrypted OAuth store reports an actual saved session.
        scopes = row.get("scopes", row.get("oauth_scope", ""))
        parsed_scopes = normalize_scopes(scopes) if session_saved is True else ()
        return cls(
            provider=normalize_provider(provider),
            account=str(account or "").strip().lower(),
            configured=configured,
            session_saved=session_saved,
            scopes=parsed_scopes,
        )

    def to_dict(self) -> dict:
        return {
            "provider": self.provider,
            "account": self.account,
            "configured": self.configured,
            "session_saved": self.session_saved,
            "scopes": list(self.scopes),
        }


@dataclass(frozen=True, slots=True)
class ReconciliationAction:
    """One metadata-only change suggested by the reconciler."""

    kind: ReconciliationActionKind
    provider: str
    account: str
    scopes: tuple[str, ...]
    reason: str
    previous_status: str

    def __post_init__(self) -> None:
        if not isinstance(self.kind, ReconciliationActionKind):
            raise ReconciliationError("invalid reconciliation action kind")
        if normalize_provider(self.provider) != self.provider:
            raise ReconciliationError("action provider must be canonical")
        if type(self.account) is not str or not self.account or len(self.account) > MAX_ACCOUNT_LENGTH:
            raise ReconciliationError("action account is invalid")
        if normalize_scopes(self.scopes) != self.scopes:
            raise ReconciliationError("action scopes must be canonical")
        if type(self.reason) is not str or len(self.reason) > 240:
            raise ReconciliationError("action reason is invalid")
        if self.previous_status not in ("missing", "connected", "revoked"):
            raise ReconciliationError("action previous status is invalid")

    def to_dict(self) -> dict:
        return {
            "kind": self.kind.value,
            "provider": self.provider,
            "account": self.account,
            "scopes": list(self.scopes),
            "reason": self.reason,
            "previous_status": self.previous_status,
        }


@dataclass(frozen=True, slots=True)
class ReconciliationPlan:
    """Immutable dry-run plan; the digest binds it to the observed store state."""

    version: int
    created_at: str
    base_state_digest: str
    observation_digest: str
    digest: str
    actions: tuple[ReconciliationAction, ...]
    observations_count: int
    active_sessions_count: int

    def to_dict(self) -> dict:
        return {
            "version": self.version,
            "created_at": self.created_at,
            "base_state_digest": self.base_state_digest,
            "observation_digest": self.observation_digest,
            "digest": self.digest,
            "actions": [action.to_dict() for action in self.actions],
            "observations_count": self.observations_count,
            "active_sessions_count": self.active_sessions_count,
        }


@dataclass(frozen=True, slots=True)
class ReconciliationResult:
    """Outcome of one explicitly confirmed reconciliation apply."""

    plan_digest: str
    applied_count: int
    skipped_count: int
    errors: tuple[str, ...]
    final_state_digest: str

    def to_dict(self) -> dict:
        return {
            "plan_digest": self.plan_digest,
            "applied_count": self.applied_count,
            "skipped_count": self.skipped_count,
            "errors": list(self.errors),
            "final_state_digest": self.final_state_digest,
        }


def _canonical_json(value: object) -> str:
    try:
        return json.dumps(
            value,
            ensure_ascii=True,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    except (TypeError, ValueError, OverflowError, RecursionError):
        raise ReconciliationError("reconciliation state is not valid JSON") from None


def _sha256(value: object) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


class ConnectionReconciler:
    """Compare OAuth status observations with durable connection metadata."""

    def __init__(
        self,
        connection_manager,
        *,
        clock=None,
        plan_ttl_seconds: int = MAX_PLAN_AGE_SECONDS,
    ):
        if connection_manager is None:
            raise ReconciliationError("ConnectionManager is required")
        if type(plan_ttl_seconds) is not int or not 30 <= plan_ttl_seconds <= 3600:
            raise ReconciliationError("plan TTL must be an integer within [30, 3600]")
        self.connection_manager = connection_manager
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self.plan_ttl_seconds = plan_ttl_seconds

    @staticmethod
    def _normalize_observations(
        observations: Iterable[OAuthObservation | Mapping[str, object]],
    ) -> tuple[OAuthObservation, ...]:
        rows: list[OAuthObservation | Mapping[str, object]] = []
        for row in observations:
            rows.append(row)
            if len(rows) > MAX_OBSERVATIONS:
                raise ReconciliationError(f"too many OAuth observations (max {MAX_OBSERVATIONS})")
        normalized: list[OAuthObservation] = []
        seen: set[tuple[str, str]] = set()
        for row in rows:
            observation = (
                row if isinstance(row, OAuthObservation)
                else OAuthObservation.from_mapping(row)
            )
            identity = (observation.provider, observation.account)
            if identity in seen:
                raise ReconciliationError("duplicate provider/account observation")
            seen.add(identity)
            normalized.append(observation)
        return tuple(sorted(normalized, key=lambda item: (item.provider, item.account)))

    def _current_rows(self) -> dict[tuple[str, str], dict]:
        try:
            raw = self.connection_manager.list()
        except Exception as exc:
            raise ReconciliationError(
                f"connection index could not be read ({type(exc).__name__})"
            ) from None
        if type(raw) is not list or len(raw) > 2000:
            raise ReconciliationError("connection index returned an invalid row set")
        rows: dict[tuple[str, str], dict] = {}
        for item in raw:
            if type(item) is not dict:
                raise ReconciliationError("connection index contains a malformed row")
            provider = normalize_provider(item.get("provider"))
            account = str(item.get("account", "") or "").strip().lower()
            if not account or len(account) > MAX_ACCOUNT_LENGTH:
                raise ReconciliationError("connection index contains an invalid account")
            key = (provider, account)
            if key in rows:
                raise ReconciliationError("connection index contains duplicate identities")
            status = item.get("status")
            if status not in ("connected", "revoked") or type(status) is not str:
                raise ReconciliationError("connection index contains an unsupported state")
            rows[key] = {
                "provider": provider,
                "account": account,
                "status": status,
                "scopes": list(normalize_scopes(item.get("scopes", []))),
            }
        return rows

    @staticmethod
    def _state_digest(rows: Mapping[tuple[str, str], dict]) -> str:
        return _sha256([
            rows[key] for key in sorted(rows)
        ])

    @staticmethod
    def _observation_digest(rows: tuple[OAuthObservation, ...]) -> str:
        return _sha256([row.to_dict() for row in rows])

    def build_plan(
        self,
        observations: Iterable[OAuthObservation | Mapping[str, object]],
    ) -> ReconciliationPlan:
        """Build a dry-run plan. This method never mutates the connection index."""
        normalized = self._normalize_observations(observations)
        current = self._current_rows()
        base_digest = self._state_digest(current)
        by_identity = {
            (row.provider, row.account): row
            for row in normalized
        }
        actions: list[ReconciliationAction] = []

        for identity, observation in by_identity.items():
            stored = current.get(identity)
            previous = str(stored.get("status")) if stored else "missing"
            active = previous == "connected"
            if not observation.configured:
                if active:
                    actions.append(ReconciliationAction(
                        kind=ReconciliationActionKind.REVOKE_STALE,
                        provider=identity[0],
                        account=identity[1],
                        scopes=(),
                        reason="OAuth client configuration is incomplete.",
                        previous_status=previous,
                    ))
                continue
            if observation.session_saved:
                if not active:
                    actions.append(ReconciliationAction(
                        kind=ReconciliationActionKind.ADD_CONNECTION,
                        provider=identity[0],
                        account=identity[1],
                        scopes=observation.scopes,
                        reason="An encrypted OAuth session exists without an active metadata record.",
                        previous_status=previous,
                    ))
                elif tuple(stored.get("scopes", ())) != observation.scopes:
                    actions.append(ReconciliationAction(
                        kind=ReconciliationActionKind.UPDATE_SCOPES,
                        provider=identity[0],
                        account=identity[1],
                        scopes=observation.scopes,
                        reason="Granted OAuth scopes differ from the metadata index.",
                        previous_status=previous,
                    ))
            elif active:
                actions.append(ReconciliationAction(
                    kind=ReconciliationActionKind.REVOKE_STALE,
                    provider=identity[0],
                    account=identity[1],
                    scopes=(),
                    reason="The encrypted OAuth session is no longer present.",
                    previous_status=previous,
                ))

        # A live index entry with no matching configured server is an orphan.
        # The reconciler revokes metadata only; it never clears any token store.
        for identity, stored in current.items():
            if identity not in by_identity and stored.get("status") == "connected":
                actions.append(ReconciliationAction(
                    kind=ReconciliationActionKind.REVOKE_ORPHAN,
                    provider=identity[0],
                    account=identity[1],
                    scopes=(),
                    reason="No matching OAuth server configuration was observed.",
                    previous_status="connected",
                ))

        actions.sort(key=lambda item: (item.provider, item.account, item.kind.value))
        if len(actions) > MAX_ACTIONS:
            raise ReconciliationError("reconciliation action count exceeds the supported limit")
        created = self._clock()
        if not isinstance(created, datetime):
            raise ReconciliationError("clock must return datetime")
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        created_iso = created.astimezone(timezone.utc).isoformat(timespec="seconds")
        observation_digest = self._observation_digest(normalized)
        active_count = sum(1 for item in normalized if item.session_saved)
        digest_payload = {
            "version": 1,
            "created_at": created_iso,
            "base_state_digest": base_digest,
            "observation_digest": observation_digest,
            "actions": [action.to_dict() for action in actions],
            "observations_count": len(normalized),
            "active_sessions_count": active_count,
        }
        digest = _sha256(digest_payload)
        return ReconciliationPlan(
            version=1,
            created_at=created_iso,
            base_state_digest=base_digest,
            observation_digest=observation_digest,
            digest=digest,
            actions=tuple(actions),
            observations_count=len(normalized),
            active_sessions_count=active_count,
        )

    def _validate_plan(self, plan: ReconciliationPlan, confirm_digest: str) -> None:
        if not isinstance(plan, ReconciliationPlan) or plan.version != 1:
            raise ReconciliationError("unsupported reconciliation plan")
        if type(confirm_digest) is not str or confirm_digest != plan.digest:
            raise ReconciliationError("explicit confirmation digest does not match the plan")
        try:
            created = datetime.fromisoformat(plan.created_at)
        except (TypeError, ValueError):
            raise ReconciliationError("plan timestamp is invalid") from None
        if created.tzinfo is None:
            raise ReconciliationError("plan timestamp must include a timezone")
        age = (self._clock() - created).total_seconds()
        if age < -5 or age > self.plan_ttl_seconds:
            raise ReconciliationError("reconciliation plan is expired or from the future")
        expected = _sha256({
            "version": plan.version,
            "created_at": plan.created_at,
            "base_state_digest": plan.base_state_digest,
            "observation_digest": plan.observation_digest,
            "actions": [action.to_dict() for action in plan.actions],
            "observations_count": plan.observations_count,
            "active_sessions_count": plan.active_sessions_count,
        })
        if expected != plan.digest:
            raise ReconciliationError("reconciliation plan content was changed")
        current_digest = self._state_digest(self._current_rows())
        if current_digest != plan.base_state_digest:
            raise ReconciliationError("connection metadata changed after the plan was built")

    def apply(
        self,
        plan: ReconciliationPlan,
        *,
        confirm_digest: str,
    ) -> ReconciliationResult:
        """Apply a confirmed, unexpired plan to the metadata index only."""
        self._validate_plan(plan, confirm_digest)
        applied = 0
        skipped = 0
        errors: list[str] = []
        for action in plan.actions:
            try:
                if action.kind in (
                    ReconciliationActionKind.ADD_CONNECTION,
                    ReconciliationActionKind.UPDATE_SCOPES,
                ):
                    self.connection_manager.connect(
                        provider=action.provider,
                        account=action.account,
                        scopes=action.scopes,
                        token_ref="",
                    )
                elif action.kind in (
                    ReconciliationActionKind.REVOKE_STALE,
                    ReconciliationActionKind.REVOKE_ORPHAN,
                ):
                    changed = self.connection_manager.revoke(
                        action.provider,
                        action.account,
                        reason=action.reason,
                    )
                    if not changed:
                        skipped += 1
                        continue
                else:
                    raise ReconciliationError("unknown reconciliation action")
                applied += 1
            except Exception as exc:
                errors.append(
                    scrub_text(
                        f"{action.provider}: {type(exc).__name__}",
                        max_chars=MAX_ACCOUNT_LENGTH,
                    )
                )
        final_digest = self._state_digest(self._current_rows())
        return ReconciliationResult(
            plan_digest=plan.digest,
            applied_count=applied,
            skipped_count=skipped,
            errors=tuple(errors),
            final_state_digest=final_digest,
        )

    def preview(
        self,
        observations: Iterable[OAuthObservation | Mapping[str, object]],
    ) -> dict:
        """UI-friendly dry-run projection."""
        plan = self.build_plan(observations)
        return {
            "plan": plan.to_dict(),
            "change_count": len(plan.actions),
            "requires_confirmation": bool(plan.actions),
            "safe_to_apply": True,
            "warning": (
                "Applying affects connection metadata only; OAuth tokens and provider configuration are untouched."
            ),
        }


__all__ = [
    "ConnectionReconciler",
    "OAuthObservation",
    "ReconciliationAction",
    "ReconciliationActionKind",
    "ReconciliationError",
    "ReconciliationPlan",
    "ReconciliationResult",
]
