# PARSE-003-B1 — native text vs OCR recognition

Run from the repository root on the same authorized local PDF. The frozen reference and image cache live under ignored local/. Preserve local/reference.json with its checksum. No candidate receives reference cells as OCR inputs; each receives a complete page image in its selected orientation.

```bash
b=benchmarks/parse003_b1
pdf="$HOME/Downloads/RESEARCH_PAPERS/AGARWAL-MandatoryPortfolioDisclosure-2015.pdf"
shasum -a 256 -c benchmarks/parse002/reference.sha256
shasum -a 256 -c "$b/reference.sha256"
shasum -a 256 -c "$b/protocol.sha256"
uv venv --python 3.11 "$b/.venv-rapid"
uv pip sync --python "$b/.venv-rapid/bin/python" "$b/rapid-requirements.lock.txt"
uv venv --python 3.11 "$b/.venv-paddle"
uv pip sync --python "$b/.venv-paddle/bin/python" "$b/paddle-requirements.lock.txt"
PYTHONPATH="$PWD" uv run --locked python "$b/render.py" "$pdf"
"$b/.venv-rapid/bin/python" "$b/run_matrix.py" main
uv run --locked python "$b/score.py"
uv run --locked python "$b/aggregate.py"
"$b/.venv-rapid/bin/python" "$b/run_matrix.py" repeat
uv run --locked python "$b/score.py"
uv run --locked python "$b/aggregate.py"
uv run --locked python "$b/analyze.py"
uv run --locked python -m unittest discover -s "$b" -v
uv run --locked python -m unittest -v
shasum -a 256 -c "$b/reference.sha256"
shasum -a 256 -c benchmarks/parse002/reference.sha256
```

System tools are Poppler (pdftoppm, pdfimages) and Tesseract 5.5.2 with eng/osd installed. Environment manifest records hashes. The separate environments are pinned. PaddleOCR checkpoint cache is local and populated from official model hosts on synthetic warm-up. Network access for package/model acquisition only. The Tesseract worker uses full images and PSM 3/6, with PSM 1 (OSD) as independent automatic orientation. RapidOCR uses ONNX CPU PP-OCRv6 small detection and recognition, word-box output; optional line classifier is distinct from page orientation. PaddleOCR configuration uses PP-OCRv5 mobile detection and English mobile recognition, with CPU threads four and optional page orientation. Neural detectors have a fixed requested 4096 longest-side cap across DPI conditions (Paddle additionally logs its internal 4000-pixel cap), before any neural experiment was inspected. This protects the 8 GiB host and may limit the apparent advantage of native/400 DPI images. Tesseract remains uncapped.

The predeclared protocol and frozen reference define the goals. Paddle was reduced before reviewing or scoring any Paddle predictions after two controls took 24.51 and 22.41 seconds. The reduced schedule retains all five controls and all three primary pages at 300 DPI clockwise, with all other resolution, orientation, auto and direct-raster conditions on page 32 only. See paddle-reduction.json for omitted combinations. The original reference supplies 48 rotated, 28 upright filled cells and four intentionally blank control cells, plus 19 inline/equation probes on pages 10/11/22. The supplementary visual annotations include coefficient and statistic boxes and 15 short complete row/column label regions. Two dimensions are normalized to visually upright coordinates; image rotation is reversed when scoring, and the original embedded 4200x6000 raster is offset to correspond to the 40pt bottom margin of the PDF rendering. The reference regions were frozen before the first OCR result. Direct raster extraction uses pdfimages because pypdf's JBIG2 decoder requires an unavailable external binary.

Numerical recall requires the exact signed decimal in its annotated region. Complete coefficient requires stars also; complete statistic requires parentheses. Precision counts numerical predictions within the localized fully annotated field regions including deliberately blank cells. This is conditional region precision; no whole-page false-positive rate is established. Large crossing boxes are excluded from localized association and still available in the private OCR output. Page-level multiset recall is a less conservative comparator without placement, counts duplicates at most once, and distinguishes parenthesized statistics from outside coefficients. Native baseline lacks reliable coordinates, so localization is unverified. Raw exact equality and normalized equality both reported; normalization permits Unicode canonicalization, equivalent minus/asterisk glyphs and whitespace, never removal of a negative sign or a digit. CER/WER on short complete label regions only; normalized CER ignores whitespace. Greek counts are unique expected glyphs by page, not positional claims. Math checks are normalized ordered sequences; formula structure unverified. No row/model association is inferred from OCR.

Per-image times are recorded after a synthetic local warm-up. Tesseract starts a new executable per call, so warm reuse denotes OS/filesystem state rather than persistent model. RSS is process high-water; Tesseract child RSS is measured by macOS time -l. ML process peaks are cumulative; supervisor records sampled process-tree RSS and kills above 5.5 GiB. Rendering time excludes later image rotation/write except direct extraction; render+inference is a measured sum, not full indexing latency. Repeats are selected on measured recognition metrics for profiling, not used as independent accuracy validation. Failed attempts and model exceptions are kept in local logs and status.

Public-safe outputs: aggregate.csv, summary.csv (per page), baseline.csv, performance.csv, labels.csv, environment.json, failure_counts.csv, math_summary.csv, math_regressions.csv, profile_choices.json, profile.csv and run_status.csv. Private ignored outputs: reference, OCR words with coordinates/confidence, calibration-free errors, synthetic startup logs, rendered images, model cache and temporary PDF-free text exports. No production parser, splitter, model, reference or database changes.
