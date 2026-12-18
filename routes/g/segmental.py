"""Hidden-unit model: a line is a chain of units of 1 to 4 symbols, and the cuts are not seen.

Each unit has a class. The first unit of a line has class 0, which is used nowhere else: this is the
start-of-line state. Each later unit has one of the other classes, chosen given the class before. A class
has its own chances for units, smoothed toward a fixed spelling model that gives every possible unit some
chance. The probability of a line is the sum over all cuts and classes (forward algorithm), so it is exact,
and over all lines these probabilities sum to 1. Fitted by EM.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Sequence
from typing import Any

import numpy as np
from numpy.typing import NDArray

from routes.g.text import ALPHABET

Array = NDArray[Any]
LONGEST = 4
LENGTH_SHARE = (8 / 15, 4 / 15, 2 / 15, 1 / 15)  # spelling model: each further symbol halves the chance
LINK_PRIOR = 0.1


class Cells:
    """All possible units of a set of lines: for end t and length l, the number of the unit string."""

    def __init__(self, texts: Sequence[str]) -> None:
        self.lengths = np.array([len(t) for t in texts])
        self.ids = np.full((len(texts), self.lengths.max() + 1, LONGEST), -1, dtype=np.int64)
        known: dict[str, int] = {}
        for n, text in enumerate(texts):
            if text.find("\n") != len(text) - 1:
                raise ValueError("a line needs one line end, as its last symbol")
            for t in range(1, len(text) + 1):
                for k in range(1, min(LONGEST, t) + 1):
                    self.ids[n, t, k - 1] = known.setdefault(text[t - k:t], len(known))
        self.units = list(known)


class Segmental:
    def __init__(self, classes: int, strength: float) -> None:
        self.states, self.strength = classes + 1, strength
        self.symbol: dict[str, float] = {}
        self.counts: dict[str, Array] = {}  # expected count of each unit in each class
        self.size = np.zeros(self.states)
        self.link = np.zeros((self.states, self.states))

    def spelling(self, units: Sequence[str]) -> Array:
        """Chance of each unit under the fixed spelling model. Only a last symbol can be a line end."""
        inner = 1 - self.symbol["\n"]
        return np.array([LENGTH_SHARE[len(u) - 1] * np.prod([self.symbol[c] / inner for c in u[:-1]])
                         * self.symbol[u[-1]] for u in units])

    def _set_link(self, counts: Array) -> None:
        self.link = np.zeros_like(counts)
        self.link[:, 1:] = counts[:, 1:] + LINK_PRIOR
        self.link /= self.link.sum(1, keepdims=True)

    def _emission(self, counts: Array, size: Array, spelling: Array) -> Array:
        """[unit, class], with a last row of zeros for "no such unit"."""
        p = (counts + self.strength * spelling[:, None]) / (size + self.strength)
        return np.vstack([p, np.zeros(self.states)])

    def _forward(self, cells: Cells, emission: Array) -> tuple[Array, Array, Array]:
        """ends: chance that a unit of a class ends at t. reach: chance that one starts at t."""
        n, width = cells.ids.shape[:2]
        e = emission[cells.ids]
        ends, reach = np.zeros((n, width, self.states)), np.zeros((n, width, self.states))
        reach[:, 0, 0] = 1
        for t in range(1, width):
            for k in range(1, min(LONGEST, t) + 1):
                ends[:, t] += reach[:, t - k] * e[:, t, k - 1]
            reach[:, t] = ends[:, t] @ self.link
        return e, ends, reach

    def _line_probability(self, cells: Cells, ends: Array) -> Array:
        p = ends[np.arange(len(cells.lengths)), cells.lengths].sum(1)
        if not np.all(p > 0):
            raise FloatingPointError("a line has probability zero: too long for this number range")
        return np.asarray(p)

    def fit(self, texts: Sequence[str], seed: int, rounds: int = 100,
            each: Callable[[int], None] | None = None, every: int = 100) -> list[float]:
        """EM from a random start. Returns the penalised log2 likelihood before each round and, as its last
        entry, that of the final parameters. "each" is called after every so many rounds.
        Built for texts of this size: a line of some 300 symbols or more can fall out of the number range
        (an error is raised), and memory grows with lines x longest line x classes."""
        symbols = Counter("".join(texts))
        total = sum(symbols.values()) + len(ALPHABET)
        self.symbol = {c: (symbols[c] + 1) / total for c in ALPHABET}
        cells, rng = Cells(texts), np.random.default_rng(seed)
        spelling = self.spelling(cells.units)
        held = cells.ids >= 0
        flat = cells.ids[held]
        first = np.zeros_like(held)
        first[:, np.arange(1, LONGEST + 1), np.arange(LONGEST)] = True
        first &= held
        seen = np.bincount(flat, minlength=len(cells.units)).astype(np.float64)
        counts = seen[:, None] * rng.dirichlet(np.ones(self.states), len(seen)) / LONGEST
        counts[:, 0] = np.bincount(cells.ids[first], minlength=len(seen)) / LONGEST
        size = counts.sum(0)
        self._set_link(rng.random((self.states, self.states)) * len(texts))
        trace = []
        for step in range(1, rounds + 2):
            emission = self._emission(counts, size, spelling)
            e, ends, reach = self._forward(cells, emission)
            p = self._line_probability(cells, ends)
            trace.append(float(np.log2(p).sum()) + self._penalty(emission[:-1], size, spelling))
            if step > rounds:
                break
            rest, ahead = self._backward(cells, e)
            moves = np.einsum("ntz,nty,n->zy", ends, ahead, 1 / p, optimize=True) * self.link
            use = np.zeros_like(e)
            for k in range(1, LONGEST + 1):
                use[:, k:, k - 1] = reach[:, :-k] * e[:, k:, k - 1] * rest[:, k:] / p[:, None, None]
            kept = use[held]
            counts = np.stack([np.bincount(flat, kept[:, z], len(seen)) for z in range(self.states)], 1)
            size = counts.sum(0)
            self._set_link(moves)
            if step == rounds or (each and step % every == 0):
                self.counts, self.size = dict(zip(cells.units, counts, strict=True)), size
                if each and step % every == 0:
                    each(step)
        return trace

    def _backward(self, cells: Cells, e: Array) -> tuple[Array, Array]:
        """rest: chance of what follows a unit of a class that ends at t. ahead: the same from a start at t."""
        n, width = e.shape[:2]
        rest, ahead = np.zeros((n, width, self.states)), np.zeros((n, width, self.states))
        rest[np.arange(n), cells.lengths] = 1
        for t in range(width - 2, -1, -1):
            for k in range(1, min(LONGEST, width - 1 - t) + 1):
                ahead[:, t] += e[:, t + k, k - 1] * rest[:, t + k]
            rest[:, t] += ahead[:, t] @ self.link.T
        return rest, ahead

    def _penalty(self, emission: Array, size: Array, spelling: Array) -> float:
        """Log prior of the parameters, up to a constant. EM cannot lower likelihood plus penalty."""
        unseen = (1 - spelling.sum()) * np.log2(1 / (size + self.strength))
        units = (spelling[:, None] * np.log2(emission)).sum(0) + unseen
        return float(self.strength * units.sum() + LINK_PRIOR * np.log2(self.link[:, 1:]).sum())

    def bits(self, texts: Sequence[str]) -> Array:
        """Bits for each line, summed over all cuts and classes."""
        cells = Cells(texts)
        none = np.zeros(self.states)
        counts = np.array([self.counts.get(u, none) for u in cells.units])
        ends = self._forward(cells, self._emission(counts, self.size, self.spelling(cells.units)))[1]
        return -np.log2(self._line_probability(cells, ends))
