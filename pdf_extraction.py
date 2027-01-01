"""Local PDF extraction with physical-page diagnostics, independent of indexing."""

import logging
import re
from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

from llama_index.readers.file import PDFReader
from pypdf import PageObject, PdfReader

from custom_type import PDFMetadata

log = logging.getLogger(__name__)
# Conservative replacement gates, not calibrated probabilities of correctness.
MIN_RETENTION = 0.80
MATH_GLYPH = re.compile(r"[\U0001d400-\U0001d7ff]")
BAD_GLYPH = re.compile(r"[\ufffd\x00-\x08\x0b\x0e-\x1f]|\(cid:\d+\)")


class PDFReadError(ValueError):
    """A document could not be opened or its physical pages enumerated."""


@dataclass(frozen=True)
class Candidate:
    parser: str
    text: str
    alphanumeric: int
    math_fragments: int
    warnings: tuple[str, ...]
    rejection: str | None = None


@dataclass(frozen=True)
class PageResult:
    metadata: PDFMetadata
    text: str
    candidates: tuple[Candidate, ...]


def sparse_columns(text: str) -> bool:
    """Flag numbered headers followed by fewer, tightly spaced decimal cells."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        columns = re.findall(r"\(\d+\)", line)
        if len(columns) >= 3:
            for row in lines[i + 1 : i + 6]:
                cells = re.findall(r"\d+\.\d+", row)
                if 1 < len(cells) < len(columns) and "   " not in row.strip():
                    return True
    return False


def assess(parser: str, text: str) -> Candidate:
    count = sum(map(str.isalnum, text))
    bad = len(BAD_GLYPH.findall(text))
    fragments = sum(
        1
        for line in text.splitlines()
        if len(line.strip()) <= 16 and MATH_GLYPH.search(line)
    )
    rejection = None
    if not count:
        rejection = "no alphanumeric text"
    elif count <= 4 and text.strip().isdecimal():
        rejection = "isolated number"
    elif bad >= 3 and bad >= count / 10:
        rejection = "excessive undecoded glyphs"

    warnings = []
    if count < 20:
        warnings.append("near-empty")
    if bad:
        warnings.append("undecoded glyphs")
    if fragments:
        warnings.append("short math lines")
    if sparse_columns(text):
        warnings.append("possible missing table columns")
    return Candidate(parser, text, count, fragments, tuple(warnings), rejection)


def select(candidates: tuple[Candidate, ...]) -> tuple[Candidate | None, str]:
    """Prefer the first usable reader unless another has a measurable advantage."""
    usable = [c for c in candidates if not c.rejection]
    if not usable:
        return None, "no usable extraction"
    best_count = max(c.alphanumeric for c in usable)
    retained = [c for c in usable if c.alphanumeric >= MIN_RETENTION * best_count]
    best = retained[0]
    reason = "preferred reader"
    if len(retained) < len(usable):
        reason = "alternative lost over 20% of alphanumerics"
    elif len(usable) < len(candidates):
        reason = "alternative rejected"
    for other in retained[1:]:
        # Don't trade away content merely to remove short lines.
        if other.alphanumeric < best.alphanumeric:
            continue
        if (
            "undecoded glyphs" in best.warnings
            and "undecoded glyphs" not in other.warnings
        ):
            best, reason = other, "fewer undecoded glyphs"
        elif (
            other.math_fragments < best.math_fragments
            and not set(other.warnings).difference(best.warnings)
            # Reflow may move characters, but must not drop or replace symbols.
            and Counter("".join(other.text.split()))
            == Counter("".join(best.text.split()))
        ):
            best, reason = other, "fewer isolated math lines"
    return best, reason


def layout(page: PageObject) -> str:
    return page.extract_text(extraction_mode="layout")


def plain(page: PageObject) -> str:
    return page.extract_text()


def extract_pages(
    path: Path,
    alternatives: tuple[tuple[str, Callable[[PageObject], str]], ...] = (
        ("layout", layout),
    ),
) -> Iterator[PageResult]:
    """Yield one result per physical page, including pages excluded from indexing."""
    try:
        pdf = PdfReader(path)
        count = len(pdf.pages)
        if not count:
            raise PDFReadError("PDF contains no pages")
    except PDFReadError:
        raise
    except Exception as exc:
        raise PDFReadError(f"Cannot read {path.name} ({type(exc).__name__})") from exc

    try:
        labels = pdf.page_labels
    except Exception as exc:  # noqa: BLE001 - malformed labels must not discard text
        log.warning("PDF labels unavailable (%s)", type(exc).__name__)
        labels = []
    # PDFReader returns the whole document or raises. If one page breaks the
    # batch, recover the same plain extraction separately on each physical page.
    try:
        native = PDFReader().load_data(file=path)
        if len(native) != count:
            raise ValueError("PDFReader page count mismatch")
    except Exception as exc:  # noqa: BLE001 - retry wrapper can raise backend-specific errors
        log.warning("PDFReader batch failed (%s), retrying by page", type(exc).__name__)
        native = None

    for index in range(count):
        candidates = []
        readers = alternatives
        if native is not None:
            candidates.append(assess("PDFReader", native[index].text or ""))
        else:
            readers = (("plain", plain), *alternatives)
        for name, reader in readers:
            try:
                text = reader(pdf.pages[index])
            except Exception as exc:  # noqa: BLE001 - isolate third-party page parsers
                candidates.append(Candidate(name, "", 0, 0, (), type(exc).__name__))
            else:
                candidates.append(assess(name, text or ""))

        selected, reason = select(tuple(candidates))
        warnings = list(selected.warnings) if selected else []
        if native is None:
            warnings.append("PDFReader batch unavailable")
        for candidate in candidates:
            if candidate.rejection:
                warnings.append(f"{candidate.parser}: {candidate.rejection}")
        metadata = PDFMetadata(
            page_number=index + 1,
            page_label=labels[index] if index < len(labels) else None,
            parser=selected.parser if selected else None,
            selection_reason=reason,
            warnings=warnings,
        )
        if warnings or not selected:
            log.warning(
                "%s page %d (%s): %s", path.name, index + 1, reason, ", ".join(warnings)
            )
        yield PageResult(metadata, selected.text if selected else "", tuple(candidates))
