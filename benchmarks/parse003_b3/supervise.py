"""Bound process tree memory and wall time; preserve interrupted attempts."""

import argparse, json, subprocess, time, sys
from pathlib import Path
import psutil

HERE = Path(__file__).resolve().parent
LOCAL = HERE / "local"


def run(label, command, timeout=1800):
    start = time.monotonic()
    peak = 0
    reason = ""
    with (LOCAL / f"{label}.log").open("w") as log:
        proc = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
        while proc.poll() is None:
            try:
                p = psutil.Process(proc.pid)
                tree = [p, *p.children(recursive=True)]
                peak = max(
                    peak,
                    sum(x.memory_info().rss for x in tree if x.is_running()) / 2**20,
                )
                if peak > 5.5 * 1024 or time.monotonic() - start > timeout:
                    reason = "memory limit" if peak > 5.5 * 1024 else "timeout"
                    for x in reversed(tree):
                        try:
                            x.kill()
                        except psutil.NoSuchProcess:
                            pass
                    break
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
            time.sleep(0.3)
        code = proc.wait()
    row = dict(
        label=label,
        exit=code,
        reason=reason,
        tree_peak_mib=peak,
        seconds=time.monotonic() - start,
    )
    with (LOCAL / "status.jsonl").open("a") as f:
        f.write(json.dumps(row) + "\n")
    print(row, flush=True)
    return code


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("label")
    ap.add_argument("command", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    sys.exit(run(a.label, a.command))
