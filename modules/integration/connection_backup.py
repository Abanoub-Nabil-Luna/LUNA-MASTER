# -*- coding: utf-8 -*-
"""Token-free export and explicit-confirmation import for VEIO connection metadata.

Backups contain account identifiers and granted scopes, but never token_ref,
access tokens, refresh tokens, client secrets or authorization codes. Importing
a backup always creates revoked metadata records; users must sign in again.
The module is serialization-only and never reads or writes arbitrary file paths.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Iterable, Mapping

from modules.integration.connection_policy import normalize_provider, normalize_scopes


BACKUP_FORMAT = "veio.connection-metadata"
BACKUP_VERSION = 1
MAX_BACKUP_BYTES = 2 * 1024 * 1024
MAX_BACKUP_RECORDS = 5000
MAX_ACCOUNT_CHARS = 200
MAX_REASON_CHARS = 200
MAX_PLAN_TTL_SECONDS = 600
_ACCOUNT_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_.@:+-]{0,199}$")
_SECRET_KEYS = frozenset({
    "token_ref", "access_token", "refresh_token", "id_token",
    "client_secret", "authorization_code", "code_verifier",
    "password", "authorization", "bearer_token",
})


class ConnectionBackupError(ValueError):
    """Malformed or unsafe connection metadata backup."""


@dataclass(frozen=True, slots=True)
class BackupRecord:
    provider: str
    account: str
    scopes: tuple[str, ...]
    original_status: str
    connected_at: str
    revoked_at: str
    revoked_reason: str

    def __post_init__(self) -> None:
        if normalize_provider(self.provider) != self.provider:
            raise ConnectionBackupError("provider identifier is not canonical")
        if (
            type(self.account) is not str
            or not _ACCOUNT_PATTERN.fullmatch(self.account)
            or self.account != self.account.strip().lower()
        ):
            raise ConnectionBackupError("account identifier is invalid")
        if normalize_scopes(self.scopes) != self.scopes:
            raise ConnectionBackupError("scope list must be canonical and unique")
        if self.original_status not in ("connected", "revoked"):
            raise ConnectionBackupError("connection status is invalid")
        for value in (self.connected_at, self.revoked_at):
            if type(value) is not str or len(value) > 80:
                raise ConnectionBackupError("connection timestamp is invalid")
            if value:
                try:
                    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
                except ValueError:
                    raise ConnectionBackupError("connection timestamp is invalid") from None
                if parsed.tzinfo is None:
                    raise ConnectionBackupError("connection timestamp must include timezone")
        if type(self.revoked_reason) is not str or len(self.revoked_reason) > MAX_REASON_CHARS:
            raise ConnectionBackupError("revocation reason is invalid")

    def to_dict(self) -> dict:
        return {
            "provider": self.provider,
            "account": self.account,
            "scopes": list(self.scopes),
            "original_status": self.original_status,
            "connected_at": self.connected_at,
            "revoked_at": self.revoked_at,
            "revoked_reason": self.revoked_reason,
        }


@dataclass(frozen=True, slots=True)
class ConnectionBackup:
    format: str
    version: int
    created_at: str
    record_count: int
    records: tuple[BackupRecord, ...]
    digest: str
    contains_personal_identifiers: bool = True

    def to_dict(self) -> dict:
        return {
            "format": self.format,
            "version": self.version,
            "created_at": self.created_at,
            "record_count": self.record_count,
            "records": [item.to_dict() for item in self.records],
            "digest": self.digest,
            "contains_personal_identifiers": self.contains_personal_identifiers,
        }


@dataclass(frozen=True, slots=True)
class BackupImportPlan:
    created_at: str
    backup_digest: str
    base_state_digest: str
    plan_digest: str
    entries: tuple[BackupRecord, ...]
    skipped: tuple[tuple[str, str, str], ...]
    expires_at: str

    def to_dict(self) -> dict:
        return {
            "created_at": self.created_at,
            "backup_digest": self.backup_digest,
            "base_state_digest": self.base_state_digest,
            "plan_digest": self.plan_digest,
            "entries": [item.to_dict() for item in self.entries],
            "skipped": [
                {"provider": provider, "account": account, "reason": reason}
                for provider, account, reason in self.skipped
            ],
            "expires_at": self.expires_at,
            "imported_records_will_be_revoked": True,
        }


@dataclass(frozen=True, slots=True)
class BackupImportResult:
    plan_digest: str
    imported_count: int
    skipped_count: int
    errors: tuple[str, ...]
    final_state_digest: str

    def to_dict(self) -> dict:
        return {
            "plan_digest": self.plan_digest,
            "imported_count": self.imported_count,
            "skipped_count": self.skipped_count,
            "errors": list(self.errors),
            "final_state_digest": self.final_state_digest,
            "imported_records_are_revoked": True,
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
        raise ConnectionBackupError("backup contains non-JSON data") from None


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _reject_secret_keys(value: object, *, depth: int = 0) -> None:
    if depth > 12:
        raise ConnectionBackupError("backup nesting exceeds its limit")
    if isinstance(value, Mapping):
        for key, item in value.items():
            if str(key).strip().lower() in _SECRET_KEYS:
                raise ConnectionBackupError("backup must not contain credential fields")
            _reject_secret_keys(item, depth=depth + 1)
    elif isinstance(value, list):
        if len(value) > MAX_BACKUP_RECORDS * 20:
            raise ConnectionBackupError("backup array exceeds its limit")
        for item in value:
            _reject_secret_keys(item, depth=depth + 1)


def _record_from_row(row: Mapping[str, object]) -> BackupRecord:
    if not isinstance(row, Mapping):
        raise ConnectionBackupError("connection record must be an object")
    provider = normalize_provider(row.get("provider"))
    account_raw = row.get("account")
    if type(account_raw) is not str:
        raise ConnectionBackupError("connection account must be a string")
    account = account_raw.strip().lower()
    scopes = normalize_scopes(row.get("scopes", []))
    status = row.get("status")
    connected_at = row.get("connected_at", "") or ""
    revoked_at = row.get("revoked_at", "") or ""
    reason = str(row.get("revoked_reason", "") or "")
    if not isinstance(reason, str):
        raise ConnectionBackupError("revocation reason must be a string")
    return BackupRecord(
        provider=provider,
        account=account,
        scopes=scopes,
        original_status=status,
        connected_at=connected_at,
        revoked_at=revoked_at,
        revoked_reason=reason[:MAX_REASON_CHARS],
    )


def _record_from_backup(value: object) -> BackupRecord:
    if type(value) is not dict:
        raise ConnectionBackupError("backup record must be an object")
    expected = {
        "provider", "account", "scopes", "original_status",
        "connected_at", "revoked_at", "revoked_reason",
    }
    if set(value) != expected:
        raise ConnectionBackupError("backup record fields are missing or unknown")
    scopes = normalize_scopes(value["scopes"])
    return BackupRecord(
        provider=normalize_provider(value["provider"]),
        account=value["account"],
        scopes=scopes,
        original_status=value["original_status"],
        connected_at=value["connected_at"],
        revoked_at=value["revoked_at"],
        revoked_reason=value["revoked_reason"],
    )


class ConnectionBackupManager:
    """Build and apply token-free connection metadata backups."""

    def __init__(
        self,
        connection_manager,
        *,
        clock=None,
        plan_ttl_seconds: int = MAX_PLAN_TTL_SECONDS,
    ):
        if connection_manager is None:
            raise ConnectionBackupError("ConnectionManager is required")
        if type(plan_ttl_seconds) is not int or not 30 <= plan_ttl_seconds <= 3600:
            raise ConnectionBackupError("plan TTL must be within [30, 3600]")
        self.connection_manager = connection_manager
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self.plan_ttl_seconds = plan_ttl_seconds

    def _now(self) -> datetime:
        value = self._clock()
        if not isinstance(value, datetime):
            raise ConnectionBackupError("clock must return datetime")
        if value.tzinfo is None:
            raise ConnectionBackupError("clock must return a timezone-aware datetime")
        return value.astimezone(timezone.utc)

    def _current_rows(self) -> tuple[dict, ...]:
        try:
            rows = self.connection_manager.list()
        except Exception as exc:
            raise ConnectionBackupError(
                f"connection metadata could not be read ({type(exc).__name__})"
            ) from None
        if type(rows) is not list or len(rows) > MAX_BACKUP_RECORDS:
            raise ConnectionBackupError("connection metadata exceeds backup capacity")
        records = tuple(_record_from_row(row) for row in rows)
        identities = [(row.provider, row.account) for row in records]
        if len(identities) != len(set(identities)):
            raise ConnectionBackupError("connection metadata contains duplicate identities")
        return tuple(sorted(
            (record.to_dict() for record in records),
            key=lambda row: (row["provider"], row["account"]),
        ))

    @staticmethod
    def _state_digest(rows: tuple[dict, ...]) -> str:
        return _digest(rows)

    def export_document(self) -> dict:
        """Export metadata only. OAuth credentials and Vault references are omitted."""
        records = tuple(_record_from_row(row) for row in self.connection_manager.list())
        if len(records) > MAX_BACKUP_RECORDS:
            raise ConnectionBackupError("too many records to export")
        identities = [(row.provider, row.account) for row in records]
        if len(identities) != len(set(identities)):
            raise ConnectionBackupError("connection metadata contains duplicate identities")
        records = tuple(sorted(records, key=lambda row: (row.provider, row.account)))
        created_at = self._now().isoformat(timespec="seconds")
        payload = {
            "format": BACKUP_FORMAT,
            "version": BACKUP_VERSION,
            "created_at": created_at,
            "record_count": len(records),
            "records": [item.to_dict() for item in records],
            "contains_personal_identifiers": True,
        }
        digest = _digest(payload)
        document = {**payload, "digest": digest}
        if len(_canonical_json(document).encode("utf-8")) > MAX_BACKUP_BYTES:
            raise ConnectionBackupError("export exceeds the supported backup size")
        return document

    def parse_document(self, document: object) -> ConnectionBackup:
        """Validate an untrusted JSON-like document without applying it."""
        if type(document) is not dict:
            raise ConnectionBackupError("backup root must be an object")
        _reject_secret_keys(document)
        expected = {
            "format", "version", "created_at", "record_count",
            "records", "digest", "contains_personal_identifiers",
        }
        if set(document) != expected:
            raise ConnectionBackupError("backup document fields are missing or unknown")
        if document.get("format") != BACKUP_FORMAT or document.get("version") != BACKUP_VERSION:
            raise ConnectionBackupError("backup format or version is unsupported")
        if type(document.get("contains_personal_identifiers")) is not bool or not document["contains_personal_identifiers"]:
            raise ConnectionBackupError("backup must declare its account identifiers")
        if type(document.get("record_count")) is not int:
            raise ConnectionBackupError("backup record count is invalid")
        raw_records = document.get("records")
        if type(raw_records) is not list or len(raw_records) > MAX_BACKUP_RECORDS:
            raise ConnectionBackupError("backup record list exceeds its limit")
        if document["record_count"] != len(raw_records):
            raise ConnectionBackupError("backup record count does not match its contents")
        records = tuple(_record_from_backup(row) for row in raw_records)
        identities = [(row.provider, row.account) for row in records]
        if len(identities) != len(set(identities)):
            raise ConnectionBackupError("backup contains duplicate provider/account identities")
        if identities != sorted(identities):
            raise ConnectionBackupError("backup records are not in canonical order")
        created_at = document.get("created_at")
        if type(created_at) is not str or len(created_at) > 80:
            raise ConnectionBackupError("backup timestamp is invalid")
        try:
            parsed_date = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        except ValueError:
            raise ConnectionBackupError("backup timestamp is invalid") from None
        if parsed_date.tzinfo is None:
            raise ConnectionBackupError("backup timestamp must include timezone")
        payload = {
            "format": document["format"],
            "version": document["version"],
            "created_at": created_at,
            "record_count": document["record_count"],
            "records": [item.to_dict() for item in records],
            "contains_personal_identifiers": document["contains_personal_identifiers"],
        }
        expected_digest = _digest(payload)
        if document.get("digest") != expected_digest:
            raise ConnectionBackupError("backup digest mismatch")
        if len(_canonical_json(document).encode("utf-8")) > MAX_BACKUP_BYTES:
            raise ConnectionBackupError("backup exceeds its size limit")
        return ConnectionBackup(
            format=document["format"],
            version=document["version"],
            created_at=created_at,
            record_count=len(records),
            records=records,
            digest=expected_digest,
            contains_personal_identifiers=True,
        )

    def preview_import(self, document: object) -> BackupImportPlan:
        """Prepare a dry-run plan. Every imported record will be revoked."""
        backup = self.parse_document(document)
        current = self._current_rows()
        existing = {
            (row["provider"], row["account"]): row
            for row in current
        }
        entries: list[BackupRecord] = []
        skipped: list[tuple[str, str, str]] = []
        for record in backup.records:
            identity = (record.provider, record.account)
            if identity in existing:
                skipped.append((
                    record.provider, record.account,
                    "A connection record with this identity already exists.",
                ))
            else:
                entries.append(record)
        now = self._now()
        created_at = now.isoformat(timespec="seconds")
        expires_at = (now + timedelta(seconds=self.plan_ttl_seconds)).isoformat(timespec="seconds")
        base_state_digest = self._state_digest(current)
        payload = {
            "created_at": created_at,
            "backup_digest": backup.digest,
            "base_state_digest": base_state_digest,
            "entries": [item.to_dict() for item in entries],
            "skipped": [list(item) for item in skipped],
            "expires_at": expires_at,
        }
        return BackupImportPlan(
            created_at=created_at,
            backup_digest=backup.digest,
            base_state_digest=base_state_digest,
            plan_digest=_digest(payload),
            entries=tuple(entries),
            skipped=tuple(skipped),
            expires_at=expires_at,
        )

    def _validate_plan(self, plan: BackupImportPlan, confirm_digest: str) -> None:
        if not isinstance(plan, BackupImportPlan):
            raise ConnectionBackupError("backup import plan is invalid")
        if type(confirm_digest) is not str or confirm_digest != plan.plan_digest:
            raise ConnectionBackupError("explicit confirmation digest does not match the plan")
        try:
            created = datetime.fromisoformat(plan.created_at)
            expires = datetime.fromisoformat(plan.expires_at)
        except (TypeError, ValueError):
            raise ConnectionBackupError("backup plan timestamps are invalid") from None
        if created.tzinfo is None or expires.tzinfo is None:
            raise ConnectionBackupError("backup plan timestamps require timezone")
        now = self._now()
        if now < created - timedelta(seconds=5) or now > expires:
            raise ConnectionBackupError("backup import plan has expired or is from the future")
        payload = {
            "created_at": plan.created_at,
            "backup_digest": plan.backup_digest,
            "base_state_digest": plan.base_state_digest,
            "entries": [item.to_dict() for item in plan.entries],
            "skipped": [list(item) for item in plan.skipped],
            "expires_at": plan.expires_at,
        }
        if _digest(payload) != plan.plan_digest:
            raise ConnectionBackupError("backup import plan content was changed")
        if self._state_digest(self._current_rows()) != plan.base_state_digest:
            raise ConnectionBackupError("connection metadata changed after import preview")

    def apply_import(
        self,
        plan: BackupImportPlan,
        *,
        confirm_digest: str,
    ) -> BackupImportResult:
        """Atomically add each absent identity in revoked state; never restore auth."""
        self._validate_plan(plan, confirm_digest)
        applied = 0
        skipped = len(plan.skipped)
        errors: list[str] = []
        for entry in plan.entries:
            try:
                restored = self.connection_manager.restore_revoked(
                    provider=entry.provider,
                    account=entry.account,
                    scopes=entry.scopes,
                    reason="Imported from metadata-only backup; sign in again.",
                )
                if restored:
                    applied += 1
                else:
                    skipped += 1
            except Exception as exc:
                errors.append(f"{entry.provider}: {type(exc).__name__}")
        final_state = self._state_digest(self._current_rows())
        return BackupImportResult(
            plan_digest=plan.plan_digest,
            imported_count=applied,
            skipped_count=skipped,
            errors=tuple(errors),
            final_state_digest=final_state,
        )


__all__ = [
    "BackupImportPlan",
    "BackupImportResult",
    "BackupRecord",
    "ConnectionBackup",
    "ConnectionBackupError",
    "ConnectionBackupManager",
]
