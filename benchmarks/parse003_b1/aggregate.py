"""Produce public-safe aggregate counts; keep observations in local detail files."""

import csv, statistics
from pathlib import Path
from collections import defaultdict
from score import csvwrite, HERE, LOCAL


def rows(p):
    return list(csv.DictReader(p.open()))


def main():
    summaries = rows(HERE / "summary.csv")
    perf = rows(HERE / "performance.csv")
    details = rows(LOCAL / "detail.csv")
    groups = defaultdict(list)
    for r in summaries:
        if r["tag"] != "main":
            continue
        key = (
            r["engine"],
            r["source"],
            r["dpi"],
            r["rotation"],
            "primary" if int(r["page"]) in (32, 33, 40) else "upright",
            r["field"],
        )
        groups[key].append(r)
    result = []
    for k, rs in groups.items():
        engine, source, dpi, rot, group, field = k
        x = dict(zip(["engine", "source", "dpi", "rotation", "group", "field"], k))
        ps = [
            p
            for p in perf
            if p["tag"] == "main"
            and all(p[key] == x[key] for key in ("engine", "source", "dpi", "rotation"))
            and p["page"] in {r["page"] for r in rs}
        ]
        for a in [
            "total",
            "signed",
            "complete",
            "raw_exact",
            "stars",
            "star_applicable",
            "star_applicable_correct",
            "sign_preserved",
            "decimal_preserved",
            "decimal_position_correct",
            "predictions",
            "global_hit",
            "blank_ok",
            "blanks",
            "high_conf_wrong",
        ]:
            x[a] = sum(int(r.get(a, 0) or 0) for r in rs)
        x["precision"] = x["signed"] / x["predictions"] if x["predictions"] else None
        x["recall"] = x["signed"] / x["total"]
        x["f1"] = (
            2 * x["precision"] * x["recall"] / (x["precision"] + x["recall"])
            if x["precision"] and x["recall"]
            else 0
            if x["precision"] is not None
            else None
        )
        x["pages"] = len(ps)
        x["failed_pages"] = sum(bool(p["error"]) for p in ps)
        x["median_seconds"] = statistics.median(
            float(p["inference_seconds"]) for p in ps
        )
        x["max_rss_mib"] = max(
            max(float(p["peak_mib"]), float(p["child_peak_mib"] or 0)) for p in ps
        )
        result.append(x)
    csvwrite(HERE / "aggregate.csv", result)
    label_groups = defaultdict(list)
    for r in details:
        if r["kind"] == "label" and r["tag"] == "main":
            label_groups[
                tuple(r[k] for k in ["engine", "source", "dpi", "rotation", "field"])
            ].append(r)
    out = []
    for k, rs in label_groups.items():
        x = dict(zip(["engine", "source", "dpi", "rotation", "field"], k))
        x.update(
            total=len(rs),
            passed=sum(r["exact"] == "True" for r in rs),
            cer=sum(int(r["cer_edits"]) for r in rs)
            / sum(int(r["cer_length"]) for r in rs),
            wer=sum(int(r["wer_edits"]) for r in rs)
            / sum(int(r["wer_length"]) for r in rs),
        )
        out.append(x)
    csvwrite(HERE / "labels.csv", out)


if __name__ == "__main__":
    main()
