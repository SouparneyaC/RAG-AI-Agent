"""Frozen annotation scorer for OCR recognition, independent of table reconstruction."""

import csv, hashlib, json, re, unicodedata, statistics
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCAL = HERE / "local"
NUM = re.compile(r"(?<![\d.+\-])[-+]?\d+\.\d+(?![\d.])")
COEF = re.compile(r"^([-+]?\d+\.\d+)(\*{0,3})$")
STAT = re.compile(r"^\(([-+]?\d+\.\d+)\)$")


def normalize(s):
    return "".join(
        unicodedata.normalize("NFKC", s)
        .translate(
            str.maketrans(
                {"−": "-", "–": "-", "—": "-", "∗": "*", "⋆": "*", "’": "'", "…": "..."}
            )
        )
        .split()
    )


def rotate_point(x, y, clockwise):
    return {0: (x, y), 90: (1 - y, x), 180: (1 - x, 1 - y), 270: (y, 1 - x)}[
        clockwise % 360
    ]


def canonical_box(box, size, page, rotation, source):
    w, h = size
    x0, y0, x1, y1 = box
    angle = (90 if page in (32, 33, 40) else 0) - rotation
    points = [rotate_point(x / w, y / h, angle) for x in (x0, x1) for y in (y0, y1)]
    if source == "native":
        points = [(40 / 760 + x * 720 / 760, y) for x, y in points]
    return [
        min(x for x, y in points),
        min(y for x, y in points),
        max(x for x, y in points),
        max(y for x, y in points),
    ]


def intersection(a, b):
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(
        0, min(a[3], b[3]) - max(a[1], b[1])
    )


def assign(words, refs):
    """One box is assigned once; large crossing boxes remain unlocalized."""
    assigned = defaultdict(list)
    for w in words:
        a = w["canonical"]
        area = (a[2] - a[0]) * (a[3] - a[1])
        if area <= 0:
            continue
        cx = (a[0] + a[2]) / 2
        cy = (a[1] + a[3]) / 2
        candidates = [
            (intersection(a, r["bbox"]) / area, r["id"])
            for r in refs
            if r["bbox"][0] <= cx <= r["bbox"][2] and r["bbox"][1] <= cy <= r["bbox"][3]
        ]
        if candidates:
            overlap, k = max(candidates)
            if overlap >= 0.55:
                assigned[k].append(w)
    return assigned


def ordered(words):
    # OCR order is retained for line-based output; spatial rows for a local region.
    return sorted(
        words,
        key=lambda w: (
            round((w["canonical"][1] + w["canonical"][3]) / 2 / 0.008),
            w["canonical"][0],
        ),
    )


def describe(expected, observed, field):
    e, o = normalize(expected), normalize(observed)
    if not e:
        return dict(exact=not o, error="blank" if not o else "spurious in blank")
    regex = COEF if field == "coefficient" else STAT
    em, om = regex.fullmatch(e), regex.fullmatch(o)
    v = NUM.search(o)
    number = v.group() if v else ""
    ev = NUM.search(e).group()
    equal = number == ev
    sign = bool(number) and number.startswith("-") == ev.startswith("-")
    digits = bool(number) and number.lstrip("+-").replace(".", "").lstrip(
        "0"
    ) == ev.lstrip("+-").replace(".", "").lstrip("0")
    decimal = digits and number.lstrip("+-") == ev.lstrip("+-")
    decimal_position = bool(number) and tuple(
        map(len, number.lstrip("+-").split("."))
    ) == tuple(map(len, ev.lstrip("+-").split(".")))
    stars = field == "coefficient" and bool(om) and om[2] == em[2]
    errors = []
    if not o:
        errors.append("missing")
    elif not number:
        errors.append("unrecognized")
    else:
        if not sign:
            errors.append("sign")
        if digits and not decimal:
            errors.append("decimal displacement")
        if not digits:
            errors.append("digit substitution or missing digits")
        if field == "coefficient" and not stars:
            errors.append("stars or malformed token")
        if field == "statistic" and not om:
            errors.append("parentheses or malformed token")
        if not errors and e != o:
            errors.append("other")
    return dict(
        exact=e == o,
        numeric=equal,
        sign=sign,
        decimal=decimal,
        decimal_position=decimal_position,
        stars=stars,
        observed_number=number,
        error="; ".join(errors),
    )


