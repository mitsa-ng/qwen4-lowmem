"""Arithmetic expression evaluator: numbers, + - * / ^, unary +/-, parentheses."""

import re


def _tokenize(expr):
    pattern = re.compile(r"""
        \s*(?:
            (?P<num>(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)
           |(?P<op>[-+*/^()])
        )\s*
    """, re.X)
    pos = 0
    tokens = []
    while pos < len(expr):
        match = pattern.match(expr, pos)
        if not match or match.group("num") is None and match.group("op") is None:
            raise ValueError("malformed expression: %r" % expr[pos:])
        tokens.append(match.group("num") if match.group("num") is not None
                      else match.group("op"))
        pos = match.end()
    return tokens


def evaluate(expr):
    tokens = _tokenize(expr)
    pos = 0

    def peek():
        return tokens[pos] if pos < len(tokens) else None

    def take():
        nonlocal pos
        token = tokens[pos]
        pos += 1
        return token

    def expect(char):
        if peek() != char:
            raise ValueError("expected %r in %r" % (char, expr))
        take()

    def parse_unary():
        token = peek()
        if token in ("+", "-"):
            take()
            value = parse_unary()
            return -value if token == "-" else value
        return parse_power()

    def parse_power():
        value = parse_atom()
        if peek() == "^":
            take()
            return value ** parse_unary()
        return value

    def parse_atom():
        token = peek()
        if token is None:
            raise ValueError("unexpected end of expression in %r" % expr)
        if token == "(":
            take()
            value = parse_sum()
            expect(")")
            return value
        if token is not None and token not in ("+", "-", "*", "/", "^", ")"):
            take()
            return float(token)
        raise ValueError("unexpected token %r in %r" % (token, expr))

    def parse_sum():
        value = parse_term()
        while peek() in ("+", "-"):
            operator = take()
            right = parse_term()
            value = value + right if operator == "+" else value - right
        return value

    def parse_term():
        value = parse_unary()
        while peek() in ("*", "/"):
            operator = take()
            right = parse_unary()
            if operator == "*":
                value = value * right
            else:
                if right == 0:
                    raise ZeroDivisionError("division by zero")
                value = value / right
        return value

    result = parse_sum()
    if pos != len(tokens):
        raise ValueError("unexpected token %r in %r" % (peek(), expr))
    return float(result)
