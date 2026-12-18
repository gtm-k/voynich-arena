"""Step 5: what a label test could work with, from counts only. No label text is read here."""
from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence
from typing import Any

from arena.core.ivtff import Page
from routes.d.inventory.photos import SECTIONS, Photo

NEEDED = 100                      # distinct legal assignments that SPEC section 6 asks for


def label_lines(pages: Sequence[Page]) -> dict[str, dict[str, int]]:
    """Number of label lines by locus type (L and one letter) for each page of the three sections."""
    return {p.name: dict(sorted(Counter(x.kind for x in p.lines if x.kind.startswith("L")).items()))
            for p in pages if p.var.get("I") in SECTIONS}


def log10_permutations(blocks: Sequence[int]) -> float:
    """log10 of the number of ways to move labels about inside their blocks."""
    return sum(math.lgamma(n + 1) for n in blocks) / math.log(10)


def pairs_across(blocks: Sequence[int]) -> int:
    """Pairs of objects from two different blocks."""
    total = sum(blocks)
    return (total * total - sum(n * n for n in blocks)) // 2


def fewest_matched(blocks: Sequence[int]) -> int | None:
    """The least number of matched objects in one block that can give 100 assignments: n (n-1) ... for the largest."""
    n, ways = max(blocks, default=0), 1
    for k in range(1, n + 1):
        ways *= n - k + 1
        if ways >= NEEDED:
            return k
    return None


def groups(shown: dict[str, tuple[str, ...]]) -> list[tuple[list[str], list[str]]]:
    """Photos that share a page, or may share one, with all their pages. Counts are compared only for whole groups."""
    out: list[tuple[set[str], set[str]]] = []
    for photo, pages in shown.items():
        photos, every = {photo}, set(pages)
        rest = []
        for p, q in out:
            if q & every:
                photos, every = photos | p, every | q
            else:
                rest.append((p, q))
        out = [*rest, (photos, every)]
    return [(sorted(p), sorted(q)) for p, q in out]


def capped(blocks: Sequence[int], most: int) -> list[int]:
    """The blocks after taking one from the largest until they hold at most so many."""
    out = list(blocks)
    while sum(out) > most:
        out[out.index(max(out))] -= 1
    return out


KINDS = {"pharma_parts": ("P", "Lf", "plant_part"), "pharma_jars": ("P", "Lc", "jar"),
         "zodiac_figures": ("Z", "Lz", "figure")}


def photographed(pages: Sequence[Page], shown: dict[str, tuple[str, ...]],
                 boxes: dict[str, Counter[str]]) -> dict[str, Any]:
    """The second count: only pages with a photo, and no more objects than the photos have boxes.

    Where a group of photos has fewer boxes than label lines, the missing ones are taken from its largest page. The
    count does not know which label has no box.
    """
    section, labels = {p.name: p.var.get("I") for p in pages}, label_lines(pages)
    every = groups(shown)
    seen = {q for _, g in every for q in g}
    plants = sum(1 for _, g in every for q in g if section[q] == "H")
    several = [{"pages": g, "plants": n} for photos, g in every
               if (n := sum(boxes[p]["plant"] for p in photos)) > sum(section[q] == "H" for q in g)]
    out: dict[str, Any] = {
        "basis": "pages with a photo, and no more objects than boxes; which label belongs to which box is not settled",
        "herbal_pages": plants, "more_plants_than_herbal_pages": several,
        "pages_without_photo": sorted(p for p, c in labels.items() if c and p not in seen)}
    fewer: list[dict[str, Any]] = []
    more: list[dict[str, Any]] = []
    for name, (sign, line, box) in KINDS.items():
        blocks: list[int] = []
        for photos, g in every:
            rows = [labels[q].get(line, 0) for q in g if section[q] == sign]
            found = sum(boxes[p][box] for p in photos)
            if rows and found != sum(rows):
                (fewer if found < sum(rows) else more).append(
                    {"pages": g, "kind": box, "boxes": found, "label_lines": sum(rows)})
            blocks += [n for n in capped(rows, found) if n]
        out[name] = {"objects_with_label_line_and_box_at_most": sum(blocks), "blocks": len(blocks),
                     "possible_pairs": sum(blocks) * plants if name == "pharma_parts" else pairs_across(blocks),
                     "unit": "objects x herbal pages" if name == "pharma_parts" else "pairs of objects on two pages",
                     "log10_permutations_in_blocks": round(log10_permutations(blocks), 1)}
        if name == "pharma_parts":
            out[name]["pairs_part_with_part_on_another_page"] = pairs_across(blocks)
    for photos, g in every:
        rows, found = [sum(labels[q].values()) for q in g if q in labels], sum(boxes[p]["label"] for p in photos)
        if found < sum(rows):
            fewer.append({"pages": g, "kind": "label", "boxes": found, "label_lines": sum(rows)})
    out["fewer_boxes_than_label_lines"], out["more_drawings_than_label_lines"] = fewer, more
    return out


