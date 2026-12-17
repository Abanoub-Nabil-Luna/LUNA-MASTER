"""luna_state_machine — آلة حالات نهائية بانتقالات مسماة وحراس.

سجل انتقالات، مسار، ورسوم قابل للتصدير. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class StateMachine:
    "آلة حالات نهائية بحراس اختياريين."

    def __init__(self, initial, transitions):
        self.state = initial
        self.transitions = dict(transitions)
        self.history = [initial]
        if initial not in self._states():
            raise ValueError("initial state not in transitions: " + str(initial))

    def _states(self):
        states = set()
        for src, dst, _event in self.transitions:
            states.add(src)
            states.add(dst)
        return states

    def can(self, event):
        "هل الانتقال متاح من الحالة الحالية؟"
        for src, _dst, ev, *rest in self._rows():
            if src == self.state and ev == event:
                guard = rest[0] if rest else None
                if guard is None or guard(self.state):
                    return True
        return False

    def _rows(self):
        for row in self.transitions:
            yield row

    def fire(self, event):
        "ينفّذ انتقالًا؛ يرفع إن كان ممنوعًا."
        for src, dst, ev, *rest in self._rows():
            if src == self.state and ev == event:
                guard = rest[0] if rest else None
                if guard is not None and not guard(self.state):
                    raise ValueError("guard rejected event " + str(event))
                self.state = dst
                self.history.append(dst)
                return dst
        raise ValueError("invalid event " + str(event) + " from " + str(self.state))

    def available_events(self):
        "الأحداث المتاحة الآن."
        return [ev for ev in {row[2] for row in self.transitions} if self.can(ev)]

    def is_final(self, finals):
        "هل وصلنا حالة نهائية؟"
        return self.state in set(finals)

    def path_to(self, target, max_steps=10):
        "يجد سلسلة أحداث للوصول لهدف (BFS)."
        if self.state == target:
            return []
        frontier = [(self.state, [])]
        visited = {self.state}
        while frontier and max_steps > 0:
            nxt = []
            for src, events in frontier:
                for row in self.transitions:
                    if row[0] != src:
                        continue
                    dst, ev = row[1], row[2]
                    if dst in visited:
                        continue
                    chain = events + [ev]
                    if dst == target:
                        return chain
                    nxt.append((dst, chain))
                    visited.add(dst)
            frontier = nxt
            max_steps -= 1
        return None

    def dot_export(self):
        "تصدير Graphviz DOT."
        lines = ["digraph fsm {"]
        for src, dst, ev in self.transitions:
            lines.append('    "' + str(src) + '" -> "' + str(dst) + '" [label="' + str(ev) + '"];')
        lines.append("}")
        return "\n".join(lines)

    def reset(self):
        "يعيد للحالة الأولى."
        self.state = self.history[0]
        self.history = [self.state]


def traffic_light_machine():
    "آلة إشارة مرور جاهزة."
    transitions = [
        ("أخضر", "أصفر", "انتهى الزمن"),
        ("أصفر", "أحمر", "انتهى الزمن"),
        ("أحمر", "أخضر", "انتهى الزمن"),
    ]
    return StateMachine("أخضر", transitions)


def order_machine():
    "آلة دورة حياة طلب."
    transitions = [
        ("جديد", "مدفوع", "ادفع"),
        ("مدفوع", "مشحون", "اشحن"),
        ("مشحون", "مسلّم", "تسليم"),
        ("جديد", "ملغي", "إلغاء"),
        ("مدفوع", "ملغي", "إلغاء"),
    ]
    return StateMachine("جديد", transitions)


__all__ = [
    "StateMachine", "traffic_light_machine", "order_machine",
]
