"""Writes questions.jsonl. Every answer is computed here, by running the code or by brute force, never typed in."""
import contextlib
import io
import itertools
import json

Q = []


def add(kind, question, answer):
    Q.append({"id": f"{kind}-{len(Q) + 1:02d}", "kind": kind, "question": question, "answer": str(answer)})


def trace(src):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(src, {})
    add("trace", "What does this Python 3 program print? Give the exact output.\n\n```python\n" + src + "```",
        buf.getvalue().strip())


trace('''def f(x, acc=[]):
    acc.append(x)
    return sum(acc)

print(f(1) + f(2) + f(3, []) + f(4))
''')
trace('''fs = [lambda x: x + i for i in range(3)]
g = (f(10) for f in fs)
next(g)
print(sum(g), [f(0) for f in fs])
''')
trace('''class A:
    n = 0
    def __init__(self):
        self.n += 1
        A.n += 2

a, b = A(), A()
b.n += 10
print(a.n, b.n, A.n)
''')
trace('''def gen():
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
''')

add("math", "How many integers n with 1 <= n <= 1000000 are divisible by 7 or by 11, but not by 13?",
    sum(1 for n in range(1, 10 ** 6 + 1) if (n % 7 == 0 or n % 11 == 0) and n % 13))
add("math", "What are the last three digits of 7^2026 (that is, 7^2026 mod 1000)? Answer as a three-digit number.",
    "%03d" % pow(7, 2026, 1000))
def paths():
    ways = {(0, 0): 1}
    for x in range(9):
        for y in range(9):
            if (x, y) == (0, 0):
                continue
            ways[(x, y)] = 0 if (y > x or (x, y) == (4, 4)) else ways.get((x - 1, y), 0) + ways.get((x, y - 1), 0)
    return ways[(8, 8)]


add("math", "A path goes from (0,0) to (8,8) on the integer grid using only unit steps right or up. "
    "How many such paths never go strictly above the diagonal y = x and also avoid the point (4,4)?", paths())
add("math", "What is the sum of the decimal digits of 2^200?", sum(map(int, str(2 ** 200))))
add("math", "How many 6-digit positive integers (no leading zero) have digits that sum to 27 and contain no digit 9?",
    sum(1 for n in range(100000, 1000000) if "9" not in str(n) and sum(map(int, str(n))) == 27))


def puzzle1():
    sols = []
    people = ["Ann", "Ben", "Cho", "Dev", "Eve"]
    for p in itertools.permutations(range(1, 6)):
        pos = dict(zip(people, p))
        if (pos["Ann"] < pos["Ben"] and pos["Ben"] != pos["Ann"] + 1 and pos["Dev"] == pos["Cho"] + 1
                and pos["Dev"] < pos["Ann"] and pos["Eve"] in (2, 4)):
            sols.append("".join(n[0] for n in sorted(people, key=pos.get)))
    assert len(sols) == 1, sols
    return sols[0]


add("logic", "Five people stand in a line, positions 1 (front) to 5 (back): Ann, Ben, Cho, Dev, Eve. "
    "Ann is somewhere in front of Ben, but not directly in front of him. Cho and Dev are adjacent, and Cho is in front "
    "of Dev. Dev is in front of Ann. Eve is neither first nor last, and is not in position 3. "
    "Give the order from front to back as five initials, e.g. ABCDE.", puzzle1())


def puzzle2():
    sols = [(a, b, c) for a in range(1, 40) for b in range(a + 1, 40) for c in range(b + 1, 40)
            if a + b + c == 40 and a * b * c % 91 == 0 and (c - a) % 5 == 0]
    assert len(sols) == 1, sols
    return "%d,%d,%d" % sols[0]


add("logic", "Three distinct positive integers a < b < c sum to 40. Their product is divisible by 91, and c - a is "
    "divisible by 5. Find them. Answer as a,b,c.", puzzle2())


def lis(a):
    best = []
    for i, x in enumerate(a):
        best.append(1 + max([best[j] for j in range(i) if a[j] < x], default=0))
    return max(best)


ARR = [13, 4, 9, 21, 5, 6, 17, 7, 30, 8, 2, 19, 10, 26, 11, 3, 12, 25]
add("algo", f"What is the length of the longest strictly increasing subsequence of {ARR}?", lis(ARR))


def coins(target, kinds):
    best = [0] + [10 ** 9] * target
    for t in range(1, target + 1):
        best[t] = min(best[t - c] + 1 for c in kinds if c <= t)
    return best[target]


add("algo", "Using coins of value 1, 15, 22 and 31 (unlimited supply), what is the minimum number of coins "
    "needed to make exactly 97?", coins(97, [1, 15, 22, 31]))
add("math", "In how many ways can 12 identical balls be placed into 5 distinct boxes so that no box holds more than 4 balls?",
    sum(1 for t in itertools.product(range(5), repeat=5) if sum(t) == 12))
with open("questions.jsonl", "w") as f:
    for q in Q:
        f.write(json.dumps(q) + "\n")
print(len(Q), "questions")
for q in Q:
    print(q["id"], "=>", q["answer"])
