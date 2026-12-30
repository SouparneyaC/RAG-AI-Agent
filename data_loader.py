from dotenv import load_dotenv
from llama_index.core.node_parser import SentenceSplitter
from llama_index.readers.file import PDFReader
from openai import OpenAI

from custom_type import EMBED_DIM

load_dotenv()

EMBED_MODEL = "text-embedding-3-large"

splitter = SentenceSplitter(chunk_size=1000, chunk_overlap=200)


def load_and_chunk_pdf(path: str):
    docs = PDFReader().load_data(file=path)
    texts = [d.text for d in docs if d.text and d.text.strip()]
    chunks = []
    for t in texts:
        chunks.extend(splitter.split_text(t))
    return chunks


def embed_texts(texts: list[str]) -> list[list[float]]:
    response = OpenAI().embeddings.create(
        model=EMBED_MODEL,
        dimensions=EMBED_DIM,
        input=texts,
    )
    return [item.embedding for item in response.data]
