"""luna_shift_roster — جدول الورديات.

توزيع ورديات على أيام. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def rotate_roster(staff, days):
        "يدور الورديات على الموظفين."
        staff = list(staff)
        days = int(days)
        if days <= 0:
                raise ValueError("days must be positive")
        if not staff:
                return []
        return [staff[i % len(staff)] for i in range(days)]


def off_days(staff, days, exempt):
        "أيام الراحة لمن استُثني."
        roster = rotate_roster(staff, days)
        exempt = set(exempt)
        return [None if person in exempt else person for person in roster]


def coverage_gaps(roster):
        "الفجوات (أيام بلا مسؤول)."
        return [index for index, person in enumerate(roster) if person is None]


def workload_balance(roster, staff):
        "عدد الورديات لكل موظف."
        counts = {person: 0 for person in staff}
        for person in roster:
                if person is not None:
                        if person not in counts:
                                raise KeyError("unknown person " + str(person))
                        counts[person] += 1
        return counts


def max_consecutive(roster):
        "أطول تتابع ورديات بلا فراغ."
        longest = current = 0
        for person in roster:
                if person is not None:
                        current += 1
                        longest = max(longest, current)
                else:
                        current = 0
        return longest


__all__ = [
        "rotate_roster", "off_days", "coverage_gaps",
        "workload_balance", "max_consecutive",
]
