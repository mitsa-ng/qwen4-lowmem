## trace-01

What does this Python 3 program print? Give the exact output.

```python
def f(x, acc=[]):
    acc.append(x)
    return sum(acc)

print(f(1) + f(2) + f(3, []) + f(4))
```

## trace-02

What does this Python 3 program print? Give the exact output.

```python
fs = [lambda x: x + i for i in range(3)]
g = (f(10) for f in fs)
next(g)
print(sum(g), [f(0) for f in fs])
```

## trace-03

What does this Python 3 program print? Give the exact output.

```python
class A:
    n = 0
    def __init__(self):
        self.n += 1
        A.n += 2

a, b = A(), A()
b.n += 10
print(a.n, b.n, A.n)
```

## trace-04

What does this Python 3 program print? Give the exact output.

```python
def gen():
    x = yield 1
    while x < 20:
        x = yield x * 2

g = gen()
out = [next(g)]
for v in (3, 7, 12, 25, 4):
    try:
        out.append(g.send(v))
    except StopIteration:
        out.append("stop")
        break
print(out)
```

## math-05

How many integers n with 1 <= n <= 1000000 are divisible by 7 or by 11, but not by 13?

## math-06

What are the last three digits of 7^2026 (that is, 7^2026 mod 1000)? Answer as a three-digit number.

## math-07

A path goes from (0,0) to (8,8) on the integer grid using only unit steps right or up. How many such paths never go strictly above the diagonal y = x and also avoid the point (4,4)?

## math-08

What is the sum of the decimal digits of 2^200?

## math-09

How many 6-digit positive integers (no leading zero) have digits that sum to 27 and contain no digit 9?

## logic-10

Five people stand in a line, positions 1 (front) to 5 (back): Ann, Ben, Cho, Dev, Eve. Ann is somewhere in front of Ben, but not directly in front of him. Cho and Dev are adjacent, and Cho is in front of Dev. Dev is in front of Ann. Eve is neither first nor last, and is not in position 3. Give the order from front to back as five initials, e.g. ABCDE.

## logic-11

Three distinct positive integers a < b < c sum to 40. Their product is divisible by 91, and c - a is divisible by 5. Find them. Answer as a,b,c.

## algo-12

What is the length of the longest strictly increasing subsequence of [13, 4, 9, 21, 5, 6, 17, 7, 30, 8, 2, 19, 10, 26, 11, 3, 12, 25]?

## algo-13

Using coins of value 1, 15, 22 and 31 (unlimited supply), what is the minimum number of coins needed to make exactly 97?

## math-14

In how many ways can 12 identical balls be placed into 5 distinct boxes so that no box holds more than 4 balls?

