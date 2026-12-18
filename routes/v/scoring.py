"""Location checks, nuisance-feature screen and control-gated measurements."""

from __future__ import annotations

from collections import Counter
from itertools import combinations
from statistics import median

import numpy as np
from PIL import Image
from scipy.ndimage import find_objects, label  # type: ignore[import-untyped]

from routes.v import calibration, design, stats
from routes.v.design import Row


def agree(a: list[list[int]] | None, b: list[list[int]] | None) -> bool:
    """Both sign boxes must have at least half of their combined area in common."""
    if not a or not b:
        return False
    for (x, y, r, d), (u, v, s, w) in zip(a, b, strict=True):
        overlap = max(0, min(r, s) - max(x, u)) * max(0, min(d, w) - max(y, v))
        if 3 * overlap < (r - x) * (d - y) + (s - u) * (w - v):
            return False
    return True


def features(im: Image.Image) -> dict[str, float]:
    """Measure foreground in the image area only. Ignore the caption and ruler."""
    a = np.asarray(im.convert("L"))
    ink = a < 245
    yy, xx = np.nonzero(ink)
    x, y, w, h = (int(xx.min()), int(yy.min()), int(np.ptp(xx)) + 1, int(np.ptp(yy)) + 1) if len(xx) else (0, 0, 0, 0)
    area = a[y : y + h, x : x + w]
    mask = area < 245
    components = label(mask, structure=np.ones((3, 3)))[1] if len(xx) else 0
    runs = int(np.count_nonzero(np.diff(mask.astype(int), axis=1, prepend=0) > 0))
    return dict(
        width=im.width,
        height=im.height,
        channels=len(im.getbands()),
        corner=float(a[0, 0]),
        centre_x=x + w / 2,
        centre_y=y + h / 2,
        ink_height=h,
        ink_width=w,
        aspect=w / max(h, 1),
        mass=len(xx),
        density=len(xx) / max(1, w * h),
        mean_grey=float(area[mask].mean()) if len(xx) else 255.0,
        components=int(components),
        stroke=len(xx) / max(1, runs),
        edge=int(x == 0 or y == 0 or x + w == im.width or y + h == im.height),
    )


LEVELS = (140, 180, 200, 220, 245)
# These outer spans include the space between the two signs. Keep their votes separate.
GAP_CUES = {"ink_width", "relative_width", "aspect", "density", "parts_span_body", "parts_span"} | {
    f"span_{t}{suffix}" for t in LEVELS for suffix in ("", "_body")
}


def visible(im: Image.Image, size: int) -> dict[str, float]:
    """Use visible grey values before adding the ruler. Ignore detached ink for the two sign boxes."""
    a = np.asarray(im)
    columns = a.min(axis=0)
    data = {}
    for t in LEVELS:
        xs = np.flatnonzero(columns < t)
        w = int(xs[-1] - xs[0] + 1) if len(xs) else 0
        data[f"span_{t}"] = w
        data[f"span_{t}_body"] = w / size
    marks, n = label(a < 245, structure=np.ones((3, 3)))
    if n < 2:
        raise ValueError("indistinct signs")
    areas = np.bincount(marks.ravel())
    blobs = find_objects(marks)
    parts = sorted((blobs[i][1], blobs[i][0], areas[i + 1]) for i in np.argsort(areas[1:])[-2:])
    span = parts[1][0].stop - parts[0][0].start
    data.update(parts_span=span, parts_span_body=span / size)
    for side, (x, y, mass) in zip(("left", "right"), parts, strict=True):
        for name, value in (("width", x.stop - x.start), ("height", y.stop - y.start), ("mass", int(mass))):
            data[f"{side}_{name}"] = value
            data[f"{side}_{name}_body"] = value / (size**2 if name == "mass" else size)
    paper = a[(a >= 200) & (a < 255)]
    data.update(paper_mean=float(paper.mean()) if paper.size else 255, paper_sd=float(paper.std()) if paper.size else 0)
    return data


