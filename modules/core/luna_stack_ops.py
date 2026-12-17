"""luna_stack_ops — هيكل المكدس وتطبيقاته.

دفع/سحب وقوس متوازن وتقييم postfix. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class Stack:
    "مكدس LIFO بسيط."

    def __init__(self, limit=None):
        self._items = []
        self._limit = None if limit is None else int(limit)
        if self._limit is not None and self._limit < 0:
            raise ValueError("limit must be >= 0")

    def push(self, item):
        "يدفع عنصرًا."
        if self._limit is not None and len(self._items) >= self._limit:
            raise ValueError("stack overflow")
        self._items.append(item)

    def pop(self):
        "يسحب العنصر الأعلى."
        if not self._items:
            raise ValueError("stack underflow")
        return self._items.pop()

    def peek(self):
        "ينظر للأعلى بلا سحب."
        if not self._items:
            return None
        return self._items[-1]

    def is_empty(self):
        "هل المكدس فارغ؟"
        return not self._items

    def size(self):
        "الحجم."
        return len(self._items)

    def clear(self):
        "يفرغ."
        self._items.clear()

    def to_list(self):
        "نسخة قائمة من الأسفل للأعلى."
        return list(self._items)


def balanced_brackets(text, pairs=None):
    "هل الأقواس متوازنة؟"
    if pairs is None:
        pairs = {"(": ")", "[": "]", "{": "}"}
    closers = {v: k for k, v in pairs.items()}
    stack = Stack()
    for ch in str(text or ""):
        if ch in pairs:
            stack.push(ch)
        elif ch in closers:
            if stack.is_empty() or stack.pop() != closers[ch]:
                return False
    return stack.is_empty()


def evaluate_postfix(expression):
    "يقيم تعبير postfix."
    stack = Stack()
    tokens = str(expression or "").split()
    if not tokens:
        raise ValueError("empty expression")
    operators = {"+", "-", "*", "/", "%", "^"}
    for token in tokens:
        if token in operators:
            if stack.size() < 2:
                raise ValueError("not enough operands")
            b = stack.pop()
            a = stack.pop()
            if token == "+":
                stack.push(a + b)
            elif token == "-":
                stack.push(a - b)
            elif token == "*":
                stack.push(a * b)
            elif token == "/":
                if b == 0:
                    raise ValueError("division by zero")
                stack.push(a / b)
            elif token == "%":
                stack.push(a % b)
            else:
                stack.push(a ** b)
        else:
            try:
                stack.push(float(token) if "." in token else int(token))
            except ValueError:
                raise ValueError("bad token: " + token)
    if stack.size() != 1:
        raise ValueError("leftover operands")
    return stack.pop()


def infix_to_postfix(expression):
    "يحول infix بسيطًا إلى postfix (شنتنغهاوزن)."
    precedence = {"+": 1, "-": 1, "*": 2, "/": 2, "^": 3}
    output = []
    operators = Stack()
    tokens = str(expression or "").split()
    if not tokens:
        raise ValueError("empty expression")
    for token in tokens:
        if token == "(":
            operators.push(token)
        elif token == ")":
            while not operators.is_empty() and operators.peek() != "(":
                output.append(operators.pop())
            if operators.is_empty():
                raise ValueError("unbalanced parentheses")
            operators.pop()
        elif token in precedence:
            while (not operators.is_empty()
                   and operators.peek() != "("
                   and precedence.get(operators.peek(), 0) >= precedence[token]):
                output.append(operators.pop())
            operators.push(token)
        else:
            output.append(token)
    while not operators.is_empty():
        top = operators.pop()
        if top == "(":
            raise ValueError("unbalanced parentheses")
        output.append(top)
    return " ".join(output)


def next_greater_elements(values):
    "أول عنصر أكبر لكل عنصر (يمين)."
    values = list(values)
    result = [None] * len(values)
    stack = Stack()
    for index in range(len(values) - 1, -1, -1):
        while not stack.is_empty() and values[stack.peek()] <= values[index]:
            stack.pop()
        result[index] = values[stack.peek()] if not stack.is_empty() else None
        stack.push(index)
    return result


def min_stack_class():
    "يرجع صنف مكدس بأصغر عنصر ثابت الزمن."

    class MinStack:
        "مكدس بأصغر عنصر."

        def __init__(self):
            self._main = Stack()
            self._mins = Stack()

        def push(self, item):
            self._main.push(item)
            if self._mins.is_empty() or item <= self._mins.peek():
                self._mins.push(item)

        def pop(self):
            item = self._main.pop()
            if not self._mins.is_empty() and item == self._mins.peek():
                self._mins.pop()
            return item

        def min(self):
            if self._mins.is_empty():
                raise ValueError("empty stack")
            return self._mins.peek()

        def size(self):
            return self._main.size()

    return MinStack


def undo_redo_stack():
    "يرجع محرر تراجع/إعادة بسيط."

    class UndoRedo:
        "سجل عمليات تراجع وإعادة."

        def __init__(self):
            self._past = Stack()
            self._future = Stack()
            self._current = None

        def apply(self, state):
            "يطبق حالة جديدة."
            if self._current is not None:
                self._past.push(self._current)
            self._current = state
            self._future.clear()
            return state

        def undo(self):
            "يرجع خطوة."
            if self._past.is_empty():
                return self._current
            self._future.push(self._current)
            self._current = self._past.pop()
            return self._current

        def redo(self):
            "يعيد خطوة."
            if self._future.is_empty():
                return self._current
            self._past.push(self._current)
            self._current = self._future.pop()
            return self._current

        def state(self):
            return self._current

    return UndoRedo


__all__ = [
    "Stack", "balanced_brackets", "evaluate_postfix", "infix_to_postfix",
    "next_greater_elements", "min_stack_class", "undo_redo_stack",
]
