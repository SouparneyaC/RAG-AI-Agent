"""Conservative continuation evidence and coefficient/statistic linking."""

from collections import defaultdict


def compatible(first, second):
    if (
        first.get("document") != second.get("document")
        or second["page"] != first["page"] + 1
    ):
        return False
    if (
        not first.get("table")
        or first["table"] != second.get("table")
        or not second.get("continued")
    ):
        return False
    a, b = first.get("centers", []), second.get("centers", [])
    if not a or len(a) != len(b):
        return False
    # Compare relative column spacings, allowing moderate physical shifts on
    # facing pages, without accepting shifted or differently ordered models.
    gap = max(0.005, min((y - x for x, y in zip(a, a[1:])), default=0.03))
    offset = sum(y - x for x, y in zip(a, b)) / len(a)
    if abs(offset) > 2 * gap or any(
        abs((y - x) - offset) > gap * 0.30 for x, y in zip(a, b)
    ):
        return False
    return (
        first.get("models") == second.get("models")
        and bool(first.get("headers"))
        and first.get("headers") == second.get("headers")
    )


def link(grids):
    for first, second in zip(grids, grids[1:]):
        if not compatible(first, second):
            continue
        first["continuation_evidence"] = dict(
            next_page=second["page"],
            table=first["table"],
            basis=[
                "adjacent physical pages",
                "explicit continued caption",
                "same table ID",
                "compatible model headers and alignment",
            ],
        )
        last = max((c["row_index"] for c in first["cells"]), default=None)
        row = [
            c
            for c in first["cells"]
            if c["row_index"] == last and c["coefficient"] is not None
        ]
        if not row or len(second.get("orphans", [])) != 1:
            continue
        orphan = second["orphans"][0]
        if any(c["statistic"] is not None for c in row) or any(
            c["panel"] != orphan["panel"] for c in row
        ):
            continue
        if [c["model"] for c in row] != orphan["models"] or any(
            v is None for v in orphan["statistics"]
        ):
            continue
        if [c["header_path"] for c in row] != orphan["headers"]:
            continue
        for cell, value, boxes in zip(
            row, orphan["statistics"], orphan["source_boxes"]
        ):
            cell["statistic"] = value
            cell["statistic_type"] = first.get("statistic_type")
            cell["pages"].append(second["page"])
            cell["source_boxes"].extend(boxes)
            cell["warnings"].append("paired by verified adjacent continuation")
    return grids
