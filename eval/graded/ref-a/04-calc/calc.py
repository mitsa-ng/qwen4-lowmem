"""Arithmetic expression evaluator (recursive descent, no eval)."""
import re

_TOKEN = re.compile(r"\s*(?:(\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?)|(.))")


def _tokenize(expr):
    tokens = []
    pos = 0
    expr = expr.rstrip()
    while pos < len(expr):
        m = _TOKEN.match(expr, pos)
        num, op = m.group(1), m.group(2)
        if num is not None:
            tokens.append(("num", float(num)))
        elif op in "+-*/^()":
            tokens.append(("op", op))
        else:
            raise ValueError(f"unexpected character {op!r} at {m.start(2)}")
        pos = m.end()
    return tokens


def evaluate(expr: str) -> float:
    if not isinstance(expr, str):
        raise ValueError("expression must be a string")
    tokens = _tokenize(expr)
    i = 0

    def peek():
        return tokens[i] if i < len(tokens) else (None, None)

    def take():
        nonlocal i
        tok = peek()
        if tok[0] is None:
            raise ValueError("unexpected end of expression")
        i += 1
        return tok

    # expr  := term (('+'|'-') term)*
    # term  := unary (('*'|'/') unary)*
    # unary := ('+'|'-') unary | power
    # power := atom ('^' unary)?      -- right assoc; exponent may carry a sign
    # atom  := number | '(' expr ')'
    def parse_expr():
        val = parse_term()
        while peek() in (("op", "+"), ("op", "-")):
            op = take()[1]
            rhs = parse_term()
            val = val + rhs if op == "+" else val - rhs
        return val

    def parse_term():
        val = parse_unary()
        while peek() in (("op", "*"), ("op", "/")):
            op = take()[1]
            rhs = parse_unary()
            if op == "*":
                val = val * rhs
            else:
                if rhs == 0:
                    raise ZeroDivisionError("division by zero")
                val = val / rhs
        return val

    def parse_unary():
        if peek() in (("op", "+"), ("op", "-")):
            op = take()[1]
            val = parse_unary()
            return -val if op == "-" else +val
        return parse_power()

    def parse_power():
        base = parse_atom()
        if peek() == ("op", "^"):
            take()
            exp = parse_unary()
            try:
                result = base ** exp
            except ZeroDivisionError:
                raise ZeroDivisionError("zero raised to a negative power")
            if isinstance(result, complex):
                raise ValueError("negative base with fractional exponent")
            return result
        return base

    def parse_atom():
        kind, val = take()
        if kind == "num":
            return val
        if val == "(":
            inner = parse_expr()
            if take() != ("op", ")"):
                raise ValueError("expected ')'")
            return inner
        raise ValueError(f"unexpected token {val!r}")

    if not tokens:
        raise ValueError("empty expression")
    result = parse_expr()
    if i != len(tokens):
        raise ValueError(f"unexpected token {tokens[i][1]!r}")
    return float(result)


if __name__ == "__main__":
    cases = {
        "3": 3.0, "2.5": 2.5, ".5": 0.5, "10.": 10.0, "1e3": 1000.0, "2.5E-2": 0.025,
        "1+2*3": 7.0, "(1+2)*3": 9.0, "10-4-3": 3.0, "8/4/2": 1.0, "2^3^2": 512.0,
        "-2^2": -4.0, "2^-1": 0.5, "--3": 3.0, "-(2+3)": -5.0, "2*-3": -6.0,
        " 1 +\t2 ": 3.0, "(-2)^2": 4.0, "2^-1^2": 0.5, "-2^-2": -0.25, "+4": 4.0,
        "2*3^2": 18.0, "1-2^2": -3.0, "2^2*3": 12.0, "2 ^ (1+1)": 4.0, "1e+2": 100.0,
    }
    for e, want in cases.items():
        got = evaluate(e)
        assert got == want and type(got) is float, (e, got, want)
    for bad in ["", "   ", "1 +", "(1", "1)", "()", "1 2", "2 3+1", "a", "1 $ 2", "*1",
                "1..2", ".", "1e", "e3", "1^", "(1+2))", "1.2.3", "1 (2)", "(1)(2)", "0^-0.5x"]:
        try:
            evaluate(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"no ValueError for {bad!r}")
    for z in ["1/0", "1/(2-2)", "0/0", "1/0.0"]:
        try:
            evaluate(z)
        except ZeroDivisionError:
            pass
        else:
            raise AssertionError(z)
    print("calc ok")
