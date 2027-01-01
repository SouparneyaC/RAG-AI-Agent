import unittest
from run import assess_cell, score_case

CASE = dict(
    kind="table",
    page=1,
    table="I",
    panel="A",
    columns=["Model 1", "Model 2"],
    column="Model 2",
    model=2,
    row="Exposure",
    group="",
    coefficient="-0.200",
    stars="**",
    statistic="-2.10",
)
HEADER = "Table I\nPanel A: Results\n                 (1)            (2)\n"
ROW = (
    "Exposure       0.100           -0.200**\n               (1.20)          (-2.10)\n"
)


class ScorerTests(unittest.TestCase):
    def test_dense(self):
        self.assertTrue(assess_cell(HEADER + ROW, CASE)["complete"])

    def test_numeric_without_row(self):
        result = assess_cell("Other -0.200** (-2.10)", CASE)
        self.assertTrue(result["numerical"])
        self.assertFalse(result["complete"])

    def test_wrong_panel(self):
        self.assertFalse(
            assess_cell(HEADER.replace("Panel A", "Panel B") + ROW, CASE)["complete"]
        )

    def test_wrong_stat(self):
        self.assertFalse(
            assess_cell(HEADER + ROW.replace("-2.10", "-1.20"), CASE)["complete"]
        )

    def test_wrong_stars(self):
        self.assertFalse(assess_cell(HEADER + ROW.replace("**", "*"), CASE)["complete"])

    def test_wrong_column(self):
        self.assertFalse(
            assess_cell(
                HEADER
                + ROW.replace("0.100           -0.200**", "-0.200**           0.100"),
                CASE,
            )["complete"]
        )

    def test_sparse_unpositioned(self):
        self.assertFalse(
            assess_cell(
                "Table I\nPanel A: Results\n(1) (2)\nExposure -0.200**\n(-2.10)", CASE
            )["complete"]
        )

    def test_blank(self):
        c = {
            **CASE,
            "kind": "blank",
            "model": 1,
            "coefficient": None,
            "statistic": None,
            "stars": "",
        }
        self.assertTrue(
            assess_cell(
                HEADER
                + "Exposure                       -0.200**\n                               (-2.10)",
                c,
            )["complete"]
        )
        self.assertFalse(assess_cell(HEADER + ROW, c)["complete"])

    def test_chunk_boundary(self):
        self.assertTrue(score_case(CASE, [[HEADER + ROW]])["complete"])
        self.assertFalse(score_case(CASE, [[HEADER, ROW]])["complete"])


if __name__ == "__main__":
    unittest.main()
