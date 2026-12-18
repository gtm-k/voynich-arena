"""Prospective joint control probabilities. No natural outcome is estimated from a photograph."""

from collections import Counter
from itertools import product
from math import prod

import numpy as np
from numpy.typing import NDArray

from routes.v import calibration, grading, packets, pictures, pilot, reader, scoring, sensitivity, stats
from routes.v.design import SEED, Row

TRIALS = 20_000
Mask = NDArray[np.bool_]
Rng = np.random.Generator
Rects = list[tuple[int, int, int, int]]


def layout(rng: Rng, p: float, plan: Row) -> Mask:
    counts = Counter(x["kind"] for v in plan["controls"].values() for x in v)
    n = np.array([counts[k] for k in reader.CLASSES])
    hits = rng.binomial(n, p, (TRIALS, 3))
    # A wrong crossing is displaced beyond tolerance. Each negative error adds one mark.
    observed = n.sum() - hits[:, 1:].sum(axis=1)
    letters = hits[:, 0] * 12
    readable = rng.binomial(letters, p) >= reader.CHARACTERS * letters
    geometry = (hits >= reader.ACCURACY * n).all(axis=1) & (hits[:, 0] >= reader.PRECISION * observed)
    return np.asarray(geometry & readable, dtype=bool)


def letters(site: Row) -> int:
    """Exact characters for plants and for the previous design loss calculation."""
    surrounding = packets.context(site)
    if surrounding is None:
        return 100_000  # No exact address even without reading errors.
    return len("".join(surrounding)) + len("".join(site["pair"]))


def shifted_bounds(truth: Rects, left: int, right: int, scale: int, size: int) -> tuple[int, int, int, int] | None:
    """Displace each incorrect box by half its width. Incorrect heights differ by a quarter."""
    boxes = []
    for (x, y, r, b), shift in zip(truth, (left, right), strict=True):
        dx = shift * round((r - x) / 2)
        boxes.append((x + dx, y, r + dx, b))
    return pictures.crop_bounds(boxes, 24 + 6 * scale, size)


def pilot_crop(truth: Rects, left: int, right: int, scale: int) -> bool:
    """The pilot requires a renderable card and scores IoU separately."""
    return shifted_bounds(truth, left, right, scale, 96) is not None


def usable_crop(truth: Rects, left: int, right: int, scale: int, size: int) -> bool:
    """A natural comparison needs a cut that still contains both whole signs."""
    bounds = shifted_bounds(truth, left, right, scale, size)
    if not bounds:
        return False
    x, y, r, b = bounds
    return all(x <= a and y <= t and c <= r and d <= b for a, t, c, d in truth)


def errors(rng: Rng, shape: tuple[int, ...], p: float) -> NDArray[np.int8]:
    """Independent errors. The two directions are equally probable."""
    u = rng.random(shape)
    return np.where(u < p, 0, np.where(u < (1 + p) / 2, -1, 1)).astype(np.int8)


def gap_pilot(rng: Rng, p: float, plan: Row) -> Mask:
    sites = list(plan["sites"].values())
    real = np.array([x["page"] != "plant" for x in sites])
    shape = (TRIALS, len(sites))
    rates = [
        sensitivity.probability(x, p) if natural else p ** letters(x) for x, natural in zip(sites, real, strict=True)
    ]
    located = rng.random(shape) < rates
    left, right, scale = (errors(rng, shape, p) for _ in range(3))
    boxes = (left == 0) & (right == 0)
    bodies = scale == 0
    anchors = {n: v[-1] for n, v in enumerate(pilot.WORDS, 1)} | {v[0]: v[-1] for v in pilot.SECOND}
    for i in np.flatnonzero(real):
        table = np.zeros((3, 3, 3), dtype=bool)
        for a, b, z in product((-1, 0, 1), repeat=3):
            table[a, b, z] = pilot_crop(anchors[sites[i]["line"]], a, b, z)
        located[:, i] &= table[left[:, i], right[:, i], scale[:, i]]
    # With errors of 25%, an even split has median error 12.5%.
    found = located.sum(axis=1)
    orders = len(plan["by_test"]["3"])  # Six orders in both the live and stopped designs.
    ordered = rng.binomial(orders, p, TRIALS)
    return np.asarray(
        (found >= pilot.MIN_FOUND)
        & ((located & boxes)[:, real].sum(axis=1) >= pilot.MIN_NATURAL)
        & ((located & boxes).sum(axis=1) >= pilot.MIN_EXACT)
        & (2 * (located & bodies).sum(axis=1) >= found)
        & (2 * (located & bodies)[:, real].sum(axis=1) >= located[:, real].sum(axis=1))
        & (ordered >= pilot.MIN_ORDERS)
        & (2 * ordered > orders),
        dtype=bool,
    )


def screened(complete: Mask, votes: Row) -> Mask:
    """Recompute both 75% vetoes after crop loss, using the actual rendered feature directions."""
    directions = np.array(list(votes.values()), dtype=np.int16).T
    result = np.ones(TRIALS, dtype=bool)
    for n in sorted({calibration.PRIMARY, len(directions)}):
        keep = complete[:, :n].astype(np.int16)
        # Ties contribute half. Advantage = 1/2 + |sum(direction)| / (2 * count).
        result &= 2 * np.abs(keep @ directions[:n]).max(axis=1) < keep.sum(axis=1)
    return result


def previous_losses(plan: Row) -> Row:
    """Expected incremental shares of the original comparisons at 97% independent accuracy."""
    groups = plan["groups"]
    read = sum(prod(0.97 ** letters(plan["sites"][k]) for k in g) for g in groups) / len(groups)
    boxed = read * 0.97 ** (2 * len(groups[0]))
    return dict(reading=1 - read, boxes=read - boxed, body=boxed * (1 - 0.97 ** len(groups[0])))


