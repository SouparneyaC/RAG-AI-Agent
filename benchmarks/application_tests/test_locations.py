import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from pydantic import ValidationError
from qdrant_client import QdrantClient

from custom_type import DocumentBlock
from data_loader import load_and_chunk_document
from main import rag_ingest_pdf
from benchmarks.application_tests.test_rag import run_step
from vector_db import QdrantStorage


class LocationTests(unittest.TestCase):
    def test_never_guess_page_keys_or_types(self):
        for metadata in (
            {"kind": "pdf", "page": 2},
            {"kind": "pdf", "page_number": "2"},
            {"kind": "pdf", "page_number": 0},
            {"kind": "pdf", "page_number": 2, "headings": ["Wrong format"]},
        ):
            with self.subTest(metadata=metadata), self.assertRaises(ValidationError):
                DocumentBlock.model_validate({"text": "risk", "metadata": metadata})

    def test_multiple_passages_keep_the_same_heading(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "example.MD"
            path.write_text(
                "Preface\n\nRisk\n====\n" + "Long text. " * 800, encoding="utf-8"
            )
            blocks = load_and_chunk_document(str(path))
        self.assertEqual(blocks[0].metadata.headings, [])
        self.assertGreater(len(blocks), 2)
        for block in blocks[1:]:
            self.assertEqual(block.metadata.headings, ["Risk"])
            self.assertEqual(block.metadata.section_start_line, 3)

    def test_legacy_vector_has_no_invented_page(self):
        db = QdrantClient(":memory:")
        self.addCleanup(db.close)
        with patch("vector_db.QdrantClient", return_value=db):
            storage = QdrantStorage(dim=2)
            storage.upsert([1], [[1.0, 0.0]], [{"source": "old.pdf", "text": "old"}])
            hit = storage.search([1.0, 0.0]).hits[0]
        self.assertIsNone(hit.metadata)
        self.assertEqual(hit.label(), "old.pdf")


class MarkdownWorkflowTests(unittest.IsolatedAsyncioTestCase):
    @patch("main.embed_texts", return_value=[[1.0, 0.0], [0.0, 1.0], [-1.0, 0.0]])
    async def test_nested_sections_through_qdrant(self, embed):
        db = QdrantClient(":memory:")
        self.addCleanup(db.close)
        with (
            tempfile.TemporaryDirectory() as root,
            patch("vector_db.QdrantClient", return_value=db),
        ):
            path = Path(root) / "notes.md"
            path.write_text(
                "# Risk\nOverview\n## Limits\nMax 30\n```py\n# comment\n```\n# Summary\nEnd\n",
                encoding="utf-8",
            )
            ctx = Mock(
                event=Mock(data={"document_path": str(path), "source_id": path.name}),
                step=Mock(run=run_step),
            )
            storage = QdrantStorage(dim=2)
            self.assertEqual(await rag_ingest_pdf._handler(ctx), {"ingested": 3})
            best = storage.search([0.0, 1.0], top_k=1).hits[0]
            self.assertIn("# comment", best.text)
            self.assertEqual(
                best.label(), "notes.md — Risk > Limits (section starts at line 3)"
            )
            last = storage.search([-1.0, 0.0], top_k=1).hits[0]
            self.assertEqual(last.metadata.headings, ["Summary"])


class MarkdownUITests(unittest.TestCase):
    @patch("requests.get")
    @patch("inngest.Inngest.send_sync", side_effect=[["upload"], ["query"]])
    def test_markdown_upload_and_ranked_locations(self, send, get):
        from contextlib import chdir

        from streamlit.testing.v1 import AppTest

        app = AppTest.from_file(str(Path(__file__).resolve().parents[2] / "front_end.py"))
        location = "notes.md — Limits (section starts at line 1)"
        get.return_value.json.side_effect = [
            {"data": [{"status": "Completed", "output": {"ingested": 1}}]},
            {
                "data": [
                    {
                        "status": "Completed",
                        "output": {
                            "answers": "30 [1]",
                            "sources": ["notes.md"],
                            "locations": [location],
                            "num_contexts": 1,
                        },
                    }
                ]
            },
        ]
        with tempfile.TemporaryDirectory() as root, chdir(root):
            app.run()
            app.file_uploader[0].upload(
                "notes.md", b"# Limits\n30", "text/markdown"
            ).run()
            app.button[0].click().run()
            event = send.call_args_list[0].args[0]
            self.assertEqual(
                Path(event.data["document_path"]).read_text(), "# Limits\n30"
            )
            app.text_input[0].set_value("What is the limit?")
            app.button[1].click().run()
            self.assertFalse(app.exception)
            self.assertIn(f"[1] {location}", [item.value for item in app.text])
