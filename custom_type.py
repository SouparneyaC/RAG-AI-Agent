import pydantic

APP_ID = "RAG_app"
INGEST_EVENT = "rag/ingest_pdf"
QUERY_EVENT = "rag/query_pdf_ai"
DEFAULT_TOP_K = 5
EMBED_DIM = 3072


class RAGChunkANDSrc(pydantic.BaseModel):
    chunks: list[str]
    source_id: str


class RAGUpsertResult(pydantic.BaseModel):
    ingested: int


class RAGSearchResult(pydantic.BaseModel):
    contexts: list[str]
    sources: list[str]


class RAGQueryResult(pydantic.BaseModel):
    answers: str
    sources: list[str]
    num_contexts: int
