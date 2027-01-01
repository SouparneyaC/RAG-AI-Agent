"""Render local images and extract native raster. Run with project Python."""

import hashlib, json, subprocess, time
from pathlib import Path
from PIL import Image, ImageDraw
from pypdf import PdfReader
from llama_index.readers.file import PDFReader
from pdf_extraction import extract_pages
import sys

HERE = Path(__file__).resolve().parent
LOCAL = HERE / "local"
pdf = Path(sys.argv[1])
ref = json.loads((LOCAL / "reference.json").read_text())
assert hashlib.sha256(pdf.read_bytes()).hexdigest() == ref["pdf_sha256"]
pages = ref["physical_pages"]
primary = {32, 33, 40}
images = LOCAL / "images"
images.mkdir(exist_ok=True)
r = PdfReader(pdf)
manifest = []
for p in pages:
    for dpi in [150, 200, 300, 400] if p in primary else [300]:
        start = time.perf_counter()
        base = images / f"p{p}-{dpi}"
        subprocess.run(
            [
                "pdftoppm",
                "-f",
                str(p),
                "-l",
                str(p),
                "-r",
                str(dpi),
                "-singlefile",
                "-png",
                str(pdf),
                str(base),
            ],
            check=True,
        )
        elapsed = time.perf_counter() - start
        im = Image.open(base.with_suffix(".png")).convert("RGB")
        for rot in (
            [0, 90, 270]
            if p in primary and dpi == 300
            else [90]
            if p in primary
            else [0]
        ):
            out = images / f"p{p}-{dpi}-{rot}.png"
            im.rotate(-rot, expand=True).save(out)
            manifest.append(
                dict(
                    page=p,
                    dpi=dpi,
                    rotation=rot,
                    path=str(out.relative_to(HERE)),
                    size=list(Image.open(out).size),
                    render_seconds=elapsed,
                    source="render",
                )
            )
    if p in primary:
        start = time.perf_counter()
        # Poppler decodes JBIG2 natively without needing a separate jbig2dec binary.
        native_base = images / f"p{p}-embedded"
        subprocess.run(
            [
                "pdfimages",
                "-f",
                str(p),
                "-l",
                str(p),
                "-png",
                str(pdf),
                str(native_base),
            ],
            check=True,
        )
        native = Image.open(next(images.glob(f"p{p}-embedded-*.png"))).convert("RGB")
        out = images / f"p{p}-native-90.png"
        native.rotate(-90, expand=True).save(out)
        manifest.append(
            dict(
                page=p,
                dpi=600,
                rotation=90,
                path=str(out.relative_to(HERE)),
                size=list(Image.open(out).size),
                render_seconds=time.perf_counter() - start,
                source="native",
            )
        )
(LOCAL / "images.json").write_text(json.dumps(manifest, indent=2))
# Legacy native text has no trustworthy cell geometry in existing readers; retain
# page text for occurrence-count comparator, not synthetic boxes.
legacy = PDFReader().load_data(file=pdf)
auto = list(extract_pages(pdf))
out = {}
for p in pages:
    out[str(p)] = {
        "legacy": legacy[p - 1].text,
        "layout": r.pages[p - 1].extract_text(extraction_mode="layout"),
        "automatic": auto[p - 1].text,
    }
(LOCAL / "baseline.json").write_text(json.dumps(out))
im = Image.new("RGB", (600, 120), "white")
ImageDraw.Draw(im).text((30, 30), "Synthetic OCR 123.45", fill="black")
im.save(LOCAL / "synthetic.png")
