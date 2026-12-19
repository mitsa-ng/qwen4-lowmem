import unittest
from textutil import slugify, wrap


class T(unittest.TestCase):
    def test_slug_basic(self):
        self.assertEqual(slugify("Hello,  World!"), "hello-world")
        self.assertEqual(slugify("  --A  b__c-- "), "a-b-c")

    def test_slug_accents(self):
        self.assertEqual(slugify("Crème Brûlée à la carte"), "creme-brulee-a-la-carte")
        self.assertEqual(slugify("naïve façade"), "naive-facade")

    def test_slug_empty(self):
        self.assertEqual(slugify("!!!"), "")
        self.assertEqual(slugify(""), "")
        self.assertEqual(slugify("日本語"), "")

    def test_wrap_exact(self):
        self.assertEqual(wrap("aaa bbb ccc", 7), ["aaa bbb", "ccc"])
        self.assertEqual(wrap("aaa bbb ccc", 11), ["aaa bbb ccc"])
        self.assertEqual(wrap("a b c", 1), ["a", "b", "c"])

    def test_wrap_whitespace(self):
        self.assertEqual(wrap("", 5), [])
        self.assertEqual(wrap("   \n\t ", 5), [])
        self.assertEqual(wrap("  a \n b\t\tc ", 3), ["a b", "c"])

    def test_wrap_long_word(self):
        self.assertEqual(wrap("abcdefgh", 3), ["abc", "def", "gh"])
        self.assertEqual(wrap("xx abcdefg y", 3), ["xx", "abc", "def", "g y"])
        self.assertEqual(wrap("abcdef", 3), ["abc", "def"])

    def test_wrap_bad_width(self):
        with self.assertRaises(ValueError):
            wrap("a", 0)

    def test_wrap_lines_fit(self):
        text = "the quick brown fox jumps over the lazy dog " * 5
        for width in range(1, 30):
            lines = wrap(text, width)
            self.assertTrue(all(0 < len(x) <= width for x in lines), width)
            self.assertEqual("".join(lines).replace(" ", ""), text.replace(" ", ""))


if __name__ == "__main__":
    unittest.main()
