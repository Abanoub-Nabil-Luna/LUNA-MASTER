"""Fail-closed guard for LUNA/VEIO plugins and marketplace packages (system #25).

Covers the audit gap for system 25 (extension_marketplace):
"حراسة الإضافات قبل التحميل (صلاحيات + أصل الحزمة) ثم اكتشاف الإضافات محليًا".

Design — same security culture as modules/foundation/outbound_guard.py:
- dependency-free, bounded, fail-closed: anything that cannot be verified is
  denied with a stable machine-readable reason code;
- permission catalog with risk classes (أقل صلاحية لازمة);
- package integrity via SHA-256 per-file digests pinned inside the manifest;
- explicit origin trust policy (no implicit trust, and no network access here);
- local plugin discovery goes through the same guard, so an unverified plugin
  can never surface as "discovered".

Scope note: this is a policy + integrity layer, not a cryptographic signature
verifier and not an OS sandbox. Real crypto signatures remain a follow-up;
until then, pinned digests + explicitly trusted origins are the trust root.
"""

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping

SUPPORTED_API_VERSION = 1

# كتالوج الصلاحيات: كل صلاحية بفئة خطورة واحدة، والفئات مرتبة من الأدنى للأعلى.
PERMISSION_CATALOG: dict[str, str] = {
    "ui_panel": "read",
    "storage_read": "read",
    "clipboard_read": "read",
    "storage_write": "write",
    "clipboard_write": "write",
    "notifications": "write",
    "network_fetch": "network",
    "automation_run": "critical",
    "secrets_access": "critical",
}

_RISK_ORDER = {"read": 0, "write": 1, "network": 2, "critical": 3}

