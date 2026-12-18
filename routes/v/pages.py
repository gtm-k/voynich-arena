"""Whole-page jobs. No mark, space, hypothesis or target string selects a page or enters its instructions."""

from __future__ import annotations

import math
import random
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from routes.v import bands, calibration, design, packets, pictures
from routes.v.design import SEED, Row

HEIGHT = 2400
SIDE = 66
LOAD = 6


def numbered(source: Image.Image, centers: list[int], tint: str = "#edf0ed") -> Image.Image:
    """Keep colour and aspect. Put all guides off the photograph."""
    w = round(HEIGHT * source.width / source.height)
    page = source.resize((w, HEIGHT), Image.Resampling.LANCZOS)
    out = Image.new("RGB", (w + SIDE * 2, HEIGHT + 80), "white")
    out.paste(page, (SIDE, 40))
    draw = ImageDraw.Draw(out)
    font = ImageFont.load_default(size=22)
    for n, c in enumerate(centers, 1):
        y = 40 + round(HEIGHT * c / 1000)
        for x in (0, w + SIDE):
            draw.rectangle((x, y - 12, x + SIDE - 1, y + 12), fill=tint if n % 2 else "white")
            draw.text((x + SIDE // 2, y), str(n), fill="black", font=font, anchor="mm")
            u = SIDE - 12 if not x else x
            draw.line((u, y, u + 11, y), fill="black", width=2)
    for i in range(0, 1001, 25):
        x = SIDE + round(i * w / 1000)
        for y, sign in [(40, -1), (HEIGHT + 40, 1)]:
            draw.line((x, y, x, y + sign * 8), "black", width=2)
            if i % 50 == 0:
                draw.text((x, y + sign * 24), str(i), "black", font=font, anchor="mm")
    return out


def layout(rng: random.Random) -> list[tuple[str, list[int]]]:
    """Balance the same two heights within each obstacle class, independent of intersection."""
    kinds = [0] * 40 + [-1] * 40 + [1] * 32 + [2] * 16 + [3] * 8
    rng.shuffle(kinds)
    heights = {"cross": [20, 24] * 44, "miss": [20, 24] * 20}
    for values in heights.values():
        rng.shuffle(values)
    rows = []
    for n in kinds:
        kind = "cross" if n > 0 else "miss" if n < 0 else "blank"
        rows.append((kind, [heights[kind].pop() for _ in range(abs(n))]))
    return rows


def obstacle(rng: random.Random, page: Image.Image, left: int, right: int, mid: int, kind: str, height: int) -> None:
    bottom = mid + (10 if kind == "cross" else -14)
    top = bottom - height
    color = rng.choice(["#665039", "#98815d", "#857960", "#5e674b"])
    center = (left + right) // 2
    ImageDraw.Draw(page).line(
        [
            (left, top + 3),
            (center, top),
            (right, top + 3),
            (right, bottom - 2),
            (center, bottom),
            (left, bottom - 3),
            (left, top + 3),
        ],
        color,
        width=rng.randint(2, 4),
    )


def put_row(
    rng: random.Random,
    page: Image.Image,
    ink: list[Image.Image],
    line: int,
    mid: int,
    kind: str,
    heights: list[int],
) -> list[Row]:
    seq = rng.choices([0, 2, 8, 9, 10, 11, 12], k=34)
    raw = "".join(pictures.GLYPHS[k][0] for k in seq)
    count = max(1, len(heights))
    positions = sorted(rng.sample([rng.randint(6, 9), rng.randint(15, 18), rng.randint(24, 28)], count))
    x = rng.randint(115, 205)
    truth: list[Row] = []
    for j, k in enumerate(seq):
        tile = calibration.glyph(ink[k], 0.68, rng.uniform(0.88, 1.04), False)
        if j in positions:
            left = x + 18
            right = left + rng.randrange(36, 99)
            x = right + 20
            height = heights[len(truth)] if heights else 0
            if height:
                obstacle(rng, page, left, right, mid, kind, height)
            truth.append(
                dict(
                    kind=kind,
                    line=line,
                    height=height,
                    left=round(left * 1000 / page.width),
                    right=round(right * 1000 / page.width),
                    before=raw[:j],
                    after=raw[j:],
                )
            )
        y = mid + 8 - (16 if pictures.GLYPHS[k][0] == "y" else tile.height)
        if x + tile.width >= page.width:
            raise ValueError("control overflow")
        page.paste((38, 27, 14), (x, y, x + tile.width, y + tile.height), tile)
        x += tile.width + rng.randrange(4, 12)
    return truth


def planted(pilot: bool, attempt: int = 1) -> Iterator[tuple[Image.Image, list[Row]]]:
    rng = random.Random(SEED + (431 if pilot else 432) + 10 * (attempt - 1))
    donor = pictures.photo("004_1r.jpg")
    ink = [x.filter(ImageFilter.MaxFilter(3)) for x in calibration.forms(donor)]
    stock = calibration.paper(donor).crop((0, 0, 1800, 380)).convert("RGB")
    schedule = iter(layout(rng))
    for count in (44, 23, 23, 23, 23):
        page = Image.new("RGB", (stock.width, HEIGHT))
        for y in range(0, HEIGHT, stock.height):
            page.paste(stock, (0, y))
        truth: list[Row] = []
        first = rng.randint(56, 78)
        centers = [first + (20 if count == 44 else 38) * j for j in range(count)]
        for n, c in enumerate(centers, 1):
            truth.extend(put_row(rng, page, ink, n, round(c * HEIGHT / 1000), *next(schedule)))
        yield numbered(page, centers), truth


def frame() -> Row:
    """All eligible open panels with running text, irrespective of any transcription's marks."""
    from arena.core.files import read_csv

    allowed, guides, lines = design.photos(), bands.table(), design.index()
    pages: Row = {}
    for row in read_csv(design.ROOT / "data/sheets.csv"):
        p = row["page"]
        if p not in allowed or p in design.EXCEPTIONAL or p == design.PILOT or not lines.get(p):
            continue
        if len(guides[p]) != len(lines[p]):
            raise ValueError(f"check guides on {p}")
        pages[p] = dict(page=p, sheet=row["sheet"], section=row["section"], lines=len(lines[p]), copy="")
    return pages


def prepare(base: Path | None, pilot: bool = False, attempt: int = 1) -> Row:
    rng = random.Random(SEED + (411 if pilot else 412) + 10 * (attempt - 1))
    pages: Row = {} if pilot else {packets.name(rng): x for x in frame().values()}
    families = {k: [k] for k in pages}
    for k in rng.sample(sorted(pages), math.ceil(len(pages) / 10)):
        alias = packets.name(rng)
        pages[alias] = dict(pages[k], copy=k)
        families[k].append(alias)
    guides, known = bands.table(), design.photos()
    if pilot:
        code = packets.name(rng)
        pages[code] = dict(page=design.PILOT, lines=len(guides[design.PILOT]), copy="")
        families[code] = [code]
    keys: Row = {}
    synthetic = {}
    for image, truth in planted(pilot, attempt):
        code = packets.name(rng)
        keys[code], synthetic[code] = truth, image
    counts = {k: x["lines"] for k, x in pages.items()} | {k: max(x["line"] for x in v) for k, v in keys.items()}

    def attachment(k: str) -> Image.Image:
        if k in synthetic:
            return synthetic[k]
        p = pages[k]["page"]
        return numbered(pictures.photo(known[p]), guides[p], "#f8efdf" if attempt == 2 else "#edf0ed")

    piles = packets.distribute(rng, list(families.values()) + [[k] for k in keys], LOAD)
    calls = [
        packets.packet(
            base, packets.name(rng), ((k, attachment(k)) for k in pile), "read", {k: counts[k] for k in pile}
        )
        for pile in piles
    ]
    return dict(pages=pages, controls=keys, calls=calls)


def profile(plan: Row) -> Row:
    primary = [x for x in plan["pages"].values() if not x["copy"]]
    sections = sorted({x["section"] for x in primary})
    return dict(
        pages=len(primary),
        lines=sum(x["lines"] for x in primary),
        sheets=len({x["sheet"] for x in primary}),
        repeats=len(plan["pages"]) - len(primary),
        sections={
            s: dict(
                pages=sum(x["section"] == s for x in primary),
                lines=sum(x["lines"] for x in primary if x["section"] == s),
            )
            for s in sections
        },
        controls=dict(Counter(r["kind"] for rows in plan["controls"].values() for r in rows)),
        height=HEIGHT,
        calls=len(plan["calls"]),
    )
