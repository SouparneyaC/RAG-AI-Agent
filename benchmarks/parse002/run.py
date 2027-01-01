"""Offline frozen-reference PDF benchmark. Run with project Python from root."""

import argparse
import csv
import difflib
import hashlib
import json
import re
import resource
import statistics
import subprocess
import sys
import time
import unicodedata
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
NUM = r"(?<![\d.\-+])[-+]?\d+\.\d+(?![\d.])"
COEF = re.compile(NUM + r"\s*\*{0,3}")
STAT = re.compile(r"\(\s*(" + NUM + r")\s*\)")


def canonical(text):
    return (
        unicodedata.normalize("NFKC", text)
        .replace("−", "-")
        .replace("–", "-")
        .replace("—", "-")
        .replace("∗", "*")
        .replace("’", "'")
        .replace("…", "...")
    )


def compact(text):
    text = re.sub(r"-\s*\n\s*(?=[a-z])", "", canonical(text))
    return re.sub(r"[\s_{}^]", "", text).casefold()


def has(text, needle):
    return compact(needle) in compact(text)


def token_value(match):
    return re.sub(r"\s+", "", match.group())


def assess_cell(text, case):
    """Conservative evidence check for fixed-width or dense labelled rows."""
    text = canonical(text)
    lines = text.splitlines()
    # A heading must precede the row. Avoid incidental prose references.
    starts = [
        i
        for i, line in enumerate(lines)
        if re.match(r"^\s*Table\s+" + case["table"] + r"\b", line, re.I)
    ]
    numeric = case["coefficient"] is not None and bool(
        re.search(r"(?<![\d.+-])" + re.escape(case["coefficient"]) + r"(?![\d.])", text)
    )
    row_ok = col_ok = complete = False
    diagnostic = "table heading absent or separated"
    observed = ""
    n = len(case["columns"])
    for start in starts:
        end = next(
            (
                i
                for i in range(start + 1, len(lines))
                if re.match(r"^\s*Table\s+[IVX]+\b", lines[i], re.I)
            ),
            len(lines),
        )
        region = lines[start:end]
        panels = [
            i
            for i, l in enumerate(region)
            if re.match(r"^\s*Panel\s+[A-Z]\s*:", l, re.I)
        ]
        for j, line in enumerate(region):
            if not has(line, case["row"]):
                continue
            # Require exact row label prefix. A rotated table may put its
            # group label and coefficients on the preceding line.
            if not compact(line).startswith(compact(case["row"])):
                continue
            previous = [i for i in panels if i < j]
            active = region[previous[-1]] if previous else ""
            if case["panel"] and not re.match(
                r"\s*Panel\s+" + case["panel"] + r"\s*:", active, re.I
            ):
                diagnostic = "panel missing or wrong"
                continue
            group_line = region[j - 1] if j else ""
            if case["group"] and not has(group_line, case["group"]):
                diagnostic = "row group missing or wrong"
                continue
            row_line = line
            if case["table"] == "XII" and case["group"]:
                row_line = group_line
                stat_line = line
            else:
                stat_line = region[j + 1] if j + 1 < len(region) else ""
            values = list(COEF.finditer(row_line))
            stats = list(STAT.finditer(stat_line))
            observed = " | ".join(
                [group_line if case["group"] else "", row_line, stat_line]
            ).strip(" |")
            expected = (case["coefficient"] or "") + case["stars"]
            if case["coefficient"] is not None:
                # Row association includes the signed coefficient, without requiring stars/stat.
                row_ok |= any(
                    token_value(v).rstrip("*") == case["coefficient"] for v in values
                )
            headers = []
            for k, h in enumerate(region[:j]):
                matches = list(re.finditer(r"\(([1-9])\)", h))
                if [int(m[1]) for m in matches] == list(range(1, n + 1)):
                    headers.append((k, matches))
            if not headers:
                diagnostic = "numbered model header absent"
                continue
            k, models = headers[-1]
            # Read multi-line labels within columns using preserved spaces.
            # For explicitly numbered model-only headers, the numbers suffice.
            centers = [(m.start() + m.end()) / 2 for m in models]
            gap = min(b - a for a, b in zip(centers, centers[1:]))
            prefix = region[k + 1 : min(j, k + 5)]
            header_text = "\n".join(prefix)
            model_only = all(x.startswith("Model ") for x in case["columns"])
            if not model_only:
                # Multi-line column labels must be present within their
                # respective horizontal bands or be consecutive dense headings.
                band_text = []
                for idx, c in enumerate(centers):
                    lo = 0 if idx == 0 else int((centers[idx - 1] + c) / 2)
                    hi = None if idx == n - 1 else int((c + centers[idx + 1]) / 2)
                    band_text.append(" ".join(l[lo:hi] for l in prefix))
                geometry_labels = all(
                    has(t, col) for t, col in zip(band_text, case["columns"])
                )
                # Dense header on a single logical line can establish column
                # order; allow multiline labels only via geometry.
                dense_labels = any(has(l, " ".join(case["columns"])) for l in prefix)
                if not (geometry_labels or dense_labels):
                    diagnostic = "column labels not verifiable"
                    continue
            # Sparse rows need position evidence. A complete dense row with
            # exactly n entries can use explicit ordered header and ordinal.
            positional = gap >= 7 and all(
                b - a >= 7 for a, b in zip(centers, centers[1:])
            )

            def positions(ms):
                if len(ms) == n:
                    return {i + 1: token_value(m) for i, m in enumerate(ms)}
                if not positional:
                    return {}
                result = {}
                for m in ms:
                    mid = (m.start() + m.end()) / 2
                    ix = min(range(n), key=lambda i: abs(mid - centers[i]))
                    if abs(mid - centers[ix]) >= gap * 0.45 or ix + 1 in result:
                        return {}
                    result[ix + 1] = token_value(m)
                return result

            vmap, smap = positions(values), positions(stats)
            model = case["model"]
            if case["coefficient"] is None:
                # Prove all present values and stats have unique positions.
                if (
                    positional
                    and values
                    and stats
                    and len(vmap) == len(values)
                    and len(smap) == len(stats)
                    and set(vmap) == set(smap)
                ):
                    complete |= model not in vmap and model not in smap
                diagnostic = (
                    "blank geometry confirmed" if complete else "blank column unproven"
                )
            else:
                col_ok |= vmap.get(model, "").rstrip("*") == case["coefficient"]
                complete |= (
                    vmap.get(model) == expected
                    and smap.get(model) == "(" + case["statistic"] + ")"
                )
                diagnostic = (
                    "complete"
                    if complete
                    else (
                        "statistic or stars mismatch"
                        if col_ok
                        else "column position unproven or wrong"
                    )
                )
    return dict(
        numerical=numeric,
        row=row_ok,
        column=col_ok,
        complete=complete,
        reason=diagnostic,
        observed=observed,
    )


