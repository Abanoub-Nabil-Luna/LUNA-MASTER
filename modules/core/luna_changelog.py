"""Deterministic changelog generator from ordered change entries (pure).

Turns an ordered list of change entries into a clean changelog: تجميع حسب
النوع (ميزة/إصلاح/توثيق/كسر)، إصدارات متتالية بترتيب زمني صارم، منع
الإدخالات المكررة حرفيًا، وترتيب حتمي كامل داخل كل قسم. لا قراءة جيت ولا
شبكة — المستدعي يمرر الإدخالات، والوحدة تحقق وتجمع وترندر.

Design:
- ChangeEntry: نوع ضمن معجم، وصف غير فارغ، إصدار، طابع زمني؛
- ChangelogBuilder: إدخالات بإصدارات موجودة مسبقًا فقط؛ الإصدار الجديد
  يفتح قسمًا مرتبًا زمنيًا تصاعديًا؛ التكرار الحرفي داخل الإصدار يرفض؛
- build(): أقسام حتمية — أنواع بترتيب المعجم الثابت، أوصاف مرتبة؛
- render_changelog: عرض عربي حتمي.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# حدود ومعجم صريح.
_MAX_ENTRIES = 1000
_MAX_VERSION = 40
_MAX_TEXT = 400

KIND_FEATURE = "feature"
KIND_FIX = "fix"
KIND_DOCS = "docs"
KIND_BREAKING = "breaking"
KINDS = (KIND_FEATURE, KIND_FIX, KIND_DOCS, KIND_BREAKING)


class ChangelogError(ValueError):
    """خطأ بناء سجل التغييرات: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class ChangeEntry:
    """تغيير واحد: نوع، وصف، إصدار، وطابع زمني."""

    kind: str
    description: str
    version: str
    at_ms: int

    def __post_init__(self) -> None:
        if self.kind not in KINDS:
            raise ChangelogError("kind_invalid", "نوع التغيير خارج المعجم: " + str(self.kind))
        if not isinstance(self.description, str) or not self.description.strip() or len(self.description) > _MAX_TEXT:
            raise ChangelogError("description_invalid", "الوصف نص غير فارغ ضمن السقف")
        if not isinstance(self.version, str) or not self.version.strip() or len(self.version) > _MAX_VERSION:
            raise ChangelogError("version_invalid", "الإصدار نص غير فارغ ضمن السقف")
        if not isinstance(self.at_ms, int) or isinstance(self.at_ms, bool) or self.at_ms < 0:
            raise ChangelogError("time_invalid", "الطابع الزمني عدد مللي غير سالب")


@dataclass
class _VersionBucket:
    """سلة إصدار: إدخالاتها ووقت أول ظهور لها."""

    first_seen_ms: int
    entries: list[ChangeEntry] = field(default_factory=list)


class ChangelogBuilder:
    """باني سجل تغييرات: تحقق، منع تكرار حرفي، وتجميع حتمي."""

    def __init__(self) -> None:
        self._buckets: dict[str, _VersionBucket] = {}
        self._seen: set[tuple[str, str, str]] = set()

    def add(self, entry: ChangeEntry) -> None:
        """يضيف تغييرًا؛ التكرار الحرفي داخل الإصدار يرفض صراحةً."""
        if not isinstance(entry, ChangeEntry):
            raise ChangelogError("entry_invalid", "الإضافة تتطلب ChangeEntry")
        key = (entry.version, entry.kind, entry.description)
        if key in self._seen:
            raise ChangelogError("duplicate_entry", "تغيير مكرر حرفيًا داخل الإصدار: " + entry.version)
        bucket = self._buckets.get(entry.version)
        if bucket is None:
            bucket = _VersionBucket(first_seen_ms=entry.at_ms)
            self._buckets[entry.version] = bucket
        else:
            bucket.first_seen_ms = min(bucket.first_seen_ms, entry.at_ms)
        self._seen.add(key)
        bucket.entries.append(entry)

    def __len__(self) -> int:
        return sum(len(bucket.entries) for bucket in self._buckets.values())

    def versions(self) -> tuple[str, ...]:
        """الإصدارات بترتيب أول ظهور زمني حتمي."""
        ordered = sorted(self._buckets.items(), key=lambda item: (item[1].first_seen_ms, item[0]))
        return tuple(version for version, _bucket in ordered)

    def build(self) -> dict[str, tuple[tuple[str, tuple[str, ...]], ...]]:
        """يبني أقسامًا حتمية: لكل إصدار، أنواع بترتيب المعجم وأوصاف مرتبة."""
        sections: dict[str, tuple[tuple[str, tuple[str, ...]], ...]] = {}
        for version, bucket in self._buckets.items():
            by_kind: dict[str, list[str]] = {}
            for entry in bucket.entries:
                by_kind.setdefault(entry.kind, []).append(entry.description)
            section = tuple(
                (kind, tuple(sorted(by_kind[kind])))
                for kind in KINDS
                if kind in by_kind
            )
            sections[version] = section
        return sections


_KIND_AR = {
    KIND_FEATURE: "ميزات",
    KIND_FIX: "إصلاحات",
    KIND_DOCS: "توثيق",
    KIND_BREAKING: "كسور",
}


def render_changelog(builder: ChangelogBuilder) -> str:
    """يرندر السجل عربيًا بشكل حتمي: أقسام إصدارات ثم أنواع."""
    if not isinstance(builder, ChangelogBuilder):
        raise ChangelogError("builder_invalid", "المُرندَر يتطلب ChangelogBuilder")
    sections = builder.build()
    lines = ["سجل التغييرات — إصدارات: " + str(len(sections))]
    for version in builder.versions():
        lines.append("## " + version)
        for kind, descriptions in sections[version]:
            lines.append("### " + _KIND_AR[kind] + " (" + str(len(descriptions)) + ")")
            for description in descriptions:
                lines.append("- " + description)
    return "\n".join(lines)


__all__ = [
    "ChangelogError",
    "ChangeEntry",
    "ChangelogBuilder",
    "render_changelog",
    "KIND_FEATURE",
    "KIND_FIX",
    "KIND_DOCS",
    "KIND_BREAKING",
]
