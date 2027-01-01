# PARSE-003-B2 Structural Table Reconstruction

Research-only experiment. Run from the repository root using the local authorized PDFs and frozen annotations. The primary reference is the earlier PARSE-002 file. Diagnostic regions contain only external table boundaries and orientation. Candidate algorithms load the projected regions and frozen OCR token files, never expected cell values or assignments. Held-out references remain local and were frozen before reconstruction. All document images, results, source text, model weights, annotations, and experimental virtual environments are ignored.

## Reproduction

The following commands reuse the existing B1 OCR environment and pinned assets. The private local reference files, B1 cache, and B2 model directories must remain available. To repeat independently, archive the ignored results directories first. The held-out code hash records the exact version evaluated.

```bash
b=benchmarks/parse003_b2
shasum -a 256 -c benchmarks/parse002/reference.sha256
shasum -a 256 -c benchmarks/parse003_b1/reference.sha256
shasum -a 256 -c "$b/reference.sha256"
shasum -a 256 -c "$b/heldout_reference.sha256"
shasum -a 256 -c "$b/protocol.sha256"
shasum -a 256 -c "$b/heldout_code.sha256"
uv venv --python 3.11 "$b/.venv-structure"
uv pip sync --python "$b/.venv-structure/bin/python" "$b/structure-requirements.lock.txt"
uv venv --python 3.11 "$b/.venv-docling"
uv pip sync --python "$b/.venv-docling/bin/python" "$b/docling-requirements.lock.txt"
benchmarks/parse003_b1/.venv-rapid/bin/python "$b/prepare.py"
"$b/.venv-structure/bin/python" "$b/supervise.py" detection "$b/.venv-structure/bin/python" "$b/learned.py" detection
"$b/.venv-structure/bin/python" "$b/regions.py"
"$b/.venv-structure/bin/python" "$b/supervise.py" structure "$b/.venv-structure/bin/python" "$b/learned.py" structure
"$b/.venv-structure/bin/python" "$b/camelot_adapter.py"
"$b/.venv-structure/bin/python" "$b/supervise.py" docling "$b/.venv-docling/bin/python" "$b/docling_adapter.py"
"$b/.venv-structure/bin/python" "$b/reconstruct.py" --document development
"$b/.venv-structure/bin/python" "$b/docling_convert.py"
uv run --locked python benchmarks/parse002/run.py "$HOME/Downloads/RESEARCH_PAPERS/AGARWAL-MandatoryPortfolioDisclosure-2015.pdf" --worker automatic --output "$b/local/baseline.json"
uv run --locked python "$b/evaluate.py"
"$b/.venv-structure/bin/python" "$b/reconstruct.py" --document heldout
uv run --locked python "$b/evaluate.py"
uv run --locked python "$b/serialize.py"
uv run --locked python "$b/context_audit.py"
for n in 0 1 2; do
  "$b/.venv-structure/bin/python" "$b/supervise.py" "structure-cold$n" "$b/.venv-structure/bin/python" "$b/learned.py" structure --only 32 --repeat "cold$n"
  "$b/.venv-structure/bin/python" "$b/supervise.py" "reconstruct-cold$n" "$b/.venv-structure/bin/python" "$b/reconstruct.py" --only 32 --repeat "cold$n"
done
"$b/.venv-structure/bin/python" "$b/supervise.py" structure-warm "$b/.venv-structure/bin/python" "$b/learned.py" structure --only 32 --repeat warm --warm 3
"$b/.venv-structure/bin/python" "$b/supervise.py" reconstruct-warm "$b/.venv-structure/bin/python" "$b/reconstruct.py" --only 32 --repeat warm --warm 3
"$b/.venv-structure/bin/python" "$b/audit.py"
uv run --locked python -m unittest discover -s "$b" -v
uv run --locked python -m unittest -v
```

Acquire the two official Microsoft checkpoints and verify the exact repository revisions and asset hashes with `"$b/.venv-structure/bin/python" "$b/fetch_models.py"`. This reads model_manifest.json and saves the four allowed checkpoint/configuration files under local/models/<model-name>. Docling assets can be acquired by running `"$b/.venv-docling/bin/docling-tools" models download layout tableformer --output-dir "$b/local/docling-models"` and comparing environment.json hashes. Inference uses local model directories and Docling offline flags. No network document processing.

## Design and caveats

- Geometry binds numbered model anchors to column bands and groups horizontal tokens into rows. Pairing uses adjacent parenthesized statistics. Pixel evidence is required for intentional blank classification. The cross-page linker joins only the last incomplete row to a compatible leading orphan statistic row on an adjacent continuation page.
- Table Transformer uses detected rows/columns at 0.5 score cutoff; the 800-pixel longest-side checkpoint has an explicit aspect-ratio-preserving resize workaround for Transformers 4.57.3. Header anchor matching and common semantic binding still apply. Learned spans and header boxes are retained in local JSON, but this binder does not infer general vertically spanning group labels.
- Camelot Network 1.0.9 consumes the fixed OCR boxes through PDFMiner-compatible textline objects (bottom-left coordinates). It is an internal parser adapter, not native PDF or OCR substitution. Most numbered anchors required geometry fallback; the comparative result is a hybrid, not independent full Camelot table extraction. Its newer ML flavor is not present in this pinned release.
- Docling 2.58.0 is a separate end-to-end arm, forced full page OCR using Tesseract CLI PSM3, accurate TableFormer with cell matching, CPU and local artifacts. Its returned table-cell boxes and text are converted through the common binder; raw table occurrence scores are separately measured. It receives the original PDF without oracle rotation.
- The primary scorer keeps Greek delta, mathematical increment and triangle glyphs distinct. A separately labeled post-observation sensitivity counts triangular glyph equivalence without changing strict checks or frozen answers. Latin A remains distinct. All incomplete or ambiguous slots remain visible; no confidence-based acceptance policy exists.
- Original scoring is executed unchanged on the native baseline and experimental serialization. Context retention checks are conditional on returned evidence, not a retrieval or calibrated precision experiment. Whole-page occurrence counts do not establish association. No embeddings, indexing, or Qdrant calls.
- Automatic routing uses Tesseract OSD and Table Transformer table detection; multiple predicted tables are unioned into a page envelope, which may introduce rows from other tables. Only sampled pages were processed; no whole-document table detector precision established.
- Primary fixed OCR cached/reproduced B1 configurations, shared across compatible adapters. Time records cached prior OCR measurements separately from structural and semantic costs. Resource supervisor bounds 5.5 GiB sampled process tree and 1800 seconds per worker. Model failure attempts preserved under local/.
