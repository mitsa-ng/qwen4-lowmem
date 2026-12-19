import re

TOKEN = re.compile(r"\s*(?:(\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?)|(.))")


def evaluate(expr):
    expr = expr.rstrip()
    toks, pos = [], 0
    while pos < len(expr):
        m = TOKEN.match(expr, pos)
        if not m:
            break
        if m.group(1):
            toks.append(("n", float(m.group(1))))
        elif m.group(2) in "+-*/^()":
            toks.append(("o", m.group(2)))
        else:
            raise ValueError(expr)
        pos = m.end()
    if expr[pos:].strip():
        raise ValueError(expr)
    i = 0

    def peek():
        return toks[i][1] if i < len(toks) and toks[i][0] == "o" else None

    def atom():
        nonlocal i
        if i >= len(toks):
            raise ValueError(expr)
        kind, v = toks[i]
        i += 1
        if kind == "n":
            return v
        if v == "(":
            r = add()
            if peek() != ")":
                raise ValueError(expr)
            i += 1
            return r
        raise ValueError(expr)

    def power():
        nonlocal i
        base = atom()
        if peek() == "^":
            i += 1
            return base ** unary()
        return base

    def unary():
        nonlocal i
        if peek() in ("+", "-"):
            op = toks[i][1]
            i += 1
            v = unary()
            return -v if op == "-" else v
        return power()

    def mul():
        nonlocal i
        v = unary()
        while peek() in ("*", "/"):
            op = toks[i][1]
            i += 1
            r = unary()
            v = v * r if op == "*" else v / r
        return v

    def add():
        nonlocal i
        v = mul()
        while peek() in ("+", "-"):
            op = toks[i][1]
            i += 1
            r = mul()
            v = v + r if op == "+" else v - r
        return v

    out = add()
    if i != len(toks):
        raise ValueError(expr)
    return float(out)
