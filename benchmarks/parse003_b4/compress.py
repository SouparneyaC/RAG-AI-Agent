"""Compare B3 full bundle against compact grouped cells plus unchanged source transcript."""

import collections
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCAL = HERE / "local"
B3 = HERE.parent / "parse003_b3"
B2 = HERE.parent / "parse003_b2"
sys.path.insert(0, str(B2))
sys.path.insert(0, str(B3))
spec = importlib.util.spec_from_file_location("b3_serialization", B3 / "serialize.py")
b3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b3)
from geometry import normalize_page, line_rows, text

TOK = b3.TOK
splitter = b3.splitter
original = b3.original


def unit_context(data, region):
    # Original OCR line nearest the region with explicit unit wording.
    lines = line_rows(normalize_page(data))
    eligible = []
    for row in lines:
        s = text(row)
        y = min(w["box"][1] for w in row)
        if y < region[1] and re.search(
            r"\b(?:in|dollars in)\s+(?:millions|billions|thousands)\b", s, re.I
        ):
            eligible.append((y, s))
    return max(eligible, default=(0, ""))[1]


def compact_units(grid, units=""):
    """Header once per bounded table passage; positional columns remain explicit."""
    rows = b3.b2s.row_groups(grid)
    groups = []
    for row in rows:
        sig = (
            row[0]["panel"],
            tuple(tuple(c["header_path"]) for c in row),
            tuple(c["model"] for c in row),
        )
        if not groups or groups[-1][0] != sig:
            groups.append((sig, []))
        groups[-1][1].append(row)
    passages = []
    evidence = {}
    for sig, rr in groups:
        head = f"Physical source page {grid['page']}\n" + b3.b2s.header(grid)
        if units:
            head += "\n" + units
        panel = b3.b2s.panel_line(grid, sig[0])
        # Raw header and normalized alias are each specified once.
        headers = []
        for c in rr[0]:
            raw = " > ".join(c["header_path"])
            norm = " > ".join(c.get("normalized_header_path", c["header_path"]))
            headers.append(
                f"({c['model']}) {raw}" + (f" [{norm}]" if norm != raw else "")
            )
        column = "Row / period | " + " | ".join(headers)
        prefix = "\n".join([head, panel, column])
        batch = []

        def flush():
            if batch:
                passages.append(prefix + "\n" + "\n".join(batch))

        for row in rr:
            group = " > ".join(row[0].get("parent_path", [])) or row[0]["group"]
            label = (group + " / " if group else "") + row[0]["row"]
            values = []
            for c in row:
                v = b3.b2s.cell_value(c)
                if len(c["pages"]) > 1:
                    v += " [pages " + ",".join(map(str, c["pages"])) + "]"
                values.append(v)
            line = label + " | " + " | ".join(values)
            if batch and len(TOK(prefix + "\n" + "\n".join([*batch, line]))) > 900:
                flush()
                batch = []
            batch.append(line)
            for c in row:
                evidence[(c["row_index"], c["column_index"])] = [
                    head,
                    panel,
                    column,
                    line,
                ]
        flush()
    raw, _ = b3.emit(grid, "ocr_transcript")
    # Preserve complete source transcript for sparse tables, where fixed-width
    # evidence matters. For dense grids preserve headings, nonnumeric context,
    # and orphan statistic lines (including a split-row continuation).
    # Decisions depend only on reconstructed occupancy and source lines.
    sparse = any(c["status"] == "intentional_blank" for c in grid["cells"])
    if not sparse:
        orphan_values = {
            v for o in grid.get("orphans", []) for v in o["statistics"] if v
        }
        source_lines = []
        for line in grid.get("lines", []):
            numeric = bool(re.search(r"[-−–—+]?\d+\.\d+", line))
            if not numeric or any(
                original.has(line, "(" + v + ")") for v in orphan_values
            ):
                source_lines.append(line)
        raw = [b3.b2s.header(grid) + "\n" + "\n".join(source_lines)]
    return passages + raw, evidence


def generate(grids, style):
    chunks = {}
    evidence = {}
    for g in grids:
        units, ev = compact_units(g) if style == "compact" else b3.emit(g, style)
        chunks[g["page"]] = [
            c for u in units if u.strip() for c in splitter.split_text(u)
        ]
        evidence.update({(g["page"], *k): v for k, v in ev.items()})
    return chunks, evidence


