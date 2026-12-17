"""luna_rpn_eval — آلة تقييم الترميز البولندي العكسي (RPN).

مكدس آمن، دوال أحادية، وإحصاء تنفيذ. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import math as _math

_UNARY = {"neg", "abs", "sqrt", "floor", "ceil", "round"}
_BINARY = {"+", "-", "*", "/", "//", "%", "^", "min", "max"}


def _apply_unary(op, x):
    if op == "neg":
        return -x
    if op == "abs":
        return abs(x)
    if op == "sqrt":
        if x < 0:
            raise ValueError("sqrt of negative")
        return _math.sqrt(x)
    if op == "floor":
        return _math.floor(x)
    if op == "ceil":
        return _math.ceil(x)
    if op == "round":
        return round(x)
    raise ValueError("unknown unary: " + op)


def _apply_binary(op, a, b):
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "/":
        if b == 0:
            raise ValueError("division by zero")
        return a / b
    if op == "//":
        if b == 0:
            raise ValueError("division by zero")
        return a // b
    if op == "%":
        if b == 0:
            raise ValueError("modulo by zero")
        return a % b
    if op == "^":
        return a ** b
    if op == "min":
        return min(a, b)
    if op == "max":
        return max(a, b)
    raise ValueError("unknown binary: " + op)


def evaluate(tokens, variables=None):
    "يقيم سلسلة RPN؛ يقبل نصًا أو قائمة."
    if isinstance(tokens, str):
        tokens = tokens.split()
    variables = variables or {}
    stack = []
    steps = 0
    for token in tokens:
        steps += 1
        if token in _BINARY:
            if len(stack) < 2:
                raise ValueError("stack underflow at: " + token)
            b = stack.pop()
            a = stack.pop()
            stack.append(_apply_binary(token, a, b))
        elif token in _UNARY:
            if not stack:
                raise ValueError("stack underflow at: " + token)
            stack.append(_apply_unary(token, stack.pop()))
        elif token in variables:
            stack.append(variables[token])
        else:
            try:
                if "." in token or "e" in token.lower():
                    stack.append(float(token))
                else:
                    stack.append(int(token))
            except ValueError:
                raise ValueError("unknown token: " + token)
    if len(stack) != 1:
        raise ValueError("expected single result, got " + str(len(stack)))
    return stack[0], steps


def evaluate_value(tokens, variables=None):
    "يقيم ويرجع القيمة فقط."
    value, _steps = evaluate(tokens, variables)
    return value


def is_valid(tokens):
    "هل التعبير صالح؟"
    try:
        evaluate(tokens)
        return True
    except ValueError:
        return False


def to_infix(tokens):
    "يحوّل RPN إلى تعبير infix بأقواس."
    if isinstance(tokens, str):
        tokens = tokens.split()
    stack = []
    for token in tokens:
        if token in _BINARY:
            if len(stack) < 2:
                raise ValueError("stack underflow")
            b = stack.pop()
            a = stack.pop()
            stack.append("(" + a + " " + token + " " + b + ")")
        elif token in _UNARY:
            if not stack:
                raise ValueError("stack underflow")
            stack.append(token + "(" + stack.pop() + ")")
        else:
            stack.append(token)
    if len(stack) != 1:
        raise ValueError("malformed expression")
    return stack[0]


def max_stack_depth(tokens):
    "أقصى عمق مكدس أثناء التقييم."
    if isinstance(tokens, str):
        tokens = tokens.split()
    depth = 0
    current = 0
    for token in tokens:
        if token in _BINARY:
            current -= 1
        elif token in _UNARY:
            pass
        else:
            current += 1
        depth = max(depth, current)
    return depth


__all__ = [
    "evaluate", "evaluate_value", "is_valid", "to_infix",
    "max_stack_depth",
]
