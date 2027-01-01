"""Report independently measured results without rerunning or altering candidates."""

import csv
import hashlib
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from evaluate import refs_for, write

HERE = Path(__file__).resolve().parent
LOCAL = HERE / "local"
B2 = HERE.parent / "parse003_b2"


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    rows = read(HERE / "development_summary.csv") + read(HERE / "heldout_summary.csv")
    write(HERE / "aggregated.csv", rows)
    manifests = json.loads((LOCAL / "input_manifest.json").read_text())
    for m in manifests:
        path = Path(m["token_path"])
        assert digest(path) == m["sha256"]
        data = json.loads(path.read_text())
        assert digest(Path(data["path"])) == data["image_sha256"]
    performance = []
    for stage in ("development", "heldout"):
        for r in json.loads((LOCAL / f"timing-{stage}.json").read_text()):
            performance.append(dict(stage=stage, **r))
    write(HERE / "performance.csv", performance)
    groups = defaultdict(list)
    for r in performance:
        if r["page"]:
            groups[(r["stage"], r["configuration"])].append(r)
    summary = []
    for (stage, conf), g in sorted(groups.items()):
        seconds = [r["seconds"] for r in g]
        summary.append(
            dict(
                stage=stage,
                configuration=conf,
                images=len(g),
                median_incremental_seconds=statistics.median(seconds),
                min_incremental_seconds=min(seconds),
                max_incremental_seconds=max(seconds),
                peak_process_mib=max(r["peak_mib"] for r in g),
                failed=sum(bool(r["error"]) for r in g),
            )
        )
    write(HERE / "performance_summary.csv", summary)
    occurrences = []
    splits = []
    split = json.loads((B2 / "local/reference.json").read_text())["split_row"]
    for f in sorted((LOCAL / "predictions").glob("*.json")):
        doc, engine, conf = f.stem.split("-")
        grids = json.loads(f.read_text())
        refs = refs_for(doc)
        for kind in sorted({r["kind"] for r in refs}):
            if kind == "blank":
                continue
            hits = stats = total = stat_total = 0
            for page in sorted({r["page"] for r in refs if r["kind"] == kind}):
                expected = [r for r in refs if r["kind"] == kind and r["page"] == page]
                cells = [c for g in grids if g["page"] == page for c in g["cells"]]
                a = Counter(r["coefficient"] for r in expected)
                b = Counter(
                    c["coefficient"] for c in cells if c["coefficient"] is not None
                )
                x = Counter(
                    r["statistic"] for r in expected if r.get("statistic") is not None
                )
                y = Counter(
                    c["statistic"] for c in cells if c.get("statistic") is not None
                )
                hits += sum((a & b).values())
                total += sum(a.values())
                stats += sum((x & y).values())
                stat_total += sum(x.values())
            occurrences.append(
                dict(
                    document=doc,
                    engine=engine,
                    configuration=conf,
                    kind=kind,
                    coefficient_hits=hits,
                    total=total,
                    statistic_hits=stats,
                    statistic_total=stat_total,
                )
            )
        if doc == "agarwal":
            cells = [
                c
                for g in grids
                for c in g["cells"]
                if c["row"] == split["row"]
                and c["table"] == split["table"]
                and c["panel"] == split["panel"]
                and c["pages"][0] == split["first_page"]
            ]
            passed = sum(
                any(
                    c["model"] == m
                    and c["coefficient"] == v
                    and c["stars"] == a
                    and c["statistic"] == s
                    and c["pages"] == [split["first_page"], split["next_page"]]
                    for c in cells
                )
                for m, v, a, s in zip(
                    split["models"],
                    split["coefficients"],
                    split["stars"],
                    split["statistics"],
                )
            )
            splits.append(
                dict(
                    engine=engine,
                    configuration=conf,
                    passed=passed,
                    total=4,
                    verified_continuation_links=sum(
                        bool(g.get("continuation_evidence")) for g in grids
                    ),
                )
            )
    write(HERE / "occurrence.csv", occurrences)
    write(HERE / "split_rows.csv", splits)
    # Every configuration keeps the original denominator, including abstentions.
    groups = defaultdict(int)
    for r in rows:
        groups[(r["document"], r["engine"], r["configuration"])] += int(r["total"])
    assert len(groups) == 40
    for (doc, engine, conf), n in groups.items():
        assert n == len(refs_for(doc))
    print(
        "Verified",
        len(manifests),
        "token and image hashes and",
        len(groups),
        "complete configuration denominators.",
    )


if __name__ == "__main__":
    main()
