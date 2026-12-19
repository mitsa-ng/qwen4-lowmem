import unittest
from ratelimit import TokenBucket


class T(unittest.TestCase):
    def test_burst(self):
        t = [0.0]
        b = TokenBucket(3, 1, clock=lambda: t[0])
        self.assertEqual([b.allow() for _ in range(4)], [True, True, True, False])

    def test_docstring_rules(self):
        t = [0.0]
        b = TokenBucket(3, 1, clock=lambda: t[0])
        self.assertTrue(b.allow(3))                     # exactly `cost` tokens is enough
        t[0] = 0.5
        self.assertAlmostEqual(b.wait_time(), 0.5)      # fractions count
        t[0] = 100
        self.assertTrue(b.allow(3))
        self.assertFalse(b.allow())                     # never above capacity
        self.assertFalse(b.allow(4))
        self.assertEqual(b.wait_time(4), float("inf"))
        t[0] = 50
        self.assertFalse(b.allow())                     # clock went back: nothing added
        t[0] = 51
        self.assertTrue(b.allow())                      # refill resumes from the new time
        for bad in (lambda: TokenBucket(0, 1), lambda: TokenBucket(1, 0), lambda: b.allow(0), lambda: b.wait_time(-1)):
            self.assertRaises(ValueError, bad)


if __name__ == "__main__":
    unittest.main()
