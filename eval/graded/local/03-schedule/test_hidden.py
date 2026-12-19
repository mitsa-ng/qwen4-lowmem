import random
import unittest
from schedule import merge, free_slots


def brute_free(busy, a, b, m):
    cov = [False] * (b - a)
    for s, e in busy:
        for t in range(max(s, a), min(e, b)):
            cov[t - a] = True
    out, i = [], 0
    while i < len(cov):
        if cov[i]:
            i += 1
            continue
        j = i
        while j < len(cov) and not cov[j]:
            j += 1
        if j - i >= m:
            out.append((a + i, a + j))
        i = j
    return out


class T(unittest.TestCase):
    def test_merge(self):
        self.assertEqual(merge([]), [])
        self.assertEqual(merge([(5, 8), (1, 3), (2, 4)]), [(1, 4), (5, 8)])
        self.assertEqual(merge([(1, 2), (2, 3)]), [(1, 3)])
        self.assertEqual(merge([(1, 10), (2, 3), (4, 5)]), [(1, 10)])
        self.assertEqual(merge([(-5, -1), (-2, 0)]), [(-5, 0)])
        self.assertEqual(merge([[1, 2], [3, 4]]), [(1, 2), (3, 4)])

    def test_merge_bad(self):
        for bad in ([(3, 3)], [(1, 2), (5, 4)]):
            with self.assertRaises(ValueError):
                merge(bad)

    def test_free(self):
        self.assertEqual(free_slots([], 0, 10, 1), [(0, 10)])
        self.assertEqual(free_slots([(2, 4), (6, 7)], 0, 10, 1), [(0, 2), (4, 6), (7, 10)])
        self.assertEqual(free_slots([(2, 4), (6, 7)], 0, 10, 3), [(7, 10)])
        self.assertEqual(free_slots([(-5, 3), (8, 50)], 0, 10, 1), [(3, 8)])
        self.assertEqual(free_slots([(0, 10)], 0, 10, 1), [])
        self.assertEqual(free_slots([(20, 30)], 0, 10, 10), [(0, 10)])
        self.assertEqual(free_slots([(20, 30)], 0, 10, 11), [])

    def test_free_bad(self):
        with self.assertRaises(ValueError):
            free_slots([], 5, 5, 1)
        with self.assertRaises(ValueError):
            free_slots([], 0, 5, 0)

    def test_random(self):
        rnd = random.Random(7)
        for _ in range(300):
            busy = []
            for _ in range(rnd.randint(0, 8)):
                s = rnd.randint(-10, 60)
                busy.append((s, s + rnd.randint(1, 15)))
            a = rnd.randint(-5, 30)
            b = a + rnd.randint(1, 40)
            m = rnd.randint(1, 6)
            self.assertEqual(free_slots(busy, a, b, m), brute_free(busy, a, b, m))
            got = merge(busy)
            self.assertEqual(got, sorted(got))
            self.assertTrue(all(x[1] < y[0] for x, y in zip(got, got[1:])))
            self.assertEqual(brute_free(got, -20, 90, 1), brute_free(busy, -20, 90, 1))


if __name__ == "__main__":
    unittest.main()
