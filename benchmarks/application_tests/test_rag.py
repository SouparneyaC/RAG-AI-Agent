import inspect
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import inngest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
from qdrant_client import QdrantClient
from streamlit.testing.v1 import AppTest

from custom_type import RAGSearchResult
from main import rag_ingest_pdf, rag_query_pdf_ai
from vector_db import QdrantStorage


async def run_step(step_id, handler, *, output_type):
    result = await handler()
    return output_type.model_validate_json(result.model_dump_json())


class QueryTests(unittest.IsolatedAsyncioTestCase):
    @patch.dict("os.environ", OPENAI_API_KEY="test")
    @patch("main.embed_texts", return_value=[[1.0, 0.0]])
    @patch("main.QdrantStorage")
    async def test_context_block(self, storage, embed):
        storage.return_value.search.return_value = RAGSearchResult.model_validate(
            {
                "hits": [
                    {
                        "text": "first",
                        "source": "sample",
                        "metadata": {"kind": "pdf", "page_number": 7},
                    },
                    {
                        "text": "second",
                        "source": "sample",
                        "metadata": {"kind": "pdf", "page_number": 9},
                    },
                ]
            }
        )
        infer = AsyncMock(return_value={"choices": [{"message": {"content": "reply"}}]})
        ctx = Mock(
            spec=inngest.Context,
            event=Mock(data={"question": "What?", "top_k": "2"}),
            step=Mock(run=run_step, ai=Mock(infer=infer)),
        )
        pending = rag_query_pdf_ai._handler(ctx)
        assert inspect.isawaitable(pending)
        result = await pending
        embed.assert_called_once_with(["What?"])
        storage.return_value.search.assert_called_once_with([1.0, 0.0], 2)
        assert infer.await_args is not None
        prompt = infer.await_args.kwargs["body"]["messages"][-1]["content"]
        self.assertEqual(
            prompt,
            "Context:\n[1] sample — page 7\nfirst\n\n[2] sample — page 9\nsecond\n\nQuestion: What?",
        )
        self.assertEqual(
            result,
            {
                "answers": "reply",
                "sources": ["sample"],
                "num_contexts": 2,
                "locations": ["sample — page 7", "sample — page 9"],
            },
        )


class IngestionTests(unittest.IsolatedAsyncioTestCase):
    async def ingest(self, writer):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.pdf"
            writer.write(str(path))
            ctx = Mock(
                spec=inngest.Context,
                event=Mock(data={"pdf_path": str(path), "source_id": "sample"}),
                step=Mock(run=run_step),
            )
            pending = rag_ingest_pdf._handler(ctx)
            assert inspect.isawaitable(pending)
            return await pending

    @patch("main.embed_texts")
    async def test_blank_pdf(self, embed):
        writer = PdfWriter()
        writer.add_blank_page(width=200, height=200)
        self.assertEqual(await self.ingest(writer), {"ingested": 0})
        embed.assert_not_called()

    @patch("main.embed_texts", return_value=[[1.0, 0.0], [0.0, 1.0]])
    async def test_ingest_and_search(self, embed):
        writer = PdfWriter()
        writer.add_blank_page(width=200, height=200)
        for word in ("first", "second"):
            page = writer.add_blank_page(width=200, height=200)
            font = DictionaryObject(
                {
                    NameObject("/Type"): NameObject("/Font"),
                    NameObject("/Subtype"): NameObject("/Type1"),
                    NameObject("/BaseFont"): NameObject("/Helvetica"),
                }
            )
            resources = page["/Resources"]
            assert isinstance(resources, DictionaryObject)
            resources[NameObject("/Font")] = DictionaryObject({NameObject("/F1"): font})
            stream = DecodedStreamObject()
            stream.set_data(f"BT /F1 12 Tf 20 100 Td ({word}) Tj ET".encode())
            page[NameObject("/Contents")] = stream

        client = QdrantClient(":memory:")
        self.addCleanup(client.close)
        with patch("vector_db.QdrantClient", return_value=client):
            storage = QdrantStorage(dim=2)
            self.assertEqual(await self.ingest(writer), {"ingested": 2})
        embed.assert_called_once_with(["first", "second"])
        hits = storage.search([1.0, 0.0]).hits
        self.assertEqual([hit.text for hit in hits], ["first", "second"])
        self.assertEqual(
            [hit.label() for hit in hits], ["sample — page 2", "sample — page 3"]
        )
        best = storage.search([0.0, 1.0], top_k=1).hits
        self.assertEqual([hit.text for hit in best], ["second"])


class FrontendTests(unittest.TestCase):
    @patch("requests.get")
    @patch("inngest.Inngest.send_sync", side_effect=[["upload"], ["query"]])
    def test_upload_then_ask(self, send, get):
        app = AppTest.from_file(str(Path(__file__).resolve().parents[2] / "front_end.py"))
        get.return_value.json.side_effect = [
            {"data": [{"status": "Completed", "output": {"ingested": 1}}]},
            {
                "data": [
                    {
                        "status": "Completed",
                        "output": {
                            "answers": "Sample answer",
                            "sources": ["lecture.pdf"],
                            "num_contexts": 1,
                        },
                    }
                ]
            },
        ]
        with tempfile.TemporaryDirectory() as directory, chdir(directory):
            app.run()
            app.file_uploader[0].upload(
                "lecture.pdf", b"%PDF-test", "application/pdf"
            ).run()
            send.assert_not_called()
            app.button[0].click().run()
            self.assertFalse(app.error)
            self.assertIn("Indexed 1", app.success[0].value)
            upload = send.call_args_list[0].args[0]
            self.assertEqual(upload.name, "rag/ingest_pdf")
            self.assertEqual(Path(upload.data["pdf_path"]).read_bytes(), b"%PDF-test")
            self.assertEqual(upload.data["source_id"], "lecture.pdf")
            app.text_input[0].set_value("What is casting?")
            app.number_input[0].set_value(3)
            app.button[1].click().run()
            self.assertFalse(app.exception)
            self.assertFalse(app.error)
            self.assertEqual(send.call_count, 2)
            query = send.call_args_list[1].args[0]
            self.assertEqual(query.name, "rag/query_pdf_ai")
            self.assertEqual(query.data, {"question": "What is casting?", "top_k": 3})
            self.assertIn("Sample answer", [item.value for item in app.markdown])
            self.assertIn("- lecture.pdf", [item.value for item in app.markdown])
