"""A first dictionary without any letters: which short glyph strings cut the text well.

Each unit is drawn alone, with a probability of its own. Expectation-maximization finds these probabilities. In each
round every string loses a few expected uses, so rare strings that are chance neighbours of two units die out.
"""
from __future__ import annotations

from typing import Any

import numpy as np
from numba import njit
from numpy.typing import NDArray

TINY = 1e-12
MICRO_UNKNOWN = 1000 * 1_000_000   # what the judge takes for a glyph that no unit covers, in millionths


@njit(cache=True)  # type: ignore[untyped-decorator]
def _round(at: Any, p: Any) -> Any:
    """Expected uses of each string under the probabilities p. The running sums are scaled at each place."""
    n, longest = at.shape
    f, b, c = np.zeros(n + 1), np.zeros(n + 1), np.ones(n + 1)
    uses = np.zeros(len(p))
    f[0] = 1.0
    for j in range(1, n + 1):
        total, scale = 0.0, 1.0
        for size in range(1, min(longest, j) + 1):
            u = at[j - size, size - 1]
            if u >= 0:
                total += f[j - size] * p[u] / scale
            scale *= c[j - size]
        c[j] = total
        f[j] = 1.0
    b[n] = 1.0
    for i in range(n - 1, -1, -1):
        scale = 1.0
        for size in range(1, min(longest, n - i) + 1):
            scale *= c[i + size]
            u = at[i, size - 1]
            if u >= 0:
                w = p[u] * b[i + size] / scale
                b[i] += w
                uses[u] += w
    return uses


@njit(cache=True)  # type: ignore[untyped-decorator]
def cut(at: Any, cost: Any) -> Any:
    """The cheapest cut of the text, as the strings used in order. cost holds whole numbers, -1 for "not a unit".

    The judge cuts in the same way: of two equal totals the one with the longer first unit wins. A glyph
    that no unit covers costs 1000 bits and stands in the path as a string of its own.
    """
    n, longest = at.shape
    best, pick = np.zeros(n + 1, dtype=np.int64), np.zeros(n, dtype=np.int32)
    for i in range(n - 1, -1, -1):
        low, pick[i] = MICRO_UNKNOWN + best[i + 1], 1
        for size in range(1, min(longest, n - i) + 1):
            u = at[i, size - 1]
            if u >= 0 and cost[u] >= 0 and cost[u] + best[i + size] <= low:
                low, pick[i] = cost[u] + best[i + size], size
        best[i] = low
    path, i, k = np.empty(n, dtype=np.int32), 0, 0
    while i < n:
        path[k] = at[i, pick[i] - 1]
        i += pick[i]
        k += 1
    return path[:k].copy()


def first_dictionary(at: NDArray[np.int32], count: NDArray[np.int32], single: NDArray[np.bool_], loss: float,
                     rounds: int) -> NDArray[np.float64]:
    """The probability of each string. Single glyphs never die out, so every text stays readable."""
    p = count / count.sum()
    for t in range(1, rounds + 1):
        p = np.maximum(_round(at, p) - min(t, loss), np.where(single, 0.01, TINY))
        p /= p.sum()
    return np.asarray(p)
