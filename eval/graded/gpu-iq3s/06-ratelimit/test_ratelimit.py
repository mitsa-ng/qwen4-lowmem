import unittest
from ratelimit import TokenBucket


class T(unittest.TestCase):
    def test_burst(self):
        t = [0.0]
        b = TokenBucket(3, 1, clock=lambda: t[0])
        self.assertEqual([b.allow() for _ in range(4)], [True, True, True, False])


if __name__ == "__main__":
    unittest.main()
