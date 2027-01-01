from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, PositiveInt

APP_ID = "RAG_app"
INGEST_EVENT = "rag/ingest_pdf"
QUERY_EVENT = "rag/query_pdf_ai"
DEFAULT_TOP_K = 5
EMBED_DIM = 3072
UPLOAD_TYPES = ("pdf", "md", "markdown")


class PDFMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    kind: Literal["pdf"] = "pdf"
    page_number: PositiveInt
    page_label: str | None = None
    parser: str | None = None
    selection_reason: str | None = None
    warnings: list[str] = Field(default_factory=list)

    def describe(self) -> str:
        location = f"page {self.page_number}"
        if self.page_label and self.page_label != str(self.page_number):
            location += f" (label {self.page_label})"
        return location


class MarkdownMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    kind: Literal["markdown"] = "markdown"
    headings: list[str]
    section_start_line: PositiveInt

    def describe(self) -> str:
        title = " > ".join(self.headings) or "Opening text"
        return f"{title} (section starts at line {self.section_start_line})"


# The kind field selects exactly one schema when reading JSON from Inngest or Qdrant.
Location = Annotated[PDFMetadata | MarkdownMetadata, Field(discriminator="kind")]


class DocumentBlock(BaseModel):
    text: str
    metadata: Location


class RAGChunkANDSrc(BaseModel):
    chunks: list[DocumentBlock]
    source_id: str


class RAGUpsertResult(BaseModel):
    ingested: int


class SearchHit(BaseModel):
    text: str
    source: str
    metadata: Location | None = None  # Earlier Qdrant entries have no location.

    def label(self) -> str:
        # Older API uploads sometimes used an absolute path as the source.
        name = (
            Path(self.source).name if Path(self.source).is_absolute() else self.source
        )
        if self.metadata is None:
            return name
        return f"{name} — {self.metadata.describe()}"


class RAGSearchResult(BaseModel):
    hits: list[SearchHit]


class RAGQueryResult(BaseModel):
    answers: str
    sources: list[str]
    num_contexts: int
    locations: list[str] = Field(default_factory=list)
