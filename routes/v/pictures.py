"""Geometry in pixels. Donor boxes on f1r and one unpainted stem on f1v are calibration only."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from routes.v.design import PHOTOS, Row, photos

SIZE = (1200, 760)
# Absolute boxes chosen on open calibration donors only. No measured target contributes.
PAPER = (1100, 250, 1460, 430)
STEM = (1485, 2550, 1520, 2890)
GLYPHS = (
    ("y", (847, 530, 882, 591)),
    ("y", (915, 1852, 950, 1900)),
    ("y", (690, 633, 728, 689)),
    ("y", (1120, 711, 1159, 765)),
    ("k", (893, 450, 954, 559)),
    ("k", (1124, 564, 1185, 646)),
    ("t", (989, 746, 1075, 822)),
    ("t", (776, 744, 865, 826)),
    ("o", (968, 626, 1004, 660)),
    ("o", (627, 630, 659, 661)),
    ("a", (1029, 525, 1062, 558)),
    ("r", (1156, 777, 1195, 828)),
    ("s", (751, 487, 796, 568)),
    ("d", (1236, 1223, 1272, 1276)),
    ("l", (1244, 791, 1277, 829)),
    ("l", (1231, 1495, 1264, 1532)),
    ("ch", (1269, 1160, 1326, 1190)),
)


# Geometry only, per thousand of the source. Include numbers on exposed leaves behind the recto.
# A uniform corner cut either exposes the numeral or erases part of a neighbouring writing band.
FOLIOS = {
    1: (812, 53, 855, 89),
    2: (820, 32, 900, 72),
    3: (847, 36, 904, 84),
    4: (820, 34, 870, 66),
    5: (778, 39, 884, 92),
    6: (823, 45, 865, 81),
    7: (800, 46, 851, 80),
    8: (832, 38, 876, 75),
    9: (865, 51, 904, 80),
    11: (818, 34, 937, 74),
    13: (771, 43, 923, 87),
    14: (781, 48, 938, 86),
    16: (875, 41, 930, 81),
    17: (870, 40, 928, 90),
    18: (850, 48, 908, 94),
    19: (804, 57, 925, 98),
    22: (779, 63, 914, 104),
    23: (814, 50, 885, 98),
    24: (824, 46, 908, 83),
    26: (836, 55, 901, 94),
    27: (827, 63, 904, 101),
    28: (805, 56, 872, 96),
    29: (724, 69, 897, 117),
    30: (821, 77, 884, 114),
    31: (827, 78, 891, 117),
    33: (817, 44, 885, 82),
    34: (813, 45, 876, 84),
    36: (752, 43, 874, 93),
    37: (702, 55, 875, 106),
    39: (772, 48, 829, 84),
    40: (791, 46, 854, 84),
    42: (768, 45, 844, 80),
    43: (771, 32, 842, 74),
    44: (775, 42, 854, 81),
    45: (726, 44, 797, 81),
    46: (733, 44, 808, 81),
    47: (721, 36, 790, 69),
    48: (760, 46, 828, 83),
    50: (813, 50, 876, 91),
    51: (803, 54, 857, 90),
    52: (780, 50, 846, 84),
    53: (711, 34, 788, 75),
    54: (655, 51, 717, 89),
    55: (741, 46, 800, 87),
    58: (825, 34, 897, 74),
    76: (795, 42, 853, 76),
    77: (774, 48, 846, 82),
    79: (742, 61, 818, 95),
    80: (674, 50, 729, 78),
    82: (738, 39, 812, 95),
    87: (715, 36, 779, 77),
    88: (835, 31, 909, 84),
    99: (849, 36, 941, 94),
    103: (807, 30, 869, 56),
    105: (832, 44, 907, 83),
    106: (891, 41, 954, 76),
    107: (862, 29, 916, 54),
    108: (864, 44, 923, 77),
    111: (826, 34, 871, 57),
    112: (810, 37, 925, 80),
    113: (875, 48, 928, 80),
    114: (865, 45, 925, 74),
    116: (744, 39, 804, 62),
}


def hide_numbers(image: Image.Image, page: str) -> None:
    """Remove foliation in memory, identically for the inventory, strips and later reconstructed cuts."""
    if page.endswith("r") and page[1:-1].isdigit() and (rect := FOLIOS.get(int(page[1:-1]))):
        x, y, r, b = rect
        image.paste(
            "white",
            (
                round(x * image.width / 1000),
                round(y * image.height / 1000),
                round(r * image.width / 1000),
                round(b * image.height / 1000),
            ),
        )


def photo(name: str, root: Path = PHOTOS) -> Image.Image:
    """No fallback to a different collection. Reject aliases and non-single-panel photos."""
    p = root / name
    known = {v: k for k, v in photos().items()}
    if name not in known or p.is_symlink() or p.resolve().parent != root.resolve():
        raise ValueError("not an allowed single open photograph")
    with Image.open(p) as source:
        out = source.convert("RGB")
    out.info.clear()
    hide_numbers(out, known[name])
    return out


def outlines(mark: Image.Image, paper: Image.Image) -> tuple[Image.Image, Image.Image]:
    """Place the same real pen fragment just outside or across the centre band."""
    x, y = paper.width // 2, paper.height // 2
    out = []
    for bottom in (y - 6, y + 6):
        a = paper.copy()
        a.paste(mark, (x - mark.width // 2, bottom - mark.height))
        out.append(a)
    return out[0], out[1]


def paint(image: Image.Image) -> Image.Image:
    """Candidate writing mask. Keep strongly green or blue paint, discard brown pen work."""
    r, g, b = np.asarray(image, dtype=np.int16).transpose(2, 0, 1)
    return Image.fromarray((255 * (np.maximum(g, b) > r + 12)).astype(np.uint8))


def challenge() -> Row:
    """Can even a perfect reader distinguish the two placements after the mask?"""
    page = photo("004_1r.jpg")
    stem = photo("005_1v.jpg").crop(STEM)
    paper = page.crop(PAPER)
    hits = [0, 0]
    same = 0
    for i in range(20):
        y = i * 13
        strip = stem.crop((0, y, stem.width, y + 72))
        if i % 2:
            strip = Image.blend(paper.crop((0, 0, *strip.size)), strip, 0.5)
        a, b = (paint(x) for x in outlines(strip, paper))
        same += a.tobytes() == b.tobytes()
        hits[0] += a.crop((162, 86, 198, 94)).getbbox() is None
        hits[1] += b.crop((162, 86, 198, 94)).getbbox() is not None
    return {
        "each": 20,
        "miss_correct": hits[0],
        "cross_correct": hits[1],
        "identical": same,
        "pass": min(hits) >= 18,
        "usable": 0,
    }


def ink(source: Image.Image, white: float) -> Image.Image:
    """One pointwise map. No spatial filtering, erasing, or per-sign normalisation."""
    values = np.arange(256, dtype=float)
    lut = np.clip(255 + 3 * (values - white + 12), 0, 255).astype(int)
    return source.convert("L").point(lut.tolist())


def pixels(page: Image.Image, boxes: Sequence[Sequence[int]]) -> list[list[int]]:
    return [
        [
            round(x * page.width / 10000),
            round(y * page.height / 10000),
            round(r * page.width / 10000),
            round(b * page.height / 10000),
        ]
        for x, y, r, b in boxes
    ]


def crop_bounds(rects: Sequence[Sequence[int]], body: float, size: int) -> tuple[int, int, int, int] | None:
    """Shared source geometry for the renderer and prospective position errors."""
    if not 10 <= body <= 60 or not 54 <= size <= 108:
        return None
    first, second = rects
    left, right = first[0], second[2]
    top, bottom = min(r[1] for r in rects), max(r[3] for r in rects)
    if (
        left >= second[0]
        or first[2] >= right
        or right - left > 11 * body
        or bottom - top > 7 * body
        or any(min(r - x, b - y) < 4 for x, y, r, b in rects)
    ):
        return None
    pad = round(body * 0.35)
    if (
        round((right - left + 2 * pad) * size / body) > SIZE[0] - 40
        or round((bottom - top + 2 * pad) * size / body) > SIZE[1] - 40
    ):
        return None
    return left - pad, top - pad, right + pad, bottom + pad


def render(
    strip: Image.Image,
    boxes: Sequence[Sequence[int]],
    body: float,
    size: int,
    fractions: list[float] | None = None,
) -> Image.Image | None:
    """One continuous rectangle in original coordinates. The facing edges never define the cut."""
    rects = pixels(strip, boxes)
    region = crop_bounds(rects, body, size)
    if region is None:
        return None
    x, y, r, b = region
    if x < 0 or y < 0 or r > strip.width or b > strip.height:
        return None
    neighborhood = strip.crop(
        (
            max(0, x - round(body)),
            max(0, y - round(body)),
            min(strip.width, r + round(body)),
            min(strip.height, b + round(body)),
        )
    )
    a = np.asarray(neighborhood.convert("L"))
    # Paper sample outside the entire padded crop.
    u, v = min(x, round(body)), min(y, round(body))
    mask = np.ones(a.shape, dtype=bool)
    mask[v : v + b - y, u : u + r - x] = False
    if not mask.any():
        return None
    cut = ink(strip.crop(region), float(np.percentile(a[mask], 75)))
    for x0, t, h, d in rects:
        dark = np.asarray(cut.crop((x0 - x, t - y, h - x, d - y))) < 245
        if fractions is not None:
            fractions.append(float(dark.mean()))
        if not dark.any():
            return None
    w, h = round(cut.width * size / body), round(cut.height * size / body)
    out = Image.new("L", SIZE, 255)
    out.paste(cut.resize((w, h), Image.Resampling.NEAREST), ((SIZE[0] - w) // 2, (SIZE[1] - h) // 2))
    return out


def labelled(card: Image.Image, height: int) -> Image.Image:
    """Add a separate measurement strip after the nuisance checks. No writing is covered."""
    out = Image.new("L", (SIZE[0], SIZE[1] + 64), 255)
    out.paste(card)
    draw = ImageDraw.Draw(out)
    font = ImageFont.load_default(size=19)
    for x in range(0, SIZE[0], 20):
        y = SIZE[1]
        draw.line((x, y, x, y + (16 if x % 100 == 0 else 8)), 0, width=2)
        if x % 100 == 0:
            draw.text((x + 3, y + 14), str(x), fill=0, font=font)
    draw.text((SIZE[0] // 2, SIZE[1] + 49), f"Body = {height} px", fill=0, font=font, anchor="mm")
    return out
