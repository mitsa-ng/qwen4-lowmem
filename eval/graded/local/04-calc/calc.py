import re

_NUM = re.compile(r"(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?")


def _tokenize(s):
    tokens, i = [], 0
    while i < len(s):
        if s[i].isspace():
            i += 1
        elif s[i] in "+-*/^()":
            tokens.append(s[i])
            i += 1
        else:
            m = _NUM.match(s, i)
            if not m:
                raise ValueError(f"unexpected character {s[i]!r}")
            tokens.append(float(m.group()))
            i = m.end()
    return tokens


def evaluate(expr: str) -> float:
    tokens = _tokenize(expr)
    pos = 0

    def peek():
        return tokens[pos] if pos < len(tokens) else None

    def eat(tok):
        nonlocal pos
        if pos >= len(tokens) or tokens[pos] != tok:
            raise ValueError(f"expected {tok!r}")
        pos += 1

    def atom():
        nonlocal pos
        t = peek()
        if t is None:
            raise ValueError("missing operand")
        if isinstance(t, float):
            pos += 1
            return t
        if t == "(":
            eat("(")
            v = expr_()
            eat(")")
            return v
        raise ValueError("missing operand")

    def power():
        nonlocal pos
        base = atom()
        if peek() == "^":
            pos += 1
            return base ** unary()  # right-assoc; unary allowed in exponent
        return base

    def unary():
        t = peek()
        if t == "+":
            pos += 1
            return unary()
        if t == "-":
            pos += 1
            return -unary()
        return power()

    def term():
        nonlocal pos
        v = unary()
        while peek() in ("*", "/"):
            op = tokens[pos]
            pos += 1
            rhs = unary()
            if op == "*":
                v *= rhs
            else:
                if rhs == 0.0:
                    raise ZeroDivisionError("division by zero")
                v /= rhs
        return v

    def expr_():
        nonlocal pos
        v = term()
        while peek() in ("+", "-"):
            op = tokens[pos]
            pos += 1
            rhs = term()
            v = v + rhs if op == "+" else v - rhs
        return v

    if not tokens:
        raise ValueError("empty expression")
    value = expr_()
    if pos != len(tokens):
        raise ValueError("unexpected trailing input")
    return value


if __name__ == "__main__":
    assert evaluate("3") == 3.0
    assert evaluate("2.5") == 2.5
    assert evaluate(".5") == 0.5
    assert evaluate("10.") == 10.0
    assert evaluate("1e3") == 1000.0
    assert evaluate("1e+2") == 100.0
    assert evaluate("2.5E-2") == 0.025
    assert evaluate("1+2*3") == 7.0
    assert evaluate("(1+2)*3") == 9.0
    assert evaluate("2^3^2") == 512.0  # right assoc
    assert evaluate("-2^2") == -4.0
    assert evaluate("2^-1") == 0.5
    assert evaluate(" 1 / 4 ") == 0.25
    for bad in ["", "1+", "(", "1 2", "1)", "a", "1e", "((1)", "1..2"]:
        try:
            evaluate(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"no ValueError for {bad!r}")
    try:
        evaluate("1/0")
    except ZeroDivisionError:
        pass
    else:
        raise AssertionError("no ZeroDivisionError for 1/0")
    print("ok")
