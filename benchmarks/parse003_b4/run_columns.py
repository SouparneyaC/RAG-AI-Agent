"""Compare B3 financial binding with one generic anchor selection change."""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
LOCAL = HERE / "local"
B3 = HERE.parent / "parse003_b3"
B2 = HERE.parent / "parse003_b2"
sys.path.insert(0, str(B2))
sys.path.insert(0, str(B3))
import financial_grid as b3
from geometry import make_grid, normalize_page, line_rows, inside, text
from reconstruct import blank_checker
from normalization import apply_policy

sys.path.insert(0, str(HERE))
from anchors import select_columns


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(data, region, candidate):
    diagnostics = {}

    def columns(lines):
        values, info = select_columns(lines, b3.parse_amount, text)
        diagnostics.update(info)
        return values

    if candidate:
        # Only the anchor-selection function is injected. All subsequent B3
        # header, date, blank and value assignment code is exactly the same.
        with patch.object(b3, "numeric_columns", columns):
            grid = b3.reconstruct_amounts(data, region, blank_checker(data))
    else:
        grid = b3.reconstruct_amounts(data, region, blank_checker(data))
    if grid:
        for cell in grid["cells"]:
            cell["literal_amount"] = cell["raw_text"]
            cell["date"] = cell["group"]
            cell["physical_page"] = cell["pages"][0]
    return grid or dict(
        document=data["document"], page=data["page"], cells=[], error="unresolved table"
    ), diagnostics


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["development", "heldout"], required=True)
    args = ap.parse_args()
    manifest_path = (
        B3 / "local/input_manifest.json"
        if args.stage == "development"
        else LOCAL / "input_manifest.json"
    )
    manifest = json.loads(manifest_path.read_text())
    records = (
        [m for m in manifest if m["document"] == "annual"]
        if args.stage == "development"
        else manifest
    )
    out = LOCAL / "predictions"
    out.mkdir(exist_ok=True)
    for engine in sorted({m["engine"] for m in records}):
        for candidate in (False, True):
            name = "targeted" if candidate else "baseline"
            grids = []
            for m in sorted(
                (m for m in records if m["engine"] == engine), key=lambda x: x["page"]
            ):
                path = Path(m["token_path"])
                assert sha(path) == m["sha256"]
                data = json.loads(path.read_text())
                assert sha(Path(data["path"])) == data["image_sha256"]
                start = time.perf_counter()
                g, diag = build(data, m["region"], candidate)
                g.update(
                    engine=engine,
                    document=m["document"],
                    anchor_evidence=diag,
                    seconds=time.perf_counter() - start,
                )
                grids.append(g)
                print(
                    args.stage,
                    engine,
                    name,
                    g["page"],
                    len(g["cells"]),
                    g.get("centers"),
                    flush=True,
                )
            (out / f"{args.stage}-{engine}-{name}.json").write_text(
                json.dumps(grids, ensure_ascii=False)
            )


if __name__ == "__main__":
    main()
