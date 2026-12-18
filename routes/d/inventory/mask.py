"""Masks over writing, and the cut of a drawing from its photo.

A mask is the writing box with a margin around it, painted with the colour of the bare page near it.
"""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray

Pixels = NDArray[np.uint8]
PixelBox = tuple[int, int, int, int]              # left, top, right, bottom; right and bottom are outside

MARGIN = 0.2                      # of the shorter side of a writing box, around it
MARGIN_RANGE = (0.002, 0.008)     # the margin's limits, of the photo's height
RING = 0.012                      # of the photo's height: where the local background is measured


def pixel_box(box: Sequence[float], width: int, height: int, margin: int = 0) -> PixelBox:
    """The box in whole pixels, rounded outwards, with a margin, kept inside the photo."""
    return (max(0, int(np.floor(box[0] * width)) - margin), max(0, int(np.floor(box[1] * height)) - margin),
            min(width, int(np.ceil(box[2] * width)) + margin), min(height, int(np.ceil(box[3] * height)) + margin))


def margin_of(box: Sequence[float], width: int, height: int) -> int:
    """A small word in a ring gets a small margin, so that the figure beside it stays visible."""
    low, high = (limit * height for limit in MARGIN_RANGE)
    short = min((box[2] - box[0]) * width, (box[3] - box[1]) * height)
    return round(min(high, max(low, MARGIN * short)))


def background(photo: Pixels, box: PixelBox, ring: int) -> Pixels:
    """The median colour of the brighter half of the pixels around the box: page or paint, not ink."""
    x0, y0, x1, y1 = box
    h, w = photo.shape[:2]
    ox0, oy0, ox1, oy1 = max(0, x0 - ring), max(0, y0 - ring), min(w, x1 + ring), min(h, y1 + ring)
    keep = np.ones((oy1 - oy0, ox1 - ox0), dtype=bool)
    keep[y0 - oy0:y1 - oy0, x0 - ox0:x1 - ox0] = False
    around = photo[oy0:oy1, ox0:ox1][keep]
    if not len(around):
        around = photo[y0:y1, x0:x1].reshape(-1, 3)
    light = around.sum(axis=1, dtype=np.int64)
    colour: Pixels = np.median(around[light >= np.median(light)], axis=0).astype(np.uint8)
    return colour


def mask_writing(photo: Pixels, writing: Sequence[Sequence[float]]) -> tuple[Pixels, NDArray[np.bool_]]:
    """The photo with every writing box painted over, and the map of painted pixels. The input is not changed."""
    h, w = photo.shape[:2]
    ring = max(2, round(RING * h))
    out, painted = photo.copy(), np.zeros((h, w), dtype=bool)
    for box in writing:
        x0, y0, x1, y1 = pixel_box(box, w, h, margin_of(box, w, h))
        out[y0:y1, x0:x1] = background(photo, (x0, y0, x1, y1), ring)
        painted[y0:y1, x0:x1] = True
    return out, painted


def uncovered(painted: NDArray[np.bool_], writing: Sequence[Sequence[float]]) -> list[int]:
    """Numbers of the writing boxes that the mask does not cover completely. It must be empty."""
    h, w = painted.shape
    out = []
    for n, box in enumerate(writing):
        x0, y0, x1, y1 = pixel_box(box, w, h)
        if not painted[y0:y1, x0:x1].all():
            out.append(n)
    return out
