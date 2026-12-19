Create `calc.py` in this directory with `evaluate(expr: str) -> float`, an arithmetic expression evaluator. Do not use `eval`, `exec`, `ast` or `compile`.

Grammar:
- numbers: decimal literals such as `3`, `2.5`, `.5`, `10.`, and exponent forms such as `1e3`, `1e+2`, `2.5E-2`
- binary operators `+ - * /` (left associative) and `^` for power (right associative, binds tighter than `* /`)
- unary `+` and `-`, which bind tighter than `* /` but looser than `^`: `-2^2` is `-4`, and `2^-1` is `0.5`
- parentheses; whitespace is allowed anywhere between tokens

Errors:
- malformed input (empty string, unknown character, unbalanced parentheses, missing operand, two numbers in a row, etc.) raises `ValueError`
- division by zero raises `ZeroDivisionError`

The result is always a `float`.
