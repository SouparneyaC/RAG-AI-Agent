"""Projection of authorized visual outer regions; cache new fixed OCR inputs only."""

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
B2 = HERE.parent / "parse003_b2"
B1 = HERE.parent / "parse003_b1"
LOCAL = HERE / "local"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--heldout", action="store_true")
    args = ap.parse_args()
    b2manifest = json.loads((B2 / "local/input_manifest.json").read_text())
    bounds = json.loads((B2 / "local/region_inputs.json").read_text())
    out = []
    for m in b2manifest:
        if m["condition"] != "diagnostic":
            continue
        source = B2 / m["token_file"]
        assert sha(source) == m["sha256"]
        data = json.loads(source.read_text())
        assert sha(Path(data["path"])) == m["image_sha256"]
        region = bounds[f"{m['document']}-{m['page']}-diagnostic"][0]
        out.append(
            dict(
                document="nber_dev" if m["document"] == "heldout" else "agarwal",
                page=m["page"],
                engine=m["engine"],
                region=region,
                token_path=str(source.resolve()),
                sha256=sha(source),
                learned_boxes=str(
                    (
                        B2
                        / "local/learned"
                        / f"structure-{m['document']}-{m['page']}-diagnostic-main-0.json"
                    ).resolve()
                ),
            )
        )
    if args.heldout:
        sys.path.insert(0, str(B1))
        from worker import make

        ref = json.loads((LOCAL / "heldout_reference.json").read_text())
        inputs = LOCAL / "inputs"
        inputs.mkdir(exist_ok=True)
        for engine, dpi in [("tess3", 300), ("rapid", 150)]:
            model = make(engine)
            for doc, d in ref["documents"].items():
                pdf = Path(d["path"])
                assert sha(pdf) == d["sha256"]
                for p, region in d["pages"].items():
                    name = f"{doc}-p{p}-{engine}"
                    image = inputs / f"{name}.png"
                    target = inputs / f"{name}.json"
                    if not target.exists():
                        t = time.perf_counter()
                        subprocess.run(
                            [
                                "pdftoppm",
                                "-f",
                                p,
                                "-l",
                                p,
                                "-r",
                                str(dpi),
                                "-singlefile",
                                "-png",
                                str(pdf),
                                str(image.with_suffix("")),
                            ],
                            check=True,
                            timeout=90,
                        )
                        rendering = time.perf_counter() - t
                        if region["rotation"]:
                            Image.open(image).rotate(
                                -region["rotation"], expand=True
                            ).save(image)
                        t = time.perf_counter()
                        words, rss = model(image)
                        data = dict(
                            document=doc,
                            document_sha256=d["sha256"],
                            page=int(p),
                            engine=engine,
                            dpi=dpi,
                            rotation=region["rotation"],
                            size=list(Image.open(image).size),
                            path=str(image.resolve()),
                            words=words,
                            inference_seconds=time.perf_counter() - t,
                            render_seconds=rendering,
                            peak_mib=rss,
                            image_sha256=sha(image),
                        )
                        target.write_text(json.dumps(data, ensure_ascii=False))
                    out.append(
                        dict(
                            document=doc,
                            page=int(p),
                            engine=engine,
                            region=region["bbox"],
                            token_path=str(target.resolve()),
                            sha256=sha(target),
                            learned_boxes=str(
                                (inputs / f"{doc}-p{p}-learned.json").resolve()
                            ),
                        )
                    )
                    print(doc, p, engine, flush=True)
    target = LOCAL / "input_manifest.json"
    target.write_text(json.dumps(out, indent=2))
    (HERE / "input_manifest.sha256").write_text(
        f"{sha(target)}  {target.relative_to(HERE.parent.parent)}\n"
    )


if __name__ == "__main__":
    main()
