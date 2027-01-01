"""Independent evaluation using unchanged B2 scorer plus separate hierarchy metrics."""

import argparse
import copy
import csv
import hashlib
import importlib.util
import json
import unicodedata
from pathlib import Path
from collections import defaultdict

HERE = Path(__file__).resolve().parent
LOCAL = HERE / "local"
B2 = HERE.parent / "parse003_b2"
spec = importlib.util.spec_from_file_location("b2_evaluator", B2 / "evaluate.py")
b2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b2)


def assess_hierarchy(refs, cells, configuration):
    # Existing strict scoring is untouched. Standard and domain representations
    # are independently projected without overwriting the raw extraction.
    strict = b2.assess(refs, cells)
    standard = copy.deepcopy(cells)
    domain = copy.deepcopy(cells)
    for c in standard:
        for field in ("row", "group"):
            c[field] = unicodedata.normalize("NFC", c[field])
        c["header_path"] = [unicodedata.normalize("NFC", v) for v in c["header_path"]]
    for c in domain:
        c["header_path"] = c.get("normalized_header_path", c["header_path"])
        c["row"] = c.get("normalized_row", c["row"])
        c["group"] = c.get("normalized_group", c["group"])
    standard_scores = b2.assess(refs, standard)
    domain_scores = b2.assess(refs, domain)
    out = []
    for r, s, st, d in zip(refs, strict, standard_scores, domain_scores):
        c = s["observed"]
        parent = r.get("parent_path", [r["group"]] if r.get("group") else [])
        path = c.get("parent_path", [c["group"]] if c.get("group") else []) if c else []
        actual_col = c.get("header_path", []) if c else []
        expected_col = r.get("header_path")
        parent_ok = bool(c) and [b2.label(v) for v in path] == [
            b2.label(v) for v in parent
        ]
        # Only sample parent-bearing and explicit hierarchy cases for the
        # parent/span metrics. Overall association uses the full denominator.
        group_applicable = bool(parent)
        header_applicable = bool(expected_col and len(expected_col) > 1)
        header_hierarchy = (
            bool(c)
            and header_applicable
            and [b2.label(v) for v in actual_col] == [b2.label(v) for v in expected_col]
        )
        # Header hierarchy is a separate metric, not a silent alteration of
        # the historical complete score.
        span = r.get("span") or {}
        row_span_total = int("parent_row_span" in span)
        column_span_total = int("parent_col_span" in span)
        row_span = (
            bool(c)
            and row_span_total
            and c.get("parent_row_span") == span.get("parent_row_span")
        )
        col_span = (
            bool(c)
            and column_span_total
            and c.get("parent_col_span") == span.get("parent_col_span")
        )
        change = bool(c and c.get("normalization"))
        mapped_prefix = bool(
            c
            and any(
                x.get("reason", "").startswith("contextual")
                for x in c.get("normalization", [])
            )
        )
        wrong_norm = mapped_prefix and not b2.label(r["column"]).startswith("δ")
        # Numeric occurrence may diagnose an incorrect parent even when slot
        # identity is unresolved. It never grants complete association credit.
        occurrence = [
            v
            for v in cells
            if v["pages"][0] == r["page"]
            and v["model"] == r["model"]
            and b2.label(v["row"]) == b2.label(r["row"])
            and v.get("coefficient") is not None
            and v["coefficient"] == r["coefficient"]
            and v["stars"] == r["stars"]
        ]
        occurrence_wrong = bool(
            group_applicable
            and len(occurrence) == 1
            and occurrence[0].get("parent_path")
            and [b2.label(v) for v in occurrence[0]["parent_path"]]
            != [b2.label(v) for v in parent]
        )
        # For new annotations enforce explicit parent/header path and span
        # evidence as supplemental metrics, while retaining B2 strict complete.
        out.append(
            dict(
                id=r["id"],
                page=r["page"],
                kind=r["kind"],
                strict=s["complete"],
                standard=st["complete"],
                domain=d["complete"],
                hierarchy_complete=s["complete"]
                and (not group_applicable or parent_ok)
                and (not header_applicable or header_hierarchy)
                and (not row_span_total or row_span)
                and (not column_span_total or col_span),
                glyph_diagnostic=s["complete_glyph_equivalent"],
                numerical=s["numerical"],
                statistics=s["statistic"],
                pair_wrong=s["pair_wrong"],
                value_wrong=s["value_wrong"],
                identity_wrong=s["identity_wrong"],
                parent_applicable=group_applicable,
                parent_correct=parent_ok and group_applicable,
                row_hierarchy=parent_ok and s["row"] and group_applicable,
                header_applicable=header_applicable,
                header_hierarchy=header_hierarchy,
                row_span_total=row_span_total,
                row_span_correct=bool(row_span),
                column_span_total=column_span_total,
                column_span_correct=bool(col_span),
                incorrect_inheritance=bool(
                    c and c.get("parent_path") and not parent_ok
                ),
                occurrence_parent_wrong=occurrence_wrong,
                changed=change,
                incorrect_normalization=wrong_norm,
                ambiguous_symbol=bool(c and not d["header"] and not wrong_norm),
                classification=s["classification"],
                domain_classification=d["classification"],
                matched_index=s["matched_index"],
                expected=r,
                observed=c,
            )
        )
    return out


