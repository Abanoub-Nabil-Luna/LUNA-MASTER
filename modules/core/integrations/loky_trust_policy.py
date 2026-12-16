# -*- coding: utf-8 -*-
"""سياسة ثقة حزم/إضافات كاملة — نظام #6 (security_governance).

تكمل هذه الوحدة البند الناقص في سجل التدقيق: «سياسة ثقة حزم/إضافات كاملة
(تواقيع + أصل الحزمة)». البنية التحتية للتوقيع موجودة في
«modules/core/integrations/loky_plugin_signatures.py» (تحقق Sigstore مربوط
بهوية GitHub Actions المثبتة)، وهذه الطبقة تبني فوقها قرار قبول/رفض مفروضًا
يمتثل له كل مسار تثبيت قبل أي تحميل أو تشغيل.

المبادئ الصارمة:
- الرفض هو الوضع الافتراضي (fail-closed): أصل غير معروف، أو توقيع مفقود أو
  غير موثق، أو مستودع خارج القائمة المسموحة → رفض صريح بأسباب عربية.
- هوية الأصل (repository/workflow_path/workflow_ref) تُقرأ من نتيجة التحقق
  التوقيعي نفسها كما أثبتها Sigstore، ولا يُقبل ادعاء مستقل من المتصل يخالفها.
- طبقة قرار نقية: بلا شبكة، بلا ملفات، بلا تنفيذ — قابلة للاختبار بالكامل،
  وتُستدعى قبل أي حركة تثبيت فعلية.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Mapping

__all__ = [
    "ORIGIN_GITHUB_RELEASE", "ORIGIN_LOCAL_FOLDER", "ORIGIN_UNKNOWN",
    "KNOWN_ORIGIN_KINDS", "DEFAULT_WORKFLOW_PATHS",
    "TrustPolicyError", "TrustPolicyViolation",
    "PackageOrigin", "TrustPolicy", "TrustCheck", "TrustDecision",
    "origin_from_mapping", "policy_from_mapping",
    "evaluate_package_trust", "decision_from_signature",
]

ORIGIN_GITHUB_RELEASE = "github_release"
ORIGIN_LOCAL_FOLDER = "local_folder"
ORIGIN_UNKNOWN = "unknown"
KNOWN_ORIGIN_KINDS = (ORIGIN_GITHUB_RELEASE, ORIGIN_LOCAL_FOLDER, ORIGIN_UNKNOWN)

# مسارات workflow المسموحة افتراضيًا — مطابقة لهوية الإصدار المثبتة في loky_plugin_signatures.
DEFAULT_WORKFLOW_PATHS = (".github/workflows/release.yml",)

_REPOSITORY_RE = re.compile(
    "^[A-Za-z0-9][A-Za-z0-9_.-]{0,98}[A-Za-z0-9]/[A-Za-z0-9][A-Za-z0-9_.-]{0,98}[A-Za-z0-9]$"
)
_SHA256_RE = re.compile("^[0-9a-f]{64}$")
_MAX_REPOSITORIES = 64
_MAX_WORKFLOW_PATHS = 8


class TrustPolicyError(RuntimeError):
    """خطأ في بناء سياسة الثقة أو في معطياتها."""


class TrustPolicyViolation(TrustPolicyError):
    """قرار رفض مفروض — تحمل الرسالة كل الأسباب العربية دفعة واحدة."""


@dataclass(frozen=True)
class PackageOrigin:
    """أصل الحزمة كما يُعلَن عند الاستدعاء؛ يُفحص ضد هوية التوقيع المثبتة."""

    kind: str = ORIGIN_UNKNOWN
    repository: str = ""
    workflow_name: str = ""
    workflow_path: str = ""
    workflow_ref: str = ""
    local_path: str = ""
    url: str = ""

    def __post_init__(self) -> None:
        if self.kind not in KNOWN_ORIGIN_KINDS:
            raise TrustPolicyError("نوع أصل الحزمة غير معروف: " + str(self.kind))

    @classmethod
    def github_release(cls, *, repository: str, workflow_name: str,
                       workflow_path: str, workflow_ref: str, url: str = "") -> "PackageOrigin":
        """أصل إصدار موقَّع من GitHub Actions (نفس هوية Sigstore المثبتة)."""
        return cls(
            kind=ORIGIN_GITHUB_RELEASE,
            repository=str(repository or ""),
            workflow_name=str(workflow_name or ""),
            workflow_path=str(workflow_path or ""),
            workflow_ref=str(workflow_ref or ""),
            url=str(url or ""),
        )

    @classmethod
    def local_folder(cls, local_path: str) -> "PackageOrigin":
        """أصل مجلد محلي يحدده المستخدم (مسح/تثبيت بلا شبكة)."""
        return cls(kind=ORIGIN_LOCAL_FOLDER, local_path=str(local_path or ""))

    @classmethod
    def unknown(cls, url: str = "") -> "PackageOrigin":
        """أصل غير معروف — يُرفض دائمًا في القرار."""
        return cls(kind=ORIGIN_UNKNOWN, url=str(url or ""))

    def to_dict(self) -> dict:
        return {
            "kind": self.kind,
            "repository": self.repository,
            "workflow_name": self.workflow_name,
            "workflow_path": self.workflow_path,
            "workflow_ref": self.workflow_ref,
            "local_path": self.local_path,
            "url": self.url,
        }


@dataclass(frozen=True)
class TrustPolicy:
    """حدود قبول الحزم — تُبنى مرة من جهة المالك وتُقرأ فقط وقت القرار."""

    allowed_repositories: tuple = ()
    allowed_origin_kinds: tuple = (ORIGIN_GITHUB_RELEASE,)
    allowed_workflow_paths: tuple = DEFAULT_WORKFLOW_PATHS
    require_signature: bool = True
    require_release_tag: bool = True
    pinned_archive_sha256: str = ""

    def __post_init__(self) -> None:
        repos = tuple(self.allowed_repositories)
        if len(repos) > _MAX_REPOSITORIES:
            raise TrustPolicyError("قائمة المستودعات المسموحة تجاوزت الحد الأقصى.")
        for repo in repos:
            if not isinstance(repo, str) or not _REPOSITORY_RE.fullmatch(repo):
                raise TrustPolicyError(
                    "مستودع في القائمة المسموحة غير صالح (المطلوب owner/repository): " + repr(repo)
                )
        kinds = tuple(self.allowed_origin_kinds)
        if not kinds:
            raise TrustPolicyError(
                "قائمة أنواع الأصول المسموحة فارغة؛ اختر نوعًا واحدًا على الأقل أو ارفض كل شيء صراحة."
            )
        for kind in kinds:
            if kind not in KNOWN_ORIGIN_KINDS or kind == ORIGIN_UNKNOWN:
                raise TrustPolicyError("لا يجوز السماح بنوع أصل غير معروف في السياسة: " + repr(kind))
        paths = tuple(self.allowed_workflow_paths)
        if not paths:
            raise TrustPolicyError("قائمة مسارات workflow المسموحة فارغة؛ ارفض البعيد صراحة بدل ذلك.")
        if len(paths) > _MAX_WORKFLOW_PATHS:
            raise TrustPolicyError("قائمة مسارات workflow تجاوزت الحد الأقصى.")
        for path in paths:
            if (
                not isinstance(path, str)
                or not path.startswith(".github/workflows/")
                or not path.endswith((".yml", ".yaml"))
            ):
                raise TrustPolicyError("مسار workflow في السياسة غير صالح: " + repr(path))
        pin = str(self.pinned_archive_sha256 or "").strip().lower()
        if pin and not _SHA256_RE.fullmatch(pin):
            raise TrustPolicyError("بصمة الحزمة المثبتة في السياسة ليست SHA-256 سداسيًا صحيحًا.")

    def to_dict(self) -> dict:
        return {
            "allowed_repositories": list(self.allowed_repositories),
            "allowed_origin_kinds": list(self.allowed_origin_kinds),
            "allowed_workflow_paths": list(self.allowed_workflow_paths),
            "require_signature": self.require_signature,
            "require_release_tag": self.require_release_tag,
            "pinned_archive_sha256": self.pinned_archive_sha256,
        }


@dataclass(frozen=True)
class TrustCheck:
    """فحص مفرد داخل القرار — اسم ثابت للبرمجة وسبب عربي للعرض."""

    name: str
    passed: bool
    detail_ar: str = ""


@dataclass(frozen=True)
class TrustDecision:
    """قرار قبول/رفض نهائي — يُستعمل كما هو أو يُفرض عبر require_accepted."""

    accepted: bool
    origin_kind: str
    checks: tuple = ()
    signature_repository: str = ""
    signature_workflow_ref: str = ""
    archive_sha256: str = ""

    @property
    def reasons_ar(self) -> tuple:
        return tuple(c.detail_ar for c in self.checks if not c.passed and c.detail_ar)

    def require_accepted(self) -> "TrustDecision":
        """يفرض القرار: الرفض يرفع TrustPolicyViolation برسالة عربية جامعة."""
        if not self.accepted:
            reasons = "؛ ".join(self.reasons_ar) or "قرار رفض بلا تفاصيل."
            raise TrustPolicyViolation("رُفضت الحزمة قبل التثبيت: " + reasons)
        return self

    def to_dict(self) -> dict:
        return {
            "accepted": self.accepted,
            "origin_kind": self.origin_kind,
            "signature_repository": self.signature_repository,
            "signature_workflow_ref": self.signature_workflow_ref,
            "archive_sha256": self.archive_sha256,
            "checks": [
                {"name": c.name, "passed": c.passed, "detail_ar": c.detail_ar}
                for c in self.checks
            ],
            "reasons_ar": list(self.reasons_ar),
        }


def origin_from_mapping(data) -> PackageOrigin:
    """بناء أصل من قاموس آمن — الأنواع الخاطئة تُرفض ولا تُتجاهل."""
    if data is None:
        return PackageOrigin.unknown()
    if not isinstance(data, Mapping):
        raise TrustPolicyError("أصل الحزمة يجب أن يكون قاموسًا.")
    kind = str(data.get("kind") or ORIGIN_UNKNOWN)
    return PackageOrigin(
        kind=kind,
        repository=str(data.get("repository") or ""),
        workflow_name=str(data.get("workflow_name") or ""),
        workflow_path=str(data.get("workflow_path") or ""),
        workflow_ref=str(data.get("workflow_ref") or ""),
        local_path=str(data.get("local_path") or ""),
        url=str(data.get("url") or ""),
    )


def policy_from_mapping(data) -> TrustPolicy:
    """بناء سياسة من قاموس إعدادات جهة المالك — تحقق صارم بأخطاء عربية."""
    if data is None:
        return TrustPolicy()
    if not isinstance(data, Mapping):
        raise TrustPolicyError("سياسة الثقة يجب أن تكون قاموسًا.")

    def string_tuple(key):
        raw = data.get(key)
        if raw is None:
            return None
        if isinstance(raw, str):
            return (raw,)
        if isinstance(raw, (list, tuple)):
            return tuple(str(item) for item in raw)
        raise TrustPolicyError("قيمة " + key + " في السياسة يجب أن تكون نصًا أو قائمة.")

    kwargs: dict = {}
    repos = string_tuple("allowed_repositories")
    if repos is not None:
        kwargs["allowed_repositories"] = repos
    kinds = string_tuple("allowed_origin_kinds")
    if kinds is not None:
        kwargs["allowed_origin_kinds"] = kinds
    paths = string_tuple("allowed_workflow_paths")
    if paths is not None:
        kwargs["allowed_workflow_paths"] = paths
    if "require_signature" in data:
        kwargs["require_signature"] = bool(data["require_signature"])
    if "require_release_tag" in data:
        kwargs["require_release_tag"] = bool(data["require_release_tag"])
    if data.get("pinned_archive_sha256"):
        kwargs["pinned_archive_sha256"] = str(data["pinned_archive_sha256"]).strip().lower()
    return TrustPolicy(**kwargs)


def _signature_identity(signature_result):
    """استخراج هوية الأصل المثبتة من نتيجة Sigstore، أو None إن لم تُثبت."""
    if not isinstance(signature_result, Mapping):
        return None
    if signature_result.get("verified") is not True:
        return None
    if str(signature_result.get("method") or "") != "sigstore":
        return None
    repository = str(signature_result.get("repository") or "")
    workflow_name = str(signature_result.get("workflow_name") or "")
    workflow_path = str(signature_result.get("workflow_path") or "")
    workflow_ref = str(signature_result.get("workflow_ref") or "")
    if not repository or not workflow_path or not workflow_ref:
        return None
    return {
        "repository": repository,
        "workflow_name": workflow_name,
        "workflow_path": workflow_path,
        "workflow_ref": workflow_ref,
    }


def evaluate_package_trust(
    *,
    origin: PackageOrigin,
    policy: TrustPolicy,
    signature_result=None,
    archive_sha256: str | None = None,
) -> TrustDecision:
    """القرار الكامل: أصل معلن + سياسة + نتيجة توقيع → قبول/رفض مفروض.

    قوائم السماح تُطبَّق على الهوية التي أثبتها التوقيع (وليس على الادعاء)،
    وأي تعارض بين الادعاء والهوية المثبتة يعني رفضًا فوريًا.
    """
    checks: list = []
    identity = _signature_identity(signature_result)
    sig_repo = (identity or {}).get("repository", "")
    sig_path = (identity or {}).get("workflow_path", "")
    sig_ref = (identity or {}).get("workflow_ref", "")
    archive = str(archive_sha256 or "").strip().lower()

    if origin.kind == ORIGIN_UNKNOWN:
        checks.append(TrustCheck(
            "origin_known", False,
            "أصل الحزمة غير معروف؛ الرفض هو الافتراضي (fail-closed).",
        ))
    else:
        checks.append(TrustCheck("origin_known", True))

    if origin.kind in policy.allowed_origin_kinds:
        checks.append(TrustCheck("origin_kind_allowed", True))
    else:
        checks.append(TrustCheck(
            "origin_kind_allowed", False,
            "نوع أصل الحزمة غير مسموح في السياسة: " + origin.kind,
        ))

    if origin.kind == ORIGIN_GITHUB_RELEASE:
        if identity is None:
            if policy.require_signature:
                checks.append(TrustCheck(
                    "signature_verified", False,
                    "لا توجد نتيجة توقيع Sigstore موثقة؛ التوقيع إلزامي لحزم GitHub.",
                ))
            else:
                checks.append(TrustCheck(
                    "signature_verified", True,
                    "السياسة لا تطلب توقيعًا؛ تحذير: يُسمح بحزم بلا إثبات أصل.",
                ))
        else:
            checks.append(TrustCheck("signature_verified", True))
            if origin.repository and origin.repository != sig_repo:
                checks.append(TrustCheck(
                    "origin_matches_signature", False,
                    "الأصل المعلن (" + origin.repository + ") لا يطابق هوية التوقيع ("
                    + sig_repo + ").",
                ))
            if origin.workflow_path and sig_path and origin.workflow_path != sig_path:
                checks.append(TrustCheck(
                    "origin_matches_signature", False,
                    "مسار workflow المعلن لا يطابق ما أثبته التوقيع.",
                ))
            if origin.workflow_ref and sig_ref and origin.workflow_ref != sig_ref:
                checks.append(TrustCheck(
                    "origin_matches_signature", False,
                    "مرجع الإصدار المعلن لا يطابق ما أثبته التوقيع.",
                ))
            if sig_repo not in policy.allowed_repositories:
                checks.append(TrustCheck(
                    "repository_allowed", False,
                    "المستودع (" + sig_repo + ") خارج القائمة المسموحة في السياسة.",
                ))
            else:
                checks.append(TrustCheck("repository_allowed", True))
            if sig_path not in policy.allowed_workflow_paths:
                checks.append(TrustCheck(
                    "workflow_path_allowed", False,
                    "مسار workflow (" + sig_path + ") غير مسموح في السياسة.",
                ))
            else:
                checks.append(TrustCheck("workflow_path_allowed", True))
            if policy.require_release_tag and not sig_ref.startswith("refs/tags/"):
                checks.append(TrustCheck(
                    "release_tag_required", False,
                    "مرجع الإصدار يجب أن يكون refs/tags/<tag> وليس: " + sig_ref,
                ))
            else:
                checks.append(TrustCheck("release_tag_required", True))
    elif origin.kind == ORIGIN_LOCAL_FOLDER:
        if policy.require_signature:
            checks.append(TrustCheck(
                "signature_verified", False,
                "السياسة تطلب توقيعًا والحزم المحلية لا تحمل توقيع Sigstore؛ "
                "اسمح بالمجلدات المحلية بسياسة صريحة بلا توقيع أو استخدم حزمة موقعة.",
            ))
        else:
            checks.append(TrustCheck("signature_verified", True))
        if not origin.local_path.strip():
            checks.append(TrustCheck(
                "local_path_present", False,
                "مسار المجلد المحلي فارغ؛ لا يمكن قبول أصل بلا مسار.",
            ))
        else:
            checks.append(TrustCheck("local_path_present", True))

    pin = policy.pinned_archive_sha256
    if pin:
        if not archive:
            checks.append(TrustCheck(
                "archive_pinned", False,
                "السياسة تثبت بصمة SHA-256 للحزمة ولم تُقدَّم أي بصمة للفحص.",
            ))
        elif archive != pin:
            checks.append(TrustCheck(
                "archive_pinned", False,
                "بصمة الحزمة لا تطابق البصمة المثبتة في السياسة؛ رُفضت.",
            ))
        else:
            checks.append(TrustCheck("archive_pinned", True))

    accepted = all(check.passed for check in checks)
    return TrustDecision(
        accepted=accepted,
        origin_kind=origin.kind,
        checks=tuple(checks),
        signature_repository=sig_repo,
        signature_workflow_ref=sig_ref,
        archive_sha256=archive,
    )


def decision_from_signature(signature_result, policy: TrustPolicy, *, archive_sha256: str | None = None) -> TrustDecision:
    """المدخل الآمن المفضل: ابنِ الأصل من نتيجة التحقق التوقيعي نفسها ثم قرّر.

    لا يُمرَّر أي ادعاء أصل من المتصل؛ الهوية تأتي حصريًا من نتيجة Sigstore،
    ونتيجة توقيع مفقودة أو غير موثقة تعني أصلًا غير معروف → رفض.
    """
    identity = _signature_identity(signature_result)
    if identity is None:
        origin = PackageOrigin.unknown()
    else:
        origin = PackageOrigin.github_release(
            repository=identity["repository"],
            workflow_name=identity["workflow_name"],
            workflow_path=identity["workflow_path"],
            workflow_ref=identity["workflow_ref"],
        )
    return evaluate_package_trust(
        origin=origin,
        policy=policy,
        signature_result=signature_result,
        archive_sha256=archive_sha256,
    )
