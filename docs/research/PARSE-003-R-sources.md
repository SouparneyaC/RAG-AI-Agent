# PARSE-003-R — Source register

Observed on 2026-12-31 via GitHub REST API. HEAD is a source snapshot, releases are separately recorded and may differ. Stars indicate visibility only. All listed source paths were downloaded at the specified SHA; relevant definitions, configuration and test sections were inspected. PR and issue descriptions were reviewed; reported behavior is attributed to the reporter and was not reproduced here.

## opendatalab/MinerU

- Repository: https://github.com/opendatalab/MinerU
- Stars: 90,461. Archived: False.
- Inspected commit: [60228aa09f6cddd46949b95759aeeb2cb1ea2473](https://github.com/opendatalab/MinerU/commit/60228aa09f6cddd46949b95759aeeb2cb1ea2473) (2026-12-30T12:36:05Z).
- GitHub license metadata: NOASSERTION; inspect actual license file and weights separately.
- Recent releases (GitHub publication dates):
  - [mineru-4.5.8-released](https://github.com/opendatalab/MinerU/releases/tag/mineru-4.5.8-released) — 2026-12-30T12:35:21Z, prerelease=False.
  - [mineru-4.5.7-released](https://github.com/opendatalab/MinerU/releases/tag/mineru-4.5.7-released) — 2026-12-29T17:16:40Z, prerelease=False.
  - [mineru-4.5.6-released](https://github.com/opendatalab/MinerU/releases/tag/mineru-4.5.6-released) — 2026-12-26T20:15:16Z, prerelease=False.
  - [mineru-4.5.5-released](https://github.com/opendatalab/MinerU/releases/tag/mineru-4.5.5-released) — 2026-12-26T15:22:46Z, prerelease=False.
  - [mineru-4.5.4-released](https://github.com/opendatalab/MinerU/releases/tag/mineru-4.5.4-released) — 2026-12-26T05:31:17Z, prerelease=False.
- Merged PR inspected: [Enhance PDF OCR and table recovery with overlap handling](https://github.com/opendatalab/MinerU/pull/6005) — 2026-12-30T12:21:36Z.
- Issue report inspected: [[Bug] standard/advanced 档（VLM 管线）表格识别丢失表头前的合并信息行（如银行流水账号/户名行），basic 档小模型管线可正常识别](https://github.com/opendatalab/MinerU/issues/5554) — open.

Inspected files:

- [LICENSE.md](https://github.com/opendatalab/MinerU/blob/60228aa09f6cddd46949b95759aeeb2cb1ea2473/LICENSE.md)
- [mineru/cli/commands/parse.py](https://github.com/opendatalab/MinerU/blob/60228aa09f6cddd46949b95759aeeb2cb1ea2473/mineru/cli/commands/parse.py)
- [mineru/backend/analysis/pdf/flash_layout.py](https://github.com/opendatalab/MinerU/blob/60228aa09f6cddd46949b95759aeeb2cb1ea2473/mineru/backend/analysis/pdf/flash_layout.py)
- [mineru/backend/analysis/pdf/native_table.py](https://github.com/opendatalab/MinerU/blob/60228aa09f6cddd46949b95759aeeb2cb1ea2473/mineru/backend/analysis/pdf/native_table.py)
- [mineru/backend/analysis/pdf/window.py](https://github.com/opendatalab/MinerU/blob/60228aa09f6cddd46949b95759aeeb2cb1ea2473/mineru/backend/analysis/pdf/window.py)
- [mineru/doclib/core/middle_json.py](https://github.com/opendatalab/MinerU/blob/60228aa09f6cddd46949b95759aeeb2cb1ea2473/mineru/doclib/core/middle_json.py)
- [pyproject.toml](https://github.com/opendatalab/MinerU/blob/60228aa09f6cddd46949b95759aeeb2cb1ea2473/pyproject.toml)
- [tests/unittest/test_flash_layout_routing.py](https://github.com/opendatalab/MinerU/blob/60228aa09f6cddd46949b95759aeeb2cb1ea2473/tests/unittest/test_flash_layout_routing.py)
- [tests/unittest/test_native_pdf_table_rotated_headers.py](https://github.com/opendatalab/MinerU/blob/60228aa09f6cddd46949b95759aeeb2cb1ea2473/tests/unittest/test_native_pdf_table_rotated_headers.py)
- [tests/unittest/test_pdf_table_orientation.py](https://github.com/opendatalab/MinerU/blob/60228aa09f6cddd46949b95759aeeb2cb1ea2473/tests/unittest/test_pdf_table_orientation.py)
- [tests/unittest/test_pdf_unicode_map_errors.py](https://github.com/opendatalab/MinerU/blob/60228aa09f6cddd46949b95759aeeb2cb1ea2473/tests/unittest/test_pdf_unicode_map_errors.py)

## pymupdf/PyMuPDF

- Repository: https://github.com/pymupdf/PyMuPDF
- Stars: 11,419. Archived: False.
- Inspected commit: [c9c4a55481a56a60948d60139fc0aeeb478a9b2b](https://github.com/pymupdf/PyMuPDF/commit/c9c4a55481a56a60948d60139fc0aeeb478a9b2b) (2026-12-31T10:25:44Z).
- GitHub license metadata: AGPL-3.0; inspect actual license file and weights separately.
- Recent releases (GitHub publication dates):
  - [2.3](https://github.com/pymupdf/PyMuPDF/releases/tag/2.3) — 2026-12-18T09:32:47Z, prerelease=False.
  - [2.2](https://github.com/pymupdf/PyMuPDF/releases/tag/2.2) — 2026-11-25T23:55:37Z, prerelease=False.
  - [2.1](https://github.com/pymupdf/PyMuPDF/releases/tag/2.1) — 2026-11-02T17:37:18Z, prerelease=False.
  - [2.0](https://github.com/pymupdf/PyMuPDF/releases/tag/2.0) — 2026-10-19T10:03:48Z, prerelease=False.
  - [1.28.2](https://github.com/pymupdf/PyMuPDF/releases/tag/1.28.2) — 2026-08-06T22:16:34Z, prerelease=False.
- Merged PR inspected: [tests/test_threads.py:test_threaded_performance(): save results in py…](https://github.com/pymupdf/PyMuPDF/pull/5409) — 2026-12-31T10:25:45Z.
- Issue report inspected: [find_tables() default (use_layout=True) misses ruled tables that use_layout=False finds](https://github.com/pymupdf/PyMuPDF/issues/5225) — open.

Inspected files:

- [COPYING](https://github.com/pymupdf/PyMuPDF/blob/c9c4a55481a56a60948d60139fc0aeeb478a9b2b/COPYING)
- [docs/installation.rst](https://github.com/pymupdf/PyMuPDF/blob/c9c4a55481a56a60948d60139fc0aeeb478a9b2b/docs/installation.rst)
- [pyproject.toml](https://github.com/pymupdf/PyMuPDF/blob/c9c4a55481a56a60948d60139fc0aeeb478a9b2b/pyproject.toml)
- [src/__init__.py](https://github.com/pymupdf/PyMuPDF/blob/c9c4a55481a56a60948d60139fc0aeeb478a9b2b/src/__init__.py)
- [src/table.py](https://github.com/pymupdf/PyMuPDF/blob/c9c4a55481a56a60948d60139fc0aeeb478a9b2b/src/table.py)
- [src/utils.py](https://github.com/pymupdf/PyMuPDF/blob/c9c4a55481a56a60948d60139fc0aeeb478a9b2b/src/utils.py)
- [tests/test_remove-rotation.py](https://github.com/pymupdf/PyMuPDF/blob/c9c4a55481a56a60948d60139fc0aeeb478a9b2b/tests/test_remove-rotation.py)
- [tests/test_tables.py](https://github.com/pymupdf/PyMuPDF/blob/c9c4a55481a56a60948d60139fc0aeeb478a9b2b/tests/test_tables.py)

## camelot-dev/camelot

- Repository: https://github.com/camelot-dev/camelot
- Stars: 3,867. Archived: False.
- Inspected commit: [5e5fe3dcc3c9603ec93cb0d6378db06b5d429c31](https://github.com/camelot-dev/camelot/commit/5e5fe3dcc3c9603ec93cb0d6378db06b5d429c31) (2026-12-30T10:59:51Z).
- GitHub license metadata: MIT; inspect actual license file and weights separately.
- Recent releases (GitHub publication dates):
  - [v2.3.0](https://github.com/camelot-dev/camelot/releases/tag/v2.3.0) — 2026-12-19T13:37:47Z, prerelease=False.
  - [v2.2.0](https://github.com/camelot-dev/camelot/releases/tag/v2.2.0) — 2026-11-21T19:25:02Z, prerelease=False.
  - [v2.1.0](https://github.com/camelot-dev/camelot/releases/tag/v2.1.0) — 2026-11-21T13:16:41Z, prerelease=False.
  - [v2.0.0](https://github.com/camelot-dev/camelot/releases/tag/v2.0.0) — 2026-06-04T16:30:24Z, prerelease=False.
  - [v2.0.0rc1](https://github.com/camelot-dev/camelot/releases/tag/v2.0.0rc1) — 2026-05-25T13:15:53Z, prerelease=True.
- Merged PR inspected: [[MRG] Handle lattice areas and lines past the page](https://github.com/camelot-dev/camelot/pull/970) — 2026-12-30T10:59:51Z.
- Issue report inspected: [Network ignores column_tol when inferring columns](https://github.com/camelot-dev/camelot/issues/981) — open.

Inspected files:

- [LICENSE](https://github.com/camelot-dev/camelot/blob/5e5fe3dcc3c9603ec93cb0d6378db06b5d429c31/LICENSE)
- [camelot/core.py](https://github.com/camelot-dev/camelot/blob/5e5fe3dcc3c9603ec93cb0d6378db06b5d429c31/camelot/core.py)
- [camelot/handlers.py](https://github.com/camelot-dev/camelot/blob/5e5fe3dcc3c9603ec93cb0d6378db06b5d429c31/camelot/handlers.py)
- [camelot/io.py](https://github.com/camelot-dev/camelot/blob/5e5fe3dcc3c9603ec93cb0d6378db06b5d429c31/camelot/io.py)
- [camelot/parsers/base.py](https://github.com/camelot-dev/camelot/blob/5e5fe3dcc3c9603ec93cb0d6378db06b5d429c31/camelot/parsers/base.py)
- [camelot/parsers/lattice.py](https://github.com/camelot-dev/camelot/blob/5e5fe3dcc3c9603ec93cb0d6378db06b5d429c31/camelot/parsers/lattice.py)
- [camelot/parsers/ml.py](https://github.com/camelot-dev/camelot/blob/5e5fe3dcc3c9603ec93cb0d6378db06b5d429c31/camelot/parsers/ml.py)
- [camelot/parsers/network.py](https://github.com/camelot-dev/camelot/blob/5e5fe3dcc3c9603ec93cb0d6378db06b5d429c31/camelot/parsers/network.py)
- [camelot/parsers/stream.py](https://github.com/camelot-dev/camelot/blob/5e5fe3dcc3c9603ec93cb0d6378db06b5d429c31/camelot/parsers/stream.py)
- [pyproject.toml](https://github.com/camelot-dev/camelot/blob/5e5fe3dcc3c9603ec93cb0d6378db06b5d429c31/pyproject.toml)
- [tests/test_ml_backend.py](https://github.com/camelot-dev/camelot/blob/5e5fe3dcc3c9603ec93cb0d6378db06b5d429c31/tests/test_ml_backend.py)
- [tests/test_network.py](https://github.com/camelot-dev/camelot/blob/5e5fe3dcc3c9603ec93cb0d6378db06b5d429c31/tests/test_network.py)
- [tests/test_stream.py](https://github.com/camelot-dev/camelot/blob/5e5fe3dcc3c9603ec93cb0d6378db06b5d429c31/tests/test_stream.py)

## docling-project/docling

- Repository: https://github.com/docling-project/docling
- Stars: 72,665. Archived: False.
- Inspected commit: [543dd3db7955d24830fad382de9ccba7e4dfa36c](https://github.com/docling-project/docling/commit/543dd3db7955d24830fad382de9ccba7e4dfa36c) (2026-12-31T14:44:17Z).
- GitHub license metadata: MIT; inspect actual license file and weights separately.
- Recent releases (GitHub publication dates):
  - [v2.159.2](https://github.com/docling-project/docling/releases/tag/v2.159.2) — 2026-12-23T16:20:21Z, prerelease=False.
  - [v2.159.1](https://github.com/docling-project/docling/releases/tag/v2.159.1) — 2026-12-16T13:10:20Z, prerelease=False.
  - [v2.159.0](https://github.com/docling-project/docling/releases/tag/v2.159.0) — 2026-12-14T09:57:09Z, prerelease=False.
  - [v2.158.0](https://github.com/docling-project/docling/releases/tag/v2.158.0) — 2026-12-10T16:23:53Z, prerelease=False.
  - [v2.157.0](https://github.com/docling-project/docling/releases/tag/v2.157.0) — 2026-12-08T06:31:58Z, prerelease=False.
- Merged PR inspected: [fix(pdf): do not add a space after a line-final hyphen in Indic text](https://github.com/docling-project/docling/pull/6258) — 2026-12-31T14:34:02Z.
- Issue report inspected: [HTML tables put values under the wrong headings with rowspan="0" or a rowspan past the row group](https://github.com/docling-project/docling/issues/6467) — open.

Inspected files:

- [LICENSE](https://github.com/docling-project/docling/blob/543dd3db7955d24830fad382de9ccba7e4dfa36c/LICENSE)
- [docling/backend/docling_parse_backend.py](https://github.com/docling-project/docling/blob/543dd3db7955d24830fad382de9ccba7e4dfa36c/docling/backend/docling_parse_backend.py)
- [docling/chunking/__init__.py](https://github.com/docling-project/docling/blob/543dd3db7955d24830fad382de9ccba7e4dfa36c/docling/chunking/__init__.py)
- [docling/datamodel/pipeline_options.py](https://github.com/docling-project/docling/blob/543dd3db7955d24830fad382de9ccba7e4dfa36c/docling/datamodel/pipeline_options.py)
- [docling/document_converter.py](https://github.com/docling-project/docling/blob/543dd3db7955d24830fad382de9ccba7e4dfa36c/docling/document_converter.py)
- [docling/models/stages/code_formula/code_formula_model.py](https://github.com/docling-project/docling/blob/543dd3db7955d24830fad382de9ccba7e4dfa36c/docling/models/stages/code_formula/code_formula_model.py)
- [docling/models/stages/reading_order/readingorder_model.py](https://github.com/docling-project/docling/blob/543dd3db7955d24830fad382de9ccba7e4dfa36c/docling/models/stages/reading_order/readingorder_model.py)
- [docling/models/stages/table_structure/table_structure_model.py](https://github.com/docling-project/docling/blob/543dd3db7955d24830fad382de9ccba7e4dfa36c/docling/models/stages/table_structure/table_structure_model.py)
- [docling/pipeline/standard_pdf_pipeline.py](https://github.com/docling-project/docling/blob/543dd3db7955d24830fad382de9ccba7e4dfa36c/docling/pipeline/standard_pdf_pipeline.py)
- [pyproject.toml](https://github.com/docling-project/docling/blob/543dd3db7955d24830fad382de9ccba7e4dfa36c/pyproject.toml)
- [tests/test_readingorder_table_orientation.py](https://github.com/docling-project/docling/blob/543dd3db7955d24830fad382de9ccba7e4dfa36c/tests/test_readingorder_table_orientation.py)
- [tests/test_tableformer_column_alignment.py](https://github.com/docling-project/docling/blob/543dd3db7955d24830fad382de9ccba7e4dfa36c/tests/test_tableformer_column_alignment.py)

## datalab-to/marker

- Repository: https://github.com/datalab-to/marker
- Stars: 41,384. Archived: False.
- Inspected commit: [7695e4c5827a796ce0debc10663ad2df0f409e3f](https://github.com/datalab-to/marker/commit/7695e4c5827a796ce0debc10663ad2df0f409e3f) (2026-12-23T18:56:48Z).
- GitHub license metadata: Apache-2.0; inspect actual license file and weights separately.
- Recent releases (GitHub publication dates):
  - [v2.2.1](https://github.com/datalab-to/marker/releases/tag/v2.2.1) — 2026-12-07T18:08:32Z, prerelease=False.
  - [v2.2.0](https://github.com/datalab-to/marker/releases/tag/v2.2.0) — 2026-11-12T17:45:53Z, prerelease=False.
  - [v2.1.0](https://github.com/datalab-to/marker/releases/tag/v2.1.0) — 2026-10-29T18:11:34Z, prerelease=False.
  - [v2.0.0](https://github.com/datalab-to/marker/releases/tag/v2.0.0) — 2026-07-20T19:41:39Z, prerelease=False.
  - [v1.10.2](https://github.com/datalab-to/marker/releases/tag/v1.10.2) — 2026-01-31T00:12:04Z, prerelease=False.
- Merged PR inspected: [ci(pr-title): skip checks on closed pull requests](https://github.com/datalab-to/marker/pull/1200) — 2026-12-23T18:56:49Z.
- Issue report inspected: [[BUG: Breaking] fast mode: a page with no layout blocks leaves page.children None; SectionHeaderProcessor raises TypeError and the whole document fails](https://github.com/datalab-to/marker/issues/1150) — open.

Inspected files:

- [LICENSE](https://github.com/datalab-to/marker/blob/7695e4c5827a796ce0debc10663ad2df0f409e3f/LICENSE)
- [MODEL_LICENSE](https://github.com/datalab-to/marker/blob/7695e4c5827a796ce0debc10663ad2df0f409e3f/MODEL_LICENSE)
- [marker/builders/layout.py](https://github.com/datalab-to/marker/blob/7695e4c5827a796ce0debc10663ad2df0f409e3f/marker/builders/layout.py)
- [marker/builders/line.py](https://github.com/datalab-to/marker/blob/7695e4c5827a796ce0debc10663ad2df0f409e3f/marker/builders/line.py)
- [marker/builders/ocr.py](https://github.com/datalab-to/marker/blob/7695e4c5827a796ce0debc10663ad2df0f409e3f/marker/builders/ocr.py)
- [marker/converters/pdf.py](https://github.com/datalab-to/marker/blob/7695e4c5827a796ce0debc10663ad2df0f409e3f/marker/converters/pdf.py)
- [marker/models.py](https://github.com/datalab-to/marker/blob/7695e4c5827a796ce0debc10663ad2df0f409e3f/marker/models.py)
- [marker/processors/equation.py](https://github.com/datalab-to/marker/blob/7695e4c5827a796ce0debc10663ad2df0f409e3f/marker/processors/equation.py)
- [marker/processors/table.py](https://github.com/datalab-to/marker/blob/7695e4c5827a796ce0debc10663ad2df0f409e3f/marker/processors/table.py)
- [marker/providers/pdf.py](https://github.com/datalab-to/marker/blob/7695e4c5827a796ce0debc10663ad2df0f409e3f/marker/providers/pdf.py)
- [marker/renderers/chunk.py](https://github.com/datalab-to/marker/blob/7695e4c5827a796ce0debc10663ad2df0f409e3f/marker/renderers/chunk.py)
- [marker/renderers/json.py](https://github.com/datalab-to/marker/blob/7695e4c5827a796ce0debc10663ad2df0f409e3f/marker/renderers/json.py)
- [marker/schema/blocks/tablecell.py](https://github.com/datalab-to/marker/blob/7695e4c5827a796ce0debc10663ad2df0f409e3f/marker/schema/blocks/tablecell.py)
- [marker/settings.py](https://github.com/datalab-to/marker/blob/7695e4c5827a796ce0debc10663ad2df0f409e3f/marker/settings.py)
- [pyproject.toml](https://github.com/datalab-to/marker/blob/7695e4c5827a796ce0debc10663ad2df0f409e3f/pyproject.toml)
- [tests/builders/test_garbled_pdf.py](https://github.com/datalab-to/marker/blob/7695e4c5827a796ce0debc10663ad2df0f409e3f/tests/builders/test_garbled_pdf.py)
- [tests/processors/test_table_merge.py](https://github.com/datalab-to/marker/blob/7695e4c5827a796ce0debc10663ad2df0f409e3f/tests/processors/test_table_merge.py)

## jsvine/pdfplumber

- Repository: https://github.com/jsvine/pdfplumber
- Stars: 11,004. Archived: False.
- Inspected commit: [af4c1b149d736e876197c345a6b0378d17b3d189](https://github.com/jsvine/pdfplumber/commit/af4c1b149d736e876197c345a6b0378d17b3d189) (2026-11-21T02:32:01Z).
- GitHub license metadata: MIT; inspect actual license file and weights separately.
- Recent releases (GitHub publication dates):
  - [v0.11.11](https://github.com/jsvine/pdfplumber/releases/tag/v0.11.11) — 2026-11-21T02:41:53Z, prerelease=False.
  - [v0.11.10](https://github.com/jsvine/pdfplumber/releases/tag/v0.11.10) — 2026-06-15T03:34:21Z, prerelease=False.
  - [v0.11.9](https://github.com/jsvine/pdfplumber/releases/tag/v0.11.9) — 2026-01-05T08:14:11Z, prerelease=False.
  - [v0.11.8](https://github.com/jsvine/pdfplumber/releases/tag/v0.11.8) — 2025-11-08T20:29:27Z, prerelease=False.
  - [v0.11.7](https://github.com/jsvine/pdfplumber/releases/tag/v0.11.7) — 2025-06-12T11:32:30Z, prerelease=False.
- Merged PR inspected: [Updates README to amend information about PyMuPDF](https://github.com/jsvine/pdfplumber/pull/1398) — 2026-10-15T01:46:06Z.
- Issue report inspected: [how to ignore invisible characters?](https://github.com/jsvine/pdfplumber/issues/208) — open.

Inspected files:

- [LICENSE.txt](https://github.com/jsvine/pdfplumber/blob/af4c1b149d736e876197c345a6b0378d17b3d189/LICENSE.txt)
- [pdfplumber/page.py](https://github.com/jsvine/pdfplumber/blob/af4c1b149d736e876197c345a6b0378d17b3d189/pdfplumber/page.py)
- [pdfplumber/pdf.py](https://github.com/jsvine/pdfplumber/blob/af4c1b149d736e876197c345a6b0378d17b3d189/pdfplumber/pdf.py)
- [pdfplumber/table.py](https://github.com/jsvine/pdfplumber/blob/af4c1b149d736e876197c345a6b0378d17b3d189/pdfplumber/table.py)
- [pdfplumber/utils/text.py](https://github.com/jsvine/pdfplumber/blob/af4c1b149d736e876197c345a6b0378d17b3d189/pdfplumber/utils/text.py)
- [requirements.txt](https://github.com/jsvine/pdfplumber/blob/af4c1b149d736e876197c345a6b0378d17b3d189/requirements.txt)
- [setup.py](https://github.com/jsvine/pdfplumber/blob/af4c1b149d736e876197c345a6b0378d17b3d189/setup.py)
- [tests/test_table.py](https://github.com/jsvine/pdfplumber/blob/af4c1b149d736e876197c345a6b0378d17b3d189/tests/test_table.py)

## infiniflow/ragflow

- Repository: https://github.com/infiniflow/ragflow
- Stars: 97,461. Archived: False.
- Inspected commit: [ede0799eefc7231498012a309b0cfc75c3f14d9f](https://github.com/infiniflow/ragflow/commit/ede0799eefc7231498012a309b0cfc75c3f14d9f) (2026-12-31T14:23:24Z).
- GitHub license metadata: Apache-2.0; inspect actual license file and weights separately.
- Recent releases (GitHub publication dates):
  - [nightly](https://github.com/infiniflow/ragflow/releases/tag/nightly) — 2025-12-01T13:17:42Z, prerelease=True.
  - [v1.1.0](https://github.com/infiniflow/ragflow/releases/tag/v1.1.0) — 2026-12-07T11:54:31Z, prerelease=False.
  - [v1.0.0](https://github.com/infiniflow/ragflow/releases/tag/v1.0.0) — 2026-11-06T12:31:31Z, prerelease=False.
  - [v1.0.0-rc3](https://github.com/infiniflow/ragflow/releases/tag/v1.0.0-rc3) — 2026-10-30T11:53:15Z, prerelease=False.
  - [v0.27.3](https://github.com/infiniflow/ragflow/releases/tag/v0.27.3) — 2026-10-23T06:34:45Z, prerelease=False.
- Merged PR inspected: [fix(ingestion): keep a late worker from settling a re-parsed task](https://github.com/infiniflow/ragflow/pull/24603) — 2026-12-31T13:27:40Z.
- Issue report inspected: [[Bug]: Data Operations "Literal eval" rounds large integers in JSON strings](https://github.com/infiniflow/ragflow/issues/24657) — open.

Inspected files:

- [LICENSE](https://github.com/infiniflow/ragflow/blob/ede0799eefc7231498012a309b0cfc75c3f14d9f/LICENSE)
- [go.mod](https://github.com/infiniflow/ragflow/blob/ede0799eefc7231498012a309b0cfc75c3f14d9f/go.mod)
- [internal/deepdoc/parser/pdf/crosspage_merge_test.go](https://github.com/infiniflow/ragflow/blob/ede0799eefc7231498012a309b0cfc75c3f14d9f/internal/deepdoc/parser/pdf/crosspage_merge_test.go)
- [internal/deepdoc/parser/pdf/inference/native_analyzer/native_analyzer.go](https://github.com/infiniflow/ragflow/blob/ede0799eefc7231498012a309b0cfc75c3f14d9f/internal/deepdoc/parser/pdf/inference/native_analyzer/native_analyzer.go)
- [internal/deepdoc/parser/pdf/inference/native_analyzer/tsr_cells_test.go](https://github.com/infiniflow/ragflow/blob/ede0799eefc7231498012a309b0cfc75c3f14d9f/internal/deepdoc/parser/pdf/inference/native_analyzer/tsr_cells_test.go)
- [internal/deepdoc/parser/pdf/layout/page_continuations.go](https://github.com/infiniflow/ragflow/blob/ede0799eefc7231498012a309b0cfc75c3f14d9f/internal/deepdoc/parser/pdf/layout/page_continuations.go)
- [internal/deepdoc/parser/pdf/parser.go](https://github.com/infiniflow/ragflow/blob/ede0799eefc7231498012a309b0cfc75c3f14d9f/internal/deepdoc/parser/pdf/parser.go)
- [internal/deepdoc/parser/pdf/parser_ocr.go](https://github.com/infiniflow/ragflow/blob/ede0799eefc7231498012a309b0cfc75c3f14d9f/internal/deepdoc/parser/pdf/parser_ocr.go)
- [internal/deepdoc/parser/pdf/parser_ocr_rotate_test.go](https://github.com/infiniflow/ragflow/blob/ede0799eefc7231498012a309b0cfc75c3f14d9f/internal/deepdoc/parser/pdf/parser_ocr_rotate_test.go)
- [internal/parser/parser/parse_result.go](https://github.com/infiniflow/ragflow/blob/ede0799eefc7231498012a309b0cfc75c3f14d9f/internal/parser/parser/parse_result.go)
- [internal/parser/parser/pdf_parser_common.go](https://github.com/infiniflow/ragflow/blob/ede0799eefc7231498012a309b0cfc75c3f14d9f/internal/parser/parser/pdf_parser_common.go)
- [pyproject.toml](https://github.com/infiniflow/ragflow/blob/ede0799eefc7231498012a309b0cfc75c3f14d9f/pyproject.toml)

## Unstructured-IO/unstructured

- Repository: https://github.com/Unstructured-IO/unstructured
- Stars: 16,064. Archived: False.
- Inspected commit: [548f9edad794c083fc880cb46112e17c0f55770d](https://github.com/Unstructured-IO/unstructured/commit/548f9edad794c083fc880cb46112e17c0f55770d) (2026-12-31T18:44:28Z).
- GitHub license metadata: Apache-2.0; inspect actual license file and weights separately.
- Recent releases (GitHub publication dates):
  - [0.27.40](https://github.com/Unstructured-IO/unstructured/releases/tag/0.27.40) — 2026-12-20T19:57:13Z, prerelease=False.
  - [0.27.39](https://github.com/Unstructured-IO/unstructured/releases/tag/0.27.39) — 2026-12-02T00:32:49Z, prerelease=False.
  - [0.27.38](https://github.com/Unstructured-IO/unstructured/releases/tag/0.27.38) — 2026-11-24T21:10:09Z, prerelease=False.
  - [0.27.37](https://github.com/Unstructured-IO/unstructured/releases/tag/0.27.37) — 2026-11-06T21:29:04Z, prerelease=False.
  - [0.27.36](https://github.com/Unstructured-IO/unstructured/releases/tag/0.27.36) — 2026-10-30T00:57:50Z, prerelease=False.
- Merged PR inspected: [fix(docx): keep the labels of lists numbered with Chinese, Japanese or Korean numbers](https://github.com/Unstructured-IO/unstructured/pull/5138) — 2026-12-31T19:06:03Z.
- Issue report inspected: [bug/Nested Markdown lists lose their nesting unless they are indented by four spaces](https://github.com/Unstructured-IO/unstructured/issues/5154) — open.

Inspected files:

- [LICENSE.md](https://github.com/Unstructured-IO/unstructured/blob/548f9edad794c083fc880cb46112e17c0f55770d/LICENSE.md)
- [pyproject.toml](https://github.com/Unstructured-IO/unstructured/blob/548f9edad794c083fc880cb46112e17c0f55770d/pyproject.toml)
- [test_unstructured/chunking/test_table_isolation.py](https://github.com/Unstructured-IO/unstructured/blob/548f9edad794c083fc880cb46112e17c0f55770d/test_unstructured/chunking/test_table_isolation.py)
- [test_unstructured/partition/pdf_image/test_hocr_numeric_confidence.py](https://github.com/Unstructured-IO/unstructured/blob/548f9edad794c083fc880cb46112e17c0f55770d/test_unstructured/partition/pdf_image/test_hocr_numeric_confidence.py)
- [unstructured/chunking/base.py](https://github.com/Unstructured-IO/unstructured/blob/548f9edad794c083fc880cb46112e17c0f55770d/unstructured/chunking/base.py)
- [unstructured/chunking/title.py](https://github.com/Unstructured-IO/unstructured/blob/548f9edad794c083fc880cb46112e17c0f55770d/unstructured/chunking/title.py)
- [unstructured/documents/elements.py](https://github.com/Unstructured-IO/unstructured/blob/548f9edad794c083fc880cb46112e17c0f55770d/unstructured/documents/elements.py)
- [unstructured/partition/pdf.py](https://github.com/Unstructured-IO/unstructured/blob/548f9edad794c083fc880cb46112e17c0f55770d/unstructured/partition/pdf.py)
- [unstructured/partition/pdf_image/ocr.py](https://github.com/Unstructured-IO/unstructured/blob/548f9edad794c083fc880cb46112e17c0f55770d/unstructured/partition/pdf_image/ocr.py)
- [unstructured/partition/strategies.py](https://github.com/Unstructured-IO/unstructured/blob/548f9edad794c083fc880cb46112e17c0f55770d/unstructured/partition/strategies.py)
