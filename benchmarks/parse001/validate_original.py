"""Reproduce the original PARSE-001-V benchmark using authorized local archives."""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

ARCHIVES = {
    "PDF_benchmark.zip": "a5a56d07022a018615a4ef1f8a4bb9f9f252ab8105b8bf283a3e6ce905c53c30",
    "Two_column_benchmark.zip": "40625d5120fb26aee52bc8a84ce198d69f31a92933f84abda6f2838a5d8a6e4e",
}


def extract_archive(path, directory):
    if hashlib.sha256(path.read_bytes()).hexdigest() != ARCHIVES[path.name]:
        raise ValueError(f"Unexpected archive fingerprint: {path.name}")
    with zipfile.ZipFile(path) as archive:
        archive.extractall(directory)


def export_pages(path, directory):
    from data_loader import load_and_chunk_document, splitter
    from document_readers import read_pdf
    from llama_index.readers.file import PDFReader
    from pdf_extraction import extract_pages
    from pypdf import PdfReader

    directory.mkdir()
    original = PDFReader().load_data(file=path)
    legacy = [page.text or "" for page in original]
    mapped = {block.metadata.page_number: block.text for block in read_pdf(path)}
    automatic = [mapped.get(i, "") for i in range(1, len(legacy) + 1)]
    pages = list(extract_pages(path))
    assert automatic == [page.text for page in pages]
    assert all(
        page.metadata.page_number == i
        and page.metadata.page_label == original[i - 1].metadata.get("page_label")
        for i, page in enumerate(pages, 1)
    )
    assert [
        (block.metadata.page_number, block.text)
        for block in load_and_chunk_document(str(path))
    ] == [
        (i, chunk)
        for i, text in enumerate(automatic, 1)
        if text.strip()
        for chunk in splitter.split_text(text)
    ]
    layout = [
        page.extract_text(extraction_mode="layout") or ""
        for page in PdfReader(path).pages
    ]
    for name, texts in (
        ("legacy", legacy),
        ("automatic", automatic),
        ("layout", layout),
    ):
        (directory / f"{name}.json").write_text(json.dumps(texts))


def run(root, *args, cwd=ROOT):
    subprocess.run([sys.executable, *map(str, args)], cwd=cwd, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, default=Path.home() / "Downloads")
    parser.add_argument("--ownership", type=Path)
    parser.add_argument("--misinformation", type=Path)
    parser.add_argument("--tests-only", action="store_true")
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "local" / "validation")
    args = parser.parse_args()
    if not args.tests_only and (not args.ownership or not args.misinformation):
        parser.error("specify both PDF paths, or --tests-only")
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        for name in ARCHIVES:
            extract_archive(args.archives / name, root)
        if not args.tests_only:
            export_pages(args.ownership, root / "1")
            export_pages(args.misinformation, root / "2")
            first = root / "PDF_benchmark" / "benchmark_pdf.py"
            second = root / "Two_column_benchmark" / "benchmark.py"
            run(root, first, args.ownership.resolve(), root / "1/legacy.json",
                root / "1/automatic.json", "--csv", args.output.resolve() / "one.csv")
            for mode in ("normal", "frozen"):
                options = ["--frozen"] if mode == "frozen" else []
                run(root, second, args.misinformation.resolve(), root / "2/legacy.json",
                    root / "2/automatic.json", root / "2/layout.json",
                    "--saved", *options, "--output", args.output.resolve() / mode)
        for name in ("PDF_benchmark", "Two_column_benchmark"):
            run(root, "-m", "unittest", "-v", "test_benchmark", cwd=root / name)


if __name__ == "__main__":
    main()
