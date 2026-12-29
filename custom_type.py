import pydantic

class RAGChunkANDSrc(pydantic.BaseModel):
    chunks: list[str]
    source_id: str = None

class RAGSearchResult(pydantic.BaseModel):
    ingested: int

class RAQQueryResult(pydantic.BaseModel):
    contexts: list[str]
    sources: list[str]

class RAQQueryResult(pydantic.BaseModel):
    answers: str
    sources: list[str]
    num_contexts: int            