"""Preserve individual old-check outcomes for all context serialization arms."""

import json
from pathlib import Path
from serialize import emit, STYLES, original, splitter, write

HERE = Path(__file__).resolve().parent
LOCAL = HERE / "local"
B2 = HERE.parent / "parse003_b2"


def main():
    baseline = json.loads((B2 / "local/baseline.json").read_text())
    refs = original.frozen_reference()["cases"]
    rows = []
    for engine in ("tess3", "rapid"):
        grids = json.loads(
            (LOCAL / "predictions" / f"agarwal-{engine}-D.json").read_text()
        )
        for style in STYLES:
            raw = {g["page"]: emit(g, style)[0] for g in grids}
            chunks = {
                p: [c for u in units if u.strip() for c in splitter.split_text(u)]
                for p, units in raw.items()
            }
            for stage, by_page in (("raw", raw), ("chunks", chunks)):
                old = [
                    [p["text"]] if stage == "raw" else p["chunks"]
                    for p in baseline["pages"]
                ]
                new = [
                    by_page.get(p["page"], old[i])
                    for i, p in enumerate(baseline["pages"])
                ]
                for r in refs:
                    before = original.score_case(r, old)["complete"]
                    after = original.score_case(r, new)["complete"]
                    rows.append(
                        dict(
                            engine=engine,
                            style=style,
                            stage=stage,
                            id=r["id"],
                            kind=r["kind"],
                            baseline_pass=before,
                            passed=after,
                            regression=before and not after,
                        )
                    )
    write(HERE / "original_checks.csv", rows)


if __name__ == "__main__":
    main()
