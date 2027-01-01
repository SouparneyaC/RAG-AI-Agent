"""Evaluate both candidates with the unchanged B3 independent evaluator."""

import argparse
import collections
import csv
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCAL = HERE / "local"
B3 = HERE.parent / "parse003_b3"
spec = importlib.util.spec_from_file_location("b3_eval", B3 / "evaluate.py")
b3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["development", "heldout"], required=True)
    a = ap.parse_args()
    refs = (
        b3.refs_for("annual")
        if a.stage == "development"
        else json.loads((LOCAL / "heldout_reference.json").read_text())["cases"]
    )
    rows = []
    summary = []
    preds = {}
    for f in sorted((LOCAL / "predictions").glob(f"{a.stage}-*.json")):
        _, engine, config = f.stem.split("-")
        grids = json.loads(f.read_text())
        cells = [c for g in grids for c in g["cells"]]
        scores = b3.assess_hierarchy(refs, cells, config)
        preds[(engine, config)] = {r["id"]: r for r in scores}
        for r in scores:
            rows.append(dict(engine=engine, configuration=config, **r))
        for page in sorted({r["page"] for r in scores}):
            for kind in sorted({r["kind"] for r in scores if r["page"] == page}):
                g = [r for r in scores if r["page"] == page and r["kind"] == kind]
                ref = [
                    r
                    for r in refs
                    if r["page"] == page
                    and r["kind"] == kind
                    and r["coefficient"] is not None
                ]
                pc = [
                    x
                    for x in cells
                    if x["pages"][0] == page and x["coefficient"] is not None
                ]
                occ = sum(
                    (
                        collections.Counter(x["coefficient"] for x in ref)
                        & collections.Counter(x["coefficient"] for x in pc)
                    ).values()
                )
                summary.append(
                    dict(
                        engine=engine,
                        configuration=config,
                        page=page,
                        kind=kind,
                        total=len(g),
                        strict=sum(r["strict"] for r in g),
                        standard=sum(r["standard"] for r in g),
                        domain=sum(r["domain"] for r in g),
                        hierarchy=sum(r["hierarchy_complete"] for r in g),
                        occurrences=occ,
                        wrong=sum(r["classification"] == "incorrect" for r in g),
                        unresolved=sum(r["classification"] == "unresolved" for r in g),
                        wrong_values=sum(r["value_wrong"] for r in g),
                        wrong_identity=sum(r["identity_wrong"] for r in g),
                    )
                )
    (LOCAL / f"{a.stage}_evaluation.json").write_text(
        json.dumps(rows, ensure_ascii=False)
    )
    b3.write(HERE / f"{a.stage}_summary.csv", summary)
    regressions = []
    for engine, config in preds:
        if config != "targeted":
            continue
        for rid, r in preds[(engine, "baseline")].items():
            new = preds[(engine, config)][rid]
            if r["strict"] and not new["strict"]:
                regressions.append(
                    dict(
                        engine=engine, id=rid, page=r["page"], before=True, after=False
                    )
                )
    # Explicit zero-result summary when no regressions occur.
    b3.write(
        HERE / f"{a.stage}_regressions.csv",
        regressions
        or [dict(engine="all", id="", page="", before="", after="", count=0)],
    )
    for r in summary:
        print(r)


if __name__ == "__main__":
    main()
