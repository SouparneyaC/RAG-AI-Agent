# PARSE-002 held-out financial paper benchmark

Run from the repository root using the project environment. The local reference was manually transcribed from rendered images before extracting candidate text. Its checksum is recorded in reference.sha256. The reference and detailed output are ignored by Git because they contain excerpts of the licensed local paper. Keep these files locally with the benchmark scripts.

```bash
paper="$HOME/Downloads/RESEARCH_PAPERS/AGARWAL-MandatoryPortfolioDisclosure-2015.pdf"
shasum -a 256 -c benchmarks/parse002/reference.sha256
uv run --locked python benchmarks/parse002/run.py "$paper"
uv run --locked python -m unittest discover -s benchmarks/parse002 -v
uv run --locked python -m unittest -v
shasum -a 256 -c benchmarks/parse002/reference.sha256
```

The runner verifies the PDF hash and reference hash, executes each mode in three new Python processes, checks stable outputs and validates automatic chunks against the actual ingestion entry point. It writes detail.csv, summary.csv, pages.csv and performance.csv. Temporary full-text exports are deleted when the run ends. No embeddings or database calls are made.

The reference contains 203 cases. Scores are conservative exact evidence checks for the selected samples. Normalization uses Unicode NFKC, dash and apostrophe variants, whitespace, simple dehyphenation and removal of linear subscript markup. It deliberately retains signs, stars and numerical precision. A missing normalized expression may be a real transcription problem or a notation mismatch. Table rows require a table heading, panel where applicable, subgroup where applicable, row, numbered model header, column headings and coefficient plus statistic. Complete dense rows can use their explicit header order. Sparse rows and blank cells require measurable alignment. The continuation probe requires matching table anchors on adjacent physical pages with each anchor in the same passage as its respective table identifier. It does not certify cross-page reconstruction of all cells. Footnote scores measure the sampled text's presence on the correct page, not attachment to the body marker. Heading scores measure text, not hierarchy.

Timings cover extraction and page assessment only, after Python imports. On macOS peak RSS is the process high-water mark in bytes sampled at extraction completion, converted to MiB. It includes dependencies and interpreter initialization. It does not isolate the parser's incremental allocations or measure indexing throughput. The median is over three fresh processes. Filesystem caches and host load are uncontrolled.

Details include the expected record, status, strict matcher diagnostic, a short observed snippet where available and a failure classification. A closest text snippet is only an investigative aid. It is never used to award a pass. Read the engineering log for the grouped manual investigation and the limitations of strict header geometry checks.
