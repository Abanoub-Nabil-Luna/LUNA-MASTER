"""Local extension discovery: manifest validation + bounded index (#25 glue).

System #25 audit gap: "حراسة الإضافات قبل التحميل ثم اكتشاف الإضافات محليًا".
The guard side (permission catalog, digest pinning, origin trust) lives in
loky_plugin_guard; this module adds the missing DISCOVERY side as a pure layer:

- ExtensionManifest: strictly validated manifest schema (id, semver version,
  declared permissions, relative entrypoint, optional content digest).
- scan(): tolerant pass over (path, raw_json_text) entries — malformed or
  non-conforming files become DiscoveryIssues, valid files become manifests.
- DiscoveryIndex: bounded registry with dedupe by id; enabling requires a
  pinned digest (fail-closed hand-off point to the guard), and risky
  permissions are flagged for the guard to scrutinize.
- check_host_compatibility(): semver-aware minimum host version check.

No filesystem access here: raw manifest texts are passed in by the caller,
keeping discovery testable and the guard independent.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, replace
from typing import Any, Iterable, Mapping

__all__ = [
    "KNOWN_PERMISSIONS",
    "RISKY_PERMISSIONS",
    "DiscoveryError",
    "DiscoveryIndex",
    "DiscoveryIssue",
    "ExtensionManifest",
    "ScanReport",
    "check_host_compatibility",
    "render_scan",
]

KNOWN_PERMISSIONS = frozenset(
    {"read_files", "write_files", "network", "clipboard", "microphone", "camera", "shell", "startup"}
)
RISKY_PERMISSIONS = frozenset({"shell", "network", "camera", "microphone"})

_MAX_MANIFESTS = 500
_MAX_ISSUES = 200
_MAX_JSON_CHARS = 65_536

_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,63}$")
_NAME_RE = re.compile(r"^\S(.*\S)?$")
_VERSION_RE = re.compile(r"^[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}$")
_DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
_ENTRYPOINT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9/._-]*\.py$")


class DiscoveryError(ValueError):
    """خطأ في اكتشاف الإضافات مع رمز سبب قابل للفحص."""

    def __init__(self, reason: str, detail: str = "") -> None:
        super().__init__(f"{reason}" + (f": {detail}" if detail else ""))
        self.reason = reason


@dataclass(frozen=True)
class DiscoveryIssue:
    """ملاحظة فحص لملف بيانات رفض الدخول — موثقة لا صامتة."""

    path: str
    code: str
    detail: str = ""


@dataclass(frozen=True)
class ExtensionManifest:
    """بيانات إضافة مجمّدة ومتحقق منها — بلا أي تنفيذ أو تحميل."""

    extension_id: str
    name: str
    version: str
    permissions: "tuple[str, ...]"
    entrypoint: str
    source_path: str
    min_host_version: str = "*"
    content_digest: "str | None" = None

    def __post_init__(self) -> None:
        if not isinstance(self.extension_id, str) or not _ID_RE.match(self.extension_id):
            raise DiscoveryError("extension_id_invalid", str(self.extension_id)[:40])
        if not isinstance(self.name, str) or not _NAME_RE.match(self.name) or len(self.name) > 80:
            raise DiscoveryError("name_invalid")
        if not isinstance(self.version, str) or not _VERSION_RE.match(self.version):
            raise DiscoveryError("version_invalid", str(self.version)[:20])
        if not isinstance(self.permissions, tuple) or not all(p in KNOWN_PERMISSIONS for p in self.permissions):
            raise DiscoveryError("permission_unknown", str(self.permissions)[:80])
        if len(set(self.permissions)) != len(self.permissions):
            raise DiscoveryError("permission_duplicate")
        if not isinstance(self.entrypoint, str) or not _ENTRYPOINT_RE.match(self.entrypoint) or ".." in self.entrypoint:
            raise DiscoveryError("entrypoint_invalid", str(self.entrypoint)[:60])
        if not isinstance(self.source_path, str) or not self.source_path or len(self.source_path) > 300:
            raise DiscoveryError("source_path_invalid")
        if self.min_host_version != "*" and not _VERSION_RE.match(self.min_host_version):
            raise DiscoveryError("min_host_version_invalid", str(self.min_host_version)[:20])
        if self.content_digest is not None and (not isinstance(self.content_digest, str) or not _DIGEST_RE.match(self.content_digest)):
            raise DiscoveryError("digest_invalid")

    @property
    def risky_permissions(self) -> "tuple[str, ...]":
        """الأذونات عالية الخطورة المعلنة — تُسلَّم للحارس قبل أي تفعيل."""
        return tuple(p for p in self.permissions if p in RISKY_PERMISSIONS)


@dataclass(frozen=True)
class ScanReport:
    """نتيجة فحص حتمية: بيانات صالحة + ملاحظات مرتبة (المسار ثم الكود)."""

    manifests: "tuple[ExtensionManifest, ...]"
    issues: "tuple[DiscoveryIssue, ...]"


_REQUIRED_KEYS = frozenset({"extension_id", "name", "version", "permissions", "entrypoint"})
_OPTIONAL_KEYS = frozenset({"min_host_version", "content_digest"})


def _parse_manifest_text(path: str, raw: str) -> "ExtensionManifest | DiscoveryIssue":
    """تحليل نص بيانات واحد: نجاح = manifest، فشل = ملاحظة موثقة."""
    if not isinstance(path, str) or not path:
        return DiscoveryIssue(path=str(path)[:60], code="path_invalid")
    if not isinstance(raw, str) or not raw.strip():
        return DiscoveryIssue(path=path, code="manifest_empty")
    if len(raw) > _MAX_JSON_CHARS:
        return DiscoveryIssue(path=path, code="manifest_too_large")
    try:
        data = json.loads(raw)
    except ValueError:
        return DiscoveryIssue(path=path, code="manifest_not_json")
    if not isinstance(data, Mapping):
        return DiscoveryIssue(path=path, code="manifest_not_object")
    keys = set(data.keys())
    if keys - (_REQUIRED_KEYS | _OPTIONAL_KEYS):
        return DiscoveryIssue(path=path, code="manifest_extra_keys", detail=",".join(sorted(keys - (_REQUIRED_KEYS | _OPTIONAL_KEYS))))
    if _REQUIRED_KEYS - keys:
        return DiscoveryIssue(path=path, code="manifest_missing_keys", detail=",".join(sorted(_REQUIRED_KEYS - keys)))
    permissions = data["permissions"]
    if isinstance(permissions, list):
        permissions = tuple(permissions)
    try:
        return ExtensionManifest(
            extension_id=data["extension_id"],
            name=data["name"],
            version=data["version"],
            permissions=permissions,
            entrypoint=data["entrypoint"],
            source_path=path,
            min_host_version=data.get("min_host_version", "*"),
            content_digest=data.get("content_digest"),
        )
    except DiscoveryError as error:
        return DiscoveryIssue(path=path, code=error.reason)


def scan(entries: Any) -> ScanReport:
    """فحص متسامح: كل ملف ينتهي إما بيانات صالحة أو ملاحظة — لا استثناءات."""
    if not isinstance(entries, (list, tuple)):
        raise DiscoveryError("entries_not_list")
    manifests: "list[ExtensionManifest]" = []
    issues: "list[DiscoveryIssue]" = []
    seen_ids: "dict[str, str]" = {}
    for entry in entries:
        if len(issues) >= _MAX_ISSUES:
            break
        if not isinstance(entry, tuple) or len(entry) != 2:
            issues.append(DiscoveryIssue(path="?", code="entry_not_pair"))
            continue
        path, raw = entry
        if not isinstance(path, str) or not isinstance(raw, str):
            # عنصر زوج بنوع خاطئ: ملاحظة موثقة بدل تمريره للتحليل.
            issues.append(DiscoveryIssue(path=str(path)[:60], code="entry_not_pair"))
            continue
        parsed = _parse_manifest_text(path, raw)
        if isinstance(parsed, DiscoveryIssue):
            issues.append(parsed)
            continue
        previous = seen_ids.get(parsed.extension_id)
        if previous is not None:
            # تكرار معرف: تعارض موثق — لا الكتمان ولا الكتابة فوق.
            issues.append(DiscoveryIssue(path=parsed.source_path, code="extension_id_conflict", detail="أول ظهور: " + previous))
            continue
        seen_ids[parsed.extension_id] = parsed.source_path
        manifests.append(parsed)
    manifests.sort(key=lambda m: m.extension_id)
    issues.sort(key=lambda i: (i.path, i.code, i.detail))
    return ScanReport(manifests=tuple(manifests), issues=tuple(issues))


class DiscoveryIndex:
    """فهرس محدود للبيانات الصالحة — التفعيل يتطلب بصمة مثبتة (فشل مغلق)."""

    def __init__(self, *, max_manifests: int = _MAX_MANIFESTS) -> None:
        if isinstance(max_manifests, bool) or not isinstance(max_manifests, int) or not 1 <= max_manifests <= 10_000:
            raise DiscoveryError("max_manifests_invalid")
        self._max = max_manifests
        self._by_id: "dict[str, ExtensionManifest]" = {}
        self._enabled: "dict[str, bool]" = {}

    def ingest(self, report: ScanReport) -> int:
        """إدخال نتيجة فحص: المكرر بالمعرف في الفهرس يُرفض صراحةً."""
        if not isinstance(report, ScanReport):
            raise DiscoveryError("report_not_object")
        added = 0
        for manifest in report.manifests:
            if manifest.extension_id in self._by_id:
                raise DiscoveryError("extension_id_conflict", manifest.extension_id)
            if len(self._by_id) >= self._max:
                raise DiscoveryError("capacity_full")
            self._by_id[manifest.extension_id] = manifest
            self._enabled[manifest.extension_id] = False
            added += 1
        return added

    def enable(self, extension_id: str) -> bool:
        """تفعيل يتطلب بصمة محتوى مثبتة — بلا بصمة لا تفعيل (يد الحارس)."""
        manifest = self._by_id.get(extension_id)
        if manifest is None:
            raise DiscoveryError("extension_unknown", str(extension_id)[:40])
        if not manifest.content_digest:
            raise DiscoveryError("digest_required_to_enable")
        self._enabled[extension_id] = True
        return True

    def disable(self, extension_id: str) -> bool:
        if extension_id not in self._by_id:
            raise DiscoveryError("extension_unknown", str(extension_id)[:40])
        self._enabled[extension_id] = False
        return False

    def get(self, extension_id: str) -> ExtensionManifest:
        manifest = self._by_id.get(extension_id)
        if manifest is None:
            raise DiscoveryError("extension_unknown", str(extension_id)[:40])
        return manifest

    def is_enabled(self, extension_id: str) -> bool:
        if extension_id not in self._by_id:
            raise DiscoveryError("extension_unknown", str(extension_id)[:40])
        return self._enabled[extension_id]

    def risky_enabled(self) -> "tuple[str, ...]":
        """معرفات مفعّلة تحمل أذونات عالية الخطورة — قائمة مراجعة للسجل."""
        return tuple(sorted(
            ext_id for ext_id, manifest in self._by_id.items()
            if self._enabled.get(ext_id) and manifest.risky_permissions
        ))

    def summary(self) -> "dict[str, Any]":
        return {
            "total": len(self._by_id),
            "enabled": sum(1 for v in self._enabled.values() if v),
            "risky_enabled": len(self.risky_enabled()),
        }

    @property
    def size(self) -> int:
        return len(self._by_id)


def check_host_compatibility(manifest: ExtensionManifest, host_version: str) -> bool:
    """مقارنة semver حتمية: إصدار المضيف >= الحد الأدنى للإضافة."""
    if not isinstance(manifest, ExtensionManifest):
        raise DiscoveryError("manifest_not_object")
    minimum = manifest.min_host_version
    if minimum == "*":
        return True
    if not isinstance(host_version, str) or not _VERSION_RE.match(host_version):
        raise DiscoveryError("host_version_invalid", str(host_version)[:20])
    host = tuple(int(part) for part in host_version.split("."))
    required = tuple(int(part) for part in minimum.split("."))
    return host >= required


def render_scan(report: Any) -> str:
    """عرض عربي حتمي لنتيجة الفحص — للسجلات والمراجعات فقط، بلا أي I/O."""
    if not isinstance(report, ScanReport):
        raise DiscoveryError("report_not_object")
    lines = ["فحص الإضافات — صالحة: {} | ملاحظات: {}".format(len(report.manifests), len(report.issues))]
    for manifest in report.manifests:
        risky = " [أذونات-حساسة]" if manifest.risky_permissions else ""
        digest = "بصمة-مثبتة" if manifest.content_digest else "بلا-بصمة"
        lines.append("- {} {} v{} ({}){}".format(manifest.extension_id, manifest.name, manifest.version, digest, risky))
    for issue in report.issues:
        lines.append("! {} [{}] {}".format(issue.path, issue.code, issue.detail))
    return "\n".join(lines)