def score_case(case, pages):
    units = pages[case["page"] - 1]
    kind = case["kind"]
    if kind in ("table", "rotated", "blank"):
        checks = [assess_cell(u, case) for u in units]
        keys = ("numerical", "row", "column", "complete")
        best = max(
            checks,
            key=lambda x: tuple(x[k] for k in reversed(keys)),
            default=dict(reason="empty page", observed=""),
        )
        return {**best, **{k: any(x[k] for x in checks) for k in keys}}
    if kind == "continuation":
        later = pages[case["next_page"] - 1]
        # Two separately attributed passages, each with its table heading.
        first = any(
            has(u, "Table " + case["table"]) and has(u, case["first_anchor"])
            for u in units
        )
        second = any(
            has(u, "Table " + case["table"] + "—Continued")
            and has(u, case["next_anchor"])
            for u in later
        )
        return dict(
            complete=first and second,
            reason=f"first={first}, continuation={second}",
            observed="",
        )
    needle = case["text"]
    ok = any(has(u, needle) for u in units)
    # Show best matching local snippet to support diagnosis. This similarity
    # is diagnostic only and cannot turn a failure into a pass.
    near = []
    if not ok:
        for unit in units:
            lines = unit.splitlines()
            for i, line in enumerate(lines):
                window = " ".join(lines[i : i + 2])
                ratio = difflib.SequenceMatcher(
                    None, compact(needle), compact(window)
                ).ratio()
                near.append((ratio, window[:250]))
    observed = max(near, default=(0, ""))[1]
    return dict(
        complete=ok,
        reason="matched" if ok else "ordered normalized sequence absent",
        observed=observed,
    )


