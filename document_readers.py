"""Read pages or sections before splitting their text into smaller passages."""

from collections.abc import Iterator
from itertools import pairwise
from pathlib import Path

from llama_index.readers.file import PDFReader
from markdown_it import MarkdownIt

from custom_type import DocumentBlock, MarkdownMetadata, PDFMetadata


def read_pdf(path: Path) -> Iterator[DocumentBlock]:
    pages = PDFReader().load_data(file=path)
    # Count blank pages too, so the number matches the PDF viewer.
    for number, page in enumerate(pages, start=1):
        if page.text and page.text.strip():
            yield DocumentBlock(
                text=page.text,
                metadata=PDFMetadata(
                    page_number=number, page_label=page.metadata.get("page_label")
                ),
            )


def read_markdown(path: Path) -> Iterator[DocumentBlock]:
    text = path.read_text(encoding="utf-8-sig")
    lines = text.split("\n")
    tokens = MarkdownIt("commonmark").parse(text)
    # Map top-level headings to source lines. Fenced code and quotes stay intact.
    boundaries: dict[int, tuple[int, str]] = {}
    for i, token in enumerate(tokens):
        if token.type == "heading_open" and token.level == 0 and token.map:
            boundaries[token.map[0]] = (int(token.tag[1:]), tokens[i + 1].content)

    starts = sorted({0, *boundaries, len(lines)})
    hierarchy: list[tuple[int, str]] = []
    for start, end in pairwise(starts):
        if start in boundaries:
            level, title = boundaries[start]
            while hierarchy and hierarchy[-1][0] >= level:
                hierarchy.pop()
            hierarchy.append((level, title))
        section = "\n".join(lines[start:end])
        if section.strip():
            yield DocumentBlock(
                text=section,
                metadata=MarkdownMetadata(
                    headings=[name for _, name in hierarchy],
                    section_start_line=start + 1,
                ),
            )


def read_document(path: Path) -> Iterator[DocumentBlock]:
    match path.suffix.lower():
        case ".pdf":
            return read_pdf(path)
        case ".md" | ".markdown":
            return read_markdown(path)
        case _:
            raise ValueError(f"Unsupported document format: {path.suffix}")


if __name__ == "__main__":
    import argparse

    cli = argparse.ArgumentParser(
        description="Preview source locations without indexing."
    )
    cli.add_argument("file", type=Path)
    args = cli.parse_args()
    for block in read_document(args.file):
        print(f"{args.file.name} — {block.metadata.describe()}")
