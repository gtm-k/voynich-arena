"""Create labelled ground truth on open parchment, upstream of location and cutting."""

from __future__ import annotations

import random
from itertools import cycle

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, label  # type: ignore[import-untyped]

from routes.v import bands, pictures
from routes.v.design import SEED, Row

PRIMARY = 60
WIDTH = 2660
HEIGHT = 2 * bands.RADIUS
BASE = HEIGHT // 2 + 12


def forms(page: Image.Image) -> list[Image.Image]:
    """Donor preparation only. Remove paper and neighbouring letters before planting."""
    tiles = []
    for i, (_, rect) in enumerate(pictures.GLYPHS):
        patch = np.asarray(page.crop(rect).convert("L"), dtype=float)
        smoothed = gaussian_filter(patch, 1.0)
        contrast = np.percentile(smoothed, 80) - smoothed
        # Exclude the neighbours under the tall loops, on both sides of each t.
        for index, x, y in ((4, 36, 78), (5, 34, 47), (6, 55, 52), (7, 55, 60)):
            if i == index:
                contrast[y:, x:] = 0
        if i in (6, 7):
            contrast[60:, :17] = 0
        mask, count = label(contrast > 15, structure=np.ones((3, 3)))
        if not count:
            raise ValueError("empty donor")
        main = np.bincount(mask.ravel())[1:].argmax() + 1
        strength = np.where(mask == main, np.clip(contrast * 3, 48, 150), 0)
        alpha = Image.fromarray(strength.astype("uint8"))
        if not (box := alpha.getbbox()):
            raise ValueError("empty donor")
        tiles.append(alpha.crop(box))
    return tiles


