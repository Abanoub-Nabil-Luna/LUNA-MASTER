"""luna_expr_eval — آلة حاسبة تعبيرية بدوال ومتغيرات وثوابت.

أمان كامل بلا eval: محلل تكراري نازل. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import math as _math

CONSTANTS = {"pi": _math.pi, "e": _math.e, "tau": _math.tau}
FUNCTIONS = {
    "abs": abs, "min": min, "max": max, "round": round,
    "sqrt": _math.sqrt, "floor": _math.floor, "ceil": _math.ceil,
    "sin": _math.sin, "cos": _math.cos, "tan": _math.tan,
    "log": _math.log, "exp": _math.exp,
}


class _Parser:
    def __init__(self, text, variables):
        self.tokens = self._lex(text)
        self.pos = 0
        self.variables = variables

    def _lex(self, text):
        import re as _re
        pattern = _re.compile(r"\s*(\d+\.\d+|\d+|[A-Za-z_]\w*|[(),+\-*/%^])")
        tokens = []
        pos = 0
        while pos < len(text):
            match = pattern.match(text, pos)
            if not match:
                rest = text[pos:].strip()
                if not rest:
                    break
                raise ValueError("invalid near: " + rest[:10])
            tokens.append(match.group(1))
            pos = match.end()
        return tokens

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def next(self):
        token = self.peek()
        if token is None:
            raise ValueError("unexpected end")
        self.pos += 1
        return token

    def parse_expr(self):
        value = self.parse_term()
        while self.peek() in ("+", "-"):
            op = self.next()
            rhs = self.parse_term()
            value = value + rhs if op == "+" else value - rhs
        return value

    def parse_term(self):
        value = self.parse_power()
        while self.peek() in ("*", "/", "%"):
            op = self.next()
            rhs = self.parse_power()
            if op == "*":
                value *= rhs
            elif op == "/":
                if rhs == 0:
                    raise ValueError("division by zero")
                value /= rhs
            else:
                if rhs == 0:
                    raise ValueError("modulo by zero")
                value %= rhs
        return value

    def parse_power(self):
        base = self.parse_unary()
        if self.peek() == "^":
            self.next()
            return base ** self.parse_power()
        return base

    def parse_unary(self):
        if self.peek() == "-":
            self.next()
            return -self.parse_unary()
        if self.peek() == "+":
            self.next()
            return self.parse_unary()
        return self.parse_atom()

    def parse_atom(self):
        token = self.next()
        if token == "(":
            value = self.parse_expr()
            if self.next() != ")":
                raise ValueError("missing closing parenthesis")
            return value
        if _set_match_number(token):
            return float(token) if "." in token else int(token)
        if token in CONSTANTS:
            return CONSTANTS[token]
        if token in FUNCTIONS:
            args = [self.parse_expr()]
            while self.peek() == ",":
                self.next()
                args.append(self.parse_expr())
            if self.next() != ")":
                raise ValueError("missing closing parenthesis in call")
            return FUNCTIONS[token](*args)
        if token in self.variables:
            return self.variables[token]
        raise ValueError("unknown identifier: " + token)


def _set_match_number(token):
    try:
        float(token)
        return token.replace(".", "", 1).isdigit()
    except ValueError:
        return False


def evaluate(expression, variables=None):
    "يقيم تعبيرًا رياضيًا آمنًا."
    parser = _Parser(str(expression or ""), dict(variables or {}))
    if not parser.tokens:
        raise ValueError("empty expression")
    value = parser.parse_expr()
    if parser.peek() is not None:
        raise ValueError("unexpected token: " + str(parser.peek()))
    return value


def evaluate_int(expression, variables=None):
    "يقيم ويرجع عددًا صحيحًا."
    value = evaluate(expression, variables)
    if isinstance(value, float):
        if not value.is_integer():
            raise ValueError("result not integer: " + str(value))
        return int(value)
    return value


def available_functions():
    "أسماء الدوال المدعومة."
    return sorted(FUNCTIONS.keys())


def available_constants():
    "أسماء الثوابت المدعومة."
    return sorted(CONSTANTS.keys())


def is_safe_expression(expression):
    "هل التعبير يحتوي رموزًا خطرة أو محارف غير مدعومة؟"
    import re as _re
    text = str(expression or "")
    if not text:
        return False
    if _re.search(r"__|import|exec|eval|open|lambda", text):
        return False
    return _re.fullmatch(r"[0-9a-zA-Z_+\-*/%^().,\s]+", text) is not None


__all__ = [
    "CONSTANTS", "FUNCTIONS", "evaluate", "evaluate_int",
    "available_functions", "available_constants", "is_safe_expression",
]
