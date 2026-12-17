# -*- coding: utf-8 -*-
"""حراسة الإضافات قبل التحميل/التثبيت — نظام #25 (extension_marketplace).

يكمل هذا الحارس البند الناقص في سجل التدقيق: «حراسة الإضافات قبل التحميل
(صلاحيات + أصل الحزمة)». ويعيد استخدام الموجود دون أي ازدواج:

- سياسة الثقة من «loky_trust_policy» (تواقيع Sigstore + أصل الحزمة كقرار
  قبول/رفض مفروض) تُطبَّق هنا على كل إضافة قبل أي تحميل أو تثبيت.
- مستويات الصلاحيات المركزية من «modules.foundation.contracts» هي المرجع
  الوحيد لأسماء الصلاحيات؛ أي قدرة معلنة غير مفهومة → رفض (fail-closed).
- الاكتشاف المحلي المدموج سابقًا (PR #413 عبر «scan_local_plugin_folders»
  في modules.ui.local_plugin_discovery) يُستدعى كما هو، ثم يمر كل مرشح
  على الحارس نفسه قبل عرضه كجاهز للتثبيت.
- فاحص المهارات القرائي «scan_skill_directory» (features/loky_skill_security)
  يُستخدم للمجلدات المحلية الشبيهة بالمهارات مع حد مخاطر قابل للضبط.

القاعدة: لا تحميل، لا تثبيت، ولا كشف مسار تنفيذ قبل قرار هذا الحارس،
والرفض يحمل أسبابه العربية كاملة. الطبقة نقية قابلة للاختبار بالكامل.
"""
from __future__ import annotations

from pathlib import Path
from dataclasses import dataclass
from typing import Any, Callable, Mapping

try:
    from modules.core.integrations.loky_trust_policy import (
        ORIGIN_GITHUB_RELEASE,
        ORIGIN_LOCAL_FOLDER,
        PackageOrigin,
        TrustPolicy,
        decision_from_signature,
        evaluate_package_trust,
    )
except ImportError:  # pragma: no cover - استيراد مسطح تاريخي
    from loky_trust_policy import (  # type: ignore[no-redef]
        ORIGIN_GITHUB_RELEASE,
        ORIGIN_LOCAL_FOLDER,
        PackageOrigin,
        TrustPolicy,
        decision_from_signature,
        evaluate_package_trust,
    )

__all__ = [
    "ExtensionGuardError", "ExtensionBlockedError",
    "ExtensionGuardPolicy", "GuardCheck", "ExtensionGuardDecision", "ExtensionGuard",
    "DEFAULT_ALLOWED_WORKFLOW_PATHS",
]

DEFAULT_ALLOWED_WORKFLOW_PATHS = (".github/workflows/release.yml",)
_MAX_DECLARED_ITEMS = 16


class ExtensionGuardError(RuntimeError):
    """خطأ في تشغيل الحارس نفسه (بنية سياسة أو اعتماديات مفقودة)."""


class ExtensionBlockedError(ExtensionGuardError):
    """قرار حراسة رافض — الرسالة تجمع كل الأسباب العربية."""


@dataclass(frozen=True)
class ExtensionGuardPolicy:
    """حدود ما يجوز للإضافة أن تعلنه ومن أين تأتي — تُبنى من جهة المالك."""

    allowed_permissions: tuple = ("plugin_execute",)
    allowed_capabilities: tuple = ()
    allow_local_folder: bool = True
    allowed_repositories: tuple = ()
    require_signature_for_remote: bool = True
    allowed_workflow_paths: tuple = DEFAULT_ALLOWED_WORKFLOW_PATHS
    block_on_skill_risk_score: int = 50

    def to_dict(self) -> dict:
        return {
            "allowed_permissions": list(self.allowed_permissions),
            "allowed_capabilities": list(self.allowed_capabilities),
            "allow_local_folder": self.allow_local_folder,
            "allowed_repositories": list(self.allowed_repositories),
            "require_signature_for_remote": self.require_signature_for_remote,
            "allowed_workflow_paths": list(self.allowed_workflow_paths),
            "block_on_skill_risk_score": self.block_on_skill_risk_score,
        }