def paper(donor: Image.Image) -> Image.Image:
    patch = donor.crop(pictures.PAPER).convert("L").point(lambda x: 204 + x // 24)
    strip = Image.new("L", (WIDTH, HEIGHT))
    for x in range(0, WIDTH, patch.width):
        for y in range(0, HEIGHT, patch.height):
            strip.paste(patch, (x, y))
    return strip


def glyph(tile: Image.Image, scale: float, stretch: float, faint: bool) -> Image.Image:
    size = round(tile.width * scale * stretch), round(tile.height * scale)
    a = tile.resize(size, Image.Resampling.NEAREST)
    if faint:
        a = a.point(lambda x: max(36, round(0.5 * x)) if x else 0)
    box = a.getbbox()
    if box is None:
        raise ValueError("blank transplant")
    return a.crop(box)


def normalized(im: Image.Image, rect: list[int]) -> list[int]:
    return [round(10000 * v / (im.width if i % 2 == 0 else im.height)) for i, v in enumerate(rect)]


def bridge(strip: Image.Image, pair: list[list[int]], body: int) -> None:
    """Extend into both bodies. The added stroke must contact both fragments."""
    y = BASE - body // 2
    pixels = np.asarray(strip)[y]
    xs = [np.flatnonzero(pixels[r[0] : r[2]] < 194) + r[0] for r in pair]
    if not all(len(z) for z in xs):
        raise ValueError("no ink to bridge")
    ImageDraw.Draw(strip).line((int(xs[0][-1]), y, int(xs[1][0]), y), fill=120, width=2)


def write_line(
    strip: Image.Image,
    donors: list[Image.Image],
    rng: random.Random,
    pair: tuple[int, int],
    gap: int,
    body: int,
    stretch: float,
    faint: bool,
    join: bool,
    weight: int,
) -> tuple[list[str], int, list[list[int]]]:
    seq = rng.choices([0, 2, 4, 8, 9, 10, 11, 12], k=17)
    pos = rng.randint(4, 11)
    seq[pos:pos] = pair
    signs = [pictures.GLYPHS[i][0] for i in seq]
    tiles = [glyph(donors[i], body / 24, stretch if j in (pos, pos + 1) else 1, faint) for j, i in enumerate(seq)]
    if weight > 1:
        tiles = [a.filter(ImageFilter.MaxFilter(weight)) for a in tiles]
    x = max(100, (WIDTH - sum(a.width for a in tiles) - len(seq) * body) // 2)
    rects: list[list[int]] = []
    for j, (sign, tile) in enumerate(zip(signs, tiles, strict=True)):
        y = BASE - (body if sign == "y" else tile.height)
        if j == pos + 1:
            x = rects[-1][2] + gap
        if x + tile.width > WIDTH - 4 or y < 2 or y + tile.height > HEIGHT - 2:
            raise ValueError("planted line overflow")
        strip.paste(0, (x, y), tile)
        rects.append([x, y, x + tile.width, y + tile.height])
        x += tile.width + rng.randint(body // 5, body)
    if join:
        bridge(strip, rects[pos : pos + 2], body)
    return signs, pos, rects


def plant(
    background: Image.Image,
    donors: list[Image.Image],
    rng: random.Random,
    pair: tuple[int, int],
    gap: int,
    body: int,
    stretch: float,
    faint: bool,
    join: bool,
    size: int,
    line: int,
    weight: int,
) -> tuple[Row, Image.Image]:
    """Write a mixed line. Labels and all boxes stay outside the observer packet."""
    strip = background.copy()
    signs, pos, rects = write_line(strip, donors, rng, pair, gap, body, stretch, faint, join, weight)
    centers = [500]
    view = bands.numbered(strip, centers, 1)
    boxes = [normalized(view, [x0 + bands.MARGIN, y, r + bands.MARGIN, b]) for x0, y, r, b in rects]
    truth = dict(
        boxes=boxes[pos : pos + 2],
        body=body,
        gap=0 if join else gap / body,
        join=join,
        window=[dict(sign=c, box=box) for c, box in zip(signs, boxes, strict=True)],
        faint=faint,
    )
    site = dict(
        page="plant",
        line=1,
        band=500,
        total=1,
        text="".join(signs),
        start=pos,
        pair=signs[pos : pos + 2],
        size=size,
        truth=truth,
        copy="",
        plant=line,
    )
    return site, view


# Indices in GLYPHS. Eight of twelve context pairs start with l, close to the
# natural sample (106/157). The ch bench occupies a single window entry.
TALL = [(0, 4), (2, 6), (1, 5), (3, 7), (0, 6), (2, 4), (1, 7), (3, 5)]
CONTEXT = [
    (14, 16),
    (15, 13),
    (11, 10),
    (15, 16),
    (14, 8),
    (0, 4),
    (15, 13),
    (14, 16),
    (11, 9),
    (15, 8),
    (14, 13),
    (11, 10),
]


def strips(t: int, pilot_step: int = 0, *, attempt: int = 1) -> list[tuple[Row, Image.Image]]:
    """Cross size with horizontal variation. Every successive two strips make a comparison."""
    rng = random.Random(SEED + {0: 2 + attempt, 2: 623, 3: 933}[t])
    source = pictures.photo("004_1r.jpg")
    donors, background = forms(source), paper(source)
    result: list[tuple[Row, Image.Image]] = []
    pairs = cycle(CONTEXT if t == 3 else TALL)
    for i in range({0: 6, 2: PRIMARY, 3: PRIMARY + 4}[t]):
        pair = next(pairs)
        near = [0, 1, 6, 9, 12][i % 5]
        joined = i % 5 == 0
        step = pilot_step or (24 if t == 2 or (t == 0 and i % 2) else 12 if i < PRIMARY else 6)
        for arm in (0, 1):
            body = rng.choice([20, 24, 28, 32])
            # Cross printed height with faintness and stretch within both arms.
            size = [60, 96, 72, 84][(i // 4) % 4]
            stretch = (0.70 if (i // 2 + arm) % 2 else 1.35) * rng.uniform(0.95, 1.05)
            gap = round(body * (near + arm * step) / 24)
            if joined and not arm:
                gap = 2
            result.append(
                plant(
                    background,
                    donors,
                    rng,
                    pair,
                    gap,
                    body,
                    stretch,
                    bool((i + arm) % 2),
                    joined and arm == 0,
                    size,
                    len(result),
                    (5 if t else 3) if (i // 3 + arm) % 2 else 1,
                )
            )
    return result


def ideal_row(site: Row) -> Row:
    return dict(unclear=False, recognised=False, body=site["truth"]["body"], window=site["truth"]["window"])


def visible_gap(card: Image.Image, site: Row) -> float:
    """Independently count empty rendered columns around the planted midpoint."""
    truth = site["truth"]
    strip_width = WIDTH + 2 * bands.MARGIN
    a, b = truth["boxes"]
    centre_twice = round((a[2] + b[0]) * strip_width / 10000)
    pad = round(truth["body"] * 0.35)
    left_x = round(a[0] * strip_width / 10000) - pad
    right_x = round(b[2] * strip_width / 10000) + pad
    width = right_x - left_x
    printed = round(width * site["size"] / truth["body"])
    # Use pixel centres in the actual rounded paste rectangle, even for a one-pixel gap.
    k = (card.width - printed) // 2 + (centre_twice - 2 * left_x) * printed // (2 * width)
    blank = np.asarray(card).min(axis=0) >= 245
    if not blank[k]:
        return 0.0
    left = right = k
    while left > 0 and blank[left - 1]:
        left -= 1
    while right + 1 < card.width and blank[right + 1]:
        right += 1
    return float((right - left + 1) / site["size"])