def measurements(im: Image.Image, site: Row) -> dict[str, float]:
    data = features(im)
    size = site["size"]
    data.update(body=size, relative_width=data["ink_width"] / size, relative_mass=data["mass"] / size**2)
    if "source" in site:
        data.update(visible(im, size))
    return data


def advantage(delta: list[float]) -> float:
    p = sum(1 if x > 0 else 0.5 if x == 0 else 0 for x in delta) / len(delta)
    return max(p, 1 - p)


def cue_votes(groups: list[list[str]], images: dict[str, Image.Image], sites: Row) -> dict[str, list[int]]:
    """Ordering by one global measurement or its inverse, including width per printed body."""
    values = {k: measurements(im, sites[k]) for k, im in images.items()}
    return {
        name: [int(np.sign(values[b][name] - values[a][name])) for a, b in groups]
        for name in next(iter(values.values()))
    }


def shortcuts(groups: list[list[str]], images: dict[str, Image.Image], sites: Row) -> dict[str, float]:
    return {name: advantage([float(x) for x in votes]) for name, votes in cue_votes(groups, images, sites).items()}


def leak(groups: list[list[str]], images: dict[str, Image.Image], sites: Row | None = None) -> Row:
    """Exclude direct width and density proxies for the natural spacing under test."""
    values = {k: features(images[k]) for g in groups for k in g}
    if sites is not None:
        for alias, data in values.items():
            size = sites[alias]["size"]
            data.update(body=size, relative_mass=data["mass"] / size**2)
    report: Row = {}
    for i, j in combinations(range(len(groups[0])), 2):
        report[f"{i}-{j}"] = {
            k: advantage([values[g[i]][k] - values[g[j]][k] for g in groups]) for k in next(iter(values.values()))
        }
    checked = [
        v for scores in report.values() for k, v in scores.items() if k not in {"ink_width", "aspect", "density"}
    ]
    return {"rules": report, "pass": max(checked) < 0.75}


def gap(row: Row) -> float:
    """Blank columns, zero for overlap or a visible join, divided by local body height."""
    if row["unclear"]:
        raise ValueError("unclear has no distance")
    if row["join"]:
        return 0.0
    return float(max(0, row["right"] - row["left"] - 1) / row["height"])


def boundary(value: float, cutoff: float) -> float:
    """Treat absolute differences within 1e-12 as equality before applying < or ≥."""
    return cutoff if abs(value - cutoff) <= 1e-12 else value


MIN_PAIRS = 22
ORDER_RATE = 0.88


def control(t: int, pairs: list[list[object]], rows: Row) -> Row:
    """Uncut pairs have already paid the location gate. Abstentions on issued cards lose."""
    correct = small = issued = returned = 0
    errors: list[list[float]] = [[], []]
    primary = len(pairs) - (4 if t == 3 else 0)
    for i, (a, b, x, y) in enumerate(pairs):
        first, second = rows[str(a)], rows[str(b)]
        if any(r.get("uncut") for r in (first, second)):
            continue
        issued += i < primary
        if t and any(r.get("lost") for r in (first, second)):
            continue
        ordered = not first["unclear"] and not second["unclear"] and gap(first) < gap(second)
        if i >= primary:
            small += ordered
            continue
        returned += 1
        correct += ordered
        for level, (row, target) in enumerate(((first, x), (second, y))):
            errors[level].append(10.0 if row["unclear"] else abs(gap(row) - float(str(target))))
    levels = [boundary(median(e), 0.15) if e else 10.0 for e in errors]
    err = boundary(median(errors[0] + errors[1]), 0.15) if returned else 10.0
    missing = returned < MIN_PAIRS and issued >= MIN_PAIRS
    return {
        "correct": correct,
        "small_correct": small,
        "issued": issued,
        "returned": returned,
        "technical_loss": issued - returned,
        "missing": missing,
        "median_error": err,
        "by_level": levels,
        "pass": primary == calibration.PRIMARY
        and returned >= MIN_PAIRS
        and correct >= ORDER_RATE * returned
        and (t == 3 or max(levels) < 0.15),
    }


