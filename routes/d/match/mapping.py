"""Places from the open inventory. A sign for pairing does not settle a page for labels."""
from __future__ import annotations

import re
from collections import Counter
from itertools import combinations, product
from math import atan2, hypot, pi

from arena.core.files import read_csv, sha256
from arena.core.ivtff import Line, Page
from routes.d.inventory import counts, photos, steps
from routes.d.match.common import Offers, Row, Rows

# Centre marks in the D1 panels (plan-all.json). Two rams form one sign, as do the two bulls.
# Cuts lie in gaps between rings. No kept box crosses a cut.
RINGS = {
    "128": [(1.0, "fish")], "129": [(1.0, "ram")], "130": [(1.0, "ram")],
    "131": [(0.47, "bull"), (0.68, "twins"), (1.0, "crab")],
    "132": [(0.58, "lion"), (1.0, "maiden")], "133": [(1.0, "scales")],
}


def sign(r: Row) -> str:
    left, _, right, _ = r["box"]
    for cut, mark in RINGS[r["photo"][:3]]:
        if left < cut < right:
            raise ValueError("figure straddles a sign boundary")
        if right <= cut:
            return mark
    raise ValueError("unknown sign")


def check_pages(pages: list[Page], sheets: dict[str, str]) -> None:
    if any(p.name not in sheets for p in pages):
        raise ValueError("text is outside the open sheets")


def catalog() -> tuple[list[Page], dict[str, str]]:
    sheets = {r["page"]: r["sheet"] for r in read_csv(steps.ROOT / "data/sheets.csv") if r["use"] == "open"}
    pages = steps.text_pages()
    check_pages(pages, sheets)
    return pages, sheets


def label(line: Line) -> str | None:
    s = "".join(line.words(comma="join"))
    return s if s and "?" not in s else None


def paragraph(page: Page) -> list[str]:
    return [w for line in page.lines if line.kind.startswith("P") for w in line.words(comma="join") if "?" not in w]


def clock_places(page: Page, boxes: Row) -> dict[tuple[float, ...], Line]:
    """Match the two rings of f71r to the clock tags. Demand a unique bijection on the full inventory."""
    rings: list[list[tuple[float, Line]]] = []
    for line in page.lines:
        if line.kind != "Lz":
            continue
        if line.marker == "@":
            rings.append([])
        tag = re.match(r"<!(\d\d):(\d\d)>", line.raw)
        if not tag:
            raise ValueError("missing clock tag")
        rings[-1].append((int(tag[1]) + int(tag[2]) / 60, line))
    drawings = [b["box"] for b in boxes["drawings"] if b["kind"] == "figure"]
    if [len(r) for r in rings] != [10, 5] or len(drawings) != 15:
        raise ValueError("changed rings")
    left, top = min(b[0] for b in drawings), min(b[1] for b in drawings)
    right, bottom = max(b[2] for b in drawings), max(b[3] for b in drawings)
    places = {}
    for box in drawings:
        a, b, c, d = box
        x = ((a + c) / 2 - left) / (right - left) - .5
        y = ((b + d) / 2 - top) / (bottom - top) - .5
        ring = rings[int(hypot(x, y) < .33)]
        hour = atan2(x, -y) * 6 / pi
        near = [line for t, line in ring if abs((t - hour + 6) % 12 - 6) <= .6]
        if len(near) != 1:
            raise ValueError("ambiguous clock position")
        places[tuple(box)] = near[0]
    if len({line.num for line in places.values()}) != 15:
        raise ValueError("clock positions do not pair one to one")
    return places


def bottom_part(page: Page, boxes: Row) -> tuple[tuple[float, ...], Line]:
    """The last jar on f99r has one part beside it and one Lf in its group."""
    start = max(i for i, line in enumerate(page.lines) if line.kind == "Lc")
    (line,) = [x for x in page.lines[start:] if x.kind == "Lf"]
    jar = max(b["box"][1] for b in boxes["drawings"] if b["kind"] == "jar")
    (part,) = [b["box"] for b in boxes["drawings"] if b["kind"] == "plant_part" and b["box"][3] > jar]
    a, b, c, d = part
    inside = [r for r in boxes["writing"] if r["kind"] == "label"
              and a < (r["box"][0] + r["box"][2]) / 2 < c and b < (r["box"][1] + r["box"][3]) / 2 < d]
    if len(inside) != 1 or line.num != "46":
        raise ValueError("bottom position changed")
    return tuple(part), line