def refs_for(doc):
    if doc == "agarwal":
        return [
            r
            for r in json.loads((HERE.parent / "parse002/reference.json").read_text())[
                "cases"
            ]
            if r["kind"] in ("table", "rotated", "blank")
        ]
    if doc == "nber_dev":
        refs = json.loads((B2 / "local/heldout_reference.json").read_text())["cases"]
        # Former held-out development table visually contains six numeric rows per parent group.
        return [dict(r, span={"parent_row_span": 6}) for r in refs]
    return [
        r
        for r in json.loads((LOCAL / "heldout_reference.json").read_text())["cases"]
        if r["document"] == doc
    ]


def evaluate_directory(directory, stage):
    rows = []
    summary = []
    for f in sorted(directory.glob("*.json")):
        doc, engine, conf = f.stem.split("-")
        if stage == "development" and doc not in ("agarwal", "nber_dev"):
            continue
        if stage == "heldout" and doc not in ("academic", "annual"):
            continue
        grids = json.loads(f.read_text())
        cells = [c for g in grids for c in g["cells"]]
        refs = refs_for(doc)
        result = assess_hierarchy(refs, cells, conf)
        for r in result:
            rows.append(dict(document=doc, engine=engine, configuration=conf, **r))
        for kind in sorted(set(r["kind"] for r in result)):
            g = [r for r in result if r["kind"] == kind]
            d = dict(
                document=doc, engine=engine, configuration=conf, kind=kind, total=len(g)
            )
            for k in (
                "strict",
                "standard",
                "domain",
                "hierarchy_complete",
                "glyph_diagnostic",
                "numerical",
                "statistics",
                "pair_wrong",
                "value_wrong",
                "identity_wrong",
                "parent_applicable",
                "parent_correct",
                "row_hierarchy",
                "header_applicable",
                "header_hierarchy",
                "row_span_total",
                "row_span_correct",
                "column_span_total",
                "column_span_correct",
                "incorrect_inheritance",
                "occurrence_parent_wrong",
                "changed",
                "incorrect_normalization",
                "ambiguous_symbol",
            ):
                d[k] = sum(r[k] for r in g)
            d["unresolved"] = sum(r["classification"] == "unresolved" for r in g)
            d["incorrect"] = sum(r["classification"] == "incorrect" for r in g)
            d["domain_unresolved"] = sum(
                r["domain_classification"] == "unresolved" for r in g
            )
            d["domain_incorrect"] = sum(
                r["domain_classification"] == "incorrect" for r in g
            )
            d["unmatched_predictions"] = len(cells) - sum(
                r["matched_index"] is not None for r in result
            )
            d["changed_unmatched"] = sum(
                bool(c.get("normalization")) for c in cells
            ) - sum(r["changed"] for r in result)
            summary.append(d)
    return rows, summary


def write(path, rows):
    if not rows:
        return
    with path.open("w", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=list(dict.fromkeys(k for r in rows for k in r)),
            lineterminator="\n",
        )
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["development", "heldout"], required=True)
    ap.add_argument("--initial", action="store_true")
    args = ap.parse_args()
    rows, summary = evaluate_directory(
        LOCAL / ("initial_predictions" if args.initial else "predictions"), args.stage
    )
    prefix = "initial_" if args.initial else ""
    (LOCAL / f"{prefix}{args.stage}_evaluation.json").write_text(
        json.dumps(rows, ensure_ascii=False)
    )
    write(HERE / f"{prefix}{args.stage}_summary.csv", summary)
    write(
        HERE / f"{prefix}{args.stage}_cases.csv",
        [
            {k: v for k, v in x.items() if k not in ("expected", "observed")}
            for x in rows
        ],
    )


if __name__ == "__main__":
    main()