def quality(keys: list[str], answers: Row) -> Row:
    lost = sum(bool(answers[k].get("lost")) for k in keys)
    return {
        "n": len(keys),
        "lost": lost,
        "unclear": sum(answers[k]["unclear"] for k in keys) - lost,
        "recognised": sum(answers[k]["recognised"] for k in keys),
    }


def repeat_summary(keys: list[str], repeats: Row, rows: Row) -> Row:
    pairs = [(a, b) for a, b in repeats.items() if b in keys]
    errors = [abs(gap(rows[a]) - gap(rows[b])) for a, b in pairs if not rows[a]["unclear"] and not rows[b]["unclear"]]
    return dict(
        n=len(pairs),
        missing=len(pairs) - len(errors),
        comparable=len(errors),
        disagreed=sum(boundary(e, 0.15) >= 0.15 for e in errors),
        median=median(errors) if errors else None,
    )


def recorded_summary(good: list[list[str]], votes: list[int], marks: Row) -> Row:
    arms = []
    for arm in zip(*good, strict=True):
        counts = Counter(marks[k] for k in arm)
        arms.append(dict(n=len(arm), spaces=counts["."], uncertain=counts[","], share=counts["."] / len(arm)))
    same = [v for (a, b), v in zip(good, votes, strict=True) if marks[a] == marks[b] and marks[a] in ".-"]
    return dict(
        arms=arms,
        same=dict(
            n=len(same),
            ties=same.count(0),
            wider=same.count(1),
            share=0.5 + sum(same) / (2 * len(same)) if same else None,
        ),
    )


def imbalanced(losses: list[int], n: int) -> bool:
    return bool(n and 20 * (max(losses) - min(losses)) > n)


def loss_summary(n: int, dropped: int, losses: list[int]) -> Row:
    """Count why an arm left a comparison. Simultaneous failures each count in their own arm."""
    return dict(
        n=n,
        attributable=losses,
        partner_only=[dropped - x for x in losses],
        rates=[x / n if n else None for x in losses],
        difference=(max(losses) - min(losses)) / n if n else None,
        unequal=imbalanced(losses, n),
    )


def record_loss(report: Row, stage: str, n: int, dropped: int, losses: list[int]) -> None:
    """Stage rates use entrants. Cumulative rates keep the original denominator."""
    stages = report.setdefault("loss_by_stage", {})
    stages[stage] = current = loss_summary(n, dropped, losses)
    original = stages.get("location", current)["n"]
    totals = [sum(a) for a in zip(*(s["attributable"] for s in stages.values()), strict=True)]
    report["cumulative_loss"] = total = loss_summary(original, original - n + dropped, totals)
    report["unequal_loss"] = bool(report.get("unequal_loss") or current["unequal"] or total["unequal"])


def evaluate(plan: Row, rows: Row) -> Row:
    report = compare(plan, rows)
    loss = [a["unclear"] + a["lost"] for a in report["quality"]]
    report["loss_by_stage"] = dict(plan.get("loss_by_stage", {}))
    report["unequal_loss"] = plan.get("unequal_loss", False)
    record_loss(report, "grading", len(plan["groups"]), report["lost_comparisons"], loss)
    if report["unequal_loss"]:
        report["sentence"] += stats.LOSS
    return report


