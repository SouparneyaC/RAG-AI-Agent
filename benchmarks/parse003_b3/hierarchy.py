"""Span-aware semantic binding over fixed OCR; no reference data imports."""

import collections
import statistics
import re
from pathlib import Path
import numpy as np
from PIL import Image
from geometry import (
    center,
    inside,
    line_rows,
    normalize_page,
    text,
    union,
    boundaries,
    original_box,
)
from hierarchy_schema import Relationship, enrich_cell


def row_groups(grid):
    rows = collections.defaultdict(list)
    for cell in grid["cells"]:
        rows[cell["row_index"]].append(cell)
    return [sorted(row, key=lambda c: c["column_index"]) for row in rows.values()]


def row_y(row):
    boxes = [c["bbox"] for c in row if c.get("coefficient") is not None]
    return statistics.median(center(box)[1] for box in boxes) if boxes else None


def word_groups(words, max_gap=0.016):
    groups = []
    for word in sorted(words, key=lambda w: w["box"][0]):
        if groups and word["box"][0] - groups[-1][-1]["box"][2] <= max_gap:
            groups[-1].append(word)
        else:
            groups.append([word])
    return groups


def ruling_lines(image, region, left, right):
    """Long horizontal dark rules, with multiple adjacent pixels collapsed."""
    arr = np.asarray(image.convert("L"))
    h, w = arr.shape
    lo, hi = max(0, int(left * w)), min(w, int(right * w))
    if hi <= lo:
        return []
    hits = np.flatnonzero((arr[:, lo:hi] < 100).mean(axis=1) >= 0.65)
    lines = []
    for y in hits:
        if not region[1] <= y / h <= region[3]:
            continue
        if lines and y - lines[-1][-1] <= 2:
            lines[-1].append(y)
        else:
            lines.append([y])
    return [statistics.mean(group) / h for group in lines]


def label_evidence(group, rows, page, criterion, column_indices=None):
    bbox = union([w["box"] for w in group])
    return Relationship(
        text(group),
        "spatially_inherited",
        criterion,
        page,
        bbox,
        [w["token_id"] for w in group],
        rows,
        column_indices or [],
    ).export()


def vertical_candidates(grid, data, image, learned=None):
    """Find independent left-band parent labels within bounded vertical spans."""
    rows = [r for r in row_groups(grid) if row_y(r) is not None]
    if len(rows) < 4 or len(grid.get("centers", [])) < 2:
        return []
    region = grid["region"]
    edges = boundaries(grid["centers"], region)
    words = [w for w in normalize_page(data) if inside(w, region)]
    lines = line_rows(words)
    # Find the leaf band from the rightmost label fragment on numeric rows.
    leaf_x = []
    for row in rows:
        y = row_y(row)
        near = min(
            lines,
            key=lambda line: abs(
                statistics.median(center(w["box"])[1] for w in line) - y
            ),
        )
        left = [w for w in near if center(w["box"])[0] < edges[0]]
        groups = word_groups(left)
        if groups:
            leaf_x.append(groups[-1][0]["box"][0])
    if len(leaf_x) < 4:
        return []
    leaf = statistics.median(leaf_x)
    if leaf - region[0] < 0.032:
        return []
    candidates = []
    for line in lines:
        left = [w for w in line if w["box"][2] < leaf - 0.012]
        for group in word_groups(left):
            if not re.search(r"[A-Za-z]", text(group)) or re.match(
                r"^\s*Panel\b", text(group), re.I
            ):
                continue
            candidates.append(group)
    if len(candidates) < 2:
        return []
    # Large long rules provide independent block boundaries. In the learned
    # arm, use upstream grid spans instead of ruling-line intervals.
    intervals = []
    rules = ruling_lines(image, region, edges[0], region[2] - 0.01)
    if learned is None:
        for lo, hi in zip(rules, rules[1:]):
            if hi - lo >= 0.025:
                intervals.append(
                    (lo, hi, "horizontal rule-bounded distinct left label band")
                )
    else:
        for cell in learned.get("cells", []):
            box = cell.get("bbox", [])
            rownums = cell.get("row_nums", [])
            if (
                len(box) == 4
                and len(rownums) >= 2
                and box[2] <= leaf + 0.012
                and not cell.get("column header")
            ):
                intervals.append((box[1], box[3], "upstream aligned learned row span"))
    matches = []
    for lo, hi, criterion in intervals:
        members = [r for r in rows if lo < row_y(r) < hi]
        if len(members) < 2 or len({r[0]["panel"] for r in members}) != 1:
            continue
        if learned is not None and any(
            row_y(members[0]) < rule < row_y(members[-1]) for rule in rules
        ):
            # The predicted span crosses a visible independent block boundary.
            # Leave it unresolved instead of propagating a conflicting label.
            continue
        if any(
            re.match(r"^(?:grand\s+total|subtotal|total)\b", r[0]["row"], re.I)
            for r in members[:-1]
        ):
            continue
        # A label near the middle, separated from the leaf label band,
        # must be unique in the span. Do not forward-fill at boundaries.
        parents = [
            g
            for g in candidates
            if lo + 0.12 * (hi - lo)
            < center(union([w["box"] for w in g]))[1]
            < hi - 0.12 * (hi - lo)
        ]
        if len(parents) != 1:
            continue
        ids = [r[0]["row_index"] for r in members]
        matches.append((members, parents[0], criterion))
    # Require repeated independent bounded group patterns. Conflicting spans
    # cannot assign the same row to multiple parent labels.
    if len(matches) < 2:
        return []
    claims = collections.Counter(
        r[0]["row_index"] for members, _, _ in matches for r in members
    )
    return [
        (members, label, reason)
        for members, label, reason in matches
        if all(claims[r[0]["row_index"]] == 1 for r in members)
    ]


def bind_vertical(grid, data, image, learned=None):
    findings = vertical_candidates(grid, data, image, learned)
    for members, parent, criterion in findings:
        label = text(parent)
        ids = [row[0]["row_index"] for row in members]
        relation = label_evidence(parent, ids, data["page"], criterion)
        for row in members:
            for cell in row:
                # The original B2 row can include parent text when OCR places
                # both labels on one line. Strip only the observed exact
                # parent prefix, with whitespace, never fuzzy substitution.
                current = cell["row"]
                if current.startswith(label + " "):
                    current = current[len(label) :].strip()
                if cell["group"] and cell["group"] != label:
                    # A conflicting existing explicit group remains unresolved.
                    cell["relationships"].append(
                        dict(relation, status="conflicting_evidence")
                    )
                    cell["warnings"].append("conflicting parent label evidence")
                    continue
                cell["row"] = current
                cell["group"] = label
                cell["normalized_row"] = current
                cell["normalized_group"] = label
                cell["parent_path"] = [label]
                cell["row_path"] = [label, current]
                cell["parent_row_span"] = len(ids)
                cell["relationships"].append(relation)
    return grid


def annotate_observed(grid, data):
    words = normalize_page(data)
    for c in grid["cells"]:
        enrich_cell(c)
        if c["group"]:
            # Existing explicit B2 group label evidence; this is distinct
            # from a newly inherited vertical group.
            candidate = [w for w in words if w["text"] in c["group"].split()]
            c["relationships"].append(
                dict(
                    label=c["group"],
                    status="observed_label",
                    evidence="B2 explicit row-group association retained; source group geometry not independently localized",
                    page=data["page"],
                    bbox=[],
                    token_ids=[],
                    row_indices=[c["row_index"]],
                    column_indices=[],
                )
            )
    return grid
