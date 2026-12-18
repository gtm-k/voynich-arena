"""Calibration on complete f1r strips. Only one word on the numbered row changes."""

import math
from collections import Counter
from functools import lru_cache
from itertools import accumulate

import numpy as np
from numba import njit
from PIL import Image
from scipy.ndimage import find_objects, gaussian_filter, label, minimum_filter, uniform_filter

from arena.core.ivtff import read_pages
from routes.g import text
from routes.v import address, bands, calibration, design, packets, pictures
from routes.v.design import Row

# Hand-set search windows in f1r source pixels. Band, offset,
# EVA, enclosing search rectangle, cut column in the existing parchment gap.
SEEDS = [
    (7, 0, "od", 773, 1044, 840, 1107, 804),
    (4, 16, "ol", 1203, 786, 1279, 830, 1240),
    (7, 8, "ol", 1116, 1065, 1189, 1110, 1151),
    (8, 20, "ol", 1321, 1159, 1394, 1201, 1356),
    (9, 12, "ol", 1037, 1244, 1117, 1295, 1075),
    (11, 14, "ol", 1196, 1493, 1264, 1537, 1231),
    (13, 38, "ol", 2095, 1686, 2182, 1730, 2141),
    (15, 26, "ol", 1633, 1847, 1708, 1893, 1670),
    (16, 5, "ol", 746, 1914, 815, 1957, 781),
    (17, 23, "ol", 1554, 1999, 1631, 2051, 1593),
    (23, 7, "ol", 798, 2601, 866, 2649, 835),
    (27, 6, "ol", 785, 2943, 868, 2990, 829),
    (18, 5, "ol", 780, 2077, 857, 2117, 820),
    (24, 19, "ol", 1237, 2695, 1310, 2739, 1275),
    (11, 38, "al", 2211, 1501, 2296, 1550, 2252),
    (19, 30, "ol", 1784, 2193, 1861, 2245, 1821),
    (24, 32, "ol", 1778, 2730, 1847, 2782, 1815),
    (25, 36, "ol", 1887, 2821, 1971, 2874, 1929),
    (4, 17, "lo", 1241, 787, 1318, 832, 1279),
    (2, 25, "ar", 1622, 581, 1710, 635, 1660),
    (5, 20, "ar", 1352, 871, 1435, 916, 1394),
    (8, 34, "da", 1883, 1147, 1972, 1201, 1927),
    (11, 1, "da", 702, 1494, 774, 1543, 736),
    (12, 28, "od", 1758, 1574, 1851, 1629, 1802),
    (13, 10, "od", 1025, 1671, 1109, 1724, 1066),
    (14, 0, "da", 553, 1751, 633, 1811, 589),
    (16, 9, "od", 931, 1901, 1003, 1955, 970),
    (16, 26, "od", 1727, 1899, 1801, 1963, 1764),
    (20, 12, "da", 1088, 2235, 1174, 2292, 1130),
    (22, 26, "od", 1450, 2503, 1529, 2562, 1487),
    (25, 14, "da", 1053, 2760, 1138, 2813, 1097),
    (26, 7, "od", 790, 2851, 876, 2907, 832),
    (26, 8, "dy", 834, 2851, 909, 2918, 874),
    (28, 1, "cha", 2019, 3011, 2125, 3051, 2079),
    (2, 9, "or", 966, 600, 1048, 662, 1004),
]

