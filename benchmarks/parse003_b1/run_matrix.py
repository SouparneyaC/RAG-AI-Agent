"""Run engines in isolated subprocesses, sequentially, with local limits."""

import argparse, csv, json, subprocess, sys, time
from pathlib import Path
import psutil

HERE = Path(__file__).resolve().parent
LOCAL = HERE / "local"
ENGINES = ("tess3", "tess6", "tess1", "rapid", "rapid_auto", "paddle", "paddle_auto")


def run(engine, args, label, timeout):
    env = "paddle" if engine.startswith("paddle") else "rapid"
    cmd = [
        str(HERE / f".venv-{env}/bin/python"),
        str(HERE / "worker.py"),
        engine,
        *args,
    ]
    log = LOCAL / (label + ".log")
    with log.open("w") as f:
        proc = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT)
        start = time.monotonic()
        peak = 0
        reason = ""
        while proc.poll() is None:
            try:
                p = psutil.Process(proc.pid)
                family = [p, *p.children(recursive=True)]
                rss = sum(x.memory_info().rss for x in family if x.is_running())
                peak = max(peak, rss)
                if rss > 5.5 * 2**30 or time.monotonic() - start > timeout:
                    reason = "memory limit" if rss > 5.5 * 2**30 else "process timeout"
                    for child in reversed(family):
                        try:
                            child.kill()
                        except psutil.NoSuchProcess:
                            pass
                    break
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
            time.sleep(0.4)
        code = proc.wait()
    with (LOCAL / "supervisor.jsonl").open("a") as f:
        f.write(
            json.dumps(
                dict(
                    engine=engine,
                    label=label,
                    exit=code,
                    reason=reason,
                    process_tree_peak_mib=peak / 2**20,
                    seconds=time.monotonic() - start,
                )
            )
            + "\n"
        )
    print(label, code, reason, flush=True)


def repeats():
    rows = list(csv.DictReader((HERE / "aggregate.csv").open()))
    imgs = json.loads((LOCAL / "images.json").read_text())
    # Select best *rendered*, manually corrected configuration per recognition
    # family for performance profiling only; no acceptance threshold tuning.
    choices = {}
    for family in ["tess", "rapid", "paddle"]:
        configs = {}
        for r in rows:
            if (
                r["group"] != "primary"
                or r["rotation"] != "90"
                or r["source"] != "render"
                or r["pages"] != "3"
            ):
                continue
            if (family == "tess" and r["engine"] not in ("tess3", "tess6")) or (
                family != "tess" and r["engine"] != family
            ):
                continue
            if r["failed_pages"] != "0":
                continue
            key = (r["engine"], int(r["dpi"]))
            configs.setdefault(key, []).append(r)
        good = [(k, v) for k, v in configs.items() if len(v) == 2]
        if not good:
            continue
        (engine, dpi), _ = max(
            good,
            key=lambda kv: (
                sum(int(r["signed"]) for r in kv[1]),
                sum(int(r["complete"]) for r in kv[1]),
                -sum(float(r["median_seconds"]) for r in kv[1]),
            ),
        )
        img = next(
            x["path"]
            for x in imgs
            if x["page"] == 32
            and x["dpi"] == dpi
            and x["rotation"] == 90
            and x["source"] == "render"
        )
        choices[family] = dict(engine=engine, dpi=dpi, image=img)
    (HERE / "profile_choices.json").write_text(json.dumps(choices, indent=2) + "\n")
    for c in choices.values():
        engine = c["engine"]
        img = c["image"]
        for i in range(3):
            run(engine, ["--one", img, "--tag", f"cold{i}"], engine + f"-cold{i}", 240)
        run(
            engine,
            ["--one", img, "--tag", "warm", "--warm", "3"],
            engine + "-warm",
            600,
        )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["main", "repeat"])
    args = ap.parse_args()
    if args.phase == "main":
        for e in ENGINES:
            run(e, [], e, 2700)
    else:
        repeats()
