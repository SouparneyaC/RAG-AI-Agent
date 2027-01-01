import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pypdf import PdfWriter
from pypdf.constants import PageLabelStyle

from custom_type import PDFMetadata
from document_readers import read_pdf
from pdf_extraction import PDFReadError, assess, extract_pages, select


class SelectionTests(unittest.TestCase):
    def test_math_repair_and_conservative_tie(self):
        fragmented = assess("native", "we compute with data\n𝜅")
        joined = assess("layout", "we compute 𝜅 with data")
        self.assertIs(select((fragmented, joined))[0], joined)
        self.assertIs(select((joined, fragmented))[0], joined)
        lost = assess("layout", "we compute X with data")
        self.assertIs(select((fragmented, lost))[0], fragmented)
        self.assertIs(select((joined, assess("other", joined.text)))[0], joined)

    def test_equal_length_substitution_does_not_qualify_as_reflow(self):
        first = assess("native", "rate = -5\n𝜅")
        other = assess("layout", "rate 𝜅 = +5")
        self.assertIs(select((first, other))[0], first)

    def test_severe_loss_in_either_direction(self):
        full = assess("full", "research results " * 40)
        short = assess("short", "partial results")
        for pair in [(full, short), (short, full)]:
            chosen, reason = select(pair)
            self.assertIs(chosen, full)
            self.assertIn("20%", reason)

    def test_suspicious_and_unusable(self):
        self.assertIn("near-empty", assess("plain", "Title").warnings)
        self.assertIn(
            "possible missing table columns",
            assess("plain", "(1) (2) (3)\nX 0.10 0.20").warnings,
        )
        corrupt = assess("native", "\ufffd" * 8 + "word")
        self.assertIsNone(select((corrupt, assess("layout", "123")))[0])
        clean = assess("layout", "word")
        self.assertIs(select((corrupt, clean))[0], clean)
        self.assertIsNone(PDFMetadata(page_number=1).parser)


class PageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "test.pdf"
        writer = PdfWriter()
        for _ in range(3):
            writer.add_blank_page(width=100, height=100)
        writer.set_page_label(0, 2, style=PageLabelStyle.LOWERCASE_ROMAN)
        writer.write(str(self.path))

    def test_select_per_page_and_keep_labels_after_failure(self):
        def alternative(page):
            if page.page_number == 1:
                raise ValueError("unreadable page")
            return "Recovered content for this page"

        with self.assertLogs("pdf_extraction", level="WARNING"):
            pages = list(extract_pages(self.path, (("custom", alternative),)))
        self.assertEqual([p.metadata.parser for p in pages], ["custom", None, "custom"])
        self.assertEqual([p.metadata.page_number for p in pages], [1, 2, 3])
        self.assertEqual([p.metadata.page_label for p in pages], ["i", "ii", "iii"])
        self.assertEqual(pages[1].text, "")
        self.assertIn("custom: ValueError", pages[1].metadata.warnings)
        self.assertEqual(list(read_pdf(self.path)), [])

    @patch("pdf_extraction.PDFReader.load_data", side_effect=RuntimeError)
    @patch("pdf_extraction.plain", return_value="Readable recovered content")
    def test_batch_failure_can_recover_by_page(self, plain, batch):
        with self.assertLogs("pdf_extraction", level="WARNING"):
            pages = list(extract_pages(self.path))
        self.assertEqual([p.metadata.parser for p in pages], ["plain"] * 3)
        self.assertEqual(plain.call_count, 3)

    def test_missing_malformed_and_encrypted(self):
        self.path.unlink()
        with self.assertRaises(PDFReadError):
            list(read_pdf(self.path))
        self.path.write_bytes(b"not a PDF")
        with self.assertRaises(PDFReadError):
            list(read_pdf(self.path))
        writer = PdfWriter()
        writer.add_blank_page(width=100, height=100)
        writer.encrypt("password")
        writer.write(str(self.path))
        with self.assertRaises(PDFReadError):
            list(read_pdf(self.path))