def natural(rng: Rng, p: float, plan: Row) -> tuple[Mask, Mask, Row]:
    """Reuse primary draws for repeats, loss accounting and power, keeping the original sheet labels."""
    sites = plan["sites"]
    originals = [k for group in plan["groups"] for k in group]
    copies = [k for k, x in sites.items() if x["copy"]]
    ix = [originals.index(sites[k]["copy"]) for k in copies]
    shape = (TRIALS, len(originals) + len(copies))
    rates = [sensitivity.probability(sites[k], p) for k in originals + copies]
    located = rng.random(shape) < rates
    left, right = (errors(rng, shape, p) for _ in range(2))
    primary = slice(None, len(originals))
    repeat = slice(len(originals), None)
    comparable = located[:, ix] & located[:, repeat]
    # Equal half-width shifts coincide. Any different shift gives IoU below half.
    agree = comparable & (left[:, ix] == left[:, repeat]) & (right[:, ix] == right[:, repeat])
    n = comparable.sum(axis=1)
    passed = (n >= grading.COMPARABLE * len(copies)) & (agree.sum(axis=1) >= grading.AGREEMENT * n)

    # No natural target boxes are known before observation. Sample the eight hand-boxed pilot pairs.
    anchors = [v[-1] for v in pilot.WORDS] + [v[-1] for v in pilot.SECOND]
    sizes, codes = np.unique([sites[k]["size"] for k in originals], return_inverse=True)
    table = np.zeros((len(anchors), len(sizes), 3, 3, 3), dtype=bool)
    for i, j, a, b, z in product(range(len(anchors)), range(len(sizes)), *[(-1, 0, 1)] * 3):
        table[i, j, a, b, z] = usable_crop(anchors[i], a, b, z, int(sizes[j]))
    read = located[:, primary]
    sample = rng.integers(len(anchors), size=read.shape, dtype=np.int8)
    body = errors(rng, read.shape, p)
    index = (sample, codes, left[:, primary], right[:, primary])
    boxed = read & table[*index, 0]
    usable = read & table[*index, body]
    groups = len(plan["groups"])
    stages = [stage.reshape(TRIALS, groups, -1).all(axis=2) for stage in (read, boxed, usable)]
    kept = np.asarray(stages[-1], dtype=bool)
    retained = kept.sum(axis=1)
    passed &= retained > 0
    if plan["test"] == 2:
        # Correct and reversed reference orders give +1 and -1 body.
        passed &= 4 * rng.binomial(retained, p) >= 3 * retained
    losses = dict(
        reading=float(1 - stages[0].mean()),
        boxes=float(stages[0].mean() - stages[1].mean()),
        body=float(stages[1].mean() - kept.mean()),
    )
    return np.asarray(passed, dtype=bool), kept, losses


def retained_power(plan: Row, kept: Mask) -> Row:
    """Pool identical sorted sheet counts only. Every passing trial gets the live power decision."""
    sheets = [plan["sites"][group[0]]["sheet"] for group in plan["groups"]]
    sizes = np.column_stack([kept[:, np.array(sheets) == s].sum(axis=1) for s in sorted(set(sheets))])
    patterns, counts = np.unique(np.sort(sizes, axis=1), axis=0, return_counts=True)
    powered = sum(
        int(count)
        for row, count in zip(patterns, counts, strict=True)
        if stats.ideal(plan["test"], tuple(filter(None, row.tolist())))["pass"]
    )
    return dict(passed=len(kept), powered=powered, mean_retained=float(kept.sum(axis=1).mean()))


def gap_main(rng: Rng, p: float, plan: Row) -> Mask:
    sites = [plan["sites"][k] for pair in plan["controls"] for k in pair]
    shape = (TRIALS, len(sites))
    exact = rng.random(shape) < p ** np.array([letters(x) + 2 for x in sites])
    cropped = exact & (rng.random(shape) < p)
    complete = cropped.reshape(TRIALS, -1, 2).all(axis=2)
    n = complete[:, : calibration.PRIMARY].sum(axis=1)
    # An inverted order swaps both levels. At the required order rate both medians are zero.
    correct = rng.binomial(n, p)
    return np.asarray(
        (exact.sum(axis=1) >= grading.PLANT_RATE * len(sites))
        & (n >= scoring.MIN_PAIRS)
        & (correct >= scoring.ORDER_RATE * n)
        & screened(complete, plan["cue_votes"]),
        dtype=bool,
    )


def simulate(t: int, first: Row, second: Row, main: Row) -> Row:
    seed = SEED + 3000 + t
    rng = np.random.default_rng(seed)
    result: Row = dict(seed=seed, trials=TRIALS)
    if t != 1:
        result["previous_losses"] = previous_losses(main)
    for rate in (97, 85) if t == 1 else (97, 85, 95, 99):
        p = rate / 100
        if t == 1:
            a, b, c = (layout(rng, p, x) for x in (first, second, main))
        else:
            a, b = (gap_pilot(rng, p, x) for x in (first, second))
            c = gap_main(rng, p, main)
            passed, kept, losses = natural(rng, p, main)
            c &= passed
        joint = (a | b) & c
        result[str(rate)] = dict(
            pilot_once=float(a.mean()),
            pilot_twice=float((a | b).mean()),
            main=float(c.mean()),
            joint=float(joint.mean()),
            joint_fail=float((~joint).mean()),
        )
        if t != 1 and rate != 85:
            result[str(rate)].update(retained_power(main, kept[joint]), losses=losses)
    return result
