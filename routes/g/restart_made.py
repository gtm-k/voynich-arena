"""Made texts for the restart test: do texts without a rule stay quiet, and is a planted rule found?

A made text (Markov or copying, fitted on the solving parts) is poured into the lines of a layout, so the lines,
the word counts and the marks are those of the manuscript, and the words are not. One made text has about 8,000 words
for each Currier language. That fills these layouts, but not one ten times as large: pour() then stops with an error.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from typing import Any

import numpy as np

from arena.controls.negatives import make_negative
from routes.g.restart import FEATURES, MARK, PRIMARY, MarkedLine, exchange_p, flip_p, surplus, tally

LEVEL = 0.05
STRICTER = (0.01, 0.02)  # the levels that were weighed against 0.05 before the prediction
HALF_EFFECT, HALF_EFFECT_POINTS = 0.0585, 5.85  # half of the 11.7 points (14.0% against 2.3%) of the first finding


def pour(lines: Sequence[MarkedLine], family: str, seed: int) -> list[MarkedLine]:
    """The same lines and marks with made words of the page's Currier language (A where it has none)."""
    supply = {}
    for layout in "AB":
        unit = make_negative(family, "none", "none", layout, 0.0, seed).unit
        supply[layout] = iter([w for x in unit.solving + unit.judged for w in x.words])
    return [replace(ln, words=tuple(next(supply["B" if ln.language == "B" else "A"]) for _ in ln.words))
            for ln in lines]


def plant(lines: Sequence[MarkedLine], share: float, seed: int) -> list[MarkedLine]:
    """With this chance, the word after a mark gets y and a tall sign in place of its first sign."""
    rng, out = np.random.default_rng(seed), []
    for ln in lines:
        words = [f"y{rng.choice(list('kktp'))}{w[1:]}" if k == MARK and rng.random() < share else w
                 for w, k in zip(ln.words, ln.kinds, strict=True)]
        out.append(replace(ln, words=tuple(words)))
    return out


def trial(lines: Sequence[MarkedLine], family: str, share: float, seed: int) -> tuple[float, float]:
    """Both p values of the primary feature on one made text: sheet flip, exchange inside lines."""
    names, table = tally(plant(pour(lines, family, seed), share, seed), FEATURES[PRIMARY])
    sheets = sorted(set(names))
    d = np.bincount([sheets.index(s) for s in names], surplus(table), len(sheets))
    return flip_p(d, seed), exchange_p(table)


def found(results: Sequence[tuple[float, float]]) -> dict[str, Any]:
    flips, exchanges = np.array(results).T
    return {"texts": len(results), "found_by_sheet_flip": int((flips <= LEVEL).sum()),
            "found_by_exchange": int((exchanges <= LEVEL).sum()),
            **{f"found_by_exchange_at_{x}": int((exchanges <= x).sum()) for x in STRICTER},
            "median_p_sheet_flip": float(np.median(flips))}
