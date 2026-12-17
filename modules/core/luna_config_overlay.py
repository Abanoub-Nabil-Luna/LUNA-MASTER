"""Configuration overlay merger with explicit precedence (pure, honest).

Merges ordered config layers (defaults → environment → user) where later
layers win, but every override is recorded: لا دمج صامت يخفي من غيّر ما —
التقرير يذكر مسارات القيم المستبدلة وقيمها قبل وبعد. القوائم تُستبدل كاملة
(لا دمج غامض)، والقاموسات فقط تتداخل عمقيًا.

Design:
- merge_layers(layers): دمج عميق للقاموسات فقط؛ أي نوع آخر يستبدل؛
- MergeReport: القيمة النهائية + قائمة overrides مسارًا/قبل/بعد حتمية؛
- deep_get/get_by_path: قراءة بمسار نقاطي بتحقق واضح؛
- أخطاء بأكواد دقيقة (طبقة ليست قاموسًا، مسار عبر قيمة غير قاموس).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# حدود صارمة.
_MAX_LAYERS = 10
_MAX_DEPTH = 12
_MAX_OVERRIDES = 1_000


class OverlayError(ValueError):
    """خطأ دمج طبقات الإعدادات: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class Override:
    """استبدال موثق: مسار، قيمة قبل، قيمة بعد."""

    path: str
    before: str
    after: str


@dataclass
class MergeState:
    """حالة الدمج التراكمية."""

    value: dict[str, Any] = field(default_factory=dict)
    overrides: list[Override] = field(default_factory=list)


def _describe(value: Any) -> str:
    """وصف نصي قصير حتمي لقيمة (للتوثيق لا للعرض الكامل)."""
    if isinstance(value, dict):
        return "dict(" + str(len(value)) + ")"
    if isinstance(value, list):
        return "list(" + str(len(value)) + ")"
    return repr(value)


def _merge_into(target: dict[str, Any], incoming: dict[str, Any], prefix: str, state: MergeState, depth: int) -> None:
    if depth > _MAX_DEPTH:
        raise OverlayError("too_deep", "عمق التداخل يتجاوز السقف: " + str(_MAX_DEPTH))
    for key, incoming_value in incoming.items():
        if not isinstance(key, str) or not key:
            raise OverlayError("key_invalid", "مفاتيح الإعدادات نصوص غير فارغة")
        path = prefix + key
        if isinstance(incoming_value, dict):
            existing = target.get(key)
            if isinstance(existing, dict):
                _merge_into(existing, incoming_value, path + ".", state, depth + 1)
                continue
            if key in target:
                state.overrides.append(Override(path=path, before=_describe(target[key]), after="dict"))
            target[key] = dict(incoming_value)
            continue
        if key in target:
            if len(state.overrides) >= _MAX_OVERRIDES:
                raise OverlayError("too_many_overrides", "عدد الاستبدالات يتجاوز السقف: " + str(_MAX_OVERRIDES))
            state.overrides.append(Override(path=path, before=_describe(target[key]), after=_describe(incoming_value)))
        target[key] = incoming_value


def merge_layers(layers: list[dict[str, Any]]) -> tuple[dict[str, Any], tuple[Override, ...]]:
    """يدمج طبقات مرتبة (الأخيرة تسبق) ويعيد القيمة النهائية والاستبدالات."""
    if not isinstance(layers, list):
        raise OverlayError("layers_invalid", "الطبقات قائمة قاموسات")
    if len(layers) > _MAX_LAYERS:
        raise OverlayError("too_many_layers", "عدد الطبقات يتجاوز السقف: " + str(_MAX_LAYERS))
    for layer in layers:
        if not isinstance(layer, dict):
            raise OverlayError("layer_not_dict", "كل طبقة يجب أن تكون قاموسًا")
    state = MergeState()
    for layer in layers:
        _merge_into(state.value, layer, "", state, 1)
    return (state.value, tuple(state.overrides))


def get_by_path(config: dict[str, Any], path: str) -> Any:
    """قراءة بمسار نقاطي؛ مسار مفقود يرفع خطأ رمزي واضح."""
    if not isinstance(config, dict):
        raise OverlayError("config_invalid", "الإعدادات قاموس")
    if not isinstance(path, str) or not path.strip():
        raise OverlayError("path_invalid", "المسار نص غير فارغ")
    parts = [part for part in path.split(".") if part]
    if not parts:
        raise OverlayError("path_invalid", "المسار يحتاج مكونات صالحة")
    cursor: Any = config
    walked: list[str] = []
    for part in parts:
        walked.append(part)
        if not isinstance(cursor, dict) or part not in cursor:
            raise OverlayError("path_missing", "مسار مفقود عند: " + ".".join(walked))
        cursor = cursor[part]
    return cursor


@dataclass(frozen=True)
class MergeOutcome:
    """ناتج دمج كامل: القيمة + الاستبدالات + قراءة مسار آمنة."""

    merged: dict[str, Any]
    overrides: tuple[Override, ...]

    def read(self, path: str) -> Any:
        return get_by_path(self.merged, path)


def merge_outcome(layers: list[dict[str, Any]]) -> MergeOutcome:
    """دمج كامل في كائن واحد جاهز للقراءة."""
    merged, overrides = merge_layers(layers)
    return MergeOutcome(merged=merged, overrides=overrides)


__all__ = [
    "OverlayError",
    "Override",
    "MergeOutcome",
    "merge_layers",
    "merge_outcome",
    "get_by_path",
]
