"""Render frozen visual scopes and create one fixed Tesseract input per page."""

import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
LOCAL = HERE / "local"
B1 = HERE.parent / "parse003_b1"
sys.path.insert(0, str(B1))
from worker import make


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    reference = LOCAL / "heldout_reference.json"
    assert sha(reference) == (HERE / "heldout_reference.sha256").read_text().split()[0]
    ref = json.loads(reference.read_text())
    pdf = Path(ref["path"])
    assert sha(pdf) == ref["pdf_sha256"]
    out = LOCAL / "inputs"
    out.mkdir(exist_ok=True)
    model = make("tess3")
    manifest = []
    for page, region in sorted(ref["regions"].items(), key=lambda x: int(x[0])):
        target = out / f"p{page}.json"
        image = out / f"p{page}.png"
        if target.exists():
            raise RuntimeError(
                "Held-out OCR already generated; preserve the frozen run"
            )
        start = time.perf_counter()
        subprocess.run(
            [
                "pdftoppm",
                "-f",
                page,
                "-l",
                page,
                "-r",
                "300",
                "-singlefile",
                "-png",
                str(pdf),
                str(image.with_suffix("")),
            ],
            check=True,
            timeout=90,
        )
        render = time.perf_counter() - start
        t = time.perf_counter()
        words, rss = model(image)
        data = dict(
            document=ref["document"],
            document_sha256=ref["pdf_sha256"],
            page=int(page),
            rotation=0,
            engine="tess3",
            dpi=300,
            size=list(Image.open(image).size),
            path=str(image.resolve()),
            image_sha256=sha(image),
            words=words,
            inference_seconds=time.perf_counter() - t,
            render_seconds=render,
            peak_mib=rss,
        )
        target.write_text(json.dumps(data, ensure_ascii=False))
        manifest.append(
            dict(
                document=ref["document"],
                page=int(page),
                engine="tess3",
                region=region,
                token_path=str(target.resolve()),
                sha256=sha(target),
            )
        )
        print(page, len(words), flush=True)
    f = LOCAL / "input_manifest.json"
    f.write_text(json.dumps(manifest, indent=2))
    (HERE / "heldout_input_manifest.sha256").write_text(
        f"{sha(f)}  {f.relative_to(HERE.parent.parent)}\n"
    )


if __name__ == "__main__":
    main()
