# PARSE-001 and PARSE-001-V

The reconstructed local checks compare the legacy PDFReader, pypdf layout mode and automatic parser on the two original documents. The original probes are preserved in the ignored local/reference.json file and checked against reference.sha256. This file contains private transcriptions and is required for a full run; obtain the authorized local file from the benchmark maintainer. The original document SHA-256 values remain in run.py.

```bash
uv run --locked python benchmarks/parse001/run.py /path/to/ownership.pdf /path/to/misinformation.pdf
```

The independent validation reuses the original benchmark archive scripts and their unchanged references. Supply the exact two locally authorized ZIPs (PDF_benchmark.zip and Two_column_benchmark.zip) and the two PDFs. Paper 2 is the public [ACL Anthology research paper](https://aclanthology.org/2023.emnlp-main.237/). The validator verifies archive fingerprints, exports legacy, automatic and layout texts into temporary directories, verifies the real splitter entry point, runs both original scoring modes and runs the original tests.

```bash
uv run --locked python benchmarks/parse001/validate_original.py \
  --archives "$HOME/Downloads" \
  --ownership /path/to/ownership.pdf \
  --misinformation /path/to/misinformation.pdf
```

Original archive tests alone:

```bash
uv run --locked python benchmarks/parse001/validate_original.py --tests-only --archives "$HOME/Downloads"
```

The original archives and private reference/transcript data are not part of the public repository. Results are placed under ignored local/validation. The reconstructed and original evaluation criteria differ; their aggregate scores are separately summarized in the benchmark index.
