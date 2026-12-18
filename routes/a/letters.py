"""What the search needs from the letter model of a language: one flat table, and letter probabilities in context."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from arena.types import LangModel

ORDER = 5


@dataclass(frozen=True)
class Letters:
    """A context padded with the boundary sign gives the model of a shorter order, so one table holds all orders."""
    size: int                    # letters in the alphabet; the boundary sign has this index
    flat: NDArray[np.float32]    # log2 P, index = the five signs as digits to the base size + 1
    single: NDArray[np.float64]  # P(letter)
    triple: NDArray[np.float32]  # [a, b, c] -> P(c | a b)

    def offset(self, order: int) -> int:
        """The part of the index that the boundary signs in front of an n-gram give."""
        base = self.size + 1
        return sum(self.size * base ** k for k in range(order, ORDER))


def letters(model: LangModel) -> Letters:
    v = len(model.alphabet)
    table = np.asarray(model.table(), dtype=np.float32)
    if table.shape != ((v + 1) ** (ORDER - 1), v + 1):
        raise ValueError("the table must have one column for each letter and one for the boundary sign")
    t = table.reshape([v + 1] * ORDER)
    x = slice(0, v)
    single = np.exp2(t[v, v, v, v, x].astype(np.float64))
    triple = np.exp2(t[v, v, x, x, x].astype(np.float64))
    return Letters(v, np.ascontiguousarray(table).reshape(-1), single / single.sum(),
                   np.ascontiguousarray((triple / triple.sum(axis=2, keepdims=True)).astype(np.float32)))
