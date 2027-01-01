"""Reproduce the protected numbered regression case through the unchanged route."""

import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
B3 = HERE.parent / "parse003_b3"
B2 = HERE.parent / "parse003_b2"
sys.path.insert(0, str(B2))
sys.path.insert(0, str(B3))
import financial_grid
from geometry import make_grid, text
from reconstruct import blank_checker
from run import bind, transcript
from normalization import apply_policy

sys.path.insert(0, str(HERE))
from anchors import select_columns

spec = importlib.util.spec_from_file_location("b3_eval", B3 / "evaluate.py")
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)


def main():
    manifest = json.loads((B3 / "local/input_manifest.json").read_text())
    m = next(
        x for x in manifest if x["document"] == "academic" and x["engine"] == "rapid"
    )
    f = Path(m["token_path"])
    assert hashlib.sha256(f.read_bytes()).hexdigest() == m["sha256"]
    data = json.loads(f.read_text())
    assert (
        hashlib.sha256(Path(data["path"]).read_bytes()).hexdigest()
        == data["image_sha256"]
    )
    scores = {}
    for name in ("baseline", "targeted"):
        base = make_grid(
            data, m["region"], "geometry", None, blank_check=blank_checker(data)
        )
        if name == "targeted":
            with patch.object(
                financial_grid,
                "numeric_columns",
                lambda lines: select_columns(lines, financial_grid.parse_amount, text)[
                    0
                ],
            ):
                g = bind(data, m["region"], base)
        else:
            g = bind(data, m["region"], base)
        g = apply_policy(g, transcript(data))
        scores[name] = ev.assess_hierarchy(ev.refs_for("academic"), g["cells"], "D")
    rows = []
    for a, b in zip(scores["baseline"], scores["targeted"]):
        rows.append(
            dict(
                id=a["id"],
                kind=a["kind"],
                baseline=a["strict"],
                targeted=b["strict"],
                regression=a["strict"] and not b["strict"],
            )
        )
    ev.write(HERE / "academic_protection.csv", rows)
    print(
        sum(r["baseline"] for r in rows if r["kind"] == "heldout"),
        sum(r["targeted"] for r in rows if r["kind"] == "heldout"),
        sum(r["regression"] for r in rows),
    )


if __name__ == "__main__":
    main()
