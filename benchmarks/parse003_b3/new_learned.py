"""Use unchanged cached B2 TATR structure model on newly frozen held-out crops."""

import hashlib
import json
import sys
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
B2 = HERE.parent / "parse003_b2"
sys.path.insert(0, str(B2))
from learned import load, infer


def main():
    records = json.loads((HERE / "local/input_manifest.json").read_text())
    processor, model, init = load("structure")
    for m in records:
        if m["document"] not in ("academic", "annual") or m["engine"] != "tess3":
            continue
        path = Path(m["token_path"])
        assert hashlib.sha256(path.read_bytes()).hexdigest() == m["sha256"]
        data = json.loads(path.read_text())
        img = Image.open(data["path"]).convert("RGB")
        W, H = img.size
        region = m["region"]
        crop = tuple(round(v * (W if i % 2 == 0 else H)) for i, v in enumerate(region))
        error = ""
        try:
            boxes, seconds = infer(img.crop(crop), processor, model)
        except Exception as exc:
            boxes = []
            seconds = 0
            error = f"{type(exc).__name__}: {str(exc)[:180]}"
        for box in boxes:
            x0, y0, x1, y1 = box["bbox"]
            box["bbox"] = [
                (x0 + crop[0]) / W,
                (y0 + crop[1]) / H,
                (x1 + crop[0]) / W,
                (y1 + crop[1]) / H,
            ]
        Path(m["learned_boxes"]).write_text(
            json.dumps(
                dict(boxes=boxes, seconds=seconds, init_seconds=init, error=error)
            )
        )
        print(m["document"], m["page"], len(boxes), error, flush=True)


if __name__ == "__main__":
    main()
