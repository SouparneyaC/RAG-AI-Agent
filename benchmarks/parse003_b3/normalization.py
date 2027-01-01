"""Context-dependent header normalization. Raw text and financial values are immutable."""

import re
import unicodedata

TRIANGLES = {"∆", "△", "Δ"}
# Presence of change semantics must be explicit in nearby page text, and
# repeated delta-prefixed column names must independently establish a family.
CHANGE = re.compile(r"\b(?:chang(?:e|es|ing)|differences?)\b", re.I)


def standard(text):
    return unicodedata.normalize("NFC", text)


def family_context(cells, transcript):
    prefixes = {
        "".join(c["header_path"]).strip()
        for c in cells
        if c["header_path"] and "".join(c["header_path"]).strip()[:1] in TRIANGLES
    }
    return len(prefixes) >= 2 and bool(CHANGE.search(transcript))


def normalize_header(path, change_context):
    result = []
    audit = []
    for value in path:
        normalized = standard(value)
        if normalized != value:
            audit.append(
                dict(
                    raw=value,
                    normalized=normalized,
                    reason="Unicode NFC canonical equivalence",
                    evidence="standard Unicode normalization",
                )
            )
        if change_context and re.match(r"^[∆△]\s*[A-Za-z]", normalized):
            # Restrict to prefix of a multi-letter alphabetic variable label,
            # never a standalone operator, Greek expression, or numeric string.
            if re.match(r"^[∆△]\s*[A-Za-z]{2}", normalized):
                mapped = "Δ" + normalized[1:]
                audit.append(
                    dict(
                        raw=normalized,
                        normalized=mapped,
                        reason="contextual financial change-prefix typography",
                        evidence="multiple delta-prefixed column labels and explicit change/difference wording on source page",
                    )
                )
                normalized = mapped
        result.append(normalized)
    return result, audit


def apply_policy(grid, transcript):
    context = family_context(grid["cells"], transcript)
    for cell in grid["cells"]:
        cell["normalized_row"] = standard(cell["row"])
        cell["normalized_group"] = standard(cell["group"])
        cell["normalized_header_path"], changes = normalize_header(
            cell["header_path"], context
        )
        cell["normalization"] = changes
    return grid
