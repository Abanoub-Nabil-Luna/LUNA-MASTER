"""Deterministic report packager for export bundles (pure, bounded).

Assembles named text sections into one export package with a stable order,
exact-once section ids, per-section and whole-package SHA-256 digests, and a
machine-checkable manifest. لا شبكة ولا قرص — الحزمة تُبنى وتُفحص في الذاكرة،
وكل قرار فيها حتمي قابل لإعادة الإنتاج.

Design:
- PackageSection مجمّدة: معرف بنمط صارم، عنوان، متن، ترتيب إدراج؛
- ReportPackager.add: معرف مكرر أو تجاوز سقف الأقسام أو متن أطول من حده
  يرفع خطأ برمز واضح — بلا إسكات صامت؛
- build(): يعيد الحزمة: الأقسام بترتيب الإدخال، البصمات، وبيان الحزمة؛
- verify_package: يعيد فحص البصمات والترتيب ويعيد قائمة أكواد المشاكل؛
- render_package: عرض عربي حتمي (نفس الحزمة = نفس النص).
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

# حدود صارمة.
_MAX_SECTIONS = 100
_MAX_BODY = 50_000
_MAX_TITLE = 200
_ID_PATTERN = re.compile(r"^[a-z][a-z0-9_-]{1,63}$")


class PackagerError(ValueError):
    """خطأ بناء حزمة التقرير أو فحصها: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def sha256_hex(text: str) -> str:
    """بصمة SHA-256 سداسية لنص (UTF-8)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class PackageSection:
    """قسم واحد من الحزمة: معرف وعنوان ومتن."""

    section_id: str
    title: str
    body: str

    def __post_init__(self) -> None:
        if not isinstance(self.section_id, str) or not _ID_PATTERN.match(self.section_id):
            raise PackagerError("section_id_invalid", "معرف القسم يجب أن يطابق النمط " + _ID_PATTERN.pattern)
        if not isinstance(self.title, str) or not self.title.strip() or len(self.title) > _MAX_TITLE:
            raise PackagerError("title_invalid", "عنوان القسم نص غير فارغ ضمن السقف")
        if not isinstance(self.body, str) or len(self.body) > _MAX_BODY:
            raise PackagerError("body_invalid", "متن القسم نص ضمن السقف: " + str(_MAX_BODY))

    @property
    def digest(self) -> str:
        """بصمة القسم: المعرف + العنوان + المتن (فاصل صريح)."""
        return sha256_hex(self.section_id + "\n" + self.title + "\n" + self.body)


@dataclass(frozen=True)
class PackageManifest:
    """بيان الحزمة: عدد الأقسام وبصماتها وبصمة الحزمة الكلية."""

    section_ids: tuple[str, ...]
    section_digests: tuple[str, ...]
    package_digest: str


@dataclass(frozen=True)
class ReportPackage:
    """حزمة مكتملة: أقسام بترتيب الإدخال + بيان قابل للفحص."""

    sections: tuple[PackageSection, ...]
    manifest: PackageManifest

    @property
    def package_digest(self) -> str:
        return self.manifest.package_digest


class ReportPackager:
    """باني حزم تقارير حتمي: إدراج بترتيب ثابت وفحص ذاتي كامل."""

    def __init__(self) -> None:
        self._sections: list[PackageSection] = []
        self._ids: set[str] = set()

    def add(self, section: PackageSection) -> None:
        """يضيف قسمًا جديدًا؛ التكرار والتجاوز للسقف يرفعان خطأ صريحًا."""
        if not isinstance(section, PackageSection):
            raise PackagerError("section_invalid", "القسم يجب أن يكون PackageSection")
        if section.section_id in self._ids:
            raise PackagerError("section_duplicate", "معرف القسم مكرر: " + section.section_id)
        if len(self._sections) >= _MAX_SECTIONS:
            raise PackagerError("capacity_full", "سقف الأقسام ممتلئ: " + str(_MAX_SECTIONS))
        self._sections.append(section)
        self._ids.add(section.section_id)

    def __len__(self) -> int:
        return len(self._sections)

    def build(self) -> ReportPackage:
        """يبني الحزمة النهائية؛ الحزمة الفارغة ممنوعة (بلا معنى للتصدير)."""
        if not self._sections:
            raise PackagerError("empty_package", "لا تُبنى حزمة بلا أقسام")
        sections = tuple(self._sections)
        digests = tuple(section.digest for section in sections)
        package_digest = sha256_hex("\n".join(digests))
        manifest = PackageManifest(
            section_ids=tuple(section.section_id for section in sections),
            section_digests=digests,
            package_digest=package_digest,
        )
        return ReportPackage(sections=sections, manifest=manifest)


def verify_package(package: ReportPackage) -> tuple[str, ...]:
    """يعيد فحص الحزمة ذاتيًا: قائمة أكواد مشاكل فارغة تعني حزمة سليمة."""
    if not isinstance(package, ReportPackage):
        raise PackagerError("package_invalid", "الفحص يتطلب ReportPackage")
    issues: list[str] = []
    if not package.sections:
        issues.append("empty_package")
        return tuple(issues)
    recomputed = tuple(section.digest for section in package.sections)
    if recomputed != package.manifest.section_digests:
        issues.append("section_digest_mismatch")
    if tuple(section.section_id for section in package.sections) != package.manifest.section_ids:
        issues.append("section_order_mismatch")
    package_digest = sha256_hex("\n".join(recomputed))
    if package_digest != package.manifest.package_digest:
        issues.append("package_digest_mismatch")
    return tuple(issues)


def render_package(package: ReportPackage) -> str:
    """يرندر الحزمة عربيًا بشكل حتمي."""
    if not isinstance(package, ReportPackage):
        raise PackagerError("package_invalid", "المُرندَر يجب أن يكون ReportPackage")
    lines = [
        "حزمة التقرير — أقسام: " + str(len(package.sections))
        + " | بصمة الحزمة: " + package.package_digest[:12]
    ]
    for section in package.sections:
        lines.append("## " + section.title + " (" + section.section_id + ")")
        lines.append(section.body)
        lines.append("[بصمة: " + section.digest[:12] + "]")
    return "\n".join(lines)


__all__ = [
    "PackagerError",
    "PackageSection",
    "PackageManifest",
    "ReportPackage",
    "ReportPackager",
    "verify_package",
    "render_package",
    "sha256_hex",
]
