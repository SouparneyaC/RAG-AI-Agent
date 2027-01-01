"""Create local overlays for visual review of recognition failures."""

from pathlib import Path
import json
from PIL import Image, ImageDraw
from score import HERE, LOCAL, canonical_box, assign, check_ref, describe, ordered


def main():
    ref = check_ref()
    out = LOCAL / "diagnostics"
    out.mkdir(exist_ok=True)
    for name in [
        "tess3-p32-150-90-main-0",
        "tess3-p32-300-90-main-0",
        "rapid-p32-300-0-main-0",
        "rapid-p32-150-90-main-0",
        "paddle-p32-300-90-main-0",
    ]:
        f = LOCAL / "results" / f"{name}.json"
        if not f.exists():
            continue
        r = json.loads(f.read_text())
        im = Image.open(HERE / r["path"]).convert("RGB")
        im = im.rotate(-(90 - r["rotation"]), expand=True)
        im.thumbnail((1689, 1120))
        w, h = im.size
        d = ImageDraw.Draw(im)
        words = r["words"]
        for word in words:
            word["canonical"] = canonical_box(
                word["box"], r["size"], r["page"], r["rotation"], r["source"]
            )
        rs = [
            x
            for x in ref["refs"]
            if x["page"] == r["page"] and x["kind"] in ("rotated", "table")
        ]
        a = assign(words, rs)
        for x in rs:
            obs = " ".join(z["text"] for z in ordered(a[x["id"]]))
            passed = describe(x["text"], obs, x["field"])["exact"]
            x0, y0, x1, y1 = x["bbox"]
            d.rectangle(
                [x0 * w, y0 * h, x1 * w, y1 * h],
                outline="#00aa00" if passed else "#e40000",
                width=2,
            )
        for word in words:
            x0, y0, x1, y1 = word["canonical"]
            d.rectangle([x0 * w, y0 * h, x1 * w, y1 * h], outline="#3399ff", width=1)
        im.save(out / f"{name}.png")


if __name__ == "__main__":
    main()
