"""Compare context representations with unchanged production SentenceSplitter."""

import argparse
import collections
import copy
import importlib.util
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
B2 = HERE.parent / "parse003_b2"
LOCAL = HERE / "local"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(B2))
# Reuse existing B2 serialization and original checker; no source modifications.
spec = importlib.util.spec_from_file_location("b2_serialization", B2 / "serialize.py")
b2s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b2s)
sys.path.insert(0, str(HERE))
b3spec = importlib.util.spec_from_file_location("b3_eval", HERE / "evaluate.py")
b3 = importlib.util.module_from_spec(b3spec)
b3spec.loader.exec_module(b3)
assess_hierarchy, refs_for, write = b3.assess_hierarchy, b3.refs_for, b3.write
from data_loader import splitter
from llama_index.core.utils import get_tokenizer

TOK = get_tokenizer()
original = b2s.original
STYLES = (
    "ocr_transcript",
    "b2_markdown",
    "hierarchical_markdown",
    "row_passages",
    "context_bundle",
)


def rendered_cell(c):
    value = b2s.cell_value(c)
    if c.get("normalization"):
        # Preserve original text plus explicit semantic alias.
        alias = " > ".join(c["normalized_header_path"])
        value += f" [normalized header {alias}]"
    return value


def hierarchical(grid, style):
    rows = b2s.row_groups(grid)
    head = b2s.header(grid)
    units = []
    evidence = {}
    if style == "hierarchical_markdown":
        groups = []
        for row in rows:
            sig = (
                row[0]["panel"],
                tuple(row[0].get("parent_path", [])),
                tuple(tuple(c["header_path"]) for c in row),
            )
            if not groups or groups[-1][0] != sig:
                groups.append((sig, []))
            groups[-1][1].append(row)
        for sig, rr in groups:
            panel = b2s.panel_line(grid, sig[0])
            parent = " > ".join(sig[1])
            header = (
                "| Row | "
                + " | ".join(
                    f"({c['model']}) " + " > ".join(c["header_path"]) for c in rr[0]
                )
                + " |"
            )
            lines = [
                head,
                panel,
                "Parent path: " + parent,
                header,
                "| " + " | ".join(["---"] * (len(rr[0]) + 1)) + " |",
            ]
            for row in rr:
                line = (
                    "| "
                    + row[0]["row"]
                    + " | "
                    + " | ".join(rendered_cell(c) for c in row)
                    + " |"
                )
                lines.append(line)
                for c in row:
                    evidence[(c["row_index"], c["column_index"])] = [
                        head.splitlines()[0],
                        panel,
                        "Parent path: " + parent,
                        header,
                        line,
                    ]
            units.append("\n".join(lines))
    else:
        for row in rows:
            panel = b2s.panel_line(grid, row[0]["panel"])
            parent = " > ".join(row[0].get("parent_path", []))
            prefix = "\n".join(
                [head, panel, "Parent path: " + parent, "Row: " + row[0]["row"]]
            )
            lines = [
                f"Column ({c['model']}) {' > '.join(c['header_path'])}: {rendered_cell(c)}; physical pages {','.join(map(str, c['pages']))}"
                for c in row
            ]
            units.append(prefix + "\n" + "\n".join(lines))
            for c, line in zip(row, lines):
                evidence[(c["row_index"], c["column_index"])] = [
                    head.splitlines()[0],
                    panel,
                    "Parent path: " + parent,
                    "Row: " + row[0]["row"],
                    line,
                ]
    return units, evidence


def emit(grid, style):
    if style == "ocr_transcript":
        return b2s.serializations(grid, "plain")
    if style == "b2_markdown":
        return b2s.serializations(grid, "markdown")
    units, evidence = hierarchical(grid, style)
    if style == "context_bundle":
        raw, _ = b2s.serializations(grid, "plain")
        units += raw
        if grid.get("continuation_evidence"):
            e = grid["continuation_evidence"]
            units.append(
                f"Table {grid['table']} continues on physical page {e['next_page']}. Evidence: "
                + ", ".join(e["basis"])
            )
    return units, evidence


