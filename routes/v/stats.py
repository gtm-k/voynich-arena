"""Exact sheet flips for integer contrasts, including ties. Simulations never take real grades."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from functools import lru_cache

import numpy as np
from numba import njit
from numpy.typing import NDArray

from routes.v.design import SEED, Row

REQUIRED = {1: 800, 2: 700, 3: 800}
DRAWS = 10_000
TRIALS = 1000
LOSS = " Loss differed by more than five percentage points across arms. Selection may affect this comparison."
PILOT_FAIL = "The pilot calls missed their pass marks. The comparison did not run."
MISSING = "Control evidence is missing. The comparison did not run."
INCONCLUSIVE = "Too few informative sheet contrasts remained to reach the 1% threshold."
NO_POWER = (
    "The retained triples missed the two-sided 1% threshold. A preference remains possible. "
    "Even the grid through 99% did not establish 80% power under the stated stress assumptions."
)
SPACED = (
    "Among retained triples the gap after a drawing more often resembled the spaced reference. "
    "This does not assign y to a word."
)
WORDS = {
    1: {
        "found": "After matching room, more starts after an outline had y and a tall sign.",
        "not found": "We did not find an excess of y and a tall sign after matching room.",
        "control failed": "The mask lost the outlines. The masked restart test is inconclusive.",
        "too few": "Too few reliable matched starts remained for the restart test.",
    },
    2: {
        "found": "Among retained triples the gap after a drawing more often resembled the close reference. "
        "This is expected in ordinary writing and says little about y.",
        "not found": "The retained triples missed the two-sided 1% threshold. A preference remains possible. "
        "Before applying the power rule, with correlation 0.10, 10% ties and 10% loss, "
        "the first grid point with at least 80% power was "
        "{effect} among decisive triples. The simulation assumes no further measurement error.",
        "control failed": "A control failed. The grouping test is inconclusive.",
        "too few": "Too few reliable triples remained for the grouping test.",
    },
    3: {
        "found": "Among retained pairs of identical signs the higher prediction of a recorded space "
        "more often had the wider gap.",
        "not found": "The predicted direction missed the one-sided 1% threshold. Power assumes 70% correct "
        "orders without measurement error. Controls test half a body. An association remains possible.",
        "control failed": "A control failed. The context test is inconclusive.",
        "too few": "Too few reliable pairs remained for the context test.",
    },
}


for test in WORDS:
    WORDS[test]["inconclusive"] = INCONCLUSIVE
    WORDS[test]["pilot failed"] = PILOT_FAIL


def verdict(t: int, status: str) -> Row:
    return {"status": status, "sentence": WORDS[t][status], "opinion_of_the_other_model": "not yet checked"}


def tail(d: Sequence[int], two: bool) -> float:
    """Enumerate the exact distribution by convolution, counting both signs even at zero."""
    total = sum(map(abs, d))
    observed = sum(d)
    ways = [1]
    for z in d:
        k = abs(z)
        ways = [a + b for a, b in zip(ways + [0] * k, [0] * k + ways, strict=True)]
    top = sum(ways[(total + (abs(observed) if two else observed)) // 2 :])
    return min(1.0, top * (2 if two else 1) / (1 << len(d)))


def interval(sheets: list[str], values: Sequence[float], median: bool = False) -> Row:
    """Resample physical sheets with all their comparisons. Weight observations as in the point estimate."""
    if len(values) != len(sheets):
        raise ValueError("one sheet per observation")
    if not sheets:
        return dict(n=0, sheets=0, estimate=None, ci95=None)
    unique, ix = np.unique(sheets, return_inverse=True)
    rng = np.random.default_rng(SEED + 400)
    m = len(unique)
    weights = rng.multinomial(m, np.full(m, 1 / m), size=DRAWS)
    a = np.asarray(values, dtype=float)
    if median:
        order = np.argsort(a)
        sorted_a = a[order]
        cum = np.cumsum(weights[:, ix[order]], axis=1)
        count = cum[:, -1:]
        lo = np.argmax(2 * cum >= count, axis=1)
        hi = np.argmax(2 * cum > count, axis=1)
        draws = (sorted_a[lo] + sorted_a[hi]) / 2
        point = float(np.median(a))
    else:
        draws = (weights @ np.bincount(ix, a)) / (weights @ np.bincount(ix))
        point = float(a.mean())
    return dict(n=len(a), sheets=m, estimate=point, ci95=np.percentile(draws, [2.5, 97.5]).tolist())


def _reject(d: NDArray[np.int64], two: bool) -> NDArray[np.bool_]:
    """Same convolution as tail, keeping only the extreme end needed to decide rejection."""
    hit = np.zeros(len(d), dtype=np.bool_)
    for i in range(len(d)):
        observed = d[i].sum()
        if two:
            observed = abs(observed)
        if observed <= 0:
            continue
        # Start at the maximum. Each negative sign costs twice its sheet magnitude.
        budget = (np.abs(d[i]).sum() - observed) // 2
        ways = np.zeros(budget + 1, dtype=np.int64)
        ways[0] = 1
        for x in d[i]:
            k = abs(x)
            for j in range(budget, k - 1, -1):
                ways[j] += ways[j - k]
        hit[i] = ways.sum() <= (1 << d.shape[1]) // (200 if two else 100)
    return hit


_fast = njit()(_reject)


def reject(d: NDArray[np.int64], two: bool) -> NDArray[np.bool_]:
    if not d.shape[1]:
        return np.zeros(len(d), dtype=np.bool_)
    if d.shape[1] > 60:
        return np.array([tail(x.tolist(), two) <= 0.01 for x in d])
    return np.asarray(_fast(d, two), dtype=np.bool_)


@lru_cache(maxsize=8192)
def ideal(t: int, sizes: tuple[int, ...], points: int = 6) -> Row:
    """Fixed draws in sorted sheet order, with no forced ties or measurement error."""
    rng = np.random.default_rng(SEED + 10 * t)
    n = (TRIALS, len(sizes))
    hits = []
    for effect in (0, 1):
        if t == 1:
            d = rng.binomial(sizes, (3 + points * effect) / 100, n) - rng.binomial(sizes, 0.03, n)
        else:
            p = 0.5 + (0.3 if t == 2 else 0.2) * effect
            d = 2 * rng.binomial(sizes, p, n) - sizes
        hits.append(int(reject(d, t == 2).sum()))
    return {
        "seed": SEED + 10 * t,
        "trials": TRIALS,
        "units": sum(sizes),
        "sheets": len(sizes),
        "required": REQUIRED[t],
        "false_alarms": hits[0],
        "detections": hits[1],
        "pass": hits[0] <= 19 and hits[1] >= REQUIRED[t],
    }


def simulated(t: int, sizes: tuple[int, ...], p: float, loss: float, tie: float, finish: bool = False) -> Row:
    """Vary rates by sheet. On the planned stress row, rerun the actual gate in each trial."""
    seed = SEED + 100 * t + round(100 * p) + (1000 if loss else 0)
    rng = np.random.default_rng(seed)
    shape = (TRIALS, len(sizes))
    retained = rng.binomial(sizes, 1 - loss, size=shape)
    n = rng.binomial(retained, 1 - tie)

    def arm(rate: float) -> NDArray[np.int64]:
        rates = rng.beta(9 * rate, 9 * (1 - rate), size=shape)
        return np.asarray(rng.binomial(n, rates), dtype=np.int64)

    d = arm(p) - arm(0.03) if t == 1 else 2 * arm(p) - n
    hit = reject(d, t == 2)
    result: Row = dict(seed=seed, rho=0.1, loss=loss, tie=tie, effect=p, detections=int(hit.sum()))
    if finish:
        gate = np.array(
            [ideal(t, tuple(sorted(filter(None, row.tolist()))), 9 if t == 1 else 6)["pass"] for row in retained]
        )
        reachable = np.count_nonzero(d, axis=1) >= (8 if t == 2 else 7)
        done = gate & reachable
        result.update(
            power_pass=int(gate.sum()),
            reachable=int(reachable.sum()),
            finished=int(done.sum()),
            detected_and_finished=int((hit & done).sum()),
        )
    return result


def thinning(t: int, sizes: tuple[int, ...]) -> list[Row]:
    """Illustrations only. Remove one random comparison at a time from the actual frame."""
    rng = np.random.default_rng(SEED + 500 + t)
    keys = rng.permutation(np.repeat(np.arange(len(sizes)), sizes))
    grid = {1: range(100, 351, 25), 2: range(26, 45, 2), 3: range(60, 121, 5)}[t]
    return [
        ideal(t, tuple(sorted(Counter(keys[:n].tolist()).values())), 9 if t == 1 else 6) for n in grid if n < len(keys)
    ]


@lru_cache(maxsize=64)
def power(t: int, sizes: tuple[int, ...], points: int = 6) -> Row:
    """Only the planned effect gets a nested finish simulation."""
    p = {1: (3 + points) / 100, 2: 0.8, 3: 0.7}[t]
    alt = simulated(t, sizes, p, 0.1, 0.1, t != 1 or points == 9)
    result = dict(ideal(t, sizes, points), correlated=simulated(t, sizes, p, 0, 0), stress=alt)
    if t == 2:
        result["moderate"] = simulated(2, sizes, 0.65, 0, 0)
        curve = [alt]
        for rate in range(81, 100):
            if curve[-1]["detections"] >= 800:
                break
            curve.append(simulated(t, sizes, rate / 100, 0.1, 0.1))
        result["curve"] = curve
        result["detectable"] = curve[-1]["effect"] if curve[-1]["detections"] >= 800 else None
    return result


def restart_curve(sizes: tuple[int, ...]) -> Row:
    return {str(points): power(1, sizes, points) for points in (6, 8, 9, 10)}


def vote(gaps: Sequence[float]) -> int:
    """+1 for nearer the close reference (triple) or wider under high prediction (pair)."""
    if len(gaps) == 3:
        case, close, spaced = gaps
        x = abs(spaced - case) - abs(close - case)
    else:
        x = gaps[0] - gaps[1]
    return 0 if abs(x) < 1e-12 else 1 if x > 0 else -1


def decide(t: int, passed: bool, sheets: list[str], votes: list[int]) -> Row:
    """No real test statistic until all gates have passed."""
    if not passed:
        return verdict(t, "control failed")
    if not sheets:
        return verdict(t, "too few")
    sim = power(t, tuple(sorted(Counter(sheets).values())), 9 if t == 1 else 6)
    d: Counter[str] = Counter()
    for sheet, v in zip(sheets, votes, strict=True):
        d[sheet] += v
    informative = sum(v != 0 for v in d.values())
    minimum_p = min(1.0, (2 if t == 2 else 1) / (1 << informative))
    if not sim["pass"] or minimum_p > 0.01:
        return {
            **verdict(t, "inconclusive" if sim["pass"] else "too few"),
            "simulation": sim,
            "informative": informative,
            "minimum_p": minimum_p,
            "retained": len(votes),
            "ties": votes.count(0),
            "decisive": len(votes) - votes.count(0),
            "sheet_contrasts": dict(d),
            "positive": votes.count(1),
            "statistic": sum(votes) / len(votes) if t == 1 else 0.5 + sum(votes) / (2 * len(votes)),
        }
    p = tail(list(d.values()), t == 2)
    status = "found" if p <= 0.01 else "not found"
    result = verdict(t, status)
    if t == 2 and status == "found" and sum(votes) < 0:
        result["sentence"] = SPACED
    if t == 2 and status == "not found":
        effect = sim["detectable"]
        if effect is None:
            result["sentence"] = NO_POWER
        else:
            result["sentence"] = result["sentence"].format(effect=f"{effect:.0%}")
    return {
        **result,
        "p": p,
        "simulation": sim,
        "informative": informative,
        "minimum_p": minimum_p,
        "decisive": len(votes) - votes.count(0),
        "retained": len(votes),
        "sheet_contrasts": dict(d),
        "ties": votes.count(0),
        "positive": votes.count(1),
        "statistic": sum(votes) / len(votes) if t == 1 else 0.5 + sum(votes) / (2 * len(votes)),
    }
