"""Single-pilot design trials. No measured main replies or outcomes enter these calculations."""

import random
from collections import defaultdict
from itertools import product

import numpy as np
from PIL import Image

from routes.v import (
    calibration,
    design,
    grading,
    operating,
    pictures,
    reader,
    real_lines,
    scoring,
    sensitivity,
    starts,
    stats,
)
from routes.v.design import Row


def admit(result: Row) -> bool:
    n = result["trials"]
    high = result["97"]
    return (
        n == 20000
        and 10 * high["joint"] >= 9 * n
        and 10 * result["85"]["joint"] <= n
        and 5 * high["powered"] >= 4 * high["joint"]
    )


def correct(lines: list[Row], n: int, at: int, p: float) -> float:
    """Replenish omitted signs outward, then take six EVA characters, as in the original challenge."""
    text = lines[n - 1]["text"]
    rng = random.Random(f"{design.SEED}:{text}:{at}:{p}")
    left, right = sensitivity.streams(text, at)
    alphabet = sensitivity.alphabet(tuple(x["text"] for x in lines))
    good = 0
    for _ in range(sensitivity.SAMPLES):
        a = sensitivity.draw(rng, left, alphabet, 1 - p, "mixed")[::-1]
        b = sensitivity.draw(rng, right, alphabet, 1 - p, "mixed")
        mark = dict(before="".join(s for s, _ in a)[-6:], after="".join(s for s, _ in b)[:6])
        good += reader.join(lines, n, mark) == at
    return good / sensitivity.SAMPLES


def band_draws(rng, lines, n, count, p):
    """A draw in [p*join, p) detects a mark but fails the join. A draw >= p misses it."""
    line = lines[n - 1]
    complete = np.ones(count, dtype=bool)
    for at in line["marks"]:
        draw = rng.random(count)
        joined = draw < p * correct(lines, n, at, p)
        complete &= joined
        yield at, joined, True
    for at in line["spaces"]:
        yield at, complete, False


