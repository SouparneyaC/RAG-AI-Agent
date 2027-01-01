# PARSE-003-B4 — Financial Columns and Context Compression

Local experimental benchmark. Production code and earlier reference files remain unchanged. The B3 annual 2024 report is development data. The untouched financial report is the official [Berkshire Hathaway 2023 annual report](https://www.berkshirehathaway.com/2023ar/2023ar.pdf), selected by visually inspecting page layouts. This is an independent document, with a similar company/year reporting template. Four annotated physical pages, 55 filled cells, six actual blanks, and one repeated-title balance-sheet continuation. The PDF, visual references, token files, source excerpts and retrieval answer set are ignored under local/.

## Results

- [Development reconstruction](development_summary.csv) and [anchor trace](anchor_trace.csv)
- [Held-out reconstruction](heldout_summary.csv) and [continuation](heldout_continuation.csv)
- [Compression at equal token caps](compression.csv) and [all original check outcomes](compression_checks.csv)
- [Initial compression attempt](initial_compression.csv) and [academic protection](academic_protection.csv)

The independent frozen B3 scorer evaluates both arms. B4 injects only generic date-aware right-edge anchor selection into the unchanged B3 downstream financial grid binder. Complete date-only rows cannot vote for amount columns; repeated aligned values on separate non-date rows must support columns. The physical source page, raw recognized amount, normalized financial amount, row, date group, header path and existing ambiguity/blank status remain in each cell. A period only in surrounding prose may be present in the retrieval context without being bound as a row date. The experiment does not introduce general year-header parsing or new table-continuation logic.

Compression uses identical Agarwal B3 D Rapid reconstructed cells. The initial compact alternative retained the whole OCR transcript alongside grouped structured cells and missed the 50% target. The final compact variant keeps the full transcript for sparse tables, but selects observed nonnumeric source lines and orphan-statistic continuation evidence for dense grids. Table and header context is included once per bounded passage, with explicit page attribution and normalized header aliases. No selected reference value is used to prioritize passages or source lines. At equal token caps, whole chunks are taken in physical-page order until the first chunk would exceed the cap; unused remainder is reported. Omitted evidence counts against recall. Original checker and typography-normalized scores remain separate.

## Reproduction

The B3 isolated environment is reused as-is; no additional experimental or production packages were installed. From repository root, verify the prior B3 hashes and B4 frozen protocol/held-out code and annotation checksums.

```bash
b=benchmarks/parse003_b4
shasum -a 256 -c benchmarks/parse003_b3/heldout_code.sha256
shasum -a 256 -c benchmarks/parse003_b3/heldout_reference.sha256
shasum -a 256 -c benchmarks/parse003_b3/input_manifest.sha256
shasum -a 256 -c "$b/protocol.sha256"
shasum -a 256 -c "$b/heldout_reference.sha256"
shasum -a 256 -c "$b/heldout_code.sha256"
benchmarks/parse003_b3/.venv/bin/python "$b/run_columns.py" --stage development
uv run --locked python "$b/score_columns.py" --stage development
benchmarks/parse003_b3/.venv/bin/python "$b/academic_check.py"
uv run --locked python "$b/compress.py"
# Only for an independent rerun, archive the prior local/inputs directory
# before performing the held-out OCR preparation; existing inputs are reused otherwise.
benchmarks/parse003_b1/.venv-rapid/bin/python "$b/prepare_heldout.py"
benchmarks/parse003_b3/.venv/bin/python "$b/run_columns.py" --stage heldout
uv run --locked python "$b/score_columns.py" --stage heldout
uv run --locked python "$b/continuation_check.py"
uv run --locked python "$b/audit.py"
uv run --locked python benchmarks/run_tests.py --original-archives "$HOME/Downloads"
uv run --locked python -m unittest discover -s benchmarks/parse003_b3 -v
benchmarks/parse003_b3/.venv/bin/python -m unittest discover -s "$b" -v
```

The held-out OCR adapter refuses to overwrite an existing held-out OCR file. For reconstruction with already generated fixed inputs, skip the first held-out preparation command. The actual untouched benchmark was run once after candidate freeze. The audit script is reporting-only and was added afterward. No production change, external processing, paid calls, embeddings, database writes, commit or push.