# Source index, target gap in whole columns, print height, local body.
PILOT = [
    [[3, 20, 60, 20], [11, 42, 84, 28]],
    [[4, 20, 96, 24], [10, 32, 72, 24]],
    [[5, 32, 56, 28], [12, 46, 84, 28]],
    [[9, 20, 72, 24], [7, 32, 96, 24]],
    [[28, 27, 84, 28], [20, 41, 84, 28]],
    [[24, 26, 96, 24], [27, 38, 72, 24]],
]
MAIN = [
    [[5, 25, 84, 28], [12, 39, 84, 28]],
    [[4, 16, 72, 24], [10, 28, 96, 24]],
    [[8, 27, 84, 28], [12, 41, 56, 28]],
    [[4, 6, 72, 24], [11, 21, 84, 28]],
    [[9, 26, 96, 24], [1, 38, 72, 24]],
    [[4, 17, 96, 24], [7, 29, 72, 24]],
    [[7, 22, 96, 24], [18, 34, 72, 24]],
    [[9, 13, 96, 24], [18, 25, 96, 24]],
    [[13, 15, 80, 20], [7, 30, 96, 24]],
    [[3, 17, 80, 20], [16, 27, 60, 20]],
    [[1, 26, 72, 24], [9, 38, 96, 24]],
    [[7, 20, 72, 24], [18, 32, 72, 24]],
    [[3, 14, 80, 20], [16, 24, 80, 20]],
    [[10, 16, 96, 24], [1, 28, 96, 24]],
    [[4, 21, 96, 24], [10, 33, 72, 24]],
    [[5, 14, 56, 28], [11, 28, 84, 28]],
    [[3, 10, 80, 20], [10, 24, 72, 24]],
    [[3, 15, 60, 20], [2, 35, 56, 28]],
    [[16, 20, 60, 20], [8, 42, 84, 28]],
    [[14, 20, 84, 28], [8, 34, 56, 28]],
    [[14, 26, 84, 28], [12, 40, 84, 28]],
    [[2, 20, 56, 28], [11, 34, 84, 28]],
    [[9, 25, 96, 24], [1, 37, 72, 24]],
    [[2, 24, 84, 28], [11, 38, 56, 28]],
    [[4, 24, 96, 24], [12, 42, 84, 28]],
    [[3, 19, 60, 20], [16, 29, 60, 20]],
    [[8, 28, 56, 28], [13, 30, 80, 20]],
    [[4, 9, 72, 24], [7, 21, 72, 24]],
    [[5, 21, 84, 28], [16, 25, 60, 20]],
    [[13, 10, 80, 20], [2, 28, 84, 28]],
    [[9, 21, 72, 24], [1, 33, 96, 24]],
    [[14, 29, 56, 28], [11, 43, 56, 28]],
    [[4, 12, 96, 24], [12, 28, 56, 28]],
    [[13, 20, 80, 20], [2, 42, 56, 28]],
    [[5, 30, 56, 28], [11, 44, 56, 28]],
    [[3, 9, 80, 20], [13, 19, 60, 20]],
    [[14, 19, 84, 28], [8, 33, 56, 28]],
    [[4, 10, 72, 24], [18, 22, 96, 24]],
    [[2, 21, 56, 28], [10, 30, 96, 24]],
    [[7, 23, 72, 24], [18, 35, 72, 24]],
    [[24, 24, 96, 24], [20, 42, 84, 28]],
    [[32, 12, 72, 24], [29, 24, 96, 24]],
    [[23, 26, 96, 24], [25, 38, 96, 24]],
    [[33, 17, 84, 28], [22, 31, 84, 28]],
    [[21, 13, 84, 28], [20, 27, 84, 28]],
    [[28, 22, 56, 28], [20, 36, 84, 28]],
    [[33, 25, 56, 28], [21, 39, 84, 28]],
    [[30, 20, 72, 24], [27, 32, 72, 24]],
    [[33, 28, 56, 28], [25, 36, 96, 24]],
    [[33, 21, 84, 28], [31, 35, 84, 28]],
    [[28, 21, 56, 28], [20, 35, 84, 28]],
    [[24, 14, 96, 24], [34, 26, 96, 24]],
    [[23, 24, 96, 24], [32, 36, 72, 24]],
    [[33, 29, 56, 28], [22, 43, 56, 28]],
    [[29, 23, 96, 24], [27, 35, 72, 24]],
    [[30, 10, 96, 24], [26, 22, 96, 24]],
    [[28, 15, 84, 28], [20, 29, 84, 28]],
    [[28, 30, 56, 28], [20, 44, 84, 28]],
    [[33, 14, 56, 28], [31, 28, 56, 28]],
    [[29, 22, 96, 24], [34, 34, 72, 24]],
    [[23, 33, 72, 24], [26, 39, 96, 24]],
    [[24, 12, 96, 24], [31, 21, 84, 28]],
    [[30, 15, 72, 24], [26, 21, 96, 24]],
    [[32, 18, 96, 24], [34, 24, 96, 24]],
]


@lru_cache(maxsize=1)
def words():
    return [line.words for line in text.load(design.ROOT) if line.page == design.PILOT]


def target(index):
    n, at, raw, *_ = SEEDS[index]
    row = words()[n - 1]
    line = "".join(row)
    signs = address.SIGN.findall(raw)
    if (
        line[at : at + len(raw)] != raw
        or len(signs) != 2
        or at + len(signs[0]) in accumulate(map(len, row))
        or at not in {m.start() for m in address.SIGN.finditer(line)}
    ):
        raise ValueError("outside a word")
    return dict(page="plant", line=n, start=at, text=line, pair=signs, copy="", source=index)


