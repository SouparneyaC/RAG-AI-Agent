"""Generic non-numbered financial table reconstruction from repeated column alignment."""

import collections
import re
import statistics
import numpy as np
from PIL import Image
from geometry import (
    center,
    inside,
    line_rows,
    normalize_page,
    text,
    union,
    original_box,
)
from hierarchy_schema import Relationship, enrich_cell

# Accounting parentheses are only interpreted in an explicitly financial
# (monetary amounts) table; statistical parentheses remain separate elsewhere.
NUMBER = re.compile(r"^\$?\s*(\(?[-+]?\d[\d,]*(?:\.\d+)?\)?)$")


def parse_amount(value):
    match = NUMBER.fullmatch(value.replace(" ", ""))
    if not match:
        return None
    raw = match[1]
    negative = raw.startswith("(") and raw.endswith(")")
    if raw.startswith("(") != raw.endswith(")"):
        return None
    number = raw.strip("()").replace(",", "")
    return "-" + number if negative else number


def numeric_columns(lines):
    # Right edges align in financial statements even when glyph widths differ.
    candidates = []
    for row in lines:
        for w in row:
            if parse_amount(w["text"]) is not None:
                candidates.append(w["box"][2])
    clusters = []
    for x in sorted(candidates):
        if clusters and abs(x - statistics.median(clusters[-1])) < 0.012:
            clusters[-1].append(x)
        else:
            clusters.append([x])
    return [statistics.median(g) for g in clusters if len(g) >= 2]


def group_words(words, gap=0.018):
    groups = []
    for w in sorted(words, key=lambda x: x["box"][0]):
        if groups and w["box"][0] - groups[-1][-1]["box"][2] < gap:
            groups[-1].append(w)
        else:
            groups.append([w])
    return groups


