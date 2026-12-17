"""luna_rotate_array — دوران المصفوفات الخطية.

يدر يمينًا ويسارًا بأي مقدار. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def rotate_right(values, shift):
    "يدور يمينًا."
    values = list(values)
    size = len(values)
    if size == 0:
        return []
    shift = int(shift) % size
    return values[-shift:] + values[:-shift] if shift else values


def rotate_left(values, shift):
    "يدور يسارًا."
    return rotate_right(values, -int(shift))


def rotate_in_blocks(values, block_size, shift):
    "يدور ضمن كتل ثابتة."
    block_size = int(block_size)
    if block_size <= 0:
        raise ValueError("block size must be positive")
    values = list(values)
    out = []
    for start in range(0, len(values), block_size):
        block = values[start:start + block_size]
        out.extend(rotate_right(block, shift))
    return out


def rotate_2d_rows(matrix, shift):
    "يدور كل صف على حدة."
    if not matrix:
        return []
    width = len(matrix[0])
    for row in matrix:
        if len(row) != width:
            raise ValueError("ragged matrix")
    return [rotate_right(row, shift) for row in matrix]


def find_rotation_offset(original, rotated):
    "يكتشف مقدار الدوران أو None."
    original = list(original)
    rotated = list(rotated)
    if len(original) != len(rotated) or not original:
        return None
    doubled = original + original
    for offset in range(len(original)):
        if doubled[offset:offset + len(original)] == rotated:
            return offset
    return None


def is_rotation(original, rotated):
    "هل هي دورة؟"
    return find_rotation_offset(original, rotated) is not None


def cycles_of_rotation(size, shift):
    "أطوال دورات العناصر."
    size = int(size)
    shift = int(shift) % size if size else 0
    if size == 0:
        return []
    visited = [False] * size
    cycles = []
    for start in range(size):
        if visited[start]:
            continue
        cycle = []
        current = start
        while not visited[current]:
            visited[current] = True
            cycle.append(current)
            current = (current + shift) % size
        cycles.append(cycle)
    return cycles


def rotate_until_max_first(values):
    "يدور حتى يصبح الأكبر أولًا."
    values = list(values)
    if not values:
        return []
    max_index = values.index(max(values))
    return rotate_right(values, len(values) - 1 - max_index)


def stable_rotate_with_indices(values, shift):
    "يرجع أزواج (فهرس أصلي، قيمة) بعد الدوران."
    values = list(values)
    rotated = rotate_right(values, shift)
    return list(enumerate(rotated))


__all__ = [
    "rotate_right", "rotate_left", "rotate_in_blocks", "rotate_2d_rows",
    "find_rotation_offset", "is_rotation", "cycles_of_rotation",
    "rotate_until_max_first", "stable_rotate_with_indices",
]
