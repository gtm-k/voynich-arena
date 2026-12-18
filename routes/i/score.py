"""Pooled validation loss and concordance, with fixed predictions for resampling whole sheets."""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from routes.i.lines import Part, Text

EDGE = "\0"  # Line rejects it in every alphabet.
CONTEXTS = ("p1", "p2")
METRICS = ("reduction", "auc")
RESAMPLES = 2000
Array = NDArray[np.float64]


def gaps(lines: Part) -> Iterator[tuple[str, str, bool]]:
    for x in lines:
        padded = EDGE + x.glyphs + EDGE
        for i, mark in enumerate(x.marks):
            if not x.excluded(i):
                yield x.sheet, padded[i:i + 4], mark == "."


@dataclass(frozen=True)
class Fit:
    total: int
    spaces: int
    seen: Counter[str]
    positive: Counter[str]

    @property
    def m(self) -> float | None:
        return self.spaces / self.total if self.total else None

    def predict(self, four: str) -> tuple[float, float]:
        # Keep integer numerators until division. Equal fractions must tie, even across backoffs.
        pair = four[1:3]
        num = self.positive[pair] * self.total + 5 * self.spaces
        den = (self.seen[pair] + 5) * self.total
        return num / den, (self.positive[four] * den + 5 * num) / ((self.seen[four] + 5) * den)


def fit(lines: Part) -> Fit:
    seen: Counter[str] = Counter()
    positive: Counter[str] = Counter()
    total = spaces = 0
    for _, four, space in gaps(lines):
        pair = four[1:3]
        seen[pair] += 1
        seen[four] += 1
        total += 1
        if space:
            positive[pair] += 1
            positive[four] += 1
            spaces += 1
    return Fit(total, spaces, seen, positive)


@dataclass(frozen=True)
class Scores:
    reduction: float | None
    auc: float | None
    reason: str | None = None


@dataclass(frozen=True)
class Pool:
    """Loss totals by sheet and wins of each sheet's spaces against each sheet's non-spaces."""
    positives: Array
    negatives: Array
    loss: Array
    base: Array
    wins: Array

    def scores(self, weights: Array) -> tuple[Array, Array]:
        pos, neg = weights @ self.positives, weights @ self.negatives
        wins = np.einsum("bi,ij,bj->b", weights, self.wins, weights)
        with np.errstate(invalid="ignore", divide="ignore"):
            return 1 - (weights @ self.loss) / (weights @ self.base), wins / (pos * neg)


def pool(n: int, m: float, observations: list[tuple[int, bool, float, int]]) -> Pool:
    """Group ties, then count lower predictions and half the tied predictions for each positive."""
    levels = sorted({p for _, _, p, _ in observations})
    place = {p: i for i, p in enumerate(levels)}
    pos, neg = np.zeros((2, n, len(levels)))
    for sheet, space, p, count in observations:
        (pos if space else neg)[sheet, place[p]] += count
    probabilities = np.array(levels)
    loss = -pos @ np.log2(probabilities) - neg @ np.log2(1 - probabilities)
    positives, negatives = pos.sum(axis=1), neg.sum(axis=1)
    base = -positives * np.log2(m) - negatives * np.log2(1 - m)
    wins = pos @ (np.cumsum(neg, axis=1) - 0.5 * neg).T
    return Pool(positives, negatives, loss, base, wins)


@dataclass(frozen=True)
class Measurement:
    model: Fit
    sheets: tuple[str, ...]
    gaps: int
    spaces: int
    scores: dict[str, Scores]
    pools: dict[str, Pool]


def measure(text: Text) -> Measurement:
    """The single path for the checks, comparison draws and manuscript."""
    model = fit(text.fit)
    sheets = tuple(dict.fromkeys(x.sheet for x in text.validation))
    sheet_id = {s: i for i, s in enumerate(sheets)}
    valid = Counter(gaps(text.validation))
    total = valid.total()
    spaces = sum(n for (_, _, space), n in valid.items() if space)
    m = model.m
    if m is None or not 0 < m < 1 or not total:
        reason = "no fit gaps" if m is None else "no validation gaps" if not total else "fit has only one class"
        return Measurement(model, sheets, total, spaces, dict.fromkeys(CONTEXTS, Scores(None, None, reason)), {})
    by_context: dict[str, list[tuple[int, bool, float, int]]] = {c: [] for c in CONTEXTS}
    for (sheet, four, space), count in valid.items():
        for c, p in zip(CONTEXTS, model.predict(four), strict=True):
            by_context[c].append((sheet_id[sheet], space, p, count))
    pools, scores = {}, {}
    for c in CONTEXTS:
        pools[c] = pool(len(sheets), m, by_context[c])
        reduction, auc = pools[c].scores(np.ones((1, len(sheets))))
        scores[c] = Scores(float(reduction[0]), float(auc[0])) if 0 < spaces < total else Scores(
            float(reduction[0]), None, "validation has only one class")
    return Measurement(model, sheets, total, spaces, scores, pools)


@dataclass(frozen=True)
class Interval:
    valid: int
    bounds: tuple[float, float] | None
    reason: str | None = None


def bootstrap(result: Measurement, seed: int) -> dict[str, dict[str, Interval]]:
    """One common set of sheet multiplicities for both predictors and scores."""
    n = len(result.sheets)
    if not result.pools:
        return {c: dict.fromkeys(METRICS, Interval(0, None, result.scores[c].reason)) for c in CONTEXTS}
    picks = np.random.default_rng(seed).integers(n, size=(RESAMPLES, n))
    weights = np.array([np.bincount(row, minlength=n) for row in picks], dtype=float)
    intervals: dict[str, dict[str, Interval]] = {}
    for c, stats in result.pools.items():
        intervals[c] = {}
        for metric, series in zip(METRICS, stats.scores(weights), strict=True):
            valid = int(np.isfinite(series).sum())
            if valid == RESAMPLES:
                lo, hi = np.percentile(series, [2.5, 97.5], method="linear")
                intervals[c][metric] = Interval(valid, (float(lo), float(hi)))
            else:
                reason = "no eligible gaps" if metric == "reduction" else "not both classes"
                intervals[c][metric] = Interval(valid, None, f"{RESAMPLES - valid} draws with {reason}")
    return intervals
