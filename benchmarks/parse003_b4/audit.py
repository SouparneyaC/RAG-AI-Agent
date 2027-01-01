"""Read-only result audit and source trace after frozen held-out evaluation."""

import csv
import hashlib
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCAL = HERE / "local"
B3 = HERE.parent / "parse003_b3"
B2 = HERE.parent / "parse003_b2"
sys.path.insert(0, str(B2))
sys.path.insert(0, str(B3))
from geometry import normalize_page, line_rows, inside, text
from financial_grid import numeric_columns, parse_amount

sys.path.insert(0, str(HERE))
from anchors import date_label
from score_columns import b3


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return list(csv.DictReader(p.open()))


def main():
    manifest = json.loads((B3 / "local/input_manifest.json").read_text())
    fresh = json.loads((LOCAL / "input_manifest.json").read_text())
    for m in manifest + fresh:
        f = Path(m["token_path"])
        assert sha(f) == m["sha256"]
        d = json.loads(f.read_text())
        assert sha(Path(d["path"])) == d["image_sha256"]
    m = next(
        m
        for m in manifest
        if m["document"] == "annual" and m["page"] == 103 and m["engine"] == "tess3"
    )
    d = json.loads(Path(m["token_path"]).read_text())
    lines = line_rows([w for w in normalize_page(d) if inside(w, m["region"])])
    a = numeric_columns(lines)
    before = json.loads(
        (LOCAL / "predictions/development-tess3-baseline.json").read_text()
    )[0]
    after = json.loads(
        (LOCAL / "predictions/development-tess3-targeted.json").read_text()
    )[0]
    trace = []
    for x in a:
        supporting = [
            (i, w)
            for i, row in enumerate(lines)
            for w in row
            if parse_amount(w["text"]) is not None and abs(w["box"][2] - x) < 0.012
        ]
        trace.append(
            dict(
                anchor=x,
                number_tokens=len(supporting),
                row_support=len({i for i, w in supporting}),
                date_row_tokens=sum(date_label(text(lines[i])) for i, w in supporting),
                targeted_retained=any(abs(x - y) < 0.012 for y in after["centers"]),
            )
        )
    b3.write(HERE / "anchor_trace.csv", trace)
    oldcell = next(c for c in before["cells"] if c["coefficient"] == "4447")
    newcell = next(c for c in after["cells"] if c["coefficient"] == "4447")
    (LOCAL / "trace.json").write_text(
        json.dumps(
            dict(
                date_rows=[
                    dict(index=i, text=text(r), tokens=r)
                    for i, r in enumerate(lines)
                    if date_label(text(r))
                ],
                baseline_cell=oldcell,
                targeted_cell=newcell,
                baseline_anchors=a,
                targeted_anchors=after["centers"],
                image=d["path"],
            ),
            ensure_ascii=False,
            indent=2,
        )
    )
    rows = read(HERE / "development_summary.csv") + read(HERE / "heldout_summary.csv")
    b3.write(HERE / "aggregated.csv", rows)
    for stage, total in (("development", 45), ("heldout", 61)):
        group = {}
        for r in read(HERE / f"{stage}_summary.csv"):
            key = (r["engine"], r["configuration"])
            group[key] = group.get(key, 0) + int(r["total"])
        assert all(n == total for n in group.values())
    comp = read(HERE / "compression.csv")
    full = next(
        r for r in comp if r["style"] == "context_bundle" and r["budget"] == "full"
    )
    compact = next(r for r in comp if r["style"] == "compact" and r["budget"] == "full")
    assert full["tokens"] == "26803" and all(
        full[k] == compact[k]
        for k in (
            "strict",
            "domain",
            "parent",
            "pair",
            "original_passed",
            "regressions",
            "restored_8",
            "continuation",
        )
    )
    print(
        "All",
        len(manifest + fresh),
        "token/image checks, configuration denominators and compression evidence coverage verified.",
    )
    print("Reduction", 1 - int(compact["tokens"]) / int(full["tokens"]))


if __name__ == "__main__":
    main()