def run(style, grids, refs, baseline=None):
    start = time.perf_counter()
    raw = {}
    chunks = {}
    evidence = {}
    for g in grids:
        units, ev = emit(g, style)
        raw[g["page"]] = units
        chunks[g["page"]] = [
            c for u in units if u.strip() for c in splitter.split_text(u)
        ]
        evidence.update({(g["page"], *k): v for k, v in ev.items()})
    cells = [c for g in grids for c in g["cells"]]
    scored = assess_hierarchy(refs, cells, "D")
    results = []
    for stage, by_page in (("raw", raw), ("chunks", chunks)):
        counts = collections.Counter()
        for r in scored:
            c = r["observed"]
            if not c:
                continue
            page = c["pages"][0]
            units = by_page.get(page, [])
            ev = evidence.get((page, c["row_index"], c["column_index"]), [])
            witnesses = sum(
                bool(ev) and all(original.has(u, v) for v in ev if v) for u in units
            )
            retained = bool(witnesses)
            if style == "ocr_transcript" and baseline is not None:
                retained = (
                    retained
                    and original.score_case(
                        r["expected"], [by_page.get(p, []) for p in range(1, 46)]
                    )["complete"]
                )
            counts["strict_retained"] += r["strict"] and retained
            counts["domain_retained"] += r["domain"] and retained
            counts["strict_total"] += r["strict"]
            counts["domain_total"] += r["domain"]
            counts["parent_total"] += r["parent_applicable"] and r["parent_correct"]
            counts["parent_retained"] += (
                r["parent_applicable"] and r["parent_correct"] and retained
            )
            counts["header_total"] += bool(c.get("header_path"))
            counts["header_retained"] += bool(c.get("header_path")) and any(
                all(original.has(u, v) for v in c["header_path"])
                and original.has(u, c["row"])
                for u in units
            )
            counts["stat_total"] += r["statistics"] and c["statistic"] is not None
            counts["stat_retained"] += (
                r["statistics"] and c["statistic"] is not None and retained
            )
            counts["source_page_total"] += 1
            counts["source_page_retained"] += bool(units)
            # A separate conditional duplicate indicator. Multiple witnesses
            # from overlapping passages never add successes.
            if c.get("coefficient") is not None:
                witness = sum(
                    original.has(u, c["coefficient"] + c["stars"])
                    and original.has(u, c["row"])
                    for u in units
                )
                counts["duplicate_value_row_evidence"] += witness > 1
        counts["tokens"] = sum(len(TOK(u)) for uu in by_page.values() for u in uu)
        counts["chunks"] = sum(len(uu) for uu in by_page.values())
        if baseline is not None:
            all_cases = original.frozen_reference()["cases"]
            original_pages = [
                [p["text"]] if stage == "raw" else p["chunks"]
                for p in baseline["pages"]
            ]
            pages = [
                by_page.get(p["page"], original_pages[i])
                for i, p in enumerate(baseline["pages"])
            ]
            for r in all_cases:
                before = original.score_case(r, original_pages)["complete"]
                after = original.score_case(r, pages)["complete"]
                counts["original_regressions"] += before and not after
                counts["original_passed"] += after
                if r["kind"] == "continuation":
                    counts["continuation"] += after
            counts["continuation_total"] = sum(
                r["kind"] == "continuation" for r in all_cases
            )
        results.append(
            dict(
                style=style, stage=stage, **counts, seconds=time.perf_counter() - start
            )
        )
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["development", "heldout"], required=True)
    args = ap.parse_args()
    baseline = json.loads((B2 / "local/baseline.json").read_text())
    rows = []
    for doc in (
        ("agarwal", "nber_dev")
        if args.stage == "development"
        else ("academic", "annual")
    ):
        for engine in ("rapid", "tess3"):
            path = LOCAL / "predictions" / f"{doc}-{engine}-D.json"
            grids = json.loads(path.read_text())
            if doc == "agarwal":
                base = baseline
            else:
                base = None
            for style in STYLES:
                for r in run(style, grids, refs_for(doc), base):
                    rows.append(dict(document=doc, engine=engine, **r))
    write(HERE / f"{args.stage}_serialization.csv", rows)


if __name__ == "__main__":
    main()
