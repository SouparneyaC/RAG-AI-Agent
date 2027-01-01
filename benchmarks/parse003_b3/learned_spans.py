"""Run pinned Microsoft upstream postprocessing on cached structure detections."""

import importlib.machinery
import importlib.util
import json
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "local/upstream/tatr.txt"


def upstream():
    expected = (HERE / "upstream.sha256").read_text().split()[0]
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == expected
    loader = importlib.machinery.SourceFileLoader("tatr_postprocess", str(SOURCE))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def postprocess(boxes, words, region, page):
    mod = upstream()
    names = [
        "table",
        "table column",
        "table row",
        "table column header",
        "table projected row header",
        "table spanning cell",
    ]
    labels = {i: name for i, name in enumerate(names)}
    objects = [
        dict(label=names.index(x["label"]), score=x["confidence"], bbox=list(x["bbox"]))
        for x in boxes
        if x["label"] in names
    ]
    # The upstream implementation expects reading-order spans and the text key.
    tokens = [
        dict(bbox=w["box"], text=w["text"], span_num=i, line_num=i, block_num=0)
        for i, w in enumerate(words)
    ]
    table = dict(bbox=list(region), page_num=page, score=1.0)
    structures, cells, confidence = mod.objects_to_cells(
        table, objects, tokens, labels, {name: 0.5 for name in names}
    )
    return dict(structures=structures, cells=cells, confidence=confidence)