def classify_failures(rows):
    """Attach diagnostic categories to every scored failure."""
    raw = {(r["mode"], r["id"]): r for r in rows if r["stage"] == "raw"}
    for r in rows:
        if str(r["complete"]) == "True":
            r.update(failure_category="", severity="", likely_cause="")
            continue
        kind = r["kind"]
        if (
            r["stage"] == "chunks"
            and str(raw[r["mode"], r["id"]]["complete"]) == "True"
        ):
            category, cause = (
                "chunk boundary fragmentation",
                "Evidence and table heading separated by splitter.",
            )
        elif kind == "rotated" or (kind == "continuation" and int(r["page"]) == 32):
            category, cause = (
                "rotation handling",
                "Landscape table text is garbled; expected table and row cannot be identified.",
            )
        elif kind == "blank":
            category, cause = (
                "lost table structure",
                "Sparse cell positions are absent or cannot be verified from the header.",
            )
        elif kind == "table":
            category, cause = (
                "incorrect column assignment or unverified structure",
                "Strict header/row/column/statistic evidence is incomplete; refer to reason and observed text.",
            )
        elif kind in ("inline", "equation"):
            category, cause = (
                "mathematical fragmentation or glyph substitution",
                "Ordered reference sequence does not survive; normalized notation can also differ.",
            )
        elif kind == "heading":
            category, cause = (
                "glyph substitution",
                "Heading differs from visual transcription.",
            )
        else:
            category, cause = (
                "missing or reordered text",
                "Expected evidence absent in the scored unit.",
            )
        r.update(
            failure_category=category,
            severity="high"
            if kind in ("table", "rotated", "blank", "equation", "continuation")
            else "medium",
            likely_cause=cause,
        )
    return rows


def frozen_reference():
    payload = (HERE / "reference.json").read_bytes()
    assert (
        hashlib.sha256(payload).hexdigest()
        == (HERE / "reference.sha256").read_text().split()[0]
    )
    return json.loads(payload)


