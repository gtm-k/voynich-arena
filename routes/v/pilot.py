"""B0 separates locating known words from grading known gaps. No tuning follows."""

from __future__ import annotations

import random
from pathlib import Path
from statistics import median

from PIL import Image

from routes.v import bands, calibration, design, packets, pictures, scoring, stats
from routes.v.design import SEED, Row

# Hand boxes on the first four lines of the open calibration donor, in source pixels.
WORDS = [
    (6, "yk", [(848, 532, 880, 591), (897, 452, 951, 556)]),
    (9, "or", [(971, 630, 1002, 655), (1006, 605, 1041, 657)]),
    (11, "or", [(1024, 712, 1053, 738), (1058, 687, 1095, 741)]),
    (5, "ot", [(753, 816, 786, 838), (794, 746, 860, 826)]),
]


SECOND = [
    (5, 8, "ar", [(873, 890, 907, 919), (911, 856, 948, 927)]),
    (7, 0, "od", [(776, 1074, 804, 1102), (806, 1048, 837, 1103)]),
    (8, 34, "da", [(1886, 1147, 1929, 1196), (1929, 1167, 1968, 1198)]),
    (9, 0, "da", [(562, 1251, 596, 1303), (597, 1274, 629, 1303)]),
]


def prepare(base: Path | None, attempt: int = 1) -> Row:
    rng = random.Random(SEED + 90 + attempt)
    sites: Row = {}
    strips: dict[str, Image.Image] = {}
    cards: dict[str, Image.Image] = {}
    controls: list[list[str]] = []
    for i, (site, strip) in enumerate(calibration.strips(0, attempt=attempt)):
        k = packets.name(rng)
        sites[k], strips[k], cards[k] = site, strip, packets.checked_card(site, strip)
        if i % 2 == 0:
            controls.append([])
        controls[-1].append(k)
    rules = scoring.shortcuts(controls, cards, sites)
    if max(rules.values()) >= 0.75:
        raise ValueError("pilot shortcut")
    natural(rng, sites, strips, attempt)
    keys = list(sites)
    rng.shuffle(keys)
    calls = [packets.location_call(base, rng, keys, sites, strips)]
    return grades(base, rng, controls, sites, calls, rules, attempt)


def natural(rng: random.Random, sites: Row, strips: dict[str, Image.Image], attempt: int) -> None:
    page = pictures.photo("004_1r.jpg")
    centres = bands.table()[design.PILOT]
    lines = design.index()[design.PILOT]
    targets = [(n, *word) for n, word in enumerate(WORDS, 1)] if attempt == 1 else SECOND
    for n, start, pair, rects in targets:
        key = packets.name(rng)
        s = lines[n - 1][0]
        if s[start : start + 2] != pair:
            raise ValueError("changed pilot address")
        view = strips[key] = bands.numbered(page, centres, n)
        dy = bands.RADIUS - round(page.height * centres[n - 1] / 1000)
        boxes = [
            calibration.normalized(view, [x0 + bands.MARGIN, y + dy, r + bands.MARGIN, b + dy]) for x0, y, r, b in rects
        ]
        sites[key] = dict(
            page=design.PILOT,
            line=n,
            text=s,
            start=start,
            pair=list(pair),
            band=centres[n - 1],
            truth=dict(boxes=boxes, body=24),
        )


