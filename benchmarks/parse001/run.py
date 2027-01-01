"""Offline PARSE-001 checks. The fixtures below are never used for routing."""

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path
from time import perf_counter

from llama_index.readers.file import PDFReader
from pypdf import PdfReader

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from pdf_extraction import extract_pages

# The original frozen probes are local data, separate from the public runner.
HERE = Path(__file__).resolve().parent
REFERENCE = HERE / "local/reference.json"


def load_reference():
    if not REFERENCE.is_file():
        raise FileNotFoundError(
            "PARSE-001 local reference is required; see benchmarks/parse001/README.md"
        )
    payload = REFERENCE.read_bytes()
    expected = (HERE / "reference.sha256").read_text().split()[0]
    if hashlib.sha256(payload).hexdigest() != expected:
        raise ValueError("PARSE-001 reference checksum mismatch")
    reference = json.loads(payload)
    reference["ROWS"] = [
        {label: {int(column): value for column, value in model.items()}
         for label, model in paper.items()}
        for paper in reference["ROWS"]
    ]
    return tuple(reference[name] for name in ("INLINE", "EQUATIONS", "PROSE", "ROWS"))


INLINE, EQUATIONS, PROSE, ROWS = load_reference()


def compact(s):
    return "".join(
        unicodedata.normalize("NFKC", re.sub(r"-\s*\n\s*(?=[a-z])", "", s)).split()
    ).lower()


def misses(pages, probes):
    return [s for i, s in probes if compact(s) not in compact(pages[i - 1])]


def table_misses(pages, paper):
    lines = pages[7 if paper == 0 else 6].splitlines()
    pattern = r"\bm[123]\b" if paper == 0 else r"\([1-6]\)"
    width = 3 if paper == 0 else 6
    header = next(
        (i for i, l in enumerate(lines) if len(re.findall(pattern, l)) == width),
        len(lines),
    )
    failed = []
    for label, cells in ROWS[paper].items():
        row = next(
            (
                l
                for l in lines[header + 1 :]
                if l.lstrip("# ").startswith(label + " ") and re.search(r"\d\.\d", l)
            ),
            "",
        )
        values = list(re.finditer(r"-?\d+\.\d+", row))
        actual = {}
        if len(values) == width:
            actual = dict(enumerate([m.group() for m in values], 1))
        elif row and re.search(r" {3,}", row.strip()):
            anchors = [m.end() for m in re.finditer(pattern, lines[header])]
            for m in values:
                col = min(range(width), key=lambda j: abs(m.end() - anchors[j]))
                if abs(m.end() - anchors[col]) <= 6:
                    actual[col + 1] = m.group()
        failed.extend(f"{label}/{c}" for c, v in cells.items() if actual.get(c) != v)
    return failed


def check(pages, paper):
    return {
        "inline": misses(pages, INLINE) if not paper else [],
        "equations": misses(pages, EQUATIONS[paper]),
        "table": table_misses(pages, paper),
        "prose": misses(pages, PROSE[paper]),
    }


HASHES = (
    "86b0809f01d00d2defca108f6a3a3508399fd4cb95b7c5640b736fa3512bf790",
    "2ae15d32d22d9bc4b6f3beae790ff4d7e6aff545fede2111954c1724692e9a71",
)


def benchmark(path: Path, paper: int):
    if hashlib.sha256(path.read_bytes()).hexdigest() != HASHES[paper]:
        raise ValueError(f"Unexpected fixture for paper {paper + 1}")
    start = perf_counter()
    baseline = PDFReader().load_data(file=path)
    end = perf_counter()
    original = [p.text for p in baseline]
    start_layout = perf_counter()
    layouts = [p.extract_text(extraction_mode="layout") for p in PdfReader(path).pages]
    end_layout = perf_counter()
    pages = list(extract_pages(path))
    end_auto = perf_counter()
    assert len(pages) == len(original) == len(layouts)
    for i, (p, doc) in enumerate(zip(pages, baseline, strict=True), 1):
        assert (
            p.metadata.page_number == i
            and p.metadata.page_label == doc.metadata.get("page_label")
        )
        print(
            json.dumps(
                {
                    "paper": paper + 1,
                    **p.metadata.model_dump(),
                    "counts": {c.parser: c.alphanumeric for c in p.candidates},
                }
            )
        )
    for mode, texts, duration in [
        ("PDFReader", original, end - start),
        ("layout", layouts, end_layout - start_layout),
        ("automatic", [p.text for p in pages], end_auto - end_layout),
    ]:
        missing = check(texts, paper)
        totals = {
            "inline": len(INLINE) if paper == 0 else 0,
            "equations": len(EQUATIONS[paper]),
            "table": sum(map(len, ROWS[paper].values())),
            "prose": len(PROSE[paper]),
        }
        print(
            json.dumps(
                {
                    "paper": paper + 1,
                    "mode": mode,
                    "pages": len(texts),
                    "seconds": round(duration, 3),
                    "chars": sum(map(len, texts)),
                    "alphanumeric": sum(sum(map(str.isalnum, t)) for t in texts),
                    "scores": {
                        k: f"{n - len(missing[k])}/{n}" if n else None
                        for k, n in totals.items()
                    },
                    "misses": missing,
                },
                ensure_ascii=False,
            )
        )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("ownership", type=Path)
    cli.add_argument("misinformation", type=Path)
    args = cli.parse_args()
    benchmark(args.ownership, 0)
    benchmark(args.misinformation, 1)


if __name__ == "__main__":
    main()