def size(chunks):
    return sum(len(TOK(c)) for units in chunks.values() for c in units)


def budget_prefix(chunks, budget):
    """Whole chunks in physical-page order, stopping at the first over-budget chunk."""
    output = {p: [] for p in chunks}
    used = 0
    for page in sorted(chunks):
        for c in chunks[page]:
            n = len(TOK(c))
            if used + n > budget:
                return output
            output[page].append(c)
            used += n
    return output


def evaluate(chunks, evidence, style, refs, cells, baseline, budget):
    scored = b3.assess_hierarchy(refs, cells, "D")
    counts = collections.Counter()
    for r in scored:
        c = r["observed"]
        if not c:
            continue
        units = chunks.get(c["pages"][0], [])
        terms = evidence.get((c["pages"][0], c["row_index"], c["column_index"]), [])
        retained = bool(terms) and any(
            all(original.has(u, v) for v in terms if v) for u in units
        )
        if style == "ocr_transcript":
            retained = (
                retained
                and original.score_case(
                    r["expected"], [chunks.get(p, []) for p in range(1, 46)]
                )["complete"]
            )
        counts["strict"] += r["strict"] and retained
        counts["domain"] += r["domain"] and retained
        counts["parent"] += r["parent_applicable"] and r["parent_correct"] and retained
        counts["pair"] += r["statistics"] and c["statistic"] is not None and retained
    old = [p["chunks"] for p in baseline["pages"]]
    new = [chunks.get(p["page"], old[i]) for i, p in enumerate(baseline["pages"])]
    details = []
    for r in original.frozen_reference()["cases"]:
        before = original.score_case(r, old)["complete"]
        after = original.score_case(r, new)["complete"]
        counts["original_passed"] += after
        counts["regressions"] += before and not after
        counts["restored_8"] += (
            r["id"] in [f"table-{i}" for i in range(37, 45)] and after
        )
        if r["kind"] == "continuation":
            counts["continuation"] += after
        details.append(
            dict(
                style=style,
                budget=budget,
                id=r["id"],
                kind=r["kind"],
                passed=after,
                regression=before and not after,
            )
        )
    return dict(
        style=style,
        budget=budget,
        tokens=size(chunks),
        chunks=sum(map(len, chunks.values())),
        **counts,
    ), details


def main():
    grids = json.loads((B3 / "local/predictions/agarwal-rapid-D.json").read_text())
    baseline = json.loads((B2 / "local/baseline.json").read_text())
    refs = b3.refs_for("agarwal")
    cells = [c for g in grids for c in g["cells"]]
    styles = ["ocr_transcript", "context_bundle", "compact"]
    assets = {s: generate(grids, s) for s in styles}
    actual = {s: size(t[0]) for s, t in assets.items()}
    assert actual["context_bundle"] == 26803 and actual["ocr_transcript"] == 7130
    rows = []
    details = []
    for s, (chunks, ev) in assets.items():
        for budget in ("full", 7130, min(actual["compact"], 26803)):
            selected = chunks if budget == "full" else budget_prefix(chunks, budget)
            r, d = evaluate(selected, ev, s, refs, cells, baseline, budget)
            rows.append(r)
            details.extend(d)
    b3.write(HERE / "compression.csv", rows)
    b3.write(HERE / "compression_checks.csv", details)
    for r in rows:
        print(r, flush=True)
    # Independently inspect actual annual amount/date/unit/page chunk text.
    annual = json.loads(
        (LOCAL / "predictions/development-tess3-targeted.json").read_text()
    )
    manifest = json.loads((B3 / "local/input_manifest.json").read_text())
    samples = []
    for g in annual:
        m = next(
            x
            for x in manifest
            if x["document"] == "annual"
            and x["engine"] == "tess3"
            and x["page"] == g["page"]
        )
        data = json.loads(Path(m["token_path"]).read_text())
        units, _ = compact_units(g, unit_context(data, m["region"]))
        for u in units:
            samples.extend(
                dict(page=g["page"], text=c, tokens=len(TOK(c)))
                for c in splitter.split_text(u)
                if c.strip()
            )
    (LOCAL / "annual_compact_chunks.json").write_text(
        json.dumps(samples, ensure_ascii=False)
    )


if __name__ == "__main__":
    main()
