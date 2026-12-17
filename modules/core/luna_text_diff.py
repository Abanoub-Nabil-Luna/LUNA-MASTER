"""Line-based text diff with LCS, hunks, and stats (pure, bounded).

Computes an exact line diff between two texts with real dynamic-programming
LCS: عمليات (حفظ/إضافة/حذف)، كتل مجمعة، إحصاءات دقيقة، وسياق قابل للضبط —
بلا تقديرات ولا فروق "تقريبية". الحدود صارمة: نصوص ضمن سقف، وسياق ضمن
سقف، وتوليد موحّد حتمي.

Design:
- lcs_table: برمجة ديناميكية كلاسيكية O(n*m) بحدود صارمة على السطور؛
- diff_lines: قائمة عمليات مرتبة (equal/insert/delete) حتمية؛
- hunks: تجميع العمليات في كتل مع سياق محيط قابل للضبط؛
- stats: محفوظ/مضاف/محذوف دقيقًا؛
- render_diff: عرض عربي حتمي بعلامات موحدة.
"""
from __future__ import annotations

from dataclasses import dataclass

# حدود صارمة.
_MAX_LINES = 5_000
_MAX_LINE = 2_000
_MAX_CONTEXT = 5


class DiffError(ValueError):
    """خطأ استخدام محرك الفروق: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def split_lines(text: str) -> tuple[str, ...]:
    """يقسم نصًا إلى سطور بلا محارف السطر الجديد، بتحقق سقف."""
    if not isinstance(text, str):
        raise DiffError("text_invalid", "النص يجب أن يكون نصًا")
    if len(text) > 200_000:
        raise DiffError("text_too_long", "النص أطول من السقف الكلي")
    lines = text.split("\n") if text else []
    if lines and lines[-1] == "" and len(lines) > 1:
        lines = lines[:-1]
    if len(lines) > _MAX_LINES:
        raise DiffError("too_many_lines", "عدد السطور يتجاوز السقف: " + str(_MAX_LINES))
    for line in lines:
        if len(line) > _MAX_LINE:
            raise DiffError("line_too_long", "سطر أطول من السقف: " + str(_MAX_LINE))
    return tuple(lines)


@dataclass(frozen=True)
class DiffOp:
    """عملية فرق واحدة: النوع (equal/insert/delete)، فهرس، والنص."""

    op: str
    line: str
    old_index: int | None
    new_index: int | None


@dataclass(frozen=True)
class DiffStats:
    """إحصاء دقيق: محفوظ/مضاف/محذوف."""

    equal: int
    inserted: int
    deleted: int

    @property
    def total_changed(self) -> int:
        return self.inserted + self.deleted


def _lcs_lengths(old: tuple[str, ...], new: tuple[str, ...]) -> list[list[int]]:
    """جدول LCS كلاسيكي: الصف عمودي على القديم والعمود على الجديد."""
    rows = len(old) + 1
    cols = len(new) + 1
    table = [[0] * cols for _ in range(rows)]
    for i in range(rows - 2, -1, -1):
        row = table[i]
        next_row = table[i + 1]
        for j in range(cols - 2, -1, -1):
            if old[i] == new[j]:
                row[j] = next_row[j + 1] + 1
            else:
                row[j] = max(next_row[j], row[j + 1])
    return table


def diff_lines(old_text: str, new_text: str) -> tuple[DiffOp, ...]:
    """يعيد العمليات الحتمية بين نصين: حذوف ثم إضافات عند التعادل."""
    old = split_lines(old_text)
    new = split_lines(new_text)
    table = _lcs_lengths(old, new)
    ops: list[DiffOp] = []
    i = j = 0
    while i < len(old) and j < len(new):
        if old[i] == new[j]:
            ops.append(DiffOp("equal", old[i], i, j))
            i += 1
            j += 1
        elif table[i + 1][j] >= table[i][j + 1]:
            ops.append(DiffOp("delete", old[i], i, None))
            i += 1
        else:
            ops.append(DiffOp("insert", new[j], None, j))
            j += 1
    while i < len(old):
        ops.append(DiffOp("delete", old[i], i, None))
        i += 1
    while j < len(new):
        ops.append(DiffOp("insert", new[j], None, j))
        j += 1
    return tuple(ops)


def diff_stats(ops: tuple[DiffOp, ...]) -> DiffStats:
    """يحصي العمليات بدقة من قائمة عمليات صحيحة."""
    if not isinstance(ops, tuple):
        raise DiffError("ops_invalid", "الإحصاء يتطلب مجموعة عمليات")
    equal = inserted = deleted = 0
    for operation in ops:
        if not isinstance(operation, DiffOp):
            raise DiffError("op_invalid", "كل عملية يجب أن تكون DiffOp")
        if operation.op == "equal":
            equal += 1
        elif operation.op == "insert":
            inserted += 1
        elif operation.op == "delete":
            deleted += 1
        else:
            raise DiffError("op_kind_invalid", "نوع عملية غير معروف: " + operation.op)
    return DiffStats(equal=equal, inserted=inserted, deleted=deleted)


@dataclass(frozen=True)
class Hunk:
    """كتلة فرق: عملياتها وسطور سياقها المحسوبة مسبقًا."""

    ops: tuple[DiffOp, ...]


def group_hunks(ops: tuple[DiffOp, ...], context: int = 2) -> tuple[Hunk, ...]:
    """يجمع العمليات في كتل: تغييرات متقاربة (ضمن السياق) تُدمج."""
    if not isinstance(ops, tuple):
        raise DiffError("ops_invalid", "التجميع يتطلب مجموعة عمليات")
    if not isinstance(context, int) or isinstance(context, bool) or not (0 <= context <= _MAX_CONTEXT):
        raise DiffError("context_invalid", "السياق عدد صحيح بين 0 و " + str(_MAX_CONTEXT))
    changed = [index for index, operation in enumerate(ops) if operation.op != "equal"]
    if not changed:
        return ()
    groups: list[list[int]] = []
    current = [changed[0]]
    for index in changed[1:]:
        if index - current[-1] <= 2 * context + 1:
            current.append(index)
        else:
            groups.append(current)
            current = [index]
    groups.append(current)
    hunks: list[Hunk] = []
    for group in groups:
        start = max(0, group[0] - context)
        end = min(len(ops), group[-1] + context + 1)
        hunks.append(Hunk(ops=tuple(ops[start:end])))
    return tuple(hunks)


_OP_MARK = {"equal": " ", "insert": "+", "delete": "-"}


def render_diff(old_text: str, new_text: str, context: int = 2) -> str:
    """يرندر الفرق عربيًا بشكل حتمي بعلامات موحدة وإحصاء."""
    hunks = group_hunks(diff_lines(old_text, new_text), context=context)
    stats = diff_stats(diff_lines(old_text, new_text))
    lines = [
        "الفرق — محفوظ: " + str(stats.equal)
        + " | مضاف: " + str(stats.inserted)
        + " | محذوف: " + str(stats.deleted)
        + " | كتل: " + str(len(hunks))
    ]
    for number, hunk in enumerate(hunks, start=1):
        lines.append("@@ كتلة " + str(number) + " @@")
        for operation in hunk.ops:
            lines.append(_OP_MARK[operation.op] + " " + operation.line)
    return "\n".join(lines)


__all__ = [
    "DiffError",
    "DiffOp",
    "DiffStats",
    "Hunk",
    "split_lines",
    "diff_lines",
    "diff_stats",
    "group_hunks",
    "render_diff",
]
