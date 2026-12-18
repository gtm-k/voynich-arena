"""Segmental hidden Markov model: letters follow the language, and each letter writes one of its units.

The letters have a fixed probability given the two letters before them. Only the units of each letter are learned.
A glyph may also be noise: it then belongs to no letter. Blocks (lines or written words) limit the units, and the
letters run on from block to block, as the judge scores them.
"""
from __future__ import annotations

from typing import Any

import numpy as np
from numba import njit


@njit(cache=True, fastmath={"reassoc", "contract"})  # type: ignore[untyped-decorator]
def _ahead(f: Any, triple: Any, g: Any) -> None:
    """g[b, c] = sum over a of f[a, b] P(c | a b)."""
    k = len(f)
    g[:] = 0
    for a in range(k):
        for b in range(k):
            x = f[a, b]
            if x > 1e-12:
                for c in range(k):
                    g[b, c] += x * triple[a, b, c]


@njit(cache=True, fastmath={"reassoc", "contract"})  # type: ignore[untyped-decorator]
def expected(at: Any, writes: Any, noise: Any, triple: Any, single: Any) -> Any:
    """One pass. writes[u, a] = P(unit u | letter a) with the share of letters in it; noise[i] = P(glyph i is noise).

    Returns the log2 probability of the text, the expected uses [unit, letter], and the expected noise glyphs.
    """
    n, longest = at.shape
    k = len(single)
    f = np.zeros((n + 1, k, k), dtype=np.float32)
    g = np.zeros((n + 1, k, k), dtype=np.float32)
    scale = np.ones(n + 1)
    for a in range(k):
        for b in range(k):
            f[0, a, b] = single[a] * single[b]
    _ahead(f[0], triple, g[0])
    bits = 0.0
    for j in range(1, n + 1):
        here = f[j]
        x = np.float32(noise[j - 1])
        for a in range(k):
            for b in range(k):
                here[a, b] = x * f[j - 1, a, b]
        shrink = 1.0
        for size in range(1, min(longest, j) + 1):
            u = at[j - size, size - 1]
            if u >= 0:
                y = np.float32(1.0 / shrink)
                for a in range(k):
                    for b in range(k):
                        here[a, b] += g[j - size, a, b] * writes[u, b] * y
            shrink *= scale[j - size]
        total = 0.0
        for a in range(k):
            for b in range(k):
                total += here[a, b]
        scale[j] = total
        bits += np.log2(total)
        y = np.float32(1.0 / total)
        for a in range(k):
            for b in range(k):
                here[a, b] *= y
        _ahead(here, triple, g[j])
    uses = np.zeros(writes.shape)
    lost = 0.0
    back = np.ones((longest + 1, k, k), dtype=np.float32)         # a ring: back[i % (longest + 1)]
    h = np.zeros((k, k), dtype=np.float32)
    ring = longest + 1
    for i in range(n - 1, -1, -1):
        h[:] = 0
        shrink = 1.0
        for size in range(1, min(longest, n - i) + 1):
            shrink *= scale[i + size]
            u = at[i, size - 1]
            if u >= 0:
                y = np.float32(1.0 / shrink)
                later = back[(i + size) % ring]
                for b in range(k):
                    e = np.float32(0.0)
                    z = writes[u, b] * y
                    for a in range(k):
                        w = z * later[a, b]
                        h[a, b] += w
                        e += g[i, a, b] * w
                    uses[u, b] += e
        here, later = back[i % ring], back[(i + 1) % ring]
        x, e = np.float32(noise[i] / scale[i + 1]), np.float32(0.0)
        for a in range(k):
            for b in range(k):
                y = np.float32(0.0)
                for c in range(k):
                    y += triple[a, b, c] * h[b, c]
                w = x * later[a, b]
                e += f[i, a, b] * w
                here[a, b] = y + w
        lost += e
    return bits, uses, lost
