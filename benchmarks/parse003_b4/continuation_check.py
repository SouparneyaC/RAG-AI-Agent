"""Score visually annotated adjacent statement anchors without granting link credit from adjacency."""

import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
B3 = HERE.parent / "parse003_b3"
B2 = HERE.parent / "parse003_b2"
sys.path.insert(0, str(B2))
sys.path.insert(0, str(B3))
from geometry import normalize_page, line_rows, text

sys.path.insert(0, str(HERE))
from compress import original, compact_units, unit_context
from score_columns import b3


def main():
    ref = json.loads((HERE / "local/heldout_reference.json").read_text())
    manifest = json.loads((HERE / "local/input_manifest.json").read_text())
    data = {m["page"]: json.loads(Path(m["token_path"]).read_text()) for m in manifest}
    raw = {
        p: "\n".join(text(r) for r in line_rows(normalize_page(d)))
        for p, d in data.items()
    }
    rows = []
    for case in ref["continuations"]:
        requirements = [case["title"], case["units"], *case["periods"]]
        for config in ("baseline", "targeted"):
            grids = json.loads(
                (
                    HERE / "local/predictions" / f"heldout-tess3-{config}.json"
                ).read_text()
            )
            sections = {
                g["page"]: "\n".join(
                    compact_units(
                        g,
                        unit_context(
                            data[g["page"]],
                            g.get("region", ref["regions"][str(g["page"])]),
                        ),
                    )[0]
                )
                for g in grids
            }
            a, b = case["page"], case["next_page"]

            def has_pair(material):
                return (
                    all(
                        original.has(material.get(a, ""), x)
                        and original.has(material.get(b, ""), x)
                        for x in requirements
                    )
                    and original.has(material.get(a, ""), case["first_anchor"])
                    and original.has(material.get(b, ""), case["next_anchor"])
                )

            rows.append(
                dict(
                    id=case["id"],
                    configuration=config,
                    physical_first=a,
                    physical_next=b,
                    raw_source_anchor=has_pair(raw),
                    serialized_anchor=has_pair(sections),
                    verified_cell_link=False,
                )
            )
    b3.write(HERE / "heldout_continuation.csv", rows)


if __name__ == "__main__":
    main()