@dataclass(frozen=True)
class GuardCheck:
    """فحص مفرد داخل قرار الحارس — اسم ثابت للبرمجة وسبب عربي للعرض."""

    name: str
    passed: bool
    detail_ar: str = ""


@dataclass(frozen=True)
class ExtensionGuardDecision:
    """قرار الحارس النهائي لإضافة واحدة — يُفرض عبر require_allowed."""

    allowed: bool
    extension_id: str
    version: str
    origin_kind: str
    checks: tuple = ()
    effective_permissions: tuple = ()

    @property
    def reasons_ar(self) -> tuple:
        return tuple(c.detail_ar for c in self.checks if not c.passed and c.detail_ar)

    def require_allowed(self) -> "ExtensionGuardDecision":
        """يفرض القرار: الرفض يرفع ExtensionBlockedError برسالة عربية جامعة."""
        if not self.allowed:
            reasons = "؛ ".join(self.reasons_ar) or "قرار رفض بلا تفاصيل."
            raise ExtensionBlockedError("رُفضت الإضافة قبل التحميل: " + reasons)
        return self

    def to_dict(self) -> dict:
        return {
            "allowed": self.allowed,
            "extension_id": self.extension_id,
            "version": self.version,
            "origin_kind": self.origin_kind,
            "effective_permissions": list(self.effective_permissions),
            "checks": [
                {"name": c.name, "passed": c.passed, "detail_ar": c.detail_ar}
                for c in self.checks
            ],
            "reasons_ar": list(self.reasons_ar),
        }


def _default_contracts():
    """عقود الهوية من WasmPluginRuntime (PLUGIN_ID_RE/VERSION_RE) — None عند الفشل."""
    try:
        from modules.core.integrations.loky_plugin_runtime import PLUGIN_ID_RE, VERSION_RE
    except ImportError:  # pragma: no cover - استيراد مسطح تاريخي
        try:
            from loky_plugin_runtime import PLUGIN_ID_RE, VERSION_RE  # type: ignore[no-redef]
        except ImportError:
            return None
    return PLUGIN_ID_RE, VERSION_RE


def _default_permission_levels():
    """مستويات الصلاحيات من العقد المركزي — المرجع الوحيد؛ None عند الفشل."""
    try:
        from modules.foundation.contracts import PERMISSION_LEVELS
    except ImportError:  # pragma: no cover - استيراد مسطح تاريخي
        try:
            from contracts import PERMISSION_LEVELS  # type: ignore[no-redef]
        except ImportError:
            return None
    return tuple(PERMISSION_LEVELS)


def _default_discovery():
    """الاكتشاف المحلي المدموج في PR #413 — يُستدعى كما هو بلا إعادة تنفيذ."""
    try:
        from modules.ui.local_plugin_discovery import scan_local_plugin_folders
    except ImportError:  # pragma: no cover - استيراد مسطح تاريخي
        try:
            from local_plugin_discovery import scan_local_plugin_folders  # type: ignore[no-redef]
        except ImportError:
            raise ExtensionGuardError(
                "تعذر تحميل وحدة اكتشاف الإضافات المحلية (modules.ui.local_plugin_discovery)."
            ) from None
    return scan_local_plugin_folders


def _default_skill_scanner():
    """الفاحص القرائي المحدود للمهارات — None عند الفشل (يُرفض fail-closed)."""
    try:
        from modules.core.features.loky_skill_security import scan_skill_directory
    except ImportError:  # pragma: no cover - استيراد مسطح تاريخي
        try:
            from loky_skill_security import scan_skill_directory  # type: ignore[no-redef]
        except ImportError:
            return None
    return scan_skill_directory


