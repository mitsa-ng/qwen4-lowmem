import unittest
from ratelimit import TokenBucket


class T(unittest.TestCase):
    def mk(self, cap, rate):
        self.t = [50.0]
        return TokenBucket(cap, rate, clock=lambda: self.t[0])

    def test_args(self):
        for a in ((0, 1), (1, 0), (-1, 1), (1, -1)):
            with self.assertRaises(ValueError):
                TokenBucket(*a)

    def test_burst(self):
        b = self.mk(3, 1)
        self.assertEqual([b.allow() for _ in range(4)], [True, True, True, False])

    def test_fractional_refill(self):
        b = self.mk(1, 2)
        self.assertTrue(b.allow())
        self.t[0] += 0.25
        self.assertFalse(b.allow())
        self.t[0] += 0.25
        self.assertTrue(b.allow())

    def test_small_steps_accumulate(self):
        b = self.mk(1, 1)
        self.assertTrue(b.allow())
        for _ in range(10):
            self.t[0] += 0.1
            b.wait_time()
        self.t[0] += 0.001
        self.assertTrue(b.allow())

    def test_capped(self):
        b = self.mk(2, 1)
        self.t[0] += 1000
        self.assertEqual([b.allow() for _ in range(3)], [True, True, False])

    def test_cost(self):
        b = self.mk(5, 1)
        self.assertTrue(b.allow(5))
        self.assertFalse(b.allow(0.5))
        self.t[0] += 0.5
        self.assertTrue(b.allow(0.5))
        self.assertFalse(b.allow(6))
        with self.assertRaises(ValueError):
            b.allow(0)
        with self.assertRaises(ValueError):
            b.allow(-1)

    def test_refused_takes_nothing(self):
        b = self.mk(2, 1)
        self.assertTrue(b.allow(2))
        self.t[0] += 1
        self.assertFalse(b.allow(2))
        self.assertTrue(b.allow(1))

    def test_wait_time(self):
        b = self.mk(4, 2)
        self.assertEqual(b.wait_time(), 0.0)
        self.assertTrue(b.allow(4))
        self.assertAlmostEqual(b.wait_time(1), 0.5)
        self.assertAlmostEqual(b.wait_time(3), 1.5)
        self.assertEqual(b.wait_time(5), float("inf"))
        self.t[0] += 1.5
        self.assertEqual(b.wait_time(3), 0.0)
        self.assertTrue(b.allow(3))

    def test_clock_backwards(self):
        b = self.mk(2, 1)
        self.assertTrue(b.allow(2))
        self.t[0] -= 30
        self.assertFalse(b.allow())
        self.assertAlmostEqual(b.wait_time(1), 1.0)
        self.t[0] += 1
        self.assertTrue(b.allow())
        self.assertFalse(b.allow())


if __name__ == "__main__":
    unittest.main()
