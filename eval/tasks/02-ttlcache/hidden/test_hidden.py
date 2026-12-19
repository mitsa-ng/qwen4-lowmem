import unittest
from cache import TTLCache


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


class T(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()

    def test_args(self):
        for a in ((0, 1), (1, 0), (-1, 5), (3, -2)):
            with self.assertRaises(ValueError):
                TTLCache(*a)

    def test_basic(self):
        c = TTLCache(2, 10, self.clock)
        c.set("a", 1)
        self.assertEqual(c.get("a"), 1)
        self.assertEqual(c.get("zz"), None)
        self.assertEqual(c.get("zz", 7), 7)
        self.assertEqual(len(c), 1)
        self.assertTrue(c.delete("a"))
        self.assertFalse(c.delete("a"))
        self.assertEqual(len(c), 0)

    def test_expiry_boundary(self):
        c = TTLCache(2, 10, self.clock)
        c.set("a", 1)
        self.clock.t += 9.999
        self.assertEqual(c.get("a"), 1)
        self.assertIn("a", c)
        self.clock.t += 0.001
        self.assertIsNone(c.get("a"))
        self.assertNotIn("a", c)
        self.assertEqual(len(c), 0)
        self.assertFalse(c.delete("a"))

    def test_get_does_not_extend_ttl(self):
        c = TTLCache(2, 10, self.clock)
        c.set("a", 1)
        self.clock.t += 6
        c.get("a")
        self.clock.t += 6
        self.assertIsNone(c.get("a"))

    def test_set_restarts_ttl(self):
        c = TTLCache(2, 10, self.clock)
        c.set("a", 1)
        self.clock.t += 6
        c.set("a", 2)
        self.clock.t += 6
        self.assertEqual(c.get("a"), 2)

    def test_lru(self):
        c = TTLCache(2, 100, self.clock)
        c.set("a", 1)
        c.set("b", 2)
        c.get("a")
        c.set("c", 3)
        self.assertEqual(c.keys(), ["a", "c"])
        self.assertIsNone(c.get("b"))

    def test_contains_keeps_order(self):
        c = TTLCache(2, 100, self.clock)
        c.set("a", 1)
        c.set("b", 2)
        self.assertTrue("a" in c)
        c.set("c", 3)
        self.assertEqual(c.keys(), ["b", "c"])

    def test_update_is_recent(self):
        c = TTLCache(2, 100, self.clock)
        c.set("a", 1)
        c.set("b", 2)
        c.set("a", 9)
        c.set("c", 3)
        self.assertEqual(c.keys(), ["a", "c"])
        self.assertEqual(c.get("a"), 9)

    def test_expired_dropped_before_lru(self):
        c = TTLCache(2, 10, self.clock)
        c.set("old", 1)
        self.clock.t += 5
        c.set("new", 2)
        c.get("old")                  # old is now the most recently used
        self.clock.t += 5             # old expires, new lives
        c.set("x", 3)
        self.assertEqual(c.keys(), ["new", "x"])
        self.assertEqual(len(c), 2)

    def test_none_value(self):
        c = TTLCache(2, 10, self.clock)
        c.set("a", None)
        self.assertEqual(c.get("a", "dflt"), None)
        self.assertEqual(len(c), 1)


if __name__ == "__main__":
    unittest.main()