def reconstruct_amounts(data, region, blank_check):
    words = normalize_page(data)
    all_text = text(sorted(words, key=lambda w: (w["box"][1], w["box"][0])))
    # Require a documented monetary context, not arbitrary parentheses.
    if not re.search(r"\b(?:millions|thousands|billions|dollars)\b", all_text, re.I):
        return None
    lines = line_rows([w for w in words if inside(w, region)])
    anchors = numeric_columns(lines)
    if len(anchors) < 2:
        return None
    # Remove numeric label/date clusters left of the main repeated amount bands.
    # Largest inter-anchor gap defines the separation between left labels and amounts.
    if len(anchors) > 3:
        gaps = [b - a for a, b in zip(anchors, anchors[1:])]
        med = statistics.median(gaps)
        if gaps[0] > med * 2.5:
            anchors = anchors[1:]
    if len(anchors) < 2:
        return None
    min_gap = min(b - a for a, b in zip(anchors, anchors[1:]))
    # Column boundaries come from right-edge anchors, with full width to the left.
    edges = (
        [max(region[0], anchors[0] - min_gap * 0.90)]
        + [(a + b) / 2 for a, b in zip(anchors, anchors[1:])]
        + [region[2]]
    )

    def split(row):
        numeric = [[] for _ in anchors]
        left = []
        for w in row:
            value = parse_amount(w["text"])
            if value is not None:
                ix = min(
                    range(len(anchors)), key=lambda i: abs(w["box"][2] - anchors[i])
                )
                if abs(w["box"][2] - anchors[ix]) < min_gap * 0.30:
                    numeric[ix].append(w)
                    continue
            if center(w["box"])[0] < edges[0]:
                left.append(w)
        return left, numeric

    # The first row with at least two amount columns and a nonempty leaf label
    # marks the data start. Header rows are above it.
    first = None
    for i, line in enumerate(lines):
        left, slots = split(line)
        if left and sum(bool(s) for s in slots) >= 2:
            first = i
            break
    if first is None:
        return None
    hdr = [[] for _ in anchors]
    header_rels = [[] for _ in anchors]
    header_spans = [1 for _ in anchors]
    # Header fragments centered on amount columns are assigned by x overlap;
    # sparse centered group headers spanning two adjacent columns are
    # associated using proximity to their midpoint and a visible ruling line.
    for line in lines[:first]:
        groups = group_words(
            [w for w in line if center(w["box"])[0] >= edges[0] - 0.01]
        )
        for g in groups:
            label = text(g)
            if not re.search(r"[A-Za-z]", label):
                continue
            box = union([w["box"] for w in g])
            x = center(box)[0]
            # Header centers are offset to the left of right-aligned values.
            centers = [a - min_gap * 0.35 for a in anchors]
            ix = min(range(len(centers)), key=lambda j: abs(centers[j] - x))
            hdr[ix].append(label)
    # Detect a sparse top header line and group adjacent column headings using
    # centered positions. Require at least two repeated evenly spaced labels
    # and clear midpoint alignment; otherwise preserve leaf-only paths.
    if first >= 2:
        pixels = np.asarray(Image.open(data["path"]).convert("L"))
        H, W = pixels.shape
        top = group_words(
            [w for w in lines[0] if center(w["box"])[0] >= edges[0] - 0.01]
        )
        if 2 <= len(top) < len(anchors):
            centers = [a - min_gap * 0.35 for a in anchors]
            proposals = []
            for g in top:
                x = center(union([w["box"] for w in g]))[0]
                pair = min(
                    range(len(centers) - 1),
                    key=lambda i: abs((centers[i] + centers[i + 1]) / 2 - x),
                )
                if abs((centers[pair] + centers[pair + 1]) / 2 - x) < min_gap * 0.40:
                    top_y = max(w["box"][3] for w in g)
                    y1 = min(w["box"][1] for w in lines[1])
                    x0 = max(0, int((centers[pair] - min_gap * 0.32) * W))
                    x1 = min(W, int((centers[pair + 1] + min_gap * 0.32) * W))
                    band = pixels[
                        max(0, int(top_y * H)) : min(H, int(y1 * H) + 2), x0:x1
                    ]
                    if band.size and np.any((band < 100).mean(axis=1) > 0.6):
                        proposals.append((pair, g))
            if len(proposals) >= 2 and len(
                {i for k, g in proposals for i in (k, k + 1)}
            ) == 2 * len(proposals):
                for k, g in proposals:
                    label = text(g)
                    relation = Relationship(
                        label,
                        "spatially_inherited",
                        "centered group heading and horizontal ruler over adjacent individually aligned columns",
                        data["page"],
                        union([w["box"] for w in g]),
                        [w["token_id"] for w in g],
                        [],
                        [k + 1, k + 2],
                    ).export()
                    for j in (k, k + 1):
                        hdr[j] = [label] + [v for v in hdr[j] if v != label]
                        header_rels[j].append(relation)
                        header_spans[j] = 2
    # A full-width date/group line immediately above data only propagates
    # until a subtotal or a new group. Numeric rows with no label never become leaf rows.
    for i, parts in enumerate(hdr):
        if header_rels[i]:
            prefix = parts[0]
            hdr[i] = [prefix, " ".join(parts[1:])] if len(parts) > 1 else [prefix]
        else:
            hdr[i] = [" ".join(parts)] if parts else []
    parent = ""
    parent_tokens = []
    parent_rows = []
    cells = []
    pending = []
    row_index = 0
    for line in reversed(lines[:first]):
        label = text([w for w in line if center(w["box"])[0] < edges[0]])
        if re.search(r"\b(?:19|20)\d{2}\b", label):
            parent = label
            parent_tokens = [w for w in line if center(w["box"])[0] < edges[0]]
            break

    def finish_group():
        if parent and parent_rows:
            rel = Relationship(
                parent,
                "spatially_inherited",
                "explicit nonnumeric group heading and indentation until subtotal/new heading",
                data["page"],
                union([w["box"] for w in parent_tokens]),
                [w["token_id"] for w in parent_tokens],
                list(parent_rows),
                [],
            ).export()
            for c in cells:
                if c["row_index"] in parent_rows:
                    c["relationships"].append(rel)
                    c["parent_row_span"] = len(parent_rows)

    for line in lines[first:]:
        left, slots = split(line)
        label = text(left)
        if not any(slots):
            if left:
                # Date/group headings are fully observed; other nonnumeric
                # text may be a wrapped row, so hold for the next adjacent line.
                if re.search(r"\b(?:19|20)\d{2}\b", label) or (
                    label.endswith(":") and len(label.split()) < 8
                ):
                    finish_group()
                    parent = label
                    parent_tokens = left
                    parent_rows = []
                    pending = []
                else:
                    pending = left
            continue
        if not label and not pending:
            finish_group()
            parent = ""
            parent_rows = []
            parent_tokens = []
            continue
        if pending:
            label = text(pending) + " " + label
            pending = []
        row_index += 1
        if parent:
            parent_rows.append(row_index)
        values = [parse_amount(s[0]["text"]) if len(s) == 1 else None for s in slots]
        present = [w["box"] for slot in slots for w in slot]
        if not present:
            continue
        y0 = min(b[1] for b in present)
        y1 = max(b[3] for b in present)
        for i, (slot, value) in enumerate(zip(slots, values)):
            box = (
                union([w["box"] for w in slot])
                if slot
                else [edges[i], y0, edges[i + 1], y1]
            )
            status = (
                "observed"
                if value is not None
                else "intentional_blank"
                if not slot and blank_check(box)
                else "missing_extraction"
                if not slot
                else "ambiguous_assignment"
            )
            c = dict(
                document_id=data["document_sha256"],
                pages=[data["page"]],
                table="",
                title="",
                panel="",
                group=parent,
                row=label,
                row_index=row_index,
                column_index=i + 1,
                header_path=hdr[i],
                model=i + 1,
                raw_text=text(slot),
                coefficient=value,
                sign="-" if value and value.startswith("-") else "+" if value else None,
                stars="",
                statistic_type=None,
                statistic=None,
                bbox=box,
                source_boxes=[
                    dict(
                        page=data["page"],
                        bbox=original_box(w["box"], data["rotation"]),
                        token_id=w["token_id"],
                        text=w["text"],
                        confidence=w.get("confidence"),
                    )
                    for w in slot
                ],
                ocr_source=data["engine"],
                method="financial_geometry",
                confidence={},
                warnings=[],
                status=status,
            )
            enrich_cell(c)
            c["relationships"].extend(header_rels[i])
            c["parent_col_span"] = header_spans[i]
            cells.append(c)
    finish_group()
    return dict(
        document=data["document"],
        page=data["page"],
        region=region,
        rotation=data["rotation"],
        table="",
        title="",
        panel="",
        continued=False,
        models=list(range(1, len(anchors) + 1)),
        centers=anchors,
        headers=hdr,
        cells=cells,
        orphans=[],
        lines=[text(r) for r in lines],
        statistic_type=None,
        method="financial_geometry",
    )
