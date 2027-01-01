import unittest
from score import describe, multiset, assign, rotate_point, canonical_box


class Tests(unittest.TestCase):
    def test_sign(self):
        self.assertIn("sign", describe("-0.088***", "0.088***", "coefficient")["error"])

    def test_decimal(self):
        self.assertIn(
            "decimal displacement",
            describe("0.088***", "0.88***", "coefficient")["error"],
        )

    def test_stars(self):
        self.assertFalse(describe("-0.088***", "-0.088", "coefficient")["stars"])

    def test_digit(self):
        self.assertIn(
            "digit substitution", describe("-0.088", "-0.083", "coefficient")["error"]
        )

    def test_missing(self):
        self.assertEqual(describe("-0.088", "", "coefficient")["error"], "missing")

    def test_duplicates(self):
        self.assertEqual(multiset(["-0.088", "-0.088"], "-0.088"), (1, 2))

    def test_one_to_one(self):
        w = dict(canonical=[0.1, 0.1, 0.2, 0.2])
        self.assertEqual(
            sum(
                map(
                    len,
                    assign(
                        [w],
                        [
                            dict(id="a", bbox=[0, 0, 0.5, 0.5]),
                            dict(id="b", bbox=[0, 0, 0.5, 0.5]),
                        ],
                    ).values(),
                )
            ),
            1,
        )

    def test_rotation(self):
        x, y = rotate_point(0.25, 0.75, 90)
        self.assertEqual((x, y), (0.25, 0.25))
        self.assertEqual(rotate_point(x, y, 270), (0.25, 0.75))

    def test_parentheses(self):
        self.assertFalse(describe("(-13.12)", "-13.12", "statistic")["exact"])

    def test_crossing(self):
        self.assertFalse(
            assign(
                [dict(canonical=[0, 0, 1, 1])],
                [dict(id="a", bbox=[0.1, 0.1, 0.6, 0.6])],
            )
        )


if __name__ == "__main__":
    unittest.main()