def grades(
    base: Path | None,
    rng: random.Random,
    controls: list[list[str]],
    sites: Row,
    calls: list[Row],
    rules: Row,
    attempt: int,
) -> Row:
    # Keep the existing anchors, half-body cards and job aliases. Skip the
    # random names and shuffle previously used by the one-body comparison.
    narrow = []
    for _ in controls:
        narrow.append(packets.name(rng))
        packets.name(rng)
    wide = [packets.name(rng) for _ in controls]
    extra = calibration.strips(0, 12, attempt=attempt)
    pairs = []
    images: dict[str, Image.Image] = {}
    labels: Row = {}
    check_cards = {}
    level_sites = {}
    for i, (a, b) in enumerate(controls):
        (first, left), (second, right) = extra[2 * i : 2 * i + 2]
        for key, site, view, code in [(a, first, left, narrow[i]), (b, second, right, wide[i])]:
            level_sites[key] = site
            check_cards[key] = packets.checked_card(site, view)
            labels[code] = site["size"]
            images[code] = pictures.labelled(check_cards[key], site["size"])
        pairs.append([narrow[i], wide[i], first["truth"]["gap"], second["truth"]["gap"]])
    screen = scoring.shortcuts(controls, check_cards, level_sites)
    if max(screen.values()) >= 0.75:
        raise ValueError("pilot shortcut by task")
    for pile in (narrow, None, wide):
        if pile is None:
            rng.shuffle(list(controls))
            packets.name(rng)
            continue
        rng.shuffle(pile)
        calls.append(
            packets.packet(
                base, packets.name(rng), ((k, images[k]) for k in pile), "grade", {k: labels[k] for k in pile}
            )
        )
    if len(calls) != 3:
        raise ValueError("pilot budget")
    return dict(
        pages=[design.PILOT], sites=sites, calls=calls, by_test={"3": pairs}, shortcuts=rules, screens={"3": screen}
    )


def locations(sites: Row, rows: Row) -> Row:
    """Count a natural site only if the production renderer can make the card."""
    found = exact = natural_exact = 0
    body: list[float] = []
    natural_errors: list[float] = []
    page = None
    for k, x in sites.items():
        pair = packets.boxes(x, rows[k])
        if pair and x["page"] == design.PILOT:
            if page is None:
                page = pictures.photo("004_1r.jpg")
            strip = bands.numbered(page, bands.table()[design.PILOT], x["line"])
            if pictures.render(strip, pair, rows[k]["body"], 96) is None:
                pair = None
        if pair:
            found += 1
            exact += scoring.agree(pair, x["truth"]["boxes"])
            error = abs(rows[k]["body"] / x["truth"]["body"] - 1)
            body.append(error)
            if x["page"] != "plant":
                natural_exact += scoring.agree(pair, x["truth"]["boxes"])
                natural_errors.append(error)
    return dict(
        found=found,
        known_words_found=len(natural_errors),
        both_iou_at_least_half=exact,
        median_relative_body_error=scoring.boundary(median(body or [10.0]), 0.15),
        natural_exact=natural_exact,
        natural_body_error=scoring.boundary(median(natural_errors or [10.0]), 0.15),
    )


def evaluate(plan: Row, rows: Row) -> Row:
    """Score only the requested widths against the shared locator and narrow anchors."""
    location = locations(plan["sites"], rows)
    if "by_test" not in plan:
        return outcome(location, scoring.control(0, plan["controls"], rows))
    parts = {k: outcome(location, scoring.control(0, pairs, rows)) for k, pairs in plan["by_test"].items()}
    return dict(by_test=parts, sentence=" ".join(f"Test {k}. {v['sentence']}" for k, v in parts.items()))


def outcome(location: Row, check: Row) -> Row:
    report = dict(location, orders=check["correct"], errors=check["by_level"], median_gap_error=check["median_error"])
    passed = passes(report)
    return {**report, "pass": passed, "sentence": "The pilot passed." if passed else stats.PILOT_FAIL}


MIN_FOUND, MIN_NATURAL, MIN_EXACT, MIN_ORDERS = 10, 2, 9, 5


def passes(report: Row) -> bool:
    return bool(
        MIN_FOUND <= report["found"] <= 16
        and MIN_NATURAL <= report["known_words_found"] <= 4
        and MIN_NATURAL <= report["natural_exact"] <= report["known_words_found"]
        and MIN_EXACT <= report["both_iou_at_least_half"] <= report["found"]
        and 0 <= scoring.boundary(report["median_relative_body_error"], 0.15) <= 0.15
        and 0 <= scoring.boundary(report["natural_body_error"], 0.15) <= 0.15
        and MIN_ORDERS <= report["orders"] <= 6
        and len(report["errors"]) == 2
        and all(0 <= scoring.boundary(e, 0.15) < 0.15 for e in report["errors"])
    )
