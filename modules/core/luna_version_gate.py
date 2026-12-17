"""Semantic-version parsing, comparison, and constraint gate (pure, exact).

A complete semver 2.0.0 comparator for LUNA's version gates: parse exact
triples with optional prerelease identifiers, compare per the spec (numeric
identifiers before alphanumerics, shorter prerelease set loses), and evaluate
constraints (==, !=, <, <=, >, >=, ^, ~) with honest failure codes. بلا
اعتماديات خارجية ولا تقديرات — كل قاعدة في المواصفة قابلة للاختبار.

Design:
- Version مجمّدة: ثلاثية رقمية + معرفات إصدار مسبق (نصية/رقمية مميزة)؛
- parse_version: يرفع أكواد أخطاء دقيقة (بنية، نطاق، معرف فارغ)؛
- compare(a, b): -1/0/1 حسب المواصفة؛
- satisfies(version, constraint): قيود مفردة مفصولة بفواصل — كلها يجب
  أن تتحقق؛ ^ و~ يحترمان قواعد النطاقات المعروفة؛
- render_gate: حكم عربي حتمي.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import total_ordering

# حدود ومعجم صريح.
_NUM_RE = re.compile(r"^(0|[1-9][0-9]*)$")
_CONSTRAINT_RE = re.compile(r"^(==|!=|<=|>=|<|>|\^|~)\s*(.+)$")


class VersionGateError(ValueError):
    """خطأ تحليل إصدار أو قيد: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _parse_core(core: str, code_prefix: str) -> tuple[int, int, int]:
    parts = core.split(".")
    if len(parts) != 3:
        raise VersionGateError(code_prefix + "_structure", "الإصدار يجب أن يكون ثلاثية: " + core)
    numbers: list[int] = []
    for part in parts:
        if not _NUM_RE.match(part):
            raise VersionGateError(code_prefix + "_numeric", "مكون غير رقمي أو بصفر بادئ: " + part)
        if int(part) > 999_999:
            raise VersionGateError(code_prefix + "_range", "مكون الإصدار يتجاوز السقف: " + part)
        numbers.append(int(part))
    return (numbers[0], numbers[1], numbers[2])


@dataclass(frozen=True)
@total_ordering
class Version:
    """إصدار دلالي: ثلاثية رقمية ومعرفات إصدار مسبق اختيارية."""

    major: int
    minor: int
    patch: int
    prerelease: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in ("major", "minor", "patch"):
            value = getattr(self, name)
            if not isinstance(value, int) or isinstance(value, bool) or value < 0 or value > 999_999:
                raise VersionGateError(name + "_invalid", name + " يجب أن يكون عددًا ضمن السقف")
        for identifier in self.prerelease:
            if not isinstance(identifier, str) or not identifier:
                raise VersionGateError("prerelease_invalid", "معرفات الإصدار المسبق نصوص غير فارغة")
            if not re.match(r"^[0-9A-Za-z-]+$", identifier):
                raise VersionGateError("prerelease_invalid", "معرف غير صالح: " + identifier)

    @property
    def stable(self) -> bool:
        return not self.prerelease

    def _core_key(self) -> tuple[int, int, int]:
        return (self.major, self.minor, self.patch)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return self._core_key() == other._core_key() and self._pre_key() == other._pre_key()

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        if self._core_key() != other._core_key():
            return self._core_key() < other._core_key()
        return self._pre_key() < other._pre_key()

    def _pre_key(self) -> tuple:
        """مفتاح مقارنة الإصدار المسبق حسب المواصفة.

        النسخة المستقرة تتفوق على أي إصدار مسبق؛ المعرف الرقمي يُقارن رقميًا
        وهو أدنى من النصي؛ المجموعة الأقصر تخسر عند تساوي البادئة.
        """
        if not self.prerelease:
            return (1,)
        parts: list[tuple] = []
        for identifier in self.prerelease:
            if identifier.isdigit():
                parts.append((0, int(identifier), ""))
            else:
                parts.append((1, 0, identifier))
        return (0, tuple(parts))

    def __str__(self) -> str:
        base = "{}.{}.{}".format(self.major, self.minor, self.patch)
        if self.prerelease:
            base += "-" + ".".join(self.prerelease)
        return base


