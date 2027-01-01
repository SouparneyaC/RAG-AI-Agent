"""Execute fixed-token hierarchy configurations; only projected regions are read."""

import argparse
import copy
import hashlib
import json
import re
import resource
import sys
import time
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
LOCAL = HERE / "local"
B2 = HERE.parent / "parse003_b2"
sys.path.insert(0, str(B2))
from geometry import make_grid, normalize_page, line_rows, text
from reconstruct import blank_checker, link_continuations

sys.path.insert(0, str(HERE))
from hierarchy import annotate_observed, bind_vertical
from financial_grid import reconstruct_amounts
from normalization import apply_policy
from learned_spans import postprocess
from continuation import link


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def transcript(data):
    return "\n".join(text(row) for row in line_rows(normalize_page(data)))


def bind(data, region, base, learned=None):
    # Retain the B2 semantic grid unless it has no numerical slots.
    grid = copy.deepcopy(base)
    if not grid["cells"]:
        alternative = reconstruct_amounts(data, region, blank_checker(data))
        if alternative:
            grid = alternative
    else:
        annotate_observed(grid, data)
        bind_vertical(grid, data, Image.open(data["path"]), learned)
    page_text = transcript(data)
    if (
        not grid.get("statistic_type")
        and re.search(r"\bstandard\s+errors?\b", page_text, re.I)
        and re.search(r"\bparentheses\b", page_text, re.I)
    ):
        grid["statistic_type"] = "standard error"
        for c in grid["cells"]:
            if c.get("statistic") is not None and not c.get("statistic_type"):
                c["statistic_type"] = "standard error"
                c["warnings"].append("statistic type observed in table note")
    return grid


def load_data(m):
    path = Path(m["token_path"])
    assert digest(path) == m["sha256"]
    data = json.loads(path.read_text())
    assert digest(Path(data["path"])) == data["image_sha256"]
    data["document"] = m["document"]
    return data


def run_document(manifest, doc, engine):
    records = sorted(
        [m for m in manifest if m["document"] == doc and m["engine"] == engine],
        key=lambda m: m["page"],
    )
    configs = {c: [] for c in ("A", "B", "C", "D", "E")}
    timings = []
    previous = None
    for m in records:
        data = load_data(m)
        region = m["region"]
        start = time.perf_counter()
        base = make_grid(
            data, region, "geometry", previous, blank_check=blank_checker(data)
        )
        previous = base
        configs["A"].append(base)
        timings.append(
            dict(
                document=doc,
                engine=engine,
                page=m["page"],
                configuration="A",
                seconds=time.perf_counter() - start,
                error="",
            )
        )
        start = time.perf_counter()
        b = bind(data, region, base)
        configs["B"].append(b)
        timings.append(
            dict(
                document=doc,
                engine=engine,
                page=m["page"],
                configuration="B",
                seconds=time.perf_counter() - start,
                error="",
            )
        )
        start = time.perf_counter()
        c = apply_policy(copy.deepcopy(b), transcript(data))
        configs["C"].append(c)
        timings.append(
            dict(
                document=doc,
                engine=engine,
                page=m["page"],
                configuration="C",
                seconds=time.perf_counter() - start,
                error="",
            )
        )
        configs["D"].append(copy.deepcopy(c))
        start = time.perf_counter()
        err = ""
        try:
            payload = json.loads(Path(m["learned_boxes"]).read_text())
            if payload.get("error"):
                raise RuntimeError(payload["error"])
            learned = postprocess(
                payload["boxes"],
                [
                    w
                    for w in normalize_page(data)
                    if region[0] <= (w["box"][0] + w["box"][2]) / 2 <= region[2]
                    and region[1] <= (w["box"][1] + w["box"][3]) / 2 <= region[3]
                ],
                region,
                m["page"],
            )
            target = LOCAL / "learned_postprocess"
            target.mkdir(exist_ok=True)
            (target / f"{doc}-{engine}-{m['page']}.json").write_text(
                json.dumps(learned, ensure_ascii=False, default=lambda x: list(x))
            )
            e = bind(data, region, base, learned)
            e["learned_span_count"] = sum(
                len(x.get("row_nums", [])) > 1 or len(x.get("column_nums", [])) > 1
                for x in learned["cells"]
            )
            e["learned_grid_confidence"] = learned["confidence"]
            e = apply_policy(e, transcript(data))
        except Exception as exc:
            err = f"{type(exc).__name__}: {str(exc)[:180]}"
            # Explicit unresolved arm rather than silently treating geometry as learned.
            e = dict(
                document=doc,
                page=m["page"],
                region=region,
                table="",
                cells=[],
                orphans=[],
                lines=[],
                error=err,
            )
        configs["E"].append(e)
        timings.append(
            dict(
                document=doc,
                engine=engine,
                page=m["page"],
                configuration="E",
                seconds=time.perf_counter() - start,
                error=err,
            )
        )
    for config, grids in configs.items():
        t = time.perf_counter()
        if config == "D":
            link(grids)
        elif config != "E" or all("continued" in g for g in grids):
            link_continuations(grids)
        timings.append(
            dict(
                document=doc,
                engine=engine,
                page=0,
                configuration=config,
                seconds=time.perf_counter() - t,
                error="",
            )
        )
        for g in grids:
            g["configuration"] = config
            g["engine"] = engine
    for r in timings:
        r["peak_mib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20
    return configs, timings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["development", "heldout"], required=True)
    args = ap.parse_args()
    manifest = json.loads((LOCAL / "input_manifest.json").read_text())
    out = LOCAL / "predictions"
    out.mkdir(exist_ok=True)
    records = []
    docs = (
        ["agarwal", "nber_dev"]
        if args.stage == "development"
        else ["academic", "annual"]
    )
    for doc in docs:
        for engine in ("tess3", "rapid"):
            configs, timings = run_document(manifest, doc, engine)
            records.extend(timings)
            for config, grids in configs.items():
                (out / f"{doc}-{engine}-{config}.json").write_text(
                    json.dumps(grids, ensure_ascii=False)
                )
                print(
                    doc,
                    engine,
                    config,
                    len(grids),
                    sum(len(g["cells"]) for g in grids),
                    flush=True,
                )
    (LOCAL / f"timing-{args.stage}.json").write_text(json.dumps(records))


if __name__ == "__main__":
    main()
