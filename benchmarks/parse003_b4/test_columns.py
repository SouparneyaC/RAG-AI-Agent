import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from run_columns import build, b3
from anchors import select_columns, date_label


class ColumnTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.image = Path(self.temp.name) / "synthetic.png"
        Image.new("RGB", (1000, 1000), "white").save(self.image)

    def tearDown(self):
        self.temp.cleanup()

    def page(self):
        words = []

        def word(s, x, y, width=0.04):
            words.append(
                dict(
                    text=s,
                    confidence=0.99,
                    box=[x * 1000, y * 1000, (x + width) * 1000, (y + 0.012) * 1000],
                )
            )

        word("in millions", 0.1, 0.05, 0.12)
        word("Cost", 0.56, 0.12, 0.04)
        word("Fair Value", 0.74, 0.12, 0.08)
        for y, year in ((0.20, "2024"), (0.40, "2023")):
            word("December", 0.10, y, 0.08)
            word("31,", 0.19, y, 0.025)
            word(year, 0.23, y, 0.04)
            word("Debt", 0.1, y + 0.04, 0.05)
            word("100", 0.61, y + 0.04, 0.04)
            word("200" if year == "2024" else "300", 0.81, y + 0.04, 0.04)
            word("Equity", 0.1, y + 0.08, 0.06)
            word("50", 0.81, y + 0.08, 0.04)
        return dict(
            document="synthetic",
            document_sha256="synthetic",
            page=1,
            rotation=0,
            size=[1000, 1000],
            engine="synthetic",
            path=str(self.image),
            words=words,
        )

    def test_date_looks_numeric(self):
        self.assertTrue(date_label("December 31, 2024"))
        self.assertFalse(date_label("2024"))
        self.assertFalse(date_label("December 31, 2024 100 200"))
        g, diag = build(self.page(), [0.05, 0.10, 0.95, 0.60], True)
        self.assertEqual(len(g["centers"]), 2)
        self.assertEqual(len(diag["date_rows"]), 2)

    def test_duplicate_amount_distinct_periods(self):
        g, _ = build(self.page(), [0.05, 0.10, 0.95, 0.60], True)
        cells = [
            c for c in g["cells"] if c["row"] == "Debt" and c["coefficient"] == "100"
        ]
        self.assertEqual(len(cells), 2)
        self.assertEqual(
            {c["group"] for c in cells}, {"December 31, 2024", "December 31, 2023"}
        )
        self.assertTrue(all(c["model"] == 1 for c in cells))

    def test_blank_does_not_shift(self):
        g, _ = build(self.page(), [0.05, 0.10, 0.95, 0.60], True)
        rows = [c for c in g["cells"] if c["row"] == "Equity"]
        self.assertEqual(len(rows), 4)
        self.assertTrue(
            all(c["status"] == "intentional_blank" for c in rows if c["model"] == 1)
        )
        self.assertTrue(all(c["coefficient"] == "50" for c in rows if c["model"] == 2))

    def test_distinct_row_support(self):
        rows = [
            [
                dict(text="100", box=[0, 0, 0.6, 0.1]),
                dict(text="100", box=[0, 0, 0.6, 0.1]),
            ]
        ]
        anchors, _ = select_columns(
            rows, b3.parse_amount, lambda row: " ".join(w["text"] for w in row)
        )
        self.assertEqual(anchors, [])


if __name__ == "__main__":
    unittest.main()
