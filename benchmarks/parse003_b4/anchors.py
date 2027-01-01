"""Date-aware amount-anchor selection using only observed OCR rows."""

import re
import statistics

MONTHS = r"January|February|March|April|May|June|July|August|September|October|November|December"
DATE = re.compile(
    rf"^\s*(?:as\s+of\s+)?(?:{MONTHS})\s+\d{{1,2}}\s*,?\s+\d{{4}}\s*:?\s*$",
    re.IGNORECASE,
)
ISO_DATE = re.compile(r"^\s*\d{4}[-/]\d{1,2}[-/]\d{1,2}\s*:?\s*$")


def date_label(line):
    """Whole row date cue, not a blanket exclusion of four-digit amounts."""
    return bool(DATE.fullmatch(line) or ISO_DATE.fullmatch(line))


def select_columns(lines, parse_amount, text):
    """Recurrent right edges supported on separate non-date source rows."""
    hits = []
    rejected = []
    for index, row in enumerate(lines):
        if date_label(text(row)):
            rejected.append(index)
            continue
        for word in row:
            if parse_amount(word["text"]) is not None:
                hits.append((word["box"][2], index))
    clusters = []
    for x, index in sorted(hits):
        if clusters and abs(x - statistics.median(v for v, _ in clusters[-1])) < 0.012:
            clusters[-1].append((x, index))
        else:
            clusters.append([(x, index)])
    supported = [
        dict(
            anchor=statistics.median(x for x, _ in group),
            row_support=len({i for _, i in group}),
            rows=sorted({i for _, i in group}),
        )
        for group in clusters
        if len({i for _, i in group}) >= 2
    ]
    return [g["anchor"] for g in supported], dict(
        date_rows=rejected, supported=supported
    )