def start_power(rng: operating.Rng, plan: Row, count: int, p: float) -> Row:
    """Count available matches without classifying any start. Withhold even missed bands from the pool."""
    corpus = reader.corpus("ZL")

    def zeros():
        return np.zeros(count, dtype=int)

    sheets = defaultdict(zeros)
    for page in plan["pages"].values():
        if page["copy"]:
            continue
        lines = corpus[page["page"]]
        cases, refs = defaultdict(zeros), defaultdict(zeros)
        for n, line in enumerate(lines, 1):
            if line["opens"]:
                continue
            signs = reader.contexts(line)
            for at, keep, mark in band_draws(rng, lines, n, count, p):
                previous, word = signs[at]
                if previous != "?" and starts.readable(line, at, word):
                    pool = cases if mark else refs
                    pool[3 * at // len(line["text"]), previous] += keep
        for key, values in cases.items():
            sheets[page["sheet"]] += np.minimum(values, refs[key])
    sizes = np.column_stack(list(sheets.values()))
    patterns, counts = np.unique(np.sort(sizes, axis=1), axis=0, return_counts=True)
    powered = sum(
        int(k)
        for row, k in zip(patterns, counts, strict=True)
        if stats.ideal(1, tuple(filter(None, row.tolist())), 9)["pass"]
    )
    return dict(powered=powered, mean_retained=float(sizes.sum(axis=1).mean()), passed=count)


def variants(site, strip):
    """Rasterise the 27 combinations once. Return printed gap and visible cues only for issued cards."""
    truth, size = site["truth"], site["size"]
    a, b = pictures.pixels(strip, truth["boxes"])
    cases = {}
    for i, j, z in product((-1, 0, 1), repeat=3):
        body = truth["body"] * (4 + z) // 4
        boxes = [
            calibration.normalized(strip, real_lines.offset(box, direction * round((box[2] - box[0]) / 2), 0))
            for box, direction in ((a, i), (b, j))
        ]
        card = real_lines.issue(site, strip, boxes, body)
        if card is None:
            cases[i, j, z] = None
            continue
        # Carry the known blank columns through the same nearest-neighbour print rounding.
        x, _, r, _ = pictures.crop_bounds(pictures.pixels(strip, boxes), body, size)
        blank = Image.new("L", (r - x, 1))
        blank.paste(1, (a[2] - x, 0, b[0] - x, 1))
        printed = blank.resize((round(blank.width * size / body), 1), Image.Resampling.NEAREST)
        cases[i, j, z] = np.count_nonzero(printed) / size, scoring.measurements(card, site)
    return cases


def card_table(plan):
    """Index by the two half-width shifts and the scale error. NaN denotes an unissued crop."""
    page = pictures.photo("004_1r.jpg")
    names = list(plan["cue_votes"])
    table = np.full((2 * len(plan["controls"]), 3, 3, 3, 1 + len(names)), np.nan)
    for index, k in enumerate(k for pair in plan["controls"] for k in pair):
        site = plan["sites"][k]
        t = site["truth"]
        actual, strip = real_lines.make(page, site["source"], round(t["gap"] * t["body"]), site["size"], t["body"])
        if actual != site:
            raise ValueError("control differs from reconstructed strip")
        for shifts, result in variants(site, strip).items():
            if result is not None:
                gap, data = result
                table[index, *shifts] = [gap, *(data[name] for name in names)]
    return table


def gap_main(rng, p, plan, table):
    """Location IoU, issued cards and strict orders have separate denominators."""
    sites = [plan["sites"][k] for pair in plan["controls"] for k in pair]
    shape = (operating.TRIALS, len(sites))
    read = rng.random(shape) < p ** np.array([operating.letters(site) for site in sites])
    left, right, scale = (operating.errors(rng, shape, p) for _ in range(3))
    exact = read & (left == 0) & (right == 0)
    passed = exact.sum(axis=1) >= grading.PLANT_RATE * len(sites)
    votes = np.zeros((operating.TRIALS, table.shape[-1] - 1), dtype=np.int16)
    complete = np.zeros(operating.TRIALS, dtype=int)
    correct = np.zeros_like(complete)
    for i in range(0, len(sites), 2):
        a, b = (table[k, left[:, k], right[:, k], scale[:, k]] for k in (i, i + 1))
        issued = read[:, i] & read[:, i + 1] & np.isfinite(a[:, 0]) & np.isfinite(b[:, 0])
        complete += issued
        votes += np.where(issued[:, None], np.sign(b[:, 1:] - a[:, 1:]), 0).astype(np.int16)
        if i < 2 * calibration.PRIMARY:
            correct += issued & (a[:, 0] < b[:, 0]) & (rng.random(operating.TRIALS) < p)
        if i + 2 == 2 * calibration.PRIMARY:
            passed &= (complete >= scoring.MIN_PAIRS) & (correct >= scoring.ORDER_RATE * complete)
            passed &= 2 * np.abs(votes).max(axis=1) < complete
    return passed & (2 * np.abs(votes).max(axis=1) < complete)


def simulate(t: int, pilot: Row, main: Row) -> Row:
    seed = design.SEED + 4000 + t
    rng = np.random.default_rng(seed)
    result: Row = dict(seed=seed, trials=operating.TRIALS)
    table = card_table(main) if t == 3 else None
    for rate in (97, 85):
        p = rate / 100
        if t == 1:
            a, b = (operating.layout(rng, p, plan) for plan in (pilot, main))
        else:
            a = operating.gap_pilot(rng, p, pilot)
            b = gap_main(rng, p, main, table)
            passed, kept, losses = operating.natural(rng, p, main)
            b &= passed
        joint = a & b
        row = dict(pilot=int(a.sum()), main=int(b.sum()), joint=int(joint.sum()), failed=int((~joint).sum()))
        if rate == 97:
            if not joint.any():
                row.update(powered=0, passed=0)
            elif t == 1:
                row.update(start_power(np.random.default_rng(seed + 100), main, int(joint.sum()), p))
            else:
                row.update(operating.retained_power(main, kept[joint]), losses=losses)
        result[str(rate)] = row
        print(t, rate, row, flush=True)
    result["pass"] = admit(result)
    return result
