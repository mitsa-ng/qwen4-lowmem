import random
import time
import unittest
from routes import cheapest


def brute(n, flights, src, dst, k):
    adj = {}
    for a, b, p in flights:
        adj.setdefault(a, []).append((b, p))
    best = None
    stack = [(0, [src])]
    while stack:
        cost, path = stack.pop()
        if path[-1] == dst:
            cand = (cost, len(path), path)
            if best is None or cand < best:
                best = cand
        if len(path) - 1 <= k:
            for b, p in adj.get(path[-1], []):
                stack.append((cost + p, path + [b]))
    return None if best is None else (best[0], best[2])


class T(unittest.TestCase):
    def test_examples(self):
        f = [(0, 1, 100), (1, 2, 100), (0, 2, 500)]
        self.assertEqual(cheapest(3, f, 0, 2, 1), (200, [0, 1, 2]))
        self.assertEqual(cheapest(3, f, 0, 2, 0), (500, [0, 2]))
        self.assertEqual(cheapest(3, f, 2, 0, 5), None)
        self.assertEqual(cheapest(3, f, 1, 1, 0), (0, [1]))
        with self.assertRaises(ValueError):
            cheapest(3, f, 0, 2, -1)

    def test_stops_beat_greedy(self):
        # the cheap way into city 1 uses up the stops; the answer must take the dearer, shorter way
        f = [(0, 1, 5), (0, 2, 1), (2, 1, 1), (1, 3, 1)]
        self.assertEqual(cheapest(4, f, 0, 3, 1), (6, [0, 1, 3]))
        self.assertEqual(cheapest(4, f, 0, 3, 2), (3, [0, 2, 1, 3]))

    def test_ties(self):
        f = [(0, 1, 1), (1, 3, 1), (0, 2, 1), (2, 3, 1), (0, 3, 2)]
        self.assertEqual(cheapest(4, f, 0, 3, 3), (2, [0, 3]))
        g = [(0, 2, 1), (2, 3, 1), (0, 1, 1), (1, 3, 1)]
        self.assertEqual(cheapest(4, g, 0, 3, 3), (2, [0, 1, 3]))

    def test_parallel_edges(self):
        f = [(0, 1, 9), (0, 1, 4), (1, 2, 3), (1, 2, 7)]
        self.assertEqual(cheapest(3, f, 0, 2, 1), (7, [0, 1, 2]))

    def test_random(self):
        rnd = random.Random(11)
        for _ in range(400):
            n = rnd.randint(2, 6)
            fl = [(rnd.randrange(n), rnd.randrange(n), rnd.randint(1, 6)) for _ in range(rnd.randint(0, 12))]
            fl = [x for x in fl if x[0] != x[1]]
            s, d, k = rnd.randrange(n), rnd.randrange(n), rnd.randint(0, 4)
            self.assertEqual(cheapest(n, fl, s, d, k), brute(n, fl, s, d, k), (n, fl, s, d, k))

    def test_speed(self):
        rnd = random.Random(3)
        n = 200
        fl = [(rnd.randrange(n), rnd.randrange(n), rnd.randint(1, 1000)) for _ in range(5000)]
        fl = [x for x in fl if x[0] != x[1]]
        t = time.time()
        for k in (0, 3, 10, 50, 199):
            cheapest(n, fl, 0, n - 1, k)
        self.assertLess(time.time() - t, 5.0)


if __name__ == "__main__":
    unittest.main()