def compare(plan: Row, rows: Row) -> Row:
    """Primary comparison is evaluated once. Reference groups are checked before using case gaps."""
    t, groups = plan["test"], plan["groups"]
    rows = {**rows, **plan.get("missing_controls", {})}
    checks = control(t, plan["controls"], rows)
    repeats = plan["copies"]
    arms = list(zip(*groups, strict=True))
    report: Row = {
        "control": checks,
        "quality": [quality(list(a), rows) for a in arms],
        "controls_quality": quality([k for p in plan["controls"] for k in p[:2]], rows),
        "repeats_quality": quality(list(repeats), rows),
    }
    good = [g for g in groups if all(not rows[k]["unclear"] for k in g)]
    report.update(usable=len(good), lost_comparisons=len(groups) - len(good))
    if not checks["pass"]:
        result = {**report, **stats.verdict(t, "control failed")}
        if checks.get("missing"):
            result["sentence"] = stats.MISSING
        return result
    sheets = [plan["sheet"][g[0]] for g in good]
    report["sheets"] = dict(Counter(sheets))
    if not sheets:
        empty = stats.interval([], [])
        return {**report, **stats.verdict(t, "too few"), "share": empty, "median_difference": empty}
    if t == 2:
        sep = [gap(rows[b]) - gap(rows[a]) for _, a, b in good]
        wider, separation = sum(s > 0 for s in sep), boundary(median(sep), 0.35)
        report.update(reference_wider=wider, median_separation=separation)
        if 4 * wider < 3 * len(sep) or separation < 0.35:
            return {**report, **stats.verdict(t, "control failed")}
    return measure(plan, rows, report, good, sheets)


def measure(plan: Row, rows: Row, report: Row, good: list[list[str]], sheets: list[str]) -> Row:
    """Read case distances only after the planted and natural references have passed."""
    t, repeats = plan["test"], plan["copies"]
    distances = [[gap(rows[k]) for k in g] for g in good]
    votes = [stats.vote(d) for d in distances]
    differences = [abs(d[2] - d[0]) - abs(d[1] - d[0]) if t == 2 else d[0] - d[1] for d in distances]
    report["share"] = stats.interval(sheets, [(v + 1) / 2 for v in votes])
    report["median_difference"] = stats.interval(sheets, differences, True)
    if t == 2:
        report["case_minus_close"] = stats.interval(sheets, [d[0] - d[1] for d in distances], True)
        report["case_minus_spaced"] = stats.interval(sheets, [d[0] - d[2] for d in distances], True)
    sensitivity = [
        v for g, v in zip(good, votes, strict=True) if not any(rows[k]["recognised"] or plan["known"][k] for k in g)
    ]
    checks_repeat = [
        abs(gap(rows[a]) - gap(rows[b]))
        for a, b in repeats.items()
        if not rows[a]["unclear"] and not rows[b]["unclear"]
    ]
    report.update(stats.decide(t, True, sheets, votes))
    report["repeat_by_arm"] = [repeat_summary(list(a), repeats, rows) for a in zip(*plan["groups"], strict=True)]
    if "profile" in plan:
        report["retained_profile"] = [profile(plan["profile"], arm) for arm in zip(*good, strict=True)]
    report.update(
        medians=[median(col) for col in zip(*distances, strict=True)],
        joins=[sum(rows[k]["join"] for k in arm) for arm in zip(*good, strict=True)],
        repeat_comparable=len(checks_repeat),
        repeat_median=median(checks_repeat) if checks_repeat else None,
        unrecognised_n=len(sensitivity),
        unrecognised_share=0.5 + sum(sensitivity) / (2 * len(sensitivity)) if sensitivity else None,
    )
    if t == 3 and ("recorded" in plan or "addresses" in plan):
        marks = plan["recorded"] if "recorded" in plan else design.recorded(plan["addresses"])
        report["recorded"] = recorded_summary(good, votes, marks)
    if t == 2:
        report["nearer"] = "close" if sum(votes) > 0 else "spaced" if sum(votes) < 0 else "tie"
    return report


def profile(data: Row, arm: tuple[str, ...]) -> Row:
    previous, before_y, positions, remaining = zip(*(data[k] for k in arm), strict=True)
    return dict(
        n=len(arm),
        previous=dict(Counter(filter(bool, previous))),
        before_y=dict(Counter(filter(bool, before_y))),
        mean_position=sum(positions) / len(arm),
        mean_characters_left=sum(remaining) / len(arm),
    )