def multiset(expected, text, field=None):
    """Page-level signed numeric recall, counts each detected occurrence once."""
    clean = normalize_keep_spaces(text)
    stat_matches = re.findall(r"\(\s*(" + NUM.pattern + r")\s*\)", clean)
    if field == "statistic":
        n = Counter(stat_matches)
    elif field == "coefficient":
        n = Counter(NUM.findall(re.sub(r"\(\s*" + NUM.pattern + r"\s*\)", " ", clean)))
    else:
        n = Counter(NUM.findall(clean))
    e = Counter(expected)
    return sum((n & e).values()), sum(e.values())


def normalize_keep_spaces(s):
    return (
        unicodedata.normalize("NFKC", s)
        .replace("−", "-")
        .replace("–", "-")
        .replace("—", "-")
        .replace("∗", "*")
    )


def distance(a, b):
    previous = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        current = [i]
        for j, y in enumerate(b, 1):
            current.append(
                min(current[-1] + 1, previous[j] + 1, previous[j - 1] + (x != y))
            )
        previous = current
    return previous[-1]


def check_ref():
    raw = (LOCAL / "reference.json").read_bytes()
    assert (
        hashlib.sha256(raw).hexdigest()
        == (HERE / "reference.sha256").read_text().split()[0]
    )
    r = json.loads(raw)
    assert (
        hashlib.sha256(
            (HERE.parent / "parse002/reference.json").read_bytes()
        ).hexdigest()
        == r["reference_sha256"]
    )
    return r


def csvwrite(path, rows):
    if not rows:
        return
    with path.open("w", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=list(dict.fromkeys(k for row in rows for k in row)),
            lineterminator="\n",
        )
        w.writeheader()
        w.writerows(rows)