def parse_version(text: str) -> Version:
    """يحلل نص إصدار دلالي بدقة، أو يرفع خطأ برمز واضح."""
    if not isinstance(text, str) or not text.strip():
        raise VersionGateError("version_invalid", "نص الإصدار يجب أن يكون نصًا غير فارغ")
    cleaned = text.strip()
    if "+" in cleaned:
        raise VersionGateError("build_metadata_unsupported", "بيانات البناء غير مدعومة في البوابات")
    core, _, prerelease_part = cleaned.partition("-")
    major, minor, patch = _parse_core(core, "version")
    prerelease: tuple[str, ...] = ()
    if prerelease_part:
        identifiers = tuple(prerelease_part.split("."))
        if any(not identifier for identifier in identifiers):
            raise VersionGateError("prerelease_empty", "معرف إصدار مسبق فارغ")
        prerelease = identifiers
    return Version(major=major, minor=minor, patch=patch, prerelease=prerelease)


def compare(first: Version, second: Version) -> int:
    """يقارن إصدارين: -1 و0 و1 حسب المواصفة."""
    if not isinstance(first, Version) or not isinstance(second, Version):
        raise VersionGateError("version_invalid", "المقارنة تتطلب إصدارين Version")
    if first == second:
        return 0
    return -1 if first < second else 1


def _satisfies_single(version: Version, constraint: str) -> bool:
    """يقيّم قيدًا مفردًا على إصدار."""
    match = _CONSTRAINT_RE.match(constraint.strip())
    if not match:
        raise VersionGateError("constraint_invalid", "قيد غير مفهوم: " + constraint)
    operator, target_text = match.group(1), match.group(2).strip()
    target = parse_version(target_text)
    order = compare(version, target)
    if operator == "==":
        return order == 0
    if operator == "!=":
        return order != 0
    if operator == "<":
        return order < 0
    if operator == "<=":
        return order <= 0
    if operator == ">":
        return order > 0
    if operator == ">=":
        return order >= 0
    if operator == "^":
        # نسبي للأحدث المتوافق: نفس الرقم الرئيسي، وما بعده لا يتجاوز الهدف.
        if version.major != target.major:
            return False
        if (version.minor, version.patch) < (target.minor, target.patch):
            return False
        return target.major > 0 or version.minor == target.minor
    # ~: نفس الرقم الرئيسي والثانوي، ورقعي لا يتجاوز الهدف.
    return version.major == target.major and version.minor == target.minor and version.patch >= target.patch


def satisfies(version: Version, constraints: str) -> bool:
    """يقيّم قيودًا مفصولة بفواصل — كلها يجب أن تتحقق (و)."""
    if not isinstance(version, Version):
        raise VersionGateError("version_invalid", "التقييم يتطلب Version")
    if not isinstance(constraints, str) or not constraints.strip():
        raise VersionGateError("constraint_invalid", "سلسلة القيود نص غير فارغ")
    return all(_satisfies_single(version, part) for part in constraints.split(","))


def render_gate(version: Version, constraints: str) -> str:
    """حكم بوابة إصدار عربي حتمي."""
    if not isinstance(version, Version):
        raise VersionGateError("version_invalid", "المُرندَر يتطلب Version")
    verdict = "مقبول" if satisfies(version, constraints) else "مرفوض"
    return "بوابة الإصدار — " + str(version) + " مقابل (" + constraints + "): " + verdict


__all__ = [
    "VersionGateError",
    "Version",
    "parse_version",
    "compare",
    "satisfies",
    "render_gate",
]
