from pathlib import Path

from dotenv import load_dotenv
from llama_index.core.node_parser import SentenceSplitter
from openai import OpenAI

from custom_type import EMBED_DIM, DocumentBlock
from document_readers import read_document

load_dotenv()

EMBED_MODEL = "text-embedding-3-large"

splitter = SentenceSplitter(chunk_size=1000, chunk_overlap=200)


def load_and_chunk_document(path: str) -> list[DocumentBlock]:
    return [
        DocumentBlock(text=part, metadata=block.metadata)
        for block in read_document(Path(path))
        for part in splitter.split_text(block.text)
    ]


def embed_texts(texts: list[str]) -> list[list[float]]:
    response = OpenAI().embeddings.create(
        model=EMBED_MODEL,
        dimensions=EMBED_DIM,
        input=texts,
    )
    return [item.embedding for item in response.data]
