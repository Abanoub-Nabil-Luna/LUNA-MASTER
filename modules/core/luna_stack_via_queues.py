"""luna_stack_via_queues — مكدس بطابورين.

محاكاة مكدس بطابورين. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import deque


class StackTwoQueues:
        "مكدس LIFO باستخدام طابورين."

        def __init__(self):
                self.primary = deque()
                self.secondary = deque()

        def push(self, value):
                "يدفع عنصرًا."
                self.secondary.append(value)
                while self.primary:
                        self.secondary.append(self.primary.popleft())
                self.primary, self.secondary = self.secondary, self.primary

        def pop(self):
                "يسحب القمة."
                if not self.primary:
                        raise IndexError("empty stack")
                return self.primary.popleft()

        def top(self):
                "القمة دون سحب."
                if not self.primary:
                        return None
                return self.primary[0]

        def __len__(self):
                return len(self.primary)


def is_valid_pop_order(pushed, popped):
        "هل تسلسل السحب صحيح لمكدس؟"
        stack = []
        pop_index = 0
        for value in pushed:
                stack.append(value)
                while stack and pop_index < len(popped) and stack[-1] == popped[pop_index]:
                        stack.pop()
                        pop_index += 1
        return not stack


def min_stack_trace(operations):
        "يطبق عمليات ويعيد لقطات القمة."
        stack = []
        snapshots = []
        for op, arg in operations:
                if op == "push":
                        stack.append(arg)
                elif op == "pop":
                        if not stack:
                                raise IndexError("pop on empty")
                        stack.pop()
                elif op == "top":
                        snapshots.append(stack[-1] if stack else None)
                else:
                        raise ValueError("unknown op " + str(op))
        return snapshots


def balanced_after_pops(text, pop_positions):
        "يحذف مواضع ثم يفحص التوازن."
        chars = [ch for i, ch in enumerate(str(text)) if i not in set(pop_positions)]
        pairs = {")": "(", "]": "[", "}": "{"}
        stack = []
        for ch in chars:
                if ch in "([{":
                        stack.append(ch)
                elif ch in pairs:
                        if not stack or stack.pop() != pairs[ch]:
                                return False
        return not stack


__all__ = [
        "StackTwoQueues", "is_valid_pop_order", "min_stack_trace",
        "balanced_after_pops",
]
