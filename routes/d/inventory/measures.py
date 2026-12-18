"""Numbers of findings.md that come from no other file: the trial of 1, 2 and 4 photos in a call, and hidden shares."""
from __future__ import annotations

import statistics
from collections import Counter
from typing import Any

import numpy as np
from numpy.typing import NDArray

from routes.d.inventory import steps
from routes.d.inventory.calls import stored_reply
from routes.d.inventory.mask import pixel_box

GRID = (1500, 2000)               # width and height on which the trial's boxes are compared
GROWN = 12                        # grid pixels: 0.6% of the height


def covered(writing: list[dict[str, Any]], margin: int = 0) -> NDArray[np.bool_]:
    out = np.zeros((GRID[1], GRID[0]), dtype=bool)
    for d in writing:
        x0, y0, x1, y1 = pixel_box(d["box"], *GRID, margin)
        out[y0:y1, x0:x1] = True
    return out


def inside(a: list[dict[str, Any]], b: list[dict[str, Any]]) -> float:
    """Share of the writing area of a that lies in the writing boxes of b, grown by the margin."""
    own = covered(a)
    return float((own & covered(b, GROWN)).sum() / own.sum())


def trial() -> dict[str, Any]:
    """Each photo of the trial against itself in another mode (1, 2 or 4 photos in a call)."""
    got: dict[str, dict[int, dict[str, Any]]] = {}
    for run, about in steps.load("plan-trial.json").items():
        data = stored_reply(steps.OUT, run)
        for k, (photo, _, _) in enumerate(about["panels"]):
            if data:
                got.setdefault(photo, {})[len(about["panels"])] = data["images"][k]
    modes = Counter(m for by_mode in got.values() for m in by_mode)
    shares = {f"{p}: {i} in {j}": round(inside(x["writing"], y["writing"]), 4)
              for p, by_mode in got.items() for i, x in by_mode.items() for j, y in by_mode.items() if i != j}
    kinds = {p: {m: dict(sorted(Counter(d["kind"] for d in x["drawings"]).items())) for m, x in by_mode.items()}
             for p, by_mode in got.items()}
    return {"photos_by_mode": dict(sorted(modes.items())), "drawings_by_photo_and_mode": kinds,
            "same_drawing_counts": all(len({str(c) for c in by_mode.values()}) == 1 for by_mode in kinds.values()),
            "margin_of_height": GROWN / GRID[1], "writing_inside_other_run": shares,
            "least": min(shares.values()), "most": max(shares.values())}


def hidden() -> dict[str, Any]:
    rows = steps.load("crop_map.json")["crops"]
    out = {}
    for kind in sorted({r["kind"] for r in rows}):
        v = [r["masked_share"] for r in rows if r["kind"] == kind]
        out[kind] = {"crops": len(v), "median_hidden": round(statistics.median(v), 4),
                     "hidden_by_more_than_60_percent": sum(x > steps.HIDDEN for x in v)}
    return out


def write() -> dict[str, Any]:
    got = {"trial": trial(), "hidden_share_by_kind": hidden()}
    steps.save("measures.json", got)
    return got
