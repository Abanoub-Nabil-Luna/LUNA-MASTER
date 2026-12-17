"""luna_min_stack — كومة بأدنى.

كومة تدعم الأدنى في O(1). مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class MinStack:
        "كومة مع أدنى عنصر ثابت الزمن."

        def __init__(self):
                self.stack = []
                self.mins = []

        def push(self, value):
                "يدفع قيمة."
                self.stack.append(value)
                if not self.mins or value <= self.mins[-1]:
                        self.mins.append(value)

        def pop(self):
                "يسحب القمة."
                if not self.stack:
                        raise IndexError("empty stack")
                value = self.stack.pop()
                if self.mins and value == self.mins[-1]:
                        self.mins.pop()
                return value

        def top(self):
                "القمة دون سحب."
                if not self.stack:
                        return None
                return self.stack[-1]

        def get_min(self):
                "الأدنى الحالي."
                if not self.mins:
                        return None
                return self.mins[-1]

        def __len__(self):
                return len(self.stack)


def max_stack_apply(values, ops):
        "يطبق سلسلة عمليات على كومة أدنى ويعيد لقطات الأدنى."
        stack = MinStack()
        snapshots = []
        for op, arg in ops:
                if op == "push":
                        stack.push(arg)
                elif op == "pop":
                        stack.pop()
                elif op == "min":
                        snapshots.append(stack.get_min())
                else:
                        raise ValueError("unknown op " + str(op))
        return snapshots


def stack_balance_check(tokens):
        "فحص توازن أقواس بكومة."
        pairs = {")": "(", "]": "[", "}": "{"}
        stack = []
        for token in str(tokens):
                if token in "([{":
                        stack.append(token)
                elif token in pairs:
                        if not stack or stack.pop() != pairs[token]:
                                return False
        return not stack


def hist_prev_smaller(heights):
        "أقرب أصغر عنصر لكل عمود (المؤشر، أو -1)."
        stack = []
        out = []
        for index, height in enumerate(heights):
                while stack and heights[stack[-1]] >= height:
                        stack.pop()
                out.append(stack[-1] if stack else -1)
                stack.append(index)
        return out


__all__ = [
        "MinStack", "max_stack_apply", "stack_balance_check", "hist_prev_smaller",
]
