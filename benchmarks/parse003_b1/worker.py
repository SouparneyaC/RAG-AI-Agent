"""A local OCR worker. Writes private predictions only; no network document calls."""

import argparse, csv, hashlib, io, json, os, resource, subprocess, time, signal
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
LOCAL = HERE / "local"
os.environ.setdefault("OMP_THREAD_LIMIT", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("PADDLE_PDX_CACHE_HOME", str(LOCAL / "paddle-cache"))
os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")


def tess(path, psm):
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "out"
        # time -l measures the independent Tesseract child's high-water RSS.
        run = subprocess.run(
            [
                "/usr/bin/time",
                "-l",
                "tesseract",
                str(path),
                str(base),
                "-l",
                "eng",
                "--psm",
                str(psm),
                "tsv",
            ],
            capture_output=True,
            text=True,
            timeout=180,
        )
        if run.returncode:
            raise RuntimeError(run.stderr[-1000:])
        rss = next(
            (
                int(l.split()[0]) / 2**20
                for l in run.stderr.splitlines()
                if "maximum resident set size" in l
            ),
            None,
        )
        words = []
        for r in csv.DictReader(
            io.StringIO(base.with_suffix(".tsv").read_text()), delimiter="\t"
        ):
            if not r["text"].strip():
                continue
            x, y, w, h = map(int, [r["left"], r["top"], r["width"], r["height"]])
            words.append(
                dict(
                    text=r["text"],
                    confidence=float(r["conf"]) / 100,
                    box=[x, y, x + w, y + h],
                )
            )
        return words, rss


def polygon(text, score, box):
    a = np.asarray(box).reshape(-1, 2)
    return dict(
        text=str(text),
        confidence=float(score),
        box=[
            float(a[:, 0].min()),
            float(a[:, 1].min()),
            float(a[:, 0].max()),
            float(a[:, 1].max()),
        ],
    )


def make(engine):
    if engine.startswith("tess"):
        return lambda path: tess(path, int(engine[4:]))
    if engine.startswith("rapid"):
        from rapidocr import RapidOCR
        from rapidocr.main import flatten_word_results

        ocr = RapidOCR(
            params={
                "Global.use_cls": engine == "rapid_auto",
                "Global.max_side_len": 4096,
                "Det.limit_side_len": 4096,
                "Det.limit_type": "max",
                "EngineConfig.onnxruntime.intra_op_num_threads": 4,
                "EngineConfig.onnxruntime.inter_op_num_threads": 1,
                "Global.return_word_box": True,
            }
        )

        def run(path):
            r = ocr(str(path), return_word_box=True)
            flat = flatten_word_results(r.word_results)
            if flat:
                # word tuple is (text, score, polygon)
                return [polygon(t, s, b) for t, s, b in flat], None
            if r.boxes is None:
                return [], None
            return [
                polygon(t, s, b) for t, s, b in zip(r.txts, r.scores, r.boxes)
            ], None

        return run
    from paddleocr import PaddleOCR

    ocr = PaddleOCR(
        device="cpu",
        use_doc_orientation_classify=engine == "paddle_auto",
        use_doc_unwarping=False,
        use_textline_orientation=False,
        enable_mkldnn=False,
        cpu_threads=4,
        text_detection_model_name="PP-OCRv5_mobile_det",
        text_recognition_model_name="en_PP-OCRv5_mobile_rec",
        text_det_limit_side_len=4096,
        text_det_limit_type="max",
    )

    def run(path):
        r = ocr.predict(str(path))[0].json["res"]
        words = [
            polygon(t, s, b)
            for t, s, b in zip(r["rec_texts"], r["rec_scores"], r["rec_polys"])
        ]
        if engine == "paddle_auto":
            angle = r.get("doc_preprocessor_res", {}).get("angle")
            for word in words:
                word["internal_angle"] = angle
        return words, None

    return run


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("engine")
    ap.add_argument("--one")
    ap.add_argument("--warm", type=int, default=1)
    ap.add_argument("--tag", default="main")
    args = ap.parse_args()
    # Model construction and lazy first use on synthetic image measured separately.
    start = time.perf_counter()
    model = make(args.engine)
    init = time.perf_counter() - start
    start = time.perf_counter()
    model(LOCAL / "synthetic.png")
    lazy = time.perf_counter() - start
    print("MODEL", args.engine, init, lazy, flush=True)
    manifest = json.loads((LOCAL / "images.json").read_text())
    if args.one:
        manifest = [r for r in manifest if r["path"] == args.one]
    elif args.engine in ("tess1", "rapid_auto", "paddle_auto"):
        manifest = [
            r
            for r in manifest
            if r["page"] in [32, 33, 40]
            and r["dpi"] == 300
            and r["rotation"] == 0
            and r["source"] == "render"
        ]
    if args.engine == "paddle" and not args.one:
        manifest = [
            r
            for r in manifest
            if r["page"] == 32
            or r["page"] not in (32, 33, 40)
            or (r["dpi"] == 300 and r["rotation"] == 90 and r["source"] == "render")
        ]
    if args.engine == "paddle_auto" and not args.one:
        manifest = [r for r in manifest if r["page"] == 32]
    out = LOCAL / "results"
    out.mkdir(exist_ok=True)

    def timed_out(signum, frame):
        raise TimeoutError("Image inference exceeded 180 seconds")

    signal.signal(signal.SIGALRM, timed_out)
    for row in manifest:
        for repeat in range(args.warm):
            name = f"{args.engine}-{Path(row['path']).stem}-{args.tag}-{repeat}"
            target = out / (name + ".json")
            if target.exists():
                continue
            start = time.perf_counter()
            try:
                signal.alarm(180)
                words, child = model(HERE / row["path"])
                error = ""
            except Exception as e:
                words = []
                child = None
                error = f"{type(e).__name__}: {str(e)[:300]}"
            finally:
                signal.alarm(0)
            elapsed = time.perf_counter() - start
            rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20
            result = dict(
                **row,
                engine=args.engine,
                tag=args.tag,
                repeat=repeat,
                init_seconds=init,
                lazy_seconds=lazy,
                inference_seconds=elapsed,
                peak_mib=rss,
                child_peak_mib=child,
                error=error,
                words=words,
            )
            target.write_text(json.dumps(result, ensure_ascii=False))
            print(name, len(words), round(elapsed, 2), error, flush=True)


if __name__ == "__main__":
    main()