@lru_cache(maxsize=1)
def independent():
    page = next(p for p in read_pages(design.ROOT / "data/open/text/IT2a-n.txt") if p.name == design.PILOT)
    return [design.clean(line.raw)[0] for line in page.lines if line.kind.startswith("P")]


def agreed(site):
    """Match the unique fragment on the same IT line. Its offset can differ from ZL."""
    context = packets.context(site)
    if context:
        before, after = context
        fragment = before + "".join(site["pair"]) + after
        line = independent()[site["line"] - 1]
        if "?" not in fragment and line.find(fragment) == line.rfind(fragment) != -1:
            return dict(site, text=line, start=line.index(fragment) + len(before))
    raise ValueError("disputed control context")


def issue(site, strip, boxes, body):
    """Judge the locator's actual padded rectangle. A clipped control never goes to a grader."""
    region = pictures.crop_bounds(pictures.pixels(strip, boxes), body, site["size"])
    if region is None:
        return None
    x, y, r, d = region
    for a, t, b, bottom in pictures.pixels(strip, site["truth"]["boxes"]):
        if a < x or t < y or b > r or bottom > d:
            return None
    return pictures.render(strip, boxes, body, site["size"])


def contours(im, threshold=245):
    """The two largest eight-connected strokes. Half-open bounds, ignoring stray specks."""
    marks, n = label(np.asarray(im) < threshold, structure=np.ones((3, 3)))
    if n < 2:
        raise ValueError("missing stroke")
    areas = np.bincount(marks.ravel())[1:]
    blobs = find_objects(marks)
    return sorted([[x.start, y.start, x.stop, y.stop] for y, x in [blobs[j] for j in np.argsort(areas)[-2:]]])


def offset(box, dx, dy):
    x, y, r, b = box
    return [x + dx, y + dy, r + dx, b + dy]


