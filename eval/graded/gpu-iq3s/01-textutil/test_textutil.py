import unittest
from textutil import slugify, wrap


class T(unittest.TestCase):
    def test_slug(self):
        self.assertEqual(slugify("Hello,  World!"), "hello-world")

    def test_wrap(self):
        self.assertEqual(wrap("aaa bbb ccc", 7), ["aaa bbb", "ccc"])


if __name__ == "__main__":
    unittest.main()
