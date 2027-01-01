# PARSE-003-B3 — Hierarchical Table Reconstruction, Semantic Binding and Context Preservation

Offline research only. Production readers, metadata, dependencies and SentenceSplitter are unchanged. B2 code and references are verified before and after. The previously held-out NBER paper is now development data. The new independent validation covers an academic regression table and two distinct tables in the Berkshire Hathaway 2024 annual report.

## Results

- [Incremental development results](development_summary.csv), [initial development failure evidence](initial_development_summary.csv)
- [Untouched document results](heldout_summary.csv), [individual case flags](heldout_cases.csv)
- [Context preservation](development_serialization.csv), [original checker outcomes](original_checks.csv)
- [Occurrence recovery](occurrence.csv), [cross-page split rows](split_rows.csv), [performance](performance_summary.csv)
- [Targeted upstream research](SOURCE_RESEARCH.md)

Raw strict scores, Unicode NFC-standard scores, context-dependent domain scores, and the old B2 typography-equivalence diagnostic are separate. No score grants automatic acceptance. The strict Agarwal gates remain unmet. The new academic regression table passes the financial association target with RapidOCR, but the annual report fails the overall target because the date-grouped table has false numeric-column anchors. Both OCR arms preserve all 39 sampled annual amounts as page-level occurrences. No tuning was made after observing the untouched results.

## Reproduction

Run from repository root. The private local reference file, B2 cached artifacts and original documents are required. The B3 reference contains visual annotations, document locations and hashes. It is excluded from version control. The public sources are the [NBER paper](https://www.nber.org/papers/w25454) and [Berkshire annual report](https://www.berkshirehathaway.com/2024ar/2024ar.pdf). The report is stored in ignored local/annual.pdf. Use the exact pinned document versions and verify the local manifest before running.

```bash
b=benchmarks/parse003_b3
shasum -a 256 -c benchmarks/parse002/reference.sha256
shasum -a 256 -c benchmarks/parse003_b1/reference.sha256
shasum -a 256 -c benchmarks/parse003_b2/reference.sha256
shasum -a 256 -c benchmarks/parse003_b2/heldout_reference.sha256
shasum -a 256 -c benchmarks/parse003_b2/heldout_code.sha256
shasum -a 256 -c benchmarks/parse003_b2/input_manifest.sha256
shasum -a 256 -c "$b/heldout_reference.sha256"
shasum -a 256 -c "$b/protocol.sha256"
shasum -a 256 -c "$b/heldout_code.sha256"
uv venv --python 3.11 "$b/.venv"
uv pip sync --python "$b/.venv/bin/python" "$b/requirements.lock.txt"
mkdir -p "$b/local/upstream"
curl -fsSL https://raw.githubusercontent.com/microsoft/table-transformer/16d124f616109746b7785f03085100f1f6247575/src/postprocess.py -o "$b/local/upstream/tatr.txt"
shasum -a 256 -c "$b/upstream.sha256"
"$b/.venv/bin/python" "$b/prepare.py"
"$b/.venv/bin/python" "$b/run.py" --stage development
uv run --locked python "$b/evaluate.py" --stage development
uv run --locked python "$b/serialize.py" --stage development
uv run --locked python "$b/original_audit.py"
shasum -a 256 -c "$b/heldout_code.sha256"
benchmarks/parse003_b1/.venv-rapid/bin/python "$b/prepare.py" --heldout
benchmarks/parse003_b2/.venv-structure/bin/python "$b/supervise.py" heldout-structure benchmarks/parse003_b2/.venv-structure/bin/python "$b/new_learned.py"
"$b/.venv/bin/python" "$b/run.py" --stage heldout
uv run --locked python "$b/evaluate.py" --stage heldout
uv run --locked python "$b/serialize.py" --stage heldout
uv run --locked python "$b/audit.py"
uv run --locked python benchmarks/run_tests.py
uv run --locked python -m unittest discover -s "$b" -v
```

The initial development outputs were archived locally before adding the guard against learned spans crossing visible ruling boundaries. Their aggregate scores remain available. The final held-out implementation hashes exclude later reporting-only audit/supervisor scripts. During the measured learned run the existing B2 supervisor recorded its B3-specific log; those outputs were relocated to B3 and the B2 status file restored byte-for-byte. The standalone B3 supervisor above keeps logs in B3 for reproduction.

## Method and boundaries

A reruns the unchanged B2 geometry with fixed B2 OCR. B adds bounded hierarchical groups and generic non-numbered financial column inference, with observed statistic types from table notes. C retains B and adds the explicit normalization policy in normalization.py. D also requires independent continuation evidence and uses the context bundle for serialization. E uses the pinned upstream TATR postprocessor for learned grid spans with a conflict guard, on the same B2 numeric grid; non-numbered financial tables use the same geometry fallback because learned semantic binding of that grid is not implemented. The learned arm therefore tests spanning postprocessing and integration, not a fully independent neural financial table parser.

New document OCR uses B1 Tesseract 300 DPI PSM3 and RapidOCR 150 DPI with existing models and unchanged parameters. The outer visual table scopes are frozen before candidate execution. The manifest contains those bounds and token paths/hashes only, and the reconstruction programs do not import reference cases. The evaluation uses the existing B2 scorer unchanged and adds hierarchy-aware checks. The separate diagnostic numeric-occurrence matching cannot award structural credit.

Parent inheritance requires a distinct label band plus independently ruled blocks or an aligned learned span, rejects conflicting claims and crossing rules, and preserves supporting token IDs/bounds. Projected date headings require bounded indentation and subtotal evidence; the held-out date table exposed an unhandled false anchor failure. Hierarchical Markdown, row passages and the context bundle preserve original raw labels and expose normalized aliases. The bundle adds the OCR transcript and continuation context, restoring old checker coverage at a measured token cost. No paid APIs, external document processing, embeddings, Qdrant writes, production integration, or commits/pushes.