def isolate(strip, line):
    """Disjoint windows on f1r for the locator only. Preserve the 380-pixel coordinate system."""
    centers = [round(3766 * c / 1000) for c in bands.table()[design.PILOT]]
    x = np.arange(strip.width) - bands.MARGIN

    def boundary(n):
        # Follow the sloping row across the 24/25 boundary and avoid the four close ascenders.
        if n == 24:
            return np.rint(2754 + 0.033 * (x - 1100))
        if n == 0 or n == len(centers):
            return 0 if n == 0 else 3766
        return {1: 598, 3: 743, 15: 1897, 27: 3000}.get(n, (centers[n - 1] + centers[n]) // 2)

    y = np.arange(strip.height)[:, None] + centers[line - 1] - bands.RADIUS
    keep = (y >= boundary(line - 1)) & (y < boundary(line))
    return Image.fromarray(np.where(keep[:, :, None], np.asarray(strip), 255))


def seam(gray, center, side, amount):
    """Follow light paper between rows. Allow the path to follow sloping baselines."""
    y = np.arange(len(gray))[:, None]
    blur = gaussian_filter(gray, 1.1)
    delta = np.maximum(0, uniform_filter(blur, 25) - minimum_filter(blur, 5))
    delta[:, amount:] = np.maximum(delta[:, amount:], delta[:, :-amount])
    cost = delta**2 + 0.025 * (y - center - side * 44) ** 2
    cost[(y - center) * side < 22] = 1e6
    cost[(y - center) * side > 79] = 1e6
    return trace(cost.T.copy())


@njit
def trace(cost):
    cost[:, 0] = cost[:, -1] = np.inf
    back = np.zeros_like(cost, dtype=np.int32)
    for i in range(1, len(cost)):
        for j in range(1, cost.shape[1] - 1):
            k = j
            if cost[i - 1, j - 1] < cost[i - 1, k]:
                k = j - 1
            if cost[i - 1, j + 1] < cost[i - 1, k]:
                k = j + 1
            cost[i, j] += cost[i - 1, k]
            back[i, j] = k
    path = np.empty(len(cost), dtype=np.int32)
    path[-1] = np.argmin(cost[-1])
    for i in range(len(cost) - 1, 0, -1):
        path[i - 1] = back[i, path[i]]
    return path


def paper(rgb, cut, width):
    """Sample unmarked nearby paper, retain grain, match the local colour at both joins."""
    local = rgb[:, cut - 160 : cut + 160].astype(float)
    gray = local.mean(axis=2)
    smooth = gaussian_filter(gray, 1.2)
    clean = minimum_filter(smooth - uniform_filter(smooth, 21), size=(7, width))
    yy, xx = np.where(clean[4:-4, width:-width] > -7)
    if not len(yy):
        raise ValueError("no clear paper")
    rng = np.random.default_rng(design.SEED + cut)
    grain = local - gaussian_filter(local, (2, 2, 0))
    samples = rng.integers(0, len(yy), (len(rgb) + 6) // 7)
    texture = np.concatenate(
        [grain[yy[i] + 1 : yy[i] + 8, xx[i] + width - width // 2 : xx[i] + 2 * width - width // 2] for i in samples]
    )[: len(rgb)]
    rim = local[:, 156:164]
    base = gaussian_filter(np.percentile(rim, 60, axis=1), (4, 0))
    return np.clip(np.rint(base[:, None, :] + texture), 0, 255).astype(np.uint8)


def shift(view, cut, amount, first, second, line):
    """Copy columns unchanged through the right end of the row. Feather the paper margins."""
    if amount <= 0 or not first[2] <= cut <= second[0]:
        raise ValueError("cut must fall in clear paper")
    end = 2490 + bands.MARGIN
    top = min(first[1], second[1])
    bottom = max(first[3], second[3])
    mid = (top + bottom) // 2
    y0, y1 = mid - 110, mid + 151
    rgb = np.array(view.crop((0, y0, end, y1)))
    src = rgb[:, cut:end]
    gray = np.asarray(Image.fromarray(src).convert("L"), float)
    slope = 0.033 if line >= 22 else 0.016 if 13 <= line <= 21 else -0.008
    center = 110 + np.arange(gray.shape[1]) * slope
    upper, lower = (seam(gray, center, d, amount) for d in (-1, 1))
    # Hold the complete two sign boxes and a border on the translated side.
    width = second[2] + amount - cut + 10
    upper[:width] = np.minimum(upper[:width], top - y0 - 6)
    lower[:width] = np.maximum(lower[:width], bottom - y0 + 6)
    yy = np.arange(len(rgb))[:, None]
    mask = np.minimum(yy - upper, lower - yy)
    mask = np.minimum(mask, np.arange(src.shape[1])[::-1])
    alpha = np.clip(mask / 5, 0, 1)[:, :, None]
    moved = np.concatenate((paper(rgb, cut, amount), src[:, :-amount]), axis=1)
    # Source and destination boundaries follow the same path through blank paper.
    blend = alpha * (moved.astype(float) - src) + src
    out = view.copy()
    out.paste(Image.fromarray(np.rint(blend).astype(np.uint8)), (cut, y0))
    return out


def native(page, index):
    site = target(index)
    n, _, _, x, y, r, b, cut = SEEDS[index]
    guide = bands.table()[design.PILOT]
    view = bands.numbered(page, guide, n)
    dy = bands.RADIUS - round(page.height * guide[n - 1] / 1000)
    gray = np.asarray(page.crop((x, y, r, b)).convert("L"))
    threshold = int(np.percentile(gray, 75)) - 30
    boxes = [offset(box, x + bands.MARGIN, y + dy) for box in contours(gray, threshold)]
    a, z = boxes
    if any(min(w - u, h - v) < 14 for u, v, w, h in boxes) or z[0] <= a[2]:
        raise ValueError("incomplete sign")
    site.update(band=guide[n - 1], total=len(guide))
    return site, view, boxes, threshold, cut + bands.MARGIN


def make(page, index, gap, size, body):
    site, view, (a, b), threshold, cut = native(page, index)
    small = next((box for sign, box in zip(site["pair"], (a, b), strict=True) if sign in ("o", "a")), None)
    if small is None and site["pair"] != ["d", "y"]:
        raise ValueError("missing body height reference")
    height = small[3] - small[1] if small else 24
    if body != (20 if height <= 22 else 28 if height >= 26 else 24):
        raise ValueError("body height differs from measured ink")
    amount = gap - (b[0] - a[2])
    edited = shift(view, cut, amount, a, b, site["line"])
    moved = offset(b, amount, 0)
    if edited.crop(moved).tobytes() != view.crop(b).tobytes() or edited.crop(a).tobytes() != view.crop(a).tobytes():
        raise ValueError("altered sign")
    boxes = [calibration.normalized(view, box) for box in (a, moved)]
    site.update(size=size, truth=dict(boxes=boxes, body=body, gap=gap / body, threshold=threshold, columns=amount))
    return site, edited


def prove(site: Row, strip: Image.Image):
    """Independently recover the two strokes on both rasters. Ignore disconnected flecks."""
    truth = site["truth"]
    body = truth["body"]
    a, b = pictures.pixels(strip, truth["boxes"])
    gap = b[0] - a[2]
    if gap / body != truth["gap"]:
        raise ValueError("wrong blank column count")
    x, y, r, d = pictures.crop_bounds([a, b], body, site["size"])
    crop = strip.crop((x, y, r, d))
    gray = np.asarray(crop.convert("L"))
    found = [offset(rect, x, y) for rect in contours(gray, truth["threshold"])]
    if found != [a, b]:
        raise ValueError(f"ink moved: {found} vs {[a, b]}")
    card = issue(site, strip, truth["boxes"], body)
    if card is None:
        raise ValueError("missing card")
    # At an integer print scale the first tone representing paper is the
    # renderer's lookup of the source ink cutoff in this same neighbourhood.
    around = np.asarray(strip.crop((x - body, y - body, r + body, d + body)).convert("L"))
    mask = np.ones(around.shape, bool)
    mask[body:-body, body:-body] = False
    white = float(np.percentile(around[mask], 75))
    tone = int(255 + 3 * (truth["threshold"] - white + 12))
    if not 0 < tone < 255:
        raise ValueError("clipped cutoff")
    zoom = site["size"] / body
    if not zoom.is_integer():
        raise ValueError("fractional zoom")
    scale = int(zoom)
    left = (card.width - crop.width * scale) // 2
    top = (card.height - crop.height * scale) // 2
    expected = [offset([q * scale for q in offset(box, -x, -y)], left, top) for box in (a, b)]
    if contours(card, tone) != expected:
        raise ValueError("card contours changed")
    return card


def controls(pilot: bool):
    deck = PILOT if pilot else MAIN
    if len(deck) != (6 if pilot else 64) or sum(all("l" in SEEDS[i][2] for i, *_ in g) for g in deck[:60]) != (
        4 if pilot else 40
    ):
        raise ValueError("control count or sign mix")
    all_items = [(i, gap) for d in (PILOT, MAIN) for group in d for i, gap, *_ in group]
    if len(set(all_items)) != len(all_items):
        raise ValueError("reused edited strip")
    page = pictures.photo("004_1r.jpg")
    result = []
    for j, pair in enumerate(deck):
        group = [make(page, *spec) for spec in pair]
        (a, _), (b, _) = group
        if abs(b["truth"]["gap"] - a["truth"]["gap"] - (0.5 if j < 60 else 0.25)) > 1e-12:
            raise ValueError("wrong separation")
        for site, strip in group:
            if packets.boxes(site, ideal(agreed(site))) != site["truth"]["boxes"]:
                raise ValueError("ambiguous planted address")
            prove(site, strip)
        result.append(group)
    return result


def ideal(site):
    """Only the two central boxes are known. Other entries are for checking text alignment."""
    items = []
    for m in address.SIGN.finditer(site["text"]):
        offset = m.start() - site["start"]
        box = site["truth"]["boxes"][int(offset > 0)] if offset in (0, len(site["pair"][0])) else None
        items.append(dict(sign=m.group(), box=box))
    return dict(unclear=False, recognised=False, body=site["truth"]["body"], window=items)


def check_deal(piles, sites, families):
    if Counter(k for pile in piles for k in pile) != Counter(k for g in families for k in g):
        raise ValueError("changed assignment")
    for pile in piles:
        lines = [sites[k]["line"] for k in pile if sites[k]["page"] == "plant"]
        if len(lines) != len(set(lines)) or any(len(set(pile) & set(g)) > 1 for g in families):
            raise ValueError("shared donor line or comparison")


def distribute(rng, sites, families, load):
    """A whole donor line and a comparison are both exclusion groups, including copies."""
    appearances = Counter(site["line"] for site in sites.values() if site["page"] == "plant")
    count = max(
        math.ceil(sum(map(len, families)) / load), max(map(len, families)), max(appearances.values(), default=0)
    )
    for _ in range(100):
        piles = [[] for _ in range(count)]
        lines = [set() for _ in piles]
        rng.shuffle(families)
        for family in sorted(families, key=lambda g: sites[g[0]]["page"] != "plant"):
            rng.shuffle(family)
            used = set()
            for k in family:
                line = sites[k]["line"] if sites[k]["page"] == "plant" else None
                choices = [i for i in range(count) if i not in used and line not in lines[i] and len(piles[i]) < load]
                if not choices:
                    break
                rng.shuffle(choices)
                i = min(choices, key=lambda j: len(piles[j]))
                piles[i].append(k)
                used.add(i)
                if line is not None:
                    lines[i].add(line)
            else:
                continue
            break
        else:
            for pile in piles:
                rng.shuffle(pile)
            check_deal(piles, sites, families)
            return piles
    raise ValueError("no separated deal")