# Section of each kind, and the start of the locus types that can be its label. Herbal pages have few, of any type.
# The photos 165 and 166 show three different plants, and data/image_pages.csv gives them the two pages f90r1 and f90r2.
# So at least one is on the other side. With photo 167 there are four plants, and the fold-out has four pages.
F90 = ("f90r1", "f90r2", "f90v2", "f90v1")
SECTION_OF = {"plant_part": ("P", "Lf"), "figure": ("Z", "Lz"), "plant": ("H", "L")}


def source_map(usable: dict[str, dict[str, Any]], pages: Sequence[Page], photos: Sequence[Photo],
               sheets: dict[str, str]) -> dict[str, Any]:
    """Where each usable crop comes from, and the counts for phase 7.

    A page is certain only if the photo can show one page of the section in which that kind of drawing stands. The
    label lines are the ones of the possible pages, by number and without their text; none is joined to a drawing.
    """
    page = {p.name: p for p in pages}
    shown = {p.name: tuple(dict.fromkeys(F90 + p.pages)) if set(p.pages) & set(F90) else p.pages for p in photos}
    group = {x: g for names, g in groups(shown) for x in names}
    out: dict[str, Any] = {}
    for ident, r in sorted(usable.items()):
        sign, line = SECTION_OF[r["kind"]]
        possible = [q for q in shown[r["photo"]] if page[q].var.get("I") == sign]
        out[ident] = {"object": r["object"], "kind": r["kind"], "photo": r["photo"], "box": r["box"],
                      "page": possible[0] if len(possible) == 1 else "unresolved", "possible_pages": possible,
                      "page_group": group[r["photo"]], "sheets": sorted({sheets[q] for q in possible}),
                      "label_lines_possible": [f"{q}.{x.num}" for q in possible for x in page[q].lines
                                               if x.kind.startswith(line)]}
    return {"warning": "FOR THE PROGRAM ONLY. This file names photos and pages. It must never be put into an input "
                       "folder of a matcher or of any other model, and no prompt may quote it.",
            "counts": {k: _certain([x for x in out.values() if x["kind"] == k], page, SECTION_OF[k][1])
                       for k in SECTION_OF},
            "crops": out}


def _certain(rows: Sequence[dict[str, Any]], page: dict[str, Page], line: str) -> dict[str, Any]:
    """Objects with a certain page, and how many of them can have a label line at most, page by page."""
    by_page = Counter(r["page"] for r in rows if r["page"] != "unresolved")
    labels = {q: sum(x.kind.startswith(line) for x in page[q].lines) for q in by_page}
    open_groups = Counter(" ".join(r["possible_pages"]) for r in rows if r["page"] == "unresolved")
    return {"objects": len(rows), "with_certain_page": sum(by_page.values()),
            "of_them_with_label_at_most": sum(min(n, labels[q]) for q, n in by_page.items()),
            "by_page": dict(sorted(by_page.items())), "page_unresolved": dict(sorted(open_groups.items()))}


def summary(pages: Sequence[Page], drawings: dict[str, Counter[str]]) -> dict[str, Any]:
    """What the transliteration alone gives: label lines, not objects. "photographed" has the count with boxes.

    "drawings": boxes by kind, for each photo. Pages can stand on two photos, so boxes can count twice.
    """
    section = {p.name: p.var.get("I") for p in pages}
    labels = label_lines(pages)

    def blocks(sign: str, kind: str) -> list[int]:
        return [c[kind] for p, c in labels.items() if section[p] == sign and c.get(kind)]
    parts, jars, signs = blocks("P", "Lf"), blocks("P", "Lc"), blocks("Z", "Lz")
    herbal = sum(1 for p in section.values() if p == "H")
    boxes: Counter[str] = sum(drawings.values(), Counter())
    out: dict[str, Any] = {"basis": "label lines of the transliteration; no drawing is checked against them",
                           "label_lines_by_page": labels, "herbal_pages": herbal, "boxes_by_kind": dict(boxes),
                           "boxes_by_photo": {k: dict(v) for k, v in drawings.items()},
                           "herbal_label_lines": sum(sum(c.values()) for p, c in labels.items() if section[p] == "H")}
    for name, b, pairs in (("pharma_parts", parts, sum(parts) * herbal), ("pharma_jars", jars, pairs_across(jars)),
                           ("zodiac_figures", signs, pairs_across(signs))):
        out[name] = {"label_lines": sum(b), "blocks": len(b), "largest_block": max(b, default=0),
                     "possible_pairs": pairs, "log10_permutations_in_blocks": round(log10_permutations(b), 1),
                     "fewest_matched_in_one_block_for_100": fewest_matched(b)}
    out["pharma_parts"]["unit"] = f"{sum(parts)} label lines x {herbal} herbal pages"
    out["pharma_jars"]["unit"] = out["zodiac_figures"]["unit"] = "pairs of label lines on two pages"
    out["pharma_parts"]["pairs_part_with_part_on_another_page"] = pairs_across(parts)
    return out
