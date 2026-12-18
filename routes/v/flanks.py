"""A second observer reads one enlarged band at each frozen interruption."""

import random
from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path

from PIL import Image, ImageDraw

from routes.v import bands, design, packets, pages, pictures, reader, scoring, starts
from routes.v.design import Row

LOAD = 24
PILOT = "reader-pilot-2"
# Existing f1r word gaps. Band, left and right per thousand, unspaced ZL offset.
FORMAT = ((1, 337, 342, 10), (2, 319, 323, 9), (3, 336, 341, 11), (4, 316, 321, 10))


def geometry(plan: Row, answers: Row) -> Row:
    """Every original mark, including uncertain addresses. Strip all first-stage readings."""
    if set(answers) != set(plan["controls"]) | set(plan["pages"]):
        raise ValueError("incomplete layout")
    result = {}
    for k, row in answers.items():
        if k in plan["pages"] and plan["pages"][k]["copy"]:
            continue
        marks = [{field: m[field] for field in ("line", "left", "right")} for m in row.get("marks", [])]
        result[k] = dict(row, marks=marks)
    return result


def enlarge(page: Image.Image, center: int, mark: Row, constructed: bool) -> Image.Image:
    """Use the two reported edges without snapping to an expected obstacle or a ZL space."""
    left, right = [round(mark[k] * page.width / 1000) for k in ("left", "right")]
    y = round(center * page.height / 1000)
    radius, margin, zoom = (44, 252, 3) if constructed else (104, 450, 2)
    x, r = max(left - margin, 0), min(right + margin, page.width)
    if not 0 <= left < right <= page.width or not 0 < y < page.height:
        raise ValueError("mark outside page")
    source = page.crop((x, y - radius, r, y + radius))
    strip = source.resize((source.width * zoom, source.height * zoom), Image.Resampling.LANCZOS)
    out = Image.new("RGB", (strip.width + 48, strip.height + 48), "white")
    out.paste(strip, (24, 24))
    draw = ImageDraw.Draw(out)
    for edge in (left, right):
        u = 24 + (edge - x) * zoom
        for v, sign in [(23, -1), (out.height - 24, 1)]:
            draw.polygon([(u, v), (u - 9, v + 18 * sign), (u + 9, v + 18 * sign)], fill="black")
    for u in (0, out.width - 23):
        draw.rectangle((u, out.height // 2 - 2, u + 22, out.height // 2 + 2), fill="black")
    return out


def constructed_pages(plan: Row, pilot: bool):
    """Rebuild constructed pages in original generation order. Return only unlabelled pixels."""
    stock = pages.planted(pilot, 2 if pilot else 1)
    for k, truth in plan["controls"].items():
        image, known = next(stock)
        if truth != known:
            raise ValueError("changed crossing key")
        count = max(x["line"] for x in truth)
        # Recover the guide positions from the two printed black ticks on the left.
        ticks = [i for i in range(pages.HEIGHT) if image.getpixel((pages.SIDE - 2, i + 40)) == (0, 0, 0)]
        centers = [round(i * 1000 / pages.HEIGHT) for i in ticks[::2]]
        if len(centers) != count:
            raise ValueError("missing guide")
        yield k, (image.crop((pages.SIDE, 40, image.width - pages.SIDE, 40 + pages.HEIGHT)), centers)


def prepare(base: Path | None, plan: Row, rows: Row, pilot: bool) -> Row:
    rng = random.Random(design.SEED + (8101 if pilot else 8102))
    key = {
        packets.name(rng): [k, i]
        for k in (*plan["controls"], *plan["pages"])
        if k in rows
        for i in range(len(rows[k]["marks"]))
    }
    if not key or len(key) != sum(len(row["marks"]) for row in rows.values()):
        raise ValueError("missing strip")
    checks = {packets.name(rng): list(item) for item in FORMAT} if pilot else {}
    stock = dict(constructed_pages(plan, pilot))
    photos, guides = design.photos(), bands.table()
    calls = []
    for pile in packets.distribute(rng, [[k] for k in (*key, *checks)], LOAD):
        wanted = defaultdict(list)
        for code in pile:
            if code in checks:
                n, left, right, _ = checks[code]
                wanted[design.PILOT].append((code, dict(line=n, left=left, right=right)))
            else:
                k, i = key[code]
                wanted[k].append((code, rows[k]["marks"][i]))
        images = {}
        for k, items in wanted.items():
            if k in stock:
                page, centers = stock[k]
            else:
                p = k if k == design.PILOT else plan["pages"][k]["page"]
                page, centers = pictures.photo(photos[p]), guides[p]
            for code, mark in items:
                images[code] = enlarge(page, centers[mark["line"] - 1], mark, k in stock)
        calls.append(packets.packet(base, packets.name(rng), ((k, images[k]) for k in pile), "flank", {}))
    return dict(key=key, format=checks, calls=packets.revised(calls))


def merge(rows: Row, key: Row, replies: Row) -> Row:
    expected = Counter((k, i) for k, row in rows.items() for i in range(len(row["marks"])))
    if Counter(map(tuple, key.values())) != expected or replies.keys() != key.keys():
        raise ValueError("strip mapping is not one-to-one")
    updated = deepcopy(rows)
    for code, (k, i) in key.items():
        row = replies[code]
        mark = updated[k]["marks"][i]
        updated[k]["recognised"] |= row["recognised"]
        for field in ("before", "after"):
            mark[field] = "??????" if row["unclear"] or row.get("lost") else row[field]
    return updated


def evaluate(plan: Row, rows: Row, deck: Row, replies: Row, pilot: bool) -> Row:
    extra = deck["format"]
    if replies.keys() != deck["key"].keys() | extra.keys():
        raise ValueError("missing or extra strip reply")
    updated = merge(rows, deck["key"], {k: replies[k] for k in deck["key"]})
    checks = reader.pilot_check(plan, updated) if pilot else reader.control(plan["controls"], updated)
    passed = checks["pass"] and checks["address_pass"]
    report = dict(controls=checks, quality=scoring.quality(list(deck["key"]), replies))
    if pilot:
        lines = [dict(text=s) for s, _ in design.index()[design.PILOT]]
        lines[0]["other_lines"] = reader.other_lines("ZL").get(design.PILOT, ())
        report["format"] = scoring.quality(list(extra), replies)
        report["format"]["joined"] = sum(
            not replies[k]["unclear"] and reader.join(lines, n, replies[k]) == at for k, (n, _, _, at) in extra.items()
        )
    report["pass"] = passed
    if not passed:
        report["sentence"] = "The start reading missed a control. The comparison stops."
    elif pilot:
        report["sentence"] = (
            "The start pilot passed on constructed pages at 3×. It does not test the main photographs at 2×."
        )
    else:
        report["starts"] = starts.evaluate(plan["pages"], updated, reader.corpus("ZL"))
        report["sentence"] = report["starts"]["sentence"]
    return report
