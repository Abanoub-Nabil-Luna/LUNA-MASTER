"""luna_min_stack — كومة بأدنى قيمة.

كومة مع دالة أدنى في زمن ثابت. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class MinStack:
        "كومة تدعم get_min في O(1)."

        def __init__(self):
                self._items = []
                self._mins = []

        def push(self, value):
                "يضيف قيمة."
                self._items.append(value)
                if not self._mins or value <= self._mins[-1]:
                        self._mins.append(value)

        def pop(self):
                "يزيل ويعيد القمة."
                if not self._items:
                        raise IndexError("pop from empty stack")
                value = self._items.pop()
                if value == self._mins[-1]:
                        self._mins.pop()
                return value

        def top(self):
                "يعيد القمة."
                if not self._items:
                        raise IndexError("top from empty stack")
                return self._items[-1]

        def get_min(self):
                "يعيد أدنى قيمة."
                if not self._mins:
                        raise IndexError("min from empty stack")
                return self._mins[-1]

        def __len__(self):
                return len(self._items)


class MaxStack:
        "كومة تدعم get_max في O(1)."

        def __init__(self):
                self._items = []
                self._maxes = []

        def push(self, value):
                self._items.append(value)
                if not self._maxes or value >= self._maxes[-1]:
                        self._maxes.append(value)

        def pop(self):
                if not self._items:
                        raise IndexError("pop from empty stack")
                value = self._items.pop()
                if value == self._maxes[-1]:
                        self._maxes.pop()
                return value

        def get_max(self):
                if not self._maxes:
                        raise IndexError("max from empty stack")
                return self._maxes[-1]

        def __len__(self):
                return len(self._items)


def min_stack_trace(operations):
        "يشغّل أوامر نصية ويعيد نتائج get_min/pop."
        stack = MinStack()
        outputs = []
        for op in operations:
                if op.startswith("push:"):
                        stack.push(int(op.split(":", 1)[1]))
                elif op == "pop":
                        outputs.append(stack.pop())
                elif op == "min":
                        outputs.append(stack.get_min())
                else:
                        raise ValueError("unknown op")
        return outputs


__all__ = ["MinStack", "MaxStack", "min_stack_trace"]
