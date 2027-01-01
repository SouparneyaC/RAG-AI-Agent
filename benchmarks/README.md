# Parsing research and regression tests

This folder contains the offline research and application tests for the RAG AI Agent. The experiments isolate PDF extraction, OCR recognition, structural table reconstruction, serialization and chunking. Benchmark model and parser configurations are experimental; the application uses the existing native automatic reader.

## Contents

| Suite | Purpose | Results |
|---|---|---|
| [Application tests](application_tests/) | Ingestion, retrieval, UI, physical page locations, Markdown sections and parser selection | 16 unit tests |
| [PARSE-001 / PARSE-001-V](parse001/README.md) | Automatic native parser and independent original benchmark validation | [Scores](parse001/results.csv) |
| [PARSE-002](parse002/README.md) | Unseen financial research PDF | [Summary](parse002/summary.csv), [Performance](parse002/performance.csv) |
| PARSE-003-R | Structural document parsing research | [Investigation](../docs/research/PARSE-003-R-investigation.md), [Sources](../docs/research/PARSE-003-R-sources.md) |
| [PARSE-003-B1](parse003_b1/README.md) | Native text versus local OCR | [Aggregated results](parse003_b1/aggregate.csv), [Performance](parse003_b1/performance.csv) |
| [PARSE-003-B2](parse003_b2/README.md) | Table reconstruction, orientation, held-out validation and serialization | [Aggregated results](parse003_b2/aggregated.csv), [Serialization](parse003_b2/serialization.csv), [Performance](parse003_b2/performance_summary.csv) |

## Run the tests

From the repository root, install the pinned project dependencies and run the offline suites.

```bash
uv sync --locked
uv run --locked python benchmarks/run_tests.py
```

This executes 49 repository-owned unit tests across the application, PARSE-002, B1 and B2. The publication verification also ran 25 original archive tests (74 total). See [test run counts](test_results.csv). The original independent benchmark archive tests can also be run with their local archives.

```bash
uv run --locked python benchmarks/run_tests.py --original-archives "$HOME/Downloads"
```

Original archive scripts, PDFs, frozen private reference transcriptions, detailed extraction outputs and model weights remain local. The public scripts check hashes and require those authorized files to reproduce document-level scores. The original archive packages are external inputs; their contents are not redistributed. Experimental dependencies are locked separately in each benchmark folder. No OpenAI API calls or Qdrant service are required for the offline tests.

## Key measured results

- **PARSE-001-V:** automatic selection recovered 12/12 inline mathematics and 3/3 original equation probes on paper 1, maintaining 9/9 table associations. On paper 2, the automatic reader retained 20/20 prose continuity and 6/12 table associations while layout extraction lost almost all text.
- **PARSE-002:** native automatic extraction recovered 52/52 upright signed values but only 8/52 complete associations. It recovered 0/48 rotated values, and continuation anchors fell from 6/7 raw to 4/7 after chunking.
- **PARSE-003-B1:** clockwise-corrected Tesseract PSM3 at 300 DPI and RapidOCR at 150 DPI each recovered 48/48 coefficients and statistics, and 45/45 applicable significance markers. PaddleOCR recovered 27/48 coefficients and 48/48 statistics at 300 DPI, with 21 coefficient sign losses.
- **PARSE-003-B2:** RapidOCR plus geometry matched all 100 sampled signed coefficients and statistics to row/model slots. Strict complete association remained 12/52 upright, 18/48 rotated and 4/16 blanks. The separately reported glyph-equivalence diagnostic reached 52/52, 46/48 and 16/16. The held-out paper had 12/12 numeric occurrences but 0/12 complete associations. Automatic orientation was correct on 15/15 development pages; table detection covered 14/15. Strict acceptance failed, and automatic financial assignment safety remains unverified.

The experiments were local CPU runs on an Apple M3 with 8 GiB RAM. Each suite documents its scoring denominators, reproducibility conditions and limitations. Aggregate CSVs contain scores and operational metrics; private excerpts and annotations are excluded. The detailed local engineering log remains local because it contains private transcriptions and investigative excerpts; this index summarizes its public-safe findings.
