"""luna_bubble_sort — ترتيب فقاعي مع عدّ المقايضات.

تعليمي ومستقر، مع إيقاف مبكر. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def bubble_sort(values, descending=False):
    "ترتيب فقاعي (نسخة جديدة)."
    items = list(values)
    size = len(items)
    reverse = bool(descending)
    for pass_index in range(size - 1):
        swapped = False
        for index in range(size - 1 - pass_index):
            if (items[index] < items[index + 1]) if reverse else (items[index] > items[index + 1]):
                items[index], items[index + 1] = items[index + 1], items[index]
                swapped = True
        if not swapped:
            break
    return items


def bubble_sort_stats(values, descending=False):
    "يرجع (مرتب، مقايضات، مقارنات)."
    items = list(values)
    size = len(items)
    reverse = bool(descending)
    swaps = comparisons = 0
    for pass_index in range(size - 1):
        swapped = False
        for index in range(size - 1 - pass_index):
            comparisons += 1
            need_swap = ((items[index] < items[index + 1]) if reverse
                         else (items[index] > items[index + 1]))
            if need_swap:
                items[index], items[index + 1] = items[index + 1], items[index]
                swaps += 1
                swapped = True
        if not swapped:
            break
    return items, swaps, comparisons


def cocktail_sort(values):
    "فقاعي ثنائي الاتجاه."
    items = list(values)
    start = 0
    end = len(items) - 1
    swapped = True
    while swapped and start < end:
        swapped = False
        for index in range(start, end):
            if items[index] > items[index + 1]:
                items[index], items[index + 1] = items[index + 1], items[index]
                swapped = True
        end -= 1
        for index in range(end, start, -1):
            if items[index] < items[index - 1]:
                items[index], items[index - 1] = items[index - 1], items[index]
                swapped = True
        start += 1
    return items


def gnome_sort(values):
    "ترتيب القزم."
    items = list(values)
    index = 0
    while index < len(items):
        if index == 0 or items[index] >= items[index - 1]:
            index += 1
        else:
            items[index], items[index - 1] = items[index - 1], items[index]
            index -= 1
    return items


def odd_even_sort(values):
    "فقاعي فردي-زوجي (brick)."
    items = list(values)
    size = len(items)
    sorted_flag = False
    while not sorted_flag:
        sorted_flag = True
        for parity in (1, 0):
            for index in range(parity, size - 1, 2):
                if items[index] > items[index + 1]:
                    items[index], items[index + 1] = items[index + 1], items[index]
                    sorted_flag = False
    return items


def is_sorted(values, descending=False):
    "هل القائمة مرتبة؟"
    items = list(values)
    for index in range(len(items) - 1):
        if descending:
            if items[index] < items[index + 1]:
                return False
        elif items[index] > items[index + 1]:
            return False
    return True


def swap_count_to_sorted(values):
    "عدد المقايضات اللازم للترتيب (دورات التبدل)."
    items = list(values)
    size = len(items)
    indexed = sorted(range(size), key=lambda i: items[i])
    visited = [False] * size
    swaps = 0
    for start in range(size):
        if visited[start] or indexed[start] == start:
            visited[start] = True
            continue
        cycle_length = 0
        current = start
        while not visited[current]:
            visited[current] = True
            current = indexed[current]
            cycle_length += 1
        swaps += cycle_length - 1
    return swaps


def stability_check(pairs):
    "يتحقق من استقرار الفقاعي على أزواج (مفتاح، قيمة)."
    sorted_pairs = bubble_sort(pairs, descending=False)
    expected = sorted(sorted_pairs, key=lambda p: p[0])
    for first, second in zip(sorted_pairs, expected):
        if first[0] == second[0] and first != second:
            return False
    return True


__all__ = [
    "bubble_sort", "bubble_sort_stats", "cocktail_sort", "gnome_sort",
    "odd_even_sort", "is_sorted", "swap_count_to_sorted", "stability_check",
]