def main():
    ref = check_ref()
    details = []
    performance = []
    summary = []
    math = []
    for file in sorted((LOCAL / "results").glob("*.json")):
        r = json.loads(file.read_text())
        p = r["page"]
        words = r["words"]
        for w in words:
            size, rot = r["size"], r["rotation"]
            if r["engine"] == "paddle_auto" and w.get("internal_angle") in [
                0,
                90,
                180,
                270,
            ]:
                angle = w[
                    "internal_angle"
                ]  # Paddle uses positive counterclockwise rotation.
                if angle in [90, 270]:
                    size = list(reversed(size))
                rot = (rot - angle) % 360
            w["canonical"] = canonical_box(w["box"], size, p, rot, r["source"])
        refs = [x for x in ref["refs"] if x["page"] == p]
        groups = assign(words, refs)
        info = {
            k: r[k]
            for k in ["engine", "tag", "repeat", "page", "source", "dpi", "rotation"]
        }
        performance.append(
            {
                **info,
                "render_plus_inference_seconds": r["render_seconds"]
                + r["inference_seconds"],
                **{
                    k: r[k]
                    for k in [
                        "size",
                        "render_seconds",
                        "init_seconds",
                        "lazy_seconds",
                        "inference_seconds",
                        "peak_mib",
                        "child_peak_mib",
                        "error",
                    ]
                },
            }
        )
        items = []
        for x in refs:
            ws = ordered(groups[x["id"]])
            observed = " ".join(w["text"] for w in ws)
            conf = min((w["confidence"] for w in ws), default=None)
            if x["kind"] == "label":
                res = dict(
                    exact=normalize(x["text"]) == normalize(observed),
                    error="",
                    cer_edits=distance(normalize(x["text"]), normalize(observed)),
                    cer_length=len(normalize(x["text"])),
                    wer_edits=distance(x["text"].split(), observed.split()),
                    wer_length=len(x["text"].split()),
                )
            else:
                res = describe(x["text"], observed, x["field"])
            item = {
                **info,
                "id": x["id"],
                "kind": x["kind"],
                "field": x["field"],
                "expected": x["text"],
                "observed": observed,
                "raw_exact": x["text"] == observed,
                "confidence": conf,
                **res,
            }
            items.append(item)
            details.append(item)
        text = " ".join(w["text"] for w in ordered(words))
        for field in ["coefficient", "statistic"]:
            selected = [
                i for i in items if i["field"] == field and i["kind"] != "blank"
            ]
            if not selected:
                continue
            expected = [NUM.search(i["expected"]).group() for i in selected]
            global_hit, total = multiset(expected, text, field)
            # Precision counts predictions in fully annotated numeric regions, including blank fields.
            region = [i for i in items if i["field"] == field and i["kind"] != "label"]
            preds = sum(
                max(
                    len(NUM.findall(normalize_keep_spaces(i["observed"]))),
                    len(NUM.findall(normalize(i["observed"]))),
                )
                for i in region
            )
            hits = sum(i["numeric"] for i in selected)
            precision = hits / preds if preds else None
            recall = hits / len(selected)
            summary.append(
                {
                    **info,
                    "field": field,
                    "total": len(selected),
                    "signed": hits,
                    "complete": sum(i["exact"] for i in selected),
                    "raw_exact": sum(i["raw_exact"] for i in selected),
                    "stars": sum(i.get("stars", False) for i in selected),
                    "star_applicable": sum("*" in i["expected"] for i in selected),
                    "star_applicable_correct": sum(
                        "*" in i["expected"] and i.get("stars", False) for i in selected
                    ),
                    "sign_preserved": sum(i.get("sign", False) for i in selected),
                    "decimal_preserved": sum(i.get("decimal", False) for i in selected),
                    "decimal_position_correct": sum(
                        i.get("decimal_position", False) for i in selected
                    ),
                    "predictions": preds,
                    "precision": precision,
                    "f1": 2 * precision * recall / (precision + recall)
                    if precision and recall
                    else 0
                    if precision is not None
                    else None,
                    "global_hit": global_hit,
                    "blank_ok": sum(i["exact"] for i in region if i["kind"] == "blank"),
                    "blanks": sum(i["kind"] == "blank" for i in region),
                    "high_conf_wrong": sum(
                        not i["exact"]
                        and i["confidence"] is not None
                        and i["confidence"] >= 0.9
                        for i in selected
                    ),
                }
            )
        for c in ref["math"]:
            if c["page"] != p:
                continue
            expected = normalize(c["text"]).replace("_", "")
            actual = normalize(text)
            math.append(
                {
                    **info,
                    "id": c["id"],
                    "kind": c["kind"],
                    "pass": expected.casefold() in actual.casefold(),
                    "expected": c["text"],
                }
            )
        greek = {
            c
            for m in ref["math"]
            if m["page"] == p
            for c in m["text"]
            if "\u0370" <= c <= "\u03ff"
        }
        if greek:
            math.append(
                {
                    **info,
                    "id": "greek-distinct",
                    "kind": "greek",
                    "pass": sum(c in text for c in greek),
                    "expected": "".join(sorted(greek)),
                    "denominator": len(greek),
                }
            )
    # Consistent native text controls cannot support spatial claims. Use historical
    # strict numeric scores and page-level occurrence matching from actual texts.
    baseline = json.loads((LOCAL / "baseline.json").read_text())
    native = []
    for p, readers in baseline.items():
        for engine, text in readers.items():
            for c in ref["math"]:
                if c["page"] == int(p):
                    math.append(
                        dict(
                            engine=engine,
                            tag="baseline",
                            page=p,
                            id=c["id"],
                            kind=c["kind"],
                            expected=c["text"],
                            **{
                                "pass": normalize(c["text"]).replace("_", "").casefold()
                                in normalize(text or "").casefold()
                            },
                        )
                    )
            greek = {
                c
                for m in ref["math"]
                if m["page"] == int(p)
                for c in m["text"]
                if "\u0370" <= c <= "\u03ff"
            }
            if greek:
                math.append(
                    dict(
                        engine=engine,
                        tag="baseline",
                        page=p,
                        id="greek-distinct",
                        kind="greek",
                        expected="".join(sorted(greek)),
                        denominator=len(greek),
                        **{"pass": sum(c in (text or "") for c in greek)},
                    )
                )
            for field in ["coefficient", "statistic"]:
                expected = [
                    NUM.search(x["text"]).group()
                    for x in ref["refs"]
                    if x["page"] == int(p) and x["field"] == field and x["text"]
                ]
                if expected:
                    hit, total = multiset(expected, text or "", field)
                    native.append(
                        dict(
                            engine=engine,
                            page=p,
                            field=field,
                            global_hit=hit,
                            total=total,
                            spatial="UNVERIFIED",
                        )
                    )
    csvwrite(LOCAL / "detail.csv", details)
    csvwrite(HERE / "performance.csv", performance)
    csvwrite(HERE / "summary.csv", summary)
    csvwrite(LOCAL / "math.csv", math)
    csvwrite(HERE / "baseline.csv", native)
    check_ref()


if __name__ == "__main__":
    main()