_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_.-]{1,63}$")
_VERSION_RE = re.compile(r"^[0-9]+\.[0-9]+(\.[0-9]+)?([-+][0-9A-Za-z.-]{1,32})?$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_MANIFEST_NAME = "plugin.json"


@dataclass(frozen=True)
class GuardConfig:
    """سياسة الحارس — قابلة للتخصيص لكن الافتراضي مغلق دائمًا."""

    allowed_permissions: frozenset[str] = frozenset(PERMISSION_CATALOG)
    max_risk: str = "critical"
    trusted_origins: frozenset[str] = frozenset()
    require_integrity: bool = True
    max_manifest_bytes: int = 65_536
    max_package_files: int = 256
    max_package_bytes: int = 26_214_400
    max_scan_dirs: int = 200

    def allows_risk(self, risk: str) -> bool:
        return _RISK_ORDER.get(risk, 99) <= _RISK_ORDER.get(self.max_risk, 3)


@dataclass(frozen=True)
class GuardDecision:
    allowed: bool
    reasons: tuple[str, ...]
    permissions: tuple[str, ...] = ()
    max_observed_risk: str = "none"


@dataclass(frozen=True)
class AdmitResult:
    manifest: dict[str, Any] | None
    manifest_decision: GuardDecision
    package_decision: GuardDecision
    allowed: bool
    reasons: tuple[str, ...]


def _deny(*reasons: str) -> GuardDecision:
    return GuardDecision(allowed=False, reasons=tuple(dict.fromkeys(reasons)))


def _risk_of(permissions: Iterable[str]) -> str:
    worst = -1
    for permission in permissions:
        worst = max(worst, _RISK_ORDER.get(PERMISSION_CATALOG.get(permission, ""), -1))
    if worst < 0:
        return "unknown"
    for name, rank in _RISK_ORDER.items():
        if rank == worst:
            return name
    return "unknown"


def load_manifest(raw: bytes | str, config: GuardConfig) -> tuple[dict[str, Any] | None, str | None]:
    """يفك رقيعة JSON بحجم محدود ويرفض غير الكائنات — فشل مغلق."""
    if isinstance(raw, str):
        data = raw.encode("utf-8")
    elif isinstance(raw, (bytes, bytearray)):
        data = bytes(raw)
    else:
        return None, "manifest_not_bytes"
    if len(data) > config.max_manifest_bytes:
        return None, "manifest_too_large"
    try:
        manifest = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None, "manifest_invalid_json"
    if not isinstance(manifest, dict):
        return None, "manifest_not_object"
    return manifest, None


def _safe_entry_point(value: Any) -> bool:
    if not isinstance(value, str) or not value or len(value) > 200:
        return False
    entry = Path(value)
    if entry.is_absolute() or ".." in entry.parts:
        return False
    if entry.suffix != ".py":
        return False
    if any(part.startswith(".") for part in entry.parts):
        return False
    return True


def _safe_rel_path(value: Any) -> bool:
    """مسار نسبي آمن داخل حزمة: بلا مطلق، بلا ..، بلا أجزاء مخفية أو فارغة."""
    if not isinstance(value, str) or not value or len(value) > 300:
        return False
    path = Path(value)
    if path.is_absolute() or not path.parts or ".." in path.parts:
        return False
    if any(part in ("", ".") for part in path.parts):
        return False
    if any(part.startswith(".") for part in path.parts):
        return False
    return True


def evaluate_manifest(manifest: Mapping[str, Any], config: GuardConfig) -> GuardDecision:
    """يتحقق من المخطط والصلاحيات وأصل الحزمة ونقطة الدخول — بلا أي وصول شبكة."""
    reasons: list[str] = []

    name = manifest.get("name")
    if not isinstance(name, str) or not _NAME_RE.fullmatch(name):
        reasons.append("invalid_field:name")

    version = manifest.get("version")
    if not isinstance(version, str) or not _VERSION_RE.fullmatch(version):
        reasons.append("invalid_field:version")

    if manifest.get("api_version") != SUPPORTED_API_VERSION:
        reasons.append("unsupported_api_version")

    clean_perms: tuple[str, ...] = ()
    permissions = manifest.get("permissions")
    if not isinstance(permissions, list) or not permissions or not all(isinstance(p, str) for p in permissions):
        reasons.append("invalid_field:permissions")
    else:
        clean_perms = tuple(dict.fromkeys(permissions))
        for permission in clean_perms:
            if permission not in PERMISSION_CATALOG:
                reasons.append("unknown_permission:" + permission)
            elif permission not in config.allowed_permissions:
                reasons.append("permission_not_allowed:" + permission)

    origin = manifest.get("origin")
    if not isinstance(origin, str) or not origin or len(origin) > 200:
        reasons.append("invalid_field:origin")
    elif origin not in config.trusted_origins:
        reasons.append("origin_untrusted")

    if not _safe_entry_point(manifest.get("entry_point")):
        reasons.append("unsafe_entry_point")

    for arabic_field in ("display_name_ar", "description_ar"):
        value = manifest.get(arabic_field)
        if value is not None and (not isinstance(value, str) or len(value) > 500):
            reasons.append("invalid_field:" + arabic_field)

    if reasons:
        return _deny(*reasons)

    risk = _risk_of(clean_perms)
    if not config.allows_risk(risk):
        return _deny("risk_above_policy:" + risk)

    return GuardDecision(allowed=True, reasons=("ok",), permissions=clean_perms, max_observed_risk=risk)


def verify_package(files: Mapping[str, bytes], manifest: Mapping[str, Any], config: GuardConfig) -> GuardDecision:
    """يتحقق من حدود الحزمة وبصمات SHA-256 المثبتة داخل الرقيعة — فشل مغلق."""
    if len(files) > config.max_package_files:
        return _deny("too_many_files")

    total = 0
    for path, blob in files.items():
        if not _safe_rel_path(path):
            return _deny("unsafe_path_in_package:" + str(path)[:120])
        if not isinstance(blob, (bytes, bytearray)):
            return _deny("file_not_bytes:" + str(path)[:120])
        total += len(blob)
        if total > config.max_package_bytes:
            return _deny("package_too_large")

    integrity = manifest.get("integrity")
    if config.require_integrity:
        if not isinstance(integrity, dict):
            return _deny("integrity_missing")
        if integrity.get("algorithm") != "sha256":
            return _deny("integrity_algorithm_unsupported")
        digests = integrity.get("files")
        if not isinstance(digests, dict) or not digests:
            return _deny("integrity_empty")

        listed: set[str] = set()
        for path, digest in digests.items():
            if not _safe_rel_path(path):
                return _deny("unsafe_path_in_manifest:" + str(path)[:120])
            if not isinstance(digest, str) or not _SHA256_RE.fullmatch(digest):
                return _deny("bad_digest_format:" + str(path)[:120])
            listed.add(path)
            blob = files.get(path)
            if blob is None:
                return _deny("missing_file:" + str(path)[:120])
            if hashlib.sha256(bytes(blob)).hexdigest() != digest:
                return _deny("digest_mismatch:" + str(path)[:120])

        for path in files:
            if path not in listed:
                return _deny("unlisted_file:" + str(path)[:120])

    return GuardDecision(allowed=True, reasons=("ok",))


def admit_plugin(raw_manifest: bytes | str, files: Mapping[str, bytes], config: GuardConfig) -> AdmitResult:
    """البوابة الموحدة: رقيعة + ملفات الحزمة → قرار واحد. لا شيء يُسمح إلا بتحقق كامل."""
    manifest, error = load_manifest(raw_manifest, config)
    if error is not None:
        denial = _deny(error)
        return AdmitResult(None, denial, _deny("not_evaluated"), False, denial.reasons)
    manifest_decision = evaluate_manifest(manifest, config)
    if not manifest_decision.allowed:
        package_decision = _deny("not_evaluated")
        return AdmitResult(None, manifest_decision, package_decision, False, manifest_decision.reasons)
    package_decision = verify_package(files, manifest, config)
    reasons = tuple(dict.fromkeys((*manifest_decision.reasons, *package_decision.reasons)))
    return AdmitResult(manifest, manifest_decision, package_decision, package_decision.allowed, reasons)


def summarize_plugin(manifest: Mapping[str, Any]) -> dict[str, Any]:
    """إسقاط آمن للبيانات فقط — بلا مسارات مطلقة ولا حقول غير معروفة."""
    permissions = manifest.get("permissions") or ()
    return {
        "name": manifest.get("name"),
        "version": manifest.get("version"),
        "origin": manifest.get("origin"),
        "permissions": tuple(permissions),
        "risk": _risk_of(permissions),
        "display_name_ar": manifest.get("display_name_ar"),
        "description_ar": manifest.get("description_ar"),
    }


def _read_pinned_files(plugin_dir: Path, manifest: Mapping[str, Any], config: GuardConfig) -> dict[str, bytes]:
    """يقرأ الملفات المثبتة في الرقيعة فقط، بعدد محدود، للتحقق من بصماتها."""
    files: dict[str, bytes] = {}
    integrity = manifest.get("integrity")
    if not isinstance(integrity, dict) or not isinstance(integrity.get("files"), dict):
        return files
    for rel_path in list(integrity["files"].keys())[: config.max_package_files]:
        if not _safe_rel_path(rel_path):
            continue
        file_path = plugin_dir / rel_path
        try:
            if file_path.is_file():
                files[rel_path] = file_path.read_bytes()
        except OSError:
            continue
    return files


def scan_local_plugins(root: Path, config: GuardConfig) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """اكتشاف محلي عبر الحارس نفسه: كل رقيعة تُقيَّم وتُتحقق بصماتها قبل الظهور."""
    allowed: list[dict[str, Any]] = []
    denied: list[dict[str, Any]] = []
    root = Path(root)
    try:
        if not root.is_dir():
            return allowed, denied
        directories = [child for child in sorted(root.iterdir()) if child.is_dir()]
    except OSError:
        return allowed, [{"directory": "*", "reasons": ("root_unreadable",)}]

    truncated = len(directories) > config.max_scan_dirs
    for plugin_dir in directories[: config.max_scan_dirs]:
        manifest_path = plugin_dir / _MANIFEST_NAME
        try:
            if not manifest_path.is_file():
                denied.append({"directory": plugin_dir.name, "reasons": ("manifest_missing",)})
                continue
            raw = manifest_path.read_bytes()
        except OSError:
            denied.append({"directory": plugin_dir.name, "reasons": ("manifest_unreadable",)})
            continue
        manifest, error = load_manifest(raw, config)
        if error is not None:
            denied.append({"directory": plugin_dir.name, "reasons": (error,)})
            continue
        manifest_decision = evaluate_manifest(manifest, config)
        if not manifest_decision.allowed:
            denied.append({"directory": plugin_dir.name, "reasons": manifest_decision.reasons})
            continue
        files = _read_pinned_files(plugin_dir, manifest, config)
        package_decision = verify_package(files, manifest, config)
        if not package_decision.allowed:
            denied.append({"directory": plugin_dir.name, "reasons": package_decision.reasons})
            continue
        meta = summarize_plugin(manifest)
        meta["directory"] = plugin_dir.name
        allowed.append(meta)

    if truncated:
        denied.append({"directory": "*", "reasons": ("scan_limit_reached",)})
    return allowed, denied


__all__ = [
    "SUPPORTED_API_VERSION",
    "PERMISSION_CATALOG",
    "GuardConfig",
    "GuardDecision",
    "AdmitResult",
    "load_manifest",
    "evaluate_manifest",
    "verify_package",
    "admit_plugin",
    "summarize_plugin",
    "scan_local_plugins",
]

