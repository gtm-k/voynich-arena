"""What would the matched comparison show if the same rule held at every junction of this very layout?

The glyph on the right of each junction is drawn anew from what follows the same left glyph at certain
spaces. Only these right glyphs change: the left glyphs, the gaps, the lines and the unreadable glyphs
stay, also for words of one glyph. The differences that remain are noise and bias of the method, so a
real difference has to lie outside them.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any

import numpy as np

from routes.g.link import Junctions, interval, matched_draws, sheet_weights
from routes.g.text import CERTAIN, KINDS

COPIES = 100


def same_rule(j: Junctions, rng: np.random.Generator) -> Junctions:
    """A copy in which every readable pair follows the rule of the certain spaces."""
    a, b = j.last[j.left], j.first[j.right]
    ok = (a >= 0) & (b >= 0)
    sure = ok & (j.kind == KINDS.index(CERTAIN))
    first = j.first.copy()
    for glyph in np.unique(a[sure]):
        here = ok & (a == glyph)
        first[j.right[here]] = rng.choice(b[sure & here], here.sum())
    return replace(j, first=first)


def equal_rule_differences(j: Junctions, seed: int, copies: int = COPIES) -> dict[str, Any]:
    """Certain minus each other kind, matched: the mean over the copies and the range that holds 95% of them."""
    rng = np.random.default_rng(seed)
    found: dict[str, list[float]] = {k: [] for k in KINDS[1:]}
    for i in range(copies):
        copy = same_rule(j, rng)
        for kind in found:
            own, certain, _ = matched_draws(copy, kind, sheet_weights(len(j.sheets), 0, 0), seed + i)
            found[kind].append(float(certain[0] - own[0]))
    out: dict[str, Any] = {}
    for kind, values in found.items():
        drawn = interval(np.array([np.mean(values), *values]))
        out[kind] = {"mean": drawn["value"], "low": drawn["low"], "high": drawn["high"], "copies": copies}
    return out