def worker(path, mode, output):
    from llama_index.readers.file import PDFReader
    from pypdf import PdfReader
    from data_loader import splitter
    from llama_index.core.utils import get_tokenizer
    from pdf_extraction import extract_pages

    start = time.perf_counter()
    if mode == "legacy":
        pages = [
            dict(
                text=p.text or "",
                page=i,
                label=p.metadata.get("page_label"),
                parser="PDFReader",
            )
            for i, p in enumerate(PDFReader().load_data(file=path), 1)
        ]
    elif mode == "layout":
        pdf = PdfReader(path)
        pages = [
            dict(
                text=p.extract_text(extraction_mode="layout") or "",
                page=i,
                label=pdf.page_labels[i - 1],
                parser="layout",
            )
            for i, p in enumerate(pdf.pages, 1)
        ]
    else:
        pages = [
            dict(
                text=p.text,
                page=p.metadata.page_number,
                label=p.metadata.page_label,
                parser=p.metadata.parser,
                warnings=p.metadata.warnings,
                reason=p.metadata.selection_reason,
            )
            for p in extract_pages(path)
        ]
    latency = time.perf_counter() - start
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform != "darwin":
        rss *= 1024
    for p in pages:
        p["chunks"] = splitter.split_text(p["text"]) if p["text"].strip() else []
    if mode == "automatic":
        from data_loader import load_and_chunk_document

        actual = load_and_chunk_document(str(path))
        assert [(p.metadata.page_number, p.text) for p in actual] == [
            (p["page"], c) for p in pages for c in p["chunks"]
        ]
    tok = get_tokenizer()
    output.write_text(
        json.dumps(
            dict(
                pages=pages,
                seconds=latency,
                peak_mib=rss / 2**20,
                chunks=sum(len(p["chunks"]) for p in pages),
                tokens=sum(len(tok(c)) for p in pages for c in p["chunks"]),
            )
        )
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf", type=Path)
    ap.add_argument("--worker", choices=["legacy", "layout", "automatic"])
    ap.add_argument("--output", type=Path)
    args = ap.parse_args()
    ref = frozen_reference()
    assert hashlib.sha256(args.pdf.read_bytes()).hexdigest() == ref["pdf_sha256"]
    if args.worker:
        worker(args.pdf, args.worker, args.output)
        return
    import tempfile

    detail = []
    summary = []
    performance = []
    page_rows = []
    with tempfile.TemporaryDirectory() as temp:
        for mode in ["legacy", "layout", "automatic"]:
            runs = []
            for i in range(3):
                out = Path(temp) / f"{mode}{i}.json"
                subprocess.run(
                    [
                        sys.executable,
                        __file__,
                        str(args.pdf),
                        "--worker",
                        mode,
                        "--output",
                        str(out),
                    ],
                    check=True,
                )
                runs.append(json.loads(out.read_text()))
            first = runs[0]
            pp = first["pages"]
            assert all(r["pages"] == pp for r in runs)
            assert [p["page"] for p in pp] == list(range(1, 46))
            for p, printed in zip(pp, ref["printed_pages"]):
                page_rows.append(
                    dict(
                        mode=mode,
                        page=p["page"],
                        printed=printed,
                        label=p["label"],
                        parser=p["parser"],
                        chars=len(p["text"]),
                        alphanumeric=sum(map(str.isalnum, p["text"])),
                        chunks=len(p["chunks"]),
                        warnings=p.get("warnings", []),
                        reason=p.get("reason", ""),
                    )
                )
            performance.append(
                dict(
                    mode=mode,
                    seconds=statistics.median(r["seconds"] for r in runs),
                    peak_mib=statistics.median(r["peak_mib"] for r in runs),
                    samples_seconds=[r["seconds"] for r in runs],
                    samples_mib=[r["peak_mib"] for r in runs],
                    chunks=first["chunks"],
                    tokens=first["tokens"],
                    empty=sum(not p["text"].strip() for p in pp),
                    metadata_matches=sum(
                        re.sub(r"^p\.\s*", "", str(p["label"])) == str(j)
                        for p, j in zip(pp, ref["printed_pages"])
                        if j is not None
                    ),
                )
            )
            for stage in ["raw", "chunks"]:
                units = [[p["text"]] if stage == "raw" else p["chunks"] for p in pp]
                counts = defaultdict(lambda: [0, 0])
                for case in ref["cases"]:
                    result = score_case(case, units)
                    detail.append(
                        dict(
                            mode=mode,
                            stage=stage,
                            id=case["id"],
                            page=case["page"],
                            kind=case["kind"],
                            expected=json.dumps(case, ensure_ascii=False),
                            **result,
                        )
                    )
                    for key in ["complete"] + (
                        ["numerical", "row", "column"]
                        if case["kind"] in ("table", "rotated")
                        else []
                    ):
                        pair = counts[(case["kind"], key)]
                        pair[0] += int(result[key])
                        pair[1] += 1
                summary.extend(
                    dict(
                        mode=mode,
                        stage=stage,
                        kind=k,
                        metric=m,
                        passed=v[0],
                        total=v[1],
                    )
                    for (k, m), v in counts.items()
                )
    classify_failures(detail)
    for name, rows in [
        ("detail", detail),
        ("summary", summary),
        ("performance", performance),
        ("pages", page_rows),
    ]:
        with (HERE / (name + ".csv")).open("w", newline="") as f:
            w = csv.DictWriter(
                f, fieldnames=list(dict.fromkeys(k for r in rows for k in r))
            )
            w.writeheader()
            w.writerows(rows)
    frozen_reference()
    print(json.dumps(performance, indent=2))


if __name__ == "__main__":
    main()
