import copy
import unittest
from evaluate import assess_hierarchy
from normalization import normalize_header
from continuation import compatible, link


def reference(**changes):
    r = dict(
        id="r",
        kind="table",
        page=1,
        table="I",
        panel="A",
        group="Group",
        row="Size",
        model=1,
        column="ΔReturn",
        header_path=["ΔReturn"],
        parent_path=["Group"],
        coefficient="-0.125",
        stars="**",
        statistic="-2.30",
        statistic_type="t-statistic",
        span={"parent_row_span": 3},
    )
    r.update(changes)
    return r


def cell(**changes):
    c = dict(
        pages=[1],
        table="I",
        panel="A",
        group="Group",
        parent_path=["Group"],
        row="Size",
        model=1,
        column_index=1,
        header_path=["ΔReturn"],
        coefficient="-0.125",
        stars="**",
        statistic="-2.30",
        statistic_type="t-statistic",
        status="observed",
        parent_row_span=3,
    )
    c.update(changes)
    return c


class NegativeControls(unittest.TestCase):
    def score(self, c, r=None):
        return assess_hierarchy([r or reference()], [c], "B")[0]

    def test_positive(self):
        s = self.score(cell())
        self.assertTrue(s["strict"])
        self.assertTrue(s["row_span_correct"])

    def test_parent_propagated_too_far(self):
        self.assertFalse(self.score(cell(parent_row_span=4))["row_span_correct"])

    def test_other_panel(self):
        self.assertFalse(self.score(cell(panel="B"))["strict"])

    def test_blank_populated(self):
        r = reference(
            kind="blank",
            coefficient=None,
            stars="",
            statistic=None,
            statistic_type=None,
        )
        self.assertFalse(self.score(cell(), r)["strict"])

    def test_subtotal_as_leaf(self):
        self.assertFalse(self.score(cell(row="Subtotal"))["strict"])

    def test_nested_hierarchy(self):
        s = self.score(cell(parent_path=["Group", "Wrong"]))
        self.assertFalse(s["parent_correct"])

    def test_swapped_parent(self):
        self.assertFalse(
            self.score(cell(group="Other", parent_path=["Other"]))["strict"]
        )

    def test_merged_column(self):
        r = reference(
            header_path=["Parent", "Return"],
            column="Parent Return",
            span={"parent_col_span": 2},
        )
        s = self.score(cell(header_path=["Parent", "Return"], parent_col_span=3), r)
        self.assertFalse(s["column_span_correct"])

    def test_symbol_no_repair(self):
        for value in ("A Return", "B Risk", "O.25", "l", "x", "∆", "△"):
            self.assertEqual(normalize_header([value], True)[0], [value])

    def test_delta_context(self):
        self.assertEqual(normalize_header(["∆Return"], False)[0], ["∆Return"])
        self.assertEqual(normalize_header(["∆Return"], True)[0], ["ΔReturn"])

    def test_wrong_normalization(self):
        r = reference(column="∆Return")
        s = self.score(
            cell(
                header_path=["∆Return"],
                normalized_header_path=["ΔReturn"],
                normalization=[{"reason": "contextual change"}],
            ),
            r,
        )
        self.assertTrue(s["incorrect_normalization"])

    def test_continuation_unrelated(self):
        a = dict(
            page=1,
            document="d",
            table="I",
            centers=[0.5, 0.7],
            models=[1, 2],
            headers=[["1"], ["2"]],
        )
        self.assertFalse(compatible(a, dict(a, page=2, table="II", continued=True)))
        self.assertFalse(compatible(a, dict(a, page=2, continued=False)))
        self.assertTrue(compatible(a, dict(a, page=2, continued=True)))

    def test_statistic_other_model(self):
        s = self.score(cell(statistic="-1.75"))
        self.assertTrue(s["pair_wrong"])
        self.assertFalse(s["strict"])

    def test_missing_prediction(self):
        s = assess_hierarchy([reference()], [], "A")[0]
        self.assertEqual(s["classification"], "unresolved")


if __name__ == "__main__":
    unittest.main()
