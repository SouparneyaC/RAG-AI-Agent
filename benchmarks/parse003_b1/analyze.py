"""Aggregate mathematical probes, failures, and independent repeat profiles."""

import csv, json, hashlib, statistics
from pathlib import Path
from collections import defaultdict
from score import HERE, LOCAL, csvwrite, check_ref


def read(p):
    return list(csv.DictReader(p.open()))


def main():
    check_ref()
    rs = read(LOCAL / "math.csv")
    groups = defaultdict(list)
    for r in rs:
        if r["tag"] in ("main", "baseline"):
            groups[(r["engine"], r["kind"])].append(r)
    rows = []
    for (engine, kind), g in groups.items():
        n = sum(int(r["denominator"]) for r in g) if kind == "greek" else len(g)
        hits = (
            sum(int(r["pass"]) for r in g)
            if kind == "greek"
            else sum(r["pass"] == "True" for r in g)
        )
        rows.append(dict(engine=engine, kind=kind, passed=hits, total=n))
    csvwrite(HERE / "math_summary.csv", rows)
    detail = read(LOCAL / "detail.csv")
    csvwrite(LOCAL / "failures.csv", [r for r in detail if r["exact"] == "False"])
    failure_groups = defaultdict(list)
    for r in detail:
        if (
            r["tag"] == "main"
            and r["field"] in ("coefficient", "statistic")
            and r["expected"]
        ):
            key = (
                r["engine"],
                r["source"],
                r["dpi"],
                r["rotation"],
                "primary" if int(r["page"]) in (32, 33, 40) else "upright",
                r["field"],
            )
            failure_groups[key].append(r)
    failures = []
    for key, g in sorted(failure_groups.items()):
        counts = dict(
            zip(("engine", "source", "dpi", "rotation", "group", "field"), key)
        )
        negatives = [r for r in g if r["expected"].lstrip("(").startswith("-")]
        counts.update(
            total=len(g),
            negative_total=len(negatives),
            negative_preserved=sum(
                r["observed_number"].startswith("-") for r in negatives
            ),
            missing=sum(not r["observed_number"] for r in g),
            sign_errors=sum(
                bool(r["observed_number"]) and r["sign"] == "False" for r in g
            ),
            decimal_errors=sum(
                bool(r["observed_number"]) and r["decimal_position"] == "False"
                for r in g
            ),
            incorrect_numbers=sum(
                bool(r["observed_number"]) and r["numeric"] == "False" for r in g
            ),
        )
        failures.append(counts)
    csvwrite(HERE / "failure_counts.csv", failures)
    baseline = {
        (r["page"], r["id"]): r
        for r in rs
        if r["engine"] == "automatic" and r["kind"] != "greek"
    }
    regressions = []
    for r in rs:
        if (
            r["tag"] == "main"
            and r["kind"] != "greek"
            and (r["page"], r["id"]) in baseline
        ):
            old = baseline[(r["page"], r["id"])]
            if old["pass"] == "True" and r["pass"] == "False":
                regressions.append(
                    dict(engine=r["engine"], page=r["page"], id=r["id"], kind=r["kind"])
                )
    csvwrite(HERE / "math_regressions.csv", regressions)
    perf = read(HERE / "performance.csv")
    groups = defaultdict(list)
    for r in perf:
        if r["tag"] == "warm" or r["tag"].startswith("cold"):
            groups[
                (r["engine"], "cold" if r["tag"].startswith("cold") else "warm")
            ].append(r)
    profiles = []
    for (engine, phase), g in groups.items():
        row = dict(
            engine=engine,
            phase=phase,
            runs=len(g),
            errors=sum(bool(r["error"]) for r in g),
        )
        for key in [
            "init_seconds",
            "lazy_seconds",
            "inference_seconds",
            "peak_mib",
            "child_peak_mib",
        ]:
            v = [float(r[key]) for r in g if r[key] != ""]
            if v:
                row.update(
                    {
                        f"{key}_median": statistics.median(v),
                        f"{key}_min": min(v),
                        f"{key}_max": max(v),
                    }
                )
        row["median_init_plus_inference"] = statistics.median(
            float(r["init_seconds"])
            + float(r["lazy_seconds"])
            + float(r["inference_seconds"])
            for r in g
        )
        objs = [
            json.loads(f.read_text())
            for f in (LOCAL / "results").glob(f"{engine}-*.json")
        ]
        objs = [
            r
            for r in objs
            if (r["tag"] == "warm" if phase == "warm" else r["tag"].startswith("cold"))
        ]
        hashes = sorted(
            {
                hashlib.sha256(
                    json.dumps(r["words"], sort_keys=True, ensure_ascii=False).encode()
                ).hexdigest()
                for r in objs
            }
        )
        row["distinct_prediction_hashes"] = len(hashes)
        row["prediction_hashes"] = " ".join(hashes)
        run_details = [
            r
            for r in detail
            if r["engine"] == engine
            and (r["tag"] == "warm" if phase == "warm" else r["tag"].startswith("cold"))
            and r["field"] in ("coefficient", "statistic")
            and r["expected"]
        ]
        for field in ("coefficient", "statistic"):
            selected = [r for r in run_details if r["field"] == field]
            row[field + "_exact"] = sum(r["exact"] == "True" for r in selected)
            row[field + "_total"] = len(selected)
        text_hashes = {
            hashlib.sha256(
                json.dumps([w["text"] for w in r["words"]], ensure_ascii=False).encode()
            ).hexdigest()
            for r in objs
        }
        row["distinct_text_hashes"] = len(text_hashes)
        profiles.append(row)
    csvwrite(HERE / "profile.csv", profiles)
    status = []
    initial = LOCAL / "matrix_status.txt"
    if initial.exists():
        for line in initial.read_text().splitlines():
            engine, exit_code = line.split()
            code = int(exit_code.split("=")[1])
            status.append(
                dict(
                    engine=engine,
                    label="initial-" + engine,
                    exit=code,
                    reason="runtime reduction after two controls"
                    if engine == "paddle" and code == 143
                    else "",
                )
            )
    supervisor = LOCAL / "supervisor.jsonl"
    if supervisor.exists():
        status.extend(json.loads(line) for line in supervisor.read_text().splitlines())
    csvwrite(HERE / "run_status.csv", status)
    check_ref()


if __name__ == "__main__":
    main()
