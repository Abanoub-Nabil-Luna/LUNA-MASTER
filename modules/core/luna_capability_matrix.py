"""Capability matrix: component requirements vs environment offers (pure).

Answers exactly which components can run in a declared environment: كل مكوّن
يعلن قدراته المطلوبة (اختيارية أو إلزامية)، والبيئة تعلن ما توفره، والمقيّم
يعيد لكل مكوّن ما ينقصه وما سبب عدم الجاهزية — بلا "يفترض أن يعمل" ولا
تخمين: غياب قدرة إلزامية = غير جاهز بسبب مسمى.

Design:
- ComponentSpec: معرف، قدرات إلزامية واختيارية (معجميتان مجمّدتان)؛
- Environment: قدرات متوفرة (مجموعة مجمّدة) + إصدارات معلنة اختياريًا؛
- evaluate(spec, env): الحكم ready/blocked + النواقص الإلزامية بالترتيب؛
- Matrix: تسجيل مكوّنات بمفاتيح فريدة وتقييم جماعي حتمي؛
- render_matrix: جدول عربي حتمي.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# حدود صارمة.
_MAX_COMPONENTS = 200
_MAX_CAPS = 40
_MAX_KEY = 100
_MAX_VERSION = 60


class CapabilityError(ValueError):
    """خطأ استخدام مصفوفة القدرات: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _frozen_str_tuple(value: object, code: str, label: str) -> frozenset[str]:
    if not isinstance(value, (tuple, list, set, frozenset)):
        raise CapabilityError(code, label + " يجب أن تكون مجموعة نصوص")
    items: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise CapabilityError(code, label + " يجب أن تكون نصوصًا غير فارغة")
        items.append(item.strip())
    if len(items) > _MAX_CAPS:
        raise CapabilityError(code, label + " تتجاوز السقف: " + str(_MAX_CAPS))
    if len(set(items)) != len(items):
        raise CapabilityError(code, label + " يجب أن تكون فريدة")
    return frozenset(items)


@dataclass(frozen=True)
class ComponentSpec:
    """مكوّن: قدرات إلزامية تمنع التشغيل، وأخرى اختيارية تحسّن فقط."""

    key: str
    required: frozenset[str]
    optional: frozenset[str] = field(default_factory=frozenset)

    def __post_init__(self) -> None:
        if not isinstance(self.key, str) or not self.key.strip() or len(self.key) > _MAX_KEY:
            raise CapabilityError("key_invalid", "مفتاح المكوّن نص غير فارغ ضمن السقف")
        object.__setattr__(self, "required", _frozen_str_tuple(self.required, "required_invalid", "القدرات الإلزامية"))
        object.__setattr__(self, "optional", _frozen_str_tuple(self.optional, "optional_invalid", "القدرات الاختيارية"))
        overlap = self.required & self.optional
        if overlap:
            raise CapabilityError("cap_classified_twice", "قدرات مصنفة إلزامية واختيارية معًا: " + ", ".join(sorted(overlap)))


@dataclass(frozen=True)
class Environment:
    """بيئة: قدرات متوفرة + إصدارات معلنة اختياريًا (نصوص فقط)."""

    provides: frozenset[str]
    versions: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "provides", _frozen_str_tuple(self.provides, "provides_invalid", "القدرات المتوفرة"))
        if not isinstance(self.versions, dict):
            raise CapabilityError("versions_invalid", "الإصدارات قاموس نصوص")
        for capability, version in self.versions.items():
            if not isinstance(capability, str) or not capability.strip():
                raise CapabilityError("versions_invalid", "مفاتيح الإصدارات نصوص غير فارغة")
            if not isinstance(version, str) or not version.strip() or len(version) > _MAX_VERSION:
                raise CapabilityError("versions_invalid", "قيم الإصدارات نصوص غير فارغة ضمن السقف")


@dataclass(frozen=True)
class ComponentVerdict:
    """حكم مكوّن: جاهزية، نواقص إلزامية مرتبة، ومكاسب اختيارية متاحة."""

    key: str
    ready: bool
    missing_required: tuple[str, ...]
    granted_optional: tuple[str, ...]

    @property
    def blocked_because(self) -> str | None:
        if self.ready:
            return None
        return "missing:" + ",".join(self.missing_required)


def evaluate(spec: ComponentSpec, environment: Environment) -> ComponentVerdict:
    """يقيّم مكوّنًا على بيئة: نواقص مرتبة حتميًا ومكاسب مرتبة."""
    if not isinstance(spec, ComponentSpec):
        raise CapabilityError("spec_invalid", "التقييم يتطلب ComponentSpec")
    if not isinstance(environment, Environment):
        raise CapabilityError("environment_invalid", "التقييم يتطلب Environment")
    missing = tuple(sorted(spec.required - environment.provides))
    granted = tuple(sorted(spec.optional & environment.provides))
    return ComponentVerdict(
        key=spec.key,
        ready=not missing,
        missing_required=missing,
        granted_optional=granted,
    )


class CapabilityMatrix:
    """مصفوفة: مكوّنات بمفاتيح فريدة مقابل بيئة واحدة."""

    def __init__(self, environment: Environment) -> None:
        if not isinstance(environment, Environment):
            raise CapabilityError("environment_invalid", "المصفوفة تتطلب Environment")
        self._environment = environment
        self._specs: dict[str, ComponentSpec] = {}

    @property
    def environment(self) -> Environment:
        return self._environment

    def register(self, spec: ComponentSpec) -> None:
        """يسجل مكوّنًا؛ المفتاح المكرر والسقف يرفعان خطأ صريحًا."""
        if not isinstance(spec, ComponentSpec):
            raise CapabilityError("spec_invalid", "التسجيل يتطلب ComponentSpec")
        if spec.key in self._specs:
            raise CapabilityError("key_duplicate", "مفتاح المكوّن مسجل سابقًا: " + spec.key)
        if len(self._specs) >= _MAX_COMPONENTS:
            raise CapabilityError("capacity_full", "سقف المكوّنات ممتلئ: " + str(_MAX_COMPONENTS))
        self._specs[spec.key] = spec

    def __len__(self) -> int:
        return len(self._specs)

    def evaluate_all(self) -> tuple[ComponentVerdict, ...]:
        """يقيّم كل المكوّنات بترتيب مفاتيح حتمي."""
        return tuple(evaluate(self._specs[key], self._environment) for key in sorted(self._specs))

    def blocked_keys(self) -> tuple[str, ...]:
        """مفاتيح المكوّنات غير الجاهزة، مرتبة."""
        return tuple(verdict.key for verdict in self.evaluate_all() if not verdict.ready)


def render_matrix(matrix: CapabilityMatrix) -> str:
    """يرندر المصفوفة عربيًا بشكل حتمي: كل مكوّن بحكمه."""
    if not isinstance(matrix, CapabilityMatrix):
        raise CapabilityError("matrix_invalid", "المُرندَر يتطلب CapabilityMatrix")
    verdicts = matrix.evaluate_all()
    lines = ["مصفوفة القدرات — مكوّنات: " + str(len(verdicts)) + " | جاهزة: " + str(sum(1 for v in verdicts if v.ready))]
    for verdict in verdicts:
        if verdict.ready:
            lines.append("- " + verdict.key + ": جاهز")
        else:
            lines.append("- " + verdict.key + ": غير جاهز (" + verdict.blocked_because + ")")
    return "\n".join(lines)


__all__ = [
    "CapabilityError",
    "ComponentSpec",
    "Environment",
    "ComponentVerdict",
    "evaluate",
    "CapabilityMatrix",
    "render_matrix",
]
