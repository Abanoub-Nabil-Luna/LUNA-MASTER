"""luna_infix_postfix — تحويل شونتنغ يارد وتقييم التعبيرات.

 infix إلى postfix وإلى prefix، مع أولويات وأقواس. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

PRECEDENCE = {"+": 1, "-": 1, "*": 2, "/": 2, "%": 2, "^": 3}
RIGHT_ASSOC = {"^"}
_OPERATORS = set(PRECEDENCE)


def tokenize(expression):
    "يقطع تعبيرًا إلى رموز (أرقام، معرفات، معاملات، أقواس)."
    data = str(expression or "")
    pattern = _re.compile(r"\s*(\d+\.\d+|\d+|[A-Za-z_]\w*|[()+\-*/%^])")
    tokens = []
    pos = 0
    while pos < len(data):
        match = pattern.match(data, pos)
        if not match:
            rest = data[pos:].strip()
            if not rest:
                break
            raise ValueError("invalid character near: " + rest[:10])
        tokens.append(match.group(1))
        pos = match.end()
    return tokens


def to_postfix(expression):
    "يحول infix إلى postfix (شونتنغ يارد)."
    tokens = tokenize(expression)
    out = []
    stack = []
    for token in tokens:
        if token == "(":
            stack.append(token)
        elif token == ")":
            while stack and stack[-1] != "(":
                out.append(stack.pop())
            if not stack:
                raise ValueError("unbalanced parentheses")
            stack.pop()
        elif token in _OPERATORS:
            while (stack and stack[-1] in _OPERATORS
                   and (PRECEDENCE[stack[-1]] > PRECEDENCE[token]
                        or (PRECEDENCE[stack[-1]] == PRECEDENCE[token]
                            and token not in RIGHT_ASSOC))):
                out.append(stack.pop())
            stack.append(token)
        else:
            out.append(token)
    while stack:
        top = stack.pop()
        if top == "(":
            raise ValueError("unbalanced parentheses")
        out.append(top)
    if not out:
        raise ValueError("empty expression")
    return out


def to_prefix(expression):
    "يحول infix إلى prefix."
    postfix = to_postfix(expression)
    stack = []
    for token in postfix:
        if token in _OPERATORS:
            if len(stack) < 2:
                raise ValueError("malformed expression")
            b = stack.pop()
            a = stack.pop()
            stack.append(token + " " + a + " " + b)
        else:
            stack.append(token)
    if len(stack) != 1:
        raise ValueError("malformed expression")
    return stack[0]


def evaluate_postfix(tokens, variables=None):
    "يقيم postfix بقيم متغيرات اختيارية."
    if isinstance(tokens, str):
        tokens = tokens.split()
    variables = variables or {}
    stack = []
    for token in tokens:
        if token in _OPERATORS:
            if len(stack) < 2:
                raise ValueError("not enough operands")
            b = stack.pop()
            a = stack.pop()
            stack.append(_apply(token, a, b))
        elif token in variables:
            stack.append(variables[token])
        elif _re.match(r"^\d+\.\d+$", token):
            stack.append(float(token))
        elif _re.match(r"^\d+$", token):
            stack.append(int(token))
        else:
            raise ValueError("unknown token: " + token)
    if len(stack) != 1:
        raise ValueError("leftover operands")
    return stack[0]


def _apply(op, a, b):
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
    if op == "%":
        if b == 0:
            raise ValueError("modulo by zero")
        return a % b
    if op == "^":
        return a ** b
    raise ValueError("unknown operator: " + op)


def evaluate(expression, variables=None):
    "يقيم تعبير infix كاملًا."
    return evaluate_postfix(to_postfix(expression), variables)


def needs_parentheses(expression):
    "هل التعبير يحتاج أقواس توازن؟ (فحص سريع)"
    tokens = tokenize(expression)
    depth = 0
    for token in tokens:
        if token == "(":
            depth += 1
        elif token == ")":
            depth -= 1
            if depth < 0:
                return True
    return depth != 0


__all__ = [
    "PRECEDENCE", "tokenize", "to_postfix", "to_prefix",
    "evaluate_postfix", "evaluate", "needs_parentheses",
]