class ExtensionGuard:
    """حارس ما قبل التحميل: صلاحيات معلنة + أصل الحزمة، فوق الاكتشاف المحلي الموجود."""

    def __init__(
        self,
        policy: ExtensionGuardPolicy | None = None,
        *,
        permission_levels=None,
        contracts_loader: Callable | None = None,
        permissions_loader: Callable | None = None,
        discovery_fn: Callable | None = None,
        skill_scanner: Callable | None = None,
    ) -> None:
        self.policy = policy if policy is not None else ExtensionGuardPolicy()
        self._permission_levels_injected = permission_levels
        self._contracts_loader = contracts_loader if contracts_loader is not None else _default_contracts
        self._permissions_loader = permissions_loader if permissions_loader is not None else _default_permission_levels
        self._discovery_fn = discovery_fn
        self._skill_scanner = skill_scanner

    # ------------------------------ سياسة الثقة ------------------------------

    def _trust_policy_for(self, origin_kind: str) -> TrustPolicy:
        """سياسة الثقة المناسبة لنوع الأصل — المحلي بلا توقيع والبعيد بتوقيع مفروض."""
        if origin_kind == ORIGIN_LOCAL_FOLDER:
            if not self.policy.allow_local_folder:
                return TrustPolicy(
                    allowed_repositories=(),
                    allowed_origin_kinds=(ORIGIN_GITHUB_RELEASE,),
                    require_signature=True,
                )
            return TrustPolicy(
                allowed_repositories=(),
                allowed_origin_kinds=(ORIGIN_LOCAL_FOLDER,),
                require_signature=False,
            )
        return TrustPolicy(
            allowed_repositories=tuple(self.policy.allowed_repositories),
            allowed_origin_kinds=(ORIGIN_GITHUB_RELEASE,),
            allowed_workflow_paths=tuple(self.policy.allowed_workflow_paths),
            require_signature=bool(self.policy.require_signature_for_remote),
            require_release_tag=True,
        )

    def _origin_check(self, *, origin: PackageOrigin, signature_result) -> GuardCheck:
        policy = self._trust_policy_for(origin.kind)
        if signature_result is not None:
            decision = decision_from_signature(signature_result, policy)
        else:
            decision = evaluate_package_trust(origin=origin, policy=policy)
        if decision.accepted:
            return GuardCheck("origin_and_signature", True)
        detail = "؛ ".join(decision.reasons_ar) or "قرار رفض من سياسة الثقة."
        return GuardCheck("origin_and_signature", False, detail)

    # ------------------------------ الهوية والصلاحيات ------------------------------

    def _identity_check(self, manifest: Mapping) -> tuple:
        contracts = self._contracts_loader()
        plugin_id = str(manifest.get("id") or "")
        version = str(manifest.get("version") or "")
        if contracts is None:
            return GuardCheck(
                "identity_valid", False,
                "تعذر تحميل عقود الحزم (PLUGIN_ID_RE/VERSION_RE)؛ الرفض مقصود (fail-closed).",
            ), plugin_id, version
        id_re, version_re = contracts
        if not id_re.fullmatch(plugin_id):
            return GuardCheck(
                "identity_valid", False,
                "معرّف الإضافة لا يطابق عقد الحزم (أحرف صغيرة وأرقام و.- فقط).",
            ), plugin_id, version
        if not version_re.fullmatch(version):
            return GuardCheck(
                "identity_valid", False,
                "إصدار الإضافة لا يطابق العقد الدلالي (X.Y.Z).",
            ), plugin_id, version
        return GuardCheck("identity_valid", True), plugin_id, version

    def _permissions_checks(self, manifest: Mapping, levels) -> tuple:
        """فحصا الصلاحيات: شرعية المعلن ثم احتواؤه ضمن سياسة الحارس."""
        if levels is None:
            detail = "تعذر تحميل مستويات الصلاحيات المركزية؛ الرفض مقصود (fail-closed)."
            return [GuardCheck("permissions_contract_available", False, detail)], ()
        declared_raw = manifest.get("permissions")
        if declared_raw is None:
            declared_raw = manifest.get("capabilities")
        if declared_raw is None:
            declared_raw = ()
        if isinstance(declared_raw, str):
            declared_raw = (declared_raw,)
        if not isinstance(declared_raw, (list, tuple)):
            return [GuardCheck(
                "permissions_declared_legal", False,
                "الصلاحيات المعلنة يجب أن تكون قائمة نصوص.",
            )], ()
        if len(declared_raw) > _MAX_DECLARED_ITEMS:
            return [GuardCheck(
                "permissions_declared_legal", False,
                "عدد الصلاحيات المعلنة تجاوز الحد المسموح.",
            )], ()
        levels_set = set(levels)
        allowed_capabilities = set(self.policy.allowed_capabilities)
        effective: list = []
        problems: list = []
        for item in declared_raw:
            token = str(item or "").strip()
            if not token:
                continue
            if token in levels_set:
                if token not in effective:
                    effective.append(token)
            elif token in allowed_capabilities:
                # أي قدرة خاصة تعني سطح تنفيذ كود — تُشترط plugin_execute.
                if "plugin_execute" not in effective:
                    effective.append("plugin_execute")
            else:
                problems.append(token)
        if problems:
            return [GuardCheck(
                "permissions_declared_legal", False,
                "قدرات غير معروفة أو غير مسموحة في manifest (مرفوضة fail-closed): "
                + ", ".join(sorted(set(problems))) + ".",
            )], ()
        if "plugin_execute" not in effective:
            effective.append("plugin_execute")  # الحزمة القابلة للتثبيت سطح تنفيذ إلزاميًا.
        return [GuardCheck("permissions_declared_legal", True)], tuple(sorted(effective))

    # ------------------------------ القرار الرئيسي ------------------------------

    def guard_manifest(
        self,
        *,
        manifest: Mapping,
        origin: PackageOrigin,
        signature_result=None,
        source_sha256: str | None = None,
        expected_source_sha256: str | None = None,
    ) -> ExtensionGuardDecision:
        """قرار ما قبل التحميل: هوية + أصل/توقيع + صلاحيات + تثبيت بصمة اختياري."""
        checks: list = []
        if not isinstance(manifest, Mapping):
            manifest = {}
            checks.append(GuardCheck(
                "manifest_is_mapping", False,
                "manifest الإضافة ليس كائن بيانات صالحًا.",
            ))
        else:
            checks.append(GuardCheck("manifest_is_mapping", True))

        identity_check, plugin_id, version = self._identity_check(manifest)
        checks.append(identity_check)
        checks.append(self._origin_check(origin=origin, signature_result=signature_result))

        permission_checks, effective = self._permissions_checks(
            manifest, self._permission_levels()
        )
        checks.extend(permission_checks)
        if permission_checks[0].passed:
            allowed = set(self.policy.allowed_permissions)
            extra = sorted(set(effective) - allowed)
            if extra:
                checks.append(GuardCheck(
                    "permissions_within_policy", False,
                    "صلاحيات معلنة خارج ما تسمح به سياسة الحارس: " + ", ".join(extra) + ".",
                ))
            else:
                checks.append(GuardCheck("permissions_within_policy", True))
        else:
            checks.append(GuardCheck(
                "permissions_within_policy", False,
                "توقف فحص السياسة لأن شرعية الصلاحيات المعلنة لم تثبت.",
            ))

        if expected_source_sha256:
            actual = str(source_sha256 or "").strip().lower()
            expected = str(expected_source_sha256).strip().lower()
            if not actual or actual != expected:
                checks.append(GuardCheck(
                    "source_hash_pinned", False,
                    "بصمة كود الإضافة لا تطابق البصمة المراجعة؛ رُفضت قبل التثبيت.",
                ))
            else:
                checks.append(GuardCheck("source_hash_pinned", True))

        allowed_final = all(check.passed for check in checks)
        return ExtensionGuardDecision(
            allowed=allowed_final,
            extension_id=plugin_id,
            version=version,
            origin_kind=origin.kind,
            checks=tuple(checks),
            effective_permissions=tuple(effective),
        )

    # ------------------------------ مهارات محلية ------------------------------

    def guard_skill_directory(self, *, directory, origin: PackageOrigin) -> ExtensionGuardDecision:
        """حارس مجلد مهارة محلي: أصل + فحص قرائي محدود بعتبة مخاطر."""
        checks: list = [self._origin_check(origin=origin, signature_result=None)]
        scanner = self._skill_scanner if self._skill_scanner is not None else _default_skill_scanner()
        if scanner is None:
            checks.append(GuardCheck(
                "skill_scan_available", False,
                "تعذر تحميل الفاحص القرائي للمهارات؛ الرفض مقصود (fail-closed).",
            ))
        else:
            try:
                report = scanner(directory)
            except Exception as exc:
                checks.append(GuardCheck(
                    "skill_scan_completed", False,
                    "فشل الفحص القرائي للمهارة (" + type(exc).__name__ + ")؛ رُفضت قبل التحميل.",
                ))
                report = None
            if report is not None:
                checks.append(GuardCheck("skill_scan_completed", True))
                risk = int(report.get("risk_score") or 0)
                findings = report.get("findings") or []
                critical = [f for f in findings if str(f.get("severity")) == "critical"]
                if critical:
                    checks.append(GuardCheck(
                        "skill_risk_within_limit", False,
                        "مؤشرات حرجة في محتوى المهارة (" + str(len(critical)) + ")؛ رُفضت قبل التحميل.",
                    ))
                elif risk >= int(self.policy.block_on_skill_risk_score):
                    checks.append(GuardCheck(
                        "skill_risk_within_limit", False,
                        "درجة مخاطر المهارة (" + str(risk) + ") تجاوزت الحد المسموح ("
                        + str(self.policy.block_on_skill_risk_score) + ").",
                    ))
                else:
                    checks.append(GuardCheck("skill_risk_within_limit", True))
        return ExtensionGuardDecision(
            allowed=all(check.passed for check in checks),
            extension_id=str(Path(str(directory)).name or ""),
            version="",
            origin_kind=origin.kind,
            checks=tuple(checks),
            effective_permissions=(),
        )

    # --------------------------- اكتشاف محلي مُحرَّس ---------------------------

    def guard_local_discovery(self, folders, *, runtime=None, plugins_root=None) -> dict:
        """يمرر المجلدات على الاكتشاف المحلي الموجود (PR #413) ثم يحرس كل مرشح.

        لا يكرر منطق المسح إطلاقًا: النتيجة نفسها من scan_local_plugin_folders
        مع قرار حارس لكل عنصر مكتشف قبل اعتباره جاهزًا للتثبيت.
        """
        scan = self._discovery_fn if self._discovery_fn is not None else _default_discovery()
        result = scan(folders, runtime=runtime, plugins_root=plugins_root)
        if not isinstance(result, dict):
            raise ExtensionGuardError("نتيجة الاكتشاف المحلي ليست قاموسًا صالحًا.")
        allowed: list = []
        blocked: list = []
        for item in (result.get("discovered") or []):
            if not isinstance(item, dict):
                continue
            manifest = {
                "id": item.get("id"),
                "version": item.get("version"),
                "name": item.get("name"),
                "capabilities": tuple(item.get("capabilities") or ()),
            }
            origin = PackageOrigin.local_folder(str(item.get("path") or ""))
            decision = self.guard_manifest(manifest=manifest, origin=origin)
            if decision.allowed:
                allowed.append({"item": item, "guard": decision.to_dict()})
            else:
                blocked.append({
                    "id": str(item.get("id") or ""),
                    "path": str(item.get("path") or ""),
                    "reasons_ar": list(decision.reasons_ar),
                })
        return {
            "allowed": allowed,
            "blocked": blocked,
            "skipped": list(result.get("skipped") or []),
        }

    # ------------------------------ أدوات مساندة ------------------------------

    def _permission_levels(self):
        if self._permission_levels_injected is not None:
            return tuple(self._permission_levels_injected)
        return self._permissions_loader()

    @staticmethod
    def require_installable(decision: ExtensionGuardDecision) -> ExtensionGuardDecision:
        """يفرض قرار الحارس قبل أي استدعاء لتثبيت/تحميل فعلي."""
        return decision.require_allowed()
