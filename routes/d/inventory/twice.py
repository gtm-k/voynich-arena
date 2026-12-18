"""Is a drawing of one photo also on another photo? Photos can show the same page, or an edge of the page beside it.

Each crop's box is cut from its photo. A coarse search finds the most similar place on each photo near it, by the
correlation of grey values. There a finer picture is compared, with small turns and sizes, because small crops reach
high coarse values by chance. A control shows that the test sees a repeat: the same cut, searched in its own photo
after that photo was turned by 1.3 degrees and made 3% smaller.
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt
from PIL import Image

COARSE, FINE = 8, 3                            # photos are made so many times smaller
NEAR = 2                                       # photos at most this far away in the order of the book
TWICE = 0.9                                    # share of its own control: from here on, the drawing is shown twice
Grey = npt.NDArray[np.float64]


def grey(im: Image.Image, smaller: float) -> Grey:
    size = (max(8, round(im.width / smaller)), max(8, round(im.height / smaller)))
    return np.asarray(im.convert("L").resize(size, Image.Resampling.BOX), dtype=np.float64)


def _correlate(place: Grey, cut: Grey) -> Grey:
    """Sum of the products of the cut and each part of the place that has its size."""
    shape = [-(-n // 60) * 60 for n in place.shape]                       # sizes that the transform handles fast
    product = np.fft.rfft2(place, shape) * np.conj(np.fft.rfft2(cut, shape))
    return np.fft.irfft2(product, shape)[:place.shape[0] - cut.shape[0] + 1, :place.shape[1] - cut.shape[1] + 1]


def likeness(cut: Grey, place: Grey) -> tuple[float, int, int]:
    """The highest correlation of the cut with any part of the place, and the left and top pixel of that part."""
    if cut.shape[0] > place.shape[0] or cut.shape[1] > place.shape[1]:
        return 0.0, 0, 0
    flat, template, centred = np.ones_like(cut), cut - cut.mean(), place - place.mean()
    total = _correlate(centred, flat)
    spread = _correlate(centred ** 2, flat) - total ** 2 / cut.size
    lowest = cut.size * 2.0 ** 2               # an even place has no drawing and would give any value
    value = _correlate(centred, template) / np.sqrt(
        np.maximum(spread, lowest) * max(float((template ** 2).sum()), lowest))
    top, left = np.unravel_index(int(value.argmax()), value.shape)
    return float(value[top, left]), int(left), int(top)


def repeat(photo: Image.Image, box: tuple[int, int, int, int], place: Image.Image) -> float:
    """How much the most similar place looks like the box, from 0 to 1, in the finer picture."""
    cut = photo.crop(box)
    small = grey(place, COARSE)
    _, left, top, size = max((*likeness(grey(cut, COARSE / s), small), s) for s in (0.92, 1.0, 1.08))
    edge = 120
    x, y = left * COARSE, top * COARSE
    part = grey(place.crop((max(0, x - edge), max(0, y - edge), min(place.width, x + round(cut.width * size) + edge),
                            min(place.height, y + round(cut.height * size) + edge))), FINE)
    inner = (cut.width // 12, cut.height // 12, cut.width - cut.width // 12, cut.height - cut.height // 12)
    return max(likeness(grey(cut.rotate(turn, Image.Resampling.BILINEAR).crop(inner), FINE / s), part)[0]
               for turn in (-2, -1, 0, 1, 2) for s in (size - 0.04, size - 0.02, size, size + 0.02, size + 0.04))


def _photo(job: tuple[str, list[dict[str, Any]], list[str], str]) -> dict[str, dict[str, Any]]:
    name, rows, others, folder = job
    with Image.open(Path(folder) / f"{name}.jpg") as im:
        photo = im.convert("L")
    turned = photo.rotate(1.3, Image.Resampling.BILINEAR, expand=True)
    turned = turned.resize((round(turned.width * 0.97), round(turned.height * 0.97)))
    out: dict[str, dict[str, Any]] = {}
    for r in rows:
        out[r["id"]] = {"control": round(repeat(photo, tuple(r["pixels"]), turned), 3), "best": 0.0, "photo": ""}
    for other in others:
        with Image.open(Path(folder) / f"{other}.jpg") as im:
            place = im.convert("L")
        for r in rows:
            value = round(repeat(photo, tuple(r["pixels"]), place), 3)
            if value > out[r["id"]]["best"]:
                out[r["id"]].update(best=value, photo=other)
    return out


def shown_twice(value: dict[str, Any]) -> bool:
    return bool(value["best"] >= TWICE * value["control"])


def search(rows: list[dict[str, Any]], photos: list[str], folder: Path, workers: int = 10) -> dict[str, Any]:
    """For each crop, the most similar place on the photos near its own one."""
    number = {p: int(p.split("_")[0]) for p in photos}
    jobs = [(name, [r for r in rows if r["photo"] == name],
             [p for p in photos if p != name and abs(number[p] - number[name]) <= NEAR], str(folder))
            for name in sorted({r["photo"] for r in rows})]
    with ProcessPoolExecutor(workers) as pool:
        found = {i: v for part in pool.map(_photo, jobs) for i, v in part.items()}
    return {"limit": TWICE, "near": NEAR, "crops": dict(sorted(found.items()))}
