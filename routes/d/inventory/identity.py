"""Which crops show the same drawing, and which show writing that some model has boxed.

Both belong to the photo and not to one crop: two crops of a photo can show the same strokes.
"""
from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any

import numpy as np
from numpy.typing import NDArray

from routes.d.inventory.mask import margin_of, pixel_box

SAME = 0.5                        # of the smaller box: from here on, a crop does not say which drawing is meant
Row = dict[str, Any]


def _area(box: Sequence[float]) -> float:
    return max(0.0, box[2] - box[0]) * max(0.0, box[3] - box[1])


def _common(a: Sequence[float], b: Sequence[float]) -> float:
    return _area([max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])])


def alike(a: Row, b: Row) -> bool:
    """Do two crops of one photo share at least half of the smaller box? A box inside a larger one always does."""
    return bool(a["photo"] == b["photo"]
                and _common(a["box"], b["box"]) >= SAME * min(_area(a["box"]), _area(b["box"])))


def composites(rows: Sequence[Row]) -> set[str]:
    """Crops that hold at least half of each of two drawings that are not alike."""
    out = set()
    for r in rows:
        held = [x for x in rows if x is not r and x["photo"] == r["photo"]
                and _common(x["box"], r["box"]) >= SAME * _area(x["box"])]
        if any(not alike(a, b) for n, a in enumerate(held) for b in held[n + 1:]):
            out.add(r["id"])
    return out


def object_ids(rows: Sequence[Row]) -> dict[str, str]:
    """One object id for all crops that are alike, directly or over a third one. Composite crops have none."""
    several = composites(rows)
    single = [r for r in rows if r["id"] not in several]
    group = {r["id"]: r["id"] for r in single}
    for n, a in enumerate(single):
        for b in single[n + 1:]:
            if group[a["id"]] != group[b["id"]] and alike(a, b):
                old, new = sorted((group[a["id"]], group[b["id"]]), reverse=True)
                group = {k: new if v == old else v for k, v in group.items()}
    return {k: f"object-{v}" for k, v in group.items()}


def best(rows: Sequence[Row]) -> str:
    """The crop that stays for an object: the smallest box, because it shows the least of other drawings."""
    return str(min(rows, key=lambda r: (_area(r["box"]), r["id"]))["id"])


def covered(pixels: Sequence[int], boxes: Iterable[Sequence[float]], width: int, height: int,
            wide: bool) -> NDArray[np.bool_]:
    """The pixels of a crop that lie in the boxes. "wide": with the margin that a mask has."""
    x0, y0, x1, y1 = pixels
    area = np.zeros((y1 - y0, x1 - x0), dtype=bool)
    for b in boxes:
        left, top, right, low = pixel_box(b, width, height, margin_of(b, width, height) if wide else 0)
        area[max(0, top - y0):max(0, low - y0), max(0, left - x0):max(0, right - x0)] = True
    return area


def exposed(pixels: Sequence[int], painted: Iterable[Sequence[float]], writing: Iterable[Sequence[float]],
            width: int, height: int) -> int:
    """Pixels of writing boxes that a crop shows unpainted. "painted" are the boxes that its picture has masks for."""
    hidden, marked = covered(pixels, painted, width, height, True), covered(pixels, writing, width, height, False)
    return int((marked & ~hidden).sum())
