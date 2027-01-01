"""Experimental relationship evidence for hierarchical cells."""

from dataclasses import dataclass, asdict
from typing import Literal

RelationshipStatus = Literal[
    "observed_label",
    "spatially_inherited",
    "intentionally_empty",
    "missing_extraction",
    "unresolved_relationship",
    "conflicting_evidence",
]


@dataclass
class Relationship:
    label: str
    status: RelationshipStatus
    evidence: str
    page: int
    bbox: list[float]
    token_ids: list[int]
    row_indices: list[int]
    column_indices: list[int]

    def export(self):
        return asdict(self)


def enrich_cell(cell):
    cell["raw_row"] = cell["row"]
    cell["raw_group"] = cell["group"]
    cell["raw_header_path"] = list(cell["header_path"])
    cell["normalized_row"] = cell["row"]
    cell["normalized_group"] = cell["group"]
    cell["normalized_header_path"] = list(cell["header_path"])
    cell["parent_path"] = [cell["group"]] if cell["group"] else []
    cell["row_path"] = cell["parent_path"] + ([cell["row"]] if cell["row"] else [])
    cell["row_span"] = 1
    cell["column_span"] = 1
    cell["relationships"] = []
    cell["normalization"] = []
    value = cell.get("coefficient")
    cell["decimal_precision"] = (
        len(value.rsplit(".", 1)[1])
        if value and "." in value
        else 0
        if value is not None
        else None
    )
    return cell