def locate(r: Row, page: Page | None, boxes: Row,
           places: dict[tuple[float, ...], Line]) -> tuple[str, str, Line | None]:
    if r["photo"][:3] in {"165", "166", "167"}:
        return "unclear", "f90 photo conflict", None
    if page is None:
        return "unclear", "several possible pages", None
    if not r["label_lines_possible"]:
        return "no label", "no label locus on page", None
    if r["kind"] == "figure":
        return "labelled", "ring and clock agree", places[tuple(r["box"])]
    if r["kind"] == "plant_part":
        if page.name == "f99r":
            part, line = bottom_part(page, boxes)
            if tuple(r["box"]) == part:
                return "labelled", "one part and locus beside bottom jar", line
        return "unclear", "several parts without locus coordinates", None
    lines = [x for x in page.lines if x.kind.startswith("L")]
    plants = [x for x in boxes["drawings"] if x["kind"] == "plant"]
    writing = [x["box"] for x in boxes["writing"] if x["kind"] == "label"]
    if len(lines) == len(plants) == len(writing) == 1 and lines[0].kind == "Lp":
        a, b, c, d = r["box"]
        x, y, u, v = writing[0]
        if a <= x < u <= c and b <= y < v <= d:
            return "labelled", "one plant enclosing one label box and one Lp", lines[0]
    return "unclear", "no unique herbal label position", None


def make_map() -> Row:
    pages, sheets = catalog()
    by_name = {p.name: p for p in pages}
    source = steps.load("usable_map.json")["crops"]
    usable = steps.load("usable_crops.json")["usable"]
    if source.keys() != usable.keys() or any(r["kind"] != usable[k]["kind"] for k, r in source.items()):
        raise ValueError("different crop inventories")
    if len({r["object"] for r in source.values()}) != len(source):
        raise ValueError("duplicate object")
    rebuilt = counts.source_map(source, pages, photos.select(steps.ROOT), sheets)
    if rebuilt["crops"] != source:
        raise ValueError("source pages or loci changed")
    boxes = steps.load("boxes.json")
    places = clock_places(by_name["f71r"], boxes["130_71r"])
    rows: Rows = {}
    for k, r in sorted(source.items()):
        page = None if r["page"] == "unresolved" or r["photo"][:3] in {"165", "166", "167"} else by_name[r["page"]]
        state, reason, line = locate(r, page, boxes[r["photo"]], places)
        issue = None
        if line and r["kind"] != "plant":
            word = label(line)
            if not word:
                issue = "?" if "?" in "".join(line.words(comma="join")) else "empty label"
            elif r["kind"] == "plant_part" and len(word) < 4:
                issue = "short"
        rows[k] = {**{field: r[field] for field in ("object", "kind", "photo", "box", "possible_pages")},
                   "page": page.name if page else None, "sheet": sheets[page.name] if page else None,
                   "hand": page.var["H"] if page else None, "section": counts.SECTION_OF[r["kind"]][0],
                   "state": state, "reason": reason, "locus": f"{line.page}.{line.num}" if line else None,
                   "label_issue": issue, "sign": sign(r) if r["kind"] == "figure" else None,
                   "page_words": len(paragraph(page)) if page and r["kind"] == "plant" else None}
    summary: Row = {}
    for kind in counts.SECTION_OF:
        these = [v for v in rows.values() if v["kind"] == kind]
        states = Counter(v["state"] for v in these)
        summary[kind] = {"objects": len(these), "states": {x: states[x] for x in ("labelled", "no label", "unclear")},
                         "hands": dict(Counter(v["hand"] or "unknown" for v in these)),
                         "label_exclusions": dict(Counter(v["label_issue"] for v in these if v["label_issue"])),
                         "reasons": dict(Counter(v["reason"] for v in these))}
    targets = [by_name[p] for p in sorted({r["page"] for r in rows.values() if r["kind"] == "plant" and r["page"]})]
    summary["plant"]["paragraphs"] = {
        "distinct_pages": len(targets), "empty": sum(not paragraph(p) for p in targets),
        "words_kept": sum(len(paragraph(p)) for p in targets),
        "words_with_question_mark": sum("?" in w for p in targets for line in p.lines if line.kind.startswith("P")
                                        for w in line.words(comma="join"))}
    sources = ["data/sheets.csv", "data/image_pages.csv", "data/open/text/ZL3b-n.txt",
               "results/d1/boxes.json", "results/d1/usable_map.json", "results/d1/usable_crops.json",
               "results/d1/plan-all.json", "results/d1/calls.jsonl"]
    return {"sources": {s: sha256(steps.ROOT / s) for s in sources}, "counts": summary, "crops": rows}


def offer(rows: Rows) -> Offers:
    def keys(kind: str) -> list[str]:
        return sorted(k for k, r in rows.items() if r["kind"] == kind)
    return {"M1": [[x, y] for x, y in combinations(keys("figure"), 2) if rows[x]["sign"] != rows[y]["sign"]],
            "M2": [[x, y] for x, y in product(keys("plant_part"), keys("plant"))]}
