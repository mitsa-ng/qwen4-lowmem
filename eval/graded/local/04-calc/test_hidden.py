import unittest
from calc import evaluate


class T(unittest.TestCase):
    def ok(self, expr, want):
        got = evaluate(expr)
        self.assertIsInstance(got, float, expr)
        self.assertAlmostEqual(got, want, places=9, msg=expr)

    def test_basic(self):
        self.ok("1+2*3", 7)
        self.ok(" ( 1 + 2 ) * 3 ", 9)
        self.ok("10/4", 2.5)
        self.ok("8-3-2", 3)
        self.ok("8/4/2", 1)
        self.ok("7", 7)

    def test_numbers(self):
        self.ok(".5+10.", 10.5)
        self.ok("1e3", 1000)
        self.ok("2.5E-2*4", 0.1)
        self.ok("1e+2", 100)

    def test_power(self):
        self.ok("2^3^2", 512)
        self.ok("2*3^2", 18)
        self.ok("(2*3)^2", 36)
        self.ok("2^-1", 0.5)
        self.ok("2^-2^2", 2 ** -4)

    def test_unary(self):
        self.ok("-2^2", -4)
        self.ok("(-2)^2", 4)
        self.ok("--3", 3)
        self.ok("-+-3", 3)
        self.ok("2*-3", -6)
        self.ok("2--3", 5)
        self.ok("-(1+2)*3", -9)

    def test_nested(self):
        self.ok("((((1))))+((2))", 3)
        self.ok("3*(2+(4-1)*2)^2/8", 24)

    def test_errors(self):
        for bad in ("", "   ", "1+", "*2", "(1+2", "1+2)", "1 2", "2..3", "a+1", "1+*2", "()", "1e", "3 + (4 * ) 2",
                    "2^", "1,2"):
            with self.assertRaises(ValueError, msg=repr(bad)):
                evaluate(bad)

    def test_zero_division(self):
        for bad in ("1/0", "1/(2-2)", "5/(1-1.0)"):
            with self.assertRaises(ZeroDivisionError, msg=bad):
                evaluate(bad)


if __name__ == "__main__":
    unittest.main()
