"""Frozen eligible pairs. Only the labels move, once per object in each draw."""
from __future__ import annotations

import math
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray

from arena.judge.rule import edit_distance
from routes.d.inventory.counts import NEEDED
from routes.d.match.common import MEASURES, Offers, Pair, Row, Rows

DRAWS = 9_999
Vector = NDArray[np.int64]
Blocks = dict[str, list[str]]
Words = dict[str, list[str]]


@dataclass
class Groups:
    yes: list[Pair]
    no: list[Pair]
    excluded: Counter[str] = field(default_factory=Counter)

    def labels(self, measure: str) -> list[str]:
        return sorted({k for a, b in self.yes + self.no for k in ((a, b) if measure == "M1" else (a,))})


Design = dict[str, Groups]


def exclusion(a: Row, b: Row, measure: str) -> str | None:
    if "unclear" in (a["state"], b["state"]):
        return "unclear"
    for source in [a, b] if measure == "M1" else [a]:
        if source["state"] != "labelled":
            return "no label"
        if source["label_issue"]:
            return str(source["label_issue"])
    if measure == "M2" and not b["page_words"]:
        return "empty page"
    return None


def select(rows: Rows, offered: Offers, left: list[list[str]], right: list[list[str]]) -> Design:
    votes = Counter((x, y) for group in (left, right) for x, y in group)
    groups = {m: Groups([], []) for m in MEASURES}
    for m, choices in offered.items():
        g = groups[m]
        for x, y in choices:
            count = votes[x, y]
            why = "one session" if count == 1 else exclusion(rows[x], rows[y], m)
            if why:
                g.excluded[why] += 1
            elif count == 2:
                g.yes.append((x, y))
            else:
                g.no.append((x, y))
    return groups


def blocks(rows: Rows, objects: Iterable[str]) -> Blocks:
    by_page: Blocks = defaultdict(list)
    for k in sorted(set(objects)):
        by_page[rows[k]["page"]].append(k)
    out: Blocks = defaultdict(list)
    for page, ids in by_page.items():
        r = rows[ids[0]]
        name = page if len(ids) > 1 else f"pool/{r['section']}/{r['hand']}"
        out[name].extend(ids)
    return dict(out)


def assignments(groups: Blocks, labels: dict[str, str]) -> int:
    total = 1
    for ids in groups.values():
        freq = Counter(labels[k] for k in ids)
        total *= math.factorial(len(ids)) // math.prod(math.factorial(n) for n in freq.values())
    return total


def similarity(a: str, b: str) -> float:
    return 1 - edit_distance(a, b) / max(len(a), len(b))


def hit(label: str, words: list[str]) -> int:
    return int(any(abs(len(w) - len(label)) <= 1 and edit_distance(label, w) <= 1 for w in words))


def corrected(draws: dict[str, Vector], observed: dict[str, int]) -> dict[str, float]:
    """Compare standard scores exactly. Each measure has a fixed positive integer scale.

    z(x) = (n*x - sum) / sqrt(n*sum_squares - sum**2). For each observed z, find the
    least integer score meeting it on each scale. The union tests the maximum, ties included.
    """
    n = len(next(iter(draws.values())))
    moments = {}
    for m, v in draws.items():
        values = v.tolist()
        total = sum(values)
        moments[m] = total, n * sum(x * x for x in values) - total**2
    result = {}
    for m, observed_value in observed.items():
        total, variance = moments[m]
        delta = n * observed_value - total
        exceed = np.zeros(n, dtype=bool)
        for k, scores in draws.items():
            other, spread = moments[k]
            numerator = delta**2 * spread
            root = math.isqrt(numerator // variance)
            boundary = -root if delta < 0 else root + int(root**2 * variance < numerator)
            exceed |= scores >= (other + boundary + n - 1) // n
        result[m] = (1 + int(exceed.sum())) / (n + 1)
    return result


def sample(m: str, g: Groups, rows: Rows, labels: dict[str, str], pages: Words,
           rng: np.random.Generator) -> tuple[Row, Vector | None]:
    ids = g.labels(m)
    index = {k: i for i, k in enumerate(ids)}
    groups = blocks(rows, ids)
    ways = assignments(groups, labels)
    result: Row = {"matches": len(g.yes), "non_matches": len(g.no), "excluded": dict(g.excluded),
                   "blocks": groups, "assignments": ways, "result": "not testable"}
    if not g.yes or not g.no:
        return {**result, "reason": "empty group"}, None
    strings = [labels[k] for k in ids]
    # Sum integer units so reordering tied similarities cannot create variation or break a tie.
    scale = math.lcm(*map(len, strings)) if m == "M1" else 1
    dtype = object if scale * len(g.yes) * len(g.no) >= 2**62 else np.int64
    n = DRAWS if ways > 1 else 0
    order = np.tile(np.arange(len(ids)), (n + 1, 1))
    for block in groups.values():
        cols = [index[k] for k in block]
        order[1:, cols] = rng.permuted(order[1:, cols], axis=1)
    if m == "M1":
        table = np.array([[(scale // max(len(a), len(b))) * (max(len(a), len(b)) - edit_distance(a, b))
                           for b in strings] for a in strings], dtype=dtype)
    else:
        page_index = {p: j for j, p in enumerate(sorted({rows[y]["page"] for _, y in g.yes + g.no}))}
        table = np.array([[hit(s, pages[p]) for p in page_index] for s in strings], dtype=dtype)

    def totals(pairs: list[Pair]) -> NDArray[np.int64]:
        sums = np.zeros(n + 1, dtype=dtype)
        for a, b in pairs:
            target = order[:, index[b]] if m == "M1" else page_index[rows[b]["page"]]
            sums += table[order[:, index[a]], target]
        return sums

    yes, no = totals(g.yes), totals(g.no)
    delta = yes * len(g.no) - no * len(g.yes)
    values = np.asarray(delta / (scale * len(g.yes) * len(g.no)), dtype=np.float64)
    result.update(mean_matches=float(yes[0] / (len(g.yes) * scale)),
                  mean_non_matches=float(no[0] / (len(g.no) * scale)), statistic=float(values[0]))
    if ways == 1:
        result.update(null_mean=result["statistic"], null_sd=0., draws=0)
    else:
        draws = values[1:]
        result.update(null_mean=float(draws.mean()), null_sd=float(draws.std()), draws=n)
    if ways < NEEDED:
        return {**result, "reason": "fewer than 100 distinct assignments"}, None
    if np.all(delta[1:] == delta[1]):
        return {**result, "reason": "constant draws"}, None
    return result, delta


def evaluate(rows: Rows, groups: Design, labels: dict[str, str], pages: Words, seed: int) -> Row:
    draws: dict[str, Vector] = {}
    out: Row = {}
    for i, m in enumerate(MEASURES):
        out[m], v = sample(m, groups[m], rows, labels, pages, np.random.default_rng([seed, i]))
        if v is not None:
            draws[m] = v
    out["result"] = "exploratory" if draws else "too few pairs"
    if draws:
        for m, p in corrected({k: v[1:] for k, v in draws.items()}, {k: int(v[0]) for k, v in draws.items()}).items():
            out[m].update(p=p, result="finding that needs a repeat. Size may be inflated" if p <= .05 else "not found")
    return out
