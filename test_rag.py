import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
from qdrant_client import QdrantClient

from main import rag_ingest_pdf
from vector_db import QdrantStorage


async def run_step(step_id, handler, *, output_type):
    return output_type.model_validate_json(handler().model_dump_json())


class IngestionTests(unittest.IsolatedAsyncioTestCase):
    async def ingest(self, writer):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.pdf"
            writer.write(str(path))
            ctx = SimpleNamespace(
                event=SimpleNamespace(data={"pdf_path": str(path), "source_id": "sample"}),
                step=SimpleNamespace(run=run_step),
            )
            return await rag_ingest_pdf._handler(ctx)

    @patch("main.embed_texts")
    async def test_blank_pdf(self, embed):
        writer = PdfWriter()
        writer.add_blank_page(width=200, height=200)
        self.assertEqual(await self.ingest(writer), {"ingested": 0})
        embed.assert_not_called()

    @patch("main.embed_texts", return_value=[[1.0, 0.0], [0.0, 1.0]])
    async def test_ingest_and_search(self, embed):
        writer = PdfWriter()
        for word in ("first", "second"):
            page = writer.add_blank_page(width=200, height=200)
            font = DictionaryObject({
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            })
            page["/Resources"][NameObject("/Font")] = DictionaryObject({NameObject("/F1"): font})
            stream = DecodedStreamObject()
            stream.set_data(f"BT /F1 12 Tf 20 100 Td ({word}) Tj ET".encode())
            page[NameObject("/Contents")] = stream

        client = QdrantClient(":memory:")
        self.addCleanup(client.close)
        with patch("vector_db.QdrantClient", return_value=client):
            storage = QdrantStorage(dim=2)
            self.assertEqual(await self.ingest(writer), {"ingested": 2})
        embed.assert_called_once_with(["first", "second"])
        self.assertEqual(storage.search([1.0, 0.0]), {
            "contexts": ["first", "second"], "sources": ["sample"]
        })
        self.assertEqual(storage.search([0.0, 1.0], top_k=1)["contexts"], ["second"])
