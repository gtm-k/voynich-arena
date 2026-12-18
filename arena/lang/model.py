"""The letter 5-gram model of SPEC section 3: Witten-Bell smoothing, no word spaces, "?" restarts.

A context shorter than 4 letters (the start of a text, or after "?") uses the model of that shorter order. Witten-Bell
at each order: P(x|h) = (count(hx) + kinds(h) * P(x|shorter h)) / (count(h) + kinds(h)), where kinds(h) is the
number of different letters seen after h. With no context (k = 0) the same rule mixes the plain letter frequencies with
the uniform 1/len(alphabet), which is the only thing below them; so every letter of the alphabet has a probability.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from functools import cached_property

import numpy as np
from numpy.typing import NDArray

ORDER = 5
UNKNOWN = float(np.log2(1 / 10000))     # the cost of "?"
Array = NDArray[np.generic]


def indices(text: str, alphabet: str) -> NDArray[np.int64]:
    """The place of each letter in the alphabet; "?" is len(alphabet), the boundary sign. Other signs are an error."""
    place = {c: i for i, c in enumerate(alphabet)} | {"?": len(alphabet)}
    try:
        return np.array([place[c] for c in text], dtype=np.int64)
    except KeyError as e:
        raise ValueError(f"not a letter of this language: {e.args[0]!r}") from None


def ngram_counts(letters: Sequence[NDArray[np.int64]], size: int) -> tuple[NDArray[np.int64], NDArray[np.int64]]:
    """Sorted codes and counts of the 5-grams of some works. No 5-gram crosses two works."""
    weights = size ** np.arange(ORDER - 1, -1, -1)
    codes = [np.lib.stride_tricks.sliding_window_view(x, ORDER) @ weights for x in letters if len(x) >= ORDER]
    found, counts = np.unique(np.concatenate(codes), return_counts=True)
    return found, counts


def probabilities(codes: NDArray[np.int64], counts: NDArray[np.int64], size: int) -> list[NDArray[np.float32]]:
    """P(letter | context) for contexts of 0 to 4 letters; item k has the shape [size] * (k + 1)."""
    grams = np.zeros(size ** ORDER, dtype=np.int32)
    grams[codes] = counts
    by_order = [grams.reshape(size, -1, size)]
    for _ in range(ORDER - 2):
        by_order.append(by_order[-1].sum(axis=0, dtype=np.int32).reshape(size, -1, size))
    single = by_order[-1].sum(axis=(0, 1))
    kinds = int((single > 0).sum())
    lower = ((single + kinds / size) / (single.sum() + kinds)).astype(np.float32)
    out = [lower]
    for c in reversed(by_order):
        seen = c.sum(axis=2, keepdims=True).astype(np.float32)
        kind = (c > 0).sum(axis=2, keepdims=True).astype(np.float32)
        shorter = np.broadcast_to(lower.reshape(1, -1, size), c.shape)
        p = np.where(seen > 0, (c + kind * shorter) / np.maximum(seen + kind, 1), shorter).astype(np.float32)
        lower = p.reshape(-1, size)
        out.append(lower)
    return [p.reshape([size] * (k + 1)) for k, p in enumerate(out)]


class LetterModel:
    """A frozen language model; the interface is LangModel in arena/types.py."""

    def __init__(self, name: str, alphabet: str, words: Sequence[str], limits: Mapping[int, float],
                 codes: NDArray[np.int64], counts: NDArray[np.int64]) -> None:
        self.name, self.alphabet, self.words = name, alphabet, tuple(words)
        self._limits, self._codes, self._counts = dict(limits), codes, counts

    @cached_property
    def _table(self) -> NDArray[np.float32]:
        v = len(self.alphabet)
        p = probabilities(self._codes, self._counts, v)
        t = np.full([v + 1] * ORDER, UNKNOWN, dtype=np.float32)
        x = slice(0, v)
        t[x, x, x, x, x] = np.log2(p[4])
        t[v, x, x, x, x] = np.log2(p[3])
        t[:, v, x, x, x] = np.log2(p[2])
        t[:, :, v, x, x] = np.log2(p[1])
        t[:, :, :, v, x] = np.log2(p[0])
        t = t.reshape(-1, v + 1)
        t.setflags(write=False)
        return t

    def table(self) -> NDArray[np.float32]:
        """[a**4, a] with a = len(alphabet) + 1; index a-1 is the boundary and also "?". A context counts only the
        letters after its last boundary. Column a-1 holds the cost of "?". Built on first use, then kept; read only."""
        return self._table

    def log2prob(self, text: str) -> float:
        """Sum of log2 probabilities. Score an output as one string: T is made that way (arena/lang/build.py)."""
        return float(self._costs(text).sum(dtype=np.float64))

    def _costs(self, text: str) -> NDArray[np.float32]:
        a = len(self.alphabet) + 1
        x = np.concatenate([np.full(ORDER - 1, a - 1, dtype=np.int64), indices(text, self.alphabet)])
        context = sum(x[k:len(x) - ORDER + 1 + k] * a ** (ORDER - 2 - k) for k in range(ORDER - 1))
        costs: NDArray[np.float32] = self._table[context, x[ORDER - 1:]]
        return costs

    def threshold(self, letters: int) -> float | None:
        """T for the nearest frozen length that is not above this one; None below the shortest."""
        fits = [n for n in self._limits if n <= letters]
        return self._limits[max(fits)] if fits else None
